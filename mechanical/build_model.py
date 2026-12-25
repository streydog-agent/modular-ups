"""Native FreeCAD solids with spreadsheet expressions. Run with ./run_model.sh."""
from pathlib import Path
import math,os,sys,json,csv
os.chdir(Path(__file__).parent)
sys.path.extend(['/usr/lib/freecad/lib','/usr/lib/freecad/Mod/Part','/usr/lib/freecad/Mod/PartDesign','/usr/share/freecad/Mod/Part'])
import FreeCAD as App, Part, Spreadsheet, FreeCADGui as Gui
Gui.showMainWindow()
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
doc=App.newDocument('DockStudy')
doc.Label='D.01   |   48 V    /    cold fit study'
doc.Comment='All dimensions provisional. Connector envelopes only. No assembly or manufacturing release.'
s=doc.addObject('Spreadsheet::Sheet','Sizing')
s.Label='00   •   Study dimensions   /   mm'
s.setColumnWidth('A',185);s.setColumnWidth('B',100);s.setColumnWidth('C',435)
for col,value in zip('ABC',['PARAMETER','VALUE','CONCEPT ONLY    /    NO CUTOUT RELEASE']):
    s.set(col+'1',value);s.setStyle(col+'1','bold','add')
s.setBackground('A1:C1',(0.05,0.23,0.31));s.setForeground('A1:C1',(1.,1.,1.))
params=[
 ('Pitch',156,'Installed distance between like module datums'),
 ('HeadWidth',216,'Supervisor enclosure shell'),
 ('CapWidth',36,'Operating cap shell'),
 ('Seam',12,'Shoulder gap at assembly, includes compressed seal'),
 ('Depth',260,'Excludes fins, latches and operator controls'),
 ('ShellHeight',240,'Excludes feet and handle'),
 ('Wall',3,'Nominal shell only'),
 ('DockStation',130,'Connector centre from front'),
 ('DockLevel',136,'Connector centre above floor'),
 ('DockSpan',102,'Reserved width along depth, not a supplier dimension'),
 ('DockRise',78,'Reserved height, no cavity geometry'),
 ('Entry',26,'Cable-entry intrusion, fixed side study'),
 ('Travel',2,'Additional axial keepout at B, no supplier float assumed'),
 ('SealGap',3,'Compressed gasket study, seal section 6 mm'),
 ('SealFree',4,'Uncompressed gasket thickness assumption'),
 ('FinReach',24,'Rearward projection'),
 ('BendSpace',50,'Rear cable sweep depth reservation, no crimp approval'),
 ('PinLead',16,'Mechanical guide projection from B shoulder'),
 ('FootLift',16,'Body above datum plane'),
 ('BoardLift',20,'PCB base above inside floor')]
class E:
    def __init__(self,x): self.x=x
    def __str__(self):return self.x
    def __add__(self,v):return E('('+self.x+' + '+mm(v)+')')
    __radd__=__add__
    def __sub__(self,v):return E('('+self.x+' - '+mm(v)+')')
    def __rsub__(self,v):return E('('+mm(v)+' - '+self.x+')')
    def __mul__(self,v):return E('('+self.x+' * '+str(v)+')')
    __rmul__=__mul__
    def __truediv__(self,v):return E('('+self.x+' / '+str(v)+')')
    def __neg__(self):return self*(-1)
def mm(x):return str(x) if isinstance(x,E) else f'{x} mm'
for i,(k,v,desc) in enumerate(params,2):
    s.set('A'+str(i),k);s.set('B'+str(i),mm(v));s.setAlias('B'+str(i),k);s.set('C'+str(i),desc)
    globals()[k]=E('Sizing.'+k)
s.setBackground('B2:B21',(0.85,0.95,0.96))
for j,(title,formula) in enumerate([('Module shell','=Pitch-Seam'),('Two-module chain','=HeadWidth+2*Pitch+CapWidth+Seam'),('Sixteen modules','=HeadWidth+16*Pitch+CapWidth+Seam'),('Seal crush fraction','=(SealFree-SealGap)/SealFree'),('Straight route space','=Pitch-Seam-2*Entry-Travel')],23):
    s.set('A'+str(j),title);s.set('B'+str(j),formula);s.setStyle('A'+str(j),'bold','add')
