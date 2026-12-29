"""Standalone FreeCAD inspection, formed lengths, dry profiles and one transient assembly stage."""
import sys
from collections import defaultdict, Counter
from kitstep import App, Part, LIST, META, STEP, BOX, loaded, digest
from terminals import HERE, read
from pieces import prepare
from shop import along, record
from machining import match
from parking import power
from solid import X, Z, V, bounds

FILE=HERE/'Harness.FCStd'


def tint(rgb):
    return tuple(int(rgb[i:i+2],16)/255. for i in (0,2,4))


def open_gui():
    import FreeCADGui as Gui
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
    p=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    p.SetInt('CountBackupFiles',0)
    p.SetBool('CreateBackupFiles',False)
    p.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    return Gui


def book(doc):
    table=doc.addObject('Spreadsheet::Sheet','Review')
    table.Label='01   /   Inspection settings'
    for col,text,width in (('A','LOOM     /     HOLD',178),('B','VALUE',105),('C','HOW TO VIEW',520)):
        table.set(col+'1',text)
        table.setColumnWidth(col,width)
    for i,(title,name,value,hint) in enumerate((
        ('Inspection mode','Mode','0','0 installed     1 true paths     2 before Control     3 dry components and fill'),
        ('Cut number','CutNo','0','0 all pieces    1 to 129 for one cut in modes 0 and 1'),
        ('Covers and supports','Cover','1','1 complete    0 remove insulation and retention in installed mode'),
        ('Rebate fills','Fill','1','1 finished    0 as machined in dry detail mode')),2):
        table.set('A'+str(i),title)
        table.set('B'+str(i),value)
        table.setAlias('B'+str(i),name)
        table.set('C'+str(i),hint)
    for n,caption in enumerate((
        'One station in mm. Edit green values. Press V then F to refit the active view.',
        'Read the group properties for endpoints, cut, sleeve and stock. Never add the four alternative views.',
        'The STEP publication and machining document share one finished envelope. No qualification of adhesion.',
        'HOLD    /    No purchase, fabrication, service, programming or energization.'),7):
        table.set('A'+str(n),caption)
        table.mergeCells('A'+str(n)+':C'+str(n))
    table.setBackground('A1:C1',tint('13364D'))
    table.setForeground('A1:C1',tint('FFFFFF'))
    table.setBackground('B2:B5',tint('CEECE1'))
    table.setStyle('A1:C1','bold','add')
    table.setBackground('A10:C10',tint('FCE9D6'))
    table.setStyle('A10:C10','bold','add')
    doc.recompute()
    return table


def props(obj,**values):
    for key,value in values.items():
        obj.addProperty('App::PropertyString',key,'Harness')
        setattr(obj,key,str(value))
        obj.setEditorMode(key,1)


def axis(p,plans):
    lines=[]
    for _,e,_ in along(p,plans):
        a,b=V(e.p.tolist()),V(e.at(e.l).tolist())
        lines.append(Part.Arc(a,V(e.at(e.l*.5).tolist()),b).toShape() if e.r else Part.makeLine(a,b))
    shape=Part.Wire(lines)
    assert shape.isValid() and abs(shape.Length-p.cut)<.00001
    return shape


