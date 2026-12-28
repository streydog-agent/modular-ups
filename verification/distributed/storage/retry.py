"""Native OVPA releases SS. Compare local observation and reset paths on one stalled demand."""
from math import log, exp
from itertools import product


def thresholds():
    # PA1 COMP1_INP, DAC3_CH1. Reference calibration and comparator offset are distinct.
    target=50.75
    gain=32.6
    for name in ('fixed code','calibrated','drifted'):
        limits=[]
        for ref,arm,err in product((3.25,3.41),(-1,1),(-1,1)):
            code=round(target/gain*4095/(3.33 if name=='fixed code' else ref))
            ratio=1+31.6*(1+.001*arm)/(1-.001*arm)
            if name=='calibrated':
                # Required residual for the complete trimmed chain including reference.
                tr=ref*code/4095+err*.007
            else:
                # Uncalibrated DAC error plus comparator, buffer and path error examples.
                tr=ref*(code+err*5)/4095+err*.014
            limits.append((tr*ratio,code))
        low,high=min(limits),max(limits)
        yield dict(method=name,minimum_V=low[0],maximum_V=high[0],code_min=min(x[1] for x in limits),
                code_max=max(x[1] for x in limits),below_earliest_proxy_V=51.760183-high[0],
                headroom_from_50_V=low[0]-50.,divider_55_mW=1000*55**2/326000,
                off_injection_66_uA=1e6*66/316000)


def crossing(v_start,v_final,threshold,tau,rc):
    def at(t):
        return v_final+(v_start-v_final)*(tau*exp(-t/tau)-rc*exp(-t/rc))/(tau-rc)
    assert v_start<threshold<v_final
    left,right=0.,25.*tau
    for _ in range(60):
        mid=(left+right)/2
        if at(mid)<threshold:
            left=mid
        else:
            right=mid
    return right


def contact(c=68.73,bank=47.6,bad=1.90,ss=22.,current=4.2,tail=1.0):
    """A degraded series contact stays resistive through discharge, then makes cleanly."""
    path=.10
    vf=.5
    floor_v=bank+vf
    r=path+bad
    tau=r*c
    start=floor_v+current*path
    target=floor_v+current*r
    witness=crossing(start,target,51.10,tau,.31)
    ov=crossing(start,target,55.018292,tau,1.539697)
    trip=ov+5.
    stop=trip+.12035
    # Charge equivalent to full current for one extra us, then zero. This
    # intentionally short tail tests early retry, not maximum tank stress.
    last=stop+tail
    peak=target+(start-target)*exp(-last/tau)
    release=last+tau*log((peak-floor_v)/(50.508596-floor_v))
    # Explicit 1.54 us release-lag trial. No guaranteed deglitch on release.
    release+=1.54
    css=.001*ss*30.
    ss_low=trip+css*log(5./.23)
    wait=max(release,ss_low)
    start_ss=5*exp(-(wait-trip)/css)
    ramp=ss*(1.-start_ss)/.025
    restart=wait+ramp
    # Restore the contact at a residual gradient of 0.10 V. Peak 1 A on repair.
    repaired=last+tau*log((peak-floor_v)/.10)
    delta=(start-target)/r
    hot=bad*1.e-6*(current**2*last+2*current*delta*tau*(1-exp(-last/tau))+
            delta**2*tau*.5*(1-exp(-2*last/tau))+
            ((peak-floor_v)**2-.10**2)/r**2*tau*.5)
    width=last+tau*log((peak-floor_v)/(51.10-floor_v))-witness
    amplitude=max((peak-floor_v)/r,current)
    assert amplitude<5.913237 and peak*current<26.8*9.981964
    return dict(C_uF=c,bad_ohm=bad,SS_nF=ss,mean_source_A=current,target_V=target,
            trigger_us=witness,OVPA_us=ov,trip_us=trip,pwm_off_us=stop,tail_end_us=last,
            peak_V=peak,peak_branch_A=amplitude,above_monitor_us=width,SS_low_us=ss_low,
            release_us=wait,reclose_us=repaired,SS_one_volt_us=restart,
            earliest_monitor_to_retry_us=restart-witness,loss_mJ=hot*1000)


