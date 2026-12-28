#!/usr/bin/env python3
"""Re-run B2/B3 adverse phase cases and C1 component trials. No authority."""
import argparse
import csv
import io
import math
import sys
from itertools import product
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'storage'), str(HERE.parents[1]/'magnetics')]
import surge
from winding import Curve, solve

# A, microseconds, microfarads, microhenries, volts, ohms, microjoules.
# 0.1% arm sensitivity and the inherited installed shunt challenge, NOT ratings.
SHUNT = .001
HOT = 1.0275
COLD = .9725
# ST DocID026556 Rev 2, Table 4. VRM, VBR min/max, 8/20 and 10/1000
# dynamic resistances, max tempco and 10/1000 test current.
LDP = {39: (33., 36.7, 40.5, .024, .129, .001, 85.),
       35: (30., 33.3, 36.9, .020, .091, .00099, 95.),
       33: (28., 31.1, 34.3, .017, .075, .00098, 110.)}


def read(name):
    with (HERE.parent/name).open() as f:
        return list(csv.DictReader(f))


def compare():
    """Retain the previous failures with direct B3 solver and published results."""
    w = surge.welded()
    old = read('storage/Weld.csv')[1]
    assert abs(w['peak_A'] - float(old['peak_A'])) < .00001
    assert abs(w['shunt_5_V']-.574419) < .000001 and w['five_mohm_above300_us'] > 258.
    r = surge.back('B3', 55.1, 0., surge.CL, surge.CH, 44.55, .1419, .036)
    assert abs(r['LV_max_V'] - 63.291738) < .00001 and r['pin_1_with_L_V'] < .243
    assert r['pin_2_with_L_V'] > .47
    two = surge.back('B3', 55.1, 26.8, surge.CL, surge.CH, 36.7, .024)
    assert two['pin_2_with_L_V'] > .317
    # 2.37 mOhm would give 10 mV at the 4.219 A commanded mean.
    assert (.300-.003*r['slew_A_us'])/r['peak_A'] < .010/(540/128)
    for label, leg, lag in [('5 mOhm', 8.1, 9.), ('1 mOhm', 8.1, 9.),
                            ('front delay', 8.1, 12.), ('late WD', 8.1, 281.906),
                            ('lower L', 6.5, 12.), ('stress only', 3., 281.906)]:
        x = w if label == '5 mOhm' else surge.welded(rw=.012, lag=lag, leg=leg)
        ms = 5. if label == '5 mOhm' else 1.
        v = x['pin_5_with_L_V' if ms == 5. else 'pin_1_with_L_V']
        yield dict(case=label, R_mOhm=ms, L_uH=leg, delay_us=lag, cut_us=x['cut_us'],
                   end_us=x['end_us'], peak_A=x['peak_A'], D501_peak_A=x['D501_pk_A'],
                   sense_mV=x['peak_A']*ms*HOT, with_ESL_mV=v*1000, margin_mV=300.-v*1000,
                   prior_5_mOhm_above_300_us=x['five_mohm_above300_us'],
                   winding_A2s=x['winding_A2s'], shunt_mJ=x['winding_A2s']*ms*HOT)


