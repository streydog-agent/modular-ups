"""Physical boundary checks and loss-of-bias screens. No safety or timing credit."""
import csv
from collections import defaultdict
from pathlib import Path
from itertools import product
from typing import NamedTuple

H, S = 'HEAD_RET_SHARED', 'STN_RET_HIGH_CURRENT'
RAILS = ('SYS12', 'SYS5', 'SYS3V3', 'SYS10V5')
WAYS = ('BUS48', 'SYS_RET', *RAILS)
OPEN_HEAD = {'R2504', 'R91199', 'R91299', 'R91501', 'R91601', 'R91701'}
OPEN_STATION = {'R97040', 'R97041', 'R97042', 'Q9675', 'R90190', 'R90198', 'R90346', 'JP401', 'R97700', 'R97701'}

# Required interfaces, in pin number order unless explicitly numbered.
# These are fixed across receipt regeneration, including the proof polarities,
# A/B channels, spare signal pins and individual Kelvin and gate returns.
SHAREDHEAD = """
C92001 BR12_HOLD HEAD_RET_SHARED
C92002 BR5_HOLD HEAD_RET_SHARED
J9106 P1=BUS48 P2=SYS_RET P3=SYS12 P4=SYS5 P5=SYS3V3 P6=SYS10V5
J91005 START_P START_N
J93011 S1=CANH S2=CANL S3=RUN_A_P S4=RUN_A_N S5=RUN_B_P S6=RUN_B_N S7=HEALTH_F S8=HEALTH_R S9=DOCK_F S10=DOCK_R S11=unconnected-(J93011-PadS11) S12=unconnected-(J93011-PadS12)
J94009 FIELD_RX LIMIT_RX DEAD_RX
NT91001 HEAD_RET_SHARED SYS_RET
R92001 BR12_HOLD HEAD_RET_SHARED
R92002 BR5_HOLD HEAD_RET_SHARED
T94010 FIELD_RX LIMIT_RX DEAD_RX AC_SENSE_V AC_SENSE_I PEAK_TRIP MON_5V HEAD_RET_SHARED
U91000 RUN12 RUN_VALID SOURCE_OK HEAD_RET_SHARED M1_CLEAR SYS12 XFER_OK SUPPLY_OK
U92001 SYS12 HEAD_RET_SHARED DRV_OK BR12_HOLD HEAD_RET_SHARED
U92002 BR12_HOLD HEAD_RET_SHARED BRAKE_OV BRAKE_OK
U92003 SYS5 HEAD_RET_SHARED CMP_OK BR5_HOLD HEAD_RET_SHARED
U92004 BR5_HOLD HEAD_RET_SHARED BRAKE_OV
U92005 SYS12 SYS5 HEAD_RET_SHARED CUT12_A CUT5_A CUT_A_OK
U92006 CUT12_A CUT5_A HEAD_RET_SHARED SAFE_ARM_A EDM_A
U92007 SYS12 SYS5 HEAD_RET_SHARED CUT12_B CUT5_B CUT_B_OK
U92008 CUT12_B CUT5_B HEAD_RET_SHARED SAFE_ARM_B EDM_B
U92009 SYS3V3 HEAD_RET_SHARED METER_3V3 METER_OK
U92010 METER_3V3 HEAD_RET_SHARED DC_VALID
U93001 SYS3V3 HEAD_RET_SHARED CTRL_3V3 CTRL_OK
U93002 CTRL_3V3 HEAD_RET_SHARED START_EDGE RESET_EDGE CTRL_PROOF XFER_REQ M1_CLEAR CAN_RX H_POST_RX H_CLEAR_RX N_PROOF COLD_OPEN LOCK_COLD RUN_VALID CLK_PROOF DC_VALID H_HEAD_TRAIN CUT_A_OK CUT_B_OK ARM_A ARM_B EDM_A EDM_B COLD_READY CAN_TX
U93003 SYS5 SYS3V3 HEAD_RET_SHARED CLOCK_5V CLOCK_3V3 CLK_OK
U93004 CLOCK_5V CLOCK_3V3 HEAD_RET_SHARED CLK_PROOF
U93005 SYS5 HEAD_RET_SHARED RUN5_A RUN_A_OK
U93006 RUN5_A HEAD_RET_SHARED SAFE_ARM_A RUN_A_P RUN_A_N
U93007 SYS5 HEAD_RET_SHARED RUN5_B RUN_B_OK
U93008 RUN5_B HEAD_RET_SHARED SAFE_ARM_B RUN_B_P RUN_B_N
U93009 SYS5 HEAD_RET_SHARED CAN_HEAD CAN_OK
U93010 CAN_HEAD HEAD_RET_SHARED CANH CANL CAN_RX CAN_TX CTRL_3V3
U94001 SYS12 SYS5 HEAD_RET_SHARED DOCK12 DOCK5 DOCK_OK
U94002 DOCK12 DOCK5 HEAD_RET_SHARED DOCK_F DOCK_R DOCK_VALID
U94003 SYS12 SYS5 HEAD_RET_SHARED HEALTH12 HEALTH5 HEALTH_OK
U94004 HEALTH12 HEALTH5 HEAD_RET_SHARED HEALTH_F HEALTH_R HEALTH_VALID
U94005 SYS12 SYS5 HEAD_RET_SHARED MON_12V MON_5V MON_OK
U94006 MON_12V MON_5V HEAD_RET_SHARED AC_SENSE_V AC_SENSE_I STAGE_SAFE PEAK_TRIP
U94007 SYS12 HEAD_RET_SHARED AC_ENABLE COIL12_SW COIL_OK
U94008 COIL12_SW HEAD_RET_SHARED SAFE_ARM_A SAFE_ARM_B COIL_FB
U95001 DRV_OK CMP_OK CUT_A_OK CUT_B_OK METER_OK BRAKE_OK DC_VALID SUPPLY_OK SYS5_OK SYS3V3_OK SYS10V5_OK CLK_PROOF CTRL_3V3 HEAD_RET_SHARED HEAD_GOOD
U95002 CTRL_OK CLK_OK RUN_A_OK RUN_B_OK CAN_OK DOCK_OK HEALTH_OK MON_OK DOCK_VALID HEALTH_VALID CTRL_PROOF CTRL_3V3 HEAD_RET_SHARED FIELD_GOOD
U95003 HEAD_GOOD FIELD_GOOD EDM_A EDM_B RESET_EDGE START_EDGE CTRL_3V3 HEAD_RET_SHARED ARM_A ARM_B
U95004 SAFE_ARM_A SAFE_ARM_B STAGE_SAFE COIL_OK COIL_FB XFER_OK CTRL_3V3 HEAD_RET_SHARED AC_ENABLE
"""

