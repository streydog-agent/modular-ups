"""Low-energy passive candidate. Kit study only, no energization or operation."""
from math import log
from itertools import product
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Node:
    # µs, µF, µH, Ω, volts, amperes and millijoules
    g: int = 4
    x: int = 48
    c_g: float = 31.36
    l_g: float = .015
    r_g: float = .053
    c_x: float = .5
    l_x: float = .006
    r_x: float = .024
    neck: float = .0002
    edge: float = .010
    late: float = 1.
    post: float = 31.5
    top: float = 50.91
    peak: float = 15.
    winding: float = 11.

def lost(p, ref=1):
    """Parallel series-C/L/R branches. Backward Euler. Equal synchronized
    positive winding currents until extinction. No local dump or downstream
    relief, no forward-diode or copper-loss credit on the post side.
    """
    assert 0 < p.edge < p.late and p.g > 0 and p.x > 0
    c, cx = p.g*p.c_g, p.x*p.c_x
    l, lx = p.l_g/p.g, p.l_x/p.x + p.neck
    r, rx = p.r_g/p.g, p.r_x/p.x
    peak = vg = vx = p.top
    crest = thermal = injection = before = after = post = last = when = 0.
    i = ix = coil = initial = kcl = be = 0.
    start = 0.
    for stop, scale in ((p.edge,.0000078125),(.15,.00025),(p.late,.001),(25.,.002)):
        if stop<=start:
            continue
        # Exact topology boundaries. Limit edge step to 7.8125 ps before refinement.
        from math import ceil
        count = ceil((stop-start)/scale)*ref
        dt = (stop-start)/count
        yg = l/dt
        yx = lx/dt
        ag = 1/(r + yg + dt/c)
        ax = 1/(rx + yx + dt/cx)
        aw = dt/p.winding
        for j in range(1,count+1):
            t=start+dt*j
            rhs = ag*(vg-yg*i)+ax*(vx-yx*ix)
            if stop <= p.late:
                q = min(1., t/p.edge)
                amp = p.peak*q*q*(3-2*q)
                v = (rhs+2*amp)/(ag+ax)
            else:
                v = (rhs+2*(coil+p.post*aw))/(ag+ax+2*aw)
                amp = coil+(p.post-v)*aw
                if amp <= 0:
                    amp = 0.
                    v = rhs/(ag+ax)
                be += .001*p.winding*(amp-coil)**2
            new_i = ag*(v-vg+yg*i)
            new_ix = ax*(v-vx+yx*ix)
            kcl = max(kcl, abs(new_i+new_ix-2*amp))
            be += .0005*(l*(new_i-i)**2+lx*(new_ix-ix)**2+
                         (new_i*dt)**2/c+(new_ix*dt)**2/cx)
            i,ix,coil = new_i,new_ix,amp
            vg += dt*i/c
            vx += dt*ix/cx
            thermal += dt*(r*i*i+rx*ix*ix)*.001
            crest = max(crest, abs(i)/p.g)
            injection += 2*amp*v*dt*.001
            if stop <= p.late:
                initial = p.winding*coil*coil*.001
                before = injection
            else:
                post += 2*amp*p.post*dt*.001
                after += 2*amp*v*dt*.001
            if v > peak:
                peak,when=v,t
            if 2*amp>.010:
                last = t
        start=stop
    delta = .0005*(c*(vg**2-p.top**2)+cx*(vx**2-p.top**2)+l*i*i+lx*ix*ix)
    err = injection-thermal-delta+initial+post-after-be
    if abs(err)>1e-7 or kcl>1e-7 or coil>0.:
        raise ValueError((err,kcl,coil))
    return dict(g=p.g,x=p.x,edge_ns=p.edge*1e3,neck_nH=p.neck*1e3,x_uF=p.c_x,G_nH=p.l_g*1e3,
                cutoff_us=p.late,post_V=p.post,phase_A=p.peak,refinement=ref,
                peak_V=peak,peak_us=when,last_10mA_us=last,G_peak_A=crest,
                forced_mJ=before,winding_mJ=initial,post_mJ=post,into_local_mJ=injection,
                ESR_mJ=thermal,numerical_mJ=be,error_nJ=err*1e6,
                kcl_pA=kcl*1e12,screen='candidate' if peak<=52.4 else 'refuse')

def pulse():
    trial=Node()
    for name,delta in [('trial',{}),('one hybrid lost',dict(g=3)),
                       ('one ceramic pair lost',dict(x=47)),
                       ('weak X7R',dict(c_x=.25)),('remote hybrids',dict(l_g=.1)),
                       ('shared land',dict(neck=.0005)),('late protection',dict(late=5.)),
                       ('low count',dict(x=12)),('stronger phase',dict(peak=17.))]:
        p=replace(trial,**delta)
        for ref in (1,2):
            yield dict(case=name,**lost(p,ref))


