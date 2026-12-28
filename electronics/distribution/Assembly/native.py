"""KiCad 9 compact review variant. Edit copies only, preserving source UUIDs."""
from pathlib import Path
import csv
import os
import re
import shutil
import subprocess
import uuid
import xml.etree.ElementTree as ET

import shunts

BASE = Path(__file__).resolve().parents[2]
with Path(__file__).with_name('Notes.csv').open() as stream:
    NOTES = [(r['Superseded'],r['Shared']) for r in csv.DictReader(stream)]
CONTROL = {'J7451': 'V5', 'J7453': 'V3V3'}
SUPERVISOR = {'HEAD_5V': 'HEAD_3V3', 'BUS_5V': 'BUS_3V3'}
VALUES = {'R8203': '16k2 0.01%', 'R8204': '33R2 0.1%', 'R8205': '619R 0.01%'}
MPN = {'R8203': 'PLT0603Z1622LST1', 'R8204': 'TNPW060333R2BEEA', 'R8205': 'PLT0603Z6190LST1'}
# B1 keeps these seven footprints and net endpoints. Larger routing changes,
# including the independent R580/R581 launches, live on SharedStation.
BRIDGE = {
    'Power': {
        **dict.fromkeys(('R528', 'R628'), ('196R', 'RC0603FR-07196RL')),
        **dict.fromkeys(('C516', 'C616'), ('330n 50V', 'C1206C334K5RACTU')),
        **dict.fromkeys(('C517', 'C520'), ('1n C0G', 'C0603C102J5GACTU')),
    },
    'Control': {'C8223': ('100n 50V', 'C0603C104K5RACTU')},
}
# (legacy display value, new value, candidate). Procurement and drift qualification open.
LIMITS = {
    'R2153': ('95k3 0.1%', '95k3 0.01%', 'PLT0805Z9532LST1'),
    'R2154': ('95k3 0.1%', '95k3 0.01%', 'PLT0805Z9532LST1'),
    'R2155': ('10k 0.1%', '10k 0.01%', 'PLT0805Z1002LST1'),
    'R2160': ('29k4 0.1%', '33k2 0.1%', 'TNPW08053322BEEA'),
    'R2162': ('48k7 0.1%', '50k5 0.1%', 'TNPW08055052BEEA'),
}
PADS = {'U702': 'PARK_5', 'U703': 'PARK_3', 'C740': 'V5', 'C750': 'V3V3', **CONTROL}
# DP1 label positions. KiCad XML and layout parity check the resulting individual pins.
WIDTH = (0.6, 0.9)
ROUTES = {
    'V5': ('154.4 57.4', '155.6 58.6', '155.7 58.7', '165.9 58.7'),
    'V3V3': ('154.4 68.7', '155.6 69.9', '162.1 69.9', '165.9 66.1'),
}
CONTROL_LABELS = {
    '867.41': 'U702', '872.49': 'U702', '887.73': 'C740', '986.79': 'J7451',
    '1021.08': 'U703', '1026.16': 'U703', '1041.4': 'C750', '944.88': 'J7453',
}
SYMBOL = re.compile(r'\(symbol\s*\(lib_id\s+.*?\(instances\b', re.S)
FEATURE = re.compile(r'^\t\((footprint|segment|via)\b.*?^\t\)', re.S | re.M)
REF = re.compile(r'\(property\s+"Reference"\s+"([^"]+)"')


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one {old} in {text[:60]}')
    return text.replace(old, new)


def revise_value(block, name, ref):
    if ref in BRIDGE.get(name, {}):
        value, _ = BRIDGE[name][ref]
        block, n = re.subn(r'\(property "Value" "[^"]*"', f'(property "Value" "{value}"', block)
        assert n == 1, ref
    if name == 'Control' and ref in CONTROL | VALUES:
        block, n = re.subn(r'\(property "Value" "[^"]*"', f'(property "Value" "{(CONTROL | VALUES)[ref]}"', block)
        assert n == 1, ref
    if name == 'Supervisor' and ref in LIMITS:
        old, new, mpn = LIMITS[ref]
        block = once(block, f'"Value" "{old}"', f'"Value" "{new}"')
        block = re.sub(r'("MPN" )"[^"]+"', r'\1"'+mpn+'"', block)
        if mpn.startswith('PLT'):
            block = block.replace('25 ppm/K family','5 ppm/K required').replace(
                'https://www.vishay.com/docs/28758/tnpwe3.pdf','')
    return block


