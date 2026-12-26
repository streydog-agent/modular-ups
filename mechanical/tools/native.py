"""Native FreeCAD inspection tree and STEP interchange for the DP2 variation."""
import sys,zipfile,math
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import defaultdict
from model import App,Part,V,rgb,bounds,write,rows
from build import records
D=Path(__file__).resolve().parents[1]/'reports'
hidden={'Reserved','Trunk'}
motion={'Fan supply':(0,0,3.6),'Supports':(0,.85,-.45),'Power':(0,0,1.2),'Cooling':(0,0,2.3),
        'Control':(0,0,-.75),'Base':(0,0,-1.3),'Cooler':(0,0,3.6),'Fan':(0,0,3.6),
        'Frame':(0,-2,0),'Fasteners':(0,-2,0),'Conductors':(0,.8,.4),'Hatch':(0,-3.5,0),'Panel':(0,-2,0),'Cartridges':(0,-3,0),'Sockets':(0,-2,0)}
def explode(d):
    sheet=d.addObject('Spreadsheet::Sheet','Review')
    sheet.Label='Inspection only  /  poses in mm'
    sheet.set('A1','DP2      /      HOLD')
    sheet.set('A2','Explode (0 to 45 mm)')
    sheet.set('B2','0 mm')
    sheet.set('A3','0 mm = seated')
    sheet.set('A4','Diagram only')
    sheet.set('A5','No motion clearance')
    sheet.setColumnWidth('A',200);sheet.setColumnWidth('B',100)
    return sheet

def export(name,parts):
    import Import
    cards=records(name,parts)
    d=App.newDocument('Exchange')
    reference={}
    for (unit,family),items in cards.items():
        obj=d.addObject('Part::Feature','Section')
        obj.Label=unit+' / '+family
        if unit in ('Source2','Source3'):
            s=reference[family].translated(V(86*(int(unit[-1])-1),0,0))
        else:
            s=Part.makeCompound([p.shape for p in items])
            if unit=='Source1':reference[family]=s
        obj.Shape=s
    d.recompute()
    Import.export(d.Objects,str(D.parent/(name+'.step')))
    App.closeDocument(d.Name)
    print('STEP',name,len(cards),'groups',flush=True)
    import FreeCADGui as Gui
    Gui.showMainWindow()
    pref=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    pref.SetInt('CountBackupFiles',0);pref.SetBool('CreateBackupFiles',False);pref.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    rev='DP2' if name=='Nest' else 'AUX'
    scope='OCCUPIED PARTS ONLY' if name=='Nest' else 'PARTS AND GAUGES'
    d=App.newDocument(name);d.Label=rev+'   /   '+name+'   /   '+scope+'   /   HOLD'
    groups={};source=name=='Source'
    if source:sheet=explode(d)
    for (unit,family),entries in cards.items():
        group=family if source else unit
        if group not in groups:
            g=groups[group]=d.addObject('App::Part','Section')
            g.Label=group
            if source and group in motion:
                for axis,j in zip('xyz',motion[group]):
                    if j:g.setExpression('Placement.Base.'+axis,'Review.B2 * ('+str(j)+')')
        for items in ([[p] for p in entries] if source else [entries]):
            p=items[0]
            obj=d.addObject('Part::Feature',p.key if source else 'Deck')
            groups[group].addObject(obj)
            obj.Label=(p.title+'    ['+p.key+']') if source else unit+'  /  '+family
            obj.Shape=p.shape if source else Part.makeCompound([q.shape for q in items])
            for key,val in [('Members',' '.join(q.key for q in items)),('Revision',rev),('Status','HOLD'),
                            ('Unit',unit),('DeckName',family),('Item',p.part if source else '')]:
                obj.addProperty('App::PropertyString',key,'Inventory')
                setattr(obj,key,val)
            obj.ViewObject.DisplayMode='Shaded';obj.ViewObject.LineWidth=1
            if source:
                obj.ViewObject.ShapeColor=rgb(p.color)
                if p.key in ('DP2_L501','DP2_L502'):
                    obj.ViewObject.DiffuseColor=[rgb('293842' if s.Volume>100 else 'CDD9D6') for s in p.shape.Solids for f in s.Faces]
            else:obj.ViewObject.DiffuseColor=[rgb(q.color) for q in items for face in q.shape.Faces]
        if (name=='Packed' and group in ('Lid','Clips')) or (source and group in hidden):
            groups[group].Visibility=False
    d.recompute()
    assert all('Invalid' not in o.State for o in d.Objects)
    view=Gui.activeDocument().activeView();view.viewAxonometric()
    if source:view.setCameraOrientation(App.Rotation(V(0,0,1),22).multiply(App.Rotation(V(1,0,0),70)))
    view.fitAll()
    d.saveAs(str(D.parent/(name+'.FCStd')));App.closeDocument(d.Name)
    print('Native',name,len(cards),'decks',flush=True)

