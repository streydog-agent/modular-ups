"""Reopen exchange shapes and verify the physical joint combinations."""
from itertools import combinations
from pathlib import Path
import sys
from datums import HERE, anchors, seats, read, INTERCONNECT
from solid import *
from rail import Rail, locks
from shared import exchanges, write_step


def links():
    terminals={e.name:e for e in anchors()}
    # Direct proof by conservation of handed pitches and independent status.
    registered={(face,ref):(y,z,net) for face,ref,net,y,z,_ in seats()}
    rows=read(INTERCONNECT/'Mates.csv')
    count=0
    for row in rows:
        if row['Interface']=='boot' or row['Pin_R']=='dielectric':
            continue
        l='INV' if row['Left']=='INV' else 'B'
        r='Cap' if row['Right']=='Cap' else 'A'
        a,b=row['Pin_L'],row['Pin_R']
        y,z,n=registered[l,a]
        p,q,m=registered[r,b]
        assert (y,z)==(p,q)
        if row['Status']=='contact':
            assert terminals[a].pos[1:]==(y,z)==terminals[b].pos[1:]
            count+=1
        else:
            assert 'NC' in (n,m)
    assert count==42,count
    return count


def clear(m,n):
    bad=list(m.collisions(n))
    assert not bad,(m.name,n.name,bad)


def check_joint(*,exchange=True,write=False):
    print('Checking',links(),'conducting seam encounters',flush=True)
    items=exchanges()
    if exchange:
        write_step(items,write=write)
    for f in ('A','B','Cap'):
        items[f]=Rail(f).build()
    for k in ('station','Key'):
        items[k]=locks(k)
    for name,m in items.items():
        if not exchange or name in ('A','B','Cap','station','Key'):
            assert m.check()==([],[])
    cases=[
        ('INV','A','INVlock','Aguardrear'),
        ('B','A','station'),
        ('B','Cap','Key'),
        ('Aguard','A','Aguardlock','Aguardrear'),
        ('INV','INVguard','INVlock','INVrear'),
        ('Aguard','INVguard','Aguardlock','INVrear'),
    ]
    checked=set()
    for case in cases:
        for a,b in combinations(case,2):
            if (a,b) not in checked:
                clear(items[a],items[b])
                checked.add((a,b))
        print('Seated',*case,flush=True)
    # Wrong use of the short stowed rear bridge gives no lever over either
    # station. A lock screw alone cannot close the independent switch.
    assert bounds(items['INVrear'].shape)[3]<bounds(items['A'].items['S9404_act'].shape)[0]
    # A closed barrier overlaps the remaining central land of the opposite
    # carrier at the nominal stop. It must prevent seating.
    for face,other in (('A','B'),('B','A')):
        closed=Rail(face,opened=False).build()
        assert closed.check()==([],[])
        refused=intersection(closed.items['SlideUpper'].shape,items[other].items['Body'].shape)
        assert refused>5,refused
        print('Closed barrier • refuse',face,round(refused,2),'mm³',flush=True)
    # A reversed receiver collides with a pilot before reaching full depth.
    a=items['A'].items['Body'].shape.copy()
    a.rotate(V(0,124.25,71.25),X,180.)
    r=intersection(items['B'].items['Guide_1'].shape,a)
    assert r>5.,r
    print('Reversed face • refuse',round(r,2),'mm³',flush=True)
    return items


if __name__=='__main__':
    check_joint(write='--write' in sys.argv,exchange='--joint-only' not in sys.argv)
