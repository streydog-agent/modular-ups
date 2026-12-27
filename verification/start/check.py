"""Replay the module-one envelope and challenge vectors using Python 3.11+."""
import argparse
import csv
import os
import subprocess
import tempfile
from dataclasses import replace
from io import StringIO
from itertools import product
from diagram import draw
from loads import BUDGET, HERE, PHASES, read
from model import (BUS_MAX, CAP, COLD_MAX_A, COLD_MIN_A, EFF_RAMP, EFF_RUN, ETA, IDLE_A, IN_LOW,
                   MAIN, OUTPUT_C, RAMP_W, SHARED, SOURCE_HI, SOURCE_LO, SUPPORT_W, TRUNK_LO,
                   AUX_BAT, Transfer, cold, cpl, hold, load, precharge, ramp, transfer)
from policy import cases, clock, positions

PACKS = (11., 12., 18., 24., 31.5)
# Include a trial allowance for module input and parasitics in the high corner.
CIN = (CAP*.8, CAP*1.2, CAP*1.2 + 20e-6)
LOW = Transfer()
HIGH = Transfer(capacity=CIN[-1])


def stage_table():
    for item in BUDGET.values():
        key = item['stage']
        w = load(key)
        a = w / SOURCE_LO
        assert (a < 8.3) == (key != 'all_pickup')
        # Independently test the nominal currents and a constant power pickup.
        assert (12*item['hottest_branch_A']/TRUNK_LO < .95) == (key != 'all_pickup')
        yield dict(**item, total_W=w, at_min_12V_A=a, heat_at_80pct_W=w*(1/ETA-1),
                   result='reject' if key == 'all_pickup' else 'inside')


def load_ramps():
    # Every added load is kept off until its parent is proved.
    # Maximum positive tolerance on output capacitance and target voltage.
    # Each row is an independent peak. No simultaneous pickup allowed.
    for rail, capacitance, v, t_ms, base, eta in [
        ('SYS12', OUTPUT_C*1.2, SOURCE_HI, 50, 2., 1.),
        ('SYS5', 8 * 47e-6 * 1.2, 5.056, 8, load('logic'), .8),
        ('SYS3V3', 8 * 47e-6 * 1.2, 3.382, 8, load('logic'), .8),
        ('SYS10V5', 4 * 22e-6 * 1.2, 10.740, 3.6, load('logic'), .8),
        ('switched SYS12 example', .001, SOURCE_HI, 50, load('logic'), 1.),
    ]:
        current = capacitance * v * 1000 / t_ms
        watts = base + v * current / eta
        assert current < 8.3 and watts < load('fan1')
        if rail == 'SYS12':
            assert capacitance < .0083
        yield dict(rail=rail, uF=capacitance*1e6, V=v, ramp_ms=t_ms,
                   cap_A=current, total_W=watts, cold_A=cold(11., watts)[1])


def sources():
    for v in PACKS:
        rows = [cold(v, load('logic')), cold(v, load('fan1')),
                cold(v, load('coil1'), other_A=v/21.78)]
        r = ramp(v)
        assert r['to_handoff_s'] < 30
        low = min(x[0] for x in rows)
        hot = max(x[1] for x in rows)
        peak = max(r['overlap_A'], *(x[2] for x in rows))
        assert hot < COLD_MIN_A and low >= IN_LOW and r['LV_IN_V'] >= 10.4
        # Trial total post limit 12 A. Recompute from actual data at enrollment.
        # Use up to 12 A for post-to-converter drop, then check self consistency.
        lv = v - 12*(MAIN+SHARED)
        support = SUPPORT_W/(lv*EFF_RUN) + AUX_BAT
        feed = cpl(46., .060, load('fan2')/ETA)
        bus_W = 46.*load('fan2')/(ETA*feed)
        next_pack = bus_W/(lv*EFF_RUN) + AUX_BAT
        assert lv >= 10.4 and support < 12 and next_pack < 12
        assert max(support, next_pack)-AUX_BAT < 11.6797
        assert (support > 10) == (v <= 12.)
        assert max(peak, support, next_pack) < 12.
        yield dict(**r, cold_max_A=hot, cold_post_max_A=peak,
                   booster_min_LV_V=lv, support_post_A=support, fan2_post_A=next_pack,
                   trial_pack_10A='reject' if max(peak, support, next_pack) > 10 else 'inside',
                   trial_pack_12A='inside')


