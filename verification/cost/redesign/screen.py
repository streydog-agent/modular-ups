"""Independent #86 trial arithmetic. Engineering HOLD even for positive margins."""
from cmath import exp
from itertools import product
from math import exp as decay, hypot, pi, sqrt

from architecture import table

PROBE_5 = .055              # per station, additional S3. No moving-monitor saving yet
DRIVE_5 = .015 * 2          # two new floating drivers, pending hot current characterization
LED_5 = .007                # each NC PhotoMOS, electrical trial
PLUS_5 = PROBE_5 + DRIVE_5 + LED_5
SET12 = 12 - 60.45 / (998 + 10.2)
MIN12 = SET12 - .539 - .002
M = .0025                   # independent installed ratio-arm envelope
ARM_MAX = (1 + M) / (1 - M)
ARM_MIN = 1 / ARM_MAX


def rounded(values):
    return [f'{x:.6f}' if isinstance(x, float) else x for x in values]


def report(fields, rows):
    return fields, [rounded(r) for r in rows]


def ratio(top, bottom, ref, tol, bias):
    return ((ref - tol) * (1 + top / bottom * ARM_MIN) - top * (1 + M) * bias,
            (ref + tol) * (1 + top / bottom * ARM_MAX) + top * (1 + M) * bias)


def high_root(v, r, w):
    assert v * v > 4 * r * w
    return (v + sqrt(v * v - 4 * r * w)) / 2


def rails():
    rows, limits = [], []
    uv = ratio(24000, 10000, 3, 3 * .002 + .006, 0)
    ov = ratio(26200, 10000, 3, 3 * .002 + .006, 0)
    bus = ratio(158600, 10000, 3, 3 * .002 + .008, 0)
    for tag, (low, high) in [('U8200_UV', uv), ('U8200_OV', ov), ('U2104_bus', bus)]:
        limits.append([tag, 'all', low, high, 'V'])
    assert 9.975 < uv[0] < uv[1] < ov[0] < ov[1] < 11.025
    feeders = {}
    for f in table('Feeders'):
        feeders.setdefault(f['case'], {})[f['rail']] = (
            float(f['trunk_A']) / 3 + (PLUS_5 if f['rail'] == 'SYS5' else 0.),
            float(f['nominal_A']) + (3 * PLUS_5 + 6 * LED_5 if f['rail'] == 'SYS5' else 0.))
    assert len(feeders) == 6
    for grade, vfb, temp in [('moderate', .0025, 50), ('wide', .006, 80)]:
        span = 12 * (.01 + .0015 + .00075 + .0002 * temp) + .200 + .002
        ranges = {
            'SYS12': (SET12 - span, SET12 + span),
            'SYS5': ratio(7333, 1000, .6, vfb, .1e-6),
            'SYS3V3': ratio(4590, 1000, .6, vfb, .1e-6),
            'SYS10V5': ratio(9330, 1200, 1.2, .012, .4e-6),
        }
        for name, (a, b) in ranges.items():
            limits.append([name, grade, a, b, 'V'])
        a, b = ranges['SYS3V3']
        limits.append(['U2104_current', grade, a * (1 / (1 + .505 * ARM_MAX) - .5) / .01,
                       b * (1 / (1 + .505 * ARM_MIN) - .5) / .01, 'A'])
        for name, vmin, vmax, rh, rl, local in [
            ('SYS12', 10.892929, 12.556634, 0, 0, .200),
            ('SYS5', 4.859650, 5.136707, .001, .003, .01319),
            ('SYS3V3', 3.231312, 3.430053, .001, .003, .01868),
            ('SYS10V5', uv[1], ov[0], .004, .012, 0),
        ]:
            for resistance in (.5, 1., 2.):
                cases = []
                for tag, rails in feeders.items():
                    total = sum(t[0] for t in rails.values())
                    current, source = rails[name]
                    positive = rh * source + rl * current + local
                    for export, i in product((-1., 0., total, 5., 6.3), (1, 2, 3)):
                        p2 = total - export
                        length = sum(range(4 - i, 4))
                        dv = .001 * resistance * (current + p2) * length
                        # Upper bound grants zero positive-wire loss and zero negative return loss,
                        # retaining all possible P2-driven rise. No help from local copper drops.
                        rise = max(-.001 * resistance * p2 * length, 0)
                        cases.append((ranges[name][0] - max(0, dv) - positive,
                                      ranges[name][1] + rise, tag, export, i))
                lo = min(cases)
                hi = max(cases, key=lambda row: row[1])
                rows.append([name, grade, resistance, lo[0], vmin, (lo[0] - vmin) * 1000, *lo[2:],
                             hi[1], vmax, (vmax - hi[1]) * 1000, *hi[2:]])
    return {'Limits': report('endpoint grade min max unit', limits),
            'Rail': report('rail grade mOhm_each low_V min_V UV_reserve_mV low_case low_export_A low_slot '
                           'high_V max_V OV_reserve_mV high_case high_export_A high_slot', rows)}


