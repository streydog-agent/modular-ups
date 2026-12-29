"""Confirm support stock, exclusion and flat contacts before bearing setup."""
from bearings import *
from sources import imported,poses
from functools import lru_cache
from tempfile import TemporaryDirectory


def flat(land):
    x,y,z=land.local
    h=land.width/2.
    d=land.depth/2.
    start=z-.10 if land.upper else z
    return block(x-h,y-d,start,x+h,y+d,start+.10)


@lru_cache(None)
def posed(name):
    m=imported(name)
    if name=='Inverter':
        r,=[r for r,p in poses('Packed') if r['Component']==name]
        m=Model(name).merge(m,basis=Frame.pose(r).basis())
    return m


@lru_cache(None)
def delivered(name):
    return name in LOADED and LOADED[name](posed(name))


LOADED={
    'LoadOEM':lambda m: bounds(m.items['ShoeBar1'].shape)[5]>86.4,
    'LoadBranch':lambda m: m.items['QLid'].shape.distToShape(
        Part.Vertex(V(-371.5,90.,86.40)))[0]>1.,
    'LoadAdapter':lambda m: any(bounds(p.shape)[5]>=86.45 for p in m.items.values())}


def future(land):
    """Active owner metal, or its exact provisional contact stock."""
    if land.owner=='LoadAdapter':
        if delivered(land.owner):
            return posed(land.owner).shape
        if land.upper or int(land.name[-1]) in OUTER:
            return head(land)
        return None
    s=posed(land.owner).items[land.part].shape
    if not delivered(land.owner):
        if land.owner=='LoadOEM' and land.upper:
            return yoke(int(land.name[-1]))
        if land.owner=='LoadBranch' and land.pin:
            return bore(s,recess(land))
    if land.owner=='LoadBranch' and land.pin:
        return posed(land.owner).shape
    return s


def tests():
    with TemporaryDirectory() as d:
        target=Path(d)
        table(target)
        for k in ['Supports.csv','Lands.csv']:
            assert (target/k).read_bytes()==(HERE/k).read_bytes(),k
    proof()
    for item in lands():
        s=future(item)
        if s is None:
            print(item.name,'reserved only')
            continue
        witness=flat(item)
        if item.pin:
            witness=bore(witness,recess(item))
            if item.owner!='LoadBranch' or delivered(item.owner):
                assert intersection(recess(item),s)<.0001,item
        contact=s.common(witness).Volume*10.
        assert abs(contact-10.*witness.Volume)<.001,(item,contact)
        print(item.name,'available',round(contact,3),'mm²',flush=True)
        if item.owner=='Station':
            continue
        if item.upper:
            assert item.z<=RESERVE[5]
        else:
            assert item.z==.50


def clearance(ref,shape,context,skip=(),margin=5.):
    b=shape.BoundBox
    b.enlarge(margin)
    nearest=(margin,'outside search')
    for kind in context:
        # Keep deployed wires registered to the OEM end only for this shape.
        m=posed(kind)
        for k,p in m.items.items():
            if k in skip or not b.intersect(p.shape.BoundBox):
                continue
            if intersection(shape,p.shape)>1.e-5:
                raise AssertionError((ref,kind,k))
            nearest=min(nearest,(shape.distToShape(p.shape)[0],kind+'_'+k))
    return round(nearest[0],5),nearest[1]


def legs():
    contexts=('LoadBranch','LoadOEM','LoadAdapter','Inverter','LoadStored',
              'INV','INVguard','INVlock','INVrear','LoadParking')
    for item in lands():
        if item.owner=='Station' or not item.upper:
            continue
        if delivered(item.owner):
            continue
        if item.owner=='LoadOEM':
            support=yoke(int(item.name[-1]))
            support.check(True)
            print(item.name,'OEM',clearance(item.name,support,('LoadOEM',),
                  (item.part,'ShoeScrew'+item.name[-1])))
            print(item.name,'Upright',clearance(item.name,support,contexts,(item.part,)))
            print(item.name,'Cord',clearance(item.name,support,('LoadStored',),margin=25.))
            print(item.name,'Deployed',clearance(item.name,shift(support,-196.*X),('LoadExpanded',)))
        elif item.pin or item.owner=='LoadAdapter':
            support=head(item)
            support.check(True)
            print(item.name,'head',clearance(item.name,support,contexts,('QLid',)),flush=True)


if __name__=='__main__':
    tests()
    legs()
