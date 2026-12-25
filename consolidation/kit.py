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
            folder.mkdir()
            env=dict(os.environ,HOME=str(folder),XDG_CONFIG_HOME=str(folder),
                     XDG_DATA_HOME=str(folder),XDG_CACHE_HOME=str(folder))
            row=folder/'result.json'
            task=subprocess.Popen([sys.executable,'-B',__file__,'--pose',name,str(row)],env=env)
            jobs.append((task,row))
        results=[job.wait() for job,file in jobs]
        if any(results):raise RuntimeError(('FreeCAD failed',results))
        save_reviews([json.loads(file.read_text()) for job,file in jobs])
    sys.exit()
sys.path.insert(0,str(D.parent/'l32/mechanical/source'))
from base import App, Part, V, palette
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
    bounds=Part.Compound(shapes).optimalBoundingBox(False,False)
    size=[round(v,4) for v in (bounds.XLength,bounds.YLength,bounds.ZLength)]
    assert size==[float(v) for v in sys.argv[4:7]],size
    App.closeDocument(check.Name)
    print('Reloaded',name,len(shapes),'features',size,flush=True)
    sys.exit()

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
source=import_groups(D/'mechanical/Source.FCStd')
tail=import_groups(D/'tail/Tail.FCStd')
clock=import_groups(D.parent/'boards/review/Installation.FCStd','ClockHead')
def rgb(c):return tuple(int(palette[c][i:i+2],16)/255 for i in (0,2,4))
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
    entries=defaultdict(list)
    for g,rows in nodes.items():
        pl=layout.pose(g,name=='Packed',k)
        for category,label,c,shape in rows:
            s=layout.place(shape,pl)
            items.append((g,label,c,s))
            entries[g,category].append((c,s))
    print(name,len(items),'features',flush=True)
    count,hits=a.check(items)
    assert not hits,hits[:10]
    bb=Part.Compound([item[-1] for item in items]).optimalBoundingBox(False,False)
    dims=[round(x,4) for x in (bb.XLength,bb.YLength,bb.ZLength)]
    print(name,dims,count,'candidates',flush=True)
    if name=='Packed':assert dims==[314,282,224]
    doc=App.newDocument(name)
    doc.Label=name+'   /   3 sources + 450 W class inverter   /   HOLD'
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
