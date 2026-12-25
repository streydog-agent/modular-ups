"""Combine the PCB positions with the actual Open CASCADE L3.2 solids."""
import os,sys,json,csv
from pathlib import Path
D=Path(__file__).resolve().parent
os.chdir(D)
sys.path.insert(0,str(D.parents[1]/'l32/mechanical/source'))
from base import App,Part,V,palette
import FreeCADGui as Gui,layout,MeshPart
Gui.showMainWindow()
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
a,k=layout.define('Deployed')
# Front copper at local t=0, substrate at -1.6. Dimensions and offsets in mm.
place={
    'InputCutoff':('Source1',lambda u,v,t:(9+u,124-v,17.6+t)),
    'BoostLeg':('Source1',lambda u,v,t:(77-u,128+t,96.9-v)),
    'BulkBank':('Source1',lambda u,v,t:(61-t,161.5-u,89-v)),
    'guard':('Source1',lambda u,v,t:(72.6+t,133+u,87-v)),
    'Interlock':('Source1',lambda u,v,t:(9.5+u,105-v,89.6+t)),
    'ClockTap':('Source1',lambda u,v,t:(9+u,122-v,89.6+t)),
    'ClockHead':('Head',lambda u,v,t:(-51+v,46+u,10.7+t)),
    'ClockTail':('Tail',lambda u,v,t:(7.7+t,17+u,50-v)),
    'Service':('Tail',lambda u,v,t:(7.6+t,60+u,72-v))
}
boards=json.loads(Path('geometry.json').read_text())
assert set(place)=={b['id'] for b in boards}
items=[];others=[];locations=[]
for g,n,c,s in a.items:
    if g not in ('Source1','Head','Tail'): continue
    if n.startswith(('S18 |','M18 | 100','M12 |','C504 |','HV_LOCAL |','J1803 | clock','Clock | passive',
                     'H04 | Passive','Passive CAN','Passive HEALTH','Passive DOCK')):continue
    if n.startswith('M06 and M07'):
        # Deduct the left hand 19 x 40 reservation now occupied by M13.
        s=s.cut(Part.makeBox(19,40,6,V(9,65,88)))
    if n.startswith(('Q502','Q503','D503','D504')) and 'lead zone' in n:continue
    if n.startswith(('Q502','Q503','D503','D504','C502','C503','L501')):
        items.append((g,'Interfaces',n,c,s))
    else:others.append((g,n,c,s))
for b in boards:
    name=b['id'];group,transform=place[name]
    def model(ref,col,box):
        u,v,t,w,d,h=box
        pt=transform(u,v,t); q=transform(u+w,v+d,t+h)
        mins=[min(i,j) for i,j in zip(pt,q)]
        dims=[abs(i-j) for i,j in zip(pt,q)]
        if ref=='Laminate':
            pts=[V(*transform(i,j,-1.6)) for i,j in b['outline']]
            axis=V(*transform(0,0,1))-V(*transform(0,0,0))
            shape=Part.Face(Part.makePolygon(pts+pts[:1])).extrude(axis*1.6)
            for _,_,_,x,y,_,_,_,_,hole,_ in b['pads']:
                if hole>0: shape=shape.cut(Part.makeCylinder(hole/2,2,V(*transform(x,y,-1.8)),axis))
        else:shape=Part.makeBox(*dims,V(*mins))
        items.append((group,name,ref,col,shape))
        if ref=='Laminate':
            for state,count in [('Packed',3),('Deployed',3),('Upgrade',3),('Expansion',14)]:
                for g in (['Source'+str(i+1) for i in range(count)] if group=='Source1' else [group]):
                    bb=layout.place(shape,layout.pose(g,state=='Packed',count)).BoundBox
                    locations.append([state,g,name,*[round(x,3) for x in (bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax)]])
    model('Laminate','pcb',(0,0,-1.6,b['w'],b['h'],1.6))
    for r in b['parts']:
        ref=r['ref'];x,y,w,h=r['box']
        if ref in ('C502','C503'):continue
        if ref in ('Q502','Q503','D503','D504'):
            for rr,pin,n,u,v,*_ in b['pads']:
                if rr==ref:model(rr+'.'+pin,'gold',(u-.42,v-.26,-2.6,.84,.52,13.6))
            continue
        if ref.startswith(('TP','J','H')):
            for rr,pin,n,u,v,width,depth,radius,angle,*_ in b['pads']:
                if rr!=ref or not pin:continue
                if round(angle)%180:width,depth=depth,width
                model(rr+'.'+pin,'gold',(u-width/2,v-depth/2,-1.66 if r['face']=='B.Cu' else 0,width,depth,.06))
            continue
        ic=ref[0] in 'UXQD'
        dz=2.7 if 'SOIC-16W' in r['package'] or ref in ('D501','D502') else 2 if ic or '1210' in r['package'] else 1.1
        # Nominal body proxy inset from the footprint extent. Never use as a courtyard check.
        model(ref+'  '+r['value'],'ink' if ic else 'gold' if ref[0]=='C' else 'signal',
              (x-w*.37,y-h*.37,0,w*.74,h*.74,dz))
