"""Read actual pad locations, nets, pin one and paired tracks with KiCad 9."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
EL = ROOT / 'electronics'
sys.path[:0] = [str(ROOT), str(EL / 'distribution/Assembly')]
from electronics.distribution.Assembly.native import SNAPSHOT, central_file, central_project

FOCUS = {
    'ClockHead': 'J3801 J3804 J3805 C3801 C3802 C3803 C3804 C3805 C3806 C3807 R3801 R3803 U3801 U3805 X3801',
    'Control': 'J1801 J1802 U1801 C1801 C1802 C1803',
    'Tail': 'J1806 J1301 J1302 J1303 R1803 R1301 R1302 R1303',
}


def export(path, xml):
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', xml, path.with_suffix('.kicad_sch')], check=True)
    return ET.parse(xml)


def inspect(work, board, targets):
    path = EL / board / board
    sheet = path
    if board == 'Control':
        # P40 measured the central ISO1450 receiver. J1801 now belongs to a
        # different circuit. Pair this retired board with its own schematic.
        central_project(board, work / board)
        sheet = work / board / board
        assert path.with_suffix('.kicad_pcb').read_bytes() == central_file(board, 'Control.kicad_pcb')
    doc = export(sheet, work / (board + '.xml'))
    nets = {(node.get('ref'), node.get('pin')): net.get('name').lstrip('/')
            for net in doc.findall('./nets/net') for node in net}
    pcb = pcbnew.LoadBoard(str(path.with_suffix('.kicad_pcb')))
    pads, tracks = [], []
    for ref in targets.split():
        fp = pcb.FindFootprintByReference(ref)
        assert fp and not fp.IsDNP()
        for pad in fp.Pads():
            pin = pad.GetNumber()
            if not pin:
                continue
            net = pad.GetNetname().lstrip('/')
            assert net == nets[ref, pin], (board, ref, pin, net, nets.get((ref, pin)))
            pos = pad.GetPosition()
            shape = pad.GetShape()
            entry = {pcbnew.PAD_SHAPE_RECT: 'square', pcbnew.PAD_SHAPE_CIRCLE: 'round',
                     pcbnew.PAD_SHAPE_ROUNDRECT: 'rounded'}.get(shape, 'other')
            if ref.startswith('J'):
                first, other = ('square', 'rounded') if board == 'ClockHead' else ('rounded', 'round')
                assert entry == (first if pin == '1' else other), (ref, pin, entry)
            pads.append((board, ref, int(pin), fp.GetValue(), net if not net.startswith('unconnected-') else '-',
                         entry, pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y), pcbnew.ToMM(pad.GetDrillSize().x),
                         pcbnew.ToMM(pad.GetBoundingBox().GetWidth()),
                         pcbnew.ToMM(pad.GetBoundingBox().GetHeight())))
    for track in pcb.GetTracks():
        name = track.GetNetname().lstrip('/')
        if name in ('CLK_A', 'CLK_B'):
            assert track.GetLayer() == pcbnew.F_Cu and not isinstance(track, pcbnew.PCB_VIA)
            a, b = track.GetStart(), track.GetEnd()
            tracks.append((board, name, *(pcbnew.ToMM(x) for x in (a.x, a.y, b.x, b.y, track.GetWidth()))))
    assert len(pads) == sum(ref in targets.split() for ref, _ in nets), board
    return sorted(pads), sorted(tracks)


def rows(path):
    with (ROOT / path).open() as stream:
        return list(csv.DictReader(stream))


def distributed(work):
    """Follow the keyed transmitter and all four return conductors on C2–C4."""
    def capture(board, refs):
        doc = export(EL / board / board, work / ('live-' + board + '.xml'))
        nets = {n.get('name'): {p.get('ref')+'.'+p.get('pin') for p in n}
                for n in doc.findall('./nets/net')}
        parts = {c.get('ref'): c.findtext('value') for c in doc.findall('./components/comp')
                 if c.find("property[@name='dnp']") is None}
        if refs:
            pcb = pcbnew.LoadBoard(str(ROOT / 'physical' / board / (board + '.kicad_pcb')))
            for ref in refs.split():
                fp = pcb.FindFootprintByReference(ref)
                assert fp and not fp.IsDNP(), ref
                # The carrier ends at four wire lands, not a JINV1 footprint.
                if ref.startswith('W'):
                    terminal = 'JINV1.C'+str(5-int(ref[1:]))
                    assert fp.GetValue() == terminal, ref
                    expected = {'1': net for net, pins in nets.items() if terminal in pins}
                else:
                    assert fp.GetValue() == parts[ref], ref
                    expected = {p.split('.')[1]: net for net, pins in nets.items()
                                for p in pins if p.startswith(ref+'.')}
                actual = {p.GetNumber(): p.GetNetname() for p in fp.Pads() if p.GetNumber()}
                assert actual and actual == expected, (board, ref, actual.items() ^ expected.items())
        return nets, parts

    ctrl, cp = capture('Control', 'U1801 U1802 R1877 R1878 C1801 J1801 J1802 J7411 J7412')
    loom, lp = capture('Interconnect', '')
    inv, ip = capture('Inverter', 'W1 W2 W3 W4 J9192 R2206 R2207')
    assert cp['U1801'] == 'THVD1452DR'
    assert {'U1801.3', 'U1801.6', 'U1801.7', 'C1801.2', 'R1877.2', 'R1878.2'} <= ctrl['PGND']
    assert {'U1801.13', 'U1801.14', 'C1801.1'} <= ctrl['V3V3_LOCAL']
    assert ctrl['CLK_RX'] == {'U1801.2', 'TP1805.1', 'U1802.7'}
    assert ctrl['CLK_DE'] == {'U1801.4', 'TP1806.1', 'U1802.68', 'R1878.1'}
    assert ctrl['CLK_D'] == {'U1801.5', 'TP1807.1', 'U1802.69', 'R1877.1'}
    assert lp['R1802'] == '120R   /   1%' and ip['R2206'] == '120R 1%' and ip['R2207'] == '330R 1%'
    cuts = rows('physical/Harness/Cuts.csv')
    leads = rows('physical/Inverter/Harness.csv')
    mates = rows('electronics/Interconnect/Mates.csv')

    def wire(net, contact, pad, sheet):
        assert loom['/'+sheet+'/'+net] == {contact, 'XC'+pad.replace('.', 'P')+'.1'}, net
        assert [(r['A'], r['B']) for r in cuts if r['Group'] == net] == [(contact, 'Control.'+pad)], net

    def mate(left, pin, right, target, state):
        assert [(r['Right'], r['Pin_R'], r['Status']) for r in mates
                if (r['Left'], r['Pin_L']) == (left, pin)] == [(right, target, state)], (left, pin)

    for n, net, a, b, rx, end in (
            (1, 'REF_TEST', 'TEST_A', 'TEST_B', '', 'R2207.1'),
            (2, 'CLK_A', 'CLK_P_A', 'CLK_P_B', 'U1801.12', 'R2206.1'),
            (3, 'CLK_B', 'CLK_N_A', 'CLK_N_B', 'U1801.11', 'R2206.2'),
            (4, 'CLK_R_ISO', 'ARF_METAL', 'CLK_R_B', '', 'R2207.2 J9192.1')):
        assert ctrl['/Role/'+net] == {f'J1801.{n}', f'J1802.{n}', *rx.split()}, net
        front, back, load = f'J1801.C{n}', f'J1802.C{n}', f'JINV1.C{n}'
        wire(a, front, f'J1801.{n}', 'Clock')
        wire(b, back, f'J1802.{n}', 'Clock')
        assert inv['/'+net] == {load, *end.split()}, net
        assert [(r['From'], r['To']) for r in leads if r['Net'] == net] == [(load, f'W{5-n}.1')], net
        mate('INV', load, 'S01', front, 'contact')
        mate('S01', back, 'S02', front, 'contact')
        mate('S02', back, 'S03', front, 'contact')
        mate('S03', back, 'Cap', f'J1803.C{n}', 'contact' if rx else 'blind')
        if not rx:
            assert loom[f'unconnected-(J1803-BLIND-PadC{n})'] == {f'J1803.C{n}'}
    mate('INV', 'J9192.1', 'S01', 'dielectric', 'blind')
    for i, leg in enumerate('YZ', 1):
        net, pin = 'TX_'+leg, f'J741{i}.1'
        out, blank = f'JB9105.S{10+i}', f'JA9105.S{10+i}'
        assert ctrl['/Role/'+net] == {pin, f'U1801.{8+i}'}
        wire(net, out, pin, 'Trunk')
        assert loom[f'unconnected-(JA9105-{leg}-PadS{10+i})'] == {blank}
        mate('S01', out, 'S02', blank, 'blind')
        mate('S02', out, 'S03', blank, 'blind')
        mate('S03', out, 'Cap', f'J9107.S{10+i}', 'contact')
        assert loom['/Cap/END_'+leg] == {f'J1803.C{1+i}', f'J9107.S{10+i}', f'R1802.{i}'}
    print('Distributed clock pins, keyed cap, station wires and inverter terminations agree. HOLD.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    work = Path(sys.argv[1])
    for key in ('HOME', 'XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME'):
        os.environ[key] = str(work / key)
        (work / key).mkdir(exist_ok=True)
    captures = [inspect(work, board, targets) for board, targets in FOCUS.items()]
    print('Historical P40 replay with central Control at', SNAPSHOT[:7])
    distributed(work)
    for index, (name, fields) in enumerate((
        ('Pads', 'board ref pin value net shape x_mm y_mm drill_mm w_mm h_mm'),
        ('Traces', 'board net x0_mm y0_mm x1_mm y1_mm width_mm'),
    )):
        with (work / (name + '.csv')).open('w') as out:
            table = csv.writer(out, lineterminator='\n')
            table.writerow([*fields.split(), 'status'])
            for capture in captures:
                table.writerows([*r, 'HOLD'] for r in capture[index])
