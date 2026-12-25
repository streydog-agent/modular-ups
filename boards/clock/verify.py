"""Check native KiCad, L3.2 pin crosswalk, actual copper geometry and logical continuity."""
import csv
import json
import os
import subprocess
from pathlib import Path
from collections import defaultdict
from tempfile import TemporaryDirectory

import pcbnew as k
from board import get_nodes, position
from design import articles, head, tap, tail, service

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def checks(a):
    with TemporaryDirectory() as temp:
        f = Path(temp)/'report.json'
        for cmd, flags, ext in [('sch erc', [], 'sch'),
                                ('pcb drc', ['--all-track-errors','--schematic-parity'], 'pcb')]:
            args = ['kicad-cli',*cmd.split(),*flags,'--severity-all','--exit-code-violations',
                    '--format','json','--output',str(f),a.key+'.kicad_'+ext]
            result = subprocess.run(args,capture_output=True,text=True)
            if result.returncode:
                print(f.read_text() if f.exists() else result.stdout+result.stderr)
                result.check_returncode()
            data = json.loads(f.read_text())
            if ext == 'pcb':
                assert data['schematic_parity'] == [] and data['unconnected_items'] == []
                assert not data['violations']
            else:
                assert all(not sheet['violations'] for sheet in data['sheets'])