def reverse(part, temp, lv, cl, leg=8.1, circuit=.036, dt=.04):
    """Independent midpoint integration to winding zero, including shunt energy.

    Reverse-positive I here means current from HV_LOCAL into the input store.
    The extra RC state is a nominal 2 x 1 ohm / 470 nF differential filter.
    No diode clamp or active drive credit at the sense pins. A trial low L is
    a stress, not a claim to know core behavior past the published bias points.
    """
    vr, vmin, vmax, fast, slow, tc, test = LDP[part]
    factor = 1.+tc*(temp-25.)
    knee, rd = (vmin, fast) if temp == 25 else (factor*vmax, factor*slow)
    h, l, ch = 55.1, lv, surge.CH
    high = lv
    i = peak = shunt = slew = heat = loss = i2t = active = filt = filt_max = 0.
    # Use each corner from a common initial condition, including a discharged tank.
    for n in range(round(5000/dt)):
        di = (h-l-circuit*i)/leg
        mid = i+.5*dt*di
        top = h-.5*dt*i/ch
        low = l+.5*dt*(i-max(0., (l-knee)/rd))/cl
        d = (top-low-circuit*mid)/leg
        load = max(0., (low-knee)/rd)
        i += dt*d
        h -= dt*mid/ch
        l += dt*(mid-load)/cl
        filt += (SHUNT*HOT*mid+.003*d-filt)*(-math.expm1(-dt/.94))
        filt_max = max(filt_max, abs(filt))
        high = max(high, l)
        peak, slew = max(peak, mid), max(slew, abs(di))
        shunt = max(shunt, load)
        heat += dt*low*load
        active += dt*(load > test)
        i2t += dt*mid*mid*1.e-6
        loss += dt*circuit*mid*mid
        if i < .001 and peak > 1.:
            break
    assert i < .001
    residual = (ch*(55.1**2-h*h)+cl*(lv*lv-l*l)-leg*i*i)/2.-loss-heat
    assert abs(residual) < 2., residual
    # Remaining excess of the tank over the knee is also charged to the TVS.
    heat += cl*max(0., l*l-knee*knee)/2
    demand = peak*SHUNT*HOT+.003*slew
    return dict(part=f'LDP01-{part}AY', case='low knee' if temp == 25 else 'high knee',
                Tj_C=temp, standoff_room_V=vr-26.8, initial_LV_V=lv, tank_uF=cl, L_uH=leg,
                series_ohm=circuit, LV_peak_V=high, worst_pin_V=high+demand,
                room_to_60_V=60-high-demand, phase_peak_A=-peak, slew_A_us=slew,
                differential_mV=1000*demand, filtered_mV=1000*filt_max,
                ESL_for_300_nH=(.300-peak*SHUNT*HOT)*1000/slew, zero_us=(n+1)*dt,
                TVS_peak_A=shunt, above_10_1000_test_us=active, TVS_J=heat*1.e-6,
                shunt_mJ=i2t*HOT, balance_uJ=residual)


def stress():
    for part in (39, 35, 33):
        for temp in (25, 125, 175):
            x = reverse(part, temp, 0., surge.CL)
            if part == 39 and temp == 125:
                assert abs(x['LV_peak_V']-63.291738) < .0001
            if part == 35:
                y = reverse(part, temp, 0., surge.CL, dt=.02)
                for k in ('LV_peak_V', 'filtered_mV', 'differential_mV', 'TVS_peak_A'):
                    assert abs(x[k]-y[k]) < .001
                assert x['room_to_60_V'] > 1. and x['differential_mV'] < 251.
                assert x['above_10_1000_test_us'] > 0.
            yield x
    for temp, (lv, cap, leg, r) in product((25, 125), [
            (26.8, surge.CL, 8.1, .036), (0., 63.72, 8.1, .036),
            (0., surge.CL, 6.5, .036), (0., surge.CL, 3., .036),
            (0., surge.CL, 8.1, .012), (0., surge.CL, 3., .012)]):
        x = reverse(35, temp, lv, cap, leg, r)
        if leg == 3.:
            assert x['differential_mV'] > 300.
        yield x


def commands():
    # The timer and previous 100 kHz command have the same count per amp
    # ONLY after changing both the sense element and the timer period.
    for label, count, period in [('off', 0, 8000), ('one tick', 1, 8000), ('cold', 16, 8000),
                                 ('handoff', 68, 8000), ('pilot', 160, 8000), ('rise', 300, 8000),
                                 ('ceiling', 540, 8000), ('old count', 1568, 8000),
                                 ('old waveform', 1568, 1600), ('stuck', 8000, 8000)]:
        duty = count/period
        tau = 100e3*9.1e-9*1.e6
        t = period/160.
        high = 3.125*math.expm1(-t*duty/tau)/math.expm1(-t/tau)
        low = high*math.exp(-t*(1.-duty)/tau)
        mean = 125.*duty
        if period == 8000:
            assert abs(mean-count/64.) < 1.e-9
        assert low <= 3.125*duty+1.e-12 and high >= 3.125*duty-1.e-12
        assert (mean > 540/64.) == (count > 540)
        yield dict(case=label, count=count, period=period, high_ns=6.25*count,
                   ISETA_min_mV=1000*low, ISETA_max_mV=1000*high, combined_A=mean,
                   equal_leg_mV=mean/2., one_percent_uV=mean*5.,
                   mean_ge_10mV=int(mean/2. >= 10.),
                   reject_width=int(period != 8000 or count > 540))


