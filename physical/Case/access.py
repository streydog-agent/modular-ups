"""Stop approach against the deployed owner exchanges and all six leads.

Conservative axisymmetric gauges. The 8 mm travel follows Load/operation.py.
Do not infer a supplier stroke, gloved-hand fit or a reset force.
"""
from collections import defaultdict
from dataclasses import dataclass
import numpy as np
from datum import *
from gauge import box,frame_box
from lead import GAUGES,FLOAT
from reach import points,boxes,STEP
from loom import deployed,FREE
from sources import catalogue,targets,files,unwrap

PRESS=8.
HAND=75.


@dataclass(frozen=True)
class Control:
    label:str
    ref:str
    body:str
    centre:tuple
    rim:float

    def probes(self):
        # Red crown radius 20, maximum front flange before the stem.
        # The two Ø14 finger probes stay within the Ø36 palm in all
        # rotations about the head axis. Both start at the released face.
        yield 'crown',20.,0.,self.rim+PRESS
        yield 'palm',18.,-HAND,PRESS

    def solid(self,probe):
        label,r,a,b=probe
        return cyl(2.*r,V(*self.centre)+a*Y,(b-a)*Y)

    def envelope(self):
        x,y,z=self.centre
        return (x-20.,y-HAND,z-20.,x+20.,y+self.rim+PRESS,z+20.)

    def gaps(self,seq):
        # Analytic distance to a closed cylinder along +Y. Use a capsule
        # for the covered jacket and debit half the discrete arc step.
        p=seq-np.array(self.centre)
        radius=np.hypot(p[:,0],p[:,2])
        for label,r,a,b in self.probes():
            axial=np.maximum(0.,np.maximum(a-p[:,1],p[:,1]-b))
            dist=np.hypot(np.maximum(0.,radius-r),axial)
            yield float(min(dist))-3.4-STEP/2.


def controls():
    yield Control('S9150','L01_LoadAdapter','S9150_Red',(-78.35,61.25,39.),6.50)
    for j in range(3):
        tag='S0'+str(j+1)
        yield Control(tag+'_S9400',tag+'_Station','S9400Mushroom',(104.30+126.*j,1.20,59.80),8.20)


def leads():
    ops=list(controls())
    worst=np.full((len(ops),2),np.inf)
    endgap=np.full(len(ops),np.inf)
    for j in range(3):
        for i in (0,1):
            for d in (*GAUGES,17.5,19.5):
                for delta in (-FLOAT,0.,FLOAT):
                    path=deployed(i,j,d,free=FREE[i]+delta)
                    seq=points(path,j)
                    for row,op in enumerate(ops):
                        test=list(op.gaps(seq))
                        worst[row]=np.minimum(worst[row],test)
                        c=op.envelope()
                        for e in boxes(i,path,d,j):
                            gap=max(max(a-b,x-y) for a,b,x,y in zip(e,c[3:],c,e[3:]))
                            endgap[row]=min(gap,endgap[row])
                        if not row and i+j==0 and d==10. and not delta:
                            print('S01 positive nominal to S9150 crown and palm',*np.round(test,3))
    for op,dist,heel in zip(ops,worst,endgap,strict=True):
        print(op.label,'to jackets at crown and palm, then to end boxes',
              *np.round(dist,3),round(heel,3),flush=True)
    assert np.min(worst)>0. and min(endgap)>0.


def access():
    # Work in common row coordinates. Use actual operator recesses and occupied
    # harness geometry wherever their registered boxes approach the probes.
    ops=list(controls())
    allrows=defaultdict(list)
    for row in catalogue():
        allrows[row['Assembly']].append(row)
    loaded={}
    hit=set()
    fixed={}
    moving={}
    closest={}
    for ref,key,f,layer in targets('Deployed'):
        if layer=='Park':
            continue
        if key in ('Power','Control','Inverter'):
            # Independently checked installed card XY extents start at
            # Y20 or Y169. Include any populated projected overhang.
            cards=[r for r in rows(PHYSICAL/key/'Assembly.csv') if r['Population']=='FIT']
            u=min(0.,min(float(r['Left_mm']) for r in cards))
            v=min(0.,min(float(r['Top_mm']) for r in cards))
            if key=='Inverter':
                assert f.v.y==-1. and f.p.y+v>ops[0].envelope()[4]
            else:
                assert f.u.y==1. and f.v.x==-1. and f.p.y+u>ops[1].envelope()[4]
                assert f.p.x+v>ops[0].envelope()[3]
            continue
        data=allrows[key]
        assert data,key
        for k,record in enumerate(data):
            b=frame_box(f,box(record))
            for op in ops:
                if not positive_overlap(b,op.envelope()):
                    continue
                if key not in loaded:
                    full=unwrap(files()[key])
                    parts=full.childShapes() if len(data)>1 else [full]
                    assert len(parts)==len(data)
                    loaded[key]=parts
                s=f.apply(loaded[key][k])
                assert max(abs(p-q) for p,q in zip(b,bounds(s)))<.001,(ref,record['Instance'])
                name=record['Instance']
                crown=ref==op.ref and name==op.body
                if crown:
                    x,y,z=op.centre
                    assert max(abs(u-v) for u,v in zip((b[0],b[1],b[2],b[3],b[5]),
                                                      (x-20.,y,z-20.,x+20.,z+20.)))<.001
                    for dx in (-7.5,7.5):
                        finger=cyl(14.,V(x+dx,y-HAND,z),(HAND+PRESS)*Y)
                        assert intersection(s,finger)>1.
                    moving[op.label]=s
                    hit.add(op.label)
                    continue
                if ref==op.ref and name=='StopGuard':
                    fixed[op.label]=s
                probes=list(op.probes())
                if op.body=='S9400Mushroom':
                    # Schneider XB5AS8442 p2 gives 4.3 total operating
                    # travel. Keep the longer external sweep independently.
                    probes.append(('4.3 comparison',20.,0.,op.rim+4.3))
                for probe in probes:
                    tag=probe[0]
                    if tag=='crown' and ref==op.ref and name=='S9150_Barrel':
                        # The crown telescopes on the same purchased barrel.
                        continue
                    tool=op.solid(probe)
                    assert intersection(s,tool)<1.e-5,(ref,name,op.label,tag)
                    key2=(op.label,tag)
                    closest[key2]=min(closest.get(key2,(1.e6,'')),(s.distToShape(tool)[0],name))
    assert hit=={op.label for op in ops}
    assert len(fixed)==3
    for label,guard in fixed.items():
        # Move the actual tapered crown. Keep the 8.2 overtravel failure.
        assert intersection(shift(moving[label],PRESS*Y),guard)<1.e-5
        assert intersection(shift(moving[label],8.2*Y),guard)>.1
    print('All three side shields reject 8.20 nominal travel.')
    for pair,(gap,part) in sorted(closest.items()):
        print(*pair,'nearest tested feature',part,round(gap,4),flush=True)
    print('All four stop faces reached by both finger probes.')


if __name__=='__main__':
    leads()
    access()
