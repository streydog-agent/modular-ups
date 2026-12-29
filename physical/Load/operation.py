"""Exact engagement probes and mis-sequencing controls for separated hardware."""
from mouth_fit import touch
from protect import *
from appliance_base import bed
from cord import *
from collar import cradle
from payoff import release_in,release_out
from control import variable
from dock import populated,STOP
from fit import swept_control
import earth
import bridle
import foot

def key_access(body):
    from outlet import PIN_X,PIVOT
    z=PIVOT.z-7.81
    # The 1.5 short key fits from below and its lower leg stays out of
    # the base on the -X half of the sweep. Re-index every 60 degrees.
    ax=V(PIN_X,PIVOT.y,z)
    tip=cyl(1.8,ax,-17.50*Z)
    radius=32.40
    arc=bore(cyl(2*radius,ax-22.4*Z,8.10*Z),block(ax.x+1.,ax.y-35.,.5,ax.x+37.,ax.y+35.,16.))
    assert not touch(body,tip)
    assert not touch(body,arc)

def rocker():
    from outlet import face
    shelf=bed().merge(shields()).merge(oem()).merge(variable(0.)).merge(earth.earth(True))
    shelf.merge(face()).merge(bridle.retain())
    key_access(shelf)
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
    raw=oem().merge(bed())
    for kind,q in POLES.items():
        driver=cyl(10.,q+5.*X,65.*X)
        assert not touch(raw,driver),touch(raw,driver)
    # Long AF3 leg of 3.46 across corners, Ø4 shank past the rocker.
    driver=union(cyl(4.,FG-6.*X+7.*Z,42.*Z),
                 cyl(6.4,FG-6.*X+48.*Z,12.*Z))
    assert not touch(raw,driver),touch(raw,driver)
    print('Uncovered pole and earth access')

def blocked():
    from plug_lock import rear,actuators
    m=Model('Pressure plate')
    rear(m,1.)
    actuators(m)
    out=elbow('Socket',OUTPUT,release_out(64.)[1],output=True)
    evidence=[]
    for d in (24.,28.,32.,36.,40.,44.,48.,52.):
        f=release_in(d)[1]
        p=elbow('Plug',INPUT,f).merge(m,basis=f)
        evidence+=list(p.collisions(out))
    assert evidence,evidence
    print('Refuse early plug draw',max(evidence,key=lambda o:o[2]))

def swing():
    from branch_fit import branch
    from plug_lock import parkwell
    c=Model('Empty parking').merge(branch()).merge(parkwell()).merge(cradle())
    support=foot.foot()
    for angle in range(0,79,3):
        test=foot.foot(float(angle))
        bad=list(test.collisions())+list(test.collisions(c))
        assert not bad,(angle,bad)
    for angle,name in [(0.,'StopFolded'),(foot.ANGLE,'StopOpen')]:
        s=foot.foot(angle)
        pad=s.items['Support'].shape
        stop=s.items[name].shape
        assert pad.distToShape(stop)[0]<.00001
        pad.rotate(foot.P,Z,2. if angle==0. else -2.)
        assert intersection(pad,stop)>.001
    print('Bench foot, both limits engaged')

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
    blocked()
    rocker()
    swing()
    stop()
