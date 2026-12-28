"""Export the live Power sheet, check its wiring, and report the actual layout gap."""
from collections import Counter
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from guard import screen
from command import screen as command_screen

HERE = Path(__file__).resolve().parent
EL = HERE.parent
ASM = EL / 'distribution/Assembly'


def read(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def record(name, header, rows, write):
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator='\n')
    out.writerow(header.split())
    out.writerows(rows)
    path = HERE / (name + '.csv')
    if write:
        path.write_text(stream.getvalue())
    elif path.read_text() != stream.getvalue():
        raise SystemExit(f'Review stale {path.name} before using --write')


def capture(tmp):
    ids = re.findall(r'\(uuid "([a-f0-9-]+)"\)', (HERE/'Power.kicad_sch').read_text())
    assert ids and len(ids)==len(set(ids)), 'Repeated UUID in Power drawing'
    work = shutil.copytree(HERE, tmp / 'Power')
    def run(*args):
        subprocess.run(['kicad-cli', *args], env=dict(os.environ, HOME=str(tmp)),
                       cwd=work, stdout=subprocess.DEVNULL, check=True)
    sheet = 'Power.kicad_sch'
    run('sch', 'erc', '--severity-all', '--exit-code-violations', '-o', 'erc.txt', sheet)
    run('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', 'pins.xml', sheet)
    fields = 'Reference,Value,MPN,Footprint'
    run('sch', 'export', 'bom', '--exclude-dnp', '--fields', fields, '--labels', fields,
        '-o', 'parts.csv.tmp', sheet)
    # Do not hide parity errors. Compare the old PCB to today's schematic.
    run('pcb', 'drc', '--all-track-errors', '--schematic-parity', '--severity-all',
        '--format', 'json', '-o', 'gap.json', 'Power.kicad_pcb')
    gap = json.loads((work/'gap.json').read_text())
    assert not gap['violations'] and not gap['unconnected_items'], 'DP2 copper changed'
    doc = ET.parse(work/'pins.xml')
    assert doc.findtext('design/tool').startswith('Eeschema 9.')
    return doc, read(work/'parts.csv.tmp'), Counter(v['type'] for v in gap['schematic_parity'])


def pins(text):
    return {pin: normal(net) for pin, net in (v.split('=') for v in text.split())}


def normal(net):
    return 'NC' if net.startswith('unconnected-') else net.lstrip('/')


# Explicit overlays on the frozen DP2 pin map. No 78xx wiring is inherited.
def contract(previous):
    excluded = set('J578 J579 J580 TP579 TP580'.split())
    expected = {ref: pins(row['pins']) for ref, row in previous.items()
                if not re.match(r'^[A-Z]+78', ref) and ref not in excluded}
    additions = '''
    J573 EN_REQ_IN
    J576 CMD_DIG
    R611 CMD_DIG ISETD
    R610 ISETD AGND
    C601 ISETA AGND
    TP601 ISETD
    TP602 ISETA
    R580 HV_LOCAL CAP_P
    R581 HV_LOCAL CAP_P
    C554 HV_LOCAL PGND
    C555 HV_LOCAL PGND
    D507 NC HV_LOCAL LEG_H
    R8224 IOUT1 IOUT_PROBE
    TP8201 IOUT_PROBE
    J7801 SYS5
    J7802 PGND
    R519 OVPA AGND
    C525 OVPA AGND
    C514 SS_D AGND
    C7807 SYS5 PGND
    U7803 PERMIT PGND SYS5 NC SYS5 SYS5
    R7804 SYS5 PERMIT
    R7805 PERMIT PGND
    R7806 V10_AUX BLOCK
    R7807 EN_REQ_IN EN_PWM
    R7810 SYS5 PGND
    Q7803 PERMIT PGND BLOCK
    Q7804 BLOCK AGND NFAULT_D
    Q7805 BLOCK PGND EN_PWM
    '''
    for line in additions.strip().splitlines():
        ref, *nets = line.split()
        expected[ref] = {str(n): net for n, net in enumerate(nets, 1)}
    expected['U501']['42'] = 'ISETD'
    # Explicit native protection contract, independent of the archived board.
    for pin, net in [(4,'VINX'),(6,'HV_LOCAL'),(9,'OVPA'),(10,'UVLO_D'),(12,'SS_D'),
                     (19,'V10_AUX'),(27,'NFAULT_D'),(39,'EN_PWM'),(42,'ISETD'),
                     (43,'EN_PWM'),(44,'AGND'),(45,'ISETA')]:
        assert expected['U501'][str(pin)] == net
    return expected