SHAREDSTATION = """
B1401 COIL12 STN_RET_HIGH_CURRENT FAN_RPM FAN_PWM
D501 L_IN STN_RET_HIGH_CURRENT
D503 LEG_H HV_LOCAL
D504 HV_LOCAL OUT_AN
D90008 OUT_K LOCAL_SW
D90009 TEE_F BUS48
D90012 COIL12 STN_RET_HIGH_CURRENT
F501 OUT_F BUS_TAP
F1101 BUS_TAP TEE_F
F1401 SYS12 FAN_F
F9601 SYS5 F_V5
F9602 SYS3V3 F_V3V3
F9603 SYS10V5 F_V10_AUX
F90009 SYS12 F_RET10
J101 PORT_P PORT_N
J104 BUS_TAP STN_RET_HIGH_CURRENT
J9601 P1=BUS48 P2=SYS_RET P3=SYS12 P4=SYS5 P5=SYS3V3 P6=SYS10V5
J9602 CLK_A CLK_B K_P J_P K_N J_N
J9603 PATH_TEST
JP401 LV_IN L_IN
K401 PROT PRE_R PRE_DRIVE PRE_FB
K402 PROT LV_IN MAIN_DRIVE MAIN_FB
K501 LOCAL_SW OUT_F K_OUT_COIL K_OUT_SENSE
K8101 PORT_S_P PORT_G_P PORT_S_N PORT_G_N PORT_REQ OPEN_P OPEN_N
K90008 PORT_G_P BAT_RAW PORT_G_N STN_RET_HIGH_CURRENT PORT2_REQ OPEN_P2 OPEN_N2
K90015 FAN_F FAN_SW BIAS_CLOSE BIAS_OPEN
Q90007 LOCG OUT_K LOCSS
Q90008 LOCG LOCAL_SW LOCSS
Q90009 TAPG TEE_F TAPSS
Q90010 TAPG BUS48 TAPSS
R414 PRE_R LV_IN
R502 OUT_AN OUT_KP OUT_K OUT_KN
TP1202 OUT_KN
TP1203 OUT_KP
R90190 ALLOW_A LOCEN
R90198 ALLOW_B TAPEN
R90346 BIAS_Q BIAS_CLOSE
R90347 BIAS_CLOSE STN_RET_HIGH_CURRENT
R96511 LOCEN STN_RET_HIGH_CURRENT
R96512 TAPEN STN_RET_HIGH_CURRENT
R96521 LOCG LOCSS
R96522 TAPG TAPSS
U404 COIL12 STN_RET_HIGH_CURRENT PRE_REQ MAIN_REQ PRE_DRIVE MAIN_DRIVE RELAY_CUT
W9601 SYS_RET STN_RET_HIGH_CURRENT
X9601 F_RET10 STN_RET_HIGH_CURRENT RET10
X9604 F_V5 STN_RET_HIGH_CURRENT V5
X9605 F_V3V3 STN_RET_HIGH_CURRENT V3V3
X9606 F_V10_AUX STN_RET_HIGH_CURRENT V10_AUX
X9611 RET10 STN_RET_HIGH_CURRENT RET_PG
X9614 V5 STN_RET_HIGH_CURRENT
X9615 V3V3 STN_RET_HIGH_CURRENT
X9616 V10_AUX STN_RET_HIGH_CURRENT BIAS_OK
X9620 1=V3V3 2=V5 3=STN_RET_HIGH_CURRENT 4=RET_PG 7=BIAS_OK 8=JAW_OK 9=CLK_OK 10=AIR_OK 11=P2_OK 16=ALLOW_A 17=ALLOW_B 18=BIAS_Q 19=PRE_REQ 20=MAIN_REQ 21=RELAY_CUT 22=BIAS_OPEN 23=COIL_FLT_N 24=K_OUT_DRV 25=K_OUT_FB 26=PACK_CMD 27=PORT_PROOF 28=POST_OK 29=COLD_CLEAR
X9621 CLK_A CLK_B K_P J_P K_N J_N V5 V3V3 STN_RET_HIGH_CURRENT CLK_OK JAW_OK
X9622 V3V3 STN_RET_HIGH_CURRENT COIL12 FAN_RPM FAN_PWM AIR_OK
X9630 POST_P PORT_N RET10 STN_RET_HIGH_CURRENT PORT_S_P PORT_S_N
X9631 BAT_RAW STN_RET_HIGH_CURRENT V3V3 PROT PRE_FB MAIN_FB
X9632 L_IN V10_AUX STN_RET_HIGH_CURRENT LEG_H
X9633 RET10 STN_RET_HIGH_CURRENT PACK_CMD OPEN_P OPEN_N PORT_REQ PORT2_REQ OPEN_P2 OPEN_N2 PORT_PROOF
X9640 FAN_SW STN_RET_HIGH_CURRENT COIL12 COIL_FLT_N
X9651 RET10 LOCEN STN_RET_HIGH_CURRENT LOCG LOCSS
X9652 RET10 TAPEN STN_RET_HIGH_CURRENT TAPG TAPSS
X9660 RET10 STN_RET_HIGH_CURRENT K_OUT_DRV K_OUT_FB K_OUT_COIL K_OUT_SENSE
X9661 RET10 STN_RET_HIGH_CURRENT SYS_RET PATH_TEST P2_OK
"""


