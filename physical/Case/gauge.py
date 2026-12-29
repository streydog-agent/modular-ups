"""Fast independent packaging screens. Use the full model for clamp contacts."""
from itertools import product
from datum import *
from sources import imported,targets
from loom import packed,deployed,bundle
from clamp import stored
from breakout import mouth
from pan import bowl,lid,shelf,ROOT


def box(r):
    return tuple(float(r[a+t+'_mm']) for t in '01' for a in 'XYZ')


def frame_box(f,b):
    points=[f.move(pt) for pt in product(*zip(b,b[3:]))]
    return tuple(fn(p[n] for p in points) for fn in (min,max) for n in range(3))


def join(boxes):
    return tuple((min if n<3 else max)(t[n] for t in boxes) for n in range(6))


def contained(a,b):
    return all(v>=l-1.e-5 and w<=h+1.e-5 for v,w,l,h in zip(a,a[3:],b,b[3:]))


def case_limits():
    reserve,=[r for r in rows(PHYSICAL/'Load'/'Reservations.csv') if r['Region']=='Case exclusion']
    assert RESERVE==box(reserve)
    chamber=frame_box(LOAD,RESERVE)
    bottom=(2.5,2.5,1.70,L-2.5,D-2.5,SHELF)
    assert contained(chamber,bottom)
    throat,=[r for r in rows(STATION/'Throat.csv') if r['Name']=='Pouch']
    room=tuple(float(throat[a+t]) for t in '01' for a in 'XYZ')
    assert contained(room,(-43.6,71.4,-17.9,6.45,106.8,10.968))
    print('Load reserve',chamber)
    print('Floating plug',frame_box(PACK_PLUG,room))
    return chamber,room


def stations():
    from sources import catalogue
    records=list(catalogue())
    boxes=[]
    for it,k,f,layer in targets('Packed'):
        if layer!='Stations':
            continue
        if k in ('Power','Control'):
            continue
        found=[r for r in records if r['Assembly']==k]
        assert found,k
        boxes.extend(frame_box(f,box(r)) for r in found)
    b=join(boxes)
    print('Station outer hardware',b)
    assert contained(b,(2.5,2.5,1.7,L-2.5,208.1,SHELF))
    return b


def clearance(a,b):
    if positive_overlap(bounds(a),bounds(b)):
        v=a.common(b).Volume
        assert v<1.e-5,v
    return a.distToShape(b)[0]


def lanecheck(room):
    m=Model('One lane')
    fitted=block(*frame_box(PACK_PLUG,room))
    m.add('FloatingPlug','Plug with cap, loose screws',fitted)
    for i,pole in enumerate('PN'):
        u=packed(i)
        assert min(r for _,_,r,s,_,_ in u.segments if s is not None)>=42.
        lead=bundle('Packed',i,cores=False)[0]
        clip=stored(i).merge(mouth(i,'Packed')[0])
        m.add('L'+pole,pole,lead.shape)
        m.add('J'+pole,pole,u.frame().apply(clip.shape))
    assert m.check()==([],[])
    b=dim(m.shape)
    assert contained(b,(0.,0.,0.,416.,115.,32.)),b
    print('Packed lane bounds',b,'free jacket gap',clearance(m.items['LP'].shape,m.items['LN'].shape))
    shell=lid()
    assert not shell.strict()
    for i in range(3):
        unit=Model('Transit').merge(m,basis=lane(i).basis())
        assert not list(unit.collisions(shell))
        assert contained(dim(unit.shape),(1.2,1.2,TRAY,L-1.2,D-1.2,H-1.2))
    return m


def travel():
    pan=bowl().merge(lid()).merge(shelf())
    issues=pan.strict()
    assert not issues,issues
    assert pan.check()==([],[])
    print('Rigid body',dim(pan.shape))
    assert dim(pan.shape)==(0.,0.,ROOT,L,D,H)
    assert (L+3.)*(D+3.)*(H-ROOT+3.)<20.e6
    assert 427.*358.*131.>20.e6
    print('Historical rejected +1 Z',427.*358.*131./1.e6,'L')


if __name__=='__main__':
    chamber,room=case_limits()
    stations()
    lanecheck(room)
    travel()
