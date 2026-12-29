"""FreeCAD kit, reusable components and structured exchange in two postures.

Generation and readback are separate processes. The native library holds each
component at its design datum once. App::Link occurrences never change the
source model. The inspection setting changes visibility and the display-only
split, leaving packed and deployed register frames unchanged.
"""
from collections import defaultdict
from tempfile import TemporaryDirectory
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import argparse,gzip,shutil
from datum import *
from sources import files,digest,imported
from composition import poses,parts

PARTS='Assembly,Group,Instance,Part,Description,Material,Process,Solids,Volume_mm3,X0_mm,Y0_mm,Z0_mm,X1_mm,Y1_mm,Z1_mm,RGB,Source,Motion,Note,State'
VIEWS=('Separated tiers • layout only','Packed • closed','Packed • lid off','Packed • lower well',
       'Deployed • dry post gauges','Deployed • gauges and empty case')
ORDER=('Base','Stations','Inverter','Tray','Leads','Internal','Lid','Fixture','Park')
LAYERS=('Lower well and tools','Station row','Inverter and interface','Carry tray and restraints',
        'Battery leads','Boot fanouts','Closure','Dry gauges • excluded','Stationary case and covers')


def table(path,head,data):
    with path.open('w',newline='',encoding='utf8') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(head.split(','))
        out.writerows(data)


def source_files():
    for name,path in files().items():
        yield name,path
    root=PHYSICAL/'Station'/'Exchange'
    yield 'Tools',root/'Tools.step'
    yield 'Tool register',root/'Tools.csv'
    for section in ('Station','Load'):
        for typ in ('Poses',section+'Parts'):
            yield section+' '+typ,PHYSICAL/section/'Exchange'/(typ+'.csv')
    for section in ('Station','Harness'):
        yield section+' shared',PHYSICAL/section/'Exchange'/'Parts.csv'
    for name in ('Power','Control'):
        yield name+' colours',PHYSICAL/'Station'/(name+'Colours.csv')


def registers(folder):
    table(folder/'Sources.csv','Component,Path_from_physical,SHA256,State',
          ((k,str(p.relative_to(PHYSICAL)),digest(p),HOLD) for k,p in source_files()))
    table(folder/'Poses.csv','Posture,Layer,Instance,Component,X,Y,Z,Ux,Uy,Uz,Vx,Vy,Vz,Wx,Wy,Wz,State',
          ((state,layer,ref,k,*numbers(f),HOLD)
           for state,data in poses().items() for ref,k,f,layer in data))


def opening():
    import FreeCADGui as gui
    gui.showMainWindow()
    gui.getMainWindow().hide()
    prefs=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    prefs.SetInt('CountBackupFiles',0)
    prefs.SetBool('CreateBackupFiles',False)
    prefs.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    return gui


def rgb(code):
    return tuple(int(code[j:j+2],16)/255. for j in (0,2,4))


def review(doc):
    book=doc.addObject('Spreadsheet::Sheet','Review')
    book.Label='01   •   Select view in B2'
    for col,title,width in (('A','KIT   /   HOLD',170),('B','VIEW',86),('C','INSPECTION   /   FIT ALL AFTER CHANGES',360)):
        book.set(col+'1',title)
        book.setColumnWidth(col,width)
    book.set('A2','View index')
    book.set('B2','0')
    book.setAlias('B2','ViewChoice')
    book.set('C2','Enter an integer from 0 to 5')
    for i,title in enumerate(VIEWS):
        book.set('B'+str(i+4),str(i))
        book.set('C'+str(i+4),title)
    for i,note in enumerate(('Gauges are excluded from the kit. No battery is specified.',
                             'Visible assembly instances link to hidden component definitions.',
                             'OFFLINE REVIEW ONLY   /   NO BUILD   /   NO ENERGIZATION'),11):
        book.set('A'+str(i),note)
        book.mergeCells('A%d:C%d'%(i,i))
    book.setStyle('A1:C1','bold','add')
    book.setForeground('A1:C1',rgb('FFFFFF'))
    book.setBackground('A1:C1',rgb(INK))
    book.setBackground('B2:B2',rgb('CEF2E7'))
    book.setStyle('B2:B2','bold','add')
    book.setBackground('A13:C13',rgb('FBE1CE'))
    return book