def inactive_pins(source, name):
    # Empty regulator lands have no power input or output function.
    # Keep the cached definition, library and footprint pin types in sync.
    if name == 'Supervisor':
        for ref, (old, new, mpn) in LIMITS.items():
            pattern = r'\(symbol "(?:Supervisor:)?Part_'+ref+r'"[^\n]*'
            def update(m):
                block = m[0].replace(old, new)
                if mpn.startswith('PLT'):
                    block = block.replace('https://www.vishay.com/docs/28758/tnpwe3.pdf','')
                return block
            source, n = re.subn(pattern, update, source)
            assert n == 1, ref
        for ref in ('U2110', 'U2203'):
            source, n = re.subn(r'(\(symbol "Part_'+ref+r'_1_1".*?\(pin )power_out ', r'\1passive ', source)
            assert n == 1, ref
    if name == 'Control':
        for ref in ('L702', 'L703', 'J7453', 'J670'):
            old, new = ('power_out', 'passive') if ref.startswith('L') else ('passive', 'power_out')
            source, n = re.subn(r'(\(symbol "Unit_'+ref+r'_1_1".*?\(pin )'+old+' ', r'\1'+new+' ',
                                source, count=1, flags=re.S)
            assert n == 1, ref
        for ref in ('U702', 'U703'):
            source, n = re.subn(r'(\(symbol "Unit_'+ref+r'_1_1".*?)\(pin power_in line ([^\n]*\(name "IN")',
                                r'\1(pin passive line \2', source, count=1, flags=re.S)
            assert n == 1, ref
    return source


def schematic(source, name, omitted, found):
    def change(match):
        block = match.group()
        ref = REF.search(block)[1]
        mpns = MPN if name == 'Control' else {}
        if ref in mpns or ref in BRIDGE.get(name, {}):
            mpn = mpns[ref] if ref in mpns else BRIDGE[name][ref][1]
            at = re.search(r'\(at ([\d.]+ [\d.]+) 0\)', block)[1]
            field = f'(property "MPN" "{mpn}" (at {at} 0) (effects (font (size 1.27 1.27)) (hide yes)))'
            block = block.replace('(instances', field+'(instances')
        if ref in omitted:
            block = once(block, '(dnp no)', '(dnp yes)')
            found.add(ref)
        return revise_value(block, name, ref)

    source = interface(SYMBOL.sub(change, source), name)
    source = inactive_pins(source, name)
    if name == 'Control':
        source = shunts.schematic(source)
        def retarget(match):
            return match[0].replace('RET10', PADS[CONTROL_LABELS[match[1]]])
        source, n = re.subn(r'\(global_label "RET10".*?\(at [\d.]+ ([\d.]+) ', retarget, source)
        assert n == 8
    if name == 'Supervisor':
        for old, new in SUPERVISOR.items():
            source = source.replace(f'(label "{old}"', f'(label "{new}"')
        source = source.replace('S05 retained isolated 5 V', 'CTRL_3V3 only').replace('S05 isolated metering 5 V', 'METER_3V3 only')
    # Restrict wording updates to visible sheet text, never to net names.
    def revise_note(match):
        note = match[0]
        for old,new in NOTES:
            note = note.replace(old,new)
        return note
    source = re.sub(r'\(text "[^"]*"', revise_note, source)
    return re.sub(r'\(rev "[^"]*"', '(rev "SHARED / DNP / HOLD"', source, count=1)


def segment(net, layer, width, start, end):
    ident = uuid.uuid5(uuid.NAMESPACE_URL, f'ups/rail/{net}/{start}/{end}')
    return (f'\t(segment (start {start}) (end {end}) (width {width}) '
            f'(layer "{layer}.Cu") (net {net}) (uuid "{ident}"))\n')


