"""Unmodified receiving envelope. GFCI coordinates are conditional only."""
from inspection import *

def intake():
    for n,(y,z) in enumerate(VENTS,1):
        for name,s in [('R',FACE_Y),('L',SPARE)]:
            dy=max(y-s,0.,s-y-8.)
            limit=hypot(z-GFCIZ,dy)-1.25
            yield ['A'+str(n),name,s,GFCIZ,y,y+8,z,2.5,mm(limit),mm(limit-19.),HOLD]

def measurement(write):
    data=list(intake())
    schedule(HERE/'Intake.csv','Slit Port CenterY CenterZ CapY1 CapY2 CapZ CutD TangentR AccessGap State',data,write)
    for name in ('R','L'):
        target=[r for r in data if r[1]==name]
        least=min(target,key=lambda t:float(t[8]))
        print('Projected',name,least[8:])
        assert float(least[9])>=.50
    # Clearance gauge is a test volume only. Surface and 151 projection
    # measure different properties even before considering air recirculation.
    q=mouths()
    gap=q.distToShape(slots())[0]
    front=q.distToShape(slots(.001))[0]
    assert abs(gap-.500)<1.e-5 and front>2.4
    print('Gauge spatial and projected',mm(front),mm(gap))
    assert intersection(mouths(39.2),slots())>.00001
    assert mouths(39.2).distToShape(slots(.001))[0]>2.3
    print('Rejected diameter 39.20 in straight projection despite face gap')

if __name__=='__main__':measurement('--write' in sys.argv)
