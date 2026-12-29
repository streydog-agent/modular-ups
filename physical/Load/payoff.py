"""Developed neutral-axis family for cold deployment. Radians internally.

Frame coordinates are relative to the branch in every step. The input and
output runs here start at the fixed pressure shoe, ending at the appliance
plug or extension connector. Both frames use supplier local +Z into mate.
"""
from collar import *
from math import asin
from leads import bent,Reach
import earth
from dataclasses import dataclass

HEIGHT=126.60
STAGE=258.
PARKING=122.
TWIST_OUT=145.
TWIST_IN=-80.
ARC_BACK=45.
# Barrel and the compression grip corner rest side by side on an insulating
# work surface. This roll is released before presenting the plug.
ROLL=asin(19.48/hypot(17.88,32.30))-atan2(17.88,32.30)
FLOOR=.50

def finish(a,b):
    delta=b.pos-a.pos
    radial=delta-X*delta.x
    r=.5*radial.Length
    forward=.5*(b.length-a.length-r*pi+delta.x)
    assert r>=BEND-.00001
    return a.leg(forward).turn(-X,r,radial).leg(forward-delta.x).reverse()

def release_out(s):
    """Translate J9302 in U with one yaw trim to close its outer bight."""
    assert 0.<=s<=64.
    b=outlet_home()
    def draw(k):
        d=.20*s/64.
        t=polar(1.84475377-k,.188692-d)
        u=polar(1.03167644-k,-.27174196-d)
        a=Run(SOCKET_W+s*U,SOCKET_E).leg(1.55818)
        return a.turn(t,BEND).turn(u,BEND).turn(X,BEND)
    def gap(k):
        delta=b.pos-draw(k).pos
        return (delta-X*delta.x).Length-2.*BEND
    lo,hi=-.70,.85
    test=gap(lo)
    assert test*gap(hi)<0.
    for i in range(44):
        mid=.5*(lo+hi)
        if gap(mid)*test>0.:lo=mid
        else:hi=mid
    return (finish(draw(mid),b),(SOCKET_FRAME[0]+s*U,*SOCKET_FRAME[1:]))

def release_in(s):
    """Withdraw J9301 axially 24 then traverse 68 past the open collar."""
    assert 0.<=s<=92.
    p=min(s/24.,1.)
    shift=-PARK_A*min(s,24.)+X*max(0.,s-24.)
    t=polar(.2531853377+.42*p,.4270827629+.45*p)
    u=polar(.8648999059,.0050064023+.54*p)
    a=Run(PARK_W+shift,PARK_E).leg(1.+16.*p+26.*p*(1.-p))
    a.turn(t,BEND+.09484447).turn(u,BEND+.11837854).turn(X,BEND+.03657276)
    return (finish(a,inlet_home()),(PARK_FRAME[0]+shift,*PARK_FRAME[1:]))

def rest_out(h,f=0.):
    """Ease output to supported rest, then lift f=0..1 to deployed seat."""
    assert 0.<=f<=1.
    a=outlet_home()
    b=Run(a.pos,X).leg(60.).turn(Y,80.)
    phi=ROLL*(1.-f)
    plane=Y*cos(phi)+Z*sin(phi)
    depth=b.pos.z+h-FLOOR-19.48+34.16*sin(phi)-(23.-19.48-FLOOR)*f
    alpha=radians(26.+h*52./HEIGHT)
    # s is the downward straight, t-s the final segment toward the grip.
    t=a.length-b.length-80.*(2.*alpha+phi)
    s=(depth-80.*(1.+cos(phi)-2.*cos(alpha))+sin(phi)*t)/(sin(alpha)+sin(phi))
    b.turn(Y*cos(alpha)-Z*sin(alpha),80.).leg(s).turn(plane,80.).leg(t-s)
    p=b.pos-14.4*X+34.16*plane
    return b,(p,plane.cross(X),plane,X)

def rest_in(h,f=0.,angle=PARKING):
    """Fold the input S vertically to put the plug on its barrel and grip.

    After lowering both pieces, lift f=0..1 to working centre height and
    reduce the angle to 60 degrees along the mating axis.
    """
    a=radians(angle)
    b=inlet_home()
    phi=ROLL*(1.-f)
    plane=Y*cos(phi)+Z*sin(phi)
    drop=b.pos.z+h-FLOOR-19.48+111.2*sin(phi)-(GFCIZ-19.48-FLOOR)*f
    # Increase cross-axis span a little at the highest positions to
    # allow for the entire case-height tolerance.
    d=max(hypot(b.pos.y+7.70,b.pos.z-GFCIZ)-.045*h*f,drop+5.)
    v=V(0.,sqrt(d*d-drop*drop),drop)
    m=(d-120.*(1.-cos(a)))/sin(a)
    start=b.length-17.-pi*30.-120.*a-m
    q=Run(b.pos,X).leg(start).turn(X*cos(a)-unit(v)*sin(a),60.).leg(m)
    q.turn(X,60.).turn(plane,60.).leg(17.)
    p=q.pos+(17.9-32.9184)*X+34.2*plane
    return q,(p,plane.cross(X),plane,X)