def charge(v,i,r,c,target):
    floor=r*i*.001
    if floor>=target:
        return None
    return .1+c*r*log((v-floor)/(target-floor))


def pilot():
    for v,gyc,per_x,can in product((24.5,29.2,31.5),(.15,.224),(.002,.015),(.1,2.213)):
        muted=7*3.25*(1/39+1/180)/.99
        pairs=v*48/4400/.99
        x=97*per_x
        # mA. Driver caps, switches, sensing and all stray paths require a hot bound.
        returns=2*v/335/.99+.384+4*.045+.010+.130+.100+.012
        local=6*gyc+muted+pairs+x+returns
        bank=6*can+1.2103+.270+.600
        a=charge(v,local,21.2,.00065,.0815)
        b=charge(v,bank,23.3,.060,.090)
        ramp=.5*.060*(48.4**2-(v-4.5)**2)/(24-.04*48.4)
        total=a+b+2+ramp if a and b else None
        yield dict(post_V=v,G_each_mA=gyc,X_each_mA=per_x,LLS_each_mA=can,
                   follower_mA=muted,divider_mA=pairs,other_mA=returns,
                   local_mA=local,bank_mA=bank,local_ms=1000*a if a else 'stalls',
                   bank_s=b if b else 'stalls',ramp_s=ramp,total_s=total or 'stalls',
                   gate='conditional' if total and total<=22 else 'refuse')


def service():
    for tag,c,r,back in [('hybrid',87.36,66000*1.03+3000,1),
                         ('hybrid feed',87.36,66000*1.03+3000,15),
                         ('ceramic',2.783,2200000*1.03,.01),
                         ('ceramic feed',2.783,2200000*1.03,1),
                         ('bank can',9792,1050+50,1)]:
        floor=back*1e-6*r
        goal=1-.005*52.5-.025
        t=r*c*1e-6*log((52.5-floor)/(goal-floor)) if floor<goal else None
        yield dict(island=tag,uF=c,ohm=r,back_uA=back,asymptote_V=floor,target_V=goal,
                   decay_s=t or 'never',screen='conditional' if t and t<60 else 'refuse')


def power():
    import sizing as s
    for v,upper in ((24.5,25.1),(25.9,26.55),(27.8,29.2)):
        for n,ceiling,inv in ((3,1.,.90),(3,.97,.90),(3,1.,.88),(4,1.,.90)):
            base,dv,wire,i_max=s.distribution(n,.001,'run')
            # M1 power equivalent and additional return, guardian and gate loads.
            burden=base+.8942*n/3+1.5+1.*n
            aux=burden/.75
            aux_feed=46*aux/s.cpl(46,s.RUN,aux)
            load=450/inv
            link=1.5*(load/45)**2*.050
            cmd=int(1000*min(11.452,276/upper/ceiling-.2))*.001
            available=n*(cmd-.1)*v*.84-wire
            recovery=.5*(.058752+n*.00065)*(48**2-46**2)/.095786
            reserve=max(45.,.10*available,recovery)
            margin=available-reserve-(aux_feed+load+link+20)
            dock=s.cpl(45.9,.050,1.5*load)
            verdict=[]
            if dock<=45:
                verdict.append('alarm')
            if margin<0:
                verdict.append('power')
            if ceiling<1:
                verdict.append('efficiency ceiling unverified')
            if n!=3:
                verdict.append('new roster')
            yield dict(n=n,post_min_V=v,post_max_V=upper,boost_min=.84,boost_max=ceiling,
                       inv_min=inv,SYS12_W=burden,aux_feed_W=aux_feed,load_feed_W=load,
                       dock_loss_W=link,dock_min_V=dock,original_transport_W=wire,base_rise_V=dv,
                       original_P2_A=i_max,cmd_A=cmd,capacity_W=available,
                       reserve_W=reserve,head_extra_W=20,margin_W=margin,
                       gate=' and '.join(verdict) or 'arithmetic only')


def fins():
    for h,flow in product((25,40,55),(4,5,6)):
        air=56/(1.05*1005*.000471947*flow)
        junction=35+air+30/(.0252*h*.9)+10
        yield dict(h=h,cfm=flow,station_W=56,plate_W=30,air_rise_C=air,
                   trial_hot_C=junction,screen='conditional' if junction<105 else 'refuse')


def reports():
    import sizing
    return {k:sizing.table(v())for k,v in dict(Pulse=pulse,Pilot=pilot,Decay=service,
                                                Power=power,Fins=fins).items()}
