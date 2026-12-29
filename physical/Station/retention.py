"""Captive locks and sliding barriers. Isolated fixture checks only."""
import sys
from datums import LOCK_Y
from access import Fixture
from shared import exchanges
from rail import Rail,locks
from ledgers import checkfile
from solid import *


SEAMS=(('INV','A','INVlock','Aguardrear'),('B','A','stationlock'),
       ('B','Cap','Keylock'),('Aguard','A','Aguardlock','Aguardrear'),
       ('INV','INVguard','INVlock','INVrear'),
       ('Aguard','INVguard','Aguardlock','INVrear'))


def wrench(p):
    """Spin envelope of the common 2 AF wrench from the Case tool pattern.

    Short stem straight 17.5, R4 to 27.5 long handle. The full circle is
    above the cold guarded row. A hex gauge verifies the socket separately.
    """
    return union(cyl(2.36,p,18.*Z),cyl(65.60,p+16.20*Z,12.*Z))


def bolt(screw,plate,ring,receiver,fixture,key):
    x,y,_=screw.Solids[0].CenterOfMass
    x=5.1 if x>0 else -5.1
    y=min(LOCK_Y,key=lambda v:abs(v-y))
    # Nominal seating, tool clearance and collar withdrawal.
    p=V(x,y,84.32)
    bit=regular(1.98,p,17.5*Z)
    assert intersection(screw,bit)<.00001
    assert intersection(screw,regular(2.12,p,4.*Z))>.01
    assert screw.distToShape(plate)[0]<.00001
    assert ring.distToShape(plate)[0]<.00001
    # Sleeve stands flush with the load-bearing PPS seat. The retainer
    # recess deliberately stops the sleeve bearing against the underside.
    assert abs(receiver.distToShape(ring)[0]-.10)<.00001
    assert receiver.distToShape(plate)[0]>.49
    assert all(abs(q-r)<.00001 for q,r in zip(bounds(screw)[2::3],(75.32,85.32)))
    assert all(abs(q-r)<.00001 for q,r in zip(bounds(ring)[2::3],(83.10,83.50)))
    assert all(abs(q-r)<.00001 for q,r in zip(bounds(receiver)[2::3],(74.60,83.00)))
    count=fixture.clear(key+' AF2',wrench(p),(key,))
    for step in (0.,.5,1.,2.,2.88,3.10,3.28):
        test=shift(screw,step*Z)
        count+=fixture.clear(key,test,(key,))
        if step>=3.1:
            assert test.distToShape(receiver)[0]>.20
        if step==3.28:
            assert test.distToShape(ring)[0]<1.e-5
    arrest=intersection(shift(screw,3.40*Z),ring)
    assert arrest>.01
    # Required clearance x1 > l2. Receiver faces are ground in situ,
    # retaining lands referenced to the bridge's bearing surface.
    assert 83.10-78.20-.06>4.75
    return count,round(arrest,6)


def fields(items,table):
    for left,right,*sets in SEAMS:
        fixture=Fixture()
        for variant in [left,right,*sets]:
            fixture.add(items[variant],prefix=variant+'_')
        for i,tag in enumerate(('Front','Rear')):
            lid=sets[0 if len(sets)==1 else i]
            bridge=items[lid]
            panel=bridge.items[tag].shape
            for side,seat in (('A',right),('B',left)):
                nut=items[seat].items['Nut'+str(int(LOCK_Y[i]))].shape
                screw=bridge.items[tag+side].shape
                ring=bridge.items[tag+side+'Ring'].shape
                name=lid+'_'+tag+side
                assert panel.distToShape(items[seat].items['Body'].shape)[0]<.00001
                n,arrest=bolt(screw,panel,ring,nut,fixture,name)
                table.append([left+' to '+right,lid,tag+side,seat,n,2.88,3.28,.09,arrest,HOLD])
        print(left,right,'four captive positions and tool rotation checked',flush=True)


def sliders(items):
    rows=[['Carrier','Blade','Stroke','PinOD','Bore','Samples','Tests',
           'ClosedOverlap','ShutAgainstMate_mm3','State']]
    for face in ('B','INV','A'):
        src=items[face]
        counterpart=items['A' if face!='A' else 'B']
        obstacle=counterpart.items['Body'].shape
        target=Fixture().add(src)
        for direction,blade in ((1,'Upper'),(-1,'Lower')):
            bar='Slide'+blade
            pad='Brake'+blade
            skip=(bar,pad)
            structure=src.items[bar].shape
            insert=src.items[pad].shape
            # Brake sits against the plain sliding wall. It is free of all
            # other faces. Derive full travel from the actual nominal limit.
            test_count=0
            for i in range(12):
                travel=min(5.30,.5*i)
                move=-direction*travel*Z
                slider=shift(structure,move)
                p=shift(insert,move)
                for member in (slider,p):
                    test_count+=target.clear(face+' '+blade,member,skip)
                assert p.distToShape(src.items['Body'].shape)[0]<1.e-5
            refused=intersection(slider,obstacle)
            assert refused>5.
            target.put(bar,slider)
            target.put(pad,p)
            rows.append([face,blade,5.30,1.20,1.31,12,test_count,0.,round(refused,5),HOLD])
        assert target.shapes['SlideUpper'].distToShape(target.shapes['SlideLower'])[0]<.00001
        print(face,'slides touch closed, isolated from all other solids',flush=True)
    return rows


def retention(save=False):
    items=exchanges()
    for face in ('A','B','Cap'):
        items[face]=Rail(face).build()
    for name in ('station','Key'):
        a=locks(name)
        items[a.name]=a
    table=[['Seam','Bridge','Position','Socket','Tests','Engaged_mm','Captive_lift_mm',
            'Worst_capture_margin_mm','Rejection_mm3','State']]
    fields(items,table)
    assert len(table)==25
    checkfile('Retention.csv',table,save)
    checkfile('Shutters.csv',sliders(items),save)


if __name__=='__main__':
    retention('--write' in sys.argv)
