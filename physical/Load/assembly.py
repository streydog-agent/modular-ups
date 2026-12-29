"""Self-contained FreeCAD assembly. Fixed cable endpoints and formed steel."""
from load_exchange import *
from formed import Native,put
from sheet import Plate,Channel
from leads import Run
import carrier
import braces

TARGET=HERE/'Load.FCStd'
COLOURS=HERE/'InverterColours.csv'
PCB=BOARD/'Inverter.step'
REOPEN=HERE/'Reopen.csv'
FEATURES=(
    ('Deployment','Active',0,'0 packed    1 deployed'),
    ('Panel skins','Closed',1,'0 hide service covers'),
    ('Board','PCB',1,'0 hide the populated carrier'),
    ('Display tools','ShowTools',0,'1 shows the two loose case hooks'),
    ('Cord hardware','Cords',1,'0 hide the interchangeable snapshots'),
    ('Service motion','Lift', '0 mm','0 to 50 mm for cover study only'),
)
ROW={a:'B'+str(i) for i,(_,a,v,n) in enumerate(FEATURES,2)}
CHARTS={'LoadAdapter':'01   Dock and control harness','LoadOEM':'02   Inverter and protective bed',
        'LoadBranch':'03   Breaker and pressure grips','LoadStored':'04   Travel wiring and guards',
        'LoadExpanded':'05   Deployed wiring and guards','LoadParking':'06   Parking plate',
        'Inverter':'07   Populated carrier','Interface':'08   Station joint references',
        'Guard':'09   Packed joint covers','Mated':'10   Mated bracket','Braces':'11   Case tools'}
VISIBLE={'LoadStored':'Review.Active == 0 ? Review.Cords : 0',
         'LoadExpanded':'Review.Active == 1 ? Review.Cords : 0',
         'LoadParking':'1 - Review.Active','Inverter':'Review.PCB',
         'Guard':'1 - Review.Active','Mated':'Review.Active','Braces':'Review.ShowTools'}
COVER=('QLid','QWell','GuardGuide','GuardStop','QShutter')
PANELS=('FrontStop','SideBand','DockRoof','FrontBand','FuseBlank','PolePanel','SwitchDoor')
OFFSETS={'LoadOEM':OEM_MOVE,'LoadBranch':BRANCH_MOVE}

def tone(code):
    return tuple(int(code[i:i+2],16)/255. for i in (0,2,4))

def configure():
    FreeCADGui.showMainWindow()
    FreeCADGui.getMainWindow().hide()
    prefs=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    prefs.SetInt('CountBackupFiles',0)
    prefs.SetBool('CreateBackupFiles',False)
    prefs.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)

def colours():
    with COLOURS.open() as stream:rows=list(csv.reader(stream))
    assert rows[1][1]==digest(PCB)
    paint=[]
    for first,last,rgb in rows[3:]:
        assert len(paint)+1==int(first)
        paint.extend([tone(rgb)]*(int(last)-int(first)+1))
    assert len(paint)==66
    return paint

def tab(doc,title,tag,data):
    b=doc.addObject('Spreadsheet::Sheet',tag)
    b.Label=title
    for col,header,w in (('A',tag.upper()+'   /   HOLD',185),('B','VALUE',115),('C','INSPECTION',310)):
        b.set(col+'1',header)
        b.setColumnWidth(col,w)
    for n,(label,key,v,helptext) in enumerate(data,2):
        j=str(n)
        b.set('A'+j,label)
        b.set('B'+j,str(v))
        b.setAlias('B'+j,key)
        b.set('C'+j,helptext)
    b.setStyle('A1:C1','bold','add')
    b.setBackground('A1:C1',tone('18374C'))
    b.setForeground('A1:C1',tone('FFFFFF'))
    b.setBackground('B2:B'+j,tone('CFEBE2'))
    j=str(n+2)
    b.set('A'+j,'Unpowered design review only. Recheck clearances and flats after any edit.')
    b.mergeCells('A'+j+':C'+j)
    b.setBackground('A'+j+':C'+j,tone('F4E4D4'))
    return b

def stockparts(items):
    return [p for unit in items.values() for p in unit.items.values()
            if isinstance(p.native,(Plate,Channel)) and p.ref!='Transfer']

def aliases(p):
    a=p.native.m
    return ('Gauge'+str(round(10*a.thickness)),'Radius'+str(round(10*a.inside)))

def sheetdata(items):
    by={}
    for p in stockparts(items):
        g,r=aliases(p)
        a=p.native.m
        by.setdefault(g,(a.stock+' thickness',g,mm(a.thickness)+' mm','Independent sheet gauge'))
        if isinstance(p.native,Channel):by.setdefault(r,('Bend inside',r,mm(a.inside)+' mm','Trial inner tool radius'))
    return [by[k] for k in sorted(by)]