def assess(doc):
    bad=[(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State]
    assert not bad,bad[:10]


def child(doc,parent,typ,name,title):
    obj=doc.addObject(typ,name)
    if parent is not None:
        parent.addObject(obj)
    obj.Label=title
    return obj


def part(doc,parent,name,title):
    return child(doc,parent,'App::Part',name,title)


def properties(o,**info):
    for key,v in info.items():
        o.addProperty('App::PropertyString',key,'Kit register')
        setattr(o,key,str(v))


def masters(doc,ex):
    lib=part(doc,None,'Definitions','90   •   Component definitions   /   keep hidden')
    units={}
    summaries={}
    local=[]
    for group in (parts(cores=True),(imported(name) for name in files())):
        for m in group:
            ref=m.name
            assert ref not in units
            # Group each subtree once. Updating a growing group for every
            # individual wire or fastener makes redraw cost quadratic.
            root=part(doc,None,'Def_'+ref,ref)
            bodies=[]
            units[ref]=root
            if ref in files():
                path=files()[ref]
                properties(root,SourcePath=path.relative_to(PHYSICAL),SourceSHA256=digest(path),ReleaseState=HOLD)
            else:
                assert m.shape.isValid(),ref
                local.extend(m.rows())
            volume=0.
            count=0
            for p in m.items.values():
                o=child(doc,None,'Part::Feature','Piece',p.label+'   ·   '+p.ref)
                bodies.append(o)
                o.ViewObject.DisplayMode='Shaded'
                o.ViewObject.ShapeColor=rgb(p.color)
                o.ViewObject.LineWidth=1
                o.ViewObject.Deviation=.24
                o.ViewObject.AngularDeflection=16.
                o.Shape=p.shape
                properties(o,InstanceID=p.ref,StockCode=p.part,MaterialCode=p.material,Operation=p.process,
                           MotionRole=p.role,ConstraintNote=p.note,ReleaseState=HOLD)
                volume+=p.shape.Volume
                count+=len(p.shape.Solids)
            root.Group=bodies
            print('Definition',ref,len(m.items),count,round(volume,3),flush=True)
            summaries[ref]=(count,volume)
    table(ex/'CaseParts.csv',PARTS,local)
    lib.Group=list(units.values())
    lib.Visibility=False
    doc.recompute()
    assess(doc)
    return units,summaries


def assemblies(doc,units,summaries):
    roots={}
    predicted={}
    used=set()
    for j,(state,items) in enumerate(poses().items()):
        root=part(doc,None,state,('%d0   •   '%(j+1))+state)
        roots[state]=root
        root.setExpression('Visibility','Review.ViewChoice '+('<' if not j else '>=')+' 4 ? 1 : 0')
        groups={}
        for n,layer in enumerate(ORDER):
            if not any(it[-1]==layer for it in items):
                continue
            o=part(doc,root,state+layer,'%02d   •   %s'%(n+1,LAYERS[n]))
            groups[layer]=o
            if state=='Packed' and layer in ('Tray','Leads','Internal'):
                o.setExpression('Visibility','Review.ViewChoice == 3 ? 0 : 1')
                o.setExpression('Placement.Base.x','Review.ViewChoice == 0 ? 450 mm : 0 mm')
                o.setExpression('Placement.Base.z','Review.ViewChoice == 0 ? -87.3 mm : 0 mm')
            if layer=='Lid':
                o.setExpression('Visibility','Review.ViewChoice == 1 ? 1 : 0')
            if layer=='Park':
                o.setExpression('Visibility','Review.ViewChoice == 5 ? 1 : 0')
        assert len({it[0] for it in items})==len(items)
        children={layer:[] for layer in groups}
        solids=0
        vol=0.
        for ref,key,f,layer in items:
            link=child(doc,None,'App::Link','Unit',ref)
            children[layer].append(link)
            link.LinkedObject=units[key]
            link.Label=ref+'   ·   '+key
            link.Placement=f.placement()
            used.add(key)
            solids+=summaries[key][0]
            vol+=summaries[key][1]
        for name,group in groups.items():
            group.Group=children[name]
        predicted[state]=(len(items),solids,vol)
    assert used==set(units),used.symmetric_difference(units)
    doc.recompute()
    assess(doc)
    return roots,predicted


def mode(doc,index):
    doc.Review.set('B2',str(index))
    doc.recompute()
    assess(doc)
    assert not doc.Definitions.Visibility and doc.Packed.Visibility==(index<4)
    assert doc.Deployed.Visibility==(index>=4) and doc.PackedLid.Visibility==(index==1)
    assert doc.PackedLeads.Visibility==(index!=3) and doc.DeployedPark.Visibility==(index==5)
    for layer in ('Tray','Leads','Internal'):
        b=doc.getObject('Packed'+layer).Placement.Base
        assert (b-(V(450.,0.,-87.3) if index==0 else O)).Length<.0001


def exchange(doc,roots,predicted,ex):
    import Import
    env=[]
    for j,state in enumerate(('Packed','Deployed')):
        mode(doc,1 if j==0 else 5)
        count,solids,volume=predicted[state]
        a=roots[state].Shape
        print('Root',state,count,solids,len(a.Solids),round(volume,3),flush=True)
        assert len(a.Solids)==solids
        box=dim(a)
        if state=='Packed':
            assert box==(0.,0.,-1.6,L,D,H),box
        out=ex/(state+'.step.gz')
        with TemporaryDirectory() as d:
            path=Path(d)/out.stem
            Import.export([roots[state]],str(path))
            with path.open('rb') as fi,out.open('wb') as raw:
                with gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=6) as fo:
                    shutil.copyfileobj(fi,fo)
        print('Export',out.name,out.stat().st_size,box,flush=True)
        env.append([state,out.name,count,solids,round(volume,4),*box,out.stat().st_size,digest(out),HOLD])
    table(ex/'Envelopes.csv','Component,Path,Entries,Solids,Volume_mm3,MinX,MinY,MinZ,MaxX,MaxY,MaxZ,Bytes,SHA256,State',env)