doc.recompute()
V=App.Vector
palette=dict(shell='D5E0E3',case='253A47',trim='455E6C',dark='11222F',blue='007C8D',metal='93A9AC',orange='FF892E',red='C82B32',gold='FABB36',pcb='228278',ink='071723',seal='00A48B',glass='1B4856',signal='E9E5D8',mark='DFECEA')
groups={};rows={};labels={};entries={}
def expr(o,key,v):
    if isinstance(v,E):o.setExpression(key,str(v))
    elif key.startswith('Placement'):
        p=o.Placement;base=p.Base;setattr(base,key[-1],float(v));p.Base=base;o.Placement=p
    else:setattr(o,key,v)
def pos(o,x,y,z):
    for a,v in zip('xyz',(x,y,z)):expr(o,'Placement.Base.'+a,v)
def group(name,label,x):
    global root
    root=doc.addObject('App::Part',name);root.Label=label;pos(root,x,0,0);groups[name]=root;rows[name]=[]
def feat(kind,name,col):
    o=doc.addObject('Part::'+kind,'Detail');o.Label=name
    root.addObject(o)
    o.ViewObject.ShapeColor=tuple(int(palette[col][i:i+2],16)/255 for i in (0,2,4))
    o.ViewObject.LineColor=(0.075,0.12,0.16);o.ViewObject.LineWidth=1.0;o.ViewObject.Deviation=0.3
    rows[root.Name].append(o);labels[o.Name]=(name,col)
    return o
def box(n,c,x,y,z,l,w,h):
    o=feat('Box',n,c);pos(o,x,y,z)
    for k,v in zip(['Length','Width','Height'],[l,w,h]):expr(o,k,v)
    return o
def roundpart(n,c,x,y,z,r,l,d='z',tip=None):
    o=feat('Cylinder' if tip is None else 'Cone',n,c)
    o.Placement=App.Placement(V(),App.Rotation(V(0,0,1),{'x':V(1,0,0),'y':V(0,1,0),'z':V(0,0,1)}[d]))
    pos(o,x,y,z)
    if tip is None:expr(o,'Radius',r)
    else:expr(o,'Radius1',r);expr(o,'Radius2',tip)
    expr(o,'Height',l);return o
def cut(n,c,a,b):
    o=feat('Cut',n,c)
    for p in (a,b):
        rows[root.Name].remove(p);p.Visibility=False
    o.Base=a;o.Tool=b
    return o
def ring(n,c,x,y,z,thick,span,rise,lip):
    a=box(n+' blank',c,x,y-span/2,z-rise/2,thick,span,rise)
    b=box(n+' void',c,x-1,y-span/2+lip,z-rise/2+lip,thick+2,span-lip*2,rise-lip*2)
    return cut(n,c,a,b)
