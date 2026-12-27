"""Compact four-rail study. Reconcile the unchanged I1 input and replay DC screens."""
import argparse
import csv
import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[1] / 'electronics'
D = HERE.parent / 'domains'
RAILS = ('SYS12', 'SYS5', 'SYS3V3', 'SYS10V5')
VOLTS = (12, 5, 3.3, 10.5)
WAYS = ('P3', 'P4', 'P5', 'P6')
HOT = (8.3, 8, 10, 2)  # First entry is the CQB nameplate ceiling, before thermal derating.
ETA = .80
N = 3


def read(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def inventory():
    """Only count devices which supply a rail or transfer isolated power."""
    families = {
        'SCWN03A-05', 'SCWN03A-12', 'UWS-12/4.5-Q12N-C', 'CQB100W8-36S12N',
        'TPS54302DDCR', 'TPS7A2033PDBVR', 'ISOW7741DFMR', 'UCC12050DVER',
        'TPSI3052QDWZRQ1', 'LTC3115IDHD-1#PBF', 'LM2733XMF/NOPB', 'AP63200WU-7',
        'RFQ-U',  # U90071 alone has a stated coil supply role
    }
    found = {}

    def add(ref, board, mpn, n):
        if mpn not in families or (mpn == 'RFQ-U' and ref != 'U90071'):
            return
        assert ref not in found and n in (1, N)
        found[ref] = (board, mpn, n)

    for r in read(E / 'interfaces/Parts.csv'):
        add(r['Ref'], r['Assembly'], r['MPN'], int(r['Compact_qty']))
    for r in read(E / 'Parts.csv'):
        if r['dnp'] == '0':
            add(r['reference'], r['board'], r['value'], N)
    for r in read(E / 'Supervisor/Parts.csv'):
        if r['Compact'] == 'FIT':
            add(r['Reference'], 'Supervisor', r['MPN'], int(r['Qty']))

    disposition = {}
    for r in read(D / 'Islands.csv'):
        assert found[r['ref']][2] == int(r['units'])
        disposition[r['ref']] = (r['rail'], 'SYS' + r['nominal_V'], 'Replace with protected branch')
    for ref, rail in zip('U90008 U90011 U90016 U90022 U90043 U90061 U90073 U90084 U90085 U702'.split(),
                         'CAN_HEAD BR5 DOCK5 HEALTH5 CUT5_A CUT5_B AUX5_AC CAN_5V SAFE5 V5'.split()):
        disposition[ref] = (rail, 'SYS5', 'Remove local stage')
    for ref, rail in zip('U2203 U2110 U90086 U703'.split(), 'HEAD_3V3 BUS_3V3 SAFE3 V3V3'.split()):
        disposition[ref] = (rail, 'SYS3V3', 'Remove local regulator')
    disposition.update({
        'U2501': ('RUN12', 'SYS12', 'U91001 wide input behind two-pole M1 and BUS48 selector'),
        'U8107': ('RET10', 'SYS12', 'Replace after return redesign'),
        'U8103': ('V10_AUX', 'SYS10V5', 'Remove local boost and keep enable and window requirements'),
        'U90145': ('COIL_RAW', 'SYS12', 'Replace with unheld switched fan and coil branch'),
        'U90138': ('TEE_H', 'SYS12', 'Replace with nonisolated floating gate drive design'),
        'U201': ('M02P_ISO_3V3', 'SYS3V3', 'Replace positive jaw measurement architecture'),
        'U901': ('M02N_ISO_3V3', 'SYS3V3', 'Replace negative jaw measurement architecture'),
        'U90074': ('AC3', 'SYS5', 'Replace sensing boundary before sharing low-voltage ADC power'),
        'U90071': ('K1_DO K2_DO', 'SYS12', 'Replace RFQ isolated supply with switched coil feeds'),
    })
    disposition['U90004'] = ('HEAD_5V', 'SYS3V3', 'Feed redesigned Supervisor and panel directly')
    disposition['U90007'] = ('BUS_5V', 'SYS3V3', 'Eliminate intermediate 5 V and feed meter after redesign')
    disposition['U90130'] = ('ISO12', 'SYS12', 'Replace floating cutoff drive design')
    assert found.keys() == disposition.keys(), found.keys() ^ disposition.keys()
    assert sum(n for b, m, n in found.values() if m != 'RFQ-U') == 64
    for ref, (board, mpn, n) in sorted(found.items()):
        rail, source, action = disposition[ref]
        yield dict(ref=ref, location=board, old_MPN=mpn, compact=n, known_devices=n if ref != 'U90071' else 0,
                   old_output=rail, proposed_source=source, disposition=action, status='HOLD')


def loads():
    """Split aggregate allowances once. Reallocation cases use the same group totals."""
    groups = {r['Allocation']: round(float(r['V']) * float(r['Load_A']), 3)
              for r in read(HERE.parent / 'thermal/Loads.csv')}
    del groups['TEE12']  # superseded by the powered driver in b4948e2
    groups.update({'Tee replacement': 12 * (.012 + .0068 + .002),
                   'Fan branch overhead': .060, 'Inverter coils RFQ': 2.40,
                   'Other head actuators RFQ': 2.40, 'Head overhead': .60,
                   'Other station actuators RFQ': 2.40})
    # SYS12, SYS5, SYS3V3, SYS10V5 in watts. The split is a trial, never a device rating.
    rows = [
        ('H', 'HEAD_5V', 0, 0, 1, 0, 'Supervisor and panel incl overhead'),
        ('H', 'BUS_5V', 0, 0, .40, 0, 'Supervisor U2103 U2120..22 and limits incl reserve'),
        ('H', 'RUN5_A', 0, .5, 0, 0, 'U2607'),
        ('H', 'RUN5_B', 0, .5, 0, 0, 'U2608'),
        ('H', 'CAN_HEAD', 0, .75, 0, 0, 'U2201'),
        ('H', 'CLK_RAW', 0, 1.23, .02, 0, 'ClockHead and isolated sidecar receivers'),
        ('H', 'BR12', .72, .24, 0, 0, 'Brake gate comparator and proof'),
        ('H', 'MON_RAW', .60, .96, 0, 0, 'Monitor and redesigned AC measurement'),
        ('H', 'DOCK12', .24, .18, 0, 0, 'Dock excitation and window'),
        ('H', 'HEALTH12', .24, .18, 0, 0, 'Health excitation and window'),
        ('H', 'CUT12_A', .24, .18, 0, 0, 'Cut A and zero proof A'),
        ('H', 'CUT12_B', .24, .18, 0, 0, 'Cut B and zero proof B'),
        ('H', 'Inverter coils RFQ', 2.40, 0, 0, 0, 'K90002 K90004 new switched feed'),
        ('H', 'Other head actuators RFQ', 2.40, 0, 0, 0, 'Additional reserve for unknown actuator loads'),
        ('H', 'Head overhead', .60, 0, 0, 0, 'Guard and discharge reserve'),
        ('S', 'Control R1 incl U8103', 0, 1, 2.95, 1.05, 'Includes U501 gate drive once'),
        ('S', 'Safety, two ADC islands', .36, .60, 1.20, 0, 'Includes redesigned jaw sensing and control'),
        ('S', 'CAN_5V', 0, .60, 0, 0, 'U707'),
        ('S', 'OVP5_A', 0, .20, 0, 0, 'J7801 and zero proof A'),
        ('S', 'OVP5_B', 0, .20, 0, 0, 'J7811 and zero proof B'),
        ('S', 'ISO12', .48, 0, 0, 0, 'Replacement input gate drive allowance'),
        ('S', 'Tee replacement', .2496, 0, 0, 0, 'Prior driver input allowance before U8107 losses'),
        ('S', 'Fan', 2.76, 0, 0, 0, 'B1401'),
        ('S', 'Coils and drivers', 2.40, 0, 0, 0, 'U404 K401 K402'),
        ('S', 'Fan branch overhead', .060, 0, 0, 0, '5 mA allowance'),
        ('S', 'Other station actuators RFQ', 2.40, 0, 0, 0, 'K501 port and contact hardware reserve'),
    ]
    for scope, name, *values, desc in rows:
        n = 1 if scope == 'H' else N
        groups[name] -= sum(values)
        yield dict(location=scope, load=name, units=n, **dict(zip(RAILS, values)),
                   compact_W=n * sum(values), allocation=desc)
    assert max(abs(v) for v in groups.values()) < 1e-8, groups


def scenario(rows, case):
    demand = {'H': [0.] * 4, 'S': [0.] * 4}
    for row in rows:
        w = [row[k] for k in RAILS]
        if case in RAILS:
            i = RAILS.index(case)
            if w[i]:
                w = [sum(w) if j == i else 0 for j in range(4)]
        if case == 'pickup':
            if row['load'] == 'Fan':
                w[0] *= 3
            if row['load'] == 'Coils and drivers':
                w[0] *= 2
        for j, p in enumerate(w):
            demand[row['location']][j] += p
    return demand['H'], demand['S']


def power(rows):
    for case in ('run', 'pickup', *RAILS):
        head, station = scenario(rows, case)
        watts = [h + N * s for h, s in zip(head, station)]
        feed = watts[0] + sum(watts[1:]) / ETA
        if case == 'run':
            assert abs(feed - 70.9588) < 1e-7
        for j, name in enumerate(RAILS):
            source = watts[j] if j else feed
            yield dict(case=case, rail=name, way=WAYS[j], head_direct_W=head[j],
                       each_station_W=station[j], direct_W=watts[j], source_W=source,
                       nominal_A=source / VOLTS[j], trunk_A=N * station[j] / VOLTS[j],
                       hot_target_A=HOT[j], status='HOLD')


def transfer(rows):
    # Sensitivity only. Input power excludes copper, switch and source quiescent losses.
    for item in power(rows):
        if item['rail'] != 'SYS12':
            continue
        for v in (11.5, 10.8):
            p = item['source_W']
            current = p / v
            yield dict(case=item['case'], delivered_V=v, delivered_W=p,
                       source_A=current, path_drop_V=.20, path_loss_W=.20 * current,
                       bus_at_80pct_W=(p + .20 * current) / ETA,
                       reserve_vs_60W_W=60 - (p + .20 * current) / ETA,
                       target_margin_A=HOT[0] - current, status='HOLD')


def limits():
    """Rising thresholds for a cold start, including resistor tolerance and leakage."""
    def rise(top, bottom, upper):
        d = -.001 if upper else .001
        r = top * (1 + d)
        return (.396 if upper else .404) * (1 + r / (bottom * (1 - d))) + r * (-15e-9 if upper else 25e-9)

    prior = {r['name']: r for r in read(D / 'Windows.csv')}
    for name, top, bottom, high in [('U704', 110000, 10000, 120000), ('U714', 69800, 10000, 76800)]:
        yield name, rise(top, bottom, False), rise(high, bottom, True)
    # U8200 tapped ladder. Bound both pin currents by 25 nA each through the upper arm.
    yield 'U8200', (rise(249000, 9972, False) + 249000 * 1.001 * 25e-9), (
        rise(249442, 9530, True) - 249442 * 35e-9)
    for name in ('OVP5 both', 'RET10', 'COIL_RAW'):
        low, high = ('UV', 'OV') if name == 'COIL_RAW' else ('low', 'high')
        yield name, float(prior[f'{name} {low} rising']['hi_V']), float(prior[f'{name} {high} rising']['lo_V'])


def segments(rows, pole_cases=(.2, 1.)):
    windows = {k: (lo, hi) for k, lo, hi in limits()}
    for case in ('run', 'pickup', 'SYS3V3', 'SYS5', 'SYS10V5'):
        _, station = scenario(rows, case)
        iaux = [p / v for p, v in zip(station, VOLTS)]
        for export in (0, 5, -1, sum(iaux)):
            for pole_mohm in pole_cases:
                offset = 0.
                drops = [0.] * 4
                for k in range(N):
                    count = N - k
                    pos = [a * count for a in iaux]
                    main = export * count
                    ret = sum(pos) - main
                    assert abs(main + ret - sum(pos)) < 1e-10
                    r = pole_mohm / 1000
                    offset += ret * r
                    drops = [d + r * i for d, i in zip(drops, pos)]
                    # P2 open makes the downstream voltage undefined. Only report pre-break imbalance.
                    row = dict(case=case, export_each_A=export, pole_mohm=pole_mohm, segment=k + 1,
                               P1_to_head_A=main, P2_to_head_A=ret,
                               **{way + '_from_head_A': i for way, i in zip(WAYS, pos)},
                               loss_W=r * (sum(i * i for i in pos) + ret * ret + main * main),
                               P2_offset_mV=offset * 1000, P2_open_unreturned_A=abs(ret),
                               P2_open_response='TRIP even at cancellation')
                    for j, name in enumerate(RAILS):
                        row[name + '_drop_mV'] = 1000 * (drops[j] + offset)
                    for j, monitor in enumerate(('COIL_RAW', 'U704', 'U714', 'U8200')):
                        lo, hi = windows[monitor]
                        err = (.42, .025, .0165, .0525)[j]
                        center = VOLTS[j] - drops[j] - offset
                        row[RAILS[j] + '_UV_margin_mV'] = 1000 * (center - err - (.50 if not j else 0) - lo)
                        row[RAILS[j] + '_OV_margin_mV'] = 1000 * (hi - center - err)
                    # Alternate setpoint on the same 10.5 V rail. Keep nominal currents fixed.
                    row['trim10V63_UV_margin_mV'] = row['SYS10V5_UV_margin_mV'] + 130 - .65
                    row['trim10V63_OV_margin_mV'] = row['SYS10V5_OV_margin_mV'] - 130 - .65
                    row['trim3V33_UV_margin_mV'] = row['SYS3V3_UV_margin_mV'] + 30 - .15
                    row['trim3V33_OV_margin_mV'] = row['SYS3V3_OV_margin_mV'] - 30 - .15
                    yield row


def sensitivity(rows):
    for pole in (1., 2.):
        network = list(segments(rows, (pole,)))
        for name, voltage in [('SYS5', 5), ('SYS3V3', 3.3), ('trim3V33', 3.33),
                              ('SYS10V5', 10.5), ('trim10V63', 10.63)]:
            for pct, extra in ((.5, 0), (.5, 20), (1., 0)):
                def worst(edge):
                    key = name + '_' + edge + '_margin_mV'
                    row = min(network, key=lambda r: r[key])
                    return row[key] - voltage * 10 * (pct - .5) - extra

                low, high = worst('UV'), worst('OV')
                yield dict(rail=name, pole_mohm=pole, tolerance_pct=pct, extra_error_mV=extra,
                           worst_UV_mV=low, worst_OV_mV=high,
                           result='outside' if min(low, high) < 0 else 'inside trial only')


def copper():
    # B.Cu only. The narrower sense stubs do not carry the output current.
    routes = read(E / 'Carrier/Routes.csv')
    paths = {r['Net']: float(r['Length_mm']) for r in routes if float(r['Width_mm']) == 3}
    assert paths == {'AUX_R': 31.5053, 'RUN12': 10.031, 'VIN_PRI': 10.031, 'PRI_RET': 31.5053}
    for temp in (20, 85):
        rho = .0172 * (1 + .00393 * (temp - 20))  # ohm mm²/m
        for side, pair, currents in [('primary', ('VIN_PRI', 'PRI_RET'), (9, 11, 14)),
                                     ('secondary', ('RUN12', 'AUX_R'), (6.17, 8.3))]:
            ohms = rho * sum(paths[net] for net in pair) * .001 / (3 * .070)
            for current in currents:
                yield dict(side=side, carrier_C=temp, current_A=current, loop_mohm=1000 * ohms,
                       trace_drop_mV=1000 * current * ohms, loss_W=current ** 2 * ohms,
                       status='HOLD')


def main():
    cli = argparse.ArgumentParser()
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = cli.parse_args()
    rows = list(loads())
    routing = list(segments(rows))
    assert min(r['P2_to_head_A'] for r in routing) < 0 < max(r['P2_to_head_A'] for r in routing)
    assert {r['segment'] for r in routing if r['P2_open_unreturned_A'] < 1e-10} == {1, 2, 3}
    assert min(r['SYS10V5_UV_margin_mV'] for r in routing) < 0
    margins = list(sensitivity(rows))
    at_one = {(r['rail'], r['tolerance_pct'], r['extra_error_mV']): r
              for r in margins if r['pole_mohm'] == 1.}
    for rail in ('SYS3V3', 'trim10V63'):
        assert at_one[rail, .5, 0]['result'] == 'inside trial only'
        assert at_one[rail, 1., 0]['result'] == 'outside'
    assert at_one['SYS3V3', .5, 20]['result'] == 'outside'
    assert at_one['trim3V33', .5, 20]['result'] == 'inside trial only'
    tables = {'Margins': margins, 'Migration': list(inventory()), 'Demand': rows, 'Feeders': list(power(rows)),
              'Transfer': list(transfer(rows)), 'Segments': routing, 'Carrier': list(copper()),
              'Thresholds': [dict(monitor=m, UV_rise_max_V=a, OV_rise_min_V=b) for m, a, b in limits()]}
    for name, data in tables.items():
        result = io.StringIO()
        out = csv.DictWriter(result, fieldnames=data[0], lineterminator='\n')
        out.writeheader()
        for row in data:
            out.writerow({k: f'{v:.6f}' if isinstance(v, float) else v for k, v in row.items()})
        path = HERE / (name + '.csv')
        if args.write:
            path.write_text(result.getvalue(), encoding='utf-8')
        elif result.getvalue() != path.read_text(encoding='utf-8'):
            raise SystemExit(f'Out of date: {path}')
    print('Checked four source targets, migration inventory and signed feeder screens. HOLD.')


if __name__ == '__main__':
    main()
