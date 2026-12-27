"""Common open-loop FreeCAD review helpers. Never write a reference assembly."""
from collections import defaultdict
from io import StringIO
import csv
import math
from pathlib import Path
from zipfile import ZipFile

from assemble import D, App, Part, V, Piece, bounds, positive, rgb, rows


def load_source():
    data = {r['key']: r for r in rows(D/'Source.csv')}
    doc = App.openDocument(str(D.parent/'Source.FCStd'))
    doc.recompute()
    result = {}
    for o in doc.Objects:
        if o.TypeId != 'Part::Feature':
            continue
        key = o.Members
        r = data.pop(key)
        assert o.Status == 'HOLD' and o.DeckName == r['deck']
        assert all(abs(a-float(r[c])) <= 1e-5 for a, c in zip(
                   bounds(o.Shape), 'x0 y0 z0 x1 y1 z1'.split()))
        result[key] = Piece('Source1', o.DeckName, key, r['title'], r['rgb'], o.Shape, r['item'])
    assert not data
    App.closeDocument(doc.Name)
    return result


def report(path, fields, data, record):
    """Compare byte-for-byte during verify. Never correct drift implicitly."""
    content = StringIO()
    writer = csv.writer(content, lineterminator='\n')
    header = fields.split()
    writer.writerow(header+['status'])
    for r in data:
        assert len(r) == len(header), (path, header, r)
        writer.writerow([*r, 'HOLD'])
    payload = content.getvalue().encode('utf-8')
    if record:
        path.write_bytes(payload)
    elif not path.exists() or path.read_bytes() != payload:
        raise SystemExit(f'Report differs: {path}')


def lower(a, b):
    """Lower bound on distance, mm, from tight boxes in installed coordinates."""
    return math.hypot(*(max(a[j]-b[j+3], b[j]-a[j+3], 0) for j in (0,1,2)))


class Scene:
    def __init__(self, items):
        self.shapes = {k: p.shape for k, p in items.items()}
        self.bb = {k: bounds(s) for k, s in self.shapes.items()}
        self.candidates = self.booleans = self.distances = 0
        self.split = {}

    def overlap(self, key, s):
        self.booleans += 1
        if key.endswith('_Lands'):
            if key not in self.split:
                self.split[key] = [(bounds(q),q) for q in self.shapes[key].Solids]
            a = bounds(s)
            return sum(s.common(q).Volume for b,q in self.split[key] if positive(a,b))
        return s.common(self.shapes[key]).Volume

    def probe(self, q, skip=(), limit=5):
        """Check all unskipped solids. Coincident faces are listed explicitly."""
        a = bounds(q)
        candidates = []
        for k, b in self.bb.items():
            if k in skip:
                continue
            self.candidates += 1
            estimate = lower(a,b)
            if estimate <= limit+1e-6:
                candidates.append((estimate,k))
        best = (float(limit), 'outside screen')
        seats, hits = [], []
        for d, k in sorted(candidates):
            if d > best[0]+1e-6:
                break
            if positive(a,self.bb[k]):
                v = self.overlap(k,q)
                if v > 1e-5:
                    hits.append((k,round(v,6)))
                    continue
            self.distances += 1
            gap = q.distToShape(self.shapes[k])[0]
            if gap < 1e-6:
                seats.append(k)
            else:
                best = min(best,(round(gap,6),k))
        return best, sorted(seats), sorted(hits)

    def installed(self, keys, limit=5):
        fit = []
        collisions = []
        for k in sorted(keys):
            q = self.shapes[k]
            assert q.isValid() and len(q.Solids), k
            best, seats, hits = self.probe(q,{k},limit)
            collisions += [(k,*h) for h in hits]
            fit.append([k,*self.bb[k],len(q.Solids),round(q.Volume,5),*best,' '.join(seats)])
        assert not collisions, collisions
        return fit


FIT = 'member x0 y0 z0 x1 y1 z1 solids volume_mm3 nearest_gap_mm other seats'
REOPEN = 'members native_solids step_solids native_mm3 step_mm3 x0 y0 z0 x1 y1 z1'


