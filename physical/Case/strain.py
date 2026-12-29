"""Shop allowances, dry fitting and pressure-free separation of the end choices."""
from itertools import product,combinations
from math import tan
import numpy as np
from datum import *
from loom import TANGENT,POST_Y,JAW_Z,CORES,packed,deployed
from reach import points,pair,case_gap,GAUGES,STAND,bench
from breakout import mouth
from clamp import jaw,bead
from adjust import drive_y

FLOAT=3.
LAP=1.25
DRIFT=.40


def stock():
    cuts=[r for r in rows(HERE/'Cuts.csv') if r['State']=='Packed']
    assert len(cuts)==6
    for r in cuts:
        exact=float(r['EachCut'])
        base=float(r['Fitted'])
        rough=float(r['Rough'])
        assert rough+1.50<650.
        assert float(r['FinalEndSlip'])==0.
        if r['Piece'].endswith('_F'):
            thermal=18.e-6*60.*(base+1.5)
            full=abs(base-exact)+1.50+2*.20+.25+thermal
            assert full<FLOAT
            print(r['Piece'],'neutral float needed at Δ60 K',round(full,4),flush=True)
        else:
            fit=abs(base-exact)+1.+.15
            thermal=(base+4.)*17.e-6*35.+.03
            assert fit<LAP and thermal<DRIFT
            assert rough-1.50>=base+FLOAT+1.
            print(r['Piece'],'trim float',round(fit,4),'differential bow required',round(thermal,4))
    # The active 500 has a tolerance envelope wider than each strand.
    # The unstrained sleeve may be longer or shorter, within this range.
    span=500.
    travel=FLOAT+1.50+60.e-6*60.*(518.2+1.50)
    assert travel<6.50
    for dl in (-6.50,6.50):
        strain=dl/(span-abs(dl))
        scale=sqrt(1.-strain*(2.+strain)/tan(radians(55.))**2)
        diameter=(6.65+.05)*scale
        bore=(5.40-.08)*scale
        assert diameter<6.80 and bore>5.20
        print('Sleeve',dl,'effective maximum OD and minimum ID',round(diameter,3),round(bore,3))
    # Deliberate rejects. Wrong axial expansion coefficient or 6 mm extra
    # at the force conductor exceeds a fitted range before any handling.
    assert FLOAT+1.5+200.e-6*60.*519.7>6.50
    assert 6.>FLOAT
    assert 17.e-6*65.*610.>DRIFT


def reach(d):
    # Union of both post extremes for every independent conductor. This
    # deliberately compares some leads which could never occur together.
    shapes=[]
    cables=[]
    tools=[(80.+126*j,-60.,35.,125.+126*j,44.,135.) for j in range(3)]
    tools.append((-98.35,-10.,19.,-58.35,100.,70.))
    for r in rows(PHYSICAL/'Load'/'Reservations.csv'):
        if r['Region'] in ('AC intake lower row','AC intake upper row','DC vent'):
            tools.append(tuple(float(r[a+t+'_mm']) for t in '01' for a in 'XYZ'))
    legs=[]
    for j in range(3):
        p=bench(j).p
        legs.append(tuple(v+k+s for v,k,s in zip(STAND,(*p,*p),(0.,-FLOAT,0.,0.,FLOAT,0.))))
        for i in (0,1):
            family=[]
            cases=[]
            for p,n in product((-FLOAT,FLOAT),repeat=2):
                shift=n if j==0 else p
                length=NEUTRAL+(n if i else p)
                u=deployed(i,j,d,free=length,travel=shift)
                assert abs(u.length-length)<1.e-6
                assert u.segments[-1][2]>=12.50
                for key in CORES:
                    assert abs(u.developed(key)-deployed(i).developed(key)-length+NEUTRAL)<1.e-6
                family.append(points(u,j))
                x=u.p.x+126.*j
                right=x+max(42.70,drive_y(d)+32.30)
                cases.append((x-10.5,u.p.y-115.5,JAW_Z-11.,right,u.p.y,JAW_Z+11.8))
            cables.append(np.concatenate(family))
            shapes.append(tuple((min if n<3 else max)(r[n] for r in cases) for n in range(6)))
    assert not any(positive_overlap(a,b) for a,b in combinations(shapes+legs,2))
    assert not any(positive_overlap(a,b) for a in shapes+legs for b in tools)
    gaps=[min(pair(a,b) for a,b in combinations(cables,2)),
          min(case_gap(a,b) for a in cables for b in legs),
          min(case_gap(a,b) for a in cables for b in tools),
          min(case_gap(a,b) for i,a in enumerate(cables) for k,b in enumerate(shapes) if i!=k)]
    print('Free ±3, post',d,'clear jacket, stand, control, adjacent jaw',*[round(v,3) for v in gaps],flush=True)
    assert min(gaps)>0.


def dry_fit():
    for i in (0,1):
        fixture=jaw(i)
        fixture.items={k:v for k,v in fixture.items.items() if k in ('Base','Interleaf','Body','Lower')}
        for travel in (-FLOAT,FLOAT):
            path=packed(i,free=NEUTRAL+travel)
            assert path.segments[-1][2]>=11.
            assert abs(path.p.x-packed(i).p.x-travel)<1.e-6
            assert all(abs(path.developed(k)-packed(i).developed(k)-travel)<1.e-6 for k in CORES)
            for posture in ('Packed','Deployed'):
                offset=DRIFT if travel>0 else -DRIFT
                conductors,_,_=mouth(i,posture,drift=offset,lap=LAP*travel/FLOAT)
                issues=list(fixture.collisions(conductors))
                assert not issues,(i,posture,offset,issues)
                assert conductors.check(verbose=False)==([],[])
                print('Permitted',i,posture,'bow shift',offset,'joints',round(59.5+LAP*travel/FLOAT,3),flush=True)
        for lap in (-LAP,LAP):
            probe=Model('Laps')
            bead.install(probe,i,lap=lap)
            assert not probe.strict()
            assert probe.check(verbose=False)==([],[])
            assert not list(probe.collisions(fixture))
            for posture in ('Packed','Deployed'):
                conductors,_,_=mouth(i,posture,lap=lap)
                assert not list(probe.collisions(conductors))


if __name__=='__main__':
    stock()
    for d in GAUGES:
        reach(d)
    dry_fit()
