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
CENTRAL = BASE.parent/'verification/fixtures/central'
SNAPSHOT = '69f3b0ddb7f5568400ce386c3dcca020d89069a0'


def central_file(name, path):
    return subprocess.check_output(['git', 'show', f'{SNAPSHOT}:electronics/{name}/{path}'],
                                   cwd=BASE.parent)


def central_project(name, dest):
    # These two historical boards no longer share any hierarchy with C1/C2.
    # Materialize only the original schematic assets, outside the source tree.
    revision = f'{SNAPSHOT}:electronics/{name}'
    paths = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', revision],
                                    cwd=BASE.parent, text=True).splitlines()
    for path in paths:
        if path.endswith(('.kicad_sch', '.kicad_sym', '.kicad_mod', '.kicad_pro', '-lib-table')):
            out = dest / path
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(central_file(name, path))


with Path(__file__).with_name('Notes.csv').open() as stream:
    NOTES = [(r['Superseded'],r['Shared']) for r in csv.DictReader(stream)]
BOARDS = ('Control', 'Power')
SUPERVISOR = {'HEAD_5V': 'HEAD_3V3', 'BUS_5V': 'BUS_3V3'}

# (legacy display value, new value, candidate). Procurement and drift qualification open.
LIMITS = {
    'R2153': ('95k3 0.1%', '95k3 0.01%', 'PLT0805Z9532LST1'),
    'R2154': ('95k3 0.1%', '95k3 0.01%', 'PLT0805Z9532LST1'),
    'R2155': ('10k 0.1%', '10k 0.01%', 'PLT0805Z1002LST1'),
    'R2160': ('29k4 0.1%', '33k2 0.1%', 'TNPW08053322BEEA'),
    'R2162': ('48k7 0.1%', '50k5 0.1%', 'TNPW08055052BEEA'),
}
# DP1 label positions. KiCad XML and layout parity check the resulting individual pins.
WIDTH = (0.6, 0.9)
ROUTES = {
    'V5': ('154.4 57.4', '155.6 58.6', '155.7 58.7', '165.9 58.7'),
    'V3V3': ('154.4 68.7', '155.6 69.9', '162.1 69.9', '165.9 66.1'),
}
SYMBOL = re.compile(r'\(symbol\s*\(lib_id\s+.*?\(instances\b', re.S)
FEATURE = re.compile(r'^\t\((footprint|segment|via)\b.*?^\t\)', re.S | re.M)
REF = re.compile(r'\(property\s+"Reference"\s+"([^"]+)"')


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one {old} in {text[:60]}')
    return text.replace(old, new)


def revise_value(block, name, ref):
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
    return source


