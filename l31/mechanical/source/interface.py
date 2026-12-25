"""Compare both dedicated inverter couplings to the supervisor's x = -80 face."""
from base import *
import head,inverter,bank,csv
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]/'review'
def build(fn):
    a=Assembly()
    fn(a)
    return a.items

def check():
    h=build(head.head)
    assert all(s.optimalBoundingBox(False,False).XMin>=-80.0001 for _,_,_,s in h)
    shapes=[(n,s) for _,n,_,s in h if abs(s.optimalBoundingBox(False,False).XMin+80)<1e-4]
    assert len(shapes)==5
    rows=[]
    for large in [False,True]:
        ac=build(lambda a:(inverter.build(a,large),bank.pod(a) if large else None))
        assert all(s.optimalBoundingBox(False,False).XMax<=.0001 for _,_,_,s in ac)
        for _,n,_,s in ac:
            if abs(s.optimalBoundingBox(False,False).XMax)>1e-4:continue
            s.translate(V(-80,0,0))
            for title,t in shapes:
                dist=s.distToShape(t)[0]
                if dist>1e-5:continue
                b=s.optimalBoundingBox(False,False)
                bb=t.optimalBoundingBox(False,False)
                assert abs((b.YMin+b.YMax)-(bb.YMin+bb.YMax))<1e-5
                assert abs((b.ZMin+b.ZMax)-(bb.ZMin+bb.ZMax))<1e-5
                assert abs(s.common(t).Volume)<1e-5
                rows.append([1500 if large else 450,title,n,-80,round(b.Center.y,4),round(b.Center.z,4),round(dist,6)])
    assert len(rows)==9
    for size in [450,1500]:
        assert sorted((r[4],r[5]) for r in rows if r[0]==size)==[(42,48),(80,16.5),(80,48),(118,48)]+([(240,48)] if size==1500 else [])
    with (OUT/'AC_mating.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Inverter W','Head feature','Inverter feature','X mm','Y mm','Z mm','Closest distance mm'])
        w.writerows(rows)
    print('Verified two AC alternatives with four common seated features, an upgrade-only bank port and a free axial withdrawal half-space.')

def map_signals():
    ref=OUT.parents[1]/'electrical'/'fixtures'/'connector_schedule.csv'
    if not ref.is_file():
        ref=OUT/'S04_scope.csv'
    with ref.open() as f:
        signals=[r for r in csv.DictReader(f) if r['Sheet']=='S04']
    assert len(signals)==33
    assert {int(r['Logical_pin']) for r in signals if r['Reference']=='J404'}==set(range(1,25))
    assert all(r['Release']=='HOLD' for r in signals)
    if ref.name=='connector_schedule.csv':
        with (OUT/'S04_scope.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(signals[0]),lineterminator='\n')
            w.writeheader();w.writerows(signals)
    print('Verified the five L3.1 logical S04 interfaces. All assignments remain on hold.')

if __name__=='__main__':
    check()
    map_signals()