def expansion():
    output = []
    for n, bias_eta, mOhm in product((3, 4, 6), (.80, .86), (.5, 1., 2.)):
        output12 = (72.9588 + (n - 3) * (8.7096 + (2.6 + 4.15 + 1.05) / .8)
                    + (n * PLUS_5 + 6 * LED_5) * 5 / .8)
        v = high_root(46, .060, output12 / bias_eta)
        bus12 = 46 * output12 / bias_eta / v
        aux = (8.7096 / 10.892929, 2.6 / 4.859650 + PLUS_5,
               4.15 / 3.231312, 1.05 / 10.30)
        rms, peak = hypot(6.30, .50), 6.30 + 1.
        sum1 = n * (n + 1) / 2
        sum2 = n * (n + 1) * (2 * n + 1) / 6
        r = mOhm / 1000
        transport = .0004 * (n * rms)**2 + r * sum2 * (rms**2 + (rms + sum(aux))**2)
        rise = .0004 * n * peak + r * sum1 * (2 * peak + sum(aux)) + .01
        auxiliary_loss = r * sum2 * sum(i * i for i in aux) / .80
        demand = 450 / .90 + .020 * 1.5 * (500 / 45)**2 + 20 + bus12
        reserve = .5 * .055 * (48**2 - 46**2) / (.100 - .002 - .002214)
        need = (max(demand / .90, demand + reserve) + transport) / n
        pack = (demand + transport) / n / .84 + 29.2 * .075
        available = n * 229.521 - transport
        gap = available - max(available * .1, reserve, 45.) - demand
        fails = []
        if gap < 0:
            fails.append('sustained')
        if output12 > 10 * MIN12:
            fails.append('brick')
        if output12 > 8.3 * MIN12:
            fails.append('feeder')
        if rise > .2:
            fails.append('rise')
        if auxiliary_loss > 2.:
            fails.append('aux')
        output.append([n, bias_eta, mOhm, output12, output12 / MIN12, bus12, demand, transport,
                       auxiliary_loss, rise, gap, need, pack, 1000 / pack, ' '.join(fails) or 'arithmetic_only'])
    return report('stations eta_primary mOhm_each SYS12_W SYS12_A bias_bus_W head_W transport_W '
                  'aux_W rise_V spare_W needed_each_W post_each_W hours_per_1kWh_each veto', output)


def primary():
    rows = []
    for v, w, dead in product((24., 29.2), (65., 85., 100.), (55, 500)):
        power = w / .75
        pin = high_root(v, .120, power)
        i = power / pin
        # Bound ESR loss at the 18 V floor. Failed cases below it are indicative only.
        draw = power + .020 * (power / 18)**2
        cap = sqrt(max(0, pin**2 - 2 * dead * 1e-6 * draw / 470e-6))
        # 20 mΩ ESR constant-power impulse. Assume 16 mA OFF + bleed + leakage in precharge.
        after = high_root(cap, .020, power)
        max_dead = .5 * 470e-6 * (pin**2 - (18 + .020 * power / 18)**2) / draw
        r = 12 * 1.05 + .120
        residual = (v - .016 * r) * decay(-.100 / (r * .001)) + .016 * r
        rows.append([v, w, dead, pin, i, .120 * i**2, after, max_dead * 1e6,
                     residual, v / (12 * .95), .5 * .001 * v**2])
    return report('H_V load_W dead_us pin_V input_A loss_W after_V limit_us residual100ms_V '
                  'pre_peak_A cap_J', rows)


def harmonic(v, bus, phase, inductance, avg, freq):
    # Normalized boost cycle. Output diode pulse starts after the low-side rise.
    # Triangular DCM when volt-seconds at full conduction exceed twice the mean.
    full = v * (1 - v / bus) * (1000 / freq) / inductance
    span = min(1., sqrt(2 * avg / full))
    start = phase + (1 - v / bus) * span
    d = v / bus * span
    low = max(0, avg - full / 2)
    high = low + full * span
    slope = (high - low) / d
    assert abs((high + low) * d * .5 - avg * v / bus) < 1e-8
    for n in range(1, 65):
        b = 2j * pi * n
        z = exp(-b * d)
        yield exp(-b * start) * (high * (1 - z) / b - slope * ((1 - z) / b**2 - d * z / b))


