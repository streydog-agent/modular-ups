"""Station loom detail parts in local mill coordinates, checked against every installed instance.

The modelled closed surfaces on three split parts each contain two flush
adhesive lands. The separate dry-state profiles preserve the exact finished
envelopes while giving the adhesive a measured thickness and exposed edge.
"""
from dataclasses import dataclass
from math import pi
import sys
from shop import PARTS, record
from terminals import HERE, WIRE, read


@dataclass(frozen=True)
class Op:
    kind: str
    a: tuple
    b: tuple
    diameter: float = 0.


def box(kind,x,y,z,a,b,c):
    return Op(kind,(x,y,z),(a,b,c))


def bore(x,y,z,a,b,c,d):
    return Op('Bore',(x,y,z),(a,b,c),d)


def blank(a,b,c):
    return box('Stock',0.,0.,0.,a,b,c)


def parts():
    od = WIRE[10].od
    yield 'H-WET',[blank(.60,8.,11.)]
    yield 'H-TEE',[blank(6.95,3.90,4.10),
            bore(0.,1.95,3.90,6.95,1.95,3.90,2.94),
            bore(0.,1.95,.20,6.95,1.95,.20,2.)]
    test=[box('Stock',1.5,0.,0.,26.5,.54,4.24)]
    for x in (1.5,26.5):
        test += [Op('Boss',(x,0.,2.12),(x,4.65,2.12),3.),
                 bore(x,0.,2.12,x,4.65,2.12,2.04),
                 bore(x,0.,2.12,x,.40,2.12,2.60)]
    yield 'H-TEST',test
    yield 'H-REAR',[box('Stock',0.,0.,3.75,7.60,38.55,5.90),
              *[box('Rib',0.,y,z,7.6,b,3.75) for y,b,z in (
                 (0.,2.55,.45),(3.90,9.10,0.),(18.90,19.65,0.),(30.95,38.15,.30))]]
    yield 'H-SIDE',[blank(3.30,3.90,16.60)]
    yield 'H-WET-BRIDGE',[blank(5.70,11.70,1.10),box('Cut',0.,8.80,0.,2.20,11.70,1.10)]
    yield 'H-POST',[blank(4.50,6.80,.40)]
    for side,z,h in (('TOP',0.,2.46), ('BOTTOM',2.19,2.19)):
        ops=[blank(10.05,8.,h)]
        ops += [bore(x,0.,z,x,8.,z,od) for x in (2.45,6.80)]
        if side=='TOP':
            ops += [box('Rebate',0.,0.,0.,.55,8.,.10),box('Rebate',9.0,0.,0.,10.05,8.,.10)]
        yield 'H-FEED-'+side,ops
    yield 'H-AIR-WEB',[blank(.70,7.55,9.65)]
    for side in ('LEFT','RIGHT'):
        yield 'H-AIR-'+side,[blank(2.27,7.55,9.65),
                box('Cut',0.,.45,.50,1.79,7.,9.65),
                box('Cut',0.,0.,.35,1.47,.50,1.55),
                bore(.92,6.55,7.85,.92,6.55,9.65,1.40),
                box('Rebate',0.,0.,1.80,.10,.35,9.65),
                box('Rebate',0.,.65,0.,.10,7.55,.35)]


def instances():
    for row in read(PARTS):
        if row['Family'] not in ('Support','Shield','Copper'):
            continue
        v = tuple(float(row[c+'0_mm']) for c in 'XYZ')
        span = tuple(round(float(row[c+'1_mm'])-x,4) for x,c in zip(v,'XYZ'))
        sign = -1 if row['Part']=='H-AIR-LEFT' else 1
        if sign<0:
            v=(float(row['X1_mm']),v[1],v[2])
        yield row, v, sign, span


def fill(o):
    return round((o.b[0]-o.a[0])*(o.b[1]-o.a[1])*(o.b[2]-o.a[2]),6)


def details():
    catalogue = dict(parts())
    for r, pt, sign, dims in instances():
        key = r['Part']
        qty = 3*(2 if key=='H-TEE' else 1)
        volume=float(r['Volume_mm3'])
        adhesive=sum(fill(o) for o in catalogue[key] if o.kind=='Rebate')
        yield [key,r['Instance'],qty,r['Material'],*pt,'+X' if sign==1 else '-X',
               *dims,round(volume-adhesive,6),round(adhesive,6),volume,'HOLD']


def features():
    for k,operations in parts():
        for n,o in enumerate(operations,1):
            yield [k,n,o.kind,*o.a,*o.b,o.diameter or '',
                   fill(o) if o.kind=='Rebate' else '','HOLD']


def geometry(target):
    from solid import V, block, cyl, bounds
    catalogue = dict(parts())
    for r,point,sign,size in instances():
        key=r['Instance']
        def xyz(p):
            return V(point[0]+p[0]*sign,point[1]+p[1],point[2]+p[2])
        solid=None
        beds=[]
        for f in catalogue[r['Part']]:
            a,b=xyz(f.a),xyz(f.b)
            shape=cyl(f.diameter,a,b-a) if f.diameter else block(*a,*b)
            if f.kind=='Stock':
                assert solid is None
                solid=shape
            elif f.kind in ('Rib','Boss'):
                solid=solid.fuse(shape).removeSplitter()
            else:
                if f.kind=='Rebate':
                    assert abs(solid.common(shape).Volume-fill(f)) < .00001
                    beds.append(shape)
                solid=solid.cut(shape).removeSplitter()
        assert len(solid.Solids)==1
        solid.check(True)
        closed=solid
        for bed in beds:
            assert abs(solid.common(bed).Volume)<.00001
            closed=closed.fuse(bed).removeSplitter()
        witness=target[key]
        assert abs(closed.cut(witness).Volume)<.00001,key
        assert abs(witness.cut(closed).Volume)<.00001,key
        assert max(abs(a-b) for a,b in zip(bounds(closed),bounds(witness)))<.00001
        yield key,solid,beds


def match(model):
    values=list(geometry(model))
    assert len(values)==13 and sum(len(b) for k,q,b in values)==6
    print('13 dry part profiles and 6 bond rebates recover exact installed shape.')
    return values


def tables(write):
    assert len(dict(parts()))==12
    record('Details', 'Part Instance KitPerPart Material X0 Y0 Z0 LocalX U V W '
           'Dry_mm3 Fill_uL Closed_mm3 State',details(),write)
    record('Features', 'Part Seq Op U0 V0 W0 U1 V1 W1 D_mm Fill_uL State',features(),write)


if __name__=='__main__':
    assert sys.argv[1:] in ([], ['--write'])
    from kitstep import loaded
    tables(bool(sys.argv[1:]))
    match(loaded())
