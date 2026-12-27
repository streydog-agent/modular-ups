"""Read actual pad locations, nets, pin one and paired tracks with KiCad 9."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
FOCUS = {
    'ClockHead': 'J3801 J3804 J3805 C3801 C3802 C3803 C3804 C3805 C3806 C3807 R3801 R3803 U3801 U3805 X3801',
    'Control': 'J1801 J1802 U1801 C1801 C1802 C1803',
    'Tail': 'J1806 J1301 J1302 J1303 R1803 R1301 R1302 R1303',
}


def inspect(work, board, targets):
    path = ROOT / 'electronics' / board / board
    xml = work / (board + '.xml')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', xml, path.with_suffix('.kicad_sch')], check=True)
    doc = ET.parse(xml)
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


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    work = Path(sys.argv[1])
    for key in ('HOME', 'XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME'):
        os.environ[key] = str(work / key)
        (work / key).mkdir(exist_ok=True)
    captures = [inspect(work, board, targets) for board, targets in FOCUS.items()]
    for index, (name, fields) in enumerate((
        ('Pads', 'board ref pin value net shape x_mm y_mm drill_mm w_mm h_mm'),
        ('Traces', 'board net x0_mm y0_mm x1_mm y1_mm width_mm'),
    )):
        with (work / (name + '.csv')).open('w') as out:
            table = csv.writer(out, lineterminator='\n')
            table.writerow([*fields.split(), 'status'])
            for capture in captures:
                table.writerows([*r, 'HOLD'] for r in capture[index])