def layout(source, name, omitted):
    original = re.findall(r'^\t\(net (\d+) "(.*?)"\)$', source, re.M)
    ids = {net: int(code) for code, net in original}
    added, found = [], set()
    if name == 'Control':
        ids.update(PARK_5=ids['RET10'], PARK_3=max(ids.values())+1)
        source = once(source, f'\n\t(net {ids["RET10"]} "RET10")',
                      f'\n\t(net {ids["PARK_5"]} "PARK_5")\n\t(net {ids["PARK_3"]} "PARK_3")')
        for rail, points in ROUTES.items():
            for i, (a, b) in enumerate(zip(points, points[1:])):
                added.append(segment(ids[rail], 'B' if i else 'F', WIDTH[bool(i)], a, b))
    elif name == 'Supervisor':
        for old, new in SUPERVISOR.items():
            a, b = ids['/'+old], ids['/'+new]
            source = once(source, f'\n\t(net {a} "/{old}")', '')
            source = source.replace(f'(net {a} "/{old}")', f'(net {b} "/{new}")').replace(f'(net {a})', f'(net {b})')
        added += [segment(ids['/HEAD_3V3'], 'F', 0.4, '122.8625 73.05', '125.1375 73.05'),
                  segment(ids['/BUS_3V3'], 'F', 0.4, '147.8625 138.05', '150.1375 138.05')]

    if name == "Control":
        added.extend(shunts.routes(ids,segment))

    def feature(match):
        block = match.group()
        if match[1] == 'footprint':
            ref = REF.search(block)[1]
            block = revise_value(block, name, ref)
            if ref in omitted:
                block = once(block, '(attr smd)', '(attr smd dnp)')
                found.add(ref)
            if name == 'Control' and ref in PADS:
                rail = PADS[ref]
                block = block.replace(f'(net {ids["RET10"]} "RET10")', f'(net {ids[rail]} "{rail}")')
                if ref in ('U702', 'U703'):
                    block = block.replace('(pinfunction "IN")\n\t\t\t(pintype "power_in")',
                                          '(pinfunction "IN")\n\t\t\t(pintype "passive")')
            if name == 'Control' and ref in ('J7453', 'J670'):
                block = block.replace('(pintype "passive")', '(pintype "power_out")')
            if ref in ('U2203', 'U2110', 'L702', 'L703'):
                block = block.replace('(pintype "power_out")', '(pintype "passive")')
        elif name == 'Control' and f'(net {ids["RET10"]})' in block:
            # Delete common B.Cu and disconnect both IN/EN pairs.
            if '"B.Cu"' in block and match[1] == 'segment':
                return ''
            x, y = re.search(r'\((?:start|at) ([\d.]+) ([\d.]+)\)', block).groups()
            upper = float(y) < 64
            if match[1] == 'via' or (x == '156.95' and y in ('58.6', '69.9')):
                rail = 'V5' if upper else 'V3V3'
            elif x == '156.8625' and '(end 156.8625 ' in block:
                rail = 'PARK_5' if upper else 'PARK_3'
            else:
                return ''
            block = block.replace(f'(net {ids["RET10"]})', f'(net {ids[rail]})')
        if name == 'Control':
            return shunts.modify(block,match[1],ids,ref if match[1]=='footprint' else '')
        return block
    source = FEATURE.sub(feature, source)
    source = re.sub(r'\(rev "[^"]*"', '(rev "SHARED / DNP / HOLD"', source, count=1)
    source = source.replace('(gr_text "CONTROL DP1 ', '(gr_text "CONTROL SR1 ')
    source = source.replace('(gr_text "SUPERVISOR R0 ', '(gr_text "SUPERVISOR SR ')
    source = source.replace('(gr_text "R0  HOLD"', '(gr_text "SR  HOLD"')
    assert found == omitted, (name, found ^ omitted)
    if name == 'Power':
        # Historical metrology fixture only. J7821 retained its paired input. Power has /RET10, distinct from the
        # removed unslashed Control net. This string occurs only as a pad value.
        assert source.count('"RET10"') == 1 and '(property "Value" "RET10"' in source
        assert '/RET10' in ids
    else:
        assert '"RET10"' not in source
    return source.rstrip()[:-1] + ''.join(added) + ')\n'


