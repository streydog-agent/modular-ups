"""Separated local dump and unilateral freewheel after a lost export.

Use microseconds, microfarads, microhenries, volts, amps and millijoules.
This is a screening circuit. No permission to energize hardware.
"""
from dataclasses import dataclass, replace
from itertools import product

import numpy as np

from records import row


@dataclass(frozen=True)
class Fault:
    name: str = 'A_B'
    links: int = 0
    gyc: int = 2
    dumps: int = 2
    start: float = .30
    lag: float = .10
    off: float = .60
    width: float = 12.
    top: float = 50.81
    phase: float = 15.
    other: float = 15.
    resistor: float = 3.63
    path: float = .030
    loop: float = .100
    slew: float = .200
    falling: float = 0.
    slope: float = .050
    x7r: float = 6.
    gx: float = .015
    post: float = 31.5
    front: float = 1.e3
    upper: bool = False
    extra: float = 0.
    L: float = 11.
    cg: float = 31.36
    c_esr: float = .053
    last_g: float = 0.
    neck: float = 0.


BASE = Fault()
WEAK = replace(BASE, name='miss_A', dumps=1)
STRONG = replace(BASE, name='both_cold', start=.12, lag=0., resistor=2.97,
                 path=.012, slew=.08, loop=.05, width=13.4, top=50.10)
# A missed trip must still be arrested by its independent peer.
LATE = replace(WEAK, name='miss_B', start=.50, off=1., width=10.6)


def events(fine):
    if fine:
        return [BASE, STRONG, WEAK, LATE, replace(WEAK, off=5., name='slow_gate'),
                replace(WEAK, slope=.010, name='fast_edge')]
    out = []
    for links, gyc in ((2,2), (1,2), (0,2), (2,1), (0,1), (2,0), (0,0)):
        for flt in (BASE, WEAK, STRONG, LATE, replace(WEAK, off=5., name='slow_gate'),
                    replace(BASE, dumps=0, name='both_failed')):
            out.append(replace(flt, links=links, gyc=gyc))
    for flt in (BASE, WEAK, STRONG):
        for key, changes in [
            ('sum17', dict(other=2.)), ('L502_off', dict(other=0.)),
            ('L501_off', dict(phase=0.)), ('sum8', dict(phase=4., other=4.)),
            ('open_1us', dict(front=1.)), ('open_5us', dict(front=5.)),
            ('fast_edge', dict(slope=.010)), ('short_edge', dict(slope=.020)),
            ('weak_X', dict(x7r=3.)), ('one_X', dict(x7r=1.)),
            ('long_G', dict(gx=.025)), ('long_dump', dict(loop=.5)),
            ('slow_driver', dict(slew=.5)), ('upper_C', dict(links=2, upper=True)),
            ('early_C', dict(extra=.40)), ('early_C2', dict(extra=.10)), ('low_L', dict(L=9.)),
            ('fast_and_long', dict(slope=.010,loop=.5)), ('shorted_delay', dict(off=3.)),
            ('failed_high', dict(off=8.)), ('no_trip', dict(off=25., dumps=0))]:
            out.append(replace(flt, name=flt.name+'_'+key, **changes))
    for gate, launch in product((.35,1.,2.,3.,4.,5.),(.15,.30,.50,.75,1.,1.5,2.)):
        out.append(replace(WEAK, name='timing', off=gate, start=launch))
    # Lost export coincident with opposite tolerances, followed by one
    # missed guard or an early, low-resistance pair. No double-fault credit.
    for a,b,d in product((0,1,2),(1,2),(1,2)):
        for fast in (.01,.05):
            for z in (.05,.1):
                for case in (STRONG,LATE):
                    out.append(replace(case,name='joint',links=a,gyc=b,dumps=d,loop=z,slope=fast))
    for flt in (LATE,STRONG):
        for length,transition in product((.100,.200,.350,.500),(.010,.020,.080,.200)):
            out.append(replace(flt, name='launch',loop=length,slew=transition))
        for changes in [dict(other=0.,phase=0.),dict(other=0.,phase=2.),
                        dict(phase=3.,other=3.),dict(phase=2.,other=12.)]:
            out.append(replace(flt,name='low_input',**changes))
        for neck,edge in product((0.,.0002,.0005,.001),(.01,.02,.05,.10)):
            out.append(replace(flt,name='HF',neck=neck,slope=edge))
    for loop,entry,exit_ in product((.10,.35,.50),(.01,.05,.20),(.01,.02,.05,.20)):
        out.append(replace(LATE,name='asymmetric',loop=loop,slew=entry,falling=exit_))
    for t,fall,rise,loop in product((LATE,STRONG),(.05,.052,.197,.20),
                                    (.010,.050,.20),(.050,.10,.50)):
        out.append(replace(t,name='installed',loop=loop,slew=rise,falling=fall))
    return out


