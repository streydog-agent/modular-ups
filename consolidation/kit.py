"""Place both populated envelopes and coded tail in both compact-kit configurations."""
from pathlib import Path
from collections import defaultdict
import csv,json,os,subprocess,sys,tempfile
D=Path(__file__).resolve().parent
def save_reviews(out):
    with open(D/'review/Kit.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['state','width_mm','depth_mm','height_mm','features','candidate_pairs','overlaps','routed_boards','reload','release'])
        w.writerows(out)

# Run one FreeCAD process per pose when there is sufficient CPU and RAM.
# Each worker has separate preferences. Both complete the same solid checks.
states=('Deployed','Packed')
if sys.argv[1:]==['--parallel']:
    with tempfile.TemporaryDirectory() as tmp:
        jobs=[]
        for name in states:
            folder=Path(tmp)/name
            folder.mkdir(mode=0o700)
            env=dict(os.environ,HOME=str(folder),XDG_CONFIG_HOME=str(folder),
                     XDG_DATA_HOME=str(folder),XDG_CACHE_HOME=str(folder),
                     XDG_RUNTIME_DIR=str(folder),TMPDIR=str(folder))
            row=folder/'result.json'
            task=subprocess.Popen([sys.executable,'-B',__file__,'--pose',name,str(row)],env=env)
            jobs.append((task,row))
        results=[job.wait() for job,file in jobs]
        if any(results):raise RuntimeError(('FreeCAD failed',results))
        save_reviews([json.loads(file.read_text()) for job,file in jobs])
    sys.exit()
sys.path.insert(0,str(D.parent/'l32/mechanical/source'))
from base import App, Part, V, palette
def extents(shapes):
    """Exact outer dimensions. Skip only parts inside known extreme planes."""
    coarse=[s.BoundBox for s in shapes]
    exact={}
    def limit(attr,sign):
        best=float('-inf')
        for estimate,i in sorted(((sign*getattr(b,attr),i) for i,b in enumerate(coarse)),reverse=True):
            if estimate<=best:break
            if i not in exact:exact[i]=shapes[i].optimalBoundingBox(False,False)
            best=max(best,sign*getattr(exact[i],attr))
        return best
    return [round(limit(k+'Max',1)+limit(k+'Min',-1),4) for k in 'XYZ']

# Reopen the saved file in an independent, non-graphical FreeCAD process.
# This also avoids an offscreen display prompt on the larger Packed file.
if sys.argv[1:2]==['--reload']:
    name=sys.argv[2]
    assert name in states
    check=App.openDocument(str(D/'mechanical'/(name+'.FCStd')))
    check.recompute()
    shapes=[o.Shape for o in check.Objects if o.TypeId=='Part::Feature']
    assert len(shapes)==int(sys.argv[3])
    assert all('Invalid' not in o.State for o in check.Objects)
    size=extents(shapes)
    assert size==[float(v) for v in sys.argv[4:7]],size
    App.closeDocument(check.Name)
    print('Reloaded',name,len(shapes),'features',size,flush=True)
    sys.exit()

def read_source():
    # A large Source file can trigger an invisible Qt progress dialog.
    # Open it in headless mode and read only the per-piece display color
    # from the matching mesh. The exact solids always come from FreeCAD.
    colors=defaultdict(list)
    for feature in json.loads((D/'mechanical/mesh.json').read_text()):
        rgb=feature['color']
        colors[feature['card']].append(tuple(int(rgb[i:i+2],16)/255 for i in (0,2,4)))
    doc=App.openDocument(str(D/'mechanical/Source.FCStd'))
    items=[]
    for group in doc.Objects:
        if group.TypeId!='App::Part':continue
        entries=colors.pop(group.Name)
        assert len(group.Group)==len(entries)
        items.extend((group.Name,p.Label,c,p.Shape.copy()) for p,c in zip(group.Group,entries))
    assert items and not colors
    # Refuse an earlier station even if its shell and pose still fit.
    names=[label for _,label,_,_ in items]
    assert sum(s.startswith('C502   /   APL90A821LH080') for s in names)==1
    assert not any(s.startswith('C503') for s in names)
    assert sum(s.startswith('C502   /   clamp ') for s in names)==2
    assert any(s.startswith('U8401   /   INA241') for s in names)
    App.closeDocument(doc.Name)
    return items

source=read_source()
import FreeCADGui as Gui,layout
Gui.showMainWindow()
prefs=App.ParamGet('User parameter:BaseApp/Preferences/Document')
prefs.SetInt('CountBackupFiles',0)
prefs.SetBool('SaveThumbnail',False)
def import_groups(path,only=None):
    d=App.openDocument(str(path))
    items=[]
    for group in d.Objects:
        if group.TypeId!='App::Part' or (only and only!=group.Name):continue
        for piece in group.Group:
            items.append((group.Name,piece.Label,tuple(piece.ViewObject.ShapeColor[:3]),piece.Shape.copy()))
    assert items
    App.closeDocument(d.Name)
    return items
tail=import_groups(D/'tail/Tail.FCStd')
clock=import_groups(D.parent/'boards/review/Installation.FCStd','ClockHead')
def rgb(c):return tuple(int(palette[c][i:i+2],16)/255 for i in (0,2,4))
def check_kit(items,origins,translations):
    """Check every candidate. Cache rigidly repeated source-internal pairs."""
    def bounds(s):
        b=s.optimalBoundingBox(False,False)
        return b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax
    def overlaps(a,b):
        return (min(a[3],b[3])-max(a[0],b[0])>=1e-6 and
                min(a[4],b[4])-max(a[1],b[1])>=1e-6 and
                min(a[5],b[5])-max(a[2],b[2])>=1e-6)
    boxes=[]
    source_bounds={}
    for j,(g,n,c,s) in enumerate(items):
        if g in translations:
            # The three installed copies have identical orientation.
            shift=translations[g]*2
            key=origins[j]
            if key not in source_bounds:
                source_bounds[key]=tuple(x-dx for x,dx in zip(bounds(s),shift))
            box=tuple(x+dx for x,dx in zip(source_bounds[key],shift))
        else:box=bounds(s)
        boxes.append(box)
    pads={i:[(bounds(t),t) for t in s.Solids] for i,(g,n,c,s) in enumerate(items)
          if n=='Terminal lands'}
    repeated={}
    count=0
    hits=[]
    for i,(g,n,c,s) in enumerate(items):
        assert s.isValid() and s.Solids,(g,n)
        for j in range(i):
            if not overlaps(boxes[i],boxes[j]):continue
            h,m,_,q=items[j]
            count+=1
            # Items with the same Source station name share one rigid
            # transform. Identity refers to the same in-memory input shapes.
            # Cross-unit pairs are always solved on their installed geometry.
            key=(origins[i],origins[j]) if g==h and g.startswith('Source') else None
            if key in repeated:
                volume=repeated[key]
            elif i in pads or j in pads:
                # The same cull as fit.py, including every candidate pad.
                a,b=(i,j) if i in pads else (j,i)
                volume=sum(t.common(items[b][3]).Volume for bound,t in pads[a]
                           if overlaps(bound,boxes[b]))
            else:
                volume=s.common(q).Volume
            if key is not None:repeated[key]=volume
            if volume>1e-5:hits.append((i,g,n,j,h,m,round(volume,6)))
    dims=[round(max(b[k+3] for b in boxes)-min(b[k] for b in boxes),4) for k in range(3)]
    return count,hits,dims

def make(name):
    a,k=layout.define(name)
    nodes=defaultdict(list)
    for g,n,c,s in a.items:
        if g.startswith('Source') or g=='Tail' or n.startswith('S18 |'):continue
        nodes[g].append(('Baseline',n,rgb(c),s))
    nodes['Head']+=clock
    for j in range(1,k+1):nodes['Source'+str(j)]=source
    nodes['Tail']=tail
    items=[]
    origins=[]
    translations={}
    entries=defaultdict(list)
    for g,rows in nodes.items():
        pl=layout.pose(g,name=='Packed',k)
        if g.startswith('Source'):
            assert pl.Rotation.Angle<1e-8
            translations[g]=tuple(pl.Base)
        for category,label,c,shape in rows:
            s=layout.place(shape,pl)
            items.append((g,label,c,s))
            origins.append(id(shape))
            entries[g,category].append((c,s))
    print(name,len(items),'features',flush=True)
    count,hits,dims=check_kit(items,origins,translations)
    assert not hits,hits[:10]
    print(name,dims,count,'candidates',flush=True)
    if name=='Packed':assert dims==[314,282,224]
    doc=App.newDocument(name)
    doc.Label=name+'   /   3 Control C + APL90 sources and 450 W class inverter   /   HOLD'
    parents={}
    cards=0
    for (g,key),parts in entries.items():
        if g not in parents:
            parents[g]=doc.addObject('App::Part','Unit')
            parents[g].Label=g
        isBoard=key in ('Control','Power','ClockHead','Tail')
        cards+=int(isBoard)
        obj=doc.addObject('Part::Feature','Assembly')
        parents[g].addObject(obj)
        obj.Label=g+'   /   '+(key if key!='Baseline' else 'L3.2 envelope')
        obj.Shape=Part.Compound([s for _,s in parts])
        obj.addProperty('App::PropertyString','Qualification','Study').Qualification='Nominal geometry only / HOLD'
        vo=obj.ViewObject
        vo.DisplayMode='Shaded';vo.LineWidth=1.
        vo.DiffuseColor=[c for c,s in parts for face in s.Faces]
        if key in ('Housing','Cooling','Reserved','Dock','Interfaces','Supports'):obj.Visibility=False
    assert cards==8
    doc.recompute()
    v=Gui.activeDocument().activeView()
    v.viewAxonometric();v.fitAll()
    path=str(D/'mechanical'/(name+'.FCStd'))
    doc.saveAs(path)
    App.closeDocument(doc.Name)
    subprocess.run([sys.executable,'-B',__file__,'--reload',name,str(len(entries)),
                    *[str(x) for x in dims]],check=True)
    return [name,*dims,len(items),count,len(hits),cards,'PASS','HOLD']
if len(sys.argv)==4 and sys.argv[1]=='--pose':
    assert sys.argv[2] in states
    Path(sys.argv[3]).write_text(json.dumps(make(sys.argv[2])))
elif not sys.argv[1:]:
    save_reviews([make(n) for n in states])
else:
    raise ValueError("Usage: kit.py [--parallel]")