def readback_report(name, values, *, regenerate=False):
    """Compare the exact CSV, preserving the recorded evidence during verification."""
    path = D / (name + 'Reopen.csv')
    header = 'pose objects features FCStd_solids STEP_solids FCStd_mm3 STEP_mm3 x0 y0 z0 x1 y1 z1 valid release'
    if regenerate:
        write(path, header, [values])
        return
    with TemporaryDirectory() as temp:
        actual = Path(temp) / path.name
        write(actual, header, [values])
        if not path.is_file():
            raise SystemExit(f'Missing FreeCAD readback report {path}')
        if path.read_bytes() != actual.read_bytes():
            raise SystemExit(f'FreeCAD readback differs from {path}')


def verify(name, *, regenerate=False):
    path=D.parent/(name+'.FCStd')
    with zipfile.ZipFile(path) as a:assert a.testzip() is None
    doc=App.openDocument(str(path));doc.recompute()
    pieces=[o for o in doc.Objects if o.TypeId=='Part::Feature']
    assert all('Invalid' not in o.State for o in doc.Objects)
    m=rows(D/(name+'.csv'));lookup={(r['unit'],r['key']):r for r in m}
    assert len(m)==len(lookup)
    for o in pieces:
        assert o.Shape.isValid() and o.Status=='HOLD'
        members=o.Members.split()
        solids=[o.Shape] if name=='Source' else o.Shape.childShapes()
        assert len(solids)==len(members)
        for k,s in zip(members,solids,strict=True):
            row=lookup.pop((o.Unit,k))
            assert row['deck']==o.DeckName and int(row['solids'])==len(s.Solids)
            assert max(abs(x-float(row[field])) for x,field in zip(bounds(s),'x0 y0 z0 x1 y1 z1'.split()))<.0001,(o.Unit,k,bounds(s),row)
            assert abs(s.Volume-float(row['volume_mm3']))<max(.0001,abs(s.Volume)*1e-5)
    assert not lookup
    if name=='Source':
        sheet=doc.Review
        for mm in [30,0]:
            sheet.set('B2',str(mm)+' mm');doc.recompute()
            for o in doc.Objects:
                if o.TypeId=='App::Part' and o.Label in motion:
                    assert (o.Placement.Base-V(*motion[o.Label])*mm).Length<1e-6
    s=Part.makeCompound([o.Shape for o in pieces])
    size=bounds(s);v=s.Volume;n0=len(s.Solids)
    App.closeDocument(doc.Name)
    t=Part.read(str(D.parent/(name+'.step')))
    print(name,len(pieces),n0,len(t.Solids),v,t.Volume,size,bounds(t),flush=True)
    assert n0==len(t.Solids) and abs(v-t.Volume)<v*1e-5
    assert max(abs(x-y) for x,y in zip(size,bounds(t)))<1e-4
    assert t.isValid()
    values = [name, len(m), len(pieces), n0, len(t.Solids), round(v, 4), round(t.Volume, 4),
              *size, 'PASS', 'HOLD']
    readback_report(name, values, regenerate=regenerate)
