"""Head harness length alternative. Reuse the existing nominal line model."""
from pathlib import Path
from math import dist
from itertools import product
import csv,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'boards/clock'))
from screen import edge

def save(name,rows):
    with (D/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
leads={r['net']:r for r in csv.DictReader((D/'Leads.csv').open())}
paths=[]
for r in csv.DictReader((D.parent/'review/ClockLengths.csv').open()):
    tag=r['signal']
    p=leads[tag]
    start=tuple(float(p[t]) for t in ['x','y','surface_z'])
    face=(0,24.5,38.5 if tag=='CLK_A' else 42.5)
    baseline=dist(start,face)
    eco=float(p['pad_to_boundary_mm'])+4
    paths.append(dict(net=tag,route=r['route'],board_trace=r['head_trace'],
                      original_to_face=round(baseline,4),alternative_to_face=round(eco,4),
                      added_mm=round(eco-baseline,4),first=round(float(r['first'])+eco-baseline,4),
                      between=float(r['between']),last=float(r['last'])))
save('TimingPaths.csv',paths)
sweep=[]
for n,route,scale,z,c,rs in product((3,14,16),('straight','loom'),(1.,1.25),(108,120,132),(4,12,24),(19,74)):
    a,b,t=[max(p[k] for p in paths if p['route']==route) for k in ('first','between','last')]
    seg=(a,)+(b,)*(n-1)+(t,)
    r=edge(n,tuple(f*scale for f in seg),z,c,rs,True,dt=.0125)
    del r['segment_mm']
    sweep.append(dict(route=route,scale=scale,**r))
save('Sweep.csv',sweep)
for n in (3,14,16):
    vals=[r['span_ns'] for r in sweep if r['stations']==n]
    print(n,len(vals),max(vals),sum(t>15 for t in vals))
