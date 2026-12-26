"""Derive a packed, unpowered FreeCAD gauge review. Never save over Packed."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'kit'))
from model import App, Part, V, bounds, rgb, write
import FreeCADGui as Gui

REPORT = ROOT / 'reports'
DIST = ROOT.parent / 'electronics/distribution'
HOST = 'Head/Web'
STAGES = {'Rail5': 'SYS5', 'Rail3V3': 'SYS3V3', 'Rail10V5': 'SYS10V5'}
COLORS = {'SYS5': '12BCAD', 'SYS3V3': '5782F2', 'SYS10V5': 'DD5073', 'SYS12': 'F09A40'}
STATIONS = ('Source1', 'Source2', 'Source3')


def rows(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def bodies(parts):
    """Millimetres along +X, +Z, then projection towards -Y on the vertical host."""
    result = {}

    def place(ref, x, z, size):
        w, h, depth = size
        assert ref not in result and 0 < x < x+w < 22 and 0 < z < z+h < 74
        result[ref] = Part.makeBox(w, depth, h, V(165+x, 202.45-depth, 17+z))

    for i, stage in enumerate(('Rail5', 'Rail3V3', 'Rail10V5')):
        assert parts[f'U9100{2+i}']['Sheet'] == stage
        base = 1 + 24*i
        prefix = str(915+i)
        place(f'U9100{2+i}', 7.7 if i < 2 else 13, base+8,
              (6.6, 7.6, 4.3) if i < 2 else (3.1, 5.1, 1.2))
        if i == 2:
            place('L91701', 3, base+7, (8, 7.7, 7.5))
        for k in range(6):
            place(f'R{prefix}{2+k:02}', 2.5+3*k, base+20.5, (2, 1, 1))
        # Bulk rows, two 1 uF positions per buck and small bypass/compensation parts.
        bulk = [*range(12, 20), 1, 2, 3, 4] if i < 2 else [10, 11, 12, 13, 1, 6, 7, 8]
        for k, n in enumerate(bulk):
            z = 16.6 if k >= len(bulk)-4 else 1+3.4*(k//4)
            place(f'C{prefix}{n:02}', 2.65+4.4*(k % 4), base+z, (3.5, 2.8, 2.8))
        if i < 2:
            for k in range(2):
                place(f'C{prefix}0{5+k}', 4.2+11.3*k, base+14, (2.3, 1.5, 1.5))
            for k in range(5):
                place(f'C{prefix}{7+k:02}', 4.5+11*(k % 2), base+8+2*(k//2), (2, 1, 1))
        else:
            for k, n in enumerate([2, 3, 4, 5, 9, 14]):
                place(f'C917{n:02}', 18, base+5+1.8*k, (2, 1, 1))

    assert set(result) == {k for k, r in parts.items() if r['Sheet'] in STAGES
                           and r['Status'] != 'DNP' and r['Value'] != 'Protected launch'}
    assert [parts[k]['Candidate_MPN'] for k in ('U91002', 'U91003', 'U91004', 'L91701')] == [
        'TPSM843A26RDGR', 'TPSM843A26RDGR', 'TPS552892RYQR', 'XAL7070-472ME']
    return result


def removed(row, dnp):
    """Use the project and reference together. Keep blank lands and unchanged volumes."""
    deck, key = row['deck'], row['key']
    project = {'Tee drive': 'Disconnect', 'Fan supply': 'Cooling', 'Head bias': 'HeadBias'}.get(deck, deck)
    ref = re.match(r'([A-Z]+[0-9]+)\b', row['title'])
    if ref and (project, ref[1]) in dnp:
        return project+' / '+ref[1]+' DNP'
    if key == 'AX_HeadWeb':
        return 'Replace drilled spine'
    if key in ('AX_TAPG', 'AX_TAPSS', 'AX_TeeStem'):
        return 'Gate drive interface open'
    if key == 'MP_M07':
        return 'Permanent return path open'
    if deck == 'Trunk' and key in {f'MECH_Trunk{i:03}' for i in range(14, 22)}:
        return 'Old auxiliary ways'
    if deck == 'Distribution' and row['title'].startswith('AUX_R'):
        return 'Retire separate return'
    if deck == 'Supervisor' and row['title'].startswith('J2205.1 '):
        return 'Leave clock feed unwired'
    return ''


def derive(target):
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail', False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled', False)
    inventory = {(r['unit'], r['key']): r for r in rows(REPORT/'Packed.csv')}
    changes = rows(DIST/'Assembly/Population.csv')
    dnp = {(r['Project'], r['Ref']) for r in changes if r['Variant'] == 'DNP'}
    assert ('Disconnect', 'K90011') in dnp
    doc = App.openDocument(str(ROOT/'Packed.FCStd'))
    doc.Label = 'Shared rails   /   PACKED GAUGES ONLY   /   HOLD'
    old_groups = [o for o in doc.Objects if o.TypeId == 'App::Part']
    old = [o for o in doc.Objects if o.TypeId == 'Part::Feature']

    def group(label):
        g = doc.addObject('App::Part', 'Study')
        g.Label = label
        return g

    head = group('Head   /   vertical package study')
    carrier = group('Head   /   SYS12   /   U91001 = U2501')
    leads = group('P3 to P6   /   straight gauges only')
    context = group('Packed context   /   old interfaces are keepouts only')
    for g in old_groups:
        context.addObject(g)
    expected, omissions = {}, []
    for o in old:
        kept, names, paint = [], [], []
        for key, shape in zip(o.Members.split(), o.Shape.childShapes(), strict=True):
            row = inventory.pop((o.Unit, key))
            assert o.DeckName == row['deck']
            reason = removed(row, dnp)
            if reason:
                omissions.append([o.Unit, o.DeckName, key, reason])
                continue
            names.append(key)
            kept.append(shape)
            paint.extend([rgb(row['rgb'])] * len(shape.Faces))
            expected[o.Unit+'/'+key] = tuple(float(row[c]) for c in 'x0 y0 z0 x1 y1 z1'.split())
        assert names
        if names != o.Members.split():
            o.Shape = Part.makeCompound(kept)
            o.Members = ' '.join(names)
            o.ViewObject.DiffuseColor = paint
        o.Revision = 'Shared review'
        if o.DeckName in ('Connector', 'Trunk', 'Distribution'):
            o.Label += '   /   inherited keepouts only'
        if o.DeckName in ('Tee drive', 'Fan supply'):
            o.Label = o.Unit+'   /   '+o.DeckName+'   /   remaining envelopes only'
        if o.DeckName in ('I1', 'Head bias'):
            for g in old_groups:
                if o in g.Group:
                    g.removeObject(o)
            if o.DeckName == 'I1':
                carrier.addObject(o)
                o.Label = 'U91001   /   U2501 carrier, bridge and lead allocation'
            else:
                assert names == ['AX_Foot', 'AX_FootBond']
                head.addObject(o)
                o.Label = 'H05   /   support and bond gauges'
    assert not inventory

    def add(parent, unit, key, label, shape, color):
        o = doc.addObject('Part::Feature', 'Gauge')
        parent.addObject(o)
        o.Label = label
        o.Shape = shape
        for prop, val in [('Members', key), ('Unit', unit), ('Status', 'HOLD')]:
            o.addProperty('App::PropertyString', prop, 'Inventory')
            setattr(o, prop, val)
        o.ViewObject.ShapeColor = rgb(color)
        o.ViewObject.DisplayMode = 'Flat Lines'
        o.ViewObject.LineWidth = 1
        expected[unit+'/'+key] = bounds(shape)

    add(head, 'Head', 'Web', 'Host envelope   /   no circuitry',
        Part.makeBox(22, 4.3, 74, V(165, 202.45, 17)), '175366')
    parts = {r['Ref']: r for r in rows(DIST/'SharedHead/Parts.csv')}
    packages = bodies(parts)
    for ref, shape in packages.items():
        row = parts[ref]
        rail = STAGES[row['Sheet']]
        color = {'C': 'D9AD71', 'R': 'B4C9CB', 'L': '263B4C'}.get(ref[0], COLORS[rail])
        add(head, 'Head', ref, f"{rail}   /   {ref}   /   {row['Value']}", shape, color)
    trunk = rows(DIST/'Assembly/Trunk.csv')
    for i, station in enumerate(STATIONS):
        for n, rail in enumerate(('SYS12', 'SYS5', 'SYS3V3', 'SYS10V5'), 3):
            key = f'P{n}'
            assert any(r['Net'] == rail and r['From'] == f'S0{i+1}.J9105A.{key}'
                       and r['To'] == f'S0{i+1}.J9105B.{key}' for r in trunk)
            start = V(52+86*i, 92 if n % 2 else 107, 57.5 if n < 5 else 62.5)
            add(leads, station, key, f'{station}   /   {key}   /   {rail}   /   open ends',
                Part.makeCylinder(2, 30, start, V(1, 0, 0)), COLORS[rail])
    for g in (context, carrier, leads):
        g.Visibility = False
    doc.recompute()
    view = Gui.activeDocument().activeView()
    rot = App.Rotation(V(0, 0, 1), 24).multiply(App.Rotation(V(1, 0, 0), 76))
    pos = V(176, 201, 53) + rot.multVec(V(0, 0, 130))
    view.setCamera(f'OrthographicCamera {{ position {pos.x} {pos.y} {pos.z} '
                   f'orientation {rot.Axis.x} {rot.Axis.y} {rot.Axis.z} {rot.Angle} '
                   'focalDistance 130 height 91 }')
    doc.saveAs(str(target))
    App.closeDocument(doc.Name)
    return expected, omissions, list(packages)


def return_trials(solids, boxes, report):
    """Try T19 on station 1 only. All points in source coordinates, endpoints provisional."""
    from loom import Loom, X
    handoff = rows(DIST/'Assembly/Handoff.csv')
    assert any(r['Net'] == 'PGND' and r['From'] == 'Power.J554.1'
               and r['To'] == 'Disconnect.J104.2' for r in handoff)
    path = [(60.5, 100, 95.5), (60.5, 75.5, 95.5), (60.5, 75.5, 61),
            (60.5, 82, 61), (44, 82, 61), (44, 94, 61), (44, 94, 37),
            (44, 110, 37), (44, 110, 31.7)]
    delta = V(24, 6, 6)
    a, b = (V(*p)+delta for p in (path[0], path[-1]))
    direct = Part.makeCylinder(2, (b-a).Length, a, b-a)
    loom = Loom()
    loom.sweep('T19', 'PGND', 'J554', 'J104 envelope', path, 3, 3.6, .6, X)
    formed = loom.parts['T19'].translated(delta)
    # Test a rectangular clearance through two *allocation volumes* only.
    tool = Part.makeBox(6.5, 12, 39, V(57, 74, 58)+delta)
    reservations = {'Source1/MECH_Trunk001', 'Source1/MP_Logic0'}
    ends = {'Source1/'+k for k in ('MECH_Power095', 'MECH_Power097', 'MECH_Interfaces007')}
    tests = []
    for name, shape, length in [('Direct', direct, (b-a).Length), ('Formed', formed, loom.routes['T19'][0]),
                                ('Relief', formed, loom.routes['T19'][0])]:
        extent = bounds(shape)
        best = float('inf')
        hits = set()
        for key, other in solids.items():
            if key in ends:
                continue
            bb = boxes[key]
            if any(max(extent[j]-bb[j+3], bb[j]-extent[j+3]) > 2 for j in range(3)):
                continue
            if name == 'Relief' and key in reservations:
                reduced = other.cut(tool)
                assert reduced.isValid()
                tests.append([name, round(length, 5), key, 'removed allocation', round(other.Volume-reduced.Volume, 5), ''])
                other = reduced
            volume = shape.common(other).Volume
            if volume > 1e-5:
                tests.append([name, round(length, 5), key, 'intersection', round(volume, 5), 0])
                hits.add(key)
            elif name == 'Relief':
                d = shape.distToShape(other)[0]
                if d < best:
                    best, nearest = d, key
        if name == 'Direct':
            assert 'Source1/DP2_Power' in hits
        if name == 'Formed':
            assert hits == reservations, hits
        if name == 'Relief':
            assert not hits and 0 < best < 2, (hits, best)
            tests.append([name, round(length, 5), nearest, 'nearest after trial', 0, round(best, 5)])
    report('Return', 'probe length_mm member result volume_mm3 gap_mm', tests)


def inspect(target, folder, expected, omissions, packages):
    with ZipFile(target) as z:
        assert z.testzip() is None
    doc = App.openDocument(str(target))
    doc.recompute()
    solids, boxes = {}, {}
    for o in doc.Objects:
        assert 'Invalid' not in o.State
        if o.TypeId == 'App::Part':
            assert o.Placement.isIdentity()
            continue
        if o.TypeId != 'Part::Feature':
            continue
        assert o.Status == 'HOLD' and o.Shape.isValid(), o.Label
        shapes = [o.Shape] if o.Name.startswith('Gauge') else o.Shape.childShapes()
        for key, shape in zip(o.Members.split(), shapes, strict=True):
            uid = o.Unit+'/'+key
            solids[uid] = shape
            boxes[uid] = bounds(shape)
            assert max(abs(x-y) for x,y in zip(boxes[uid], expected.pop(uid))) < 1e-4, uid
    assert not expected and 'Head/I1_Carrier' in solids
    for s in STATIONS:
        assert all(s+'/DP2_'+b in solids for b in ('Control', 'Power'))
        assert not any(s+'/'+k in solids for k in ('MP_M07', 'AX_U90145', 'AX_U90138', 'DP2_U8103',
                                                   'DP2_U702', 'DP2_U703'))
    new = [HOST] + ['Head/'+k for k in packages] + [f'{s}/P{n}' for s in STATIONS for n in range(3, 7)]
    # Exact distance on every potential nearest pair. Tight boxes give a lower
    # bound only. Boolean-test all contacts, including the intended seats.
    counts = [0, 0, 0]
    fit = []
    for uid in new:
        a = boxes[uid]
        near = {}
        contacts = {'Head/AX_Foot'} if uid == HOST else {HOST}
        if '/P' in uid:
            contacts = {uid.split('/')[0]+'/MECH_Trunk'+suffix for suffix in ('', '001')}
        if uid == HOST:
            contacts.update('Head/'+k for k in packages)
        candidates = []
        for k, b in boxes.items():
            if k == uid:
                continue
            counts[0] += 1
            lower = sum(max(a[j]-b[j+3], b[j]-a[j+3], 0)**2 for j in range(3))**.5
            candidates.append((lower, k))
        for lower, k in sorted(candidates):
            kind = 'gauge' if k in new else 'retained'
            if k not in contacts and lower > near.get(kind, (float('inf'),))[0]+1e-6:
                continue
            counts[1] += 1
            gap = solids[uid].distToShape(solids[k])[0]
            if lower < 1e-6:
                counts[2] += 1
                assert solids[uid].common(solids[k]).Volume < 1e-5, (uid, k)
            if k in contacts:
                assert gap < 1e-6, (uid, k, gap)
            else:
                assert gap > 1e-6, (uid, k, gap)
                near[kind] = min(near.get(kind, (float('inf'),)), (round(gap, 6), k))
        fit.append([uid, *a, *near['retained'], *near['gauge']])
    App.closeDocument(doc.Name)

    def report(name, cols, data):
        write(folder/f'Shared{name}.csv', cols+' status', [[*r, 'HOLD'] for r in data])
    return_trials(solids, boxes, report)
    report('Fit', 'gauge x0 y0 z0 x1 y1 z1 gap_mm retained gauge_gap_mm other_gauge', fit)
    report('Omissions', 'unit deck key reason', sorted(omissions))
    report('Reopen', 'members omitted packages web leads directed_pairs distance_tests common_tests hits',
           [[len(boxes), len(omissions), len(packages), 1, 12, *counts, 0]])
    print('Reopened', len(boxes), 'members,', len(packages), 'packages, tests', counts, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new .zip review bundle')
    parser.add_argument('--record', action='store_true', help='refresh Shared reports after review')
    args = parser.parse_args()
    if not __debug__ or args.output.suffix != '.zip' or args.output.exists():
        parser.error('Use assertions and an unused .zip output path')
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        model = folder/'Shared.FCStd'
        # Read back in a fresh, headless OCC session without cached render meshes.
        subprocess.run([sys.executable, '-B', __file__, '--derive', str(model)], check=True)
        inspect(model, folder, *json.loads((folder/'inventory.json').read_text()))
        reports = sorted(folder.glob('Shared*.csv'))
        for p in reports:
            if args.record:
                (REPORT/p.name).write_bytes(p.read_bytes())
            else:
                assert p.read_bytes() == (REPORT/p.name).read_bytes(), p.name
        with ZipFile(args.output, 'x', ZIP_DEFLATED) as z:
            for p in [model, ROOT/'Shared.md', *reports]:
                z.write(p, 'reports/'+p.name if p.suffix == '.csv' else p.name)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--derive':
        path = Path(sys.argv[2])
        assert path.name == 'Shared.FCStd' and not path.exists() and __debug__
        with (path.parent/'inventory.json').open('x') as manifest:
            json.dump(derive(path), manifest)
    else:
        main()
