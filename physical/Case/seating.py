"""Transport restraint interference and controlled slide checks."""
from datum import *
from loom import packed
from clamp import stored
from breakout import mouth
from nests import cradles
from lead import FLOAT
from loom import FREE
from pan import shelf,lid,bowl
from sources import imported
from transit import check,solids


def sweep(a):
    x,y,z,b,c,d=bounds(a)
    return block(x-FLOAT,y,z,b+FLOAT,c,d)


def verify():
    m=cradles()
    assert not m.strict()
    assert m.check()==([],[])
    boxes=solids(m)
    fail=[]
    for i in (0,1):
        u=packed(i,free=FREE[i]+FLOAT)
        a=Model('Arc')
        u.path('Run',6.8).finish(a)
        if check('Jacket'+str(i),a.shape,m,boxes): fail.append('Jacket')
        plug=stored(i).merge(mouth(i,'Packed')[0])
        base=packed(i).frame()
        for k,p in plug.items.items():
            s=base.apply(p.shape)
            envelope=bounds(sweep(s))
            test=Model('Close')
            test.items={name:g for name,g in m.items.items() if positive_overlap(envelope,boxes[name])}
            if not test.items:
                continue
            for shift_x in (-FLOAT,0.,FLOAT):
                if check(('Jaw',i,k,shift_x),shift(s,shift_x*X),test,solids(test)):
                    fail.append(k)
    for name in ('Plug','LeadGuard'):
        trial=imported(name)
        for k,p in trial.items.items():
            if check((name,k),PACK_PLUG.apply(p.shape),m,boxes):
                fail.append(k)
    # Preserve the station-writer's entire raised-head and retained pin
    # allowance on both sides, beyond the visible parked screws.
    for r in rows(STATION/'Throat.csv'):
        if r['Frame']=='Plug' and r['Name'] in ('BootLock1','BootLock2'):
            b=block(*(float(r[c+d]) for d in '01' for c in 'XYZ'))
            if check(r['Name'],PACK_PLUG.apply(b),m,boxes):
                fail.append(r['Name'])
    print('Before frame',fail,flush=True)
    outside=shelf().merge(lid(),prefix='Roof_').merge(bowl(),prefix='Base_')
    idx=solids(outside)
    for i in range(3):
        for k,p in m.items.items():
            if check(('Lane',i,k),lane(i).apply(p.shape),outside,idx):
                fail.append(k)
    assert not fail,fail
    print('Restraints clear both rigid extremes, crown stroke and all three bays')


if __name__=='__main__':
    verify()
