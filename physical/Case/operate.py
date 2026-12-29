"""Unpowered stock clip motion, post entry and access witnesses."""
from clamp import *
from breakout import mouth
from loom import POST_PITCH


def rod(d,opening=0.):
    return cyl(d,(TIP,GAP-.5*(d+opening),-20.),40.*Z)


def fingers(deg,x=30.,radius=7.):
    # Two vertical finger-pad gauges approach the insulated flats from
    # above, tangent to the straight pressure surface plus 0.10 clearance.
    n=V(.35,1.,0.).normalize()
    p=V(x,25.4-.35*(x-20.),0.)+(radius+.10)*n
    q=arm(deg).move((p.x,-p.y,0.))
    return [cyl(2.*radius,v,38.*Z) for v in (p,q)]


def distances(m,tool):
    return {k:it.shape.distToShape(tool)[0] for k,it in m.items.items()}


def approach(d):
    # Keep free space at both teeth through a vertical descent. After
    # entering, translate 0.30 towards the rod while releasing the spring.
    close=angle(d)
    opening=angle(d+.60)
    assert opening<max_angle()
    m=clip(0,close)
    fixture=rod(d)
    gaps=distances(m,fixture)
    assert all(gaps[k]<.0001 for k in ('Jaw','Isolated'))
    assert all(v>0. for k,v in gaps.items() if k not in ('Jaw','Isolated'))
    assert not any(intersection(fixture,p.shape)>1.e-5 for p in m.items.values())
    wide=clip(0,opening)
    free=min(distances(wide,rod(d,.6)).values())
    assert free>.29,(d,free)
    print('Rod, arm deg, spare opening deg, entry radial gap mm',d,round(close,3),
          round(max_angle()-opening,3),round(free,3),flush=True)


def hands(d,x=30.):
    a=angle(d)
    grip=clip(0,a)
    tools=fingers(a,x)
    # 56 is the narrower gap across neighbouring pitch pairs in this
    # 126-pitch fixture. This checks equal diameter neighbours only.
    f=rotate(-90.+YAW[0]).at(tr((-TIP,.5*d-GAP,0.)))
    limits=[]
    for t,side in zip(tools,(1.,-1.)):
        assert t.distToShape(grip.shape)[0]>.05
        neighbour=shift(f.apply(grip.shape),side*(126.-POST_PITCH)*X)
        limits.append(neighbour.distToShape(f.apply(t))[0])
    return min(limits)


def motion():
    # The movable arm never carries a wire. Test the closest approach to
    # the fixture's lead attachment and the isolated RT coating.
    for i in (0,1):
        parts=mouth(i,'Deployed')[0]
        sub=Model('Fixed')
        bead.install(sub,i)
        parts.merge(sub,basis=stock(i).basis())
        for deg in (0.,angle(6.),angle(12.),angle(18.),max_angle()):
            c=clip(i,deg)
            live=Model('Swing')
            live.items={k:p.at(basis=stock(i).basis()) for k,p in c.items.items()
                        if k in ('Grip','Isolated')}
            assert not list(parts.collisions(live)),(i,deg)
        print('Cabled arm unaffected by five sampled positions',CLIPS[i],flush=True)
    assert clip(0,max_angle()).check()==([],[])
    # Legacy 98 only reserved a handle. It cannot contain this article.
    assert SIZE[0]-98.>8.
    # A printed 25 mm opening is not that diameter at the deeper seat.
    assert not allowed(22.)
    for d in (*GAUGES,17.5,19.5):
        approach(d)
    for d in (6.,10.,17.5,19.5,20.):
        gap=hands(d)
        print('Finger Ø14, equal rods, seat X30 gap',d,round(gap,3),flush=True)
        assert gap>1.
    assert hands(6.,x=24.)<.001


if __name__=='__main__':
    motion()
