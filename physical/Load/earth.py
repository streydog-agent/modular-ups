"""Permanent PE feeder. Breaker case lug to MEAN WELL frame clamp."""
from bond import *
from leads import transition
from appliance import FG
from cord import OEM_MOVE

FEED_Y=61.75
FEED_Z=4.50
FRAMESRC='12 AWG Cu PE · Class C or approved flex crimp required'
R_ENT=V(FG.x+1.50,FEED_Y,FEED_Z)
R_ENTRY=hypot(FG.y-FEED_Y,FG.z-FEED_Z)*.5
COLD_RETURN=16.85
PE_Z2=FEED_Z+4*COLD_RETURN
LEFT_END=-256.
SLEEVE=9.00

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

def free():
    a=start().translated(OEM_MOVE)
    a.to(V(-535.,a.pos.y,a.pos.z))
    # Gentle front-side slack. Keep clear of both ventilation cones.
    transition(a,-51.*Y,35.,53.)
    a.leg(28.)
    return tail(a,BRANCH_MOVE)

def storage(span):
    a=start().to(V(LEFT_END,FEED_Y,FEED_Z))
    a.turn(X,COLD_RETURN,Z).leg(span).turn(-X,COLD_RETURN,Z)
    a.to(V(-294.,FEED_Y,PE_Z2))
    return tail(a,O)

def folded():
    # Each mm added to the middle leg adds two mm to the route.
    span=60.+(free().length-storage(60.).length)/2
    a=storage(span)
    assert abs(a.length-free().length)<1.e-5
    return a

def earth(packed):
    m=Model('OEM frame',EARTH)
    arc=folded() if packed else free()
    wire(m,'FG','PE_HEAD',arc,FEED_OD,'3B9A60',FRAMESRC,
         'Panduit GRCB15 p68 + NTS chassis gauge',FRAME_WIRE,role='bond')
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
