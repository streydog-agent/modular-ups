"""Independent structural fault insertion for the held auxiliary design. Read only."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
from math import log
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
E = HERE.parents[1] / 'electronics'
I = E / 'interfaces'
SYNC = E.parent / 'firmware/sync'
REJECTED = Counter()


def rows(path):
    with path.open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def reject(check, *args):
    """A mutation must hit a deliberate assertion. Missing input and other errors propagate."""
    try:
        check(*args)
    except AssertionError:
        REJECTED[check.__name__] += 1
        return
    raise AssertionError(f'Injected defect passed {check.__name__}')


def board_boundary():
    baseline = rows(HERE / 'Boards.csv')
    assert {r['Board'] for r in baseline if r['Role'] == 'station'} == {'Power', 'Control'}
    assert len(baseline) == 6 and sum(int(r['Compact']) for r in baseline) == 10
    for row in baseline:
        name = row['Board']
        assert int(row['Compact']) == (3 if row['Role'] == 'station' else 1)
        path = E / name / (name + '.kicad_pcb')
        # The cold-start carrier replaces the prior 36–75 V board in place.
        # P40 changes U3805 second-decade routing. Keep both prior hashes.
        key = {'Carrier': 'SHA256_new_carrier', 'ClockHead': 'SHA256_P40'}.get(name, 'SHA256_f4137c8')
        assert sha256(path.read_bytes()).hexdigest() == row[key], name
    assert {f.stem for f in E.glob('*/*.kicad_pcb')} == {r['Board'] for r in baseline}
    sup = rows(E / 'Supervisor/Parts.csv')
    for variant in ('Compact', 'Expansion', 'Instrument'):
        assert {r['Reference'] for r in sup if r[variant] == 'DNP'} == {
            'R2627', 'R2628', 'R3120', 'R3121', 'R3122', 'R3123', 'R3220', 'R3221', 'R3222', 'R3223'}


CONTROL_OPEN = set('JP602 R535 R546 R8405 R8408'.split())
INTERFACE_OPEN = set(('R90001 R90006 R2504 R5016 R90086 R90087 R90100 R90101 U90067 JP401 '
                      'R90170 R90177 R90179 R90181 R90182 R90188 R90190 R90198 R90346').split())


def omissions(parts, control):
    assert {ref for ref, item in control.items() if item['dnp'] == '1'} == CONTROL_OPEN
    assert {ref for ref, item in parts.items() if item['Kind'] == 'DNP'} == INTERFACE_OPEN
    for ref in INTERFACE_OPEN:
        assert parts[ref]['MPN'] == 'DNP' and parts[ref]['Status'] == 'HOLD', ref
        assert all(parts[ref][key + '_qty'] == '0'
                   for key in ('Compact', 'Expansion', 'Single', 'Instrument')), ref


TRUNK = dict(zip('P1 P2 P3 P4 S1 S2 S3 S4 S5 S6 S7 S8 S9 S10'.split(),
                 'SRC_SUM BUS_RET AUX12 AUX_R CANH CANL RUN_A_P RUN_A_N RUN_B_P RUN_B_N '
                 'HEALTH_F_A HEALTH_R DOCK_F_A DOCK_R'.split()))
CLOCK = 'CLK5_ISO CLK_A CLK_B CLK_R_ISO'.split()


def harness(count):
    """Generate expected records independently for each physical station, occupied or vacant."""
    for pin, rail in TRUNK.items():
        prior = 'Head.J106.' + pin
        for n in range(1, count + 1):
            station = f'S{n:02}.'
            left, right = station + 'J105A.' + pin, station + 'J105B.' + pin
            yield rail, prior, left
            yield rail, left, right
            if rail in ('CANH', 'CANL'):
                yield rail, left, station + ('Control.J7403.1' if rail == 'CANH' else 'Control.J7402.1')
            prior = right
        tail = {'S1': '1301.1', 'S2': '1301.2', 'S7': '1302.1', 'S8': '1302.2',
                'S9': '1303.1', 'S10': '1303.2'}
        if pin in tail:
            yield rail, prior, 'Tail.J107.' + pin
            yield rail, 'Tail.J107.' + pin, 'Tail.J' + tail[pin]
        else:
            yield rail, prior, 'insulated NC'
    for pin, rail in enumerate(CLOCK, 1):
        prior = f'ClockHead.J3801.{pin}'
        for n in range(1, count + 1):
            yield rail, prior, f'S{n:02}.Control.J1801.{pin}'
            prior = f'S{n:02}.Control.J1802.{pin}'
        yield rail, prior, f'Tail.J1806.{pin - 1}' if pin in (2, 3) else 'insulated NC'


def chain(edges, count):
    expected = Counter(harness(count))
    actual = Counter(edges)
    assert expected == actual, (count, expected - actual, actual - expected)


def vacancies(records):
    slots = {(i, 1): t for i, t in enumerate((0, 333, 667), 1)}
    slots.update({(i, 2): (t + 500) % 1000 for (i, _), t in slots.items()})
    assert len(records) == 8
    assert {r['active_positions'] for r in records} == {
        ' '.join(str(i + 1) for i in range(3) if mask >> i & 1) for mask in range(8)}
    for row in records:
        active = list(map(int, row['active_positions'].split()))
        events = sorted((t, f'{i}.{leg}') for (i, leg), t in slots.items() if i in active)
        assert row['rising_ticks'] == ' '.join(str(t) for t, _ in events)
        assert row['cyclic_order'] == ' '.join(label for _, label in events)
        assert row['cold_only'] == 'True' and row['live_loss'] == 'all stop' and row['authorized_W'] == '0'


RETURNS = set(('PGND AUX_R BUS_RET HEAD_RET CLK_R_ISO TAPSS ISO_SRC HEALTH_R DOCK_R '
               'TEE_N RUN_R_A RUN_R_B MON_RET').split())
SUPPLIES = set(('RET10 SAFE3 OVP5_A OVP5_B TEE_EN12 COIL_RAW COIL12 TAP12 OVB12 OVA12 '
                'BAT_RAW BUS_TAP HOLD12 BR12 BUS_5V CUT12_A CUT12_B HEAD_5V BR5 MON_RAW '
                'RUN5_A RUN5_B CLK_RAW HEALTH12 DOCK12 ISO12').split())


def graph(pins, parts, omit='', shorts=()):
    """Over-connect passive branches, including capacitors, shunts and either diode direction.

    A holder is two terminals, never a parallel path. No semiconductor internals or contacts.
    """
    links = defaultdict(set)
    for ref, obj in pins.items():
        if ref == omit or not re.fullmatch(r'(R|RT|F|L|C|D|JP)\d+', ref):
            continue
        if parts[ref]['Kind'] != 'BOUNDARY' and int(parts[ref]['Compact_qty']) == 0:
            continue
        group = set(obj.values()) - {'-'}
        for node in group:
            links[node].update(group - {node})
    for a, b in shorts:
        links[a].add(b)
        links[b].add(a)
    return links


def reachable(links, start, excluded=()):
    seen = {start}
    queue = [start]
    while queue:
        for node in links.get(queue.pop(), ()):
            if node not in seen and node not in excluded:
                queue.append(node)
                seen.add(node)
    return seen


def passive(links):
    for name in RETURNS:
        assert reachable(links, name) & RETURNS == {name}, name
    # Remove returns before considering rail-to-rail shorts. Bleeders share returns by design.
    for name in SUPPLIES:
        assert reachable(links, name, RETURNS) & SUPPLIES == {name}, name
    for a, b in [('PORT_S_P', 'PORT_G_P'), ('PORT_S_N', 'PORT_G_N'), ('PORT_G_P', 'BAT_RAW'),
                 ('PORT_G_N', 'PGND'), ('HEALTH_IN', 'HEALTH_M'), ('HEALTH_M', 'HEALTH_OUT'),
                 ('HEALTH_IN', 'HEALTH_OUT'), ('DOCK_IN', 'DOCK_OUT'), ('LOCAL_SW', 'OUT_F'),
                 ('PORT_S_P', 'BAT_RAW'), ('FAN_F', 'FAN_SW'), ('ALLOW_B', 'TAPEN'),
                 ('ALLOW_A', 'LOCEN'), ('ISO_REQ', 'ISO_EN'), ('PERMIT', 'PWM_REQ'),
                 ('INPUT_LOSS_LOCAL', 'INPUT_LOSS'), ('BIAS_Q', 'BIAS_CLOSE')]:
        assert b not in reachable(links, a, RETURNS - {b}), (a, b)


def fuse_gap(links, pair):
    assert pair['2'] not in reachable(links, pair['1'], RETURNS), pair


def pinmap(pins, ref, expected):
    assert pins[ref] == {str(i): net for i, net in enumerate(expected.split(), 1)}, ref


def contacts(pins):
    assert pins['J106'] == {**TRUNK, 'S11': '-', 'S12': '-'}
    for ref in ('J1801', 'J1802', 'J3801'):
        pinmap(pins, ref, ' '.join(CLOCK))
    pinmap(pins, 'J90006', 'HEALTH_IN HEALTH_OUT DOCK_IN DOCK_OUT TEE_P TEE_N AUX12 AUX_R')
    pinmap(pins, 'K90013', 'HEALTH_IN HEALTH_M PORT_HEALTH HEALTH_CTRL_A')
    pinmap(pins, 'K90014', 'HEALTH_M HEALTH_OUT PORT_HEALTH HEALTH_CTRL_B')
    pinmap(pins, 'S90015', 'DOCK_IN DOCK_OUT DOCK_LOCAL')
    for lane, decoder in [('A', 'U90112'), ('B', 'U90118')]:
        pinmap(pins, decoder, f'RUN_{lane}_P RUN_{lane}_N SAFE3 PGND RUN_{lane}_OK PLL_{lane}')
    pinmap(pins, 'K8101', 'PORT_S_P PORT_G_P PORT_S_N PORT_G_N PORT_REQ OPEN_P OPEN_N')
    pinmap(pins, 'K90008', 'PORT_G_P BAT_RAW PORT_G_N PGND PORT2_REQ OPEN_P2 OPEN_N2')
    for side, ref in [('P', 'K90009'), ('N', 'K90010')]:
        leads = [f'{signal}_{side}' for signal in ('K', 'J', 'V', 'TH', 'TL')]
        pinmap(pins, ref, ' '.join(['SEN_' + n for n in leads] + leads + ['SEN_REQ', 'SEN_OPEN_' + side]))
    assert 'R8400' not in pins
    pinmap(pins, 'R401', 'SH_C SNS_HI SNS_LO PROT')
    pinmap(pins, 'F1401', 'BAT_RAW FAN_F')
    pinmap(pins, 'D90011', 'FAN_IN FAN_SW')
    pinmap(pins, 'D90012', 'COIL12 PGND')
    pinmap(pins, 'K501', 'LOCAL_SW OUT_F K_OUT_DRV K_OUT_FB')
    pinmap(pins, 'F501', 'OUT_F BUS_TAP')
    pinmap(pins, 'F1101', 'BUS_TAP TEE_F')
    pinmap(pins, 'J104', 'BUS_TAP TEE_N')
    pinmap(pins, 'K90011', 'PGND TEE_N RETURN_DRV RETURN_FB')
    pinmap(pins, 'D90009', 'TEE_F TEE_P')
    pinmap(pins, 'Q90009', 'TAPG TEE_F TAPSS')
    pinmap(pins, 'Q90010', 'TAPG TEE_P TAPSS')
    pinmap(pins, 'U90137', 'RET10 TEE_EN12 TEE_EN12 PGND PGND TAPEN')
    pinmap(pins, 'U90138', 'TEE_EN12 TEE_PX TEE_PRI PGND TAPSS TEE_M TEE_H TAPDRV')
    pinmap(pins, 'U90131', 'SAFE3 ISO_EN VETO_ISO PGND ISO12 ISO_H ISO_L ISO_SRC')
    for ref, net in [('R90189', 'ISO_EN'), ('R90193', 'LOCEN'), ('R90201', 'TAPEN'),
                     ('R90200', 'TEE_EN12'), ('R90204', 'BIAS_ALLOW'), ('R90325', 'FAN_RUN')]:
        pinmap(pins, ref, net + ' PGND')


def isolation_logic(pins, parts, control):
    # No extra drivers, including another output on the far side of a missing link.
    for net, terminals in {
        'TAPEN': 'R90198.2 R90201.1 U90137.6',
        'ISO_EN': 'R90188.2 R90189.1 U90131.2',
        'LOCEN': 'R90190.2 R90193.1 U90134.4',
        'PWM_REQ': 'R90177.2 R90178.1 TP1351.1',
        'BIAS_CLOSE': 'R90346.2 R90347.1 K90015.3',
    }.items():
        found = {f'{ref}.{i}' for ref, obj in pins.items() for i, name in obj.items() if name == net}
        assert found == set(terminals.split()), (net, found)
    # An open control wire must not combine equal pull-ups to different 3.3 V supplies.
    assert control['R8311']['pins'] == '1=V3V3 2=INPUT_LOSS' and control['R8311']['value'] == '10k'
    pinmap(pins, 'R90174', 'SAFE3 INPUT_LOSS_LOCAL')
    pinmap(pins, 'Q90013', 'INPUT_LOSS_N PGND INPUT_LOSS')
    pinmap(pins, 'R90355', 'INPUT_LOSS_N PGND')
    assert parts['Q90013']['MPN'] == 'BSS138W-7-F'
    assert pins['U90147']['19'] == pins['U90098']['18'] == 'INPUT_LOSS_LOCAL'
    assert {r for r, group in pins.items() if 'INPUT_LOSS' in group.values()} == {'Q90013', 'J7616'}
    pinmap(pins, 'R90185', 'VETO_ISO SAFE3')
    pinmap(pins, 'R90354', 'OVP_A_BUF SAFE3')
    pinmap(pins, 'R90319', 'OVPG_A PGND')
    assert parts['R90354']['MPN'] == parts['R90319']['MPN'] == 'RC0603FR-07470RL'
    pinmap(pins, 'U90132', 'OVPG_A OVP_A_BUF PGND VETO_ISO SAFE3')
    for k, name in enumerate(('RET_PG', 'OVPG_A', 'OVPG_B'), 1):
        pinmap(pins, f'R9035{k}', name + '_RAW PGND')
        pinmap(pins, f'U9017{k}', f'- {name}_RAW PGND {name} SAFE3')
    pinmap(pins, 'U90174', '- OVP_A PGND OVP_A_BUF SAFE3')
    for ref in ['U90090', 'U90093', 'U90105']:
        assert parts[ref]['MPN'] == 'SN74LVC1G14DBVR', ref
    for ref in ['U90171', 'U90172', 'U90173', 'U90174']:
        assert parts[ref]['MPN'] == 'SN74LVC1G17DBVR', ref


def arm_logic(pins, parts):
    """Ideal powered logic at the pin numbers. Start with both latches set, no new arm edges."""
    gates = [90094, 90110, 90111, 90113, 90114, 90115, 90119, 90120, 90121, 90124, 90125, 90126, 90127]
    for ref in gates:
        assert parts[f'U{ref}']['MPN'] == 'SN74LVC1G11DBVR'
    pinmap(pins, 'U90124', 'HELD_A PGND VETO_A ALLOW_A SAFE3 PROOF_OK')
    pinmap(pins, 'U90125', 'HELD_B PGND VETO_B ALLOW_B SAFE3 POWER_OK')
    for ref, lane in [('U90116', 'A'), ('U90122', 'B')]:
        assert parts[ref]['MPN'] == 'SN74LVC1G74DCUR'
        pinmap(pins, ref, f'LOCAL_ARM_{lane} TESTED_{lane} - PGND HELD_{lane} LATCH_OK_{lane} SAFE3 SAFE3')
    # Inspect the legacy Tee and current Station endpoints together. In the shared
    # population both legacy window proofs are absent, so no arm can be credited.
    for ret, va, vb, a, b, lost, wa, wb, power, fast, branch, tap in product((False, True), repeat=12):
        level = dict(RET_PG_RAW=ret, OVPG_A_RAW=va, OVPG_B_RAW=vb, OVP_A=a, OVP_B=b,
                     INPUT_LOSS_LOCAL=lost, CLOCK_WD_A=wa, CLOCK_WD_B=wb, SAFE3=True, PGND=False,
                     POWER_OK=power, FAST_TRIP_N=fast, BRANCH_TRIP_N=branch, TAP_OK=tap)
        level.update(dict.fromkeys(('PRE_FAIL_N RUN_A_OK RUN_B_OK PLL_A PLL_B '
                                    'VETO_A VETO_B PROOF_OK PATH_PROOF HARD_OK').split(), True))
        for ref in (90171, 90172, 90173, 90174, 90090, 90093, 90105):
            p = pins[f'U{ref}']
            level[p['4']] = level[p['2']] ^ (ref in (90090, 90093, 90105))
        veto = pins['U90132']
        level[veto['4']] = level[veto['2']] if level[veto['1']] else True  # R90185
        assert level['VETO_ISO'] == (a or not va)
        for ref in gates:
            p = pins[f'U{ref}']
            level[p['4']] = all(level[p[i]] for i in '136')
            if ref in (90115, 90121):
                latch = pins[f'U{ref+1}']
                level[latch['5']] = level[latch['6']]  # clear dominates prior true Q
        assert level['STOP_PASS'] == (fast and branch and tap)
        assert level['SOURCE_PASS'] == (fast and not lost)
        common = ret and va and vb and not lost and power and fast and branch and tap
        assert level['ALLOW_A'] == (common and wa)
        assert level['ALLOW_B'] == (common and wb)
        assert level['EXT_OK'] == level['PERMIT'] == (common and wa and wb)


def bias_logic(pins, parts):
    """Drive explicit RFQ outputs. Test all set, retain and clear decisions before the DNP."""
    for ref, gate in [('U90180', '21'), ('U90181', '74'), ('U90182', '32')]:
        assert parts[ref]['MPN'] == 'SN74HCS' + gate + 'PWR', ref
        assert pins[ref]['14'] == 'SAFE3' and pins[ref]['7'] == 'PGND'
    pinmap(pins, 'K90015', 'FAN_F FAN_SW BIAS_CLOSE BIAS_OPEN')
    pinmap(pins, 'R90346', 'BIAS_Q BIAS_CLOSE')
    pinmap(pins, 'R90347', 'BIAS_CLOSE PGND')
    pinmap(pins, 'U90181', 'BIAS_CLR_N SAFE3 BIAS_ARM SAFE3 BIAS_Q - PGND - - SAFE3 PGND PGND PGND SAFE3')
    pinmap(pins, 'U309', 'VPOST_A VRAW_A VLV_A LOCAL_ID_OK START_OK RUN_WIN SAFE3 PGND')
    assert [pins['U90147'][str(i)] for i in (11, 12, 14, 16, 17, 20, 21, 24, 25, 26, 27, 28, 29)] == (
        'COIL12 FAN_RPM AIRFLOW BIAS_OPEN BIAS_ALLOW START_OK RUN_WIN COIL_FLT_N '
        'BIAS_KEEP BIAS_ARM BIAS_GRACE RESET_LOCAL PACK_PROOF'.split())
    for suffix, net in zip('40 41 42 43 44 45 48 49 50'.split(),
                           ('PORT_REQ PORT_HEALTH PORT_LOCKED RET_OK INPUT_LOSS_N BIAS_GRACE '
                            'BIAS_ARM BIAS_KEEP PORT2_REQ').split()):
        pinmap(pins, 'R903' + suffix, net + ' PGND')
    g, latch, hold = (pins[r] for r in ['U90180', 'U90181', 'U90182'])
    for values in product((False, True), repeat=11):
        req, health, lock, req2, keep, retained, grace, loss, old, prev, arm = values
        level = dict(PORT_REQ=req, PORT_HEALTH=health, PORT_LOCKED=lock, PORT2_REQ=req2,
                     BIAS_KEEP=keep, RET_OK=retained, BIAS_GRACE=grace, INPUT_LOSS_N=not loss,
                     BIAS_ARM=arm, PGND=False, SAFE3=True)
        level[g['6']] = all(level[g[i]] for i in '1245')
        level[hold['3']] = level[hold['1']] or level[hold['2']]
        level[g['8']] = all(level[g[i]] for i in ('9', '10', '12', '13'))
        q = level[latch['2']] if level[latch['3']] and not prev else old
        level[latch['5']] = level[latch['1']] and q
        pack = req and health and lock and req2
        assert level['PACK_PROOF'] == pack
        assert level['BIAS_Q'] == (pack and keep and retained and (grace or not loss)
                                   and (old or (arm and not prev))), values


def limits():
    # Chain allocations exclude bank bleeders. This is an optimistic current floor for that trial.
    chain_rows = rows(HERE / 'Chain.csv')
    active, vacant = [r for r in chain_rows if float(r['AUX12_V']) == 10.8]
    assert (active['packs'], vacant['packs']) == ('3', '2')
    assert active['stations'] == vacant['stations'] == '3' and active['input_A'] == vacant['input_A']
    banks = {r['rail']: float(r['bulk_mF']) for r in rows(HERE / 'Stores.csv')}
    watts = float(active['head_W']) + 14 * float(active['station_W'])
    bulk = banks.pop('HOLD12') + 14 * sum(banks.values())
    assert watts / 10.8 > 17 and watts / 12 + .020 * bulk > 17
    assert round(watts, 3) == 191.989 and round(bulk, 1) == 287.2
    gaps = {r['stations']: r for r in rows(SYNC / 'Spacing.csv')}
    for n in ('14', '16'):
        assert gaps[n]['status'] == 'excluded' and float(gaps[n]['trial_min_gap_ns']) < 0
    bleeds = rows(HERE / 'Bleeds.csv')
    idle = sum(float(r['nominal_V'])**2 / int(r['ohm']) for r in bleeds if int(r['units']) == 3)
    assert round(idle, 3) == 1.016 and idle > .5
    low = next(r for r in rows(HERE / 'Cooling.csv')
               if float(r['BAT_RAW_V']) == 10.4 and r['motor_x'] == r['coil_x'] == '1')
    minimum_efficiency = float(low['PVOUT_W']) / (float(low['PVIN_V']) * (.8 - .075))
    assert round(minimum_efficiency, 4) == .7742
    # Rejected direct receiver. Time per volt through the 0.8 to 2 V transition band.
    assert round((100 / 11) * 7.5 * log(2.2) / 1.2, 1) == 44.8
    assert round(10 * 3.5 * log(2.5 / 1.3) / 1.2, 1) == 19.1
    # At the lower threshold, falling to ground is slower than rising to 3.0 V at 2.0 V.
    assert .470 * 1.01 * 15 / .8 < 10 < .470 * 1.01 * 20 / .8
    assert round(2 * 3.6**2 / (470 * .99) * 1000, 1) == 55.7


def challenge_wiring(pins, parts, control):
    contacts(pins)
    isolation_logic(pins, parts, control)
    arm_logic(pins, parts)
    bias_logic(pins, parts)

    def changed(ref, number, net):
        assert pins[ref][number] != net
        return {**pins, ref: {**pins[ref], number: net}}

    for ref, pin, net in [('U90137', '5', 'TAPEN'), ('U90138', '5', 'PGND'),
                          ('U90131', '3', 'ISO_EN'), ('J1802', '2', 'CLK_B'),
                          ('D90011', '1', 'FAN_SW'), ('D90012', '1', 'PGND'),
                          ('R90201', '2', 'SAFE3'), ('K90008', '3', 'PGND')]:
        reject(contacts, changed(ref, pin, net))
    reject(isolation_logic, changed('Q90013', '3', 'INPUT_LOSS_LOCAL'), parts, control)
    reject(isolation_logic, changed('U90147', '17', 'BIAS_CLOSE'), parts, control)
    reject(isolation_logic, changed('U90132', '2', 'OVP_A'), parts, control)
    for ref, pin, net in [('U90174', '2', 'OVP_B'), ('U90094', '6', 'OVPG_A'),
                          ('U90110', '3', 'SAFE3'), ('U90111', '1', 'SAFE3'),
                          ('U90113', '6', 'OVN_A'), ('U90119', '6', 'OVN_B'),
                          ('U90111', '3', 'SAFE3'), ('U90121', '6', 'CLOCK_WD_A')]:
        reject(arm_logic, changed(ref, pin, net), parts)
    for ref, pin, net in [('U90180', '5', 'PORT_REQ'), ('U90180', '13', 'SAFE3'),
                          ('U90182', '2', 'SAFE3'), ('K90015', '3', 'PORT_HEALTH'),
                          ('R90347', '2', 'SAFE3'), ('U90181', '1', 'SAFE3')]:
        reject(bias_logic, changed(ref, pin, net), parts)


def main():
    REJECTED.clear()
    board_boundary()
    control = {r['reference']: r for r in rows(E / 'Parts.csv') if r['board'] == 'Control'}
    parts = {r['Ref']: r for r in rows(I / 'Parts.csv')}
    pins = defaultdict(dict)
    for r in rows(I / 'Pins.csv'):
        assert r['Pin'] not in pins[r['Ref']]
        pins[r['Ref']][r['Pin']] = r['Net']
    omissions(parts, control)
    for ref in CONTROL_OPEN:
        reject(omissions, parts, {**control, ref: dict(control[ref], dnp='0')})
    for ref in INTERFACE_OPEN:
        reject(omissions, {**parts, ref: dict(parts[ref], Compact_qty='1')}, control)
    edges = defaultdict(list)
    for r in rows(I / 'Bindings.csv'):
        edges[r['Scope']].append((r['Net'], r['From'], r['To']))
    for count in (1, 3, 14, 16):
        chain(edges[f'N{count}'], count)
    compact = edges['N3']
    for i in range(len(compact)):
        reject(chain, compact[:i] + compact[i+1:], 3)
    reject(chain, compact + [('BAT_RAW', 'S01.K90008.2', 'S02.K90008.2')], 3)
    reject(chain, compact + [('CLK_A', 'S01.Control.J1802.2', 'S02.Control.J1801.3')], 3)
    records = rows(SYNC / 'Vacancies.csv')
    vacancies(records)
    reject(vacancies, [dict(r, rising_ticks='0 500') if r['active_positions'] == '2' else r
                       for r in records])
    links = graph(pins, parts)
    passive(links)
    for group in (RETURNS, SUPPLIES):
        for short in combinations(sorted(group), 2):
            a, b = short
            reject(passive, {**links, a: links[a] | {b}, b: links[b] | {a}})
    for short in [('TEE_H', 'PGND'), ('CLK_RAW', 'AUX_R'), ('PORT_G_N', 'PGND'),
                  ('HEALTH_IN', 'HEALTH_OUT'), ('FAN_F', 'FAN_SW'), ('ALLOW_B', 'TAPEN'),
                  ('BIAS_Q', 'BIAS_CLOSE'), ('INPUT_LOSS_LOCAL', 'INPUT_LOSS')]:
        reject(passive, graph(pins, parts, shorts=[short]))
    for fuse in 'F501 F1101 F1401 F90009 F90010 F90011 F2502 F3801'.split():
        fuse_gap(graph(pins, parts, omit=fuse), pins[fuse])
        reject(fuse_gap, links, pins[fuse])  # installed link simulates a permanent bridge
    challenge_wiring(pins, parts, control)
    limits()
    print(f'Rejected {REJECTED.total()} injected defects. Checked six PCB files, 4096 arm cases '
          'and 2048 bias transitions. Ideal logic only. HOLD.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    main()
