"""Connected rejection after loss of sink, local sleeve split and stranded energy."""
from math import sqrt
import numpy as np

from bank import BANKS, FSUM, COMMON, C_HV, audit, impedance, steady

RBR=.0050575+.062+.010+.020


def reject(hf):
    """Piecewise no-sink surplus envelope. Separate from the disconnected switched study."""
    rows=[]
    curves={}
    for case in ['nominal','fresh','endurance','one open','only two']:
        parts=BANKS[case]
        c,r=impedance(parts)
        cap=sum(c)
        e=COMMON+r[0]/len(r)
        q=steady(parts,.060)
        for trial in ('running','600','640'):
            ticks=640 if trial=='640' else 600
            check=next(k for k in audit() if k['case']=='plus MID' and k['ticks']==ticks)
            power=q['P'] if trial=='running' else check['W']
            crest=hf['640' if ticks==640 else 'high']
            # High stored crest independently of current phase. Do not add capacitor voltages.
            v0=max(q['cell'][0])
            duration=check['total_us']*1e-6
            time=np.linspace(0,duration,201)
            v=v0
            source_work=0.
            heat=0.
            trace=[]
            busmax=0.
            maxlocal=0.
            first=witness=None
            current=lambda u:2*power/(u+sqrt(u*u+4*(e+FSUM)*power))
            for idx,t in enumerate(time):
                if idx:
                    h=t-time[idx-1]
                    j=2*power/(v+sqrt(v*v+4*(e+FSUM+.5*h/cap)*power))
                    v+=h*j/cap
                    source_work+=h*power
                    heat+=h*(e+FSUM)*j*j
                i=current(v)
                terminal=v+e*i
                feed=terminal+FSUM*i
                tee=feed+.0004*i+.002*(i+2*i/3+i/3)
                local=tee+RBR*i/3+.595+crest
                maxlocal=max(maxlocal,local)
                busmax=max(busmax,terminal)
                if first is None and local>=51.760183:
                    first=1000*t
                # Only the slow component earns a persistent witness.
                if witness is None and local-crest>=51.10:
                    witness=t
                trace.append((1000*t,v,terminal,local))
            assert abs(.5*cap*(v*v-v0*v0)+heat-source_work)<2.e-7
            end=sqrt(v*v+2*check['tail_J']/cap)
            # Conservative internal-voltage demand. No credit for ESR/SUM losses.
            bound=sqrt(v0*v0+2*(power*duration+check['tail_J'])/cap)
            path=RBR/3+e+FSUM+.0004+.004
            upper=bound+path*current(v0)+.595+crest
            # All stations would have to detect and stop in time. Treat
            # this as a common-cut target, never a delivered hardware path.
            cut=duration if witness is None else min(duration,witness+(.31+2.+284.906)*1.e-6)
            limited=sqrt(v0*v0+2*(power*cut+check['tail_J'])/cap)
            rows.append(dict(case=case,trial=trial,internal_start_V=v0,source_W=power,held_ms=duration*1000,
                start_SUM_A=current(v0),ESR_mohm=e*1000,wire_plus_ESR_J=heat,internal_before_tail_V=v,
                internal_with_tail_V=end,bank_held_pk_V=busmax,HV_held_pk_V=maxlocal,first_OV_screen_ms=first if first is not None else '',
                stress_internal_V=bound,stress_HV_V=upper,HF_add_V=crest,
                monitor_ms='' if witness is None else 1000*witness,common_cut_ms=1000*cut,
                common_cut_cap_V=limited,common_cut_HV_V=limited+path*current(v0)+.595+crest))
            if trial=='600':
                curves[case]=trace
    return rows,curves


def fast_open(edge_ns, count, loop, twist=1., dt=.5e-9):
    """Drive a total current ramp into two mounted series-RLC branches.

    Aggregate six cans plus a candidate local input bypass. Half-step update.
    This is an edge demand. No diode, arc or transient rating assumption.
    """
    lb=40.e-9*twist
    cb=.026112
    rb=.02502
    cd=max(1,count)*1e-6
    rd=.012/max(1,count)+.005+(.0432 if loop else 0.)
    ld=3e-9/max(1,count)+loop*1e-9
    src=12.
    before=450/.85/45*2
    edge=edge_ns*1e-9
    v0=48.25
    u0=v0-rb*(src-before)

    def step(t,ub,ud,i):
        frac=min(1.,t/edge)
        net=src-before*(1-frac*frac*(3-2*frac))
        rate=before*6*frac*(1-frac)/edge
        ib=net-i
        di=((ub+rb*ib)-(ud+rd*i)+lb*rate)/(lb+ld) if count else 0.
        voltage=ub+rb*ib+lb*(rate-di)
        return ib/cb,i/cd,di,voltage,net,ib
    ub,ud,i=u0,v0,0.
    crest=low=vinmax=v0
    peak,high,over,at,work,heat=0.,0.,0.,0.,0.,0.
    for k in range(round((edge+8.e-6)/dt)):
        t=k*dt
        a,b,d,*_=step(t,ub,ud,i)
        mid=i+.5*d*dt
        mdu=ud+.5*b*dt
        a,b,d,v,net,ib=step(t+dt*.5,ub+.5*a*dt,ud+.5*b*dt,mid)
        pin=mdu+(.012*mid+3.e-9*d)/max(count,1) if count else v
        vinmax=max(vinmax,pin)
        work+=v*net*dt
        heat+=(rb*ib*ib+rd*mid*mid)*dt
        ub+=dt*a
        ud+=dt*b
        i+=dt*d
        if crest<v:
            crest=v
            at=t+dt*.5
        low=min(low,v)
        peak=max(peak,abs(mid))
        high+=dt*(v>60.)
        over+=dt*(v>67.)
    energy=.5*(cb*(ub*ub-u0*u0)+cd*(ud*ud-v0*v0)+ld*i*i+lb*((src-i)**2-(src-before)**2))
    assert abs(work-heat-energy)<3e-8,(edge_ns,count,work-heat-energy)
    return dict(fall_ns=edge_ns,bypass_count=count,stub_nH=loop,bank_nH=lb*1e9,peak_V=crest,low_V=low,
                pin_peak_V=vinmax,peak_ns=at*1e9,above_60_ns=high*1e9,above_67_ns=over*1e9,
                chip_A=peak/max(count,1),energy_error_nJ=(work-heat-energy)*1e9)