def contacts():
    for c,ss in product((626.33,68.73,37.37,6.01),(22.,19.8,13.2)):
        yield contact(c,ss=ss)
    yield contact(6.01,bad=22.,current=.35)


def proof():
    # Hardware acquisition is separate from held WAKE. Trip asynchronously on
    # PB8 low, missing local readiness, drive mismatch, or reset. This is a
    # truth-table requirement. No writes or synthesized implementation.
    for high,alive,af8,lead,short,adc_ok,kick,gate in product((0,1),repeat=8):
        pin=bool(alive and af8 and not high)
        at_d=bool(short or (pin and lead))
        moe=bool(alive and not high)
        authorization=bool(at_d and alive and kick and adc_ok and gate)
        residual=bool(high and authorization)
        # A forced receiver high can mask the external trip even with MOE low.
        if high and not short: assert not authorization
        if not alive and not short: assert not at_d
        if residual: assert short and not moe
        if adc_ok and kick and gate:
            yield dict(over=high,bias=alive,AF8=af8,lead=lead,forced_high=short,
                       pad=int(pin),sink=int(at_d),MOE_if_live=int(moe),permit=int(authorization),
                       direct_miss=int(residual))


def sequence():
    # Candidates exercise separate arm paths. A test requiring a failed
    # state must actually restart rather than simply latch by construction.
    for label,detect,autoclear,dip,clock,held in (
        ('native only',False,False,False,True,True),
        ('bare break automatic MOE',True,True,False,True,True),
        ('sticky break plus B2',True,False,False,True,True),
        ('PB8 direct clear',True,False,False,'PB8',True),
        ('stopped CPU and sticky break',True,False,False,False,True),
        ('bias returns request held',True,False,True,True,True),
        ('bias returns fresh cold stroke',True,False,True,True,False)):
        p=contact()
        t=p['trigger_us']
        auto=autoclear or not detect
        # The old request remains present at the protocol boundary throughout.
        events=[(0.,'contact degrades'),(t,'VHV witness'),
                (p['trip_us'],'OVPA begins if drive persisted'),
                (p['SS_low_us'],'SS discharged'),
                (p['release_us'],'OVPA clear'),(p['reclose_us'],'feedback restored'),
                (p['SS_one_volt_us'],'SS retry opportunity'),(2997.309,'lease timeout')]
        if detect:
            events.append((t+2.,'break latched'))
            if autoclear:
                events.append((p['reclose_us']+10.,'automatic timer update'))
            else:
                events.extend([(t+(2. if clock=='PB8' else 145. if clock else 272.906),'stop propagated'),
                               (t+(14. if clock=='PB8' else 157. if clock else 284.906),'battery cut trial')])
        if dip:
            events.extend([(t+301.,'gate and logic rails lost'),(t+321.,'rails recover')])
        if not held:
            events.extend([(5.e6,'verified cold and released'),(5.1e6,'new physical stroke')])
        auth=main=moe=rails=True
        fresh=False
        for when,event in sorted(events):
            opportunity=event=='SS retry opportunity'
            if event=='break latched': moe=False
            if event=='automatic timer update': moe=bool(auth and rails)
            if event in ('stop propagated','lease timeout'): auth=moe=False
            if event=='battery cut trial': main=False
            if event=='gate and logic rails lost': auth=moe=rails=False
            if event=='rails recover': rails=True
            if event=='verified cold and released':
                assert rails and not main and not auth and not moe
                fresh=True
            if event=='new physical stroke' and fresh: auth=True
            retry=bool(opportunity and moe and auth and main and rails)
            if opportunity: assert retry==auto
            yield dict(case=label,us=when,challenge_event=event,rails=int(rails),old_demand=int(not fresh),
                    authorization=int(auth),TIM1_MOE=int(moe),main_path_trial=int(main),
                    retry_possible=int(retry),new_stroke=int(fresh))
