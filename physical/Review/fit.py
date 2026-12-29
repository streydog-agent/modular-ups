"""Independent dry interference check on the distributed aggregate STEP exports.

Use the published exchange, without importing a generator or rebuilding solids.
Run under Debian FreeCAD via physical/Harness/run.sh ../Review/fit.py Packed.
"""
from argparse import ArgumentParser
from collections import Counter
import csv
import gzip
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import FreeCAD
import Part
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LAYERS = 'Base Stations Inverter Tray Leads Internal Lid Fixture Park'.split()


def table(path):
    with (ROOT/path).open(newline='') as fd:
        return list(csv.DictReader(fd))


def bounds(shape):
    b = shape.optimalBoundingBox(False, False)
    return np.array([b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax])


def overlap(boxes, b):
    # Shared surfaces can carry contact. Look for positive solid intersections.
    return np.all(np.minimum(boxes[..., 3:], b[3:]) -
                  np.maximum(boxes[..., :3], b[:3]) > 1e-6, axis=-1)


def hollow(ref, shape, box):
    # Prove empty boxes inside the pan and the looped lift tapes by Boolean
    # operations. This avoids clipping thousands of individual PCB solids
    # against the walls of the outer pan in the packed position.
    x,y,z,u,v,w = box
    if ref=='Base' and min(u-x,v-y,w-z)>120:
        gap = np.array([2.5,2.5,1.3,421.5,352.5,124.])
    elif ref=='Lift' and w-z>80:
        gap = np.array([-1.,y+.5,z+.5,425.,v-.5,w-.5])
    else:
        return None
    test = Part.makeBox(*(gap[3:]-gap[:3]), FreeCAD.Vector(*gap[:3]))
    assert not shape.common(test).Solids, (ref,gap)
    return gap


def swept_blanks(elements,tips,mode):
    """Challenge both blanks on each face throughout straight axial separation.

    Every facing part moves toward decreasing X relative to these blanks.
    Reject a box if it could still reach either blank after allowing 0.25 mm
    transverse offset in each direction and 0.30 mm additional axial approach.
    The opposite cap withdraws toward increasing X, locks lift in Z.
    """
    bodies = {ref:boxes for layer,ref,_,boxes,_ in elements}
    face = [boxes for layer,ref,_,boxes,_ in elements
            if (layer=='Inverter' if mode=='Deployed' else ref.startswith('First_'))]
    assert len(face)==(7 if mode=='Deployed' else 3)
    checked = 0
    for index in (1,2,3):
        station = bodies[f'S0{index}_Station']
        if index>1:
            face = [boxes for layer,ref,_,boxes,_ in elements
                    if layer=='Stations' and ref.startswith(f'S0{index-1}_')]
        near = np.concatenate(face)
        for pos in tips.values():
            x,y,z,u,v,w = station[pos]
            possible = ((near[:,4]>=y-.25) & (near[:,1]<=v+.25) &
                        (near[:,5]>=z-.25) & (near[:,2]<=w+.25))
            assert np.all(near[possible,3]<x-.30), (mode,index,pos)
            assert bodies[f'S0{index}_Bridge'][:,4].max()<y-.25
            assert bodies['S03_Cap'][:,0].min()>u+.30
            checked += 1
    assert checked==6
    print('Axial blank sweeps',checked,flush=True)