def validate(actual, expected):
    assert set(actual) == set(expected), set(actual) ^ set(expected)
    for ref, target in expected.items():
        assert actual[ref] == target, (ref, actual[ref], target)


def negatives(actual, expected):
    bad = [
        dict(actual, U501={**actual['U501'], '42':'AGND'}),
        dict(actual, J576={'1':'CMD_A'}),
        dict(actual, R611={'1':'CMD_DIG', '2':'ISETA'}),
        dict(actual, R610={'1':'ISETA', '2':'AGND'}),
        dict(actual, C601={'1':'ISETD', '2':'AGND'}),
        dict(actual, R610={'1':'ISETD', '2':'V10_AUX'}),
        dict(actual, J577={'1':'PGND'}),
        dict(actual, R591={**actual['R591'], '2':'A1_K', '3':'B1_K'}),
        dict(actual, R592={**actual['R592'], '2':'A2_K', '3':'B2_K'}),
        {ref:d for ref,d in actual.items() if ref != 'D507'},
        dict(actual, Q7801={'5':'DUMP_D'}), dict(actual, J573={'1':'EN_PWM'}),
        dict(actual, Q7804={**actual['Q7804'], '3':'NC'}),
        dict(actual, U501={**actual['U501'], '43':'EN_REQ_IN'}),
        dict(actual, J7801={'1':'OVP5_A'}), dict(actual, J580={'1':'CSB1'}),
        dict(actual, U501={**actual['U501'], '9':'AGND'}),
        dict(actual, C525={'1':'HV_LOCAL', '2':'AGND'}),
        dict(actual, C514={'1':'NFAULT_D', '2':'AGND'}),
        dict(actual, U7803={**actual['U7803'], '3':'SS_D'}),
        dict(actual, R7804={'1':'LOCAL_OK', '2':'PERMIT'}),
        dict(actual, Q7805={**actual['Q7805'], '3':'EN_REQ_IN'}),
        dict(actual, R581={'1':'CAP_P', '2':'CAP_P'})]
    for altered in bad:
        try:
            validate(altered, expected)
        except AssertionError:
            continue
        raise AssertionError('Accepted incorrect wiring')
    return len(bad)


def verify_control(tmp, ports):
    # The routed DP2 archive is no longer authoritative for the Control pin map.
    work = shutil.copytree(EL/'Control', tmp/'Control')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', 'control.xml', 'Control.kicad_sch'], cwd=work,
                   env=dict(os.environ, HOME=str(tmp)), check=True, stdout=subprocess.DEVNULL)
    doc = ET.parse(work/'control.xml')
    ctrl = {(n.get('ref'),n.get('pin')):normal(net.get('name'))
            for net in doc.findall('nets/net') for n in net.findall('node')}
    locks = {c.get('ref') for c in doc.findall('components/comp')
             if c.find("property[@name='dnp']") is not None}
    assert locks == {'R535','R546','JP602'}, locks
    assert ctrl['JP602','1']=='PWM_DRV' and ctrl['JP602','2']=='EN_PWM'
    assert ctrl['U701','42']==ctrl['R8223','1']==ctrl['R8220','1']=='CMD_PWM'
    assert ctrl['R8223','2']=='CMD_DIG' and ctrl['R8220','2']=='PGND'
    assert ctrl['U1802','67']==ctrl['TP8200','1']=='CMD_DIG'
    assert ctrl['U531','1']==ctrl['U1802','15']=='FAST_TRIP'
    assert ctrl['U1807','3']=='NFAULT_D' and ctrl['U1807','4']==ctrl['U1802','14']=='DRIVE_OK'
    assert ctrl['U617','13']=='DRIVE_OK' and ctrl['U617','8']=='PWM_DRV'
    assert ctrl['U1802','52']=='UVLO_D'
    assert ctrl['TP8202','1']=='AGND'
    assert ctrl['U701','18']==ctrl['R8403','1']==ctrl['R541','1']=='PACK_DAC'
    assert ctrl['U701','43']==ctrl['R772','1']==ctrl['U1802','29']=='WD_KICK'
    assert ctrl['U701','44']==ctrl['R775','1']==ctrl['U1802','30']=='CMD_FRESH'
    assert all(ctrl[r,'2']=='PGND' for r in ('R8403','R772','R775'))
    table = read(EL/'Control/MCU.csv')
    pads = {n.get('pin'):n.get('pinfunction') for n in doc.findall("nets/net/node[@ref='U701']")}
    assert len(pads)==len(table)==64
    for i, row in enumerate(table,1):
        pin = str(i)
        assert row['device']=='U701' and row['pin']==pin and row['firmware_writes']=='0'
        assert (row['pad'],row['net'])==(pads[pin],ctrl['U701',pin]), row
    for ref, nominal in [('R8223','33R'),('R8220','10k'),('R8403','22k'),
                         ('R772','47k'),('R775','47k')]:
        assert doc.findtext(f"components/comp[@ref='{ref}']/value").split()[0] == nominal
        assert doc.find(f"components/comp[@ref='{ref}']/property[@name='dnp']") is None
    for _, _, mate, expected, *_ in ports:
        board, ref, pin = mate.split('.')
        if board == 'Control':
            assert ctrl.get((ref,pin)) == expected, (mate, expected, ctrl.get((ref,pin)))
    assert not {'J566','J567','J678'} & {ref for ref,_ in ctrl}


