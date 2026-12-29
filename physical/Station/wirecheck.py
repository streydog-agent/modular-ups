"""Verify the passive harness, keyed boot and registered routing volumes."""
from datums import read,INTERCONNECT
from boards import installed
from boot import moving,fixed,deploy,breakout,feeds,C,S,Bend
from key import cap
from ledgers import tables
from rail import Rail,locks
from role import watchers
from joinery import clear
from solid import *


def verify_key():
    k=cap()
    r=Model('Station roles')
    watchers(r)
    b=Rail('B').build()
    latch=locks('Key')
    assert k.check()==([],[])
    assert r.check()==([],[])
    clear(k,b)
    clear(k,latch)
    station=Model('Seated')
    station.merge(k,v=126*X)
    clear(r,station)
    for i,ref in enumerate(('S9671','S9673')):
        tip=station.items['Cam'+str(i+1)+'Tip'].shape
        button=r.items[ref+'_act'].shape
        for left,right in ((tip,r.items[ref+'Stop'].shape),
                           (button,r.items[ref+'Grade'].shape)):
            assert abs(left.distToShape(right)[0])<1.e-5
    # The resistor terminations are contained by the separate metal spine.
    assert all(p.shape.isValid() for p in k.items.values())
    print('Four leads, four crimps, two independent role plungers. HOLD',flush=True)


def verify_boot():
    jaw=moving()
    boot=fixed()
    a=Rail('A').build()
    a.merge(locks(),prefix='Test')
    assert jaw.check()==([],[])
    assert boot.check()==([],[])
    clear(boot,jaw)
    fanout,_=breakout()
    assert fanout.check()==([],[])
    clear(fanout,jaw)
    for d in (0.,5.,9.,11.30,12.,13.):
        test=Model('Withdrawn')
        deploy(test,jaw,d)
        clear(test,a)
    room=Model('Deployed')
    for part in (jaw,boot):
        deploy(room,part)
    f,_=feeds()
    assert f.check()==([],[])
    clear(f,room)
    room.merge(f)
    assert not installed(room)
    print('Mated contacts and grip, disconnected clearances. HOLD',flush=True)


if __name__=='__main__':
    tables()
    verify_key()
    verify_boot()