# Leading slash means sheet-local. No alias from a cold or selected
# primary return to the common secondary. No raw pair on the trunk.
def tap_contract():
    """Approved pin order, separate from CAD export. Keep full nested sheet names."""
    result = {'StartTap': '', 'TapSense': '', 'TapPermit': '', 'TapWitness': ''}
    for name in ('SharedStation/TapPins.csv', 'SharedHead/WitnessPins.csv'):
        with (Path(__file__).parent / name).open(encoding='utf8', newline='') as f:
            for row in csv.DictReader(f):
                assert (row['Sheet'] == 'TapWitness') == name.startswith('SharedHead/')
                result[row['Sheet']] += row['Ref'] + ' ' + row['Pin_order'] + '\n'
    assert all(result.values())
    return result


TAP = tap_contract()
START_SHEETS = TAP


def transfer_contract():
    """Preserve exact scoped names, unconnected pads and IEC contact numbers."""
    path = Path(__file__).parent / 'SharedHead/TransferPins.csv'
    with path.open(encoding='utf8', newline='') as f:
        for row in csv.DictReader(f):
            for pos, item in enumerate(row['Pin_order'].split(), 1):
                pad, _, net = item.rpartition('=')
                yield row['Ref'] + '.' + (pad or str(pos)), (row['Sheet'] + '.kicad_sch', net)


