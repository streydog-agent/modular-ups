"""Independent, conservative point bounds for six leads on three test stands.

No battery is specified. The clipped dry stand has a pair of round smooth
posts. Coordinates use the unshifted S01 frame. Dimensions in mm.
"""
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree
from datum import *
from loom import deployed,terminal,CORES,POST_Y,JAW_Z
from adjust import post_y,drive_y

STAND=((-58.,-85.,.50,58.,85.,114.))
STEP=.50
GAUGES=(6.,8.,10.,12.,16.,18.,20.)


def bench(j):
    return tr(V((terminal(0,j)+terminal(1,j))/2.,POST_Y,0.))


def fixture(d=10.):
    m=Model('Fixture','Reference only • no approved battery')
    def add(name,label,shape,color):
        m.add(name,label,shape,color,'dry fixture','gauge','EXCLUDE',role='fixture')
    add('Stand','Dry witness • excluded',roundrect(-58.,-85.,.50,116.,170.,6.,6.),SEAL)
    add('Deck','Reference • seating face',roundrect(-58.,-32.,103.,116.,64.,11.,5.),'94B0B3')
    for i in (0,1):
        x=-36. if i else 36.
        add('Column'+str(i),'Insulating stem',cyl(25.,(x,0.,6.5),96.5*Z),'D8E3DC')
        add('Seat'+str(i),'Gauge protector',cyl(35.,(x,0.,6.5),4.*Z).cut(cyl(25.,(x,0.,6.5),4.*Z)),SEAL)
        add('Rod'+str(i),'Smooth round post gauge',cyl(d,(x,0.,114.),16.*Z),TIN)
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


def sweep(d):
    jaws=[]
    leads=[]
    stands=[]
    # Keep open front palm corridors for all stop operators and full
    # projection for the two qualified-by-test-only vent directions.
    guards=[(80.+126*j,-60.,35.,125.+126*j,44.,135.) for j in range(3)]
    guards.append((-98.35,-10.,19.,-58.35,100.,70.))
    for r in rows(PHYSICAL/'Load'/'Reservations.csv'):
        if r['Region'] in ('AC intake lower row','AC intake upper row','DC vent'):
            guards.append(tuple(float(r[a+t+'_mm']) for t in '01' for a in 'XYZ'))
    for j in range(3):
        off=bench(j).p
        stands.append(tuple(v+k for v,k in zip(STAND,(*off,*off))))
        for i in (0,1):
            u=deployed(i,j,d)
            for key in CORES:
                assert abs(deployed(i).developed(key)-u.developed(key))<1.e-6
            seq=points(u,j)
            leads.append(seq)
            # Complete (overstated) prism. Extent includes an extended
            # threaded end passing through the insulated frame bridge.
            tail=u.p.x+j*126.
            right=tail+max(42.70,drive_y(d)+32.30)
            jaws.append((tail-10.5,u.p.y-115.5,JAW_Z-11.,right,u.p.y,JAW_Z+11.8))
            target=u.frame().move((100.,post_y(d),0.))+j*126.*X
            assert (target-V(terminal(i,j),POST_Y,JAW_Z)).Length<1.e-6
            assert 114.<JAW_Z-11. and JAW_Z+5.>130.
            assert abs(target.x-off.x)==36. or abs(abs(target.x-off.x)-36.)<1e-5
            assert min(r for _,_,r,s,a,_ in u.segments if a is not None)>=42.
    pairgap=min(pair(a,b) for a,b in combinations(leads,2))
    standgap=min(case_gap(a,b) for a in leads for b in stands)
    opergap=min(case_gap(a,b) for a in leads for b in guards)
    leftgap=min(case_gap(a,b) for i,a in enumerate(leads) for k,b in enumerate(jaws) if i!=k)
    jawgap=min(abs(u[3]-v[0]) for u,v in zip(sorted(jaws),sorted(jaws)[1:]))
    assert not any(positive_overlap(a,b) for a,b in combinations(jaws+stands,2))
    assert not any(positive_overlap(a,b) for a in jaws+stands for b in guards)
    metrics=(pairgap,standgap,opergap,leftgap,jawgap)
    assert min(metrics)>0.,(d,metrics)
    return metrics


def reversal():
    # An earlier still-conserved leg passed through the S02 palm exclusion.
    bad=points(deployed(0,2,6.,first=48.),2)
    how=case_gap(bad,(206.,-60.,35.,251.,44.,135.))
    assert how< -1.,how
    print('Rejected forward tangent 48 mm • operator margin',round(how,3))
    # Keep a failed independent fixture. Former unsupported 16 mm
    # opening and gauge of 20 could not engage simultaneously.
    assert 20.-16.>0.
    # Sixty-one pitch would push a large screw tip into the next body.
    width=drive_y(20.)+32.3+10.5
    assert width>61. and width<72.
    print('Rejected 61 pitch and Ø20 • overlap of reserved jaw spans',round(width-61.,3))


def inspect():
    print('d    lower bounds     cable, stand, operator, other jaw, jaw to jaw')
    for d in GAUGES:
        print(d,*[round(v,3) for v in sweep(d)],flush=True)
    reversal()


if __name__=='__main__':
    inspect()
