"""Small KiCad-9 crossing, mask and rail regression. No production inputs."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from router import Routing, rect, pcb


def fixture(root):
    library = Path(os.environ.get('KICAD9_FOOTPRINT_DIR', '/usr/share/kicad/footprints'))
    b = pcb.BOARD()
    b.SetCopperLayerCount(4)
    outline = pcb.PCB_SHAPE(b)
    outline.SetShape(pcb.SHAPE_T_RECT)
    outline.SetLayer(pcb.Edge_Cuts)
    outline.SetWidth(pcb.FromMM(.05))
    outline.SetStart(pcb.VECTOR2I_MM(0, 0))
    outline.SetEnd(pcb.VECTOR2I_MM(26, 26))
    b.Add(outline)
    pads = []
    for i in range(8):
        net = pcb.NETINFO_ITEM(b, f'net{i}')
        b.Add(net)
        for j in range(2):
            f = pcb.FootprintLoad(str(library/'TestPoint.pretty'), 'TestPoint_Pad_D1.5mm')
            f.SetReference(f'TP{i}{j}')
            f.Reference().SetVisible(False)
            b.Add(f)
            xy = (3+2.5*i, 2+21*j)
            if i % 2:
                xy = xy[::-1]
            pads.append(xy)
            f.SetPosition(pcb.VECTOR2I_MM(*xy))
            for pad in f.Pads():
                pad.SetNet(net)

    area = rect(.6, .6, 25.4, 25.4)
    zone = pcb.ZONE(b)
    zone.SetLayer(pcb.In1_Cu)
    zone.SetNet(b.FindNet('net0'))
    zone.SetLocalClearance(pcb.FromMM(.25))
    poly = zone.Outline()
    poly.NewOutline()
    for x, y in area:
        poly.Append(pcb.FromMM(x), pcb.FromMM(y))
    b.Add(zone)
    r = Routing(b, 26, 26, layers=('F.Cu', 'B.Cu'), clearance=.20, width=.20)
    r.plane('net0', area)
    r.rule('net4', width=.25, clearance=.22, priority=1)
    r.remaining()
    routes = r.run(root, polish=2)
    holes = [(x, y) for n, k, l, x, y, *_ in routes if k == 'V']
    assert len(holes) > 2
    assert min((x-u)**2+(y-v)**2 for x, y in holes for u, v in pads) >= 1.25**2-1e-9
    pcb.SaveBoard(str(root/'smoke.kicad_pcb'), b)
    b = pcb.LoadBoard(str(root/'smoke.kicad_pcb'))
    filler = pcb.ZONE_FILLER(b)
    filler.Fill(b.Zones())
    pcb.SaveBoard(str(root/'smoke.kicad_pcb'), b)
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '-o',
                    'smoke.json', 'smoke.kicad_pcb'], cwd=root, check=True)
    data = json.loads((root/'smoke.json').read_text())
    assert not data['unconnected_items'], data['unconnected_items']
    assert not [v for v in data['violations'] if v['severity'] == 'error'], data['violations']

    # Sealing a pad on all layers must fail and leave the board unchanged.
    count = len(list(b.GetTracks()))
    q = Routing(b, 26, 26, layers=('F.Cu', 'B.Cu'))
    q.block(rect(1, 4, 3.5, 7))
    q.connect('net1', ['TP10.1', 'TP11.1'])
    try:
        q.run(root)
    except RuntimeError as error:
        assert 'exit 2' in str(error)
    else:
        raise AssertionError('blocked source routed')
    assert len(list(b.GetTracks())) == count
    print('Crossing, rail, solder opening and blocked pad OK')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        fixture(Path(work))