Y=DockStation;Z=DockLevel;S=Seam;J=SealGap;K=FootLift;H=ShellHeight;D=Depth;T=Wall
W=Pitch-S;top=K+H
guide=[(Y-79,Z+63,7),(Y+77,Z-64,5)]
def case(w,isA,isB,cap=False):
    body=box('Outer blank','shell',0,0,K,w,D,H)
    inner=box('Dry cavity','shell',T,T,K+T,w-T*2,D-2*T,H-T*2)
    body=cut('Shell','shell',body,inner)
    for side in ['A']*isA+['B']*isB:
        a=side=='A'
        body=cut(side+' | Dock opening study','shell',body,box('Dock knockout','dark',-1 if a else w-T-1,Y-DockSpan/2-1,Z-DockRise/2-1,T+2,DockSpan+2,DockRise+2))
        if a:
            for y,z,r in guide:
                body=cut('Guide relief','shell',body,roundpart('Cutter','dark',-1,y,z,r+5,T+2,'x'))
    if cap:body=cut('Trim recess','shell',body,box('Pocket','dark',w-T,32,K+31,T+1,D-64,H-62))
    body.Label='01   •   Enclosure shell';labels[body.Name]=('Enclosure shell','shell')
    if not cap:
        for x in (9,w-35):
            for y in (15,D-49):box('Isolated foot','dark',x,y,0,26,34,K)
        for x in (w/2-52,w/2+38):
            box('Handle anchor','trim',x,Y-14,top,14,28,36)
            box('Grip cheek','case',x,Y-14,top+36,14,28,14)
        box('Handle','dark',w/2-38,Y-14,top+36,76,28,14)
        box('Thermal spreader','trim',20,D,K+19,w-58,4,H-38)
        for i in range(12):box('Cooling fin','case',21+(w-64)*i/11,D+4,K+20,3,FinReach-4,H-40)
        for x in (3,w-15):
            for z in (K+3,top-22):
                box('Impact pad','case',x,-7,z,12,7,19)
        for y in (23,D-39):
            box('Top guard','trim',5,y,top,w-10,16,3)
        roundpart('Splash shield','trim',w-32,D-69,top,11,5)
        roundpart('Pressure vent','dark',w-32,D-69,top+5,8,1)
        for x in (w/2-41,w/2+41):
            roundpart('Grip insert','metal',x,Y,top+50,3,0.7)
    else:
        # Cap has a nonconducting inner pocket and distinct external inscription band
        box('Insulated guard','case',w-T,32,K+31,T-1,D-64,H-62)
        box('Code strip','orange',w-1,49,top-63,1,D-98,10)
    for side in ['A']*isA+['B']*isB:
        a=side=='A';tag=('J107' if cap else 'J105A') if a else ('J106' if not isA else 'J105B')
        intr=Entry if a else Entry+Travel
        # uninterrupted proxy cut-out, intentionally no contact array
        box(tag+' | '+('Blind well' if cap else 'Plug' if a else 'Floating receptacle')+' envelope','dark',-S/2 if a else w-intr,Y-DockSpan/2,Z-DockRise/2,intr+S/2,DockSpan,DockRise)
        ring(tag+' | Sealed rear collar','trim',T if a else w-T-3,Y,Z,3,DockSpan+12,DockRise+12,6)
        ring(side+' | Seal land','case',-(S-J)/2 if a else w,Y,Z,(S-J)/2,DockSpan+30,DockRise+30,9)
        if not a:ring('B | Replaceable seal','seal',w+(S-J)/2,Y,Z,J,DockSpan+26,DockRise+26,6)
        for y,z,r in guide:
            if a:
                cut('Asymmetric guide receiver','metal',roundpart('Receiver','dark',-S/2,y,z,r+5,S/2+13,'x'),roundpart('Bore','dark',-S/2-1,y,z,r+1,S/2+15,'x'))
            else:
                roundpart('B | Guide shoulder','metal',w,y,z,r+4,S/2-1,'x')
                roundpart('B | Tapered guide','metal',w+S/2-1,y,z,r,PinLead-S/2+1,'x',r-3)
        for y in (16,D-29):
            for z in (K+18,top-31):box('Crush stop','trim',-S/2 if a else w,y,z,S/2,13,13)
        for back in (False,True):
            y=D if back else -8
            box('Catch' if a else 'Locking draw latch','trim',0 if a else w-34,y,Z-13,17 if a else 34,8,26)
            if not a:
                y=D+8 if back else -13
                box('Retained draw bar','metal',w-25,y,Z-8,34+S,5,16)
                roundpart('Trapped key','orange',w-16,D+13 if back else -15,Z,5,2,'y')
                roundpart('Pivot','case',w+S+4,D+13 if back else -15,Z,3,2,'y')
def panel(w,head=False):
    box('Operator panel','case',16,-5,top-82,w-32,5,64)
    box('Identification bar','blue',16,-6,top-26,w-32,1,8)
    if head:
        box('Supervisor display','ink',26,-7,top-74,95,2,42)
        roundpart('E-stop surround','gold',w-53,-9,top-53,21,4,'y')
        roundpart('E-stop stem','red',w-53,-20,top-53,10,11,'y')
        roundpart('E-stop mushroom','red',w-53,-33,top-53,17,13,'y')
        box('Head I/O panel','case',26,-5,K+30,w-52,5,67)
        for x in (53,103,158):
            roundpart('Sealed port','dark',x,-15,K+64,21,10,'y')
            roundpart('Port cap','trim' if x<150 else 'orange',x,-18,K+64,16,3,'y')
    else:
        for i in range(5):
            roundpart('Unlit status lens','glass',w/2-42+21*i,-6,top-51,4,1,'y')
        box('Port surround','trim',w/2-49,-6,K+27,98,6,73)
        box('Locked access guard','case',w/2-45,-10,K+31,90,4,65)
        box('Retention strip','orange',w/2-35,-11,K+39,70,1,5)
        roundpart('Fused force port recess','dark',w/2-13,-21,K+70,20,11,'y')
        roundpart('Strain relief boot','trim',w/2-13,-29,K+70,15,8,'y')
        roundpart('Isolated cover','dark',w/2-13,-31,K+70,12,2,'y')
        roundpart('Access lock','metal',w/2+26,-14,K+69,8,4,'y')
        box('Lock slot','dark',w/2+25,-15,K+64,2,1,10)
    for x in (22,w-22):
        for z in (top-32,top-76):
            roundpart('Captive screw','metal',x,-6,z,1.5,1,'y')