def generate(name, omitted, out):
    src = BASE / name
    if not src.exists():
        src = BASE / 'interfaces' / name
    dest = out / name
    if name == 'Power':
        # Native review sheet replaces the Power overlay. No matched PCB yet.
        assert omitted == {'R7804', 'R7814'}, omitted
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns(
            '*.csv', '*.md', '*.py', '*.kicad_pcb', '*.kicad_prl', '*-backups'))
        return dest
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns('*.csv', '*.kicad_prl', '*-backups'))
    found = set()
    for p in sorted(dest.glob('*.kicad_sch')):
        p.write_text(schematic(p.read_text(), name, omitted, found))
    assert found == omitted, (name, found ^ omitted)
    for p in dest.glob('*.kicad_sym'):
        p.write_text(inactive_pins(p.read_text(), name))
    for p in dest.glob('*.kicad_pcb'):
        p.write_text(layout(p.read_text(), name, omitted))
    return dest


def nc(source, at):
    source, n = re.subn(r'\(wire\(pts\(xy ([\d.]+ [\d.]+)\).*?\(uuid "([^"]+)"\)\)\n'
                        r'\(label "[^"]+"\(at '+re.escape(at)+r' [^\n]*',
                        r'(no_connect (at \1) (uuid "\2"))', source)
    assert n == 1, at
    return source


def interface(source, name):
    aliases = {
        'HeadBias': {'HEAD_5V': 'HEAD_3V3', 'BUS_5V': 'BUS_3V3', 'CLK_RAW': 'CLOCK_5V'},
        'Panel': {'HEAD_5V': 'HEAD_3V3'},
        'Disconnect': {'TEE_N': 'PGND', 'AUX12': 'SYS12'},
        'Raw': {'TEE_N': 'PGND'},
        'Cooling': {'BAT_RAW': 'SYS12', 'COIL_RAW': 'FAN_SW'},
        'Tee': {'SAFE5': 'V5', 'SAFE3': 'V3V3', 'CAN_5V': 'V5', 'AUX_R': 'PGND',
                'TAP12_F': 'F_RET10', 'OVA12_F': 'F_OVP5_A', 'OVB12_F': 'F_OVP5_B'},
    }
    for old, new in aliases.get(name, {}).items():
        source = source.replace(f'(label "{old}"', f'(label "{new}"')
    if name == 'Collector':
        # No legacy mating power contacts. P1 and P2 move to keyed J9106.
        for at in ['43.18 38.1', '43.18 43.18', '43.18 48.26', '43.18 53.34',
                   '367.03 154.94', '367.03 160.02']:
            source = nc(source, at)
    if name == 'Tee':
        source = source.replace('(label "AUX12"(at 582.93 312.42 ', '(label "SYS12"(at 582.93 312.42 ')
        for old, xy, net in [
            ('AUX12','43.18 38.1','SYS12'), ('AUX12','905.51 69.85','SYS5'),
            ('AUX12','259.08 102.87','SYS5'), ('TAP12','474.98 312.42','SYS12'),
            ('OVA12','474.98 317.5','SYS5'), ('OVB12','525.78 317.5','RET10'),
            ('RET10','689.61 294.64','V5'), ('RET10','905.51 302.26','V3V3'),
        ]:
            source = once(source, f'(label "{old}"(at {xy} ', f'(label "{net}"(at {xy} ')
    if name == 'HeadBias':
        source = source.replace('(label "HEAD_3V3"(at 689.61 203.2 ', '(label "CLOCK_3V3"(at 689.61 203.2 ')
        source = source.replace('(label "CLK_DC"(at 167.64 168.91 ', '(label "CLOCK_3V3"(at 167.64 168.91 ')
        source = source.replace('(label "AUX_R"(at 185.42 168.91 ', '(label "HEAD_RET"(at 185.42 168.91 ')
    if name == 'Disconnect':
        if '(label "AUX_R"(at 525.78 205.74 ' in source:
            source = nc(source, '525.78 205.74')
        # Remove all six obsolete control / feedback terminals including
        # the two on the retired switch itself. Never force a healthy state.
        def isolate(m):
            return f'(no_connect (at {m[1]}) (uuid "{m[2]}"))'
        source = re.sub(r'\(wire\(pts\(xy ([\d.]+ [\d.]+)\).*?\(uuid "([^"]+)"\)\)\n'
                        r'\(label "RETURN_(?:DRV|FB)"[^\n]*', isolate, source)
    if name == 'Cooling' and '(hierarchical_label "FAN_SW"' in source:
        source = source.rstrip()[:-1] + (
            '(label "FAN_SW" (at 45.72 54.61 180) (effects (font (size 1.4 1.4)) (justify right)) '
            '(uuid "3dc8e214-1944-5651-865e-124f07778a6b"))\n)\n')
    return source