STATION_PAGES = TAP.keys() - {'TapWitness'}
TRANSFER = dict(transfer_contract())
TRANSFER_IC = {key.split('.')[0] for key in TRANSFER if key.startswith('U')}


def required(table):
    result = {}
    for line in table.strip().splitlines():
        ref, *nets = line.split()
        for pos, entry in enumerate(nets, 1):
            num, _, net = entry.rpartition('=')
            result[f'{ref}.{num or pos}'] = net
    return result


EXPECTED = {'SharedHead': required(SHAREDHEAD), 'SharedStation': required(SHAREDSTATION)}


def verify(pins):
    for project, expected in EXPECTED.items():
        actual = {k: p.net.removeprefix('/') for k, p in pins.items() if p.project == project
                  and p.sheet == project + '.kicad_sch'}
        assert actual == expected, (project, sorted(actual.items() ^ expected.items())[:6])
    nets = {k: p.net.removeprefix('/') for k, p in pins.items()}
    assert not set(nets.values()).intersection(('TEE_N', 'AUX_R', 'PGND', 'AC_RET', 'BUS_RET'))
    assert all(p.ref != 'K90011' for p in pins.values())
    # A single permanent power bond per end. The only extra tap senses the pin.
    assert {k for k, n in nets.items() if n == 'SYS_RET'} == {
        'NT91001.2', 'J9106.P2', 'J9601.P2', 'W9601.1', 'X9661.3'}
    assert pins['X9661.3'].kind == 'input'
    assert pins['W9601.1'].value == 'Rated bond'
    assert pins['NT91001.1'].value == 'Rated return bond'
    for k, p in pins.items():
        if p.project == 'SharedStation':
            assert p.sheet == 'SharedStation.kicad_sch' or p.sheet.removesuffix('.kicad_sch') in STATION_PAGES, k
            assert p.dnp == str(int(p.ref in OPEN_STATION)), k
        elif p.sheet == 'SharedHead.kicad_sch':
            assert p.dnp == '0', k
    # These proposals were retired. A second processor cannot qualify the pack.
    assert not any(p.ref in {'U97200', 'U98300'} or 'ATTINY' in p.value.upper()
                   for p in pins.values() if p.project == 'SharedStation')
    for link in ('F501', 'F1101'):
        assert pins[link + '.1'].value == '10 A  /  FH' + link[1:]
    check_sources(pins, nets)


