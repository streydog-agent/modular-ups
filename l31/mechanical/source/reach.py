"""A04. Unconnected 200 mm targets. No assumed safe battery or enclosure."""
from pathlib import Path
import csv
import harness as h
from base import *
import layout
a=Assembly();rows=[]
for j in range(3):
    port=43+86*j
    mid=129+(j-1)*180
    g='Harness'+str(j+1)
    h._plug(a,g,V(port,0,50),90)
    ys=[]
    for side in (-1,1):
        length=sum(e.Length for e in h._stored(side,0))
        x=mid+side*47
        dest=V(port+8*side,-34,50)
        offset=App.Rotation(h.Z,90).multVec(V(131 if side<0 else 114,side*22,0))
        def route(d):
            s=V(x,-d,200)+offset
            return h._bezier(s,s+V(0,110,0),dest-V(0,115,0),dest)
        lo,hi=360,680
        for _ in range(25):
            d=(lo+hi)/2
            if route(d).Length>length:hi=d
            else:lo=d
        front=V(x,-d,200);ys.append(front.y)
        e=route(d)
        radius=h._min_r([e]);err=abs(length-e.Length)
        assert err<.002 and radius>=25,(g,d,err,radius)
        tip=h._clip(a,g,side,front,90)
        assert (tip-e.valueAt(e.FirstParameter)).Length<1e-6
        a.add(g,'200 mm target | fixed length','red' if side<0 else 'dark',h._wire([e]))
        rows.append([j+1,'P' if side<0 else 'N',x,-d,200,length,e.Length,err,radius,-d+8])
    key='Gauge'+str(j+1);y=sum(ys)/2
    a.box(key,'Inert dimensional surrogate','trim',mid-83,y-65,0,166,130,178,5)
    for side,dy in zip((-1,1),ys):
        assert abs(dy-y)<45
        a.cyl(key,'Under-jaw target only','orange' if side<0 else 'blue',mid+side*47,dy+8,178,10,2)
    a.box(key,'Gauge station','case',mid-22,y-46,178,44,24,1,.45)
n,hits=a.check()
assert not hits,hits
print(rows,flush=True)
for state in ['Deployed','Upgrade']:
    _,_,scene=layout.build(state)
    row=[p for p in scene if not p[0].startswith('Harness')]
    for g,name,_,s in a.items:
        for gg,nn,cc,t in row:
            if t.BoundBox.intersect(s.BoundBox):
                assert abs(t.common(s).Volume)<1e-5,(g,name,gg,nn)
    if state=='Deployed':mounted=row+a.items
out=Path(__file__).resolve().parents[1];fn=out/'models'/'L31_Reach.FCStd'
doc=App.newDocument('L31Reach')
doc.Label='L3.1 • Reach only — unconnected 200 mm targets'
groups={}
for i,(g,name,colour,s) in enumerate(mounted):
    if g not in groups:groups[g]=doc.addObject('App::DocumentObjectGroup',g)
    o=doc.addObject('Part::Feature','Graphic')
    o.Shape=s;o.Label=f'{i+1:03d}  {name}';groups[g].addObject(o)
    o.addProperty('App::PropertyString','StudyColor');o.StudyColor=palette[colour]
doc.recompute()
doc.saveAs(str(fn));App.closeDocument(doc.Name)
new=App.openDocument(str(fn))
objects=[o for o in new.Objects if o.isDerivedFrom('Part::Feature')]
assert len(objects)==len(mounted) and all(o.Shape.isValid() for o in objects)
App.closeDocument(new.Name)
with (out/'review'/'Reach.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('Station|Pole|X mm|Y mm|Z mm|Packed cable mm|Extended mm|Length error mm|Sampled min bend mm|Target Y mm'.split('|'))
    for r in rows:w.writerow([round(x,7) if isinstance(x,float) else x for x in r])
print('Reach checks',len(rows),n,'minimum sampled radius',min(r[-2] for r in rows))
