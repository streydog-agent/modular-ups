"""Offline #6/#7 sensitivities. Units V, A, µs, µH, µJ unless marked."""
import argparse
import csv
import io
from math import atan2, exp, pi, sqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'verification/magnetics'))
from winding import Curve, solve

RMIN, RMAX = .0048625, .0051375  # Peak.csv mounted trials in ohms
VIN, TVS, PERIOD = 31.5, 87.1, 10.


def read(name):
    with (ROOT / name).open(newline='') as src:
        return list(csv.DictReader(src))


def check_population():
    """Only the sites used here. Do not infer routing from a parts register."""
    base = read('electronics/Parts.csv')
    parts = {r['reference']: r['value'] for r in base
             if r['board'] == 'Power' and r['dnp'] == '0'}
    r501 = next(r for r in base if r['board'] == 'Control' and r['reference'] == 'R501')
    assert r501['value'].startswith('CSS4J-4026K-5L00F') and r501['dnp'] == '0'
    path = 'electronics/distribution/Assembly/'
    sites = set('R518 U501 D503 D504 D507 R591 R592 L501 L502 Q502 Q503 Q602 Q603 D502 D602'.split())
    for r in read(path + 'Population.csv'):
        assert (r['Project'], r['Ref']) != ('Control', 'R501')
        if r['Project'] == 'Power' and r['Ref'] in sites:
            parts[r['Ref']] = r['Variant'] if r['Compact_new'] == '3' else None
    for delta in ('BridgeDelta', 'SenseDelta'):
        for r in read(path + delta + '.csv'):
            assert (r['Board'], r['Ref']) != ('Control', 'R501')
            if r['Board'] == 'Power' and r['Ref'] in sites:
                parts[r['Ref']] = r['MPN'] if r['Compact_qty'] == '3' else None
    assert parts['R518'] == '76k8 0.1%' and parts['U501'] == 'LM5170QPHPRQ1'
    assert parts['D503'] == parts['D504'] == 'STPS30100ST'
    assert parts['D507'] == 'STTH8R04G-TR'
    pins = {r['Ref']: dict(s.split('=') for s in r['Pin_order'].split())
            for r in read('electronics/distribution/SharedStation/BridgePins.csv')}
    assert pins['U501']['30'] == '/BridgeCore/IPK'
    assert pins['D507']['3'] == pins['X99204']['1'] == '/LEG_H'
    assert pins['D507']['2'] == pins['X99204']['2'] == pins['U501']['6'] == '/HV_LOCAL'
    for n, b, csb, csa, lo in ((1, 5, '35', '36', '20'), (2, 6, '2', '1', '17')):
        assert parts[f'R59{n}'] == 'CSS4J-4026K-5L00F'
        assert parts[f'L50{n}'] == 'AGP2923-103KL'
        assert parts[f'Q{b}02'] == parts[f'Q{b}03'] == 'BSC035N10NS5ATMA1'
        assert parts[f'D{b}02'] == 'SMCJ54A-E3/57T'
        assert pins[f'R59{n}']['4'] == pins[f'L50{n}']['1']
        assert pins[f'L50{n}']['2'] == pins[f'D{b}02']['1'] == pins[f'Q{b}02']['5']
        assert pins[f'Q{b}03']['1'] == pins[f'L50{n}']['2']
        assert pins[f'Q{b}03']['5'] == '/LEG_H'
        assert pins[f'U992{n}0']['6'] == pins['U501'][lo]
        for tap, series, pin in (('2', 2, csb), ('3', 1, csa)):
            arm = pins[f'R{b}7{series}']
            assert pins[f'R59{n}'][tap] == arm['1'] and arm['2'] == pins['U501'][pin]


def thresholds():
    """Use only the CS-to-pin ratio. No additional amplifier gain error."""
    rows = read('verification/outer-loop/Peak.csv')
    values = {}
    for r in rows:
        k = int(r['corner'])
        ohm = float(r['R_ohm'])
        pin = ohm * (1 + k * .001) * (25 + .625*k) * 1e-6
        sense = {-1: RMAX*1000, 0: 5., 1: RMIN*1000}[k]
        gain = {-1: 38.5, 0: 48., 1: 62.25}[k]
        peak = pin * gain / sense
        assert abs(peak - float(r['peak_A'])) < 1e-7
        assert abs(ohm * 1.1e-6 / .005 - float(r['eq13_typical_A'])) < 1e-7
        values[ohm, k] = peak
    assert len(values) == 9
    return values[76800, 1]


def reversal(resistance):
    """First peak and first transfer maximum of an isolated two-capacitor loop."""
    h, l, inductance = 938e-6, 114.2e-6, 10e-6
    decay = resistance / (2*inductance)
    w = sqrt((1/h + 1/l)/inductance - decay**2)
    t = atan2(w, decay)/w
    peak = 29 * exp(-decay*t) / sqrt(inductance*(1/h + 1/l))
    lv = 24 + 29*h/(h+l)*(1 + exp(-decay*pi/w))
    return peak, t*1e6, lv