def check_sources(pins, nets):
    converters = {'U91001': 'CQB100W8-36S12N', 'U91002': 'TPSM843A26RDGR',
                  'U91003': 'TPSM843A26RDGR', 'U91004': 'TPS552892RYQR'}
    allowed = set(converters) | TRANSFER_IC | {'U91590', 'U91690', 'U91790'}
    children = {k: p for k, p in pins.items() if p.project == 'SharedHead' and p.sheet != 'SharedHead.kicad_sch'}
    # Independent of the functional U93002 block, pin-authoritative adapter view.
    for page, table in [('HeadIO', 'HeadPins'), ('HeadOV', 'OverPins')]:
        expected_io = {}
        with (Path(__file__).parent / f'SharedHead/{table}.csv').open(encoding='utf8') as stream:
            for row in csv.DictReader(stream):
                for assignment in row['Pin_order'].split():
                    pad, target = assignment.split('=')
                    expected_io[row['Ref'] + '.' + pad] = target
        actual_io = {k: ('NC' if v.kind.endswith('+no_connect') else v.net)
                     for k, v in children.items() if v.sheet == page + '.kicad_sch'}
        assert actual_io == expected_io, sorted(actual_io.items() ^ expected_io.items())[:6]
    for base in (98800, 98850):
        allowed.update(f'U{base+i}' for i in (*range(17), 18, 19, 22, 24, 27, 28, 29, 31, 33, 37, 38, 39, 42, 43, 45, 46, 47, 49))
    allowed.update({'U98600','U98601','U98604','U98611','U98612','U98613'})
    allowed.update({'U97300', 'U97310', 'U97311', 'U97312', 'U97322', 'U97323', 'U97324', 'U97325'})
    assert {p.ref for p in children.values() if p.ref.startswith('U')} == allowed
    actual = {k for k, p in children.items() if p.sheet in ('ColdSwitch.kicad_sch', 'CarrierFeed.kicad_sch')}
    assert actual == TRANSFER.keys(), sorted(actual ^ TRANSFER.keys())[:6]
    for key, (sheet, signal) in TRANSFER.items():
        p = children[key]
        assert p.sheet == sheet and ('NC' if p.kind.endswith('+no_connect') else p.net) == signal, key
    for key, pin in children.items():
        assert pin.project == 'SharedHead'
        if pin.ref in converters:
            assert pin.value == converters[pin.ref], pin
        assert pin.dnp == str(int(pin.ref in OPEN_HEAD)), key
    for i, rail in enumerate(WAYS, 1):
        assert nets[f'J9106.P{i}'] == nets[f'J9601.P{i}'] == rail
    for ref, pin, rail in (('U91000', 6, 'SYS12'), ('U91590', 4, 'SYS5'),
                           ('U91690', 4, 'SYS3V3'), ('U91790', 4, 'SYS10V5')):
        assert {k for k, p in pins.items() if p.project == 'SharedHead' and nets[k] == rail
                and p.kind == 'power_out'} == {f'{ref}.{pin}'}

    def part(sheet, ref, values):
        # Keep child nets separate. All three use VRAW and FB.
        for i, name in enumerate(values.split(), 1):
            key = f'{ref}.{i}'
            assert pins[key].sheet == sheet + '.kicad_sch'
            if name == 'NC':
                assert pins[key].kind.endswith('+no_connect'), key
            else:
                net = (sheet + name) if name.startswith('/') else name
                assert nets[key] == net, (key, nets[key], net)

    for sheet, contract in START_SHEETS.items():
        actual = {k for k, p in pins.items() if p.sheet == sheet + '.kicad_sch'}
        assert actual == required(contract).keys(), (sheet, sorted(actual ^ required(contract).keys())[:6])
        for line in contract.strip().splitlines():
            name, values = line.split(maxsplit=1)
            part(sheet, name, values)
    # Critical numerical and control choices do not silently move on --write.
    for name, value in {'C91001': '4 × 180u 80V', 'C91003': '2 × 1200u 25V',
                        'R91101': '5m6 / 0.5%', 'R91106': '12 Ω / 5%',
                        'R91206': '3.3 Ω / 1%', 'C91101': '22n / C0G 50V', 'R91102': '27k4',
                        'U91011': 'LTC4286AUK#PBF', 'R2501': '2m / 4T',
                        'Q91109': 'IPB020N10N5LF', 'Q91209': 'IPB020N10N5LF',
                        'U91373': 'ISO6741FDWR', 'U91240': 'AMC3330DWER',
                        'R91002': '7k5', 'R91121': '180R / fusible',
                        'U91101': 'LM5069MM-1/NOPB', 'F9671': '15 A • 125 Vdc',
                        'R9670': '2m • 4T', 'R9672': '5m • 4T',
                        'U9670': 'LM74800QDRRRQ1', 'U9671': 'LM74800QDRRRQ1',
                        'U97000': 'INA241A3IDDFR', 'U97001': 'INA241A3IDDFR',
                        'U97210': 'SN74HCS21PWR', 'U97213': 'SN74HCS21PWR',
                        'U97212': 'SN74HCS74PWR', 'U97214': 'TLV9024PWR',
                        'U97002': 'TLV9024PWR', 'U97204': 'SN74LVC2G08DCTR',
                        'R97037': '20k', 'R97208': '20k', 'R97207': '590R',
                        'R97039': '1k', 'R97209': '1M', 'R97204': '10k', 'C97206': '100n',
                        'U97201': 'LTC6993HS6-1#TRPBF', 'U97203': 'LTC6993HS6-1#TRPBF',
                        'U97211': 'SN74HCS74PWR', 'U97300': 'AMC3330DWER',
                        'U97320': 'ISO6742FDWR', 'R97020': '590R', 'R97021': '10k',
                        'R97022': '10k', 'R97023': '10k', 'R97711': '604k',
                        'R97723': '619k', 'R97200': '10k', 'R97206': '1k',
                        'U97312': 'OPA2333AIDGKR', 'R9682': '8.2k'}.items():
        assert pins[name + '.1'].value == value
    assert pins['K2501.11'].value == '1 NO + 1 NC'
    assert pins['U91371.3'].net == pins['U91230.3'].net == '/PRI_RET'
    assert pins['U91371.4'].net == pins['U91230.4'].net == 'EN_DRIVE_N'
    assert pins['U91373.8'].net == '/START_N' and pins['U91373.9'].net == '/' + H
    assert pins['J91005.1'].value == 'M1 dock'
    for index, (sheet, rail) in enumerate(zip(('Rail5', 'Rail3V3', 'Rail10V5'), RAILS[1:]), 5):
        prefix = f'R91{index}0'
        part(sheet, prefix + '1', 'SYS12 /ENABLE')
        part(sheet, prefix + '2', f'/ENABLE {H}')
        part(sheet, prefix + '5', '/VRAW /FB')
        part(sheet, prefix + '6', f'/FB {H}')
        part(sheet, f'U91{index}90', f'/VRAW /PG_RAW {H} {rail} {rail}_OK')
        if index < 7:
            part(sheet, prefix + '3', f'/FSEL {H}')
            part(sheet, prefix + '4', f'/MSEL {H}')
            part(sheet, prefix + '7', '/VRAW /PG_RAW')
            part(sheet, f'U9100{index-3}', f'/VRAW /FB {H} {H} NC SYS12 SYS12 {H} {H} NC NC '
                 f'{H} {H} SYS12 SYS12 /ENABLE /PG_RAW /FSEL /MSEL /VRAW {H} {H} SYS12 {H} {H}')
        else:
            part(sheet, 'U91004', f'/ENABLE /VCC /PG_RAW NC {H} /FSW SYS12 /SW1 {H} /SW2 '
                 f'/VRAW /VRAW /VRAW /FB /COMP NC {H} /VCC /BOOT2 /BOOT1 NC')
            part(sheet, 'R91703', f'/FSW {H}')
            part(sheet, 'R91704', '/VCC /PG_RAW')
            part(sheet, 'R91707', '/COMP /ZERO')
            part(sheet, 'L91701', '/SW1 /SW2')
            part(sheet, 'C91704', '/BOOT1 /SW1')
            part(sheet, 'C91705', '/BOOT2 /SW2')


