"""Minimum nominal spacings on the actual saved Head assembly."""
from pathlib import Path
import FreeCAD as App
import Part,csv
D=Path(__file__).resolve().parent
doc=App.openDocument(str(D/'Head.FCStd'))
doc.recompute()
def items(group):
    return [(p.Label,p.Shape) for p in doc.getObject(group).Group]
def nearest(title,group,other,mode='all'):
    candidates=[]
    for name,a in group:
        for target,b in other:
            if name==target: continue
            if mode=='distinct' and name[:7]==target[:7]:continue
            r,t=a.BoundBox,b.BoundBox
            bound=max(max(getattr(x,k+'Min')-getattr(y,k+'Max') for x,y in ((r,t),(t,r)))
                      for k in 'XYZ')
            candidates.append((bound,name,target,a,b))
    best=(float('inf'),'', '')
    for bound,name,target,a,b in sorted(candidates,key=lambda p:p[:3]):
        if bound>best[0]+1e-5: break
        best=min(best,(a.distToShape(b)[0],name,target))
    value,u,v=best
    rows.append((title,u,v,round(value,5)))
rows=[]
st=items('Support')
board=items('Board')
ins=items('Insert')
wire=items('Wires')
clamp=[r for r in st if 'strain' in r[0]]
wall=[r for r in st if 'Side wall' in r[0]]
ret=[r for r in items('Controller') if 'isolated clock cassette' not in r[0]]
nearest('insert spacing',ins,ins)
nearest('jacket spacing',wire,wire)
nearest('wire to different insert',wire,ins,'distinct')
nearest('insert to wall',ins,wall)
nearest('wire to wall',wire,wall)
nearest('wire to board',wire,board)
nearest('jacket to clamp groove',wire,clamp)
nearest('insert to retained volumes excluding cassette',ins,ret)
nearest('wire to retained volumes',wire,ret)
nearest('clamp to retained volumes',clamp,ret)
with (D/'Margins.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['comparison','from','to','nominal_mm'])
    w.writerows(rows)
App.closeDocument(doc.Name)
