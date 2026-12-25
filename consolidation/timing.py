"""Differential-pair lengths from actual routed vertices and installed card transforms."""
from pathlib import Path
from math import dist
from itertools import product
import sys,json,csv,heapq
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'boards/clock'))
from screen import edge
read=lambda p:json.loads(p.read_text())
boards={q['id']:q for q in read(root.parent/'boards/review/geometry.json')+read(root/'review/geometry.json')}
def write(file,rows):
    with (root/'review'/file).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def pad(card,ref,net):
    [(x,y)]=[(x,y) for r,num,s,x,y,*_ in boards[card]['pads'] if r==ref and s.lstrip('/')==net]
    return x,y
def length(card,net,a,b):
    graph={}
    for layer,n,x,y,x2,y2,w in boards[card]['tracks']:
        if n.lstrip('/')!=net:continue
        assert layer=='F.Cu'
        for u,v in [((x,y),(x2,y2)),((x2,y2),(x,y))]:graph.setdefault(u,[]).append(v)
    queue=[(0.,pad(card,a,net))]
    dest=pad(card,b,net);visited=set()
    while queue:
        d,u=heapq.heappop(queue)
        if u==dest:return d
        if u in visited:continue
        visited.add(u)
        for v in graph[u]:heapq.heappush(queue,(d+dist(u,v),v))
    raise RuntimeError((card,a,b))
paths=[]
for net,z in [('CLK_A',38.5),('CLK_B',42.5)]:
    x,y=pad('ClockHead','J3801',net)
    master=(-51+y,46+x,10.7)
    x,y=pad('Control','J1801',net);incoming=(8+x,25+y,14)
    x,y=pad('Control','J1802',net);outgoing=(8+x,25+y,14)
    x,y=pad('Tail','J1806',net);tail=(10,18+x,72-y)
    left=(0,24.5,z);right=(86,24.5,z)
    head=length('ClockHead',net,'U3801','J3801')
    tap=length('Control',net,'J1801','J1802')
    stub=length('Control',net,'J1801','U1801')
    term=length('Tail',net,'J1806','R1803')
    for route in ('straight','loom'):
        if route=='loom':
            def run(pos,side):
                # Illustrative waypoints only. No evidence of a supported wire route.
                a=(7 if side==left else 79,17.5,11.5)
                b=(pos[0],17.5,11.5)
                return dist(side,a)+dist(a,b)+dist(b,pos)
            i,o=run(incoming,left),run(outgoing,right)
        else:i,o=dist(incoming,left),dist(outgoing,right)
        vals=dict(signal=net,route=route,head_trace=head,through_trace=tap,rx_stub=stub,tail_trace=term,
                  first=head+dist(master,left)+i,between=tap+o+i,last=tap+o+dist(left,tail)+term)
        paths.append({k:round(v,5) if type(v)==float else v for k,v in vals.items()})
write('ClockLengths.csv',paths)
rows=[]
for n,route,slack,z,c,rs in product((3,14,16),('straight','loom'),(1.,1.25),(108,120,132),(4,12,24),(19,74)):
    first,between,last=[max(p[k] for p in paths if p['route']==route) for k in ('first','between','last')]
    seg=(first,)+(between,)*(n-1)+(last,)
    r=edge(n,tuple(f*slack for f in seg),z,c,rs,True,dt=.0125)
    del r['segment_mm']
    rows.append(dict(route=route,scale=slack,**r))
write('ClockSweep.csv',rows)
for n in (3,14,16):
    for path in ('straight','loom'):
        a=[r['span_ns'] for r in rows if r['stations']==n and r['route']==path]
        print(n,path,len(a),'above 15 ns',sum(x>15 for x in a),'max ns',max(a))