def challenge(pins):
    """Mutate the exported graph directly, without comparing to a saved copy."""
    trials = 0

    def reject(changes):
        nonlocal trials
        try:
            verify({**pins, **changes})
        except AssertionError:
            trials += 1
        else:
            raise AssertionError(('Accepted mutation', changes))

    # A broken pin at either functional interface must be detected in quick mode.
    for contract in EXPECTED.values():
        for key in contract:
            reject({key: pins[key]._replace(net='OPEN')})
    for contract in START_SHEETS.values():
        for key in required(contract):
            if not pins[key].kind.endswith('+no_connect'):
                reject({key: pins[key]._replace(net='OPEN')})
    for key, other in [
        ('U97214.12','/PRESS_N'), ('U91370.25','/'+H), ('U91480.25','/START_N'),
        ('U97210.1', '/StartTap/BREF'), ('U97211.12', '/StartTap/BREF'),
        ('U97212.3', '/StartTap/PRESS'), ('U97212.13', '/StartTap/BREF'),
        ('U97213.2', '/StartTap/HOME_P'), ('U97213.5', '/StartTap/BREF'),
        ('U97214.4', '/StartTap/MID'), ('U97214.9', '/StartTap/BREF'),
        ('U97320.3', '/StartTap/BREF'), ('U97320.4', '/StartTap/BREF'),
        ('U97204.6', '/StartTap/BREF'), ('U97210.5', '/StartTap/BREF'),
        ('R97700.2', '/StartTap/COLD_EN'), ('R97701.2', '/StartTap/POST_EN'),
        ('U91001.3', H), ('J91005.2', H), ('Q91104.5', H), ('Q91204.5', H),
        ('R2504.2', 'PRI_RET'), ('U91371.3', 'RUN12'), ('U91373.1', 'SYS12'),
        ('U91011.11', 'COLD_READY'), ('U91373.12', '/COLD_OPEN'), ('Q91102.4', 'LOCK_COLD'),
        ('J9671.2', S), ('J9671.1', 'PORT_P'), ('X9630.1', 'PORT_P'),
        ('U9670.7', S), ('U9671.6', 'SYS12'), ('J9671.2', 'PORT_N'), ('J97350.3', 'START_N'),
        ('J9672.1', 'PORT_N'), ('U97322.10', 'SYS5'), ('U97322.5', 'SYS5'),
        ('U93002.25', 'CAN_RX'), ('U93010.6', H), ('U93010.7','CAN_HEAD'),
        ('X98602.44', 'H_POST_RX'), ('U98600.16', H), ('U98611.7','METER_3V3'),
        ('U93002.9', 'HEAD_RET_SHARED'), ('U93002.10', 'CTRL_3V3'),
        ('U97211.11', '/StartTap/PRESS'), ('U97204.2', 'BREF'), ('U97203.6', 'BREF'),
        ('R9672.1', 'PORT_N'), ('U97300.2', S), ('U97320.8', S), ('U97211.1', 'BREF'),
        ('J9680.10', 'BREF'), ('U97002.2', 'SYS12'), ('R9670.3', 'PORT_P'), ('U91000.3', 'RUN_VALID'),
        ('U91000.5', 'XFER_REQ'), ('U93002.7', 'CTRL_PROOF'),
        *((f'U93002.{i}', H) for i in range(11, 25)),
        ('J9601.P4', 'AUX_R'), ('J9106.P6', 'SYS3V3'), ('J9602.5', S),
        ('U91000.5', H), ('T94010.2', H), ('X9632.1', 'BAT_RAW'), ('X9652.5', S),
        ('K90008.3', S), ('K8101.3', S), ('K90008.6', 'OPEN_P'),
        ('K90015.1', 'RET10'), ('U94007.1', 'BR12_HOLD'),
        ('D501.1', 'LV_FAST'), ('JP401.2', 'BOOST_IN'), ('R96512.1', 'LOCEN'),
        ('U95003.6', 'RESET_EDGE'), ('U95004.6', 'SUPPLY_OK'),
        ('F501.1', 'BUS_TAP'), ('F1101.2', 'BUS_TAP'),
        ('U95001.4', 'CUT_A_OK'), ('U92008.4', 'ARM_A'),
    ]:
        reject({key: pins[key]._replace(net=other)})
    for key, pin in pins.items():
        if (key in TRANSFER or pin.ref.startswith(('U915', 'U916', 'U917', 'U9100'))) and 'no_connect' not in pin.kind:
            reject({key: pin._replace(net='OPEN')})
    for ref in OPEN_STATION | OPEN_HEAD:
        reject({ref + '.1': pins[ref + '.1']._replace(dnp='0')})
    reject({'W9601.1': pins['W9601.1']._replace(dnp='1')})
    reject({'X9661.3': pins['X9661.3']._replace(kind='power_in')})
    reject({'K90011.1': pins['W9601.1']._replace(ref='K90011')})
    # Swap both conductors at *both* ends. Continuity alone would pass this.
    for a, b in [(2, 4), (3, 6), (4, 5)]:
        reject({f'{ref}.P{i}': pins[f'{ref}.P{i}']._replace(net=pins[f'{ref}.P{j}'].net)
                for ref in ('J9601', 'J9106') for i, j in [(a, b), (b, a)]})
    return trials