def split_role():
    """The physical starter never moves. One *different* boost leg pair runs."""
    pilot = 18.
    source = 11.
    budget = 10.
    lv = pilot - budget*(MAIN+SHARED)
    precharge_A = pilot / 21.78 + AUX_BAT
    rise_A = RAMP_W/(EFF_RAMP*lv) + AUX_BAT
    sustain_A = SUPPORT_W/(EFF_RUN*lv) + AUX_BAT
    feed = cpl(46., .060, load('fan2')/ETA)
    second_A = 46.*load('fan2')/(ETA*feed*EFF_RUN*lv) + AUX_BAT
    charge = ramp(pilot)
    assert charge['to_handoff_s'] < 30
    for stage, cold_active, a in (
        ('logic', True, AUX_BAT),
        ('fan1', True, AUX_BAT),
        ('coil1', True, precharge_A),
        ('transfer', True, rise_A),
        ('transfer', False, sustain_A),
        ('fan2', False, second_A),
    ):
        # Fan 1 here denotes the first fan to pick up, always in S02.
        # S01 main battery path stays physically open throughout these samples.
        m1 = cold(source, load(stage))[2] if cold_active else AUX_BAT
        assert max(m1, a) < budget
        assert PHASES[1] == (333, 833)
        yield dict(stage=stage, raw_feed='S01' if cold_active else 'none',
                   SYS12_source='starter' if cold_active else 'BUS48',
                   S01_main='open', S01_post_V=source, S01_A=m1,
                   pilot='S02', S02_post_V=pilot, S02_A=a, profile_A=budget,
                   CH1_ticks=PHASES[1][0], CH2_ticks=PHASES[1][1],
                   active_fans=BUDGET[stage]['running']+BUDGET[stage]['picking_up'])


def wiring_challenge():
    # Additional resistance after the common 20 mΩ segment. Keep the same
    # voltage at the posts to isolate the effect of the longer cold path.
    v, r = 11., .120
    admission = precharge(v, 12.6, CIN[-1], IDLE_A, loop=r)
    rows = [cold(v, load('logic'), loop=r), cold(v, load('fan1'), loop=r),
            cold(v, load('coil1'), other_A=v/21.78, loop=r),
            cold(v, load('transfer'), other_A=RAMP_W/(10.4*EFF_RAMP), loop=r)]
    assert admission['result'] == 'inside'
    for c, i in product(CIN, (9., 11.)):
        row = transfer(Transfer(capacity=c, current=i, loop=r), step_us=.5)
        assert row['result'] == 'inside'
        yield dict(cold_peak_A=max(x[1] for x in rows),
                   aggregate_A=max(x[2] for x in rows), cold_low_V=min(x[0] for x in rows),
                   precharge_residual_mV=admission['residual_mV'], **row)


def faults():
    for name, case, expected in [
        ('late run switch', replace(LOW, delay_us=150), 'input window'),
        ('worn cold loop', replace(LOW, loop=.22), 'input window'),
        ('all pickup', replace(LOW, watts=load('all_pickup')), 'input window'),
        ('low recharge limit', replace(LOW, current=7.), 'input window'),
        ('late boost', replace(HIGH, boost_lag_us=10000, loop=.120), 'bus window'),
        ('slow boost', replace(HIGH, boost_tau_us=9000), 'insufficient support'),
        ('unqualified efficiency', replace(HIGH, eta=.70), 'bus window'),
        ('unbudgeted input bulk', replace(HIGH, capacity=.00127), 'bus window'),
        ('early transfer', replace(HIGH, bus=47.7), 'bus window'),
        ('unreachable bypass', replace(HIGH, series=3.9, threshold=5.), 'timeout'),
    ]:
        r = transfer(case)
        assert r['result'] == expected, (name, r)
        yield dict(challenge=name, **r)


