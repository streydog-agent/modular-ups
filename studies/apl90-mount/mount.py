"""Mounted trial and tab clearance, station frame from source housing. No changes to that assembly."""
from pathlib import Path
import FreeCAD as App,Part,csv
D=Path(__file__).resolve().parent
H=D.parents[1]/'housings/source'
V=App.Vector
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
source=App.openDocument(str(H/'Assembly.FCStd'))
doc=App.newDocument('C502')
sub={}
def add(group,name,body):
    if group not in sub:sub[group]=doc.addObject('App::DocumentObjectGroup',group)
    o=doc.addObject('Part::Feature','Envelope');o.Label=name;o.Shape=body;sub[group].addObject(o)
    assert o.Shape.isValid()
parts={}
for item in csv.DictReader((H/'Inventory.csv').open()):
    tag=item['label'];family=item['group']
    if tag.startswith(('S23 ','S24 ','S25 ')):group='Support'
    elif tag.startswith('C502'):group='Clear' if 'open vent path' in tag else 'Capacitor'
    elif tag.startswith(('Q502 ','Q503 ','D503 ','D504 ','S26 ')):group='Tabs'
    elif tag.startswith('L501 |'):group='Magnetic'
    elif family=='Power' and tag.startswith('Laminate'):group='Board'
    else:continue
    body=source.getObject(item['object']).Shape.copy()
    add(group,tag,body)
pads=[o for o in sub['Support'].Group if o.Label.startswith('S25 ')]
straps=[o for o in sub['Support'].Group if o.Label.startswith('S24 ')]
assert len(pads)==len(straps)==2
for s in straps:
    assert abs(s.Shape.distToShape(sub['Magnetic'].Group[0].Shape)[0]-2.75)<1e-6
    assert s.Shape.common(sub['Clear'].Group[0].Shape).Volume<1e-8
keep=[]
for x in [17.5,33.5,49.5,65.5]:
    # Projection only. Test a 2.70 screw continuing through each nominal board opening.
    path=Part.makeCylinder(1.35,13,V(x,148.01,76))
    hit=sum(path.common(o.Shape).Volume for o in sub['Capacitor'].Group)
    assert hit>0
    keep.append((x,148.01,2.70,round(hit,5),'REJECT projected fastener','HOLD'))
with (D/'TabRisk.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow('x_mm y_mm fastener_mm incursion_mm3 trial release'.split());w.writerows(keep)
doc.recompute();doc.saveAs(str(D/'Mounted.FCStd'))
shape=Part.makeCompound([s.Shape for g in sub.values() for s in g.Group])
shape.exportStep(str(D/'Mounted.step'));reload=Part.read(str(D/'Mounted.step'))
assert reload.isValid() and len(shape.Solids)==len(reload.Solids) and abs(shape.Volume-reload.Volume)<.01
print('Mounted detail',len(shape.Solids),'solids')
