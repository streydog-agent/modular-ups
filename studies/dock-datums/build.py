"""Generate native parts from analytic recipe, assemblies and checks. FreeCAD 1.0."""
from core import *
import FreeCADGui as Gui
import importlib.util, os, hashlib, argparse, tempfile
from zipfile import ZipFile

def code_model(name):
    src=ROOT/'housings'/name/'model.py'
    spec=importlib.util.spec_from_file_location(name,src)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def rgb(c):
    return tuple(int(palette[c][i:i+2],16)/255 for i in (0,2,4))

def begin():
    Gui.showMainWindow()
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('CreateBackupFiles',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)

def center(s):
    return sum((b.CenterOfMass*b.Volume for b in s.Solids), V())/s.Volume

def verify_shape(s,t):
    assert s.isValid() and t.isValid() and t.Solids and len(s.Solids)==len(t.Solids)
    assert abs(t.Volume-s.Volume)<1e-5*max(s.Volume,1),(t.Volume,s.Volume)
    assert max(abs(a-b) for a,b in zip(bounds(s),bounds(t)))<1e-4,(bounds(s),bounds(t))
    assert (center(s)-center(t)).Length<1e-4

def save(doc,path,ref,native_part=None,trial=None):
    doc.recompute()
    assert not any('Invalid' in ob.State for ob in doc.Objects),[(ob.Name,ob.State) for ob in doc.Objects if 'Invalid' in ob.State]
    cam=Gui.activeDocument().activeView()
    cam.viewAxonometric()
    cam.fitAll()
    native=path.with_suffix('.FCStd')
    neutral=path.with_suffix('.step')
    doc.saveAs(str(native))
    App.closeDocument(doc.Name)
    with ZipFile(native) as f:assert f.testzip() is None
    check=App.openDocument(str(native))
    check.recompute()
    if native_part:
        s=check.getObject(native_part).Shape.copy()
        assert all(ob.State[0]!='Invalid' for ob in check.Objects)
    else:
        obs=[ob for ob in check.Objects if ob.Name.startswith('MECH_')]
        assert all(ob.Shape.isValid() and ob.Shape.Solids for ob in obs)
        s=compound([ob.Shape for ob in obs])
        if trial:trial(check)
    verify_shape(ref,s)
    App.closeDocument(check.Name)
    ref.exportStep(str(neutral))
    t=Part.read(str(neutral))
    verify_shape(ref,t)
    return [path.name,len(s.Solids),len(t.Solids),round(s.Volume,5),round(t.Volume,5),round((center(s)-center(t)).Length,8),'PASS','HOLD']

def native_part(l,path):
    d=App.newDocument('Part_'+l.code)
    f=l.construct(d)
    verify_shape(l.shapes[0],f.Shape)
    f.ViewObject.ShapeColor=rgb(l.color)
    f.ViewObject.LineWidth=1
    for k,v in [('PartNumber',l.code),('Revision',REV),('Stock',l.material),('Instruction',l.note),('Release','HOLD')]:
        f.addProperty('App::PropertyString',k,'Manufacturing')
        setattr(f,k,v)
    return save(d,path/l.code,l.shapes[0],f.Name)

def set_controls(doc,labels):
    sheet=doc.addObject('Spreadsheet::Sheet','Motion')
    sheet.set('A1','M01 • review only')
    for i,(name,desc) in enumerate(labels,2):
        cell='B'+str(i)
        sheet.set('A'+str(i),name)
        sheet.set(cell,'0 mm')
        sheet.setAlias(cell,name)
        sheet.set('C'+str(i),desc)
    for a,w in [('A',160),('B',90),('C',450)]:sheet.setColumnWidth(a,w)
    doc.recompute()
    return sheet

def add_object(doc,groups,g,n,c,s,tool=False):
    if g not in groups:groups[g]=doc.addObject('App::DocumentObjectGroup',g)
    p=doc.addObject('Part::Feature',('TOOL_' if tool else 'MECH_')+g)
    groups[g].addObject(p)
    p.Label=n
    p.Shape=s
    p.ViewObject.ShapeColor=rgb(c)
    p.ViewObject.LineWidth=1
    p.ViewObject.DisplayMode='Flat Lines'
    if tool:
        p.ViewObject.Transparency=65
        p.Visibility=False
    return p

def expression(p,axis,control,factor=1):
    initial=getattr(p.Placement.Base,axis.lower())
    p.setExpression('Placement.Base.'+axis.lower(),f'{initial:.8f} mm + Motion.{control} * {factor}')