def connected(edges, start):
    reached = {start}
    todo = [start]
    while todo:
        for dest in edges.get(todo.pop(), ()):
            if dest not in reached:
                reached.add(dest)
                todo.append(dest)
    return reached


def battery_poles(net):
    """Enumerate all open/closed states, including single welded poles."""
    for states in product((False, True), repeat=4):
        paths = defaultdict(set)
        for (ref, pin), closed in zip([('K8101', 1), ('K8101', 3), ('K90008', 1), ('K90008', 3)], states):
            if closed:
                a, b = net[f'{ref}.{pin}'], net[f'{ref}.{pin+1}']
                paths[a].add(b)
                paths[b].add(a)
        pos = connected(paths, 'PORT_S_P')
        neg = connected(paths, 'PORT_S_N')
        assert ('BAT_RAW' in pos) == (states[0] and states[2])
        assert (S in neg) == (states[1] and states[3])
        assert pos.isdisjoint(neg)


class Failure(NamedTuple):
    fault: str
    stations: str
    head_untrusted: str
    station_untrusted: str
    lost_direct_bias: str
    required_response: str


def failures(pins):
    """Steady loss in run. Track physical feed dependency, not predicted trips."""
    net = {k: p.net.removeprefix('/') for k, p in pins.items()}
    battery_poles(net)
    edges = defaultdict(set)

    def path(ref, i, j):
        edges[net[f'{ref}.{i}']].add(net[f'{ref}.{j}'])

    # The station 1 path is disconnected after transfer. No hold-up credit.
    path('U91000', 1, 6)
    for ref in ('U91590', 'U91690', 'U91790'):
        edges['SYS12'].add(net[ref + '.4'])
    for ref in ('U92001', 'U92003', 'U94007'):
        path(ref, 1, 4)
    for ref in ('U92005', 'U92007', 'U93003', 'U94001', 'U94003', 'U94005'):
        path(ref, 1, 4)
        path(ref, 2, 5)
    for ref in ('U92009', 'U93001', 'U93005', 'U93007', 'U93009'):
        path(ref, 1, 3)
    # A broken P3 conductor interrupts only downstream 12 V taps. The child
    # regulators remain upstream. Save a separate station-only graph.
    head_edges = edges
    edges = defaultdict(set)
    for ref in ('F90009', 'F9601', 'F9602', 'F9603', 'F1401', 'K90015'):
        path(ref, 1, 2)
    for ref in ('X9601', 'X9604', 'X9605', 'X9606', 'X9640'):
        path(ref, 1, 3)

    tap_edges = edges
    assert connected(tap_edges, 'SYS12') == {'SYS12', 'F_RET10', 'RET10', 'FAN_F', 'FAN_SW', 'COIL12'}
    edges = head_edges
    for source, loads in tap_edges.items():
        edges[source].update(loads)
    station = {dest for dest in net.values() if dest.startswith('F_')} | {
        'RET10', 'V5', 'V3V3', 'V10_AUX', 'FAN_F', 'FAN_SW', 'COIL12'}
    all_station = station | set(RAILS)
    assert all_station <= connected(edges, 'SYS12')
    assert {'V5', 'BR5_HOLD', 'CUT5_A', 'CUT5_B'} <= connected(edges, 'SYS5')
    assert connected(tap_edges, 'SYS5') == {'SYS5', 'F_V5', 'V5'}
    assert 'COIL12' not in connected(edges, 'RET10')
    assert 'COIL12_SW' not in connected(edges, 'BR12_HOLD')

    def row(fault, which, head, local):
        affected = {p.ref for key, p in pins.items() if p.kind == 'power_in' and
                    net[key] in (local if p.project == 'SharedStation' else head)}
        return Failure(fault, which, ' '.join(sorted(head)), ' '.join(sorted(local)),
                       ' '.join(sorted(affected)), 'Latched stop / verify all poles / no restart')

    for rail in ('RUN12', *RAILS):
        lost = connected(edges, rail)
        if rail in ('RUN12', 'SYS12'):
            assert lost >= all_station | {'CTRL_3V3', 'BR5_HOLD', 'BR12_HOLD', 'COIL12_SW'}
        yield row('Loss of ' + rail, '1 2 3', lost - station, lost & all_station)
    for section in (1, 2, 3):
        which = ' '.join(str(n) for n in range(section, 4))
        # Even if the signed P2 current cancels, the local reference is unknown.
        yield row(f'P2 open segment {section}', which, set(), all_station)
        for i, rail in enumerate(RAILS, 3):
            yield row(f'P{i} open segment {section}', which, set(), connected(tap_edges, rail))
    for ref in ('F90009', 'F9601', 'F9602', 'F9603', 'F1401', 'K90015'):
        yield row(ref + ' open', 'one tap', set(), connected(edges, net[ref + '.2']))
