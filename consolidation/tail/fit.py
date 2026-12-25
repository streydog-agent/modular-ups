"""Install the combined cap in the unchanged shell. Uses the KiCad-derived geometry."""
import json,sys,csv,os
from pathlib import Path
D=Path(__file__).resolve().parent
os.chdir(D)
sys.path.insert(0,str(D.parents[1]/'l32/mechanical/source'))
from base import App, Part, V, Assembly, palette
import FreeCADGui as Gui, dock, MeshPart
Gui.showMainWindow()
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
old=Assembly();dock.tail(old)
a=Assembly()
for g,label,c,s in old.items:
    if label.startswith(('J1803 | clock termination','Clock | passive','H04 | Passive','Passive CAN','Passive HEALTH','Passive DOCK')):continue
    a.add('Housing' if label.startswith('H04') else 'Dock',label,c,s)
plate=next(b for b in json.loads(Path('../review/geometry.json').read_text()) if b['id']=='Tail')
assert plate['w']==56 and plate['h']==40 and len(plate['outline'])==4
pcb=Part.makeBox(1.6,56,40,V(8.4,18,32))
pads=[];checks=[]
for ref,num,net,u,v,w,d,r,angle,hole,layers in plate['pads']:
    y,z=18+u,72-v
    if hole:
        pcb=pcb.cut(Part.makeCylinder(hole/2,2,V(8.2,y,z),V(1,0,0)))
        pin=Part.makeCylinder(.20,2.8,V(7.4,y,z),V(1,0,0))
        pads.append((ref+'.'+num+' lead','metal',pin))
        if ref.startswith('J'):
            pads.append((ref+'.'+num+' wire entry','blue',Part.makeCylinder(.75,3,V(10.2,y,z),V(1,0,0))))
            before=min(pin.distToShape(s)[0] for g,l,c,s in a.items if g in ('Housing','Dock'))
            checks.append((ref,num,net,y,z,round(before,4)))
        ring=Part.makeCylinder(min(w,d)*.49,.06,V(10,y,z),V(1,0,0))
        ring=ring.cut(Part.makeCylinder(hole/2,.2,V(9.99,y,z),V(1,0,0)))
        pads.append((ref+'.'+num+' land','gold',ring))
    else:
        if round(angle)%180:w,d=d,w
        pads.append((ref+'.'+num+' land','gold',Part.makeBox(.06,w,d,V(10,y-w/2,z-d/2))))
a.add('Tail','Laminate','pcb',pcb)
for r in plate['parts']:
    ref=r['ref']
    if not ref.startswith('R'):continue
    u,v=r['origin']
    w,d,t=(2.5,5,.7) if '2010' in r['package'] else (1.25,2,.55)
    a.box('Tail',ref+'  '+r['value'],'ink',10.06,18+u-w/2,72-v-d/2,t,w,d)
for ref,c,s in pads:a.add('Tail',ref,c,s)
# Four provisional insulating clips at dry perimeter lanes. Split the front retainers
# from the seats so the board can be installed in the +X aperture with the lid off.
for y in (31,65):
    for z in (32,72):
        upper=z==72
        mark=f'{y} / {z}'
        a.box('Supports','Seat '+mark,'trim',6,y,z-1.5 if upper else z,2.4,5,1.5)
        a.box('Supports','Guide '+mark,'blue',6,y,z+.15 if upper else z-1.65,5.1,5,1.5)
        a.box('Supports','Retainer '+mark,'blue',10.15,y,z-1 if upper else z,.95,5,1.)
trials,hits=a.check()
assert not hits,hits
doc=App.newDocument('CombinedTail')
doc.Label='Coded end cap   /   H04 + clock   •   unpowered study'
parents={};mesh=[]
for g,n,c,s in a.items:
    if g not in parents:parents[g]=doc.addObject('App::Part',g)
    f=doc.addObject('Part::Feature','Item');parents[g].addObject(f)
    f.Label=n;f.Shape=s
    f.addProperty('App::PropertyString','Status','Study').Status='Engineering envelope only. No build or energization.'
    vo=f.ViewObject
    vo.ShapeColor=tuple(int(palette[c][i:i+2],16)/255 for i in (0,2,4))
    vo.DisplayMode='Shaded';vo.LineWidth=1.
    xyz,tri=MeshPart.meshFromShape(Shape=s,LinearDeflection=.05,AngularDeflection=.23,Relative=False).Topology
    mesh.append(dict(group='Tail',card=g,ref=n,color=palette[c],points=[list(v) for v in xyz],faces=tri))
parents['Housing'].Visibility=False
doc.recompute()
view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll()
doc.saveAs(str(D/'Tail.FCStd'))
block=Part.Compound([s for _,_,_,s in a.items])
block.exportStep(str(D/'Tail.step'))
App.closeDocument(doc.Name)
doc=App.openDocument(str(D/'Tail.FCStd'))
assert sum(o.TypeId=='Part::Feature' for o in doc.Objects)==len(mesh)
assert len(Part.read(str(D/'Tail.step')).Solids)==len(block.Solids)
App.closeDocument(doc.Name)
Path('mesh.json').write_text(json.dumps(mesh,separators=(',',':')))
with open('Leads.csv','w') as f:
    wr=csv.writer(f,lineterminator='\n');wr.writerow(['ref','pin','net','Y_mm','Z_mm','min_to_housing_or_dock_mm']);wr.writerows(checks)
print(len(a.items),trials,'candidates',len(hits),'hits, min entry clearance',min(row[-1] for row in checks),flush=True)
