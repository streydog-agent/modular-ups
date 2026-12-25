"""C3 / physical CAD and fit checks. Run via make.sh with FreeCAD 1.0, Qt offscreen."""
import csv,json,sys,math,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
from base import *
import FreeCADGui as Gui, Spreadsheet
import product,inverter,harness,MeshPart
Gui.showMainWindow()
App.ParamGet("User parameter:BaseApp/Preferences/Document").SetInt("CountBackupFiles",0)
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
packed=sys.argv[1]=='Packed'
name='Packed' if packed else 'Deployed'
parts=Assembly()
product.core(parts)
if packed:product.storage(parts)
inverter.build(parts,packed)
harness.build(parts,packed)
# group translations in packed state, additional Z offsets in exploded study
dc=['Cradle','Control','Source1','Source2','Source3']
moving={'Lid':7,'Tray':1,'Inverter':2,'ACguard':2,'Feed':3,'Leaf1':3,'Leaf2':5,'Harness1':2,'Harness2':4,'Harness3':6}
def offset(g):
    if not packed:return V()
    if g in dc:return V(7,8,6)
    if g.startswith('Harness'):return V(7,7,125+2*(int(g[-1])-1))
    if g in ['Feed','ACguard','Inverter']:return V(7,126,124)
    return V()
def bound(s):
    a=s.optimalBoundingBox(False,False)
    return [a.XMin,a.YMin,a.ZMin,a.XMax,a.YMax,a.ZMax]
def union(bounds):
    return [min(b[i] for b in bounds) for i in range(3)]+[max(b[i] for b in bounds) for i in range(3,6)]
def size(bounds):
    return [bounds[i+3]-bounds[i] for i in range(3)]