def build(dest):
    ex=dest/'Exchange'
    ex.mkdir(parents=True,exist_ok=True)
    gui=opening()
    doc=App.newDocument('Kit')
    doc.Label='Distributed 450   /   complete travel kit   /   HOLD'
    review(doc)
    doc.recompute()
    units,summaries=masters(doc,ex)
    registers(ex)
    assert all(units[key].SourceSHA256==digest(path) for key,path in files().items())
    roots,predicted=assemblies(doc,units,summaries)
    mode(doc,0)
    view=gui.activeDocument().activeView()
    view.setCameraOrientation(App.Rotation(Z,-4.5).multiply(App.Rotation(X,29.)))
    view.fitAll()
    doc.recompute()
    assess(doc)
    doc.saveAs(str(dest/'Kit.FCStd'))
    print('Native',len(doc.Objects),'objects',len(units),'definitions',flush=True)
    exchange(doc,roots,predicted,ex)
    App.closeDocument(doc.Name)


def metrics(shape,r):
    expected=[float(r[a+b]) for a in ('Min','Max') for b in 'XYZ']
    v=shape.Volume
    box=dim(shape)
    n=len(shape.Solids)
    print('Readback',r['Component'],n,round(v,3),box,flush=True)
    assert n==int(r['Solids']) and abs(v-float(r['Volume_mm3']))<max(.01,1.e-5*v)
    assert max(abs(a-b) for a,b in zip(box,expected))<.001
    return n,*box,round(v,3)


def check_library(doc,ex):
    local=defaultdict(dict)
    for r in rows(ex/'CaseParts.csv'):
        by_id=local[r['Assembly']]
        assert r['Instance'] not in by_id
        by_id[r['Instance']]=r
    sources=files()
    refs=doc.Definitions.Group
    assert {r.Name for r in refs}=={'Def_'+k for k in set(sources)|set(local)}
    count=0
    for root in refs:
        name=root.Name[4:]
        assert root.Visibility and root.Group
        if name in sources:
            assert root.SourceSHA256==digest(sources[name])
            assert root.SourcePath==str(sources[name].relative_to(PHYSICAL))
        else:
            assert [o.InstanceID for o in root.Group]==list(local[name])
        for o in root.Group:
            count+=1
            assert o.Visibility and o.ReleaseState==HOLD
            if name in local:
                r=local[name][o.InstanceID]
                assert (o.StockCode,o.MaterialCode,o.Operation)==(r['Part'],r['Material'],r['Process'])
                assert len(o.Shape.Solids)==int(r['Solids'])
                assert abs(o.Shape.Volume-float(r['Volume_mm3']))<.001
                edges=[float(r[axis+i+'_mm']) for i in '01' for axis in 'XYZ']
                assert max(abs(a-b) for a,b in zip(bounds(o.Shape),edges))<.001
    print('Native library',len(refs),'components,',count,'body records',flush=True)


