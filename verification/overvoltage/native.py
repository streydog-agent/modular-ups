"""#46. Ideal switched load rejection with native LM5170-Q1 OVPA.

Time in µs, C in µF, L in µH, R in kΩ, energy in µJ. No approval to run hardware.
See Native.md for the scope, component evidence and limits of this model.
"""
from argparse import ArgumentParser
import csv
from io import StringIO
from math import cos, exp, inf, sin, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
L, PERIOD = 11., 10.
BANKS = {'all': 557.6+2*31.36+6, 'C502_open': 2*31.36+6,
         'one_hybrid_open': 557.6+31.36+6, 'one_hybrid_only': 31.36+6,
         'ceramics_only': 6.}
# High threshold pin, low R519, typical internal pullup, ideal VINX switch.
R = 68.1*.999
PICKUP = 1.22*(1+3000/R)
TAU = .022*R*3000/(R+3000)
STOP = 5. + .12035


def crossing(fn, target, duration, rising):
    """First crossing of a monotone signal in this segment."""
    lo, hi = 0., duration
    for _ in range(40):
        mid = .5*(lo+hi)
        if (fn(mid) < target) == rising:
            lo = mid
        else:
            hi = mid
    return .5*(lo+hi)


def run(vin, peak, cap, phase, delay, start=50.1, pickup=PICKUP, tau=TAU):
    """At t=0 disconnect export. Keep the pre-event peak request until the chosen detector stops PWM."""
    on_time = PERIOD*(1-vin/start)
    clocks = [phase, phase+PERIOD/2]
    next_clock = [PERIOD-p for p in clocks]
    on = [p < on_time for p in clocks]
    amps = [peak-((on_time-p)*vin if p < on_time else (p-on_time)*(start-vin))/L
            for p in clocks]
    assert min(amps) >= 0 and peak >= vin*on_time/L  # CCM at initial condition
    initial = .5*L*sum(i*i for i in amps)
    voltage = filtered = start
    stamp = charge = 0.
    hit = stop = inf
    v25 = None
    while stamp < stop or max(amps) > 1e-9:
        assert stamp < 5000, 'unfinished injection'
        for k in range(2):
            if stamp+1e-9 >= next_clock[k]:
                next_clock[k] += PERIOD
                on[k] = True
            if stamp+1e-9 >= stop or amps[k] >= peak-1e-9:
                on[k] = False
        conducting = [k for k in range(2) if not on[k] and amps[k] > 1e-9]
        n = len(conducting)
        dt = min(next_clock)-stamp
        for k in range(2):
            if on[k]:
                dt = min(dt, (peak-amps[k])*L/vin)
        if stamp < stop-1e-9:
            dt = min(dt, stop-stamp)
        if stamp < 25-1e-9:
            dt = min(dt, 25-stamp)
        assert dt > 0
        # Exact lossless boost off-state solution. The n conducting legs have
        # identical slope until the first one reaches zero. Others charge linearly.
        w = sqrt(n/(cap*L))
        a = voltage-vin
        b = sum(amps[k] for k in conducting)/(cap*w) if n else 0.

        def dv(t):
            return a*(cos(w*t)-1)+b*sin(w*t)

        def di(t):
            return (b*(cos(w*t)-1)-a*sin(w*t))/(L*w)

        if n:
            first = min(amps[k] for k in conducting)
            # Voltage is nondecreasing until zero. Linear extrapolation at
            # initial slope bounds the first zero from above.
            dt = min(dt, first*L/a)
            if first+di(dt) < 0:
                dt = crossing(di, -first, dt, False)
        if hit == inf:
            # Continuous input-referred RC divider driven by the same waveform.
            s = tau*w
            u = (a-s*b)/(1+s*s)
            v = (b+s*a)/(1+s*s)
            def sense(t):
                if not tau:
                    return voltage+dv(t)
                return vin+u*cos(w*t)+v*sin(w*t)+(filtered-vin-u)*exp(-t/tau)
            if sense(dt) >= pickup:
                dt = crossing(sense, pickup, dt, True)
                hit = stamp+dt
                stop = hit+delay
            filtered = sense(dt)
        rise = dv(dt)
        charge += cap*rise
        for k in range(2):
            if on[k]:
                inc = vin*dt/L
                charge += (amps[k]+.5*inc)*dt
                amps[k] += inc
            elif k in conducting:
                amps[k] = max(0., amps[k]+di(dt))
            assert amps[k] <= peak+1e-7
        stamp += dt
        voltage += rise
        if abs(stamp-25) < 1e-8:
            v25 = voltage
    work = vin*charge
    gain = .5*cap*(voltage**2-start**2)
    assert abs(initial+work-gain) < 1.e-5
    assert hit < stop <= stamp+1e-8 and max(amps) < 1.e-8
    return dict(phase_us=phase, pickup_us=hit, PWM_stop_us=stop, extinction_us=stamp,
                at_25us_V=voltage if v25 is None else v25, final_V=voltage,
                initial_mJ=initial/1000, source_mJ=work/1000, gained_mJ=gain/1000)