def ipk():
    # B1 hot differential inductance sensitivity. Never extrapolate that
    # curve above the last shifted datum. The constant-L faults above are
    # voltage/current demand challenges with no assumed operational region.
    curve = Curve(9., .80)
    maximum = curve.moment(29.6)
    for name, ohms in [('old', 76800.), ('TI point', 40000.), ('scaled', 15360.),
                       ('E96', 15000.), ('lower', 13700.)]:
        early = ohms*.999*24.375e-6*38.5/HOT
        late = ohms*1.001*25.625e-6*62.25/COLD
        for path, threshold in [('native', late), ('independent', 17.118652)]:
            budget = ((maximum-curve.moment(threshold))/26.8 if threshold <= 29.6 else None)

            def delayed(us):
                if budget is None or us > budget:
                    return ''
                return float(curve.current(curve.moment(threshold)+26.8*us))

            yield dict(case=name, R518_ohm=ohms, equation_13_A=ohms*.0011,
                       typical_extrap_A=ohms*.0012, early_extrap_A=early, late_extrap_A=late,
                       path=path, threshold_A=threshold, trial_budget_us=budget or '',
                       after_0p75us_A=delayed(.75), after_2us_A=delayed(2.),
                       after_3us_A=delayed(3.))


def crossing(start, slope, time, measured, esl, tau):
    # For x(t)=i(t)+Lsh/Rsh*di/dt and tau*y'+y=x the exact solution
    # is y=i+(Lsh/Rsh-tau)*di/dt + exponential correction, here in A.
    delta = (esl-tau)*slope
    return start+slope*time+delta+(measured-start-delta)*math.exp(-time/tau)


def tracking():
    # Triangular current spanning DCM. Use the high sampled application
    # challenge, then test a legal pilot, single-leg redistribution and a
    # wrong command. Use true current as the reference at zero crossing.
    for label, mean in [('ceiling', 540/64*1.01*.525), ('pilot', 160/64*.525),
                        ('first', 16/64*.525), ('one leg', 540/64*1.01),
                        ('old count', 1568/64*.525)]:
        pulse = solve(Curve(8.1), 26.8, 55.1, 10.05056, mean)
        up, down = 26.8/8.1, (26.8-55.1)/8.1
        pk = pulse.peak
        for esl, cap in [(.2, 470.), (.94, 470.), (1., 470.), (3., 470.),
                         (3., 100.), (3., 1500.), (.2, 1500.)]:
            tau = .002*cap
            current = pulse.valley
            for _ in range(12):
                seen = crossing(pulse.valley, up, pulse.rise, current, esl, tau)
                end = crossing(pk, down, pulse.fall, seen, esl, tau)
                current = end*math.exp(-pulse.idle/tau)
            # Extrapolate the OFF ramp until sensed zero, without body clamp.
            # The physical controller may enter emulation instead.
            a, b = 0., pulse.fall+15.
            for _ in range(45):
                m = (a+b)/2.
                if crossing(pk, down, m, seen, esl, tau) > 0.:
                    a = m
                else:
                    b = m
            zero = pk+down*b
            if label == 'ceiling' and esl == .94:
                assert abs(zero) < 1.e-8 and abs(seen-pk) < 1.e-8
            if label == 'ceiling' and esl == 3. and cap == 100.:
                assert seen > 15.902421
            yield dict(case=label, leg_mean_A=mean, crest_A=pk, RMS_A=math.sqrt(pulse.average(2)),
                       shunt_W=pulse.average(2)*SHUNT*HOT, Lsh_nH=esl, C_nF=cap,
                       required_C_nF=esl*500., sensed_at_crest_A=seen,
                       at_sensed_zero_A=zero if pulse.idle > 0. else '',
                       before_native_early_A=15000*.999*24.375e-6*38.5/HOT-seen,
                       before_independent_early_A=15.902421-seen)


def startup():
    rows = read('stability/FirstPulse.csv')
    for res in rows:
        if res['case'] != 'cold 80 mOhm' or res['gap_V'] not in ('0.750000', '2.255453'):
            continue
        # Compare the actual two voltages, never infer local D503 headroom
        # from a post-bank deficit. Rounding is part of the limit.
        yield dict(case='B6 '+res['gap_V'], skip_V=res['skip_diode_V'], raw_A=res['raw_pk_A'],
                   export_A=res['branch_pk_A'], delta_HV_LV_V='', error_V='', diode_min_V='',
                   demag_V='', slope_A_us='', refuse_if_nonpositive='unknown')
    for delta, err, diode in [(-.75, 0., .25), (-.10, .16, .25),
                              (.10, .16, 0.), (.20, .16, 0.), (.20, .25, 0.)]:
        margin = delta+diode-err
        yield dict(case='local launch', skip_V='', raw_A='', export_A='', delta_HV_LV_V=delta,
                   error_V=err, diode_min_V=diode, demag_V=margin, slope_A_us=-margin/8.1,
                   refuse_if_nonpositive=int(margin <= 0.))