def valid(doc):
    bad=[(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State]
    assert not bad,bad[:10]


def generate():
    shapes=loaded()
    plans,items,_=prepare()
    parking,_=power(items,shapes)
    dry=match(shapes)
    gui=open_gui()
    doc=App.newDocument('Harness')
    doc.Label='Station loom    /    129 cuts    /    engineering HOLD'
    book(doc)
    later=[]
    def group(key,label,expr='',parent=None):
        g=doc.addObject('App::Part',key)
        g.Label=label
        if parent:
            parent.addObject(g)
        if expr:
            later.append((g,expr))
        return g
    def solid(group,key,label,shape,rgb,instance,**data):
        ob=doc.addObject('Part::Feature',key)
        group.addObject(ob)
        ob.Label=label
        ob.Shape=shape
        props(ob,BodyKey=instance,**data)
        vo=ob.ViewObject
        vo.DisplayMode='Shaded'
        vo.ShapeColor=tint(rgb)
        vo.Deviation=.22
        vo.LineWidth=1.
        vo.AngularDeflection=15.
        return ob
    fitted=group('Fitted','02   /   Installed conductors','Review.Mode == 0 ? 1 : 0')
    props(fitted,StepSHA256=digest(STEP.read_bytes()),Mount='Use once at local XYZ origin in each station')
    paths=group('Axes','03   /   Developed paths','Review.Mode == 1 ? 1 : 0')
    stage=group('Uprights','04   /   Power before Control','Review.Mode == 2 ? 1 : 0')
    parts=group('Dry','05   /   Dry profiles','Review.Mode == 3 ? 1 : 0')
    glue=group('Adhesive','06   /   Flush rebate inserts','Review.Mode == 3 ? Review.Fill : 0')
    turns=group('Junctions','Permanent taps and splices','Review.CutNo == 0 ? 1 : 0',fitted)
    safety=group('Insulation','Covers, boots and supports','Review.CutNo == 0 ? Review.Cover : 0',fitted)
    ids={}
    for r in read(HERE/'Cuts.csv'):
        k,h=r['Piece'],r['ID']
        expr='Review.CutNo == 0 ? 1 : (Review.CutNo == '+str(int(h[1:]))+' ? 1 : 0)'
        owner=group('Run'+h,h+'   /   '+k+'   /   '+r['Group'],expr,fitted)
        ids[k]=owner
        props(owner,CutID=h,FromPin=r['A'],ToPin=r['B'],CopperGroup=r['Group'],
            FromStrip_mm=r['StripA_mm'],ToStrip_mm=r['StripB_mm'],Window=r['Window'],
            Stock=r['Stock']+' '+r['Color']+' '+r['AWG']+' AWG',Cut_mm=r['Each_mm'])
        wire=solid(paths,'Path'+h,h+'   /   '+k,axis(items[k],plans),'DAA14E',k,CutLength_mm=r['Each_mm'])
        wire.ViewObject.DisplayMode='Wireframe'
        wire.ViewObject.LineColor=tint('C46036' if int(r['AWG'])<=14 else '196B80')
        wire.ViewObject.LineWidth=2.
        later.append((wire,expr))
    print('Routes',len(ids),flush=True)
    for i,r in enumerate(read(LIST),1):
        key=r['Instance']
        parent=safety if r['Group'] in ('Protection','Retention') else turns
        if parent is turns:
            prefix=key.rsplit('_',1)[0]
            if prefix in ids and key.rsplit('_',1)[1] not in ('Splice','Saddle','Trunk','Spur'):
                parent=ids[prefix]
        ob=solid(parent,'Installed'+str(i).zfill(4),r['Description']+'   /   '+key,
                 shapes[key],r['RGB'],key,Function=r['Group'],Material=r['Material'],
                 Process=r['Process'],PartNumber=r['Part'],Family=r['Family'],Detail=r['Note'])
        if r['Family'] in ('Mould','Tube'):
            ob.ViewObject.Transparency=44
    for i,(k,v) in enumerate(parking.items(),1):
        solid(stage,'Park'+str(i).zfill(3),k,v,'CC843D' if 'Jacket' in k or 'Upright' in k else '779BB1',k)
    for i,(k,dry_shape,beds) in enumerate(dry,1):
        part,=[r['Part'] for r in read(LIST) if r['Instance']==k]
        solid(parts,'Profile'+str(i).zfill(2),part+'   /   '+k,dry_shape,
              'CFA350' if i<=4 else '446A78',k,PartNumber=part)
        for j,f in enumerate(beds,1):
            key=k+'_L'+str(j)
            solid(glue,'Insert'+str(i).zfill(2)+str(j),'SI 5145   /   '+key,f,'DC564B',key)
    print('Bodies',len(doc.Objects),flush=True)
    doc.recompute()
    for o,expression in later:
        o.setExpression('Visibility',expression)
    doc.recompute()
    valid(doc)
    view=gui.activeDocument().activeView()
    view.setCameraOrientation(App.Rotation(Z,27.).multiply(App.Rotation(X,57.)))
    view.fitAll()
    doc.recompute()
    doc.saveAs(str(FILE))
    print('Saved',FILE.name,flush=True)
    App.closeDocument(doc.Name)


def verify():
    open_gui()
    doc=App.openDocument(str(FILE))
    doc.recompute()
    valid(doc)
    assert doc.Fitted.StepSHA256==digest(STEP.read_bytes())
    cuts={r['Piece']:r for r in read(HERE/'Cuts.csv')}
    listed=read(LIST)
    assert len(listed)==635
    for i,r in enumerate(listed,1):
        ob=doc.getObject('Installed'+str(i).zfill(4))
        assert ob.BodyKey==r['Instance'] and ob.Function==r['Group']
        shape=ob.Shape
        assert len(shape.Solids)==1 and shape.isValid()
        assert abs(shape.Volume-float(r['Volume_mm3']))<.001
        assert max(abs(v-float(r[k])) for v,k in zip(bounds(shape),BOX))<.0001
    for k,r in cuts.items():
        group=doc.getObject('Run'+r['ID'])
        assert group.FromPin==r['A'] and group.ToPin==r['B'] and group.Group
        curve=doc.getObject('Path'+r['ID'])
        assert curve.BodyKey==k and curve.Shape.isValid()
        assert abs(curve.Shape.Length-float(r['Each_mm']))<.00051
    groups=['Fitted','Axes','Uprights','Dry','Adhesive']
    assert len(doc.Uprights.Group)==157 and len(doc.Dry.Group)==13 and len(doc.Adhesive.Group)==6
    assert [doc.getObject(g).Visibility for g in groups]==[True,False,False,False,False]
    for mode,cut,wanted in ((0,35,[1,0,0,0,0]),(1,0,[0,1,0,0,0]),
                            (2,0,[0,0,1,0,0]),(3,0,[0,0,0,1,1])):
        doc.Review.set('B2',str(mode))
        doc.Review.set('B3',str(cut))
        doc.recompute()
        valid(doc)
        assert [doc.getObject(g).Visibility for g in groups]==wanted
        if cut:
            assert doc.RunH035.Visibility and not doc.RunH036.Visibility and not doc.Insulation.Visibility
    doc.Review.set('B5','0')
    doc.recompute()
    assert not doc.Adhesive.Visibility
    print('Reopened',len(doc.Objects),'objects. 635 solids, 129 true paths, cut selector and four view modes.')
    App.closeDocument(doc.Name)


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--write'])
    (generate if sys.argv[1:] else verify)()
