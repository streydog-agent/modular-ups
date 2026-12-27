"""Two capacitor states and an analog differential receiver. No live interfaces.

All units SI except time arguments ending in us. The current clamp, slew and
plant support are explicit requirements. A separate stress calculation tests
what happens if limit acquisition is late. No SPICE device model is implied.
"""
from dataclasses import dataclass, replace
from itertools import product
from math import exp, sqrt

TRANSFER_W = 62.25005
BUS_DRAW = .020       # U91011 up to 18 mA + pickup, bleeds, instrumentation
AUX_COLD = .135       # separate from station guard
STATION = .075
BREAK = 50
# U91241 bridge. Convert a receiver uncertainty in volts at the power pins,
# including common-mode and ADC errors, rather than assuming ADC bits = volts.
SCALE = 48/201


def cpl(supply, series, watts):
    d = supply*supply-4*series*watts
    if d <= 0:
        raise ValueError('CPL point unavailable')
    return (supply+sqrt(d))/2


@dataclass(frozen=True)
class Case:
    label: str = 'installed'
    post: float = 24.
    cin: float = .001
    head: float = .030
    initial: float = 48.2
    esr: float = .020
    bus_esr: float = .020
    cold: float = .120
    run: float = .070
    series: float = 3.465
    watts: float = TRANSFER_W
    eta: float = .80
    gap_us: int = BREAK
    limit: float = 9.
    lag_us: int = 850
    tau_us: int = 1000
    support: float = 85.
    sense_us: int = 100
    error: float = .075
    supply: float = 5.
    aperture_us: int = 52
    start_us: int = 35     # sample to register + command
    gate_us: int = 350     # shaped turn-on before conduction
    ramp_us: int = 30      # acquisition of commanded current
    high_us: int = 1200    # bypass gate > witness
    variant: str = 'Cincon'
    failure: str = ''