def availability():
    """Re-use B2's isolated B1 hot power solution, changing the physical losses."""
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location('b2', HERE.parent/'protection/check.py')
    b2 = module_from_spec(spec)
    spec.loader.exec_module(b2)
    b2.apply_b2()
    b = b2.b1
    b.PHASE_R = SHUNT*HOT
    base = b.charge_legs
    ref = next(x for x in read('stability/Power.csv') if x['case'] == 'B7 adverse')
    assert abs(b.PRIMARY[True]-float(ref['aux12_leader_W'])) < 1.e-6
    for name, leak, barrier, reverse_loss in [('B6', 0., False, 0.),
                                               ('D501 D506', .0201, False, 0.),
                                               ('added barrier', .0201, True, 0.),
                                               ('barrier hot', .0201, True, 1.4)]:
        def adapt(lv, hv, main, output, stress):
            args = base(lv, hv, main, output, stress)
            _, _, rect, low, high, _, _ = args
            low['input_clamps'] = 26.8*leak
            high['extra'] = .475*output+.006*rect.ms+reverse_loss if barrier else 0.
            return args

        b.charge_legs = adapt
        b.solve.cache_clear()
        def card(leader, post, gain):
            return b.solve(post, 540/64*gain, leader, ripple=.60, branch_contact=.010+.110-.0970575)

        a = [card(leader, 25.9, .99) for leader in [True, False, False]]
        z = card(True, 26.8, 1.01)
        generation = sum(x['net'] for x in a)
        room = generation-float(ref['trunk_W'])-float(ref['required_W'])
        if name == 'B6':
            assert abs(room-float(ref['headroom_DC_W'])) < 2.e-6
        if name == 'barrier hot':
            assert room < 0.
        yield dict(case=name, per_board_clamps_W=z['base']['input_clamps_W'],
                   D503_mean_A=z['rect'].avg, D503_rms_A=z['rect'].rms,
                   per_board_series_W=z['base']['extra_W'], hot_leader_W=z['loss'],
                   R591_W=z['base']['R591_W'], R592_W=z['base']['R592_W'],
                   low_three_W=generation, room_DC_W=room)
    b.charge_legs = base
    b.solve.cache_clear()


def veto():
    """Test cancellation, saturated monitor outputs and loss of one path."""
    # Limits from B2 with the revised 1 mOhm / A3 product unchanged.
    hi, lo = read('protection/Thresholds.csv')[:2]
    assert hi['path'] == 'leg positive' and lo['path'] == 'leg reverse'
    for name, leg1, leg2, open1, open2, healthy, width in [
            ('idle', 0., 0., False, False, True, 0.),
            ('normal crest', 12.37, 0., False, False, True, 0.),
            ('circulation', 12., -12., False, False, True, 4.),
            ('common pad blind', 12., -12., False, True, True, 4.),
            ('single filter open', 22., 0., False, False, True, .4),
            ('pickup reports zero', 22., 0., True, False, True, 4.),
            ('strong reverse', -215.94, 0., False, False, True, 20.),
            ('loss of SYS5', 22., 0., False, False, False, 4.)]:
        one = 0. if open1 else leg1
        two = 0. if open2 else leg2
        # Stuck neutral is one possible failed indication. An actual
        # floating Kelvin node cannot be assigned this value as a bound.
        gross = (max(one, two) > float(hi['signed_max_A'])
                 or min(one, two) < float(lo['signed_min_A']))
        flag = healthy and gross
        direct = not healthy or flag
        filt = flag and width >= 2.
        voltage = [1.25+.05*i for i in (one, two)]
        if name == 'common pad blind':
            assert not direct and leg1+leg2 == 0.
        if name == 'single filter open':
            assert direct and not filt
        yield dict(case=name, leg1_A=leg1, leg2_A=leg2, net_A=leg1+leg2, SYS5=int(healthy),
                   INA1_demand_V=voltage[0] if healthy else '', INA2_demand_V=voltage[1] if healthy else '',
                   in_linear_band=int(healthy and min(voltage) > .05 and max(voltage) < 4.8),
                   fault_pulse_us=width, nFAULT_2us_trial=int(filt), demand_direct_stop=int(direct))


