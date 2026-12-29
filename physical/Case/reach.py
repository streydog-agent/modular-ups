"""Independent, conservative point bounds for six leads on three test stands.

No battery is specified. The clipped dry stand has a pair of round smooth
posts. Coordinates use the unshifted S01 frame. Dimensions in mm.
"""
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree
from datum import *
from loom import deployed,terminal,CORES,POST_Y,JAW_Z
from loom import POST_PITCH,FREE
from clamp import clip,angle,stock,TIP,GAP,post,ENTRY,GAUGES

STAND=((-58.,-85.,.50,58.,85.,112.))
STEP=.50


def bench(j):
    return tr(V((terminal(0,j)+terminal(1,j))/2.,POST_Y,0.))


def fixture(d=10.):
    m=Model('Fixture','Reference only • no approved battery')
    def add(name,label,shape,color):
        m.add(name,label,shape,color,'dry fixture','gauge','EXCLUDE',role='fixture')
    add('Stand','Dry witness • excluded',roundrect(-58.,-85.,.50,116.,170.,6.,6.),SEAL)
    add('Deck','Reference • seating face',roundrect(-58.,-32.,103.,116.,64.,9.,5.),'94B0B3')
    for i in (0,1):
        x=POST_PITCH*(.5-i)
        add('Column'+str(i),'Insulating stem',cyl(25.,(x,0.,6.5),96.5*Z),'D8E3DC')
        add('Seat'+str(i),'Gauge protector',cyl(35.,(x,0.,6.5),4.*Z).cut(cyl(25.,(x,0.,6.5),4.*Z)),SEAL)
        add('Rod'+str(i),'Smooth round post gauge',cyl(d,(x,0.,112.),21.*Z),TIN)
        add('Mark'+str(i),'Polarity witness',roundrect(x-10.,-68.,6.5,20.,20.,1.,2.),
            RED if not i else BLACK)
        glyph=block(x-6.,-59.,7.5,x+6.,-57.,8.)
        if not i:
            glyph=union(glyph,block(x-1.,-64.,7.5,x+1.,-52.,8.))
        add('Sign'+str(i),'Polarity',glyph,WHITE)
    return m


def points(u,j=0):
    """Samples on the analytical centre. Any point is ≤STEP/2 from a sample."""
    out=[]
    for p,t,r,side,a,_ in u.segments:
        p=np.array(list(p),float)+[126*j,0,0]
        t=np.array(list(t),float)
        if side is None:
            vals=np.linspace(0.,r,int(np.ceil(r/STEP))+1).reshape(-1,1)
            pts=p+vals*t
        else:
            side=np.array(list(side),float)
            b=radians(a)
            n=int(np.ceil(r*b/STEP))
            theta=np.linspace(0.,b,n+1).reshape(-1,1)
            pts=p+r*(np.sin(theta)*t+(1.-np.cos(theta))*side)
        if out:
            assert np.linalg.norm(out[-1][-1]-pts[0])<1.e-5
        out.append(pts)
    seq=np.concatenate([p[:-1] for p in out]+[out[-1][-1:]])
    lengths=np.linalg.norm(np.diff(seq,axis=0),axis=1)
    assert np.max(lengths)<=STEP+1.e-6
    assert abs(np.sum(lengths)-u.length)<.01
    return seq


def pair(a,b):
    d,_=cKDTree(a).query(b)
    return float(np.min(d))-STEP-6.8


def case_gap(points,box):
    d=np.maximum(0.,np.maximum(box[:3]-points,points-box[3:]))
    return float(np.min(np.linalg.norm(d,axis=1)))-STEP/2.-3.4


def guards():
    # Keep the stop palm corridors clear of all six leads. These axis
    # aligned volumes are a stricter test than just the switch shells.
    yield from [(80.+126*j,-60.,35.,125.+126*j,44.,135.) for j in range(3)]
    yield (-98.35,-10.,19.,-58.35,100.,70.)
    for r in rows(PHYSICAL/'Load'/'Reservations.csv'):
        if r['Region'] in ('AC intake lower row','AC intake upper row','DC vent','Fuse withdrawal'):
            yield tuple(float(r[a+t+'_mm']) for t in '01' for a in 'XYZ')


@lru_cache(None)
def jaw_box(i,d):
    # A seated clip with a sensing bed on the cabled arm only. Coordinates
    # in the post basis. Topology is independent of the cable's curvature.
    c=clip(i,angle(d))
    f=Frame(O,-Y,X,Z).at(stock(i))
    q=f.move((TIP,GAP-d/2.,0.))
    f=tr(-q).at(f)
    b=bounds(f.apply(c.shape))
    return (*b[:2],-12.35,*b[3:])


