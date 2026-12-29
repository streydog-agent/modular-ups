"""Permanent PE feeder. Breaker case lug to MEAN WELL frame clamp."""
from bond import *
from leads import transition
from appliance import FG
from cord import OEM_MOVE

FEED_Y=61.75
FEED_Z=4.50
FRAMESRC='Alpha 6718 MPPE · 12 AWG Cu PE'
R_ENT=V(FG.x+1.50,FEED_Y,FEED_Z)
R_ENTRY=hypot(FG.y-FEED_Y,FG.z-FEED_Z)*.5
COLD_RETURN=16.85
PE_Z2=FEED_Z+4*COLD_RETURN
LEFT_END=-256.
SLEEVE=9.00
FINISHED=693.0316154599444
RELATIVE=OEM_MOVE.x-BRANCH_MOVE.x

def start():
    # Through the axial Ø8 entrance. The wire is captured by the OEM
    # vertical set screw only. The insulation stop is at the lip.
    base=FG-SLEEVE*X
    return Run(base,X).leg(SLEEVE+1.5).turn(-X,R_ENTRY,R_ENT-FG-1.5*X)

def tail(a,offset):
    p=LUG_END+offset
    delta=p-a.pos
    transition(a,delta-delta.x*X,25.,42.)
    return a.to(p-LUG_STRIP*X)

def storage(span):
    a=start().to(V(LEFT_END,FEED_Y,FEED_Z))
    a.turn(X,COLD_RETURN,Z).leg(span).turn(-X,COLD_RETURN,Z)
    a.to(V(-294.,FEED_Y,PE_Z2))
    return tail(a,O)

def folded():
    # Each mm added to the middle leg adds two mm to the route.
    span=60.+(FINISHED-storage(60.).length)/2
    a=storage(span)
    assert abs(a.length-FINISHED)<1.e-5
    return a

EXCESS=2.*(folded().reaches[4].length+pi*COLD_RETURN)

def shape(e,z):
    """Two tangent bends with constant developed length and horizontal ends.

    At pi the central straight advances toward +X. Once its length goes
    to zero, reduce both angles and solve for the combined radius by
    monotone bisection. E is the length above the horizontal projection.
    """
    assert 0.<=e<=RELATIVE+.00001 and 0<=z<=230.
    h=4*COLD_RETURN+z
    leftover=EXCESS-e
    if leftover>=pi*h*.5:
        return pi,(leftover-pi*h*.5)/2,COLD_RETURN,COLD_RETURN+z*.5
    lo,hi=0.,pi
    for _ in range(56):
        a=.5*(hi+lo)
        if h*(a-sin(a))/(1.-cos(a))<leftover:
            lo=a
        else:
            hi=a
    k=1./(1.-cos(a))
    return a,0.,2.*COLD_RETURN*k,(h-2.*COLD_RETURN)*k

def paying(t,e,z):
    """t is OEM travel −X. Branch travels t+e along −X and z upward."""
    assert 0.<=t<=-OEM_MOVE.x
    a,l,r,s=shape(e,z)
    dx=(r+s)*sin(a)+l*cos(a)
    move=-(t+e)*X+z*Z
    x=max(LEFT_END,-294.-e+dx+12.)-t
    b=start().translated(-t*X)
    b.to(V(x,FEED_Y,FEED_Z))
    u=Z*sin(a)-X*cos(a)
    b.turn(u,r,Z).leg(l).turn(-X,s,-X*sin(a)-Z*cos(a))
    b.to(V(-294.,FEED_Y,PE_Z2)+move)
    tail(b,move)
    assert abs(b.length-FINISHED)<1e-6 and b.minimum>=R_ENTRY-1e-7
    return b

def free():
    return paying(-OEM_MOVE.x,RELATIVE,0.)

def earth(packed):
    m=Model('OEM frame',EARTH)
    arc=folded() if packed else free()
    wire(m,'FG','PE_HEAD',arc,FEED_OD,'3B9A60',FRAMESRC,
         'TE 33457 G4 + NTS chassis gauge',FRAME_WIRE,role='bond')
    bare(m,'FG',arc.start,X,SLEEVE,LUG_CORE,FEED_OD)
    bare(m,'FG',arc.pos,X,LUG_STRIP,LUG_CORE,FEED_OD)
    return m

if __name__=='__main__':
    from cord import stowed,deployed
    from appliance import oem
    from dock import populated
    from branch_fit import branch
    for packed in [True,False]:
        a=folded() if packed else free()
        print('r',mm(a.minimum),'length',mm(a.length),'first',mm(R_ENTRY),flush=True)
        print([vec(t.end) for t in a.reaches])
        m=earth(packed)
        assert m.check()==([],[])
        scene=Model('Scene').merge(branch(),v=O if packed else BRANCH_MOVE)
        scene.merge(oem(),v=O if packed else OEM_MOVE).merge(populated())
        scene.merge(stowed() if packed else deployed())
        bad=list(m.collisions(scene))
        assert not bad,bad
        print('Frame path clear',flush=True)