def inside(w):
    base=K+T+BoardLift
    for x in (20,w-20):
        for y in (25,D-25):roundpart('Standoff','metal',x,y,K+T,3.5,BoardLift)
    box('M01 | PCB reserved envelope','pcb',14,19,base,w-28,D-38,1.6)
    box('M02P / N | Measurement bay','blue',17,27,base+1.6,w-34,42,24)
    box('M04 | Disconnect bay','trim',17,86,base+1.6,w-34,64,30)
    box('M05 | Omitted stage envelope','case',17,169,base+1.6,w-34,67,32)
    for i,(name,color) in enumerate([('P1 through','red'),('P2 through','dark'),('P3 through','orange'),('P4 through','blue'),('Signal bundle','signal')]):
        y=Y-36+18*i
        roundpart(name+' A',''+color,Entry,y,Z,5,w/2-Entry-8,'x')
        roundpart(name+' B',color,w/2+8,y,Z,5,w/2-Entry-Travel-8,'x')
        if i!=4:
            box(name+' | Shielded tee','trim',w/2-8,y-7,Z-9,16,14,18)
            box(name+(' | Branch fuse volume' if i%2==0 else ' | Branch return volume'),'gold' if i%2==0 else 'dark',w/2-7,y-6,Z-22,14,12,13)
        else:roundpart('Signals | Straight across','signal',w/2-8,y,Z,5,16,'x')
    box('Wire bend allowance','blue',Entry+5,Y+53,Z-14,w-2*Entry-Travel-10,BendSpace,28)
    for x in (Entry,w-Entry-Travel-5):
        for y in (Y-36,Y-18):box('P1 / P2 crimp probe','seal',x,y-3,Z+5,5,6,4)
group('Head','01   •   Supervisor   /   J106',0)
case(HeadWidth,False,True);panel(HeadWidth,True)
group('Module','02   •   Converter   /   master',HeadWidth+S)
case(W,True,True);panel(W);inside(W)
clone=doc.addObject('App::Link','Repeat');clone.LinkedObject=root;clone.Label='03   •   Converter   /   linked';pos(clone,HeadWidth+S+Pitch,0,0)
group('EndCap','04   •   Operating cap   /   J107',HeadWidth+S+Pitch*2)
case(CapWidth,True,False,True)
for key,desc in [('CoverA','05   •   Plain transit closure   /   protects A'),('CoverB','06   •   Plain transit closure   /   protects B')]:
    group(key,desc,0)
    a=key=='CoverB'
    # Origin on the matching shoulder, no metal or end coding
    box('Blank insulating cover','case',S if a else -S-6,0,K,6,D,H)
    ring('Transport sealing rim','trim',(S+J)/2 if a else -S,Y,Z,(S-J)/2,DockSpan+30,DockRise+30,9)
    if not a:ring('Transport gasket','seal',-(S+J)/2,Y,Z,J,DockSpan+26,DockRise+26,6)
    for y in (16,D-29):
        for z in (K+18,top-31):box('Crush stop','trim',S/2 if a else -S,y,z,S/2,13,13)
    if a:
        # blind relief for protruding guides
        panelBlank=rows[key][0]
        for y,z,r in guide:
            panelBlank=cut('Guide recess','case',panelBlank,roundpart('Guide relief','case',S-1,y,z,r+1,PinLead-S+1.5,'x'))
    box('Transit band','orange',S+6 if a else -S-8,40,top-50,2,D-80,12)
    root.Visibility=False
doc.recompute()
for o in doc.Objects:
    if 'Invalid' in o.State: print('ERROR',o.Name,o.Label,o.State,o.getStatusString())
print('Group count',[(g.Name,len(g.Shape.Solids),g.Shape.BoundBox) for g in (groups['Head'],groups['Module'],clone,groups['EndCap'])])
assert all('Invalid' not in o.State for o in doc.Objects)
asc=[groups['Head'],groups['Module'],clone,groups['EndCap']]
for n,g in groups.items():
    print(n, len(rows[n]),len(g.Shape.Solids),g.Shape.isValid())
    assert g.Shape.isValid() and len(rows[n])==len(g.Shape.Solids)