def sensitivity():
    # Compare both storage extremes using the same 20 µF allowance.
    small, large = transfer(LOW), transfer(HIGH)
    old_min = transfer(replace(LOW, capacity=.00088*.8))
    old_max = transfer(replace(HIGH, capacity=.00088*1.2+20e-6))
    assert 9. < small['min_input_V'] < old_min['min_input_V']
    assert large['min_bus_V'] > old_max['min_bus_V'] > 46.
    for label, result in [
        ('720u min', small), ('720u max plus 20u', large),
        ('880u min', old_min), ('880u max plus 20u', old_max),
        ('48V initial', transfer(replace(HIGH, bus=48.))),
        ('late at target R', transfer(replace(HIGH, boost_lag_us=10000))),
        ('late at high R', transfer(replace(HIGH, boost_lag_us=10000, loop=.120))),
    ]:
        assert (result['result'] == 'inside') == (label != 'late at high R')
        yield dict(trial=label, **result)


def sweep():
    # Endpoint sweep at low input where charge and sag are largest.
    for bus, cap, limit, series, bypass in product((48.2, 48.4), CIN,
                                    (9., 11.), (3.135, 3.465), (10., 12.)):
        yield Transfer(bus=bus, capacity=cap, current=limit, series=series, threshold=bypass)
    for v, cap, limit in product(PACKS[1:], CIN[::2], (9., 11.)):
        yield Transfer(post=v, capacity=cap, current=limit)
    for v in PACKS:
        yield Transfer(post=v, capacity=CIN[-1], bank=BUS_MAX)


def schematic():
    """Bind load and storage assumptions to the KiCad register and pin export."""
    pins = {(r['ref'], int(r['pin'])): r for r in read('electronics/distribution/Pins.csv')
            if r['ref'] in {'J91005', 'J9671', 'U91001', 'R414', 'R91101', 'R91106',
                             'R91206', 'R91002', 'R91003', 'C91001', 'C91003', 'R2504'}}
    for ref, nets in {
        'J91005': ('/START_P', '/START_N'),
        'J9671': ('/StartTap/TAP_OUT', '/StartTap/PRESS_N'),
        'C91001': ('/VIN_PRI', '/PRI_RET'),
        'C91003': ('/RUN12', '/HEAD_RET_SHARED'),
        'R91106': ('/ColdSwitch/C_PRE', '/VIN_PRI'),
        'R91206': ('R_PRE', '/VIN_PRI'),
        'R414': ('/PRE_R', '/LV_IN'),
    }.items():
        assert all(pins[ref, n]['net'] == net for n, net in enumerate(nets, 1))
    for ref, prefix in [('C91001', '4 × 180u'), ('C91003', '2 × 1200u'),
                        ('R91101', '5m6'), ('R91106', '12 Ω'), ('R91206', '3.3 Ω'),
                        ('R414', '22 Ω'), ('R91002', '7k5'), ('R91003', '3k3'),
                        ('U91001', 'CQB100W8-36S12N')]:
        assert pins[ref, 1]['value'].startswith(prefix), ref
    assert pins['R2504', 1]['dnp'] == '1'
    assert pins['U91001', 3]['net'] == '/PRI_RET'
    assert pins['U91001', 4]['net'] == '/HEAD_RET_SHARED'
    assert CAP == 4*180e-6 and OUTPUT_C == 2*1200e-6


