"""Supplemental release checks for the lower supports and moving singles.

Independent of payfit's mesh cache. Uses exact STEP replay for nearby
obstructions to the rolling power and remote pairs, including seats.
"""
from payfit import *
from load_exchange import FOLDER,PART_COLS,stream
from control import variable
import carrier
from tempfile import TemporaryDirectory

def fixed(name):
    data=[q for q in read(FOLDER/'LoadParts.csv') if q['Assembly']==name]
    m=Model(name)
    with TemporaryDirectory() as folder:
        target=Path(folder)/'rig.step'
        stream(FOLDER/(name+'.step.gz'),target)
        for line,p in zip(data,Part.read(str(target)).childShapes(),strict=True):
            m.add(line['Instance'],line['Description'],p)
    return m

def clear_faces():
    # Both fixture states share the stationary supports. Release turns
    # for the clips are independent of the bow of either mains cord.
    p=bridle.lower()
    a=bridle.retain()
    for phases in ((0.,0.,0.),(78.,0.,0.),(78.,0.,90.),(78.,90.,90.)):
        assert not list(bridle.pose(a,*phases).collisions(p)),phases
    for i in range(19):
        a1=bridle.pose(a,78.,i*5.,90.)
        bad=list(a1.collisions(p))
        assert not bad,(i,bad)
    solids=Solid('Face',p.shape)
    for place,height,n in TRIALS:
        worst={'In':999.,'Out':999.,'PE':999.}
        count=0
        for pose in sequence(place,height,n):
            transfer=translate(pose.e*X-pose.h*Z)
            cover=Moved(solids,transfer)
            for key,path,span in [('In',pose.inlet[0],JACKET),('Out',pose.outlet[0],JACKET),
                                  ('PE',pose.pe,earth.FEED_OD)]:
                d=cover.gap(Stock(key,path,span))
                assert d>0.,(pose.title,pose.fraction,key,d)
                worst[key]=min(worst[key],d)
            for end,out in ((pose.inlet,False),(pose.outlet,True)):
                jaw_body=Moved(jaw(out,pose.loose>0.),end[1])
                assert cover.hit(jaw_body)<1.e-6,(pose.title,pose.fraction,out)
            count+=1
        print('Lower support screen',place,height,count,[(k,mm(v)) for k,v in worst.items()],flush=True)

def guide():
    fixed_set=fixed('LoadAdapter').merge(station(True))
    fixed_set.add('PCB','Carrier',carrier.board())
    moving=fixed('LoadOEM')
    # The gate moves before the final presentation only. No pressure
    # plates or temporary service drivers present during dock movement.
    moving.merge(outlet.gate())
    def lookup(m):
        return [(k,p.shape,bounds(p.shape)) for k,p in m.items.items()]
    a,b=lookup(fixed_set),lookup(moving)
    for stroke in range(9):
        t=196.*stroke/8.
        leads=variable(t)
        bad=list(leads.collisions())
        assert not bad,(t,bad)
        for k,f,box in lookup(leads):
            for frame,d in ((a,O),(b,t*X)):
                h=shift(f,d)
                bb=bounds(h)
                for name,s,v in frame:
                    if not positive_overlap(bb,v):continue
                    volume=h.common(s).Volume
                    assert volume<1.e-5,(t,k,name,volume)
        print('Rolling controls',mm(t),flush=True)

if __name__=='__main__':
    if '--leads' not in sys.argv:clear_faces()
    if '--lower' not in sys.argv:guide()