def endpoints(actual):
    ports = {}
    for row in read(EL/'interfaces/Bindings.csv'):
        if not row['To'].startswith('Power.J5'):
            continue
        ref = row['To'].split('.')[1]
        if ref in ('J578', 'J579', 'J580'):
            assert ref not in actual
            continue
        net, role = row['Net'], 'retain'
        if ref=='J576':
            assert row['From']=='Control.J676.1' and row['ID']=='B0007' and net=='CMD_DIG'
            net, role = 'CMD_DIG', '3.3 V PWM to ISETD'
        elif ref=='J582':
            role = 'pack trip to Q570'
        elif ref=='J573':
            role = 'series veto'
        ports[ref] = (row['From'], net, row['ID'], role)
    ports['J589'] = ('Control.J562.1','L_IN','force','retain')
    ports['J552'] = ('Control.J563.1','PGND','force','retain')
    ports['J553'] = ('Front.R502.1','OUT_AN','B0021','retain signed export')
    ports['J554'] = ('Disconnect.J104.2','PGND','B0022','permanent P2')
    ports['J7801'] = ('SharedStation.X9604.3','V5','new','protected shared 5 V splice')
    ports['J7802'] = ('SharedStation.X9604.2','STN_RET_HIGH_CURRENT','new','paired PGND return')
    assert set(ports) == {r for r in actual if r.startswith('J')}
    iface = {(r['Assembly'],r['Ref'],r['Pin']): r['Net'] for r in read(EL/'interfaces/Pins.csv')}
    shared = {(r['project'],r['ref'],r['pin']):normal(r['net']) for r in read(EL/'distribution/Pins.csv')}
    assert iface['Front','R502','1']=='OUT_AN'
    assert any(r['From']=='Power.J554.1' and r['To']=='Disconnect.J104.2' and r['Net']=='PGND'
               for r in read(ASM/'Handoff.csv'))
    renamed = {'J573':'EN_REQ_IN','J7801':'SYS5','J7802':'PGND'}
    for ref,(mate,net,legacy,role) in sorted(ports.items()):
        if mate.startswith('SharedStation'):
            assert shared[tuple(mate.split('.'))] == net
        assert actual[ref] == {'1':renamed.get(ref,net)}, ref
        yield ref+'.1', actual[ref]['1'], mate, net, legacy, role, 'HOLD'