def replay():
    assert __debug__
    schematic()
    fitted = [r['MPN'] for r in read('electronics/interfaces/Parts.csv') if r['Ref'] == 'U2501']
    assert fitted == ['CQB100W8-36S12N']
    assert 8.5 < COLD_MIN_A < COLD_MAX_A < 11.1
    charge = [precharge(v, r, c, IDLE_A) for v, r, c in product(PACKS, (11.4, 12.6), CIN)]
    assert all(r['result'] == 'inside' for r in charge)
    assert precharge(31.5, 12.6, CIN[-1], .025)['result'] == 'reject'
    assert ramp(11., leakage=.004) is None
    assert clock() and not any((clock(rails_mV=20), clock(missing=True), clock(drift=6)))
    assert all(clock(high_ticks=k)==(380<=k<=420) for k in (379,380,400,420,421,500,600))
    split = list(split_role())
    assert 7.5 < max(s['S01_A'] for s in split) < 8.
    pos = list(positions())
    assert len(pos) == 192 and sum(p['hypothetical_starter'] != '-' for p in pos) == 24
    assert hold(50)['result'] == 'inside' and hold(120)['result'] == 'reject'
    assert TRUNK_LO > 10.8
    xfers = [transfer(x) for x in sweep()]
    assert all(r['result'] == 'inside' for r in xfers)
    for case in (LOW, HIGH, replace(HIGH, current=11., threshold=12., series=3.135)):
        trial, fine = transfer(case), transfer(case, step_us=.5)
        for key in ('min_bus_V', 'min_input_V', 'path_J'):
            assert abs(trial[key]-fine[key]) < .002
    return {'Stages': list(stage_table()), 'LoadRamps': list(load_ramps()), 'Precharge': charge,
            'Source': list(sources()), 'Split': split, 'Transfer': xfers, 'Faults': list(faults()),
            'Challenge': list(wiring_challenge()), 'Sensitivity': list(sensitivity()),
            'Hold': [hold(t) for t in (0, 50, 80, 100, 120)], 'Sequence': list(cases()),
            'Positions': pos}


def render(rows):
    f = StringIO()
    writer = csv.DictWriter(f, fieldnames=(*rows[0], 'status'), lineterminator='\n')
    writer.writeheader()
    for row in rows:
        fields = {k: f'{v:.6f}' if isinstance(v, float) else v for k, v in row.items()}
        writer.writerow(dict(**fields, status='HOLD'))
    return f.getvalue()


def run_rtl():
    opts = ['-B' + os.environ['IVL_PATH']] if os.environ.get('IVL_PATH') else []
    with tempfile.TemporaryDirectory(prefix='start-clock-') as tmp:
        subprocess.run(['iverilog', *opts, '-Wall', '-g2012', '-s', 'transfer_tb',
                        '-o', 'transfer', HERE.parents[1] / 'firmware/sync/station.v',
                        HERE.parents[1] / 'firmware/sync/observer.v',
                        HERE / 'transfer_tb.sv'], cwd=tmp, check=True)
        subprocess.run(['vvp', 'transfer'], cwd=tmp, check=True)


def main():
    parser = argparse.ArgumentParser()
    opt = parser.add_mutually_exclusive_group(required=True)
    opt.add_argument('--write', action='store_true')
    opt.add_argument('--check', action='store_true')
    parser.add_argument('--rtl', action='store_true', help='also exercise station clock RTL')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Assertions required')
    tables = replay()
    files = {f'{k}.csv': render(v) for k, v in tables.items()}
    files["Transfer.svg"] = draw(LOW, HIGH)
    for name, body in files.items():
        path = HERE / name
        if args.write:
            path.write_text(body, encoding='utf8')
        elif path.read_text(encoding='utf8') != body:
            raise SystemExit('Review stale evidence in ' + name)
    if args.rtl:
        run_rtl()
    t = tables['Transfer']
    print(f"Replayed {len(t)} transfers, {len(tables['Sequence'])} sequence faults, "
          f"{len(tables['Positions'])} positions. Min input {min(r['min_input_V'] for r in t):.3f} V, "
          f"min bus {min(r['min_bus_V'] for r in t):.3f} V. Model only. HOLD.")


if __name__ == '__main__':
    main()
