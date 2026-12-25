"""Cross-check KiCad user-drawing boxes against L3.1 FreeCAD source solids."""
import os,sys,csv
from pathlib import Path
from math import isclose
from itertools import combinations
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'../mechanical/source')
from base import Assembly,Part,V
import dock
a=Assembly();dock._routing(a,'Reference')
hardware={n:s for _,n,_,s in a.items}
def feature(name,suffix):
    return hardware[name+' | '+suffix]
def val(name,suffix):
    return feature(name,suffix).optimalBoundingBox(False,False)
def same(x,y):assert isclose(x,y,abs_tol=.0001),(x,y)
def table(n,h,r):
    with open(n+'.csv','w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(h.split('|'));w.writerows(r)
last=None
stack=[]
shapes={}
for name in ('M02P','M02N','M03'):
    front=val(name,'Low profile keepout')
    back=val(name,'Component keepout')
    core=val(name,'Daughtercard')
    same(core.XLength,32);same(core.YLength,1.2);same(core.ZLength,62)
    same(core.YMin,front.YMax);same(core.YMax,back.YMin);same(front.YLength,1.5)
    same(back.YLength,3.5 if name=='M03' else 3.8)
    gap=0 if last is None else front.YMin-last[1]
    if last is not None:same(core.YMin-last[0],7.5);same(gap,1.0)
    last=(core.YMin,back.YMax)
    stack.append([name,round(core.YMin,2),1.2,1.5,round(back.YLength,3),round(gap,2) if gap else ''])
    shapes[name]=feature(name,'Component keepout')
stage=feature('M05','stage to top spreader study')
dims=stage.optimalBoundingBox(False,False)
same(dims.XLength,68);same(dims.YLength,27);same(dims.ZLength,81.4)
shapes['M05+M11']=stage
table('stack','Card|Y datum mm|Board mm|Front mm|Back mm|Gap to prior mm',stack)
placed=Assembly()
from collections import defaultdict
by=defaultdict(list)
with open('allocation.csv') as f:
    for item in csv.DictReader(f):
        if not item['Study']:continue
        name=item['Study'];part=item['Reference']
        x,y,w,h,t=[float(item[k]) for k in ('X mm','Y mm','Width mm','Depth mm','Max or trial height mm')]
        solid=shapes[name]
        limits=solid.optimalBoundingBox(False,False)
        if name=='M05+M11':xyz=(x,y,0);size=(w,h,t)
        else:xyz=(x,0,62-y-h);size=(w,t,h)
        pt=V(limits.XMin,limits.YMin,limits.ZMin)+V(*xyz)
        q=Part.makeBox(*size,pt)
        outside=q.cut(solid).Volume
        assert outside<1e-5,(part,outside)
        placed.add(name,part,'ink',q)
        by[name].append((part,x,y,w,h))
assert len(placed.items)==152 and not placed.check()[1]
print('All 152 projected package boxes fit their FreeCAD reservations. No solid intersections.')
conflicts=[];margins=[]
for name,items in by.items():
    gaps=[]
    for (r,x,y,w,h),(s,u,v,i,j) in combinations(items,2):
        gx=round(max(u-x-w,x-u-i),4);gy=round(max(v-y-h,y-v-j),4)
        gaps.append(max(gx,gy))
        if max(gx,gy)<.5:
            conflicts.append([name,r,s,gx,gy])
    margins.append([name,len(items),min(gaps),sum(g<.5 for g in gaps),sum(g<.6 for g in gaps),sum(g<1 for g in gaps)])
table('sensitivity','Bay|Boxes|Min rectangle gap mm|Pairs below 0.5 mm|Pairs below 0.6 mm|Pairs below 1.0 mm',margins)
assert not conflicts
table('crowding','Bay|First|Second|X signed gap mm|Y signed gap mm',conflicts)
print('Conflicts with a further 0.25 mm around each box',len(conflicts))
print('This exercise excludes routing, insulation certification and all unallocated parts.')