def save(path, items, groups, default_hidden, center, height, angles=(28,65), control=None, primitive=None):
    """Write labeled solids to STEP and a history-free native reference tree.

    groups(p) supplies a group title and translation per mm of Review.B2.
    control(doc, cells, objects) optionally adds other inspection expressions.
    primitive(doc,p) can replace an inspection feature by a parametric primitive.
    """
    import Import
    import FreeCADGui as Gui
    prefs=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    prefs.SetBool('CreateBackupFiles',False)
    prefs.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    doc = App.newDocument('Exchange')
    for p in items:
        o = doc.addObject('Part::Feature','Element')
        o.Label = p.uid
        o.Shape = p.shape
    doc.recompute()
    Import.export(doc.Objects,str(path.with_suffix('.step')))
    App.closeDocument(doc.Name)
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
    doc = App.newDocument(path.stem)
    doc.Label = path.stem+'   /   design study   /   HOLD'
    cells = doc.addObject('Spreadsheet::Sheet','Review')
    cells.set('A1','Inspection only   /   HOLD')
    cells.set('A2','Explode, diagram only (0–30 mm)')
    cells.set('B2','0 mm')
    cells.setColumnWidth('A',285)
    decks, objects = {}, {}
    for p in items:
        name, scale = groups(p)
        if name not in decks:
            group = decks[name] = doc.addObject('App::Part','Deck')
            group.Label = name
            for axis, factor in zip('xyz',scale,strict=True):
                if factor:
                    group.setExpression('Placement.Base.'+axis,'Review.B2 * ('+str(factor)+')')
        o = primitive(doc,p) if primitive else None
        if o is None:
            o = doc.addObject('Part::Feature','Member')
            o.Shape = p.shape
        decks[name].addObject(o)
        assert p.uid not in objects
        objects[p.uid] = o
        o.Label = p.title+'    ['+p.uid+']'
        for n, v in [('MemberID',p.uid), ('Status','HOLD'), ('Function',p.family), ('Stock',p.part)]:
            o.addProperty('App::PropertyString',n,'Inventory')
            setattr(o,n,v)
        o.ViewObject.ShapeColor=rgb(p.color)
        o.ViewObject.DisplayMode='Flat Lines'
        o.ViewObject.LineWidth=1
    if control:
        control(doc,cells,objects)
    for name, g in decks.items():
        if name in default_hidden:
            g.Visibility=False
    doc.recompute()
    assert all('Invalid' not in o.State for o in doc.Objects)
    view = Gui.activeDocument().activeView()
    rot=App.Rotation(V(0,0,1),angles[0]).multiply(App.Rotation(V(1,0,0),angles[1]))
    dist=4*height
    pos=V(*center)+rot.multVec(V(0,0,dist))
    view.setCamera(f'OrthographicCamera {{ position {pos.x} {pos.y} {pos.z} '
                   f'orientation {rot.Axis.x} {rot.Axis.y} {rot.Axis.z} {rot.Angle} '
                   f'focalDistance {dist} height {height} }}')
    doc.saveAs(str(path))
    App.closeDocument(doc.Name)


def readback(path, items, groups, extra=None):
    """Reopen native and exchange files. Match every solid by mass properties."""
    with ZipFile(path) as z:
        assert z.testzip() is None
    doc=App.openDocument(str(path))
    doc.recompute()
    expected={p.uid:p for p in items}
    assert len(expected)==len(items)
    native, objects = [], {}
    def centre(a):
        if a.ShapeType=='Solid':
            return a.Solids[0].CenterOfMass
        return sum((s.CenterOfMass*s.Volume for s in a.Solids),V())/a.Volume
    def same(a,b):
        return (max(abs(x-y) for x,y in zip(bounds(a),bounds(b))) < 2e-4
                and abs(a.Volume-b.Volume) < max(2e-4,abs(a.Volume)*1e-7)
                and (centre(a)-centre(b)).Length < 3e-4)
    for o in doc.Objects:
        assert 'Invalid' not in o.State, (o.Label,o.State)
        if not hasattr(o,'MemberID'):
            continue
        p=expected.pop(o.MemberID)
        assert o.Status=='HOLD' and o.Function==p.family and o.Shape.isValid()
        assert o.Label==p.title+'    ['+p.uid+']' and o.Stock==p.part
        assert same(o.Shape,p.shape), (p.uid,bounds(o.Shape),bounds(p.shape))
        native.extend(o.Shape.Solids)
        objects[p.uid]=o
    assert not expected,expected.keys()
    for value in (30,0):
        doc.Review.set('B2',f'{value} mm')
        doc.recompute()
        for p in items:
            name,scale=groups(p)
            parent=objects[p.uid].getParentGeoFeatureGroup()
            assert parent is not None and parent.Label==name
            assert (parent.Placement.Base - V(*scale)*value).Length<1e-6, (name,scale)
    if extra:
        extra(doc,objects)
    compound=Part.makeCompound(native)
    App.closeDocument(doc.Name)
    step=Part.read(str(path.with_suffix('.step')))
    assert step.isValid() and len(step.Solids)==len(native)
    # Hash spatial bins to avoid repeated full-set OCC searches. Compare actual
    # bounds, centre and volume after selecting a candidate, with a full retry
    # at bin boundaries. Remove one match even for repeated identical parts.
    remaining=set(range(len(native)))
    bins=defaultdict(list)
    def bin_id(q):
        return tuple(round(t,2) for t in q.CenterOfMass)
    for i,q in enumerate(native):
        bins[bin_id(q)].append(i)
    for q in step.Solids:
        pool=(i for i in bins[bin_id(q)] if i in remaining)
        i=next((i for i in pool if same(native[i],q)),None)
        if i is None:
            i=next((j for j in remaining if same(native[j],q)),None)
        assert i is not None,(bounds(q),q.Volume)
        remaining.remove(i)
    assert not remaining and abs(compound.Volume-step.Volume)<.02
    return [[len(items),len(native),len(step.Solids),round(compound.Volume,4),round(step.Volume,4),*bounds(step)]]
