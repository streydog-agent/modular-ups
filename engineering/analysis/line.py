"""Nonuniform clock lengths. Derived straight-line lower bounds, before service bends."""
import sys,csv
from pathlib import Path
from itertools import product
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]/'boards/clock'))
from screen import edge
rows=[]
for n,slack,z,c,rs in product([3,14,16],[1,1.25],[108,120,132],[4,12,24],[19,74]):
    seg=tuple(x*slack for x in [222.1]+[222.7]*(n-1)+[111.1])
    r=edge(n,seg,z,c,rs,True,dt=.0125)
    r['segment_mm']=' '.join('%.3f'%x for x in seg)
    rows.append(dict(scale=slack,**r))
with (out/'InstalledLine.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    w.writeheader();w.writerows(rows)
for n in (3,14,16):
    a=[r['span_ns'] for r in rows if r['stations']==n]
    print(n,len(a),sum(t>15 for t in a),max(a))
