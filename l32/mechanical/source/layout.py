"""L3 / all modules use their own local coordinates. +X towards J107."""
from base import *
import bank, case, head, dock, harness, inverter

def define(name):
    p=name=='Packed'
    big=name in ('Upgrade','Expansion') or name.startswith('N')
    k=14 if name=='Expansion' else int(name[1:]) if name.startswith('N') else 3
    assert 1<=k<=16 and (name in ('Packed','Deployed','Upgrade','Expansion') or name.startswith('N'))
    a=Assembly()
    head.head(a);dock.right(a,'Head')
    for i in range(1,k+1):dock.source(a,i)
    dock.tail(a)
    if p:
        dock.cover_a(a);dock.cover_b(a);case.storage(a)
    inverter.build(a,big)
    if big:bank.pod(a)
    if not big or name=='Upgrade':harness.build(a,p)
    return a,k

def pose(g,p,k):
    R=App.Rotation()
    source=g.startswith('Source')
    if p:
        if g in ('Head','CoverB'):return App.Placement(V(299,262,6),App.Rotation(V(0,0,1),90))
        if g=='CoverA':d=V(21,6,6)
        elif g=='Tail':d=V(21+86*k,6,6)
        elif source:d=V(21+86*(int(g[6:])-1),6,6)
        elif g=='Inverter':d=V(307,133.5,124)
        elif g.startswith('Harness'):d=V(7,7,125+2*(int(g[-1])-1))
        else:d=V()
    elif g in ('Inverter','Upgrade'):d=V(-80,0,0)
    elif source:d=V(86*(int(g[6:])-1),0,0)
    elif g=='Tail':d=V(86*k,0,0)
    else:d=V()
    return App.Placement(d,R)

def place(s,pl):
    clone=s.copy()
    clone.Placement=pl.multiply(clone.Placement)
    return clone
def build(name):
    a,k=define(name)
    items=[(g,n,c,place(s,pose(g,name=='Packed',k))) for g,n,c,s in a.items]
    return a,k,items

if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:
        a,k,items=build(n)
        print(n,len(items),a.check(items),flush=True)
