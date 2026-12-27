"""Offline F501/F1101 price, heating and stored energy screens. No release."""
import argparse
import csv
import io
from decimal import Decimal as D, ROUND_HALF_UP
from math import hypot
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARTS = ROOT / 'electronics/interfaces/Parts.csv'
MPNS = {'FH': '0031.1631', 'FC': '0031.1613', 'F': '0314010.MXP'}
FX = D('1.2787')  # H.10, 18 Dec 2026, USD per GBP


def read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def price(parts):
    offers = read(HERE / 'Offers.csv')
    assert sorted(o['MPN'] for o in offers) == sorted(MPNS.values())
    pounds = dollars = D(0)
    for prefix, mpn in MPNS.items():
        offer = next(o for o in offers if o['MPN'] == mpn)
        refs = [prefix + suffix for suffix in ('501', '1101')]
        rows = [p for p in parts if p['Ref'] in refs]
        assert sorted(p['Ref'] for p in rows) == sorted(refs), refs
        qty = sum(int(p['Compact_qty']) for p in rows)
        assert int(offer['MOQ']) <= qty == 6 <= int(offer['stock'])
        tiers = [t.split('@') for t in offer['tiers_GBP_ex_VAT'].split()]
        _, unit = max((int(n), D(cost)) for n, cost in tiers if int(n) <= qty)
        usd = (unit * FX).quantize(D('.01'), rounding=ROUND_HALF_UP)
        for row in rows:
            assert row['Assembly'] == 'Disconnect' and row['Status'] == 'HOLD'
            assert row['MPN'] == mpn and row['URL'] == offer['datasheet'], row
            assert row['Compact_qty'] == '3' and row['Single_qty'] == '1'
            assert D(row['Estimate_USD']) == usd, row
        pounds += qty * unit
        dollars += qty * usd
    assert pounds == D('52.56') and dollars == D('67.20')


def leads():
    """Four routed axes plus two 10 mm end allowances and 0.5 mm tolerance each."""
    runs = read(ROOT / 'mechanical/reports/FuseRuns.csv')
    assert sorted(r['id'] for r in runs) == ['T14', 'T15', 'T16', 'T17']
    assert all(float(r['length_mm']) > 0 and r['status'] == 'HOLD' for r in runs)
    length = sum(float(r['length_mm']) + 20.5 for r in runs)
    assert round(length, 2) == 223.85

    def wire_mohm(temp):
        return length / 1000 * 17.24 * (1 + .00393 * (temp - 20)) / 1.31

    mohm = wire_mohm(70)
    assert round(mohm, 2) == 3.52 and round(5**2 * mohm / 1000, 3) == .088
    # Reconcile both wire sets inside the same 20 mΩ residual. No change
    # to the saved DP2 power balance. Compare at the older 100 °C Cu probe.
    thermal = HERE.parent / 'thermal'
    joints = [r for r in read(thermal / 'Joints.csv') if float(r['DC_W']) == 240]
    assert {float(r['group_I2R_W']) for r in joints if r['item'] == 'J104_links'} == {.5}
    balance = [r for r in read(thermal / 'Balance.csv') if float(r['DC_W']) == 240
               and float(r['post_V']) == 24 and float(r['grid_mm']) == .1 and r['stress'] == 'high']
    assert sorted(r['wear'] for r in balance) == ['clean', 'worn']
    names = ('R502', 'K501', 'F501_F1101', 'J104_links')
    for row in balance:
        watts = {r['item']: float(r['group_I2R_W']) for r in joints
                 if r['wear'] == row['wear'] and r['item'] in names
                 and r['post_V'] == row['post_V'] and float(r['recirc_K']) == 5}
        assert len(watts) == len(names)
        assert abs(sum(watts.values()) - float(row['export_W'])) < 1e-6
        residual = watts['J104_links'] * 1000 / 5**2
        assert residual == 20 and round(wire_mohm(100), 2) == 3.87
        left = residual - float(row['out_mOhm']) - wire_mohm(100)
        assert round(left, 2) == 10.53 and round(left - 4 * 3, 2) == -1.47


def proof_gap():
    """Document which isolated points the existing RFQ monitors actually see."""
    pins = {(r['Ref'], r['Pin']): r['Net'] for r in read(PARTS.with_name('Pins.csv'))
            if r['Assembly'] == 'Disconnect'}
    assert pins['J104', '2'] == pins['K90011', '2'] == 'TEE_N'
    assert pins['K90011', '1'] == 'PGND'
    for near, far, common in [('Q90007', 'Q90008', 'LOCSS'), ('Q90009', 'Q90010', 'TAPSS')]:
        assert pins[near, '3'] == pins[far, '3'] == common
    assert pins['Q90009', '2'] == pins['D90009', '1'] == 'TEE_F'
    assert pins['Q90010', '2'] == pins['D90009', '2'] == 'TEE_P'
    contacts = [pins[ref, pin] for ref in ('FH501', 'FH1101') for pin in ('1', '2')]
    assert contacts == ['OUT_F', 'BUS_TAP', 'BUS_TAP', 'TEE_F']
    for monitor in ('U90139', 'U90140', 'U90141'):
        seen = {net for (ref, pin), net in pins.items() if ref == monitor}
        assert {'PGND', 'TEE_N', 'TEE_P', 'BUS_TAP'} <= seen
        missing = {'TEE_F'} if monitor == 'U90139' else {'TEE_F', 'OUT_F'}
        assert set(contacts) - seen == missing, 'Reassess direct proof at fuse tabs'

    # Hypothetical isolated tester in MΩ. A weak 5 V source can appear
    # lower than the reading for a stiff 0.5 V source. No pass threshold.
    def reading(volts, source):
        return volts * 10 / (source + 2 * 2 * .1 + 10)

    assert round(reading(5, 100), 5) == .45290
    assert round(reading(.5, 0), 5) == .48077