def check_native(dest):
    opening()
    doc=App.openDocument(str(dest/'Kit.FCStd'))
    assert doc.Review.ViewChoice==0
    ex=dest/'Exchange'
    check_library(doc,ex)
    native=dest/'Kit.FCStd'
    size,sha=native.stat().st_size,digest(native)
    reg={r['Component']:r for r in rows(ex/'Envelopes.csv')}
    tables=poses()
    found=[]
    for index in (0,1,2,3,4,5):
        mode(doc,index)
        if index not in (1,5):
            continue
        root=doc.Packed if index==1 else doc.Deployed
        name=root.Name
        actual=[o for layer in root.Group for o in layer.Group]
        assert len(actual)==len(tables[name])==int(reg[name]['Entries'])
        for layer in root.Group:
            assert layer.Visibility
            expected=[(ref,k,f) for ref,k,f,g in tables[name] if name+g==layer.Name]
            for o,(ref,k,f) in zip(layer.Group,expected,strict=True):
                assert o.Visibility and o.LinkedObject.Name=='Def_'+k
                assert o.Label.startswith(ref+'   ·   '+k)
                assert (o.Placement.Base-f.p).Length<1.e-6
                assert all((o.Placement.Rotation.multVec(v)-t).Length<1.e-6
                           for v,t in zip((X,Y,Z),(f.u,f.v,f.w)))
        found.append(('FCStd',name,*metrics(root.Shape,reg[name]),size,sha,HOLD))
    App.closeDocument(doc.Name)
    return found


def check_step(dest,r):
    from sources import unwrap
    path=dest/'Exchange'/r['Path']
    assert path.stat().st_size==int(r['Bytes']) and digest(path)==r['SHA256']
    print('Reopening',path,flush=True)
    shape=unwrap(path)
    print('Imported',r['Component'],flush=True)
    result=metrics(shape,r)
    assert shape.isValid(),path
    print('Valid',path.name,flush=True)
    return 'STEP',r['Component'],*result,r['Bytes'],r['SHA256'],HOLD


def check(dest,write):
    ex=dest/'Exchange'
    with TemporaryDirectory() as d:
        registers(Path(d))
        for name in ('Sources','Poses'):
            file=name+'.csv'
            assert (ex/file).read_bytes()==(Path(d)/file).read_bytes(),file
        out=Path(d)/'Readback.csv'
        manifest=rows(ex/'Envelopes.csv')
        assert [r['Component'] for r in manifest]==['Packed','Deployed']
        # Separate processes keep the independent STEP imports out of the
        # FreeCAD GUI session. Use CASE_LOW_MEMORY=1 for serial readback.
        if os.environ.get('CASE_LOW_MEMORY')=='1':
            data=check_native(dest)+[check_step(dest,r) for r in manifest]
        else:
            with ProcessPoolExecutor(2,mp_context=get_context('spawn')) as pool:
                jobs=[pool.submit(check_step,dest,r) for r in manifest]
                data=check_native(dest)+[job.result() for job in jobs]
        table(out,'Format,Posture,Solids,MinX,MinY,MinZ,MaxX,MaxY,MaxZ,Volume_mm3,Bytes,SHA256,State',data)
        if write:
            shutil.copyfile(out,ex/out.name)
        else:
            assert out.read_bytes()==(ex/out.name).read_bytes()
    print('Both postures and all six native views checked.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('operation',choices=('build','verify','check'))
    parser.add_argument('folder',type=Path,nargs='?',default=HERE)
    a=parser.parse_args()
    if a.operation=='build':
        build(a.folder.resolve())
    else:
        check(a.folder.resolve(),a.operation=='verify')
