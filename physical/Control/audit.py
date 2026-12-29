"""Inspect the native board for unnecessary knees, short legs and turns."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter,defaultdict
from itertools import combinations
import math
from pathlib import Path

from substrate import k,F,B,I,V5,V3,GND,point,box


PRIMARY={GND,V3,V5,'BUCK_12','FAN12','V5','V3V3','V12_LOCAL'}


def inside(p,a,b):
    x,y=p
    u,v=a
    w,z=b
    return (min(u,w)<=x<=max(u,w) and min(v,z)<=y<=max(v,z) and
            abs((x-u)*(z-v)-(y-v)*(w-u))<1e-6)


def heading(x,y):
    return round(math.atan2(y,x)*4/math.pi)%8


def turn(a,b,c):
    i=heading(b[0]-a[0],b[1]-a[1])
    j=heading(c[0]-b[0],c[1]-b[1])
    return (j-i+4)%8-4


def graph(lines):
    """Split at all actual T-junctions before classifying elbows."""
    vertices={p for edge in lines for p in edge}
    adj=defaultdict(set)
    for a,b in lines:
        sites=sorted(p for p in vertices if inside(p,a,b))
        for s,t in zip(sites,sites[1:]):
            adj[s].add(t)
            adj[t].add(s)
    return adj


def angles(pcb):
    pads=defaultdict(list)
    for fp in pcb.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNumber():
                pads[pad.GetNetname(),fp.GetLayer()].append(box(pad.GetBoundingBox()))
    vias=defaultdict(list)
    traces=defaultdict(list)
    lengths=Counter()
    count=Counter()
    for t in pcb.GetTracks():
        name=t.GetNetname()
        if isinstance(t,k.PCB_VIA):
            vias[name].append((*point(t.GetPosition()),t.GetWidth(F)/2e6))
            continue
        key=name,t.GetLayer()
        a,b=point(t.GetStart()),point(t.GetEnd())
        dx,dy=abs(a[0]-b[0]),abs(a[1]-b[1])
        assert min(dx,dy,abs(dx-dy))<1e-5,(a,b)
        lengths[key]+=math.dist(a,b)
        traces[key].append((a,b))
    issues=defaultdict(list)
    for (net,layer),lines in traces.items():
        group=net.rsplit('/',1)[-1],pcb.GetLayerName(layer)
        adj=graph(lines)
        def covered(p):
            x,y=p
            return (any(l<=x<=r and t<=y<=b for l,t,r,b in pads[net,layer]) or
                    any(math.hypot(x-u,y-v)<=r for u,v,r in vias[net]))
        bend={}
        for v,neighbors in sorted(adj.items()):
            if len(neighbors)<2 or covered(v):
                continue
            if len(neighbors)>2:
                for a,b in combinations(neighbors,2):
                    if abs(turn(a,v,b))>2:
                        issues['acute joins'].append((*group,v,a,b))
                continue
            a,b=sorted(neighbors)
            t=turn(a,v,b)
            if not t:
                continue
            bend[v]=(a,b)
            count['exposed bends']+=1
            if abs(t)>=2:
                issues['square or acute bends'].append((*group,v,a,b))
        for v,(a,b) in sorted(bend.items()):
            for u in (a,b):
                if u in bend and u<v:
                    d=math.dist(u,v)
                    if d<.40:
                        issues['interior legs below 0.4 mm'].append((*group,u,v,round(d,3)))
            if a not in bend or b not in bend:
                continue
            p,=adj[a]-{v}
            q,=adj[b]-{v}
            x,y,z=turn(p,a,v),turn(a,v,b),turn(v,b,q)
            if x*y<0 and y*z<0 and math.dist(a,v)+math.dist(v,b)<=3.0:
                issues['three alternating turns in 3 mm'].append((*group,a,v,b))
    count['vias']=sum(map(len,vias.values()))
    count['signal vias']=sum(len(holes) for net,holes in vias.items() if net.rsplit('/',1)[-1] not in PRIMARY)
    count['segments']=sum(map(len,traces.values()))
    count['mm']=round(sum(lengths.values()),2)
    for layer in (F,B,I):
        count[pcb.GetLayerName(layer)+' mm']=round(sum(s for (n,l),s in lengths.items() if layer==l),2)
    for name in ('square or acute bends','acute joins','interior legs below 0.4 mm','three alternating turns in 3 mm'):
        count[name]=len(issues[name])
    return dict(count),issues


if __name__=='__main__':
    arg=ArgumentParser(description=__doc__)
    arg.add_argument('board',type=Path)
    arg.add_argument('--detail',type=int,default=0)
    a=arg.parse_args()
    pcb=k.LoadBoard(str(a.board.resolve()))
    summary,items=angles(pcb)
    print(summary)
    for key,rows in items.items():
        if a.detail:
            print(key)
            for row in rows[:a.detail]:
                print(*row)
