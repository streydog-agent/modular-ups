"""C02 context view. Save a separate copy with all DP1 features except the 7 replaced."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parents[1]/'reports'
sys.path.insert(0,str(D.parent/'kit'))
from model import App,Part,V,Piece,rows,write,palette,bounds,rgb
from build import mesh
import FreeCADGui as Gui
Gui.showMainWindow()
pref=App.ParamGet('User parameter:BaseApp/Preferences/Document')
pref.SetInt('CountBackupFiles',0);pref.SetBool('CreateBackupFiles',False);pref.SetBool('SaveThumbnail',False)
App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
omit={'MP_Bridge','MP_Guard','MP_BridgeBond'}|{'MP_Q'+q+'_Upper' for q in ['502','503','602','603']}
d=App.openDocument(str(D.parent/'Source.FCStd'));d.recompute()
items={r['key']:r for r in rows(D/'Source.csv')}
for o in list(d.Objects):
    if o.TypeId=='App::Part':
        if o.Label=='Cooling':g=o
        o.Visibility=o.Label in ('Cooling','Power')
    if o.TypeId=='Part::Feature' and o.Members in omit:
        d.removeObject(o.Name)
d.Label='C02   /   DP1 source with trial thermal cap   /   HOLD'
trial=App.openDocument(str(D.parent/'parts/fixtures/CoolingTrial.FCStd'));trial.recompute()
new={}
for o in trial.Objects:
    k='C02_'+o.Name
    obj=d.addObject('Part::Feature',k)
    g.addObject(obj)
    obj.Shape=o.Shape.copy()
    obj.Label='C02 / '+o.Label
    for key,val in [('Members',k),('Revision','C02'),('Status','HOLD'),('Unit','Source'),('DeckName','Cooling'),('Item',o.Name)]:
        obj.addProperty('App::PropertyString',key,'Inventory');setattr(obj,key,val)
    obj.ViewObject.ShapeColor=o.ViewObject.ShapeColor
    obj.ViewObject.DisplayMode='Shaded'
    new[k]=obj
App.closeDocument(trial.Name)
App.setActiveDocument(d.Name);d.recompute()
view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll()
out=D.parent/'parts/fixtures/C02.FCStd'
d.saveAs(str(out));App.closeDocument(d.Name)
d=App.openDocument(str(out));d.recompute()
fts={o.Members:o for o in d.Objects if o.TypeId=='Part::Feature'}
assert set(fts)==(items.keys()-omit)|new.keys()
assert all(o.Status=='HOLD' and 'Invalid' not in o.State for o in fts.values())
scene=[]
for k,o in fts.items():
    if o.DeckName not in ('Power','Cooling'):continue
    color=items[k]['rgb'] if k in items else ''.join('%02X'%round(v*255) for v in list(o.ViewObject.ShapeColor)[:3])
    if k in items:
        assert len(o.Shape.Solids)==int(items[k]['solids'])
    scene.append(Piece('Source',o.DeckName,k,o.Label,color,o.Shape))
mesh('C02',scene,Path(sys.argv[1]))
write(D/'C02.csv','context removed added features solids mode status',[
    ['Source',' '.join(sorted(omit)),' '.join(sorted(new)),len(fts),sum(len(o.Shape.Solids) for o in fts.values()),'trial','HOLD']])
App.closeDocument(d.Name)
