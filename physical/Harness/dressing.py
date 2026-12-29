"""Cold fixture access and installed terminal seats. Dimensions in Station mm.

A tool travels along its own axis. Union of the concentric stages therefore
covers every approach position until the distal end is in free space.
"""
import sys
from collections import defaultdict, Counter
from math import radians, sin, cos
import numpy as np

import boards
from solid import Part, V, X, Y, Z, bounds, block, cyl, orient
from terminals import ST, HERE, PADS, read
from fixtures import station
from kitstep import loaded
from pieces import prepare, bare_end
from shop import index, record


def cuts(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return False
    return abs(a.common(b).Volume) > .00001


def step(board):
    return dict(boards.native_groups(boards.native(board), board))


def xyz(a, n=6):
    return [round(v, n) if abs(v)>1.e-7 else 0. for v in a]


def pad_rows(items, plans, ids, model, native):
    """Gauge the entire wet footprint against the actual imported copper solid."""
    rows = []
    references = {r['Loom']: r['Target'] for r in read(HERE/'Static.csv')
                  if r['Owner']=='Native' and '_Join' in r['Loom'] and
                  abs(float(r['SurfaceGap_mm'])-.045)<.000001}
    assert len(references) == len(PADS)
    for key, p in sorted(items.items()):
        for end, suffix in ((p.a, 'A'), (p.b, 'B')):
            if end.pin not in PADS:
                continue
            join = key+'_Join'+suffix
            wet = model[join]
            f = bare_end(p, end, plans).elements[0]
            board = end.pin.split('.')[0]
            z = boards.DEFAULT[board][0]
            face, = [q for q in wet.Faces if abs(q.CenterOfMass.z-z) < .000001]
            land = native[references[join]]
            gap = wet.distToShape(land)[0]
            assert abs(gap-.045) < .000001, join
            # A 10 µm thick slice just below the copper surface must be solid.
            slab = face.copy()
            slab.translate(-(gap+.001)*Z)
            plug = slab.extrude(-.010*Z)
            area = abs(plug.common(land).Volume)*100.
            assert abs(area-face.Area)<.00001, (end.pin, face.Area, area)
            x0, y0, _, x1, y1, _ = bounds(face)
            assert abs((x1-x0)*(y1-y0)-area)<.00001
            top = f.p[2] + p.stock.metal*.5
            assert abs(top-p.stock.metal-z-.08)<.00001
            tip = V((x0+x1)/2., (y0+y1)/2., top)
            assert abs(model[key+'_Metal'+suffix].distToShape(Part.Vertex(tip))[0])<1.e-6
            rows.append([ids[key], key, end.pin, references[join], *xyz((x0,y0,x1,y1)), z,
                         round(gap, 6), round(gap+.08, 6), round(area, 6), round(gap*area, 6),
                         *xyz(tip), 'HOLD'])
    assert len(rows) == len(PADS)
    return rows


class Screen:
    """Cull with a swept axis against boxes inflated in all three directions."""
    def __init__(self, bodies, ranges=None):
        self.parts = dict(bodies)
        self.names = list(self.parts)
        boxes = np.array([ranges[k] if ranges and k in ranges else bounds(v) for k,v in self.parts.items()])
        self.lo, self.hi = boxes[:, :3], boxes[:, 3:]

    def near(self, a, b, diameter):
        a, b = np.array(list(a)), np.array(list(b))
        n = b - a
        q = abs(n) < 1.e-12
        v = np.where(q, 1., n)
        low = (self.lo - a - diameter/2.-2.e-4)/v
        high = (self.hi - a + diameter/2.+2.e-4)/v
        mask = np.all((~q) | ((low <= 0.) & (high >= 0.)), axis=1)
        left = np.where(q, 0., np.minimum(low, high)).max(axis=1)
        right = np.where(q, 1., np.maximum(low, high)).min(axis=1)
        for i in np.flatnonzero(mask & (np.maximum(left,0.) <= np.minimum(right,1.))):
            yield self.names[i]

    def strike(self, stages, skip=()):
        for sh, a, b, d in stages:
            for ref in self.near(a, b, d):
                if ref not in skip and cuts(sh, self.parts[ref]):
                    return ref
        return ''


def path(tip, axis, sections):
    """Round shoulder and shank envelope. D increases toward the handle."""
    t0 = 0.
    for dia, t1 in sections:
        a, b = tip+axis*t0, tip+axis*t1
        yield cyl(dia, a, (t1-t0)*axis), a, b, dia
        t0 = t1


def drive(loom, plant, elements):
    """All four block screws with their installed wires, before dressing other modules."""
    meta = {r['Instance']: r for r in read(ST/'Exchange'/'StationParts.csv') if r['Assembly']=='Station'}
    screws = {k:v for k,v in plant.items() if meta[k]['Group']=='STOP'}
    stops = [k for k,p in elements.items() if p.a.method=='STOP']
    assert len(stops)==4
    stock = {k:v for k,v in loom.items() if k.startswith(tuple(m+'_' for m in stops))}
    boxes = {r['Instance']: [float(r[c+i+'_mm']) for i in '01' for c in 'XYZ']
             for r in [*meta.values(),*read(HERE/'Exchange'/'Parts.csv')]}
    # Feed from both outside faces before bending any of the four legs.
    straight = {}
    for k in stops:
        piece = elements[k]
        p,u = V(piece.a.p.tolist()),V(piece.a.t.tolist())
        straight[k+'_Straight'] = cyl(piece.stock.od,p,float(piece.cut-piece.a.strip+6.)*u)
        straight[k+'_Strip'] = loom[k+'_MetalA']
    bench = Screen(screws | straight,boxes)
    formed = Screen(screws | stock,boxes)
    wire = Screen(loom,boxes)
    complete = Screen(plant | loom,boxes)
    failed = []
    for row in read(ST/'Stop.csv'):
        ref = row['Ref']
        pin = 'Screw'+ref
        q = V([float(row['Screw'+k]) for k in 'XYZ'])
        u = V([float(row['Tool'+k]) for k in 'XYZ']).normalize()
        start = q + .50*u
        blade = orient(block(-1.925,-.375,0.,1.925,.375,.60),start,X,u.cross(X),u)
        stages = list(path(q+u*1.10, u, ((4.0,48.),(20.,120.))))
        # Check entry into the aligned slot as well as a round driving clearance.
        assert not cuts(blade, screws[pin])
        larger = list(path(q+u*1.10, u, ((4.20,48.),(20.,120.))))
        if ref=='S9400.11':
            assert bench.strike(larger)=='S9400NC1'
        strike = bench.strike([(blade,start,start+.60*u,4.)]+stages)
        assert not strike,(ref,strike)
        if ref=='S9400.12':
            assert formed.strike(stages)=='INPUT_LOSS_Jacket'
        reject = complete.strike(stages)
        if reject:
            failed.append(ref)
        yield [ref,'STOP subassembly',*xyz(start),*xyz(u),4.0,48.,20.,120.,0,reject,'HOLD']
    assert failed, 'Full assembly tool blockage control lost'
    for r in read(ST/'Approaches.csv'):
        q = V([float(r[c]) for c in 'xyz'])
        u = {'-X': -X, '+X': X, '-Z': -Z}[r['Axis']]
        d, t = float(r['ApproachOD_mm']), float(r['Height_mm'])
        stages = list(path(q,u,((d,t),(10.,t+55.))))
        assert not complete.strike(stages,[r['At']]), r['At']
        # Check the entire moving shank against the loom, beyond the outside face.
        inside = cyl(2.,q,-float(r['Long_mm'])*u)
        assert not wire.strike([(inside,q,q-float(r["Long_mm"])*u,2.)])
        yield [r['At'],'After insertion',*xyz(q),*xyz(u),d,t,10.,t+55.,0,'','HOLD']


def directions():
    yield Z
    for elevation in (75., 60., 45., 30.):
        for azimuth in (0., 180., 90., 270., 45., 135., 225., 315.):
            a, b = radians(elevation), radians(azimuth)
            yield V(cos(a)*cos(b), cos(a)*sin(b), sin(a))


def test_iron(tip, u, g, screen, skip):
    # Gauge to the crown of the conductor. A hemispherical nose has just
    # one tangent point. Process heat, real tip geometry and dwell are open.
    head, shaft, heat = (1.5, 3., 6.5) if g <= 14 else (
        (1., 2.2, 5.5) if g <= 20 else (.55, 1.40, 4.5))
    nose = tip+Z*(head/2.)
    levels = ((head, 3.), (shaft, 10.), (heat, 70.), (18., 420.))
    stages = [(Part.makeSphere(head*.5,nose),nose,nose,head),*path(nose,u,levels)]
    assert nose.z+420.*u.z-9. > 200.
    return screen.strike(stages,skip), (head, shaft, heat)


def access(loom, parked, landings, items):
    # On Power, park the upper ends before dropping Control. On Control,
    # test against both placed boards with the WET and switch
    # tails already dressed. Fit the upper supports and closure hardware later.
    boxes = {r['Instance']: [float(r[c+i+'_mm']) for i in '01' for c in 'XYZ']
             for r in read(HERE/'Exchange'/'Parts.csv')}
    parts = {k:v.shape for k,v in boards.board_budget('Power').items.items()}
    ctrl = [k+'_' for k,p in items.items() if any(e.pin.startswith('Control.') for e in (p.a,p.b))]
    for owner in ('Power','Control'):
        if owner == 'Power':
            case = parts | parked
        else:
            parts.update({k:v.shape for k,v in boards.board_budget('Control').items.items()})
            remain = {k:v for k,v in parked.items() if not k.startswith(tuple(ctrl))}
            active = {k:v for k,v in loom.items() if k.startswith(tuple(ctrl))}
            case = parts | remain | active
        print(owner, 'tool-path test',len(case),flush=True)
        screen = Screen(case,boxes)
        todo = [r for r in landings if r[2].startswith(owner+'.')]
        fixed = set()
        history = defaultdict(dict)
        failed = {}
        order = []
        approaches = list(directions())
        removed = set()
        if owner == 'Control':
            fixed = {r[1] for r in todo if r[1].startswith('B') and r[1][1:].isdigit()}
            assert len(fixed) == 31
            def tail(k):
                return {j for j in active if j.startswith(k+'_')}
        # Work backwards. A successfully approached loose field wire may be
        # made last. Repeat to a fixed point before allowing steeper tilts.
        limit = 1
        while todo:
            count = len(todo)
            for row in list(todo):
                mark,k,terminal = row[:3]
                if k in fixed and any(q[1] not in fixed for q in todo):
                    continue
                tip = V(row[-4:-1])
                attempts = history[k]
                for j,u in enumerate(approaches[:limit]):
                    if attempts.get(j) and attempts[j] not in removed:
                        continue
                    hit, gauge = test_iron(tip,u,items[k].stock.awg,screen,removed)
                    if hit:
                        attempts[j] = hit
                        if not j:
                            failed.setdefault(k,hit)
                        continue
                    order.append([mark,k,terminal,*xyz(tip),*xyz(u),*gauge,j,failed.get(k,''),0,'HOLD'])
                    todo.remove(row)
                    if owner=='Control' and k not in fixed:
                        removed.update(tail(k))
                    break
            print(owner, 'remaining',len(todo),'directions',limit,flush=True)
            if len(todo)==count:
                if limit==len(approaches):
                    for r in todo:
                        if r[1] not in fixed:
                            print('Blocked',r[1],Counter(history[r[1]].values()),flush=True)
                    raise ValueError('No order for solder crown tools')
                limit=min(limit+8,len(approaches))
        if owner=='Control':
            assert 'EXT_OK' in failed
        for i,row in enumerate(reversed(order),1):
            yield [i,*row]



def replay_irons(placed, native, items):
    # Independent of the courtyard screen. Use the unrounded axes to put
    # each successful probe back over the actual exported component solids.
    moves = list(directions())
    for board in ('Power','Control'):
        obstacles = {k:v for k,v in native.items() if k.startswith('Power/') or board=='Control'}
        screen = Screen(obstacles)
        n = 0
        for row in placed:
            seq,mark,key,pin = row[:4]
            if not pin.startswith(board+'.'):
                continue
            assert seq==n+1
            u=moves[row[13]]
            tip=V(row[4:7])
            assert xyz(u)==row[7:10]
            hit,gauge=test_iron(tip,u,items[key].stock.awg,screen,())
            assert not hit,(pin,hit)
            assert list(gauge)==row[10:13]
            n+=1
        print(board,'native approach crowns',n,flush=True)
        assert n==sum(p.startswith(board+'.') for p in PADS)


def changeover(rows):
    """Delay TX_Y until S8T, S7T and S4T are made and H122 is down."""
    assert len(rows)==118
    i=47+44
    assert [r[2] for r in rows[i:i+4]]==['TX_Y','S8T','S7T','S4T']
    group=rows[i:i+4]
    rows[i:i+4]=[[n,*r[1:]] for n,r in enumerate(group[1:]+group[:1],45)]
    return rows


def stage(loom,parked,items,rows):
    """Check the additional wire states and driver paths introduced by changeover."""
    power_rows=[r for r in rows if r[3].startswith('Power.')]
    rows=[r for r in rows if r[3].startswith('Control.')]
    assert [int(r[0]) for r in rows]==list(range(1,72))
    assert [r[2] for r in rows[44:48]]==['S8T','S7T','S4T','TX_Y']
    outer={k:v for k,v in parked.items() if k.endswith('_Upright')
           and k[:-8] not in {r[2] for r in rows}}
    assert len(outer)==8
    def hits(a,b):
        for k,u in a.items():
            for j,v in b.items():
                if cuts(u,v):
                    yield (k,j)
    early={k:v for k,v in loom.items() if k in
           ('PostBarrier','PostBond','FeedBottom','FeedTop','SaddleBed') or k.endswith('_Foot')}
    assert len(early)==17 and not list(hits(early,parked))
    pin='W9603_Upright'
    active={k:v for k,v in loom.items() if k.startswith(tuple(r[2]+'_' for r in rows))}
    bad=sorted(hits(outer,active))
    assert bad==[(pin,'TX_Y_Jacket'),(pin,'TX_Z_Jacket')],bad
    for a,b in bad:
        print('Late H122',b,round(abs(outer[a].common(active[b]).Volume),5),'mm3',flush=True)
    # W9603 reaches its installed position between steps 47 and 48.
    # The preceding seven extended wires remain up through the last step.
    final={k:v for k,v in loom.items() if k.startswith('W9603_')}
    del outer[pin]
    assert not list(hits(final,outer))
    s=Screen(final)
    moves=list(directions())
    def probe(r,screen):
        return test_iron(V([float(v) for v in r[4:7]]),moves[int(r[13])],
                         items[r[2]].stock.awg,screen,())[0]
    battery=Screen({k:v for k,v in early.items() if not k.endswith('_Foot')})
    boots=Screen(early)
    assert len(power_rows)==47 and not any(probe(r,battery) for r in power_rows)
    assert not any(probe(r,boots) for r in rows)
    assert probe(rows[44],s) and probe(rows[46],s)
    for r in rows[47:]:
        assert not probe(r,s),r[2]
    additions={k:v for k,v in loom.items() if k.startswith(('S8T_','S7T_','S4T_'))}
    assert not probe(rows[47],Screen(additions))
    print('H122 changeover after Control step 47. Additional static and iron checks passed.',flush=True)


def check(loom, plant, native, save=False):
    plans, items, _ = prepare()
    ids = index(items)
    record('Drivers', 'At Stage X Y Z DX DY DZ Shaft_D Shaft_L Body_D End_mm Clashes '
           'InstalledConflict State', drive(loom,plant,items), save)
    landings = pad_rows(items, plans, ids, loom, native)
    record('Landings', 'ID Piece Terminal Native X0 Y0 X1 Y1 Zdatum Gap_mm SolderDepth_mm '
           'Area_mm2 FillExtra_uL TipX TipY TipZ State', landings, save)


    from parking import power, placement
    parked,arms=power(items,loom)
    record('Parking','Piece End X0 Y0 Z0 UprightX UprightY UprightZ TailX TailY TailZ '
           'Developed_mm Trim_mm Masks Clashes State',placement(parked,arms,loom),save)
    placed=changeover(list(access(loom,parked,landings,items)))
    stage(loom,parked,items,placed)
    replay_irons(placed,native,items)
    record('Irons','Step ID Piece Pin X Y Z DX DY DZ Nose_D Shank_D Barrel_D DirectionIndex '
           'VerticalConflict Clashes State',placed,save)


if __name__=='__main__':
    if sys.argv[1:]==['--stage']:
        from parking import power
        loom=loaded()
        _,items,_=prepare()
        parked,_=power(items,loom)
        stage(loom,parked,items,[list(r.values()) for r in read(HERE/'Irons.csv')])
    else:
        assert sys.argv[1:] in ([], ['--write'])
        check(loaded(),station(),step('Power')|step('Control'),bool(sys.argv[1:]))
