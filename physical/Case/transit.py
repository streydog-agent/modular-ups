"""Packed upper and lower screens against the actual shelf and case."""
from datum import *
from gauge import box,frame_box,join
from loom import packed,bundle
from clamp import stored
from breakout import mouth
from pan import bowl,lid,shelf
from sources import targets,imported,catalogue
from lead import FLOAT
from loom import FREE
import handwell


def solids(m):
    return {k:bounds(p.shape) for k,p in m.items.items()}


def overlap(s,m,register):
    b=bounds(s)
    for k,t in register.items():
        if positive_overlap(b,t):
            v=m.items[k].shape.common(s).Volume
            if v>1.e-5:
                yield k,round(v,6)


def check(tag,s,m,index):
    faults=list(overlap(s,m,index))
    if faults:
        print(tag,'Hits',faults,flush=True)
    return len(faults)


def maxplug():
    throat,=[r for r in rows(STATION/'Throat.csv') if r['Name']=='Pouch']
    room=tuple(float(throat[a+t]) for t in '01' for a in 'XYZ')
    return block(*frame_box(PACK_PLUG,room))


def sweep_x(s,d=FLOAT):
    # A family of bounding boxes spanning each member's entire slide.
    x,y,z,a,b,c=bounds(s)
    return block(x-d,y,z,a+d,b,c)


@lru_cache(None)
def loose(i):
    body=stored(i).merge(mouth(i,'Packed')[0])
    tight=packed(i).frame()
    return [tight.apply(item.shape) for item in body.items.values()]


def path_clear(s,t,axis,start=-FLOAT,end=FLOAT):
    # Validate candidate surfaces too close for a rigid span box. The
    # distance between bodies translated on one axis can fall by at most
    # the travel. Recursively certify the interval about the midpoint.
    mid=(start+end)*.5
    q=shift(s,mid*axis)
    if intersection(q,t)>1.e-5:
        return False
    d=q.distToShape(t)[0]
    if d>(end-start)*.5+.0001:
        return True
    if d<.0001 or end-start<.0005:
        return False
    return path_clear(s,t,axis,start,mid) and path_clear(s,t,axis,mid,end)


def travel_check(tag,f,s,m,idx):
    b=bounds(f.apply(sweep_x(s)))
    for k,t in idx.items():
        if positive_overlap(b,t) and not path_clear(f.apply(s),m.items[k].shape,f.u):
            print(tag,'slide blocked',k,flush=True)
            return 1
    return 0


def trial(m):
    idx=solids(m)
    n=0
    for i in range(3):
        n+=check('Plug max '+str(i),lane(i).apply(maxplug()),m,idx)
        if i!=1:
            n+=check('Hand '+str(i),handwell.axis(i).apply(handwell.fingers()),m,idx)
    for p in range(2):
        u=packed(p)
        tube=u.path('Run'+str(p),6.8)
        k=Model('Arc')
        tube.line(FLOAT)
        tube.finish(k)
        for i in range(3):
            n+=check('Cable '+str(p)+str(i),lane(i).apply(k.shape),m,idx)
            for j,s in enumerate(loose(p)):
                n+=travel_check('Jaw '+str(p)+str(i)+'-'+str(j),lane(i),s,m,idx)
    assert not n,n
    print('Tops clear, positive and return ±3 mm, with cover and carry',flush=True)


def undersides():
    low=bowl()
    reg=solids(low)
    n=0
    specs=list(catalogue())
    names=set()
    for it,k,f,layer in targets('Packed'):
        if layer!='Stations' or k in ('Power','Control'):
            continue
        for r in specs:
            if r['Assembly']!=k:
                continue
            extents=frame_box(f,box(r))
            if not any(positive_overlap(extents,t) for t in reg.values()):
                continue
            part=imported(k).items[r['Instance']]
            n+=check(it+' '+part.ref,f.apply(part.shape),low,reg)
            names.add(part.ref)
    print('Lower detailed candidates',len(names),flush=True)
    assert not n,n


if __name__=='__main__':
    if '--lower' in sys.argv:
        undersides()
    else:
        trial(shelf().merge(lid(),prefix='Roof_'))