def stretch(pair,f):
    """Reduce each turn by f and propagate the rotation to later reaches.

    Conserves all arc and line lengths. With f=1 every arc is straight.
    Parallel transport carries the entire rigid elbow relative to the
    strain grip without imposing extra winding.
    """
    assert 0.<=f<=1.
    a,frame=pair
    rot=App.Rotation()
    b=Run(a.start,a.reaches[0].tangent)
    for r in a.reaches:
        if not r.rad:
            b.leg(r.length)
            continue
        n=unit(r.centre-r.start)
        theta=r.angle*(1.-f)
        if theta<1.e-7:
            b.leg(r.length)
        else:
            b.turn(rot.multVec(r.tangent*cos(theta)+n*sin(theta)),
                   r.rad/(1.-f),rot.multVec(n))
        rot=rot.multiply(App.Rotation(r.tangent.cross(n),-degrees(r.angle*f)))
    return b,(b.pos+rot.multVec(frame[0]-a.pos),*(rot.multVec(v) for v in frame[1:]))

def roll(pair,angle,phase=0.):
    """Roll about the first tangent. phase is extra material rotation."""
    a,frame=pair
    r=App.Rotation(X,angle)
    b=Run(a.start,X)
    def move(p):return a.start+r.multVec(p-a.start)
    for t in a.reaches:
        b.reaches.append(Reach(move(t.start),move(t.end),r.multVec(t.tangent),
                      move(t.centre) if t.rad else None,t.rad,t.angle))
    b.pos=move(a.pos)
    b.tangent=r.multVec(a.tangent)
    # Reverse the roll at the grip so the rolled bight adds no torsion.
    g=r.multiply(App.Rotation(a.tangent,phase-angle))
    return b,(b.pos+g.multVec(frame[0]-a.pos),*(g.multVec(v) for v in frame[1:]))

def clock(pair):
    """Material index at the first tangent on parallel transport."""
    a,g=stretch(pair,1.)
    assert (g[2]-X).Length<.00001
    return degrees(atan2(g[1].z,g[1].y))

@dataclass
class Pose:
    title:str
    fraction:float
    t:float
    e:float
    h:float
    inlet:tuple
    outlet:tuple
    swing:float=0.
    retract:bool=False
    loose:float=0.
    roof:float=None

    @property
    def shift(self):
        return -(self.t+self.e)*X+self.h*Z

    @property
    def pe(self):
        return earth.paying(self.t,self.e,self.h).translated(-self.shift)

    def audit(self):
        assert abs(self.pe.length-earth.FINISHED)<.00001
        assert self.pe.minimum>=earth.R_ENTRY-1.e-6
        for out,(a,g),b in ((False,self.inlet,inlet_home()),(True,self.outlet,outlet_home())):
            assert abs(a.length-b.length)<.00001,(self.title,a.length,b.length)
            assert (a.start-b.pos).Length<.00001
            assert (a.reaches[0].tangent-X).Length<.00001
            assert a.minimum>=BEND-.00001
            assert (a.tangent-g[2]).Length<.00001
            assert (g[1].cross(g[2])-g[3]).Length<.00001
            tip=g[0]+(14.4 if out else 32.9184-17.9)*g[3]-(34.16 if out else 34.2)*g[2]
            assert (a.pos-tip).Length<.00001
        return self

def steps(n):
    for i in range(n+1):yield i/n