def write(file,keys,rows):
    with open(file,'w') as f:
        wr=csv.writer(f,lineterminator='\n');wr.writerow(keys.split(','));wr.writerows(rows)
write('Poses.csv','assembly,module,card,x0,y0,z0,x1,y1,z1',locations)
# Positive-volume intersection test, including through-leads and residual reserves.
hits=[];trials=0
combined=items+[(g,'L32',n,c,s) for g,n,c,s in others]
bounds=[row[-1].optimalBoundingBox(False,False) for row in combined]
for i,(g,b,n,c,s) in enumerate(items):
    assert s.isValid()
    for j in range(i+1,len(combined)):
        k,r,m,_,q=combined[j]
        if g!=k:continue
        u,v=bounds[i],bounds[j]
        if min(min(getattr(u,t+'Max'),getattr(v,t+'Max'))-max(getattr(u,t+'Min'),getattr(v,t+'Min')) for t in 'XYZ')<1e-6:continue
        trials+=1
        vol=s.common(q).Volume
        if vol>.00001:hits.append([g,b,n,r,m,round(vol,6)])
write('Interference.csv','module,card_a,first,card_b,second,overlap_mm3',hits)
print(len(items),'objects',trials,'candidates',len(hits),'hits',flush=True)
# Deliberate negative controls. Evaluate wire and lead protrusions separately.
negative=[]
for ref,x1,x2,z in [('J558',46,62.6,85),('J559',40,62.6,79)]:
    d=V(x2,147.5,z)-V(x1,128,76.2)
    s=Part.makeCylinder(1.5,d.Length,V(x1,128,76.2),d)
    cap=next(sh for g,b,n,c,sh in items if n.startswith('C502 | 470'))
    negative.append([ref,'3 mm straight wire','C502',round(s.common(cap).Volume,5)])
floor=next(s for g,n,c,s in others if g=='Head' and n.startswith('Thermal floor'))
for ref,pin,net,u,v,*_ in next(b['pads'] for b in boards if b['id']=='ClockHead'):
    if ref.startswith('J'):
        s=Part.makeCylinder(.25,.2,V(-51+v,46+u,9.1),V(0,0,-1))
        negative.append([ref+'.'+pin,'0.2 mm lead beyond B.Cu','Head floor',round(s.common(floor).Volume,5)])
assert len(negative)==11 and all(x[-1]>0 for x in negative)
write('FailedExits.csv','interface,trial,obstacle,overlap_mm3',negative)
# Local source, head and tail contexts. The two other identical sources stay hidden
# by omission, keeping one copy of each card with all reference IDs visible.
doc=App.newDocument('PCB_Review')
doc.Label='09 card integration   •   nominal only   •   HOLD'
parents={}; allparts=[]; mesh=[]
for group,card,ref,c,s in items:
    if card not in parents:
        obj=doc.addObject('App::Part',card)
        obj.Label=group+'   /   '+card
        obj.Placement=layout.pose(group,False,3)
        parents[card]=obj
    o=doc.addObject('Part::Feature','Piece')
    parents[card].addObject(o);o.Shape=s;o.Label=card+'   •   '+ref
    o.addProperty('App::PropertyString','Qualification','Study').Qualification='Envelope only / fabrication hold'
    vo=o.ViewObject
    vo.ShapeColor=tuple(int(palette[c][k:k+2],16)/255 for k in (0,2,4))
    vo.LineWidth=1.;vo.DisplayMode='Shaded'
    allparts.append(layout.place(s,parents[card].Placement))
    xyz,tri=MeshPart.meshFromShape(Shape=s,LinearDeflection=.05,AngularDeflection=.2,Relative=False).Topology
    mesh.append(dict(group=group,card=card,ref=ref,color=palette[c],points=[list(v) for v in xyz],faces=tri))
doc.recompute()
assert all('Invalid' not in o.State for o in doc.Objects)
view=Gui.activeDocument().activeView()
view.viewAxonometric();view.fitAll()
doc.saveAs(str(D/'Installation.FCStd'))
Part.Compound(allparts).exportStep(str(D/'Installation.step'))
App.closeDocument(doc.Name)
reloaded=App.openDocument(str(D/'Installation.FCStd'));reloaded.recompute()
assert sum(o.TypeId=='Part::Feature' for o in reloaded.Objects)==len(items)
assert len(Part.read(str(D/'Installation.step')).Solids)==sum(len(o.Solids) for o in allparts)
App.closeDocument(reloaded.Name)
Path('mesh.json').write_text(json.dumps(mesh,separators=(',',':')))
print('FreeCAD and STEP round trips passed',flush=True)