def study():
    with (HERE.parent.parent/'electronics/Power/Netlist.csv').open() as f:
        fitted = {x['Ref']: x for x in csv.DictReader(f)}
    for ref, value in [('R519','68k1'),('C525','22p'),('L501','AGP2923-103KL 10uH'),('L502','AGP2923-103KL 10uH')]:
        assert fitted[ref]['Value'].startswith(value), ref
    for ref in ('C554','C555','C504','C509','C524'):
        assert fitted[ref]['Pin_nets'] == '1=HV_LOCAL 2=PGND'
    assert fitted['C502']['Pin_nets'] == '1=CAP_P 2=PGND'
    for ref in ('R580','R581'):
        assert fitted[ref]['Pin_nets']=='1=HV_LOCAL 2=CAP_P'
    for ref, node in [('D502','SW1'),('D602','SW2')]:
        assert fitted[ref]['Pin_nets']==f'1={node} 2=PGND'
    # Contrast the former independent imposed-current example with available work.
    with (HERE/'Passive.csv').open() as f:
        missed = next(r for r in csv.DictReader(f)
                      if r['case']=='missed' and float(r['leg1_A'])==25.22)
    assert float(missed['local_mJ']) > (L*25.22**2 + 31.5*2*25.22*25)/1000
    for vin in (24.,31.5):
        scale = 11.6797/2+vin*(1-vin/50.1)*PERIOD/(2*L)
        for name,peak,delay in [('command',scale,STOP),('IPK_trial',25.22,STOP),
                                ('late_trial',27.367369,STOP+5)]:
            for bank,cap in BANKS.items():
                traces = [run(vin,peak,cap,j*.05,delay) for j in range(100)]
                worst = max(traces,key=lambda x:x['final_V'])
                # Replay the same injection and phase samples with the proposed
                # external comparator. Ideal threshold plus a lumped stop latency.
                guard = max(run(vin, peak, cap, j*.05, 3., pickup=51.6, tau=0.)['final_V']
                            for j in range(100))
                # Independent charge-slope + post-crossing energy envelope.
                vh = PICKUP+2*peak*TAU/cap
                # After gate-off, Vin continues to do work. Each unilateral
                # current falls at least (PICKUP-vin)/L until extinction.
                tail = L*peak**2 * PICKUP/(PICKUP-vin)
                bound = sqrt(vh**2+2*(tail+vin*2*peak*delay)/cap)
                assert worst['final_V'] <= bound+1.e-8
                assert worst['final_V'] >= worst['at_25us_V']-1.e-8
                if bank == 'all':
                    assert min(x['pickup_us'] for x in traces)>25
                # Time at which this conditional energy bound reaches the fitted
                # hybrid rating. No 80 V parts remain in the ceramics-only trial.
                delay_to_80 = (.5*cap*(80**2-vh**2)-tail)/(2*vin*peak)
                yield dict(trial=name,vin_V=vin,peak_per_leg_A=peak,storage=bank,
                           effective_uF=cap,delay_us=delay,**worst,
                           coarse_difference_mV=1000*(worst['final_V']-
                               max(x['final_V'] for x in traces[::2])),
                           ideal_bound_V=bound,
                           bound_to_80V_us=delay_to_80 if bank!='ceramics_only' else '',
                           comparator_51p6V_3us_V=guard,status='MODEL_ONLY')


if __name__=='__main__':
    ap = ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group(required=True)
    modes.add_argument('--write',action='store_true')
    modes.add_argument('--check',action='store_true')
    args = ap.parse_args()
    if not __debug__:
        raise SystemExit('Assertions required')
    rows = list(study())
    assert len(rows)==30
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({k:f'{v:.6f}' if isinstance(v,float) else v for k,v in row.items()})
    path=HERE/'Native.csv'
    if args.write:
        path.write_text(out.getvalue())
    elif path.read_text()!=out.getvalue():
        raise SystemExit('Reconcile Native.csv with the model')
    print('30 cases × 100 phases × 2 detectors. Ideal switched model only. HOLD.')
