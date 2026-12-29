"""Extract point-to-point copper lengths from the filled native board."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
import heapq
import io
from itertools import combinations
import math
from pathlib import Path

from substrate import k,F,I,B,LAYERS,HERE,point,pt
import stack


# Positive directions are signal flow except that both tap distances are
# measured from J1801. Probe columns measure a separate stub off this route.
CASES = """
CLK_A       J1801.2   J1802.2   U1801.12
CLK_B       J1801.3   J1802.3   U1801.11
CLK_A       J1801.2   U1801.12
CLK_B       J1801.3   U1801.11
TX_Y        U1801.9   J7411.1
TX_Z        U1801.10  J7412.1
CANH        U707.7    J7403.1
CANL        U707.6    J7402.1
CLK_D       U1802.69  U1801.5   TP1807.1
CLK_DE      U1802.68  U1801.4   TP1806.1
CLK_RX      U1801.2   U1802.7   TP1805.1
SYNC_GATE   U1802.51  R1801.1   R1936.1
SYNCIN      R1801.2   J675.1    TP1940.1
SYNCOUT     J681.1    U1807.1
CLK_FB      U1807.6   U1802.8   TP1941.1
CMD_DIG     R8223.2   J676.1    TP1948.1
CMD_DIG     U1802.67  J676.1    TP1948.1
PWM_AND     U1802.84  R8223.1   TP1946.1
EN_PWM      U1802.60  J673.1    TP1945.1
XO_100M     X1801.3   U1802.3
OSC_IN      X701.3    U701.5
FDCAN_TX    U701.46   U707.1    TP7409.1
FDCAN_RX    U707.4    U701.45   TP7407.1
SCLK_P      U701.19   U1802.97  TP7541.1
STATUS_P    U1802.99  U701.20   TP7543.1
DIN_P       U701.21   U1802.98  TP7544.1
CS_N_P      U701.24   U1802.96  TP7542.1
CMD_FRESH   U701.44   U1802.30
WD_KICK     U701.43   U1802.29  TP7307.1
FPGA_SAFE_KICK U1802.39 U1859.1 TP1889.1
OUTPUT_DISABLE U1880.8 U711.1   TP1854.1
OUTPUT_DISABLE U1880.8 U711.19  TP1854.1
SNS_HI      TP8401.1  R8401.1
SNS_LO      TP8402.1  R8402.1
MAIN_P      R8401.2   U8401.8   C8400.1
MAIN_N      R8402.2   U8401.1   C8400.2
OUT_KP      TP1203.1  R530.1
OUT_KN      TP1202.1  R531.1
BR_IN_P     R530.2    U505.8    C530.1
BR_IN_N     R531.2    U505.1    C530.2
POST_I      U8401.5   R721.1    TP8407.1
POST_ADC    R721.2    U701.10   TP8408.1
BR_I        U505.5    R723.1    TP1211.1
BR_ADC      R723.2    U701.22   TP1224.1
PACK_DAC    U701.18   R541.1    TP8403.1
PACK_SET    R541.2    U531.4    TP8405.1
SET_ADC     R722.2    U701.17   TP8406.1
END_ADC     R90101.2  U701.11   C9012.1
"""
KEYS=[s.split() for s in CASES.splitlines() if s]
C_MM_PS=.299792458
Z=[0.]
for separation in stack.sheet_spacing():
    Z.append(Z[-1]+separation)
Z=dict(zip(LAYERS,Z))


def nearest(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    w=((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)
    if w<=0:return a
    if w>=1:return b
    return round(a[0]+dx*w,6),round(a[1]+dy*w,6)


def crossing(a,b,c,d):
    """Interior same-net crossings need no vertex in the KiCad file."""
    x,y=b[0]-a[0],b[1]-a[1]
    s,t=d[0]-c[0],d[1]-c[1]
    denominator=x*t-s*y
    if abs(denominator)<1.e-9:return None
    u,v=c[0]-a[0],c[1]-a[1]
    p=(u*t-s*v)/denominator
    q=(u*y-x*v)/denominator
    if 0<p<1 and 0<q<1:
        return round(a[0]+p*x,6),round(a[1]+p*y,6)
    return None


def delay_factor(layer,width):
    """Nominal ps/mm. No IC, discontinuity, connector or cable delay."""
    if layer in (F,B):
        er=4.1
        eff=(er+1)/2+(er-1)/2/math.sqrt(1+12*stack.INSULATOR[0]/width)
    else:
        eff=4.25
    return math.sqrt(eff)/C_MM_PS


class Geometry:
    """Split traces at real junctions and attach pin and via centres."""
    def __init__(self,pcb):
        self.traces=defaultdict(list)
        self.holes=defaultdict(dict)
        self.pads=defaultdict(dict)
        for t in pcb.GetTracks():
            n=t.GetNetname().rsplit('/',1)[-1]
            if isinstance(t,k.PCB_VIA):
                self.holes[n][point(t.GetPosition())]=t.GetWidth(F)/2.e6
            else:
                self.traces[n].append((t.GetLayer(),point(t.GetStart()),point(t.GetEnd()),t.GetWidth()/1.e6))
        for f in pcb.GetFootprints():
            for p in f.Pads():
                n=p.GetNetname().rsplit('/',1)[-1]
                if n and p.GetNumber():
                    key=f.GetReference()+'.'+p.GetNumber()
                    self.pads[n][key]=p

    def graph(self,n):
        graph=defaultdict(dict)
        contacts={}
        def join(a,b,kind,dist,factor):
            if a==b:return
            graph[a][b]=graph[b][a]=(dist,kind,factor*dist)
        traces=self.traces[n]
        vertices=defaultdict(set)
        layers=defaultdict(set)
        for l,a,b,w in traces:
            vertices[l].update((a,b))
        for (l,a,b,w),(j,c,d,s) in combinations(traces,2):
            if j==l and (hit:=crossing(a,b,c,d)) is not None:
                vertices[l].add(hit)
        for name,pad in self.pads[n].items():
            a=point(pad.GetPosition())
            # Control is single sided. On Power, two tap resistors are on B.Cu.
            assert pad.GetAttribute()==k.PAD_ATTRIB_SMD
            side=pad.GetParentFootprint().GetLayer()
            assert side in (F,B)
            contacts[name]=(side,*a)
            vertices[side].add(a)
        for l,a,b,w in traces:
            sites={a,b}
            for v in vertices[l]:
                if math.dist(v,nearest(v,a,b))<1.e-6:
                    sites.add(v)
            for v,r in self.holes[n].items():
                q=nearest(v,a,b)
                d=math.dist(q,v)
                if d<r:
                    sites.add(q)
                    layers[v].add(l)
                    join((l,*q),(l,*v),'Offset',d,delay_factor(l,w))
            if l in (F,B):
                for name,pad in self.pads[n].items():
                    if contacts[name][0]!=l:continue
                    c=contacts[name][1:]
                    q=nearest(c,a,b)
                    if pad.HitTest(pt(*q)):
                        sites.add(q)
                        join(contacts[name],(l,*q),'Offset',math.dist(c,q),delay_factor(l,w))
            ordered=sorted(sites,key=lambda p:math.dist(a,p))
            for v,u in zip(ordered,ordered[1:]):
                join((l,*v),(l,*u),l,math.dist(v,u),delay_factor(l,w))
        for v,ends in layers.items():
            for i,j in combinations(sorted(ends),2):
                join((i,*v),(j,*v),'Barrel',abs(Z[i]-Z[j]),delay_factor(I,0))
        return graph,contacts

    def measure(self,net,source,sink,tap=''):
        graph,nodes=self.graph(net)
        dest=nodes[sink]
        lengths,delay,path=shortest(graph,nodes[source],{dest})
        stub=sum(shortest(graph,nodes[tap],path)[0].values()) if tap else 0.
        count=sum(u[0]!=v[0] for u,v in zip(path,path[1:]))
        return [net,source,sink,tap,count]+[
            round(x,6) for x in (*[lengths[l] for l in (F,I,B,'Offset','Barrel')],
                                sum(lengths.values()),stub,delay)]


def shortest(graph,source,dests):
    todo=[(0.,source)]
    visited=set()
    best={source:0.}
    prev={}
    while todo:
        cost,v=heapq.heappop(todo)
        if v in visited:continue
        visited.add(v)
        if v in dests:
            path=[v]
            lengths=Counter()
            delay=0.
            while v!=source:
                u=prev[v]
                distance,kind,ps=graph[v][u]
                lengths[kind]+=distance
                delay+=ps
                path.append(u)
                v=u
            return lengths,delay,path[::-1]
        for u,(d,kind,t) in graph[v].items():
            if cost+d<best.get(u,math.inf)-1.e-9:
                prev[u]=v
                best[u]=cost+d
                heapq.heappush(todo,(cost+d,u))
    raise ValueError(('Path not found',source,dests))


def report(pcb):
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow('Net From To Tap Changes F_mm In3_mm B_mm Offset_mm Barrel_mm Total_mm Tap_mm Nominal_ps'.split())
    g=Geometry(pcb)
    for case in KEYS:
        writer.writerow(g.measure(*case))
    return stream.getvalue()


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--board',type=Path,default=HERE/'Control.kicad_pcb')
    ap.add_argument('--write',action='store_true')
    ap.add_argument('--show',action='store_true')
    args=ap.parse_args()
    pcb=k.LoadBoard(str(args.board.resolve()))
    table=report(pcb)
    dest=HERE/'Review'/'Paths.csv'
    if args.show:
        print(table,end='')
        return
    if args.write:
        dest.write_text(table)
    assert dest.read_text()==table,dest


if __name__=='__main__':
    main()