def divider(nets):
    """Trace inter-stage connections in the exported netlist. Ideal falling-edge model only."""
    chain = [(1,3,2),(4,7,5),(12,9,5),(15,13,2)]
    signal = nets['X3801', '3'][0]
    states = [0]*4
    for cp,q,div in chain:
        assert nets['U3805', str(cp)][0] == signal
        signal = nets['U3805', str(q)][0]
    assert signal == nets['U3801','6'][0] == '/CLK_TX'
    assert nets['U3805','2'][0] == nets['U3805','14'][0] == nets['J3804','3'][0]
    edges = []
    for tick in range(1,1001):
        for i, (_, _, div) in enumerate(chain):
            states[i] = (states[i]+1)%div
            if i==3:
                edges.append((tick,states[i]))
            if states[i]:
                break
    assert edges == [(x, (x//50)%2) for x in range(50,1001,50)]
    return "Ideal 10 MHz count model, 1000 input cycles, 20 output transitions, 50 cycles per half-period."


def crosswalk(a, w, nets):
    baseline = {}
    for r in csv.DictReader((ROOT/'../../l32/electrical/intended_nets.csv').open()):
        if r['Sheet'] in ('M18','S18','H04'):
            key = r['Function'] if r['Ref']=='U3805' else r['Pin']
            baseline[r['Ref'],key] = r
    new = {'R3803','C3804','C3805','C3806','C3807','J3804','J3805','J1805'}
    common = 0
    for (ref,pin),(signal,function,kind) in sorted(nets.items(),key=lambda x:(x[0][0],int(x[0][1]))):
        net = 'NC' if signal.startswith('unconnected-') else signal.removeprefix('/')
        old = None
        if ref == 'J1806':
            old = baseline['J1803',str(int(pin)+1)]
        elif ref in ('J1301','J1302','J1303'):
            old = baseline['J107',function]
        elif ref not in new:
            old = baseline[ref, function if ref=='U3805' else pin]
        if old:
            common += 1
            assert old['Net']==net, (a.key,ref,pin,net,old)
        w.writerow((a.key,ref,pin,function,kind,net,old['Ref'] if old else 'added',
                    old['Pin'] if old else '',old['Net'] if old else ''))
    return common


def geometry(a, nets, out):
    b = k.LoadBoard(a.key+'.kicad_pcb')
    copper = defaultdict(float)
    counts = defaultdict(int)
    x0 = {head.key: 49, tap.key: 43}.get(a.key)
    planes, barriers, left, right = set(), set(), [], []
    measured = {}
    def span(item):
        if x0 is None:
            return
        box = item.GetBoundingBox()
        x1,x2 = position(box.GetOrigin())[0],position(box.GetEnd())[0]
        assert x2 <= x0-3.5 or x1 >= x0+3.5
        if x2<x0:
            left.append(x2)
        else:
            right.append(x1)
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        p = next(p for p in a.parts if p.ref==ref)
        assert fp.GetFPIDAsString()==p.footprint and fp.GetValue()==p.value
        assert position(fp.GetPosition()) == tuple(round(v,6) for v in p.mm[:2])
        for pad in fp.Pads():
            key = ref,pad.GetNumber()
            span(pad)
            assert key not in measured
            measured[key] = pad.GetNetname()
    assert measured=={key:v[0] for key,v in nets.items()}
    for z in b.Zones():
        if z.GetIsRuleArea():
            assert z.GetDoNotAllowCopperPour() and z.GetDoNotAllowTracks()
            assert z.GetDoNotAllowVias() and z.GetDoNotAllowPads()
            barriers.add(z.GetLayer())
        else:
            assert z.IsFilled()
            planes.add((z.GetNetname(),z.GetLayer()))
            span(z)
    if x0:
        assert barriers == {k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu}
        assert planes == {('/HEAD_RET' if a==head else '/PGND',k.In1_Cu),
                          ('/CLK_R_ISO',k.In1_Cu),('/CLK5_ISO',k.In2_Cu),
                          ('/CLK3_H' if a==head else '/V3V3',k.In2_Cu)}
    for t in b.GetTracks():
        span(t)
        name = t.GetNetname()
        if isinstance(t,k.PCB_VIA):
            counts['via'] += 1
            assert name not in ('/CLK_A','/CLK_B','/CLK_TX','/CLK_RX','/XO_10M')
            continue
        layer = b.GetLayerName(t.GetLayer())
        assert layer=='F.Cu' or (layer=='B.Cu' and name=='/CLK_RST')
        n = k.ToMM(t.GetLength())
        copper[name] += n
        counts['segments'] += 1
        out.writerow([a.key,name,layer,*position(t.GetStart()),*position(t.GetEnd()),
                      round(k.ToMM(t.GetWidth()),4),round(n,5)])
    if a is service:
        assert set(copper)=={'/CANH','/CANL','/HEALTH_F_B','/HEALTH_R','/DOCK_F_B','/DOCK_R'}
        pair = ('/CANH','/CANL')
    else:
        pair = ('/CLK_A','/CLK_B')
    assert abs(copper[pair[0]]-copper[pair[1]])<1e-4
    stub = 0
    if a is tap:
        stub = sum(k.ToMM(t.GetLength()) for t in b.GetTracks() if t.GetNetname()=='/CLK_A'
                   and min(position(t.GetStart())[0],position(t.GetEnd())[0])<56)
        assert 0<stub<10
    return (len(measured),counts['segments'],counts['via'],len(planes),copper[pair[0]],
            min(right)-max(left) if x0 else None,stub)


def main():
    version = subprocess.check_output(['kicad-cli','version'],text=True).strip()
    lines = ['Routing verification   /   KiCad '+version, 'UNPOWERED   /   NO FABRICATION', '']
    with open('pins.csv','w') as f, open('routes.csv','w') as g:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('Board Reference PhysicalPin Function PinType Net L32Ref L32LogicalPin L32Net'.split())
        traces = csv.writer(g,lineterminator='\n')
        traces.writerow('Board Net Layer X1_mm Y1_mm X2_mm Y2_mm Width_mm Length_mm'.split())
        for a in articles:
            checks(a)
            nets = get_nodes(a.key)
            common = crosswalk(a, w, nets)
            pads,segs,vias,planes,ab,gap,stub = geometry(a,nets,traces)
            lines += [a.key, 'ERC 0, DRC 0, unconnected 0, schematic parity 0, all severities.',
                      f'{len(a.parts)} footprints, {pads} pads, {common} mapped to L3.2, {pads-common} added.',
                      f'{segs} tracks, {vias} vias, {planes} filled planes.',
                      f'Each pair conductor total track length including branches {ab:.3f} mm.']
            if gap:
                lines.append(f'Copper envelope separation at isolator {gap:.3f} mm.')
            if stub:
                lines.append(f'Input land to receiver pad tee centerline {stub:.3f} mm.')
            if a==head:
                lines.append(divider(nets))
            lines.append('')
    lines.append('No claim for impedance, safety insulation, approved parts, powered tests or complete phase control.')
    print('\n'.join(lines))
    Path('verification.txt').write_text('\n'.join(lines)+'\n')


if __name__ == '__main__':
    main()