def sequence(stage=STAGE,height=HEIGHT,n=20):
    """One regular family. No dependence on matching a specific timeline.

    The shutter opens from below after placing the case. Shift the free
    dock +196 along the bench while the appliance and case stay put.
    T and E are positive to -X relative to that dock.
    """
    t=-OEM_MOVE.x
    from braces import SHIFT
    cu=(inlet_home().reverse(),PARK_FRAME)
    cv=(outlet_home().reverse(),SOCKET_FRAME)
    def pose(label,r,a=cu,b=cv,**kw):
        return Pose(label,r,t,stage,height,a,b,**kw)
    for r in steps(n):
        yield Pose('Raise',r,0.,0.,height*r,cu,cv)
    for r in steps(n):
        yield Pose('Separate',r,0.,(stage+SHIFT)*r,height,cu,cv)
    for r in steps(n):
        yield Pose('Pay',r,t*r,stage+SHIFT,height,cu,cv,roof=SHIFT)
    for r in steps(n):
        off=SHIFT*(1.-r)
        yield Pose('Seat',r,t,stage+off,height,cu,cv,roof=off)
    for r in steps(n):
        yield pose('Open',r,swing=TRAVEL*r,retract=True,roof=0.)
    # A folded cable unrolls into the clear corridor. Ease it straight
    # before clocking the end, then form the new landscape at large radii.
    def end(o,title,pair,rest,turn,reverse):
        pre=stretch(pair,1.)
        def point(tag,r,k):
            return pose(title+tag,r,cu if o else k,k if o else rest_out(height),
                        swing=TRAVEL,retract=True,loose=0. if o else 1.,roof=0.)
        for r in steps(n):
            yield point(' Lift',r,roll(pair,turn*r))
        for r in steps(2*n):
            yield point(' Extend',r,roll(stretch(pair,r),turn))
        angle=clock(rest)-clock(pre)
        assert abs(angle)<90.
        for r in steps(n//2):
            yield point(' Clock',r,roll(pre,0.,angle*r))
        for r in steps(2*n):
            yield point(' Set',r,roll(stretch(rest,1.-r),reverse))
        if reverse:
            for r in steps(n):
                yield point(' Settle',r,roll(rest,reverse*(1.-r)))
    for r in steps(n):
        yield pose('Socket Draw',r,cu,release_out(64.*r),swing=TRAVEL,retract=True,roof=0.)
    yield from end(True,'Socket',release_out(64.),rest_out(height),TWIST_OUT,0.)
    v=rest_out(height)
    for r in steps(n//2):
        yield pose('Free Bolts',r,cu,v,swing=TRAVEL,retract=True,loose=r,roof=0.)
    for r in steps(n):
        yield pose('Plug Draw',r,release_in(24.*r),v,swing=TRAVEL,retract=True,loose=1.,roof=0.)
    for r in steps(n):
        yield pose('Plug Slide',r,release_in(24.+68.*r),v,swing=TRAVEL,retract=True,loose=1.,roof=0.)
    yield from end(False,'Plug',release_in(92.),rest_in(height,1.),TWIST_IN,ARC_BACK)
    for r in steps(n):
        yield pose('Plug Rest',r,rest_in(height,1.-r),v,
                   swing=TRAVEL,retract=True,loose=1.,roof=0.)
    u=rest_in(height)
    for r in steps(n):
        yield pose('Close',r,u,v,swing=TRAVEL*(1.-r),retract=True,loose=1.,roof=0.)
    for r in steps(n):
        off=SHIFT*r
        yield Pose('Unseat',r,t,stage+off,height,u,v,loose=1.,roof=off)
    # Remove both braces and slide the case away from the supported QF.
    # Keep the two resting connector bodies supported as the cord falls.
    for r in steps(2*n):
        e=stage+SHIFT+(earth.RELATIVE-stage-SHIFT)*r
        h=height*(1.-r)
        yield Pose('Lower',r,t,e,h,rest_in(h),rest_out(h),loose=1.)
    for r in steps(n):
        yield Pose('Level',r,t,earth.RELATIVE,0.,rest_in(0.,r),rest_out(0.,r),loose=1.)
    for r in steps(2*n):
        u=rest_in(0.,1.,PARKING+(60.-PARKING)*r)
        yield Pose('Mate',r,t,earth.RELATIVE,0.,u,rest_out(0.,1.),loose=1.)
    for r in steps(n//2):
        yield Pose('Secure',r,t,earth.RELATIVE,0.,u,rest_out(0.,1.),loose=1.-r)

def compare(a,b):
    # Check rigid end frames, curve points and tangencies at stage joins.
    for (p,f),(q,g) in zip((a.inlet,a.outlet),(b.inlet,b.outlet)):
        assert max((s-t).Length for s,t in zip(f,g))<1.e-5,(a.title,b.title,vec(f[0]),vec(g[0]))
        def at(path,d):
            for k in path.reaches:
                if d<k.length:return k.at(d/k.length)
                d-=k.length
            return path.pos
        for d in range(0,int(p.length),2):
            assert (at(p,float(d))-at(q,float(d))).Length<.00002,(a.title,b.title,d)
    assert (a.shift-b.shift).Length<.00001

def test(stage=STAGE,height=HEIGHT):
    last=None
    spread=[[],[]]
    for pose in sequence(stage,height,n=16):
        pose.audit()
        for s,p in zip(spread,[pose.inlet,pose.outlet]):s.append(clock(p))
        if last and last.title!=pose.title:compare(last,pose)
        last=pose
    a=service_inlet().translated(-BRANCH_MOVE).reverse()
    f=(PLUG_FRAME[0]+OEM_MOVE-BRANCH_MOVE,*PLUG_FRAME[1:])
    b=service_outlet().translated(-BRANCH_MOVE)
    g=(service_end()[0]-BRANCH_MOVE,*service_end()[1:])
    compare(last,Pose('Working',1.,-OEM_MOVE.x,earth.RELATIVE,0.,(a,f),(b,g)))
    print('Datum and lengths',stage,height,'phase degrees',
          [tuple(round(v,3) for v in (min(s),max(s))) for s in spread])

if __name__=='__main__':
    test()
    test(254.,123.60)
    test(260.,129.60)
