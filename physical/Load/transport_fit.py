"""Cold-only position fixtures. No authorization for service or movement."""
from collar import *
from mouth_fit import inserted,touch
from outlet import face,oem
from branch_fit import branch
from appliance_base import bed


def rigid(moving,fixed,positions):
    L=[(p,bounds(p.shape)) for p in moving.items.values()]
    R=[(p,bounds(p.shape)) for p in fixed.items.values()]
    for d in positions:
        for p,b in L:
            c=tuple(x+y for x,y in zip(b,tuple(d)*2))
            matches=[q for q,r in R if positive_overlap(c,r)]
            if not matches: continue
            shape=shift(p.shape,d)
            for q in matches:
                v=shape.common(q.shape).Volume
                assert v<.00001,(vec(d),p.ref,q.ref,v)

def arc_stub(a,length):
    # Include the inboard grip and the start of the actual installed
    # arc in the outward translation check. No full moving cable credit.
    p=Run(a.start,a.reaches[0].tangent)
    for r in a.reaches:
        if length<=0.:
            break
        step=min(length,r.length)
        if r.rad:
            angle=step/r.rad
            n=unit(r.centre-r.start)
            end=p.tangent*cos(angle)+n*sin(angle)
            p.turn(end,r.rad)
        else:
            p.leg(step)
        length-=step
    return p.solid(JACKET)

def travel():
    # Remove the branch from the case before opening the lower pin.
    inlet=inserted(True)
    outlet=elbow('J9302',OUTPUT,SOCKET_FRAME,output=True)
    inlet.add('GripStub','First 21 tangent',arc_stub(inward(),21.))
    outlet.add('OutletStub','First 21 tangent',arc_stub(outward(),21.))
    a=cradle()
    foundation=branch().merge(parkwell())
    body=Model('At rest').merge(a).merge(foundation).merge(keeper()).merge(stowed())
    door=face().merge(oem()).merge(bed())
    rigid(body,door,(Z*z for z in (0.,1.,5.,10.,20.,40.,60.,85.)))
    print('Cold rigid lift clear at eight heights with both cord sweeps',flush=True)
    # Driver access after lift (from +U). The swing is around W.
    key=cyl(5.,loc(6.52,LATCH_Y,Z0),65.*U)
    assert not touch(body,key)
    opened=cradle(0.,True)
    clip=Model('Moving collar')
    clip.items={k:p for k,p in opened.items.items() if p.role==SWING}
    fixed=Model('Stationary collar')
    fixed.items={k:p for k,p in opened.items.items() if p.role!=SWING}
    fixed.merge(foundation)
    check=Model('Occupied latch').merge(fixed).merge(stowed()).merge(keeper())
    bandzone=(-366.,70.,-48.,-282.,126.,58.)
    scope=Model('Swing fixture')
    scope.items={k:p for k,p in check.items.items() if positive_overlap(bandzone,bounds(p.shape))}
    lo=999.
    for angle in range(0,int(TRAVEL)+1,5):
        leaf=Model('Swing').merge(clip,v=O)
        for p in leaf.items.values():
            p.shape.rotate(loc(0,CY,0),W,angle)
        lo=min(lo,bounds(leaf.shape)[2])
        b=bounds(leaf.shape)
        assert min(b[i]-bandzone[i] for i in (0,1,2))>0.
        assert min(bandzone[i]-b[i] for i in (3,4,5))>0.
        hits=list(leaf.collisions(scope))
        assert not hits,(angle,hits)
    assert lo>-35.
    # The blank is welded to the moving leaf. A fixed disc in the same
    # location would obstruct withdrawal of the parked right-angle plug.
    mount=Model('Carrier').merge(fixed).merge(leaf)
    rigid(outlet,Model('Socket extraction').merge(mount).merge(inlet),
          (U*i for i in range(0,65,4)))
    rigid(inlet,mount,(-PARK_A*i for i in range(0,25,2)))
    rigid(inlet,mount,(-PARK_A*24.+X*i for i in range(0,69,4)))
    over=Model('Overdraw').merge(inlet,v=-PARK_A*40.)
    assert list(over.collisions(mount))
    print('25 collar poses clear. Z lower bound in fixture',mm(lo),flush=True)
    print('Socket 64 along U, then plug 24 along −W and 68 along +X',flush=True)

if __name__=='__main__':
    travel()
