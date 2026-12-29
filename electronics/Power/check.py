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

import draw
import envelope
import ports as interfaces
from inspection import critical, mutations, package_checks, DNP
from sequencing import scenarios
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
    ids = []
    sheets = sorted(HERE.glob('*.kicad_sch'))
    assert len(sheets) == 10
    boost = (HERE/"Boost.kicad_sch").read_text()
    assert "125 A × duty" in boost and "20 kHz   /   ISETD" in boost
    assert " = 25 A × duty" not in boost and "10.5 V nominal" not in boost
    for sheet in sheets:
        ids.extend(re.findall(r'\(uuid "([a-f0-9-]+)"\)', sheet.read_text()))
    assert ids and len(ids)==len(set(ids)), 'Repeated UUID in Power hierarchy'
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
    net = net.rsplit('/', 1)[-1]
    return 'NC' if net.startswith('unconnected-') else net


# Explicit overlays on the frozen DP2 pin map. No 78xx wiring is inherited.
def contract(previous):
    excluded = set('D503 D504 J578 J579 J580 TP579 TP580 J552 J553 J589'.split())
    expected = {ref: pins(row['pins']) for ref, row in previous.items()
                if not re.match(r'^[A-Z]+78', ref) and ref not in excluded}
    additions = '''
    J570 BIAS_OK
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
    Q503 SW1 SW1 SW1 GH HV_LOCAL
    Q603 SW2 SW2 SW2 GH2 HV_LOCAL
    R8224 IOUT1 IOUT_PROBE
    TP8201 IOUT_PROBE
    J7801 SYS5
    J7802 PGND
    R519 OVPA AGND
    C525 OVPA AGND
    C514 SS_D AGND
    C7807 SYS5 PGND
    U7803 PERMIT PGND MR_OK NC SYS5 SYS5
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
    assert not (set(expected) & set(draw.parts))
    expected.update({r: p.nets for r, p in draw.parts.items()})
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
        dict(actual, D507={'2':'HV_LOCAL','3':'LEG_H'}),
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


def verify_control(tmp):
    """C2 integration check against its actual XML, including the PA8 gate and both hard enables."""
    work = shutil.copytree(EL/'Control', tmp/'Control')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', 'control.xml', 'Control.kicad_sch'], cwd=work,
                   env=dict(os.environ, HOME=str(tmp)), check=True, stdout=subprocess.DEVNULL)
    doc = ET.parse(work/'control.xml')
    ctrl = {(n.get('ref'),n.get('pin')):normal(net.get('name'))
            for net in doc.findall('nets/net') for n in net.findall('node')}
    locks = {c.get('ref') for c in doc.findall('components/comp')
             if c.find("property[@name='dnp']") is not None}
    assert 'JP602' in locks
    assert ctrl['JP602','2']=='EN_PWM'
    assert ctrl['U701','42']==ctrl['R8220','1']=='CMD_PWM'
    assert ctrl['J673','1']=='EN_PWM' and ctrl['J676','1']=='CMD_DIG'
    assert ctrl['U1802','67']=='CMD_DIG'
    # U8201 PG is the only source. Permit FPGA pad reassignment but reject a return
    # wire without an input, an active Control drive or a missing pull-down.
    assert 'V10_AUX' not in ctrl.values() and not {'R91701', 'U8200', 'U8201'} & {r for r,p in ctrl}
    assert ctrl['U1850','4']==ctrl['J683','1']=='MR_OK'
    assert ctrl['J670','1']==ctrl['R8207','1']=='BIAS_OK' and 'R8207' not in locks
    status = [(n.get('ref'), n.get('pintype')) for net in doc.findall('nets/net')
              if normal(net.get('name'))=='BIAS_OK' for n in net.findall('node')]
    assert status.count(('U1802','input'))==1 and all(t in ('passive', 'input') for r,t in status)
    assert ctrl['J671','1']==ctrl['R8207','2']=='PGND'
    assert doc.findtext("components/comp[@ref='R8207']/value")=='47K 1%'
    assert doc.findtext("components/comp[@ref='U1850']/value")=='SN74AHCT1G126DBVR'
    # The load and acquisition calculations use these live C2 paths.
    assert ctrl['U530','7'] == ctrl['U531','3'] == ctrl['U8401','5'] == 'POST_I'
    assert ctrl['R1962','1']=='TEST_DRIVE'
    assert ctrl['R1962','2']==ctrl['R1963','1']==ctrl['J7636','1']=='TEST_REQ'
    assert ctrl['R1963','2']=='PGND'
    for ref,val in [('R1962','330R'),('R1963','10K')]:
        assert doc.findtext(f"components/comp[@ref='{ref}']/value").split()[0].upper()==val

    assert ctrl['U701','43']=='WD_KICK' and ctrl['U701','44']=='CMD_FRESH'
    for pair in read(HERE.parents[1]/'docs/relay-pairs.csv'):
        assert ctrl[tuple(pair['Control'].split('.'))] == pair['Net_C'], pair
    for pin,name in [(9,'VRAW_A_IN'),(10,'POST_ADC'),(12,'VLV_A'),(13,'VHV_A'),(14,'VBUS_A'),(22,'BR_ADC')]:
        assert ctrl['U701',str(pin)] == name, (pin,ctrl['U701',str(pin)])
    table = read(EL/'Control/MCU.csv')
    pads = {n.get('pin'):n.get('pinfunction') for n in doc.findall("nets/net/node[@ref='U701']")}
    assert len(pads)==len(table)==64
    for i, row in enumerate(table,1):
        pin = str(i)
        assert row['device']=='U701' and row['pin']==pin and row['firmware_writes']=='0'
        assert row['pad']==pads[pin] and normal(row['net'])==ctrl['U701',pin], row
def critical_values(catalog):
    # Keep the positive historical device checks with explicit, reviewed B8 substitutions.
    expected = {r['Ref']:r['MPN'] for r in read(ASM/'BridgeDelta.csv')
                if r['Ref'] in catalog and r['Board']=='Power'
                and r['Sheet'] in ('BridgeCore','BridgeStores')}
    expected.update(R610='RC0603FR-0710KL', R611='RC0603FR-07100RL', C601='C1206C912J5GACTU',
                    U501='LM5170QPHPRQ1', R519='RT0603BRD0768K1L', C525='C0603C220J5GACTU',
                    C514='C0603C223K5RACTU', U7803='TPS3808G50DBVR', R7804='RC0603FR-0711KL',
                    R518='RT0603BRD0715KL', D501='STPS30100ST', D506='LDP01-35AY',
                    R415='RH0505R600FE02', U415='UCC27511ADBVR',
                    Q415='BSC035N10NS5ATMA1', D415='SMBJ48A-E3/52',
                    F9671='0451006.MRL', F9673='0451002.MRL', R502='WSK25125L000DEA', R9670='WSK25122L000DEA',
                    U8201='TPS7A2501DRVR', D8201='STPS2L25U',
                    R8206='RC0603FR-0710KL', R91702='RC0603FR-074K7L',
                    R91705='RT0603BRD0718KL', R91706='RT0603BRD072K55L',
                    C91706='GRM32ER71E226KE15L', C91710='C1210C225K5RACTU',
                    C510='C1206C475K3RACTU', C511='C0805C225K3RACTU', R510='RC0603FR-0724R9L',
                    U5801='INA241A3IDDFR', U5802='INA241A3IDDFR', U5803='TLV9024PWR')
    for keys, sku in [
        ('C512 C612', 'C0805C474K3RACTU'),
        ('C518 C527', 'C0603C104K3RACTU'), ('Q502 Q503 Q602 Q603', 'BSC035N10NS5ATMA1'),
        ('R514 R515 R614 R615','RC0805FR-0710KL'),
        ('R591 R592', 'CSS4J-4026R-1L00F'), ('R571 R572 R671 R672', 'RC0603FR-071RL'),
        ('R528 R628','RT0603BRD07976RL'), ('C516 C616','C1206C683K5RACTU'),
        ('C517 C520','C0603C201J5GACTU'), ('C521 C621','C0805C474K3RACTU'),
        ('C552 C553 C554 C555', 'GYC1K560MCW1GS'), ('R503 R504','RH02582R00FE02'),
        ('D9671 D9673','B510C-13-F'), ('Q9650 Q8101 Q8102','AO3400A'),
        ('U9652','CQB50W8-36S12N'), ('R414','RH02522R00FE02'),
        ('K501','G9EJH-1-P-E DC12'), ('K402','G2R-1A-E DC12'),
    ]:
        expected.update(dict.fromkeys(keys.split(), sku))
    for ref,mpn in expected.items():
        assert catalog[ref]['MPN']==mpn, (ref, catalog[ref]['MPN'], mpn)
    for ref, value in dict(R518='15k', R519='68k1', C525='22p', C514='22n', R607='10k',
                           R91702='4K7', R91705='18K', R91706='2K55', R8206='10K',
                           C91706='22u', C91710='2u2', R510='24R9', C510='4u7', C511='2u2',
                           C512='470n', C612='470n', R415='5R6', R416='47R', R417='10R', R418='10k', R419='10k', C415='100n', C416='1u',
                           R610='10k', R611='100R', C601='9n1', R528='976R', R628='976R',
                           R7804='11k', R7805='100k', R7806='2k2', R7807='1k',
                           R7810='1k', C7807='100n', R5812='10k', R503='82R', R504='82R', R414='22R').items():
        assert catalog[ref]['Value'].split()[0]==value, ref
    assert catalog['R519']['Value'] == '68k1 0.1%' and catalog['C525']['Value']=='22p C0G'


def endpoints(actual, write):
    pairs = read(HERE.parents[1]/"docs/relay-pairs.csv")
    ctrl = {x["Power"]: x for x in interfaces.ports.values() if x["Owner"]=="C2"}
    assert len(pairs)==len(ctrl)==31 and {p['Power'] for p in pairs} == set(ctrl)
    assert len(interfaces.ports)==39
    for r in pairs:
        p = ctrl[r['Power']]
        assert p['Mate'] == "Control." + r["Control"]
        assert p["Remote_net"] == r["Net_C"] and p["Direction"] == r["At_Power"]
        assert actual[r["Power"][:-2]]["1"] == r["Net_P"]
    assert interfaces.ports["J554"]["Mate"] == "Disconnect.J104.2" and actual["J554"]["1"]=="PGND"
    for r in read(EL/'interfaces/Bindings.csv'):
        if r["To"].startswith("Power.J5"):
            k = r["To"].split(".")[1]
            if k in {"J578","J579","J580"}:
                assert k not in actual
                continue
            assert interfaces.ports[k]["Mate"] == r["From"]
            assert interfaces.ports[k]["Link"] == r["ID"]
    record("Endpoints", " ".join(interfaces.fields),
           [tuple(x[k] for k in interfaces.fields) for _,x in sorted(interfaces.ports.items())], write)


def cross_probe(doc, components):
    names = {}
    rows = []
    actual = {r:{} for r in components}
    for wire in doc.findall("nets/net"):
        path = wire.get("name")
        net = normal(path)
        if net != "NC":
            assert names.setdefault(net, path) == path, ("Local name collision", net, names[net], path)
        for node in wire.findall("node"):
            ref, pin = node.get("ref"), node.get("pin")
            sheet = components[ref].find("sheetpath").get("names").strip("/")
            assert pin not in actual[ref]
            actual[ref][pin] = net
            rows.append((ref, pin, node.get("pinfunction", ""), node.get("pintype", ""), path, net, sheet, "HOLD"))
    return actual, rows


def main(write, peers):
    draw.populate()
    draw.write_or_check(draw.outputs(), True)
    with tempfile.TemporaryDirectory() as folder:
        doc, bom, gap = capture(Path(folder))
    assert len(doc.findall("design/sheet")) == 10
    old = {r['reference']:r for r in read(EL/'Parts.csv') if r['board']=='Power'}
    components = {c.get('ref'):c for c in doc.findall('components/comp')}
    actual, probes = cross_probe(doc, components)
    expected = contract(old)
    validate(actual, expected)
    critical(actual)
    count = negatives(actual, expected) + mutations(actual)
    def selected(field):
        return {r for r,c in components.items() if c.find(f"property[@name='{field}']") is not None}
    assert not selected('exclude_from_board')
    omitted = selected('dnp')
    assert omitted==DNP
    assert components['R91701'].findtext('value')=='4K7'
    assert components['R91701'].findtext('fields/field[@name="MPN"]')=='RC0603FR-074K7L'
    assert doc.find("nets/net/node[@ref='U8201'][@pin='3']").get("pintype")=='open_collector'
    catalog = {r["Reference"]: r for r in bom}
    assert len(catalog)==len(bom)
    assert set(catalog)==set(actual)-selected('exclude_from_bom')-omitted
    assert all(r["Footprint"] and r["MPN"] and r["MPN"]!="OPEN" for r in bom)
    critical_values(catalog)
    mpn = {r: c.findtext('fields/field[@name="MPN"]','') for r,c in components.items()}
    for r,p in draw.parts.items():
        c = components[r]
        assert c.findtext("value")==p.value and c.findtext("footprint")==p.footprint and mpn[r]==p.mpn, r
        assert (r in omitted) == (p.population=="DNP")
        assert (r in selected("exclude_from_bom")) == (p.population=="LAND")
    # The CLI currently limits a parity category to 199. Compare the full set difference too.
    lost = len(set(old)-set(actual))
    added = len(set(actual)-set(old))
    assert gap['extra_footprint'] == lost
    assert gap['missing_footprint'] in {added, min(199, added)}
    assert gap['net_conflict'] > 0
    pkg = package_checks(actual, components)
    seq = scenarios(actual, mpn, omitted)
    endpoints(actual, write)
    if peers:
        with tempfile.TemporaryDirectory() as folder:
            verify_control(Path(folder))
        print('Live Control cross-probe passed.')
    else:
        print('Power locally checked. Run default check with C2 before any integration claim.')
    record("Pads", "Ref Footprint Electrical_numbers Physical_lands Source State", pkg, write)
    record("Pins", "Ref Pin Function Type Native_net Net Sheet State", sorted(probes), write)
    record("Sequence", "Case Mode From To Conducts Assumption State", seq, write)
    for name, study in [("Guard", screen), ("Command", command_screen)]:
        record(name, 'Screen Low High Unit Assumption State',
               [(label, f'{lo:.6f}', f'{hi:.6f}', unit, note, 'HOLD')
                for label, lo, hi, unit, note in study()], write)
    for name,rows in [("Residual", envelope.residual(catalog)), ("Pulse", envelope.pulse(catalog)),
                      ("PowerLoads", envelope.power(catalog, actual))]:
        record(name, 'Screen Low High Unit Assumption State',
               [(label, f'{lo:.6f}', f'{hi:.6f}', unit, note, 'HOLD')
                for label, lo, hi, unit, note in rows], write)
    netlist, population = [], []
    changes = Counter()
    sheets = {ref:c.find('sheetpath').get('names').strip('/') for ref,c in components.items()}
    for ref in sorted(set(actual) | set(old)):
        prev = old.get(ref,{})
        net = actual.get(ref,{})
        value = components[ref].findtext('value') if ref in actual else ''
        land = components[ref].findtext('footprint','') if ref in actual else ''
        state = ('removed' if ref not in actual else 'added' if not prev else
                 'changed' if (prev['value'],prev['land'],pins(prev['pins'])) != (value,land,net)
                 else 'unchanged')
        changes[state] += 1
        sheet = sheets.get(ref,"")
        pop = (draw.parts[ref].population if ref in draw.parts else
               "REMOVED" if state=="removed" else "FIT" if ref in catalog else "LAND")
        order = sorted(net,key=lambda k:(0,int(k)) if k.isdigit() else (1,k))
        netlist.append((ref,state,value,land,' '.join(f'{n}={net[n]}' for n in order),
                        prev.get('value',''), 'HOLD', sheet, pop))
        if ref in actual:
            role = draw.parts[ref].role if ref in draw.parts else "Native boost / see Boost sheet"
            fitted = int(ref in catalog)
            population.append((ref, value, mpn[ref], sheet, pop, fitted, 3*fitted, role, "HOLD"))
    record('Population','Ref Value Candidate_MPN Sheet Population Fit_per_station Fit_per_kit Role State',population,write)
    record('BOM', 'Ref Value Candidate_MPN Footprint Per_station Kit State Sheet',
           [(k, r['Value'], r['MPN'], r['Footprint'], 1, 3, 'HOLD', sheets[k]) for k,r in sorted(catalog.items())],write)
    record('Netlist', 'Ref From_DP2 Value Footprint Pin_nets DP2_value State Sheet Population',netlist,write)
    record('LayoutGap','KiCad_parity Category_count State Full_reference_difference',
           [(k,n,'BLOCKED', {"missing_footprint":added,"extra_footprint":lost}.get(k,"")) for k,n in sorted(gap.items())],write)
    print(f'Power ERC clean. {len(actual)} references, {len(probes)} pins, {len(bom)} fitted per station. '
          f'{count} rejected mutations and {len(seq)} path challenges.')
    print(dict(changes), 'Reported PCB parity discrepancies', sum(gap.values()), 'HOLD.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    parser.add_argument('--power-only', action='store_true', help='diagnostics only, omit the live C2 Control export')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Enable assertions')
    main(args.write, not args.power_only)