def boxes(i,u,d,j=0):
    f=u.frame()
    p=f.move(post(i,d))+j*126.*X
    c=jaw_box(i,d)
    a=tuple(v+s for v,s in zip(c,(*p,*p)))
    x,y,z=u.p+j*126.*X
    # From the jacket to the grip. Includes both inline parts, bypass,
    # insulation and ±2.5 overall holder length at nominal wire centres.
    b=(x-11.45,y-ENTRY[i]-17.,z-11.40,x+9.,y,z+9.70)
    if i:
        return a,b
    # The bypass turns inboard after the body. Bounding that heel with
    # knob width would reject the adjacent 20 and 6 mm combination.
    nose=(b[0],b[1],b[2],x+5.,y-195.,b[5])
    return a,(b[0],y-195.,*b[2:]),nose


def separate(a,b):
    return max(max(l-n,m-k) for l,m,n,k in zip(a,b,b[3:],a[3:]))


def sweep(ds,travel=0.):
    cables=[]
    ends=[]
    stands=[]
    assert len(ds)==2
    limits=list(guards())
    for j in range(3):
        p=bench(j).p
        stands.append(tuple(v+k for v,k in zip(STAND,(*p,*p))))
        for i,d in enumerate(ds):
            paths=[]
            pair_boxes=[]
            for delta in ((-travel,travel) if travel else (0.,)):
                u=deployed(i,j,d,free=FREE[i]+delta)
                assert min(r for _,_,r,s,a,_ in u.segments if a is not None)>=42.
                assert u.segments[-1][2]>=12.50
                for key in CORES:
                    assert abs(u.developed(key)-delta-deployed(i).developed(key))<1.e-6
                paths.append(points(u,j))
                pair_boxes.append(boxes(i,u,d,j))
                target=u.frame().move(post(i,d))+j*126.*X
                assert (target-V(terminal(i,j),POST_Y,JAW_Z)).Length<1.e-6
            cables.append(np.concatenate(paths))
            assert pair_boxes[0]==pair_boxes[-1] or max(abs(a-b) for l,r in zip(
                pair_boxes[0],pair_boxes[-1]) for a,b in zip(l,r))<1.e-5
            ends.append(pair_boxes[0])
    pairgap=min(pair(a,b) for a,b in combinations(cables,2))
    standgap=min(case_gap(a,b) for a in cables for b in stands)
    opergap=min(case_gap(a,b) for a in cables for b in limits)
    leftgap=min(case_gap(a,b) for i,a in enumerate(cables) for k,bank in enumerate(ends)
                if i!=k for b in bank)
    jawgap=min(separate(a,b) for first,second in combinations(ends,2) for a in first for b in second)
    assert not any(positive_overlap(a,b) for a,b in combinations(stands,2))
    assert not any(positive_overlap(a,b) for bank in ends for a in bank for b in limits+stands)
    metrics=(pairgap,standgap,opergap,leftgap,jawgap)
    assert min(metrics)>0.,(ds,metrics)
    return metrics


SPREAD=((85.,-365.,75.,43.),(100.,-365.,75.,48.),(125.,-370.,130.,60.),(150.,-365.,130.,72.))


def spread():
    """One pair, alternative pitch, cylindrical profile only, no live battery."""
    d=(19.50,17.50)
    for pitch,y,r,t in SPREAD:
        u=[deployed(i,j=0,diameter=d[i],aim=(-71.-pitch*i,y,JAW_Z),
                    radii=(47.,r),turn=t if i else 43.) for i in (0,1)]
        paths=[points(k) for k in u]
        limits=list(guards())
        legs=[boxes(i,k,d[i]) for i,k in enumerate(u)]
        assert min(separate(a,b) for a in legs[0] for b in legs[1])>0.
        assert min(case_gap(paths[i],b) for i in (0,1) for b in legs[1-i])>0.
        assert min(case_gap(p,b) for p in paths for b in limits)>0.
        assert pair(*paths)>0.
        for i,k in enumerate(u):
            assert all(abs(k.developed(c)-deployed(i).developed(c))<1.e-6 for c in CORES)
            assert min(a[2] for a in k.segments if a[3] is not None)>=42.
        print('Isolated stand',pitch,'pitch at Y',y,'wire gap',round(pair(*paths),3),flush=True)


def inspect():
    print('P/N diameters, lower bounds for cable, stand, control, other end, pair of ends')
    for ds in [(d,d) for d in GAUGES]+[(19.5,17.5),(6.,20.),(20.,6.)]:
        print(ds,*[round(v,3) for v in sweep(ds)],flush=True)
    spread()


if __name__=='__main__':
    inspect()