def branches(t):
    c = [(t.x7r, .012/t.x7r, .003/t.x7r+t.neck)]
    if t.links:
        c.append((1131.6 if t.upper else 557.6,
                  (.0075 if t.upper else .021)+.005+.0105/t.links, .055+.010/t.links))
    c += [(87.36 if t.upper else t.cg, .029 if t.upper else t.c_esr, t.gx)]*t.gyc
    if t.last_g and t.gyc:
        c[-1] = (c[-1][0],c[-1][1],t.last_g)
    return c+[(1.e-16,1.,.01)]*(6-len(c))


def smooth(x):
    a = np.clip(x, 0., 1.)
    return a*a*(3.-2.*a)


TICKS = 256000  # per us. Use exact integer event times for all intervals.


def schedule(cases,fine,uniform):
    step = TICKS//1000 if fine else TICKS//500
    mesh = set(range(0,25*TICKS+1,step))
    if not uniform:
        # Refine every input ramp and every dump turn-on AND turn-off.
        # One 2 ns step near diode handoff can miss a >1 V excursion.
        windows = {(0.,.100)}
        for trial in cases:
            for leg in range(trial.dumps):
                t = trial.start + leg*trial.lag
                windows |= {(round(t,5),trial.slew),(round(t+trial.width,5),trial.falling or trial.slew)}
        for start,span in windows:
            count = 2 if span<=.010 else 8 if span<=.020 else 32 if span<=.10 else 128
            if fine:
                count //= 2
            lo = round(start*TICKS)
            hi = round((start+span+.004)*TICKS)
            mesh.update(range(lo,hi+1,count))
    return sorted(mesh)