def polys(o,g):
    shape=o.Shape.copy();shape.translate(g.Placement.Base)
    v,t=shape.tessellate(0.14)
    l,c=labels[o.Name]
    return dict(label=l,group=g.Name,color=c,xyz=[tuple(pt) for pt in v],tri=t,bounds=[shape.BoundBox.XMin,shape.BoundBox.YMin,shape.BoundBox.ZMin,shape.BoundBox.XMax,shape.BoundBox.YMax,shape.BoundBox.ZMax])
surfaces=[polys(o,g) for g in asc for o in rows['Module' if g==clone else g.Name]]
with open('geometry_inventory.csv','w') as f:
    writer=csv.writer(f)
    writer.writerow(['Instance','Study volume, no procurement','X min mm','Y min mm','Z min mm','X max mm','Y max mm','Z max mm'])
    for v in surfaces:writer.writerow([v['group'],v['label'],*[f'{q:.3f}' for q in v['bounds']]])
Path('build/meshes.json').write_text(json.dumps(dict(palette=palette,params=params,meshes=surfaces)))
Gui.activeDocument().activeView().setCamera('''#Inventor V2.1 ascii
OrthographicCamera {
  viewportMapping ADJUST_CAMERA
  position 657.429 -629.937 478.193
  orientation 0.925286 0.214511 0.312778 1.275695
  nearDistance 1
  farDistance 1800
  aspectRatio 1
  focalDistance 900
  height 740
}''')
fn=str(Path('freecad/DockStudy.FCStd').resolve())
doc.recompute();doc.saveAs(fn)
# Exclude hidden tool solids. STEP is neutral geometry for interference review.
case_shapes=[g.Shape.copy() for g in asc]
for n,g in groups.items():g.Shape.exportStep(str(Path(f'step/{n}.step').resolve()))
assembly=Part.makeCompound(case_shapes)
assembly.exportStep(str(Path('step/DockStudy.step').resolve()))
def get_solids(g):
    for i,o in enumerate(rows['Module' if g==clone else g.Name]):
        shape=o.Shape.copy();shape.translate(g.Placement.Base)
        yield (g.Name+' / '+o.Label,shape)
def intersect(parts):
    candidates=0;overlaps=[]
    for i,(an,a) in enumerate(parts):
        ba=a.BoundBox
        for bn,b in parts[:i]:
            bb=b.BoundBox
            if min(min(getattr(ba,k+'Max'),getattr(bb,k+'Max'))-max(getattr(ba,k+'Min'),getattr(bb,k+'Min')) for k in 'XYZ')<1e-5:continue
            candidates+=1
            v=a.common(b).Volume
            if v>0.00001:
                print('INTERFERENCE',an,bn,v);overlaps.append((an,bn,v))
    return len(parts),candidates,len(overlaps)
full=list(q for g in asc for q in get_solids(g))
def testcap(key,x):
    cover=[]
    for n,b in get_solids(groups[key]):b.translate(V(x,0,0));cover.append((n,b))
    return intersect(list(get_solids(groups['Module']))+cover)
runs=[('Operating chain',*intersect(full)),('Transit cover A',*testcap('CoverA',228)),('Transit cover B',*testcap('CoverB',372))]
print(runs)
assert not any(r[3] for r in runs)
App.closeDocument(doc.Name)
d=App.openDocument(fn);d.recompute()
n=len(assembly.Solids)
originalV=assembly.Volume
def reopen(tag,model,step=False):
    assert model.isValid()
    v=model.Volume;L=model.BoundBox.XLength
    print(tag,L,len(model.Solids),v)
    assert len(model.Solids)==n and abs(v-originalV)<0.1 and abs(L-576)<1e-5
    return tag,len(model.Solids),f'{v:.3f}',f'{L:.3f}'
def joined():
    return Part.makeCompound([d.getObject(n).Shape for n in ('Head','Module','Repeat','EndCap')])
details=[reopen('FreeCAD reload',joined()),reopen('STEP reload',Part.read(str(Path('step/DockStudy.step').resolve())))]
d.Sizing.set('B2','162 mm');d.recompute()
print('Changed pitch',joined().BoundBox)
assert abs(joined().BoundBox.XLength-588)<1e-5 and joined().isValid()
App.closeDocument(d.Name)
with open('fit_results.csv','w') as f:
    w=csv.writer(f)
    w.writerow(['Assembly','Solids','AABB positive overlap candidates','Solid interferences >1e-5 mm3'])
    w.writerows(runs)
with open('exchange_results.csv','w') as f:
    w=csv.writer(f);w.writerow(['Format','Solid count','Total volume mm3','Overall span mm']);w.writerows(details)
print('Validated model / 162 mm pitch recompute also passed')