def edges():
    for width in [10,50,200,1000,5000]:
        for count,stub,mult in [(0,0.,1.),(1,0.,1.),(1,20.,1.),(1,80.,2.),(4,0.,1.)]:
            row=fast_open(width,count,stub,mult,.1e-9 if width==10 else .5e-9)
            if width==10:
                fine=fast_open(width,count,stub,mult,.05e-9)
                assert abs(fine['peak_V']-row['peak_V'])<.25
            yield row


def returns():
    # Local P2 interrupt. Model line energy separately from the sustaining voltage.
    for kind,amps in [('one branch',7.622),('two through',2*5.837033),('three through',3*5.837033)]:
        for loop in (.31,1.,5.):
            for c in (100.,1000.):
                energy=.5e-6*loop*amps**2
                dv=sqrt(2*energy/(c*1.e-12))
                # Across a functioning D90008/9 at a local opening only.
                gap=87.1
                delta=gap-52.5
                tail=amps*loop/delta
                clamp=.5*amps*tail*gap
                yield dict(path=kind,peak_A=amps,loop_uH=loop,stray_pF=c,stored_uJ=energy*1.e6,
                        open_demand_V=dv,return_V_60ohm=amps*60.,
                        current_52V5_60ohm_A=52.5/60.,burden_52V5_60ohm_W=52.5**2/60,
                        local_gap_trial_us=tail if kind=='one branch' else '',
                        local_clamp_uJ=clamp if kind=='one branch' else '')


def reach():
    # All 64 can masks. F501, F1101 or either pair opening removes that branch.
    for mask in range(64):
        n=mask.bit_count()
        for stages in [0,1,2,3]:
            yield dict(cans_654321=f'{mask:06b}',branches=stages,
                connected_min_mF=n*.0068*.64*1e3,connected_max_mF=n*.0068*1.44*1e3,
                isolated_head_J_at_66=(6-n)*.5*.009792*66**2,
                isolated_HV_J_at_55=(3-stages)*.5*C_HV*55**2,
                local_credit_for_absorbing_P1_J=0,
                trial='evaluate run' if n==6 and stages==3 else 'pilot only' if n==6 and stages==1 else 'inhibit')


def freewheel():
    # Demand on one D502 or D602 with neither path from LEG_H to HV_LOCAL.
    # No extrapolation of the SMCJ's published clamp at 17.2 A is guaranteed.
    for amp in (6.08403,12.344904,17.118652,27.046914):
        for clamp in (60.,87.1,95.):
            for leg in (9.,11.):
                fall=amp*leg/(clamp-26.8)
                rise=amp*leg/26.8
                extra=(95.-clamp)*10./amp
                heat=.5*amp*fall*clamp
                yield dict(trial_clamp_V=clamp,pk_A=amp,leg_uH=leg,time_us=fall,
                    E_L_uJ=.5*amp**2*leg,clamp_uJ=heat,neck_10ns_nH=extra,
                    repeated_W_if_DCM=heat*.1 if rise+fall<10. else '')


def islands():
    # Service inventory. Zero bleed credit for an optional or separable path.
    # Distinct diagnostic examples. Stored Joules cannot all be summed.
    for name,c,v,drain in [
        ('MID to PGND',1.38,26.8,0),('L_IN linked',177.756,26.8,0),
        ('L_IN overvoltage',177.756,65.,0),('C502 isolated',1131.6,55.,0),
        ('one GYC isolated',87.36,55.,0),('HV only, links open',174.72+13.21*1.38,55.,326000),
        ('HV with C502',C_HV*1e6,55.,326000),('HV divider open',C_HV*1e6,55.,0),
        ('one bank can',9792,66.,22220),('bank six',58752,66.,22220/6),
        ('F2501 IN or OUT chip',3.036,66.,0),('all other P1 example',200.,66.,0)]:
        for leakage in [0.,10.e-6]:
            floor=drain*leakage
            delay=drain*c*1.e-6*np.log((v-floor)/(1.-floor)) if drain and floor<1. else ''
            yield dict(island=name,upper_trial_uF=c,V=v,J=.5*c*1.e-6*v*v,
                       direct_ohm=drain or '',backfeed_uA=leakage*1e6,
                       to_1_s=delay,qualified_dead=0)