def replay(fine=False, tests=None, traces_for_events=False, uniform=False):
    """Backward Euler. Solve the conducting set anew on every discontinuity.

    At Q turn-off, a local diode across the complete R-L path returns its
    residual current. This idealized clamp uses 1.5 V, no forward recovery.
    """
    cases = events(fine) if tests is None else tests
    n = len(cases)
    mesh = schedule(cases,fine,uniform)
    def column(k):
        return np.array([getattr(x,k) for x in cases])[:,None]

    length = column('slope')
    start = column('start')+column('lag')*[0.,1.]
    stop = start+column('width')
    gate = column('off')
    transition = np.rint(gate*TICKS).astype(int)
    assert set(transition.ravel()).issubset(mesh)
    fitted = column('dumps') > np.arange(2)
    c,r,l = np.moveaxis(np.array([branches(x) for x in cases]), -1, 0)

    load, wire, path, slew = (column(k) for k in ('resistor','loop','path','slew'))
    down = np.where(column('falling')>0.,column('falling'),slew)
    v0 = column('top')+column('extra')
    ind = column('L')
    vc = v0*np.ones_like(c)
    ic = np.zeros_like(vc)
    phases = np.column_stack((column('phase'),column('other')))
    post, front = column('post'), column('front')
    high = v0.copy()
    low, floor = v0.copy(), v0.copy()
    crest,at,last,kcl,winding,source,feed,cap_esr,cap_error,fw_entry = (
        np.zeros((n,1)) for _ in range(10))
    fw_loss = np.zeros_like(high)
    max_g = np.zeros_like(high)
    hybrid = np.array([[k>int(bool(x.links)) and k<=x.gyc+int(bool(x.links))
                        for k in range(len(c[0]))] for x in cases])
    coil = np.zeros_like(phases)
    i = np.zeros_like(coil)
    peak, energy, qpeak, qloss, flypk, flyloss, qvolt, maxactive, linear = (
        np.zeros_like(coil) for _ in range(9))
    traces = []
    samples = {round(us*TICKS) for us in (.002,.02,.05,.1)}
    samples.update(range(TICKS//5,25*TICKS+1,TICKS//5))
    dt = 0.
    for previous,index in zip(mesh,mesh[1:]):
        t = index/TICKS
        if dt != (index-previous)/TICKS:
            dt = (index-previous)/TICKS
            wc = dt/c
            yl = l/dt
            g = 1./(r+yl+wc)
            yc = g.sum(axis=1,keepdims=True)
        rising = smooth((t-start)/slew)
        falling = 1.-smooth((t-stop)/down)
        conduct = rising*falling*fitted
        # Effective switch from open to Ron. Whenever D conducts it carries
        # the excess loop current independent of the high-side injection.
        rg = load*(1.-conduct)+path
        z = wire/dt
        g_on = conduct/(rg+(z+load)*conduct)
        offset = g_on*z*i
        g_ds = conduct/rg
        free = (z*i-1.5)/(z+load)
        t_after = index > transition
        stored = np.where(previous == transition, coil, 0.)
        fw_entry += .0005*ind*np.sum(stored**2,axis=1,keepdims=True)
        pack = post*(t < front)
        inp = np.where(t_after, coil+pack*dt/ind, phases*smooth(t/length))
        active = t_after & (coil>0.)
        rhs = np.sum(g*(vc-yl*ic),axis=1,keepdims=True)
        free_on = np.zeros_like(fitted)
        for _ in range(6):
            a = np.where(free_on,g_ds,g_on)
            b = np.where(free_on,1.5*g_ds,offset)
            slope = active*(dt/ind)
            extra = np.where(active|~t_after, inp, 0.)
            u = ((rhs+np.sum(extra-b,axis=1,keepdims=True))/
                 (yc+np.sum(slope+a,axis=1,keepdims=True)))
            actual = extra-slope*u
            next_active = active & (actual > 0.)
            next_free = free > (u+1.5)*g_ds
            if np.array_equal(active, next_active) and np.array_equal(free_on, next_free):
                break
            active, free_on = next_active, next_free
        else:
            raise RuntimeError('Unresolved commutation state')
        arriving = np.maximum(actual, 0.)
        fw_loss += .0005*ind*t_after*np.sum((arriving-coil)**2,axis=1,keepdims=True)
        coil = arriving
        passes = a*u+b
        fly = np.where(free_on, free-passes, 0.)
        loop = passes+fly
        vds = u-load*loop-z*(loop-i)
        assert np.min(vds) >= -1.e-6 and np.min(fly)>-1.e-6
        old = ic
        ic = g*(u+yl*ic-vc)
        max_g = np.maximum(max_g, np.max(abs(ic)*hybrid,axis=1,keepdims=True))
        vc += wc*ic
        residual = np.sum(ic,axis=1,keepdims=True)+np.sum(passes-coil,axis=1,keepdims=True)
        kcl = np.maximum(kcl,abs(residual))
        at = np.where(u>high,t,at)
        high = np.maximum(high,u)
        floor = np.minimum(floor,u)
        current = np.sum(coil,axis=1,keepdims=True)
        flowing = current > .010
        last = np.where(flowing,t,last)
        low = np.where(flowing,np.minimum(u,low),low)
        crest = np.maximum(crest,np.sum(passes,axis=1,keepdims=True))
        power = loop**2*load
        qp = vds*passes
        peak = np.maximum(peak,power)
        energy += .001*power*dt
        qpeak = np.maximum(qpeak,qp)
        qloss += .001*qp*dt
        flypk = np.maximum(flypk,fly)
        flyloss += 1.5*fly*.001*dt
        qvolt = np.maximum(qvolt,vds)
        linear += dt*((vds>1.) & (passes>.01))
        maxactive = np.maximum(maxactive, np.where(vds>1., passes, 0.))
        feed += .001*dt*u*current
        winding += .001*dt*t_after*u*current
        source += .001*dt*t_after*pack*current
        cap_esr += .001*dt*np.sum(ic*ic*r,axis=1,keepdims=True)
        cap_error += .0005*(np.sum(l*(ic-old)**2+(ic*dt)**2/c,axis=1,keepdims=True)+
                            np.sum(wire*(loop-i)**2,axis=1,keepdims=True))
        i = loop
        if traces_for_events and index in samples:
            for j in (0,12,13,14,15,16,17,19,31):
                traces.append(row(case=j, us=t, HV_LOCAL_V=u[j,0],
                    L501_A=coil[j,0], L502_A=coil[j,1], X7R_A=ic[j,0],
                    path_A=passes[j,0], path_B=passes[j,1], D_A=fly[j,0],
                    drain_A_V=vds[j,0], Q_A_W=qp[j,0], RD_A_W=power[j,0]))
    stored = .0005*np.sum(c*vc**2+l*ic**2,axis=1,keepdims=True)
    delta = stored-.0005*np.sum(c*v0**2,axis=1,keepdims=True)
    dump = np.sum(energy+qloss+flyloss+.0005*wire*i**2,axis=1,keepdims=True)
    error = feed-(delta+cap_esr+dump+cap_error)
    assert np.max(abs(error)) < 1.e-6 and np.max(kcl) < 1.e-7
    # Freewheel is unilateral. Reject, rather than credit, a replenishable
    # passive path once either receiving terminal falls to the source.
    final_coil = .0005*ind*np.sum(coil**2,axis=1,keepdims=True)
    remaining = final_coil*(transition < index)
    fw_error = source+fw_entry-winding-fw_loss-remaining
    assert np.max(abs(fw_error)) < 1.e-7
    if np.max(gate)<10. and np.min(floor-post)>0.:
        assert np.max(source+fw_entry-winding) < .006
    result = []
    smallest = min(np.diff(mesh))*1.e3/TICKS
    for j,p in enumerate(cases):
        okay = high[j,0] <= 52.4 and low[j,0] >= 46. and last[j,0] < 24.99 and floor[j,0]>p.post
        result.append(row(case=j,name=p.name,max_step_ns=1 if fine else 2,
            min_step_ns=smallest,intervals=len(mesh)-1,links=p.links,G=p.gyc,
            dumps=p.dumps,on_us=p.start,skew_us=p.lag,gate_us=p.off,edge_ns=p.slope*1000.,
            switch_ns=p.slew*1000.,fall_ns=(p.falling or p.slew)*1000.,L_uH=p.L,G_uF=87.36 if p.upper else p.cg,
            G_mohm=29. if p.upper else p.c_esr*1.e3,G_nH=p.gx*1.e3,last_nH=p.last_g*1.e3,Xneck_nH=p.neck*1.e3,
            duration_us=p.width,top_V=p.top,prebias_V=p.extra,source_V=p.post,
            source_removed_us=p.front if p.front<25 else '',X7R_uF=p.x7r,
            path_mOhm=p.path*1.e3,R_each=p.resistor,loop_nH=p.loop*1000,
            phase_A=p.phase,other_A=p.other,peak_V=high[j,0],peak_us=at[j,0],
            flowing_min_V=low[j,0],min_V=floor[j,0],last10mA_us=last[j,0],sum_dump_A=crest[j,0],
            RD_peak_W=max(peak[j]),RD_mJ=max(energy[j]),Q_peak_W=max(qpeak[j]),
            Q_mJ=max(qloss[j]),Q_peak_V=max(qvolt[j]),Q_linear_A=max(maxactive[j]),
            Q_linear_us=max(linear[j]),D_peak_A=max(flypk[j]),D_mJ=max(flyloss[j]),
            fw_entry_mJ=fw_entry[j,0],pack_tail_mJ=source[j,0],freewheel_mJ=winding[j,0],
            into_local_mJ=feed[j,0],dump_mJ=dump[j,0],esr_mJ=cap_esr[j,0],
            residual_mJ=stored[j,0],peak_G_A=max_g[j,0],KCL_pA=kcl[j,0]*1.e12,
            last_A=current[j,0],winding_end_mJ=final_coil[j,0],
            fw_residual_mJ=remaining[j,0],BE_fw_mJ=fw_loss[j,0],fw_error_nJ=fw_error[j,0]*1.e6,
            BE_loss_mJ=cap_error[j,0],error_nJ=error[j,0]*1.e6,
            screen='waveform_only' if okay else 'refuse'))
    return result,traces
