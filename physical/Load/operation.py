"""Engagement and access probes for a dry, isolated load assembly."""
from inspection import touch
from protect import *
from appliance_base import bed
from control import variable
from dock import populated,STOP
from fit import swept_control
import earth

def rocker():
    shelf=bed().merge(shields()).merge(oem()).merge(variable(0.)).merge(earth.earth())
    a=door()
    assert not list(a.collisions(shelf))
    # Reversed slope is the ON gauge. Refuse closing the protective door
    # over the protruding lower end. Final factory throw must be measured.
    high=shelf.items['NTS_Off'].shape.copy()
    high.rotate(SWITCH,X,180.)
    reject=intersection(a.shape,high)
    assert reject>10.
    ahead=door(SWING)
    hard=shelf.items['SwitchWall'].shape
    assert a.shape.distToShape(hard)[0]<.00001
    assert intersection(door(-1.).shape,hard)>.01
    print('ON false seat',mm(reject),'mm³, reverse stop positive')
    for angle in range(0,109,4):
        p=door(float(angle))
        bad=list(p.collisions(shelf))
        assert not bad,(angle,bad)
    # Both halves of the toggle have a clear approach while the dock
    # remains in its working station frame, 196 beyond the appliance.
    for z in (37.5,47.8):
        gauge=cyl(11.5,(-94.20,SWITCH.y,z),58.*X)
        assert not touch(shelf,gauge)
        assert not touch(ahead,gauge)
        assert touch(a,gauge)
    print('Rocker OFF arc and Ø11.5 tool corridors')
    # FG set-bolt, then pole drivers, before the split covers go on.
    raw=bed().merge(oem())
    for kind,q in POLES.items():
        driver=cyl(10.,q+5.*X,65.*X)
        assert not touch(raw,driver),touch(raw,driver)
    # Long AF3 leg of 3.46 across corners, Ø4 shank past the rocker.
    driver=union(cyl(4.,FG-6.*X+7.*Z,42.*Z),
                 cyl(6.4,FG-6.*X+48.*Z,12.*Z))
    assert not touch(raw,driver),touch(raw,driver)
    print('Uncovered pole and earth access')

def pole_access():
    # Release with a straight driver from the gap opened by deployment.
    # Withdraw bolts fully before removing the panel.
    m=bed().merge(shields()).merge(oem()).merge(earth.earth()).merge(rings())
    m.merge(variable(-OEM_MOVE.x),v=-OEM_MOVE)
    panel=m.items.pop('PolePanel')
    bolts=[m.items.pop('ShieldSet'+str(i)) for i in range(1,4)]
    for s in bolts:
        x,y,z=vec(s.shape.Solids[0].CenterOfMass)
        u=cyl(5.,(-79.95,y,z),80.*X)
        assert not touch(m,u),touch(m,u)
    for d in range(0,29,2):
        contact=touch(m,shift(panel.shape,d*X))
        assert not contact,(d,contact)
    print('Clear terminal face slide 28 and tooling')

def stop():
    from dock_frame import body
    x=populated().merge(body()).merge(variable(0.)).merge(door()).merge(station(True))
    swept_control(x)
    # 36 diameter flat palm tool for a representative 8 axial push.
    palm=cyl(36.,STOP-31.5*Y,-75.*Y)
    hits=touch(x,palm)
    assert all(k=='S9150_Red' for k,v in hits),hits
    print('Stop crown accessible from front')

if __name__=='__main__':
    rocker()
    pole_access()
    stop()