def assembly(a):
    d=App.newDocument(a.name.title()+'_M01')
    set_controls(d,[('Lift','Lift top group after removing screws and unplugging controls'),('Drop','Lower floor after freeing all bonds and harnesses')])
    groups={}
    trial_ids={}
    items=a.items()
    rows=[]
    for g,n,c,s in items:
        p=add_object(d,groups,g,n,c,s)
        if g in ['Cooler','Fan','Lid'] or (g in ('Panel','Shutter') and bounds(s)[2]>=104):
            expression(p,'Z','Lift')
            trial_ids[p.Name]=1
        if g=='Base' or n.startswith('S04 ') or n.startswith('H05 '):
            expression(p,'Z','Drop',-1)
            trial_ids[p.Name]=-1
        rows.append([p.Name,g,n,len(s.Solids),*bounds(s),round(s.Volume,6)])
    for n,s in a.tools:add_object(d,groups,'Gauges',n,'red',s,True)
    output(a.assy/'Inventory.csv','object group label solids x0 y0 z0 x1 y1 z1 volume_mm3',rows)
    def trial(doc):
        for cell in ['B2','B3']:
            doc.Motion.set(cell,'24 mm')
        z={key:doc.getObject(key).Placement.Base.z for key in trial_ids}
        doc.recompute()
        for key,direction in trial_ids.items():assert abs(doc.getObject(key).Placement.Base.z-z[key]-24*direction)<1e-5
        assert len(trial_ids)>4
    return save(d,a.assy/'Assembly',compound([r[-1] for r in items]),trial=trial)

def cull(items):
    bb=[bounds(s) for _,_,_,s in items]
    count=h=0
    hits=[]
    for i,(g,n,c,s) in enumerate(items):
        assert s.isValid() and s.Solids,(g,n)
        for j,(k,m,_,q) in enumerate(items[:i]):
            count+=1
            if not positive(bb[i],bb[j]):continue
            h+=1
            v=s.common(q).Volume
            if v>1e-5:hits.append([g,n,k,m,round(v,7)])
    return count,h,hits

def tool_access(a):
    rows=[]
    items=a.items()
    boxes=[bounds(item[3]) for item in items]
    for name,s in a.tools:
        hits=[]
        for (g,n,_,q),bb in zip(items,boxes):
            if name.startswith(('Board','J2201')) and (g in ('Lid','Fasteners') or bb[2]>=99):continue
            if g=='Supervisor' and n.startswith('J2201'):continue
            if positive(bounds(s),bb) and s.common(q).Volume>1e-5:hits.append(n)
        rows.append([name,'cover off' if name.startswith(('Board','J2201')) else 'as seated',len(hits),', '.join(hits) or 'clear','HOLD'])
    output(a.assy/'Access.csv','gauge state hits obstacles release',rows)

def docs(a):
    rows=[]
    ops=[]
    for l in a.lines.values():
        assert l.shapes
        rows.append([l.code,REV,l.title,'ea',len(l.shapes),l.category,l.code if l.category=='MAKE' else 'RFQ',l.material,l.price,l.stage,'HOLD'])
        for i,o in enumerate(l.ops,1):
            ops.append([l.code,i,'CUT' if o.subtract else 'KEEP',o.kind,*o.xyz,o.axis,*list(o.dims)+['']*(3-len(o.dims)),o.radius,o.note])
    output(a.assy/'Parts.csv','item rev description unit qty_per_assembly buy_make drawing material estimate_usd_each stage status',rows)
    output(a.shop/'Features.csv','item feature op type x y z axis width_or_radius depth_or_height_or_R2 height_if_box_or_cone edge_R callout',ops)
    output(a.shop/'Instances.csv','item ordinal x_min y_min z_min x_max y_max z_max',[[l.code,i,*bounds(s)] for l in a.lines.values() for i,s in enumerate(l.shapes,1)])
    paths=[D/'parameters.json',D/'core.py',D/'joint.py',D/'build.py',a.assy/'model.py']
    paths+=([ROOT/'consolidation/mechanical/Source.FCStd'] if a.name=='source' else
            [ROOT/'consolidation/head/Head.FCStd',ROOT/'consolidation/controller/Parts.csv',ROOT/'studies/controller-architecture/Ports.csv'])
    output(a.assy/'Inputs.csv','path sha256',[(p.relative_to(ROOT),hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths])

def run(name,mode):
    print('START',name,mode,flush=True)
    a=code_model(name).make()
    docs(a)
    if mode not in ['prints','checks']:begin()
    print('MODELED',len(a.items()),flush=True)
    if mode in ('all','parts'):
        rows=[]
        for l in a.lines.values():
            if l.category!='MAKE':continue
            rows.append(native_part(l,a.assy/'parts'))
            print('PART_OK',l.code,flush=True)
        output(a.assy/'PartsReopen.csv','item FCStd_solids STEP_solids FCStd_mm3 STEP_mm3 centroid_delta_mm check release',rows)
    if mode in ('all','assembly'):
        row=assembly(a)
        output(a.assy/'AssemblyReopen.csv','item FCStd_solids STEP_solids FCStd_mm3 STEP_mm3 centroid_delta_mm check release',[row])
        print('ASSEMBLY_OK',row,flush=True)
    if mode in ('all','checks'):
        tool_access(a)
        pairs,narrow,hits=cull(a.items())
        output(a.assy/'Interference.csv','group label other_group other_label common_mm3',hits)
        output(a.assy/'Audit.csv','features pairs narrow hits release',[[len(a.items()),pairs,narrow,len(hits),'HOLD']])
        print('AUDIT',pairs,narrow,hits[:15],flush=True)
    if mode in ('all','prints'):
        import prints
        prints.issue(a)
    print('DONE',name,mode,flush=True)
if __name__=='__main__':
    run(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else 'all')