def gate():
    """Compare asynchronous veto with a restartable level permission."""
    for case, width, has_veto, stale in [
            ('short pulse', .4, True, False), ('long pulse', 4., True, False),
            ('missed transient', .4, False, False), ('level rearm', 4., True, True)]:
        active = False
        native_armed = False
        previous = False
        for event, wake, permitted, uvlo, new_session in [
                ('cold low', False, True, True, True), ('stroke', True, True, True, True),
                ('trip', True, False, True, False), ('restored', True, True, True, False),
                ('UVLO loss', True, True, False, False), ('old demand', True, True, True, False),
                ('manual lockout', False, False, False, False),
                ('proved reset', False, True, True, True), ('new stroke', True, True, True, True)]:
            if not uvlo:
                native_armed = False
            elif event == 'trip' and width >= 2.:
                native_armed = False
            elif event in ('stroke', 'old demand', 'new stroke'):
                native_armed = True
            if not permitted and has_veto:
                active = False
            elif permitted and ((new_session and wake and not previous) or (stale and wake)):
                active = True
            previous = wake
            running = active and native_armed
            if event == 'old demand':
                assert running == (not has_veto or stale)
            if event in ('stroke', 'new stroke'):
                assert running
            yield dict(case=case, event=event, fault_us=width, native_trial=int(native_armed),
                       local_trial=int(active), drive_if_other_proofs_true=int(running))


def guards():
    # LTC6993-1 DIVCODE and SET, cold mechanical timing sensitivities.
    for name, code, set_k, required in [('local', 5, 402., 240.),
                                        ('old bank', 7, 100., 5500.),
                                        ('revised bank', 7, 150., 5500.),
                                        ('slope', 5, 174., 90.)]:
        time_ms = 8**code * set_k/50/1000
        early = time_ms*.99*.97*.989
        late = time_ms*1.01*1.03*1.011
        assert (early < required) == (name == 'old bank')
        yield dict(case=name, DIVCODE=code, SET_k=set_k, nominal_ms=time_ms,
                   short_ms=early, long_ms=late, required_ms=required,
                   room_ms=early-required, resistor_1_fault_J=26.8**2/(3.9*.95)*late/1000
                   if name in ('old bank', 'revised bank', 'slope') else '')


def sync_loss():
    # From a loss of zero detection with an already shorted D503 or D507.
    # Constant terminal differential and no resistive relief through the
    # instant of gate release. An intact blocking pair forbids this path.
    for lv in (25.9, 0.):
        for delay in (.75, 2., 3.1, 5., 10.05056):
            differential = 55.1-lv
            initial = 3.210144
            curve = Curve(9., .80)
            budget = (curve.moment(29.6)-curve.moment(initial))/differential
            flux = differential*delay+curve.moment(initial)
            peak = float(curve.current(flux)) if delay <= budget else None
            yield dict(LV_V=lv, HV_V=55.1, after_late_trip_us=delay, late_reverse_A=-initial,
                       hot_trial_budget_us=budget, phase_if_in_trial_A=-peak if peak else '',
                       on_supply_8p1uH_reverse_A=-(initial+differential*delay/8.1),
                       beyond_bias_trial=int(peak is None))


def produce(rows):
    rows = list(rows)
    assert rows and all(list(row) == list(rows[0]) for row in rows)
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator='\n')
    out.writerow([*rows[0], 'clearance'])
    for row in rows:
        def cell(n):
            if isinstance(n, float):
                assert math.isfinite(n)
                return f'{n:.6f}' if abs(n) >= .5e-6 else '0.000000'
            return n
        out.writerow([*map(cell, row.values()), 'HOLD'])
    return buf.getvalue(), len(rows)


def main():
    parser = argparse.ArgumentParser()
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--check', action='store_true')
    choice.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for label, fn in [('Weld', compare), ('Reverse', stress), ('Command', commands),
                      ('IPK', ipk), ('Tracking', tracking), ('Launch', startup),
                      ('Veto', veto), ('Heat', availability), ('Rearm', gate),
                      ('Timers', guards), ('Upper', sync_loss)]:
        data, n = produce(fn())
        path = HERE/(label+'.csv')
        if args.write:
            path.write_text(data)
        elif data != path.read_text():
            raise SystemExit('stale '+str(path))
        print(f'{label} {n} trajectories or sensitivities. HOLD')


if __name__ == '__main__':
    main()