def schematic(source, name, omitted, found):
    def change(match):
        block = match.group()
        ref = REF.search(block)[1]
        if ref in omitted:
            block = once(block, '(dnp no)', '(dnp yes)')
            found.add(ref)
        return revise_value(block, name, ref)

    source = interface(SYMBOL.sub(change, source), name)
    source = inactive_pins(source, name)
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
    if name == 'Supervisor':
        for old, new in SUPERVISOR.items():
            a, b = ids['/'+old], ids['/'+new]
            source = once(source, f'\n\t(net {a} "/{old}")', '')
            source = source.replace(f'(net {a} "/{old}")', f'(net {b} "/{new}")').replace(f'(net {a})', f'(net {b})')
        added += [segment(ids['/HEAD_3V3'], 'F', 0.4, '122.8625 73.05', '125.1375 73.05'),
                  segment(ids['/BUS_3V3'], 'F', 0.4, '147.8625 138.05', '150.1375 138.05')]

    def feature(match):
        block = match.group()
        if match[1] == 'footprint':
            ref = REF.search(block)[1]
            block = revise_value(block, name, ref)
            if ref in omitted:
                block = once(block, '(attr smd)', '(attr smd dnp)')
                found.add(ref)
            if ref in ('U2203', 'U2110', 'L702', 'L703'):
                block = block.replace('(pintype "power_out")', '(pintype "passive")')
        return block
    source = FEATURE.sub(feature, source)
    source = re.sub(r'\(rev "[^"]*"', '(rev "SHARED / DNP / HOLD"', source, count=1)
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
    if name == "Inverter" or not src.exists():
        src = BASE / 'interfaces' / name
    dest = out / name
    if name in BOARDS:
        assert not omitted, (name,omitted)
        central_project(name, dest)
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
        for at in ('367.03 292.1','43.18 294.64'):
            source = nc(source,at)  # retired CAN power and return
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
        if '(lib_id "Disconnect:I1_J564")' in source:
            for at in ('367.03 69.85','582.93 69.85'):
                source = nc(source,at)  # removed Q561/562 gate and source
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
    if name in BOARDS:
        assert not (project / (name + '.kicad_pcb')).exists()
        assert dnp == ({'JP602','R535','R546'} if name=='Control' else set())
        assert (project/sch).read_bytes() == central_file(name, sch)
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
    if name in BOARDS:
        with (CENTRAL/name/'BOM.csv').open() as f:
            fitted = {r['Ref']:r['Value'] for r in csv.DictReader(f)}
        assert {k:r['Value'] for k,r in bom.items()} == fitted
        with (CENTRAL/name/'Netlist.csv').open() as f:
            registers = {r['Ref']+'.'+k:v for r in csv.DictReader(f)
                         for k,v in (t.split('=',1) for t in r['Pin_nets'].split())}
        nets = {k:'NC' if name=='Power' and v.startswith('unconnected-') else v
                for k,v in nodes.items()}
        assert registers == nets, (name, sorted(registers.items() ^ nets.items())[:5])
    if name == 'Control':
        assert not {'RET10','LV_FAST','BOOST_IN','CMD_A','PACK_PWM'} & set(nodes.values())
    if name == 'Supervisor':
        for ref, (_, value, mpn) in LIMITS.items():
            assert (bom[ref]['Value'], bom[ref]['MPN']) == (value, mpn)
    expected = {
        'Power': {'ISETD':'U501.42 R610.1 R611.2', 'CMD_DIG':'J576.1 R611.1',
                  'ISETA':'U501.45 C601.1', 'FAST_TRIP':'J582.1 R573.1',
                  'L_IN':'R591.1 R592.1', 'L1_IN':'R591.4 L501.1', 'L2_IN':'R592.4 L502.1',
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
        'Control': {'L_IN':'J560.1 J562.1 C551.1 C552.1 C553.1 D501.1',
                    'V5':'J7451.1 C740.1 U707.3', 'V3V3':'J7453.1 C750.1 U707.5',
                    'V10_AUX':'J670.1 C8201.1 R8203.1', 'CMD_DIG':'J676.1 U1802.67 R8223.2',
                    'POST_OK':'J7620.1 U1808.1', 'COLD_CLEAR':'J7621.1 U1808.3',
                    'TAP_OK':'U1808.6 U1802.45 TP1220.1', 'TAP_PARK':'U1808.4 U1802.47',
                    'SNS_HI':'TP8401.1 R8401.1', 'SNS_LO':'TP8402.1 R8402.1',
                    'FAST_TRIP':'J682.1 U531.1 U1802.15 TP1216.1',
                    'PACK_DAC':'TP8403.1 U701.18 R541.1'},
        'Front': {'BAT_RAW':'K90008.2 Q401.2','SNS_HI':'R401.2 TP8401.1',
                  'SNS_LO':'R401.3 TP8402.1 U401.19','PROT':'R401.4 K401.1 K402.1',
                  'L_IN':'JP401.2 J560.1 J568.1'},
        'Station': {'FAST_TRIP':'TP1309.1 U90102.2',
                    'FAST_TRIP_N':'U90102.4 U90110.1 U90111.1',
                    'CLK_RX':'TP1805.1 U90117.3 U90123.3',
                    'POWER_OK':'TP1207.1 U90113.6 U90119.6',
                    'TAP_OK':'TP1220.1 U90109.6 U90110.3', 'PACK_DAC':'TP8403.1'},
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
                       'NC':'J564.1 J565.1 K90011.3 K90011.4 U90139.12 U90139.13 U90140.24 U90141.24 J90006.8',
                       'BUS_TAP':'J104.1 FH501.2 FH1101.1'},
        'Cooling': {'SYS12':'F1401.1', 'FAN_F':'F1401.2 K90015.1', 'FAN_SW':'K90015.2 U90170.8 U90170.9',
                    'RTN_LOCAL':'U90170.15 U90170.25', 'PGND':'U90170.17', 'COIL12':'U90170.23 U90170.24 B1401.1'},
        'Tee': {'RET_OK':'U90094.4','RET_PG':'U90171.4 U90094.1',
                'OVPG_A':'U90172.4 U90094.3','OVPG_B':'U90173.4 U90094.6',
                'NC':'J7401.1 J7404.1', 'V5':'J7451.1', 'V3V3':'J7453.1 U90089.5 U90092.5',
                'PGND':'J7452.1 J7454.1', 'SYS5':'F90010.1 F90011.1','SYS12':'F90009.1'},
    }
    for net, refs in expected.get(name, {}).items():
        for ref in refs.split():
            assert (nodes[ref].startswith('unconnected-') if net == 'NC' else nodes[ref] == net), (ref, net, nodes[ref])