def calculate(late):
    check_population()
    env = {float(r['Lmin']): int(r['early_hits']) for r in
           read('verification/magnetics/Envelope.csv') if r['point'] == 'A_repeated'}
    assert env[8.1] == 16 and env[9.] == 0
    gate = next(r for r in read('verification/overvoltage/Gate.csv')
                if float(r['total_fast_ns']) == 220.55)
    assert gate['screen'] == 'refuse'
    # Physical onset of decline, then two alternative passive receivers.
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow('case L0_uH bias_scale pickup_A delay_ns peak_A Lpeak_uH '
                    'stored_mJ decay46_us to46_mJ decay87V1_us tvs_mJ '
                    'nH_to95V_10ns trip_to_zero46_A2us status'.split())
    for case, start, ns in [('old', 14.2, 180.), ('B1_adverse', 14.2, 220.55),
                            ('IPK_static', late, 0.), ('IPK_trial', late, 250.),
                            ('IPK_slow', late, 750.), ('old_clamp', 15., 0.)]:
        for curve in (Curve(8.1), Curve(9.), Curve(11.), Curve(9., .8)):
            current = float(curve.current(curve.moment(start) + VIN*ns/1000))
            flux = curve.moment(current)
            energy = curve.moment(current, 1)/1000
            integral = ((curve.moment(current, 2)-curve.moment(start, 2))/VIN
                        + curve.moment(current, 2)/(46-VIN))
            vals = [start, ns, current, curve.incremental(current), energy]
            for v in (46., TVS):
                vals.extend((flux/(v-VIN), energy*v/(v-VIN)))
            vals.extend(((95-TVS)*10/current, integral))
            writer.writerow([case, curve.l0, curve.shift or 'fixed',
                             *(f'{v:.6f}' for v in vals), 'HOLD'])
            if case == 'B1_adverse' and curve == Curve(8.1):
                assert current > 15
            if case == 'old_clamp' and curve == Curve(11.):
                assert round(vals[7], 2) == 2.97 and round(vals[8], 2) == 1.94
            if case == 'IPK_slow' and curve.shift:
                assert current > late + VIN*.75/8.1
    return buf.getvalue()


def recurring(peak):
    curve = Curve(9., .8)
    until_end = (curve.moment(29.6)-curve.moment(peak))/VIN
    print(f'Stuck low switch: shifted model ends after {until_end:.3f} us')
    assert until_end < 1.1
    for source in (24.375, 25., 25.625):
        gain = {24.375: 38.5, 25.: 48., 25.625: 62.25}[source]
        print(f'40 kohm exact, 5 mohm nominal, {source} uA: {source*.04*gain/5:.4f} A')
    print('Without IPK source corners, 76.8 kohm:',
          f'{1.92*.999*38.5/(RMAX*1000):.3f} to {1.92*1.001*62.25/(RMIN*1000):.3f} A')
    swing = VIN * (1 - VIN/46) * PERIOD/11
    for temp in (70, 100, 130):
        power = 4 * (170-temp)/100
        limit = swing/2 + sqrt(power/RMAX - swing**2/12)
        print(f'{temp} C terminal: {power:.2f} W, {sqrt(power/RMAX):.3f} A RMS, '
              f'{limit:.3f} A phase crest by shunt heating alone')
    phase = solve(Curve(11.), VIN, 46., PERIOD, peak - swing/2)
    rms = sqrt(phase.average(2))
    both = 2*phase.average()
    assert abs(phase.peak - peak) < 1e-9
    assert rms**2*RMIN > 1.6 and both**2*RMIN > 4
    print(f'Late repeated: {rms:.3f} A RMS, {rms**2*RMIN:.3f} W phase, '
          f'{both:.3f} A sum mean, >= {both**2*RMIN:.3f} W R501')
    pilot = solve(Curve(11.), 24., TVS, PERIOD, 2.25/2)
    watts = TVS*pilot.average(high=True)
    assert watts > 6.5 and pilot.peak < 14
    print(f'Open rectifier to TVS only: {pilot.peak:.3f} A, {pilot.rise:.3f} us rise, '
          f'{pilot.fall:.3f} us decay, {watts:.2f} W each')
    for r in (.05, .1, .2):
        peak, t, lv = reversal(r)
        assert peak > 60 and lv > 58
        print(f'Reverse at {r*1000:.0f} mOhm: {peak:.2f} A, {t:.2f} us, {lv:.2f} V')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    late = thresholds()
    result = calculate(late)
    recurring(late)
    out = HERE / 'Pulse.csv'
    if args.write:
        out.write_text(result)
    elif result != out.read_text():
        raise SystemExit('Pulse.csv differs')
    print('HOLD | no guaranteed hot pulse limit or IPK arrest time')
