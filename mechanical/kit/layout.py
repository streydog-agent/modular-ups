"""Position kit units in their packed and deployed poses."""
from base import App,V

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