def ripple(case):
    v, bus, f, phase, share, l1, l2, r, inductance, c, esr = case
    mean = 240 / v
    a = harmonic(v, bus, 0., l1, mean * share, f)
    b = harmonic(v, bus, phase, l2, mean * (1 - share), f)
    out = []
    for k, (i, j) in enumerate(zip(a, b), 1):
        w = 2j * pi * k * f * 1000
        cap = 1 / (1 / (esr + 1 / (656e-6 * w) + 12e-9 * w)
                   + 1 / (.003 + 1 / (c * 1e-6 * w) + 2e-9 * w))
        route = r + inductance * 1e-6 * w
        out.append(abs((i + j) * cap / (cap + route)))
    return sum(out) * 2, sqrt(2 * sum(x * x for x in out))


def spectrum():
    rows = []
    for trial in (0., .8, 1.76, 2.64, 3.76):
        trials = product([23.2, 28.45], [46, 50], [90, 110], [.48, .52], [.475, .525],
                         [8.1, 11], [8.1, 11], [.03, .06], [trial + .05], [10, 18], [.02, .045])
        values = [(ripple(case), case) for case in trials]
        ((pk, _), case) = max(values)
        rms = max(v[0][1] for v in values)
        lowfreq = 984e-6 * 2 * pi * 120 * .6
        low_limit = (2.5 * 10 / (10 + 6.98) - .25) / .2 - .25
        crest = 240 / 46 + pk + lowfreq
        rows.append([trial, len(values), pk, rms, lowfreq, crest, low_limit, low_limit - crest, *case])
    return report('added_uH corners HF_peak_A HF_rms_A LF_peak_A combined_peak_A '
                  'trip_low_A margin_A vin_V bus_V kHz phase share L1_uH L2_uH R_ohm route_uH Ccer_uF ESR_ohm',
                  rows)


def blanks():
    # All dims mm. One rolled sheet. Flat rectangles with 6 mm all-round bend land,
    # 2 mm pitch allowance for cut and release, and 10 mm perimeter scrap margin.
    parts = [(k, i + 1, x + 12, y + 12) for k, n, x, y in [
        ('C02 long', 2, 314, 204), ('C02 short', 2, 280, 204), ('L03', 1, 314, 280),
        ('S01', 3, 78, 88), ('S02', 3, 78, 88), ('S03', 6, 143.5, 88),
        ('S04', 3, 78, 160), ('H01', 1, 72, 90), ('H03', 1, 243, 90),
        ('H04', 1, 243, 90), ('H06', 1, 257, 72)] for i in range(n)]
    out, shelves = [], []
    for k, i, x, y in sorted(parts, key=lambda p: -p[3]):
        for shelf in shelves:
            if shelf[0] + x <= 1219.2 - 10:
                break
        else:
            shelf = [10., 10. + sum(s[2] + 2 for s in shelves), y]
            shelves.append(shelf)
        assert y <= shelf[2] and shelf[1] + y <= 914.4 - 10
        out.append([k, i, *shelf[:2], x, y])
        shelf[0] += x + 2
    return report('source piece x_mm y_mm blank_W_mm blank_H_mm', out)


def blackout():
    # Independent secondary dropout, in addition to the input-selector gap test.
    output = []
    drop = .200 + .034447  # includes worst three-station 1 mΩ signed segment contribution
    floor = 10.892929 + drop
    for c, esr, w in product((1440, 1920, 2400), (10., 20.), (62.1063, 74.9463, 85.)):
        r = esr * 1e-3
        p = w + r * (w / floor)**2
        deadline = .5 * c * (MIN12**2 - (floor + r * w / floor)**2) / p
        after = sqrt(MIN12**2 - 2 * p * 55 / c)
        output.append([c, esr, w, MIN12, drop, deadline,
                       high_root(after, r, w) - drop, 10.892929])
    return report('C_uF ESR_mOhm W initial_V path_V max_us tap_at55us_V min_V', output)


def packaging():
    cases = []
    for style, x, y, z in [('Nominal', 314., 282., 224.), ('Outer', 314.8, 282.9, 225.35)]:
        for scheme, height in [('Base', z), ('Fold', z - 3. + 1.016)]:
            cases.append([style, scheme, x, y, height, x*y*height/1e6, 20e6/(x*y)-height])
    return report('condition lid X_mm Y_mm Z_mm volume_L spare_height_mm', cases)


def screens():
    return dict(**rails(), Demand=expansion(), Start=primary(), Harmonic=spectrum(), Sheet=blanks(),
                Blackout=blackout(), Case=packaging())