def simulate(q, step=2., trace=None):
    """Use an algebraic pin solution, explicit midpoint and first-order receiver.

    The active support deadline, current limit and measured comparator bounds
    are input assumptions. Account for receiver saturation, one-shot expiry,
    sampling, bypass delay, full-load bypass and open-circuit refusal.
    """
    demand = q.watts/q.eta
    # Loaded first pilot. Raw head draw through 120 mOhm included, pilot
    # ramp over the common 35 mOhm and 75 mA station allowance.
    ec = cpl(q.post-.035*(12/(10.4*.6)+STATION)-q.cold*AUX_COLD,q.cold,demand)
    eb = q.initial
    cold_v = ec
    bus_r = q.bus_esr
    cap_r = q.esr
    total = q.run+bus_r
    limit = q.limit
    if q.failure == 'limiter_short':
        limit = 100.
    if q.failure == 'lost_feed':
        limit = 0.
    next_sample = q.aperture_us
    command = bypass = asserted = complete = None
    tmr_us = 0.
    held = 0
    peak_limiter = peak_series = peak_current = 0.
    peak_q = series_j = path_j = limit_j = 0.
    amp2s = 0.
    net = 0.
    min_bus = eb
    min_v = ec
    crossing = None
    pre = 0. if q.failure == 'weld' else q.series
    verdict = ''
    initial_j = (q.cin*ec**2+q.head*eb**2)/2
    floor = 9. if q.variant == 'Cincon' else 18.

    def delta_volts(actual):
        return min(q.supply-.050,max(.050,.1*q.supply+SCALE*(actual+q.error)))

    def solve(t, x, y):
        elapsed = t-q.gap_us
        boost = q.support/48.5*(1-exp(-max(0.,elapsed-q.lag_us)/q.tau_us))
        drive = boost-BUS_DRAW
        b = y + bus_r*drive
        # Equivalent bypass conductance uses a controlled current ramp.
        # Include I²R on the resistor during the transition by charging only
        # the part of branch current not flowing through the shunt.
        on = t-bypass if bypass is not None else -1
        fully = on >= q.ramp_us
        shunt = limit*max(0.,min(1.,on/q.ramp_us))
        active = limit*max(0.,min(1.,elapsed/5))
        # First check whether the specified current can actually be supplied.
        trial = cpl(x+cap_r*active,cap_r,demand)
        if b-total*active >= trial+pre*max(0.,active-shunt):
            amps, vin = active, trial
        else:
            # No source credit through a diode after current changes sign.
            r = 1/(1/total+1/cap_r)
            vin = cpl(r*(x/cap_r + b/total),r,demand)
            amps = (b-vin)/total
            if not fully and amps>shunt and pre:
                r = 1/(1/(total+pre)+1/cap_r)
                vin = cpl(r*(x/cap_r+(b+pre*shunt)/(total+pre)),r,demand)
                amps = (b+pre*shunt-vin)/(total+pre)
            if amps < 0:
                amps, vin = 0., cpl(x,cap_r,demand)
        return drive, vin, b-bus_r*amps, amps, amps-demand/vin, max(0.,amps-shunt)

    t = 0.
    filtered = delta_volts(eb-ec)
    next_trace = 0.
    start = 0.
    while t <= 20000:
        drive, vin, bus, amps, ic, through = solve(t,ec,eb)
        vdiff = bus-vin
        marker = ''
        min_v = min(min_v,vin)
        min_bus = min(min_bus,bus)
        peak_current = max(peak_current,amps)
        peak_series = max(peak_series,pre*through**2)
        ve = max(0.,vdiff-q.run*amps-pre*through)
        peak_limiter = max(peak_limiter,amps*ve)
        peak_q = max(peak_q,pre*through*(amps-through))
        if t >= q.gap_us and crossing is None and amps > .05:
            crossing = t
        if t >= next_sample-1e-6:
            # Match sequence.c. Challenges substitute a stuck level or an open.
            k = round(t/q.aperture_us)
            next_sample += q.aperture_us
            corrected = (filtered-.1*q.supply)/SCALE
            if k>=3 and command is None:
                if amps < .05:
                    verdict = 'feed absent'
                elif pre*through <= .28:
                    verdict = 'missing resistor drop'
                elif q.failure == 'delta_low':
                    verdict = 'early low'
                elif k > 145:
                    verdict = 'make timeout'
                elif corrected <= 11.1 and q.failure!='delta_high':
                    if corrected < 10.38 or not 2.55 <= amps <= 4.00:
                        verdict = 'bypass window'
                    else:
                        if (corrected-q.error+.16)*SCALE+.1*q.supply > q.supply*18.7/28.7-.010:
                            verdict = 'hardware coarse veto'
                        command = t+q.start_us
                        bypass = command + q.gate_us if q.failure!='failed_bypass' else None
                        start = t
                        marker = 'bypass_order'
            if command is not None and t-start>114*q.aperture_us and complete is None:
                verdict = 'bypass timeout'
            if (command is not None and complete is None and t-start>=60*q.aperture_us
                    and pre*through<=.26 and -.100<=corrected<=.215 and .45<=amps<=2.31):
                held += 1
            else:
                held = 0
            if held == 5:
                # Hardware gate proof must precede the confirm edge. Early
                # confirmation cannot set R_VALID_INT and is terminal.
                if t < command+q.high_us or (corrected-q.error+.16)*SCALE+.1*q.supply > q.supply*10/83.2-.006:
                    verdict = 'premature confirm'
                else:
                    complete = t
                    marker = 'confirm'
        if command is not None and asserted is None and t>=command+q.high_us:
            if pre*through <= .27:
                asserted = t
                marker = 'gate_and_drop'
        if tmr_us > 1980:
            verdict = 'limit timeout'
        if t>9650 and asserted is None:
            verdict = 'step expiry'
        if t>16343 and complete is None:
            verdict = 'overlap expiry'
        if amps > 11.0001:
            verdict = 'peak current'
        if vin<floor or vin>75.:
            verdict = 'input window'
        elif bus<46. or bus>50.:
            verdict = 'bus window'
        if complete is not None and (abs(vdiff)>.30 or not -.10<=corrected<=.215):
            verdict = 'loaded drop'
        if trace is not None and (t>=next_trace or marker or verdict or t==20000.):
            next_trace = t + (5 if t<100 else 10 if bypass and -50<t-bypass<200 else 100)
            trace.append(dict(case=q.label,t_us=t,primary_V=vin,internal_primary_V=ec,
                bus_V=bus,internal_bus_V=eb,feeder_A=amps,R91206_A=through,cap_A=ic,
                support_A=drive+BUS_DRAW,drop_V=vdiff,receiver_V=filtered,
                R91206_W=pre*through**2,Q91206_W=pre*through*(amps-through),
                limiter_W=amps*ve,limit_us=tmr_us,event=verdict or marker or 'sample'))
        if t>=20000 or verdict:
            break
        h = min(step,.5) if t<q.gap_us+10 or (bypass and abs(t-bypass)<q.ramp_us+5) else step
        h = min(h,20000-t,next_sample-t)
        dt = h*1e-6
        d,v,b,a,i,r = solve(t+h/2,ec+dt*.5*ic/q.cin,eb+dt*.5*(drive-amps)/q.head)
        ec += dt*i/q.cin
        eb += dt*(d-a)/q.head
        dv = b-v
        dissipated = a*dv
        series_j += dt*r*r*pre
        path_j += dt*dissipated
        amp2s += dt*a*a
        limit_j += dt*a*max(0.,dv-q.run*a-pre*r)
        net += dt*(b*d-dissipated-cap_r*i*i-bus_r*(d-a)**2-demand)
        filtered += (delta_volts(dv)-filtered)*(1-exp(-h/q.sense_us))
        if a >= limit*.999 and a>0:
            tmr_us += h
        t += h
    if complete is None and not verdict:
        verdict = 'no proof'
    # Conservative sustained reserve at a low pin voltage.
    margin = q.support/48.5-BUS_DRAW-demand/45.7
    if margin<=0 and not verdict:
        verdict = 'recovery reserve'
    settle = None
    if not verdict and margin>0:
        settle = .020+(q.head*max(0.,48.05-eb)+q.cin*max(0.,48.05-ec))/margin
    balance = (q.cin*ec**2+q.head*eb**2)/2-initial_j-net
    assert abs(balance) < 5e-4, balance
    return dict(case=q.label,variant=q.variant,post_V=q.post,cold_V=cold_v,
        cin_uF=q.cin*1e6,bank_mF=q.head*1e3,primary_ESR_mohm=cap_r*1e3,head_V=q.initial,
        loop_mohm=q.run*1e3,series_ohm=pre,ILIM_A=limit,load_W=q.watts,eta=q.eta,
        support_W=q.support,lag_us=q.lag_us,tau_us=q.tau_us,gap_us=q.gap_us,
        SYS5_V=q.supply,receiver_us=q.sense_us,error_V=q.error,sample_us=q.aperture_us,
        gate_us=q.gate_us,ramp_us=q.ramp_us,enhance_us=q.high_us,
        min_input_V=min_v,min_bus_V=min_bus,peak_A=peak_current,I2t_A2s=amp2s,
        R91206_peak_W=peak_series,R91206_J=series_j,Q91206_peak_W=peak_q,
        Q91209_peak_W=peak_limiter,Q91209_J=limit_j,path_J=path_j,
        limiting_us=tmr_us,bypass_order_us=command,bypass_proved_us=asserted,
        within_300mV_us=complete,final_drop_V=vdiff,recovery_A=margin,
        to_48V_upper_ms=None if settle is None else settle*1000,
        energy_error_uJ=balance*1e6,result=verdict or 'inside_trial')