def write(fn,head,rows):
    with open('review/'+name+'_'+fn+'.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(head);w.writerows(rows)
rows=[];items=[];meshes=[]
for g,n,c,shape in parts.items:
    s=shape.copy();s.translate(offset(g))
    items.append((g,n,c,s))
    bb=bound(s)
    rows.append([g,n,c,len(s.Solids),*['%.3f'%v for v in bb]])
    xyz,tri=MeshPart.meshFromShape(Shape=s, LinearDeflection=.09, AngularDeflection=.23, Relative=False).Topology
    meshes.append(dict(label=n,group=g,color=c,xyz=[[round(r,5) for r in pt] for pt in xyz],tri=tri,bounds=bb))
groups=list(dict.fromkeys(r[0] for r in items))
allbb=union([r['bounds'] for r in meshes])
print('Extent',name,allbb,size(allbb),flush=True)
Path('build/'+name+'_mesh.json').write_text(json.dumps(dict(palette=palette,meshes=meshes)))
write('inventory',['Group','Description','Finish','Solids','Xmin','Ymin','Zmin','Xmax','Ymax','Zmax'],rows)
write('routing',['Harness','Pole','Loom length including boot mm','Sampled min center radius mm','Jaw Y mm'],harness.metrics)
exts=[]
for g in groups+['Total']:
    b=union([r['bounds'] for r in meshes if r['group']==g or g=='Total'])
    exts.append([g,*['%.3f'%v for v in b+size(b)]])
write('extents',['Group','X0','Y0','Z0','X1','Y1','Z1','Xspan','Yspan','Zspan'],exts)
if packed:
    assert all(abs(v-w)<.0001 for v,w in zip(size(allbb),(314,266,224)))
    assert math.prod(size(allbb)) < 20e6
    for r in meshes:
        if r['group'] in dc:lo,hi=(7,8,6),(307,258,118)
        elif r['group'].startswith('Harness'):lo,hi=(7,7,124),(307,122,217)
        elif r['group'] in ('ACguard','Feed','Inverter'):lo,hi=(7,126,124),(307,259,217)
        else:continue
        bb=r['bounds']
        assert all(bb[k]>=lo[k]-1e-4 and bb[k+3]<=hi[k]+1e-4 for k in range(3)),(r['group'],r['label'],bb,lo,hi)
print('Checking positive-volume intersections',flush=True)
ncheck,hits=parts.check(items)
print('INTERSECTIONS',ncheck,hits,flush=True)
assert not hits,hits
doc=App.newDocument('C3'+name)
doc.Label='C3    /    '+name+'    •    packaging study'
doc.Comment='C3 alternate architecture. Nominal fit only. No fabrication or power. Dimensioned in millimetres.'
def title(g):
    return dict(Cradle='DC chassis and cold-service backplane',Control='Supervisor and thermal allowances',Source1='01   /   Source cassette',Source2='02   /   Source cassette',Source3='03   /   Source cassette',Tray='Removable divided tray',Chest='Transit tub and supports',Lid='Lid, ribs and flat webbing',Inverter='NTS-450 series   /   reference envelope',ACguard='AC protection   /   space claim',Feed='Detachable DC and permit lead',Leaf1='Slip sheet 1',Leaf2='Slip sheet 2').get(g,g.replace('Harness','Clamp pair and loom   /   0'))
sheet=doc.addObject('Spreadsheet::Sheet','Review')
sheet.Label='00   /   Fit study controls'
for i,w in zip('ABC',(225,115,510)):sheet.setColumnWidth(i,w)
def data(i,a,b,c):
    for j,x in zip('ABC',(a,b,c)):sheet.set(j+str(i),str(x))
data(1,'C3    /    '+name,'VALUE','MECHANICAL STUDY ONLY')
data(2,'Layer separation','0 mm','Packed only. Try 45 mm to lift each layer. Return to zero for the audited geometry.' if packed else 'Deployed posture uses measured routes. Change cable geometry in harness.py.')
sheet.setAlias('B2','Explode')
data(3,'Source extraction','0 mm','Pull middle module forward for cold service, with case and harnesses removed.' if packed else 'Cables must be disconnected before service. Zero for installed configuration.')
sheet.setAlias('B3','Withdraw')
data(4,'Outside dimensions','mm','Overall envelope of supplied solids at both controls zero.')
for j,v in enumerate(size(allbb)):data(5+j,'XYZ'[j]+' span',round(v,3),'Packed case' if packed else 'Nominal display pose. No operating clearance included.')
if packed:data(8,'Packed litres','=B5*B6*B7/1000000','Nominal hard case. Includes detached power lead, three harnesses and AC guard envelope.')
for i,g in enumerate(groups,10):data(i,title(g),sum(len(s.Solids) for k,n,c,s in items if g==k),'Solids including keep-in volumes. See review/'+name+'_inventory.csv')
sheet.setBackground('A1:C1',(.04,.2,.27));sheet.setForeground('A1:C1',(1.,1.,1.));sheet.setBackground('B2:B3',(.55,.83,.9))
doc.recompute()
parents={}
for j,g in enumerate(groups):
    p=doc.addObject('App::Part',g);p.Label='%02d   •   '%(j+1)+title(g);parents[g]=p
    v=offset(g);p.Placement=App.Placement(v,App.Rotation())
    if packed and g in moving:p.setExpression('Placement.Base.z',f'{v.z} mm + Review.Explode * {moving[g]}')
    if g=='Source2':p.setExpression('Placement.Base.y',f'{v.y} mm - Review.Withdraw')
for idx,(g,n,c,s) in enumerate(parts.items):
    o=doc.addObject('Part::Feature','Item');parents[g].addObject(o)
    o.Label=f'{idx+1:03}   {n}';o.Shape=s
    o.addProperty('App::PropertyString','FitStatus','Study').FitStatus='Concept only / no manufacturing authority'
    vo=o.ViewObject
    vo.ShapeColor=tuple(int(palette[c][k:k+2],16)/255 for k in (0,2,4))
    vo.LineWidth=1.;vo.Deviation=.24;vo.DisplayMode='Shaded';vo.AngularDeflection=12.
doc.recompute()
assert not [(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State]
def camera():
    center=V(*[(allbb[i]+allbb[i+3])/2 for i in range(3)])
    direction=V(.60,-1,.85) if packed else V(.26,-1,1.7)
    direction.normalize()
    rot=App.Rotation(V(0,0,1).cross(direction),V(0,0,1),direction,'ZYX')
    pos=center+direction*2400
    st='#Inventor V2.1 ascii\nOrthographicCamera {\n  viewportMapping ADJUST_CAMERA\n  position %f %f %f\n  orientation %f %f %f %f\n  nearDistance 1\n  farDistance 5500\n  focalDistance 2400\n  height %f\n}'%(*pos,*rot.Axis,rot.Angle,530 if packed else 1230)
    Gui.activeDocument().activeView().setCamera(st)
camera()
target=Path('models/C3_'+name).resolve()
doc.saveAs(str(target)+'.FCStd')
allsh=Part.Compound([p.Shape for p in parents.values()])
print('Exporting STEP',len(allsh.Solids),flush=True)
allsh.exportStep(str(target)+'.step')
want=allsh.Volume;count=len(allsh.Solids)
assert count==sum(len(s.Solids) for g,n,c,s in items)
App.closeDocument(doc.Name)
doc=App.openDocument(str(target)+'.FCStd');doc.recompute()
def joined():return Part.Compound([doc.getObject(g).Shape for g in groups])
results=[]
for key,model in [('FreeCAD',joined()),('STEP',Part.read(str(target)+'.step'))]:
    dims=size(bound(model))
    print('Reloaded',key,dims,len(model.Solids),model.Volume,want,flush=True)
    assert model.isValid() and abs(model.Volume-want)<max(.5,want*1e-5)
    assert len(model.Solids)==count and max(abs(v-w) for v,w in zip(dims,size(allbb)))<.005
    results.append([key,len(items),count,*['%.3f'%v for v in dims],round(model.Volume,2),ncheck,len(hits)])
if packed:
    doc.Review.set('B2','45 mm');doc.recompute()
    assert abs(size(bound(joined()))[2]-539)<.01
    doc.Review.set('B2','0 mm');doc.recompute()
write('audit',['Reload','Features','Solids','Width mm','Depth mm','Height mm','Solid volume mm3','Source AABB candidates','Source overlaps >1e-5 mm3'],results)
App.closeDocument(doc.Name)
print('SUCCESS',name,flush=True)