def heating():
    # Compare the original thermal group's clean and worn trials at 35 C inlet.
    group = [r for r in read(HERE.parent / 'thermal/Joints.csv')
             if r['item'] == 'F501_F1101' and float(r['DC_W']) == 240
             and float(r['post_V']) == 24 and float(r['recirc_K']) == 5]
    assert sorted(r['wear'] for r in group) == ['clean', 'worn']
    for row in group:
        assert float(row['group_I2R_W']) == 5**2 * .046 and row['release'] == 'HOLD'
        assert abs(float(row['allowed_rise_K']) - (70 - 3 - float(row['case_C']))) < 1e-5

    # Sensitivities, not hot resistance bounds. FEC page 3, lower curve at
    # rated current. Rounded down visually for the 6.3 x 32 cartridge only.
    acceptance = {60: .9, 65: .5}
    for trial, dc, link_multiple, joint_mohm, extra_mohm, ripple in (
            ('cold reference', 5, 1, 0, 0, 0),
            ('joint allocation', 5, 1, 1.25, 0, 0),
            ('double link R', 5, 2, 1.25, 0, 0),
            ('one degraded contact and ripple', 5, 2, 1.25, 10, 1),
            ('overload with double link R', 6, 2, 1.25, 0, 0),
            ('overload with double link R', 8, 2, 1.25, 0, 0)):
        link = 10.5 * link_multiple
        pair = 2 * (link + 10) + 4 * joint_mohm + extra_mohm
        squared = dc**2 + ripple**2
        watts = squared * pair / 1000
        per_link = squared * link / 1000
        yield dict(trial=trial, dc_A=dc, ripple_Arms=ripple, total_Arms=hypot(dc, ripple),
                   link_mohm=link, solder_each_mohm=joint_mohm, extra_contact_mohm=extra_mohm,
                   pair_mohm=pair, pair_dc_mV=dc * pair, pair_W=watts,
                   W_over_5A_allocation=watts - 1.15, link_W=per_link,
                   **{f'link_margin_{t}C_W': limit - per_link for t, limit in acceptance.items()},
                   release='HOLD')


def storage(parts):
    """Isolated RC discharge scale with the fuse replaced by an ideal link."""
    bank = [p for p in parts if p['Assembly'] == 'Bank' and p['Ref'].startswith('C21')]
    assert sorted(p['Ref'] for p in bank) == [f'C210{i}' for i in range(1, 7)]
    assert all(p['MPN'] == 'LLS1K682MELB' and p['Compact_qty'] == '1' for p in bank)
    power = read(ROOT / 'electronics/Parts.csv')
    assert any(p['board'] == 'Power' and p['reference'] == 'C502'
               and p['value'] == 'APL90A821LH080' and p['dnp'] == '0' for p in power)
    v = 52.5
    for store, uf, paths in [('C502', 820, (20, 100)), ('head', 6800 * len(bank), (5, 20, 100))]:
        energy = uf * 1e-6 * v**2 / 2
        for mohm in paths:
            ohms = mohm / 1000
            yield dict(store=store, nominal_uF=uf, screen_V=v, stored_J=energy,
                       trial_loop_mohm=mohm, initial_A=v / ohms,
                       over_10kA=v / ohms > 10000,
                       tau_ms=uf * 1e-3 * ohms, unrestricted_A2s=energy / ohms,
                       release='HOLD')


def table(name, rows, write):
    rows = list(rows)
    buf = io.StringIO()
    out = csv.DictWriter(buf, fieldnames=rows[0].keys(), lineterminator='\n')
    out.writeheader()
    for row in rows:
        out.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
    if write:
        (HERE / name).write_text(buf.getvalue(), encoding='utf-8')
    elif (HERE / name).read_text(encoding='utf-8') != buf.getvalue():
        raise SystemExit(f'Review differences in {name}')


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='regenerate trial tables')
    mode.add_argument('--check', action='store_true', help='compare only (default)')
    write = parser.parse_args().write
    parts = read(PARTS)
    price(parts)
    leads()
    proof_gap()
    table('Heating.csv', heating(), write)
    table('Storage.csv', storage(parts), write)
    print('F501/F1101 HOLD | 6 holders, caps and links GBP 52.56 | fault duty unverified')


if __name__ == '__main__':
    main()
