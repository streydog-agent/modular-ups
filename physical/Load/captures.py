"""Positive captive shoulders, short-key path and refused false seats."""
from mouth_fit import *
from collar import cradle,U,LATCH_Y,loc,Z0
from transport_fit import rigid
from braces import surface
import keys

def swept_key():
    from math import sqrt
    # Entire rotation of both legs projected as cylinders. Check the
    # short leg against the collar before checking the internal hex.
    key=keys.wrench(1.5)
    tip=V(keys.XK,83.50,keys.ZK+21.50)
    lock=V(PIN_X,PIVOT.y,PIVOT.z)
    f=unlocked()
    f.merge(gate())
    a=1.5/sqrt(3.)
    axis=lock-7.81*Z
    shank=cyl(2*a,axis,-17.50*Z)
    assert not touch(f,shank)
    r=31.50+a
    # Between index start and full travel in threaded guide.
    below=axis.z-21.50-a
    assert below>.50
    swing=cyl(2*r,V(axis.x,axis.y,below),7.90*Z)
    assert not touch(f,swing)
    # Before insertion the path starts at the lower face of the bush.
    minimum=lock.z-8.55-21.5-a
    assert minimum>.50
    key=shift(key,lock-8.55*Z-tip)
    assert not touch(f,key)
    print('Short AF1.5 below during insertion',mm(minimum-.50),
          'during release',mm(below-.50))

def proof():
    # Socket shoulder must clear female ear without coming free of the
    # moving one. Check the actual dead stop under positive overtravel.
    a=cradle(0.,True)
    assert not deep(a)[1]
    assert a.check()==([],[])
    shoulder=a.items['CollarScrew'].shape
    clip=a.items['CollarSleeve'].shape
    assert shoulder.distToShape(clip)[0]<.00001
    assert intersection(shift(shoulder,.15*U),clip)>.02
    assert a.items['CollarFixed'].shape.distToShape(shoulder)[0]>.39
    s=cyl(4.0,loc(10.92,LATCH_Y,Z0),32.*U)
    assert not touch(a,s)
    for packed in (True,False):
        f=PARK_FRAME if packed else PLUG_FRAME
        m=keeper(packed,loose=1.)
        assert not deep(m)[1]
        assert m.check()==([],[])
        b=parkwell() if packed else face(False)
        m.merge(elbow('J9301',INPUT,f))
        for k,x in LOCKS:
            bolt=m.items['KeeperBolt'+k].shape
            clip=m.items['KeeperClip'+k].shape
            assert bolt.distToShape(clip)[0]<.00001
            assert intersection(shift(bolt,-.15*f[3]),clip)>.02
            assert bolt.distToShape(b.items[('Park' if packed else 'Use')+'Insert'+k].shape)[0]>.69
            p=transform_point((x,TIE_Y,PLATE_BOTTOM-WITHDRAW-.02),f)
            shank=cyl(2.4,p,-32.*f[3])
            assert not touch(m,shank)
            if packed:assert not touch(surface(),shank)
        bad=list(m.collisions(b))
        assert not bad,bad
        print('Refused captive overtravel',m.name,'in',b.name)

if __name__=='__main__':
    swept_key()
    proof()