def verify(project, omitted, home):
    name = project.name
    sch = name + '.kicad_sch'

    def run(*cmd):
        subprocess.run(['kicad-cli', *cmd], cwd=project, env=dict(os.environ, HOME=home),
                       stdout=subprocess.DEVNULL, check=True)

    run('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', 'nets.xml', sch)
    run('sch', 'export', 'bom', '--exclude-dnp', '--fields', 'Reference,Value,MPN', '--labels', 'Reference,Value,MPN', '-o', 'bom.csv', sch)
    xml = ET.parse(project / 'nets.xml')
    dnp = {item.get('ref') for item in xml.findall('components/comp') if item.find("property[@name='dnp']") is not None}
    if name == 'Power':
        # Former CLR_A_N pull-up reference now belongs to the local veto.
        assert not dnp and not (project / 'Power.kicad_pcb').exists()
        assert xml.find("components/comp[@ref='R7814']") is None
    else:
        assert omitted <= dnp, (name, omitted - dnp)
    nodes = {node.get('ref')+'.'+node.get('pin'): net.get('name').split('/')[-1]
             for net in xml.findall('nets/net') for node in net.findall('node')}
    print(name, len(dnp), 'DNP', len(nodes), 'pins', flush=True)
    run('sch', 'erc', '--severity-all', '--exit-code-violations', '-o', 'erc.txt', sch)
    if (project / (name + '.kicad_pcb')).exists():
        run('pcb', 'drc', '--all-track-errors', '--schematic-parity', '--severity-all',
            '--exit-code-violations', '-o', 'drc.txt', name + '.kicad_pcb')

    with (project / 'bom.csv').open() as f:
        bom = {r['Reference']: r for r in csv.DictReader(f)}
    assert not dnp.intersection(bom)
    for ref, (value, mpn) in BRIDGE.get(name, {}).items():
        assert (bom[ref]['Value'], bom[ref]['MPN']) == (value, mpn)
    if name == 'Control':
        assert all(bom[k]['Value'] == v and bom[k]['MPN'] == MPN[k] for k, v in VALUES.items())
        assert 'RET10' not in nodes.values()
    if name == 'Supervisor':
        for ref, (_, value, mpn) in LIMITS.items():
            assert (bom[ref]['Value'], bom[ref]['MPN']) == (value, mpn)
    expected = {
        'Power': {'L_IN':'R591.1 R592.1', 'L1_IN':'R591.4 L501.1', 'L2_IN':'R592.4 L502.1',
                  'A1_K':'R591.3 R571.1','B1_K':'R591.2 R572.1',
                  'CSA_PROT':'R571.2 C521.1 U501.36','CSB_PROT':'R572.2 C521.2 U501.35',
                  'A2_K':'R592.3 R671.1','B2_K':'R592.2 R672.1',
                  'CSA2_PROT':'R671.2 C621.1 U501.1','CSB2_PROT':'R672.2 C621.2 U501.2',
                  'SYS5':'J7801.1 R7804.1 U7803.3 U7803.5 U7803.6 C7807.1 R7810.1',
                  'PERMIT':'U7803.1 R7804.2 R7805.1 Q7803.1', 'OVPA':'U501.9 R519.1 C525.1',
                  'SS_D':'U501.12 C514.1', 'NFAULT_D':'U501.27 Q7804.3 J574.1 Q570.3',
                  'EN_PWM':'U501.39 U501.43 R7807.2 Q7805.3', 'COMP1':'R528.1 C517.1 U501.26',
                  'COMP2':'R628.1 C520.1 U501.11', 'COMP_X':'R528.2 C516.1',
                  'COMP_X2':'R628.2 C616.1', 'AGND':'C516.2 C616.2 C517.2 C520.2 U501.44',
                  'CAP_P':'C502.1 R580.2 R581.2', 'HV_LOCAL':'R580.1 R581.1 D503.2 D507.2 D504.1'},
        'Control': {'LV_FAST':'R501.1 Q562.5','L_IN':'R501.4 J562.1',
                    'CSA1':'R501.3 J567.1 R8211.1','CSB1':'R501.2 J566.1 R8210.1',
                    'TRIP_P':'R8210.2 C8211.1 U8210.8','TRIP_N':'R8211.2 C8211.2 U8210.1',
                    'CMD_F':'R8221.2 C8223.1 U618.3', 'AGND':'C8223.2', 'V5':'J7451.1 C740.1 L702.2', 'V3V3':'J7453.1 C750.1 L703.2',
                    'PARK_5':'U702.2 U702.3', 'PARK_3':'U703.2 U703.3',
                    'V10_AUX':'J670.1 C8201.1 R8203.1', 'ISO_SRC':'J565.1 Q561.2 Q562.2'},
        'Supervisor': {'BUS_3V3':'J2101.1 U2110.5 R2160.1 R2162.1 U2120.7 U2103.13',
                       'HEAD_3V3':'J2204.1 U2203.5', 'BUS_T':'R2153.1', 'DIV_1':'R2153.2 R2154.1',
                       'V_CMP':'R2154.2 R2155.1 U2104.2', 'V_CEIL':'R2160.2 R2161.1 U2104.3',
                       'I_CEIL':'R2162.2 R2163.1 U2104.5', 'I_SRC':'U2120.5 U2104.6',
                       'BUS_RET':'R2155.2 R2161.2 R2163.2 U2120.3'},
        'Collector': {'NC':'J106.P1 J106.P2 J106.P3 J106.P4', 'SRC_SUM':'F2101.1',
                      'SUM_HI':'F2101.2 R2101.1', 'BUS48':'R2101.3 F2501.1', 'RUN_IN':'R2501.3'},
        'HeadBias': {'BUS_3V3':'J2101.1', 'HEAD_3V3':'J2204.1 J2205.1', 'CLOCK_3V3':'J3804.1 C90027.1'},
        'Panel': {'HEAD_3V3':'U90028.2'},
        'Disconnect': {'PGND':'J104.2 J90006.6 U90139.2 U90140.9 U90141.9', 'TAPSS':'Q90009.3 Q90010.3',
                       'NC':'K90011.3 K90011.4 U90139.12 U90139.13 U90140.24 U90141.24 J90006.8',
                       'BUS_TAP':'J104.1 FH501.2 FH1101.1', 'ISO_SRC':'J565.1'},
        'Cooling': {'SYS12':'F1401.1', 'FAN_F':'F1401.2 K90015.1', 'FAN_SW':'K90015.2 U90170.8 U90170.9',
                    'RTN_LOCAL':'U90170.15 U90170.25', 'PGND':'U90170.17', 'COIL12':'U90170.23 U90170.24 B1401.1'},
        'Tee': {'V5':'J7451.1 J7404.1', 'V3V3':'J7453.1 U90089.5 U90092.5',
                'PGND':'J7401.1 J7452.1 J7454.1', 'SYS5':'F90010.1 F90011.1','SYS12':'F90009.1'},
    }
    for net, refs in expected.get(name, {}).items():
        for ref in refs.split():
            assert (nodes[ref].startswith('unconnected-') if net == 'NC' else nodes[ref] == net), (ref, net, nodes[ref])