def inspect(mode,exchange):
    rows = [r for r in table(exchange/'Poses.csv') if r['Posture']==mode]
    register, = [r for r in table(exchange/'Envelopes.csv') if r['Component']==mode]
    source = exchange/(mode+'.step.gz')
    assert register['Path']==source.name and sha256(source.read_bytes()).hexdigest()==register['SHA256']
    layers = [name for name in LAYERS if any(r['Layer']==name for r in rows)]
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/(mode+'.step')
        with gzip.open(source,'rb') as src, path.open('wb') as out:
            shutil.copyfileobj(src,out)
        shape = Part.read(str(path))

    tips = {}
    count = Counter({'Power':1866, 'Control':2397, 'Inverter':66})
    for index in ('Station/Exchange/StationParts.csv', 'Station/Exchange/Parts.csv',
                  'Harness/Exchange/Parts.csv', 'Load/Exchange/LoadParts.csv', exchange/'CaseParts.csv'):
        for r in table(index):
            if r['Assembly']=='Station' and r['Instance'] in ('APlug1','APlug2'):
                tips[r['Instance']] = count['Station']
            count[r['Assembly']] += int(r['Solids'])
    assert len(tips)==2

    expected, corners = {
        'Packed': (17774, (0,0,-1.6,424,355,125)),
        'Deployed': (17798, (-527.42955,-465,.5,1044,625,137.175))
    }[mode]
    envelope = bounds(shape)
    print(mode,len(shape.Solids),envelope,flush=True)
    assert len(shape.Solids)==int(register['Solids'])==expected and np.max(abs(envelope-corners))<.001
    elements, stations = [], set()
    problems = []
    for layer, group in zip(layers,shape.childShapes(),strict=True):
        entries = [row for row in rows if row['Layer']==layer]
        for r, unit in zip(entries,group.childShapes(),strict=True):
            ref, part = r['Instance'], r['Component']
            bodies = unit.Solids
            assert len(bodies)==count[part], (ref,part,len(bodies),count[part])
            loc = unit.Placement
            origin = FreeCAD.Vector(*(float(r[axis]) for axis in 'XYZ'))
            assert (origin-loc.Base).Length<.001, (ref,origin,loc)
            for i, col in enumerate('UVW'):
                v = FreeCAD.Vector(*(float(r[col+axis]) for axis in 'xyz'))
                delta = v-loc.Rotation.multVec(FreeCAD.Vector(*np.eye(3)[i]))
                assert delta.Length<1e-6, (ref,col,v,loc)
            boxes = np.array([bounds(s) for s in bodies])
            if part=='Station':
                stations.add(ref)
                offset = 126.*int(ref[2])-126.
                base = np.array([offset,0.,0.])
                if mode=='Packed':
                    base += [16.3,3.7,1.9]
                for tip,z in (('APlug1',66.),('APlug2',78.)):
                    expected_box = np.tile(base,2)+[.8,168.9,z-3.1,3.2,175.1,z+3.1]
                    assert np.max(abs(boxes[tips[tip]]-expected_box))<.001, (ref,tip)
            extent = np.r_[boxes[:,:3].min(0),boxes[:,3:].max(0)]
            elements.append((layer,ref,bodies,boxes,extent))
        print(layer,len(entries),flush=True)

    assert stations=={'S01_Station','S02_Station','S03_Station'}
    swept_blanks(elements,tips,mode)
    tested, empty, clear = Counter(), {}, 0
    for (ga,a,parts,bs,A),(gb,b,others,cs,B) in combinations(elements,2):
        # The dock and each station have separate internal interference tests.
        if ga==gb=='Inverter':
            continue
        if ga==gb=='Stations' and a[:4]==b[:4] and not any(
                name.endswith(('_Bridge','_Cap')) for name in (a,b)):
            continue
        if not overlap(A,B):
            continue
        for i in np.flatnonzero(overlap(bs,B)):
            candidates = overlap(cs,bs[i])
            if ga=='Base':
                if (a,i) not in empty:
                    empty[a,i] = hollow(a,parts[i],bs[i])
                gap = empty[a,i]
                if gap is not None:
                    inside = (cs[:,:3]>=gap[:3]).all(1) & (cs[:,3:]<=gap[3:]).all(1)
                    clear += int((inside & candidates).sum())
                    candidates &= ~inside
            for j in np.flatnonzero(candidates):
                tested[ga,gb] += 1
                if tested[ga,gb]%500==0:
                    print(ga,gb,tested[ga,gb],flush=True)
                common = parts[i].common(others[j])
                volume = sum(abs(s.Volume) for s in common.Solids)
                if volume>1e-5:
                    problems.append((a,int(i),b,int(j),round(volume,7)))
                    print('common',problems[-1],flush=True)
    print(tested,sum(tested.values()),'inside empty boxes',clear,'clashes',len(problems),flush=True)
    assert len(elements)==len(rows)==int(register['Entries'])=={'Packed':83,'Deployed':86}[mode]
    assert not problems


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    parser = ArgumentParser()
    parser.add_argument('posture',choices=('Packed','Deployed'))
    parser.add_argument('--exchange',type=Path,default=ROOT/'Case/Exchange')
    args = parser.parse_args()
    inspect(args.posture,args.exchange.resolve())