def validate(doc):
    invalid=[(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State]
    assert not invalid,invalid[:20]

def props(o,values):
    for k,v in values.items():
        o.addProperty('App::PropertyString',k,'Register')
        setattr(o,k,str(v))

def interface():
    packed=station(True)
    active=station(False)
    m={name:Model(name) for name in ('Interface','Guard','Mated')}
    for key,item in packed.items.items():
        m['Interface' if key in active.items else 'Guard'].items[key]=item
    for key,item in active.items.items():
        if key not in packed.items:m['Mated'].items[key]=item
    return m

def show(o,p,name):
    o.Label=p.label+'   ·   '+p.ref
    o.ViewObject.DisplayMode='Shaded'
    o.ViewObject.ShapeColor=tone(p.color)
    o.ViewObject.LineWidth=1.
    o.ViewObject.Deviation=.20
    o.ViewObject.AngularDeflection=12.
    props(o,dict(AssemblyID=name,InstanceID=p.ref,StockCode=p.part,
          MaterialCode=p.material,Operation=p.process,SourceDrawing=p.origin,
          MotionRole=p.role,ConstraintNote=p.note,ReleaseState=HOLD))
    if isinstance(p.native,Run):
        r=p.native
        props(o,dict(RouteLength=mm(r.length),MinBend=mm(r.minimum),
              StartPoint=pstr(r.start),EndPoint=pstr(r.pos)))

def part(doc,parent,key,title):
    return put(doc,parent,'App::Part',key,title)

def build():
    items=inventory()
    b=Model('Inverter')
    b.add('PCB','C4   •   73 × 28   •   66 bodies',carrier.board(),GREEN,'FR4','PCB',
          'Inverter PCB',origin='Inverter/Inverter.step')
    items['Inverter']=b
    items.update(interface())
    items['Braces']=braces.packed()
    configure()
    d=App.newDocument('LoadEnd')
    d.Label='Distributed 450   /   load and branch   /   HOLD'
    tab(d,'00   •   Display and posture','Review',FEATURES)
    tab(d,'00   •   Nominal metalwork','Stock',sheetdata(items))
    d.recompute()
    pending=[]
    folded=[]
    for name,title in CHARTS.items():
        unit=items[name]
        g=part(d,None,'Group_'+name,title)
        if name in VISIBLE:pending.append((g,VISIBLE[name]))
        if name in OFFSETS:
            g.setExpression('Placement.Base.x',mm(OFFSETS[name].x)+' mm * Review.Active')
        if name=='Braces':g.Placement=App.Placement(V(-355,234,0),App.Rotation())
        groups={}
        for p in unit.items.values():
            role=p.group
            if p.ref in PANELS:role='Service panels'
            if p.ref.startswith(COVER):role='Branch cover'
            if role not in groups:
                groups[role]=part(d,g,'Assembly',role)
                if role in ('Service panels','Branch cover'):
                    pending.append((groups[role],'Review.Closed'))
                    if role=='Branch cover':
                        groups[role].setExpression('Placement.Base.z','Review.Lift')
            h=groups[role]
            if isinstance(p.native,(Channel,Plate)) and p.ref!='Transfer':
                maker=Native(d,h,p)
                a,r=aliases(p)
                maker.gauge='Stock.'+a
                maker.radius='Stock.'+r
                if p.ref=='Bed':
                    # Spot faces on the upper side after waterjet profiling.
                    maker.sheet.tools.extend(cyl(13.6,(x,y,p.native.t+.10),-.90*Z)
                            for x in (-261.75,-141.75) for y in (88.5,178.5))
                o=maker.build()
                folded.append((maker,o,p))
            else:
                o=put(d,h,'Part::Feature','Piece',p.label)
                o.Shape=p.shape
            show(o,p,name)
            if name=='Inverter':
                props(o,dict(SourceSHA256=digest(PCB),BoardBasis='(-z-0.04, 169-y, 84-x)'))
                palette=colours()
                o.ViewObject.DiffuseColor=[c for t,c in zip(o.Shape.Solids,palette,strict=True) for _ in t.Faces]
        print(name,len(unit.items),'pieces',len(d.Objects),'objects',flush=True)
    d.recompute()
    for maker,obj,p in folded:
        maker.close(obj)
        a=obj.Shape
        assert a.isValid() and len(a.Solids)==len(p.shape.Solids),p.ref
        assert all(abs(x-y)<.0002 for x,y in zip(bounds(a),bounds(p.shape))),p.ref
        assert abs(a.Volume-p.shape.Volume)<.001,(p.ref,a.Volume,p.shape.Volume)
    for o,expr in pending:o.setExpression('Visibility',expr)
    d.recompute()
    validate(d)
    v=FreeCADGui.activeDocument().activeView()
    v.setCameraOrientation(App.Rotation(Z,26.).multiply(App.Rotation(X,53.)))
    v.fitAll()
    d.recompute()
    d.saveAs(str(TARGET))
    print('Saved',TARGET.name,len(folded),'editable metal profiles',len(d.Objects),'total',flush=True)
    App.closeDocument(d.Name)

if __name__=='__main__':
    if '--colour' in sys.argv:
        from pcbview import table
        COLOURS.write_text(table('Inverter'))
        print('Board colours',len(colours()))
    else:build()