def main(write):
    with tempfile.TemporaryDirectory() as folder:
        doc, bom, gap = capture(Path(folder))
    before = read(EL/'Parts.csv')
    old = {r['reference']:r for r in before if r['board']=='Power'}
    components = {c.get('ref'):c for c in doc.findall('components/comp')}
    actual = {r:{} for r in components}
    for net in doc.findall('nets/net'):
        for n in net.findall('node'):
            group = actual[n.get('ref')]
            assert n.get('pin') not in group
            group[n.get('pin')] = normal(net.get('name'))
    expected = contract(old)
    validate(actual,expected)
    count = negatives(actual,expected)
    assert not doc.findall("components/comp/property[@name='dnp']")
    def selected(field):
        return {r for r,c in components.items() if c.find(f"property[@name='{field}']") is not None}
    offboard = selected('exclude_from_board')
    assert offboard == {'C554','C555'}
    assert {r['Reference'] for r in bom} == set(actual)-selected('exclude_from_bom')
    assert gap['extra_footprint'] == len(set(old)-set(actual))
    assert gap['missing_footprint'] == len(set(actual)-set(old)-offboard)
    assert gap['net_conflict'] > 0
    catalog = {r['Reference']: r for r in bom}
    critical = {r['Ref']:r['MPN'] for r in read(ASM/'BridgeDelta.csv')
                if r['Ref'] in catalog and r['Board']=='Power'
                and r['Sheet'] in ('BridgeCore','BridgeStores')}
    critical.update(R610='RC0603FR-0710KL', R611='RC0603FR-07100RL', C601='C0603C182J5GACTU',
                    U501='LM5170QPHPRQ1', R519='RT0603BRD0768K1L', C525='C0603C220J5GACTU',
                    C514='C0603C223K5RACTU', U7803='TPS3808G50DBVR', R7804='RC0603FR-0711KL')
    for ref,mpn in critical.items():
        assert catalog[ref]['MPN']==mpn, ref
    for ref, value in dict(R518='76k8', R519='68k1', C525='22p', C514='22n', R607='10k',
                           R610='10k', R611='100R', C601='1n8',
                           R7804='11k', R7805='100k', R7806='2k2', R7807='1k',
                           R7810='1k', C7807='100n').items():
        assert catalog[ref]['Value'].split()[0]==value, ref
    assert catalog['R519']['Value'] == '68k1 0.1%' and catalog['C525']['Value']=='22p C0G'
    record('Guard', 'Screen Low High Unit Assumption State',
           [(label, f'{lo:.6f}', f'{hi:.6f}', unit, note, 'HOLD')
            for label, lo, hi, unit, note in screen()], write)
    record('Command', 'Screen Low High Unit Assumption State',
           [(label, f'{lo:.6f}', f'{hi:.6f}', unit, note, 'HOLD')
            for label, lo, hi, unit, note in command_screen()], write)
    ports = list(endpoints(actual))
    with tempfile.TemporaryDirectory() as folder:
        verify_control(Path(folder), ports)
    record('Endpoints', 'Power Net Mate Remote_net Link Change State', ports, write)
    record('BOM', 'Ref Value Candidate_MPN Footprint Per_station Kit State',
           [(r['Reference'],r['Value'],r['MPN'] or 'OPEN',r['Footprint'] or 'CARRIER OPEN',1,3,'HOLD')
            for r in bom],write)
    netlist = []
    changes = Counter()
    for ref in sorted(set(actual) | set(old)):
        prev = old.get(ref,{})
        net = actual.get(ref,{})
        value = components[ref].findtext('value') if ref in actual else ''
        land = components[ref].findtext('footprint','') if ref in actual else ''
        state = ('removed' if ref not in actual else 'added' if not prev else
                 'changed' if (prev['value'],prev['land'],pins(prev['pins'])) != (value,land,net)
                 else 'unchanged')
        changes[state] += 1
        netlist.append((ref,state,value,land,' '.join(f'{n}={net[n]}' for n in sorted(net,key=int)),
                        prev.get('value',''), 'HOLD'))
    record('Netlist', 'Ref From_DP2 Value Footprint Pin_nets DP2_value State',netlist,write)
    record('LayoutGap','KiCad_parity Category_count State',[(k,n,'BLOCKED') for k,n in sorted(gap.items())],write)
    print(f'Power ERC clean. {len(actual)} references, {sum(map(len,actual.values()))} pins, '
          f'{len(bom)} BOM positions, {sum(not r["MPN"] for r in bom)} open MPNs. {count} rejected mutations.')
    print(dict(changes), 'PCB parity deviations', sum(gap.values()), 'HOLD.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    if not __debug__:
        raise SystemExit('Enable assertions')
    main(parser.parse_args().write)
