"""FreeCAD TechDraw projections and discrete ideal axial approach checks."""
from pathlib import Path
import os,sys,json,csv
os.chdir(Path(__file__).parent)
sys.path.append('/usr/lib/freecad/lib')
import FreeCAD as App,Part,TechDraw
V=App.Vector
def paths(shape,direction,fn):
    print("projecting",direction,shape.BoundBox)
    lines=TechDraw.projectEx(shape,V(*direction))[:5]
    print(direction,[len(v.Edges) for v in lines])
    return [[fn(p) for p in edge.discretize(Deflection=.05)] for part in lines for edge in part.Edges if edge.Length>1e-6]
def fetch(n):return Part.read(str(Path('step/'+n+'.step').resolve()))
head=fetch('Head');module=fetch('Module');cap=fetch('EndCap')
second=module.copy();second.translate(V(156,0,0))
assembly=fetch('DockStudy')
allviews={
 'front':paths(assembly,(0,-1,0),lambda p:(p.y,-p.x)),
 'mfront':paths(module,(0,-1,0),lambda p:(p.y-228,-p.x)),
 'B':paths(module,(1,0,0),lambda p:(-p.y,p.x)),
 'A':paths(module,(-1,0,0),lambda p:(260+p.y,-p.x)),
 'top':paths(module,(0,0,1),lambda p:(p.x-228,p.y))}
Path('build/views.json').write_text(json.dumps(allviews))
with open('approach_results.csv','w') as f:
    w=csv.writer(f);w.writerow(['Seam','Extra opening mm','Shoulder interval mm','Positive AABB pairs','Common volume mm3'])
    for i,(left,right) in enumerate([(head,module),(module,second),(second,cap)]):
        for gap in [32,12,10,8,6,4,2,1,.5,0]:
            x=right.copy();x.translate(V(gap,0,0));v=0;n=0;parts=x.Solids
            for a in left.Solids:
                ba=a.BoundBox
                for b in parts:
                    bb=b.BoundBox
                    if min(min(getattr(ba,k+'Max'),getattr(bb,k+'Max'))-max(getattr(ba,k+'Min'),getattr(bb,k+'Min')) for k in 'XYZ')<1e-5:continue
                    n+=1;v+=a.common(b).Volume
            w.writerow([['J106 to A','B to A','B to J107'][i],gap,gap+12,n,round(v,6)])
            assert v<1e-5
