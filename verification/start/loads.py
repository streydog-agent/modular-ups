"""Derive the sequenced loads from the existing three-station allocations."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(name):
    with (ROOT / name).open(newline='', encoding='utf8') as f:
        return list(csv.DictReader(f))


def budgets():
    rows = read('verification/shared/Demand.csv')
    assert {(r['location'], r['units']) for r in rows} == {('H', '1'), ('S', '3')}
    cost = {r['load']: float(r['SYS12']) + sum(float(r[k]) for k in
            ('SYS5', 'SYS3V3', 'SYS10V5')) / .8 for r in rows}
    assert len(cost) == len(rows)
    all_run = sum(cost[r['load']] * int(r['units']) for r in rows)
    fan, coils, control, ac = (cost[k] for k in
                ('Fan', 'Coils and drivers', 'Fan branch overhead', 'Inverter coils RFQ'))
    hold = fan + coils + control
    ready = all_run - 3 * hold - ac
    result = {}
    for stage, n, motor, arm, inverter in (
        ('logic', 0, 0, 0, False),
        ('fan1', 0, 3, 0, False),
        ('coil1', 0, 1, 2, False),
        ('transfer', 1, 0, 0, False),
        ('fan2', 1, 3, 0, False),
        ('coil2', 1, 1, 2, False),
        ('fan3', 2, 3, 0, False),
        ('coil3', 2, 1, 2, False),
        ('run', 3, 0, 0, True),
        ('all_pickup', 0, 3, 2, True),
    ):
        incoming = int(motor != 0) if stage != 'all_pickup' else 3
        branch = motor * fan + arm * coils + control if incoming else 0.
        load = ready + n * hold + incoming * branch + int(inverter) * ac
        result[stage] = dict(stage=stage, running=n, picking_up=incoming,
                             fan_multiplier=motor, coil_multiplier=arm, AC_requested=int(inverter),
                             SYS12_W=load, hottest_branch_A=max(branch, hold if n else 0.) / 12)
    for r in read('verification/shared/Feeders.csv'):
        if r['rail'] == 'SYS12' and r['case'] in ('run', 'pickup'):
            key = 'run' if r['case'] == 'run' else 'all_pickup'
            assert abs(result[key]['SYS12_W'] - float(r['source_W'])) < 1e-6
    assert all((r['hottest_branch_A'] < .95) == (k != 'all_pickup') for k, r in result.items())
    return result


BUDGET = budgets()
BUS = {r['store']: float(r['nominal_uF']) * 1e-6 for r in read('verification/fuses/Storage.csv')}
assert abs(BUS['head'] - .0408) < 1e-8 and abs(BUS['C502'] - .000820) < 1e-8
LIMITS = {r['monitor']: (float(r['UV_rise_max_V']), float(r['OV_rise_min_V']))
          for r in read('verification/shared/Thresholds.csv')}
RAILS = {r['rail']: (float(r['UV_room_mV']), float(r['OV_room_mV']))
         for r in read('electronics/distribution/SharedHead/Windows.csv') if r['case'] == 'selected'}
PHASES = tuple((int(r['CH1_ticks']), int(r['CH2_ticks']))
               for r in read('firmware/sync/Phases.csv') if r['stations'] == '3')
assert PHASES == ((0, 500), (333, 833), (667, 167))
assert set(RAILS) == {'SYS5', 'SYS3V3', 'SYS10V5'}