def grid():
    for v, c, h, amp, ohm, corner in product((24.,29.2),(.00047,.001),
                                       (.030,.058752),(9.,11.),(3.135,3.465),
                                       ('fast','slow','late','light')):
        q = Case(label='H_'+corner,post=v,cin=c,head=h,series=ohm,limit=amp)
        if corner == 'fast':
            q = replace(q,initial=48.4,error=-.075,supply=4.94,sense_us=60,
                        aperture_us=47,start_us=10,gate_us=200,ramp_us=15,high_us=850)
        if corner == 'slow':
            q = replace(q,initial=48.4,supply=5.06,sense_us=140,aperture_us=53,
                        gate_us=450,ramp_us=45,high_us=1850)
        if corner == 'late':
            q = replace(q,lag_us=2000,tau_us=2214,supply=5.06,esr=.035)
        if corner == 'light':
            q = replace(q,supply=4.94,esr=.010,run=.035,watts=54.,error=-.075,
                        aperture_us=47,sense_us=60)
        yield q


def stories():
    q = Case()
    yield replace(q,label='nominal',post=26.4,cin=.00072,head=.0408,initial=48.3,
                  run=.050,cold=.100,series=3.3,limit=10.,error=0.,aperture_us=50)
    yield replace(q,label='low_C',cin=.00047,esr=.035)
    yield replace(q,label='slow_H',supply=5.06,sense_us=140,aperture_us=53,
                  gate_us=450,ramp_us=45,high_us=1850)
    yield replace(q,label='legacy_L',post=11.,cin=.00047,esr=.035)
    yield replace(q,label='legacy_11V_stall',post=11.,cin=.001)
    yield replace(q,label='unretired_primary',cin=.0014,lag_us=2000,tau_us=2214)
    yield replace(q,label='bank_loss',head=.015,lag_us=10000,tau_us=2214)
    yield replace(q,label='aged_contacts',run=.150)
    yield replace(q,label='measurement',error=.350)
    yield replace(q,label='cold_support',variant='UWE',eta=.75)
    yield replace(q,label='support_revision',variant='UWE',eta=.75,support=92.)
    yield replace(q,label='UWE_fast',variant='UWE',eta=.75,support=92.,cin=.00047,
                  post=29.2,series=3.135,limit=11.)
    for name in ('delta_low','delta_high','failed_bypass','lost_feed','weld','limiter_short'):
        yield replace(q,label=name,failure=name)


def results():
    records = []
    cases = list(grid())
    sweeps = [simulate(q,step=4.) for q in cases]
    assert len(sweeps)==128
    assert all(r['result']=='inside_trial' for r in sweeps),next(
        r for r in sweeps if r['result']!='inside_trial')
    assert max(r['within_300mV_us'] for r in sweeps)<20000
    checks = []
    for q in stories():
        item = simulate(q,trace=records)
        sweeps.append(item)
        if q.label in ('nominal','low_C','slow_H','support_revision'):
            fine = simulate(q,step=.5)
            for field,bound in (('min_bus_V',.004),('min_input_V',.004),('R91206_J',.004),
                                ('Q91209_J',.004),('peak_A',.20),('limiting_us',10)):
                diff = abs(item[field]-fine[field])
                checks.append(dict(case=q.label,field=field,at_2us=item[field],
                                   at_half_us=fine[field],delta=diff,bound=bound))
                assert diff <= bound,(q.label,field,diff)
    adverse = {r['case']:r['result'] for r in sweeps}
    assert all(adverse[k]!='inside_trial' for k in
        ('cold_support','legacy_L','aged_contacts','measurement','legacy_11V_stall'))
    assert all(adverse[q.label]!='inside_trial' for q in stories() if q.failure)
    return {'Sweep':sweeps,'Trace':records,'Numerics':checks}
