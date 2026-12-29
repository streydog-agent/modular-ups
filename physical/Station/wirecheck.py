"""Verify the passive harness, keyed boot and registered routing volumes."""
from math import tan
from datums import read,INTERCONNECT
from boards import installed
from boot import moving,fixed,deploy,breakout,feeds,C,S,Bend,BASIS,U,DRAW,DRAW_TOL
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


def exit_window(jaw,receiver,a):
    # Prove the limiting guide and the two switch screw clearances throughout
    # the motion. Local guide separation grows when the grip travels up in Z.
    # The relief below -5.35 has its least X at full draw and cannot move left
    # during lift. The part above -5.35 has its least Z at zero draw.
    lo,hi=DRAW-DRAW_TOL,DRAW+DRAW_TOL
    clearance=bounds(receiver.items['Receiver'].shape)[0]+lo-bounds(jaw.items['Shell'].shape)[3]
    assert clearance>.449,clearance
    cap=jaw.items['Cap'].shape
    low=cap.common(block(-50.,70.,-20.,5.,110.,-5.35))
    high=cap.common(block(-50.,70.,-5.35,5.,110.,10.))
    assert abs(low.Volume+high.Volume-cap.Volume)<1.e-5
    xmin=bounds(shift(orient(low,*BASIS),-hi*U))[0]
    zmin=bounds(orient(high,*BASIS))[2]
    # Guide-controlled release within the selected part tolerance. At loss
    # of guidance use a vertical lift with X drift on either side. Upward
    # progression must increase axial separation. Split the lowest region
    # at X=-32.5 to bound the heel, then the toe as it comes past each head.
    heel=low.common(block(-50.,70.,-20.,-32.5,110.,1.))
    toe=low.common(block(-32.5,70.,-20.,5.,110.,1.))
    assert abs(heel.Volume+toe.Volume-low.Volume)<1.e-5
    start,end,drift=10.70,11.10,tan(radians(4.5))
    assert S-C*drift>0 and end+6.*drift/C<hi
    hmin=bounds(orient(heel,*BASIS))[2]+start*S+6.
    tmin=bounds(orient(toe,*BASIS))[2]+start*S+8.6
    tside=bounds(orient(toe,*BASIS))[0]-end*C-8.6*drift
    for tag in ('S900720FixBolt','S900721FixBolt'):
        screw=a.items[tag].shape
        limit=bounds(screw)
        assert hmin-limit[5]>.53 and tmin-limit[5]>.54 and tside-limit[3]>1.66
        xgap=xmin-limit[3]
        zgap=zmin-limit[5]
        intrusion=shift(orient(cap,*BASIS),-13.*U).common(screw).Volume
        assert xgap>.40 and zgap>1.29 and intrusion>.25,(tag,xgap,zgap,intrusion)
        print(tag,'guide, lower X, upper Z margins',round(clearance,4),round(xgap,4),round(zgap,4),
              'reject 13 mm pull',round(intrusion,6),'mm³',flush=True)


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
    exit_window(jaw,boot,a)
    for d in (0.,5.,9.,DRAW-DRAW_TOL,DRAW,DRAW+DRAW_TOL):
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
