"""Native station detail assembly, shared seam and two exact PCB references.

The file is standalone. Native stock, bends, apertures, visibility and service
parameters are deliberately separate from the uneditable supplier envelopes.
"""
from datums import HERE,PHYSICAL
from station import *
from formed import Native,put,feeddoc
from shared import exchanges
from boards import native as boardshape
from pcbview import palette
from wired import installed as loom,EX as LOOM_FILES
import hashlib


TARGET=HERE/'Station.FCStd'
READBACK=HERE/'Reopen.csv'
POSES=(
    ('Battery boot',0,'BootSeated','0 guarded    1 mated'),
    ('S02 appointment',0,'PilotFitted','0 blank    1 unique pilot'),
    ('Last position',1,'KeyFitted','0 adjacent bridge    1 end key'),
    ('Load dock',0,'Docked','0 A guard    1 INV joint'),
    ('Hood visible',1,'ShowHood','0 open for review    1 closed'),
    ('Parking detail',0,'ShowParked','0 hide    1 show detached lead'),
    ('Installed harness',1,'ShowWires','0 hide    1 show complete loom'),
    ('Card assemblies',1,'ShowPCB','0 hidden    1 installed'),
    ('Overview separation','0 mm','Expand','0 to 20 mm    diagram only'),
    ('Hinge','0 deg','DoorAngle','0 to 162.5 deg    only when cold'),
    ('Left cartridge','0 mm','LeftDraw','0 to 102 mm    after opening'),
    ('Right cartridge','0 mm','RightDraw','0 to 102 mm    after opening'),
)
ROWS={r[2]:'B'+str(i) for i,r in enumerate(POSES,2)}


def tint(code):
    return tuple(int(code[i:i+2],16)/255. for i in (0,2,4))


def review(doc):
    book=doc.addObject('Spreadsheet::Sheet','Review')
    book.Label='01   •   Inspection settings'
    for col,title,size in (('A','STATION   /   HOLD',190),('B','VALUE',105),('C','REVIEW ONLY',305)):
        book.set(col+'1',title)
        book.setColumnWidth(col,size)
    for i,(title,value,alias,note) in enumerate(POSES,2):
        book.set('A'+str(i),title)
        book.set('B'+str(i),str(value))
        book.setAlias('B'+str(i),alias)
        book.set('C'+str(i),note)
    book.set('A15','NO BUILD   /   NO LIVE ACCESS')
    book.mergeCells('A15:C15')
    book.set('A16','Service permission requires external evidence.')
    book.mergeCells('A16:C16')
    book.set('A17','See the station guide for packing and placement transforms.')
    book.mergeCells('A17:C17')
    book.setStyle('A1:C1','bold','add')
    book.setBackground('A1:C1',tint(SHELL))
    book.setForeground('A1:C1',tint('FFFFFF'))
    book.setBackground('B2:B13',tint('D4EEE6'))
    book.setBackground('A15:C15',tint('FCE3D6'))
    book.setStyle('A15:C15','bold','add')
    return book


def opening():
    import FreeCADGui as Gui
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
    preferences=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    preferences.SetInt('CountBackupFiles',0)
    preferences.SetBool('CreateBackupFiles',False)
    preferences.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    return Gui


def view_object(o,swatch,transparency=0):
    o.ViewObject.DisplayMode='Shaded'
    o.ViewObject.LineWidth=1
    o.ViewObject.ShapeColor=tint(swatch)
    o.ViewObject.Transparency=transparency
    o.ViewObject.Deviation=.24
    o.ViewObject.AngularDeflection=16.


def textprops(o,group,info):
    for k,v in info.items():
        o.addProperty('App::PropertyString',k,group)
        setattr(o,k,str(v))


def metadata(o,p,assembly):
    o.Label=p.label+'   ·   '+p.ref
    textprops(o,'01 • Register',dict(AssemblyID=assembly,InstanceID=p.ref,
        StockCode=p.part,MaterialCode=p.material,Operation=p.process,
        SourceDrawing=p.origin,MotionRole=p.role,ConstraintNote=p.note,ReleaseState='HOLD'))


def placement(piece,axis,expr):
    piece.setExpression('Placement.Base.'+axis,expr)


class Scene:
    def __init__(self,doc):
        self.doc=doc
        self.post=[]
        self.sheet=[]
        self.roots={}
        self.motion={}
        self.stock=feeddoc(doc)
        self.book=review(doc)
        doc.recompute()
    def group(self,name,title,parent=None,visible='',rest=O,explode=O,rotation=None):
        g=put(self.doc,parent,'App::Part',name,title)
        g.Placement=App.Placement(rest,rotation or App.Rotation())
        if visible:
            self.post.append((g,visible))
        for axis,k,v in zip('xyz',explode,rest):
            if k:
                placement(g,axis,f'{v:.5f} mm + Review.Expand * ({k:.5f})')
        self.roots[name]=g
        return g
    def details(self,root,p,assembly):
        if p.native is not None:
            maker=Native(self.doc,root,p)
            o=maker.build()
            self.sheet.append((maker,o,p))
        else:
            o=put(self.doc,root,'Part::Feature','Piece',p.label)
            o.Shape=p.shape
        metadata(o,p,assembly)
        view_object(o,p.color,64 if p.role=='exclusion' else 0)
        return o
    def sub(self,unit,title,*,groupname='',visible='',rest=O,explode=O,parent=None,rotation=None):
        name=groupname or 'Part_'+unit.name
        g=self.group(name,title,parent,visible,rest,explode,rotation)
        for p in unit.items.values():
            self.details(g,p,unit.name)
        return g
    def refs(self):
        top=self.group('Boards','30   •   Installed cards',visible='Review.ShowPCB')
        for i,board in enumerate(('Power','Control')):
            print('Installing PCB',board,flush=True)
            a=boardshape(board)
            group=self.group('Card'+board,board,top,explode=Z*(-.30 if not i else .5))
            body=put(self.doc,group,'Part::Feature','Card',board+'   •   exact KiCad population')
            body.Shape=a
            view_object(body,'347758')
            if not (HERE/(board+'Colours.csv')).is_file():
                raise RuntimeError('Generate '+board+'Colours.csv first')
            rgb=palette(board)
            assert len(rgb)==len(a.Solids)
            body.ViewObject.DiffuseColor=[tint(c) for c,s in zip(rgb,a.Solids) for _ in s.Faces]
            textprops(body,'01 • Board',dict(CardRef=board,ReleaseState=HOLD,
                      SourcePath='../'+board+'/'+board+'.step',
                      SourceSHA256=hashlib.sha256((PHYSICAL/board/(board+'.step')).read_bytes()).hexdigest()))
    def harness(self):
        occupied=loom()
        root=self.group('Part_Harness','90   •   Installed harness',visible='Review.ShowWires')
        textprops(root,'01 • Source',dict(SourcePath='../Harness/Exchange/Harness.step.gz',
                  SourceSHA256=hashlib.sha256((LOOM_FILES/'Harness.step.gz').read_bytes()).hexdigest()))
        groups={}
        for p in occupied.items.values():
            if p.group not in groups:
                groups[p.group]=self.group('Circuit'+str(len(groups)+1),p.group,root)
            self.details(groups[p.group],p,occupied.name)
        print('Harness',len(occupied.items),'solids in',len(groups),'groups',flush=True)
    def fixed(self,m):
        frame=self.group('Frame','10   •   Chassis and heat transfer')
        carriers=self.group('Supports','11   •   Card attachments',frame,explode=-Z)
        lower=self.group('Lower','12   •   Base, shields and comb',frame,explode=-2.2*Z)
        intake=self.group('Inlet','13   •   Front spreader',frame,explode=-2.20*Y)
        exhaust=self.group('Exhaust','14   •   Rear spreader and blower',frame,explode=2.20*Y)
        protection=self.group('Heat','15   •   Thermal coupling',frame)
        ui=self.group('Operator','20   •   Controls and restraints')
        top=self.group('Roof','21   •   Hood',ui,visible='Review.ShowHood',explode=3.*Z)
        front=self.group('Stop','22   •   Latched STOP',ui,explode=-1.2*Y+.6*Z)
        cockpit=self.group('Dashboard','23   •   START and RESET',ui,explode=1.8*Z)
        booted=self.group('Dock','24   •   Battery inlet and locks',ui,explode=1.5*Z)
        service0=self.group('Bay','40   •   Dual cartridge service',explode=-1.1*Y)
        base=self.group('Holder','41   •   Holder assemblies',service0)
        first=self.group('Carrier501','42   •   Withdraw F501',service0)
        second=self.group('Carrier1101','43   •   Withdraw F1101',service0)
        placement(first,'y','-Review.LeftDraw')
        placement(second,'y','-Review.RightDraw')
        hinge=App.Placement(service.HINGE,App.Rotation(Y,Z,X,'ZXY'))
        pivot=self.group('CoverAxis','44   •   Cover axis',service0,rest=hinge.Base,rotation=hinge.Rotation)
        swing=self.group('Swing','Hinge angle',pivot)
        swing.setExpression('Placement.Rotation.Angle','Review.DoorAngle')
        inv=hinge.inverse()
        door=self.group('ColdCover','Captive door',swing,rest=inv.Base,rotation=inv.Rotation)
        bolt=self.group('ScrewTravel','Unseat captive',door)
        placement(bolt,'y','Review.DoorAngle > 0 deg ? -3.85 mm : 0 mm')
        a=self.group('Rail_A','50   •   A face',explode=-2.1*X)
        b=self.group('Rail_B','51   •   B face',explode=2.1*X)
        for k,p in m.items.items():
            if k.startswith('A_'): parent=a
            elif k.startswith('B_'): parent=b
            elif p.role=='pull501': parent=first
            elif p.role=='pull1101': parent=second
            elif p.role=='door': parent=door
            elif p.role=='captive': parent=bolt
            elif k.startswith(('FEC','FH','501','1101','TS9410','TS9411','FaceStair','PanelRoof','PanelMount')): parent=base
            elif k.startswith(('S9400','Stop')): parent=front
            elif k=='Lid' or p.role=='roof': parent=top
            elif k.startswith(('S9671','S9673','Role','APlug')): parent=ui
            elif k.startswith(('Ctrl','S9685','S9672','S9401','Controls','Start','Reset','PilotNut')): parent=cockpit
            elif k in ('Front','InletClip','RT1401') or k.startswith(('FrontL','FrontRPost','FrontRFace','FrontRSide','R414','R415','TS414','TS415')): parent=intake
            elif k.startswith(('Rear','Back','B1401','R503','R504','TS503','TS504','Fan')): parent=exhaust
            elif k.startswith(('AFr','BFr','ARe','BRe','U9652')): parent=carriers
            elif k.startswith(('TS941','C502')): parent=protection
            elif k.startswith(('S94','ServiceKey','KeyPin','Upper','TieRail','SupportFront','InletBolt','Boot_','FrontRail','AftRail')): parent=booted
            else: parent=lower
            self.details(parent,p,m.name)
    def choices(self,parts):
        options=self.group('Options','60   •   Selected positions')
        for code,title,visible,sideways in (
            ('Pilot','One pilot only','Review.PilotFitted',False),
            ('Member','Unappointed station','1 - Review.PilotFitted',False),
            ('EndRole','B nose engaged','Review.KeyFitted',True),
            ('VacantRole','B nose free','1 - Review.KeyFitted',True),
            ('Engaged','Both boot screws engaged','Review.BootSeated',False),
            ('Disengaged','Both boot screws released','1 - Review.BootSeated',False)):
            self.sub(parts[code],title,parent=options,visible=visible,
                     explode=O if sideways else Z*(1.8 if code in ('Pilot','Member') else 1.5))
        self.sub(parts['Cap'],'70   •   Passive key',visible='Review.KeyFitted',rest=126.*X,explode=4.*X)
        self.sub(parts['Keylock'],'71   •   Key bridge',visible='Review.KeyFitted',rest=126.*X,explode=2.1*X+3.*Z)
        self.sub(parts['stationlock'],'72   •   Next bridge',visible='1 - Review.KeyFitted',
                 rest=126.*X,explode=2.1*X+3.*Z)
        self.sub(parts['InletGuard'],'80   •   Closed battery inlet',visible='1 - Review.BootSeated',
                 explode=3.4*Z-1.2*X)
        pose='Review.BootSeated == 1 ? 1 : Review.ShowParked'
        pivot=self.group('BatteryLead','81   •   Detachable boot',visible=pose,rotation=App.Rotation(Y,15.))
        for axis,home,park,extra in zip('xyz',boot.BASIS[0],(206.,0.,27.),(-2.00,0.,2.1)):
            placement(pivot,axis,f'Review.BootSeated == 1 ? {home} mm + Review.Expand * ({extra}) : {park} mm')
        self.sub(parts['Plug'],'Battery boot',parent=pivot)
        self.sub(parts['LeadGuard'],'Cold lead guard',parent=pivot,visible='1 - Review.BootSeated')
        self.harness()
        for u in exchanges().values():
            # The front INV bridge includes the load wing only. D4NS switches
            # and mounting hardware are carried by the separate load model.
            show={'INV':'Review.Docked','INVlock':'Review.Docked','Aguard':'1 - Review.Docked',
                  'Aguardlock':'1 - Review.Docked','Aguardrear':'1','INVguard':'0','INVrear':'0'}[u.name]
            self.sub(u,'55   •   '+u.name,visible=show,explode=-4.*X)
    def recompute(self):
        self.doc.recompute()
        for maker,obj,item in self.sheet:
            maker.close(obj)
            check_part(obj,item.shape)
        for g,expr in self.post:
            g.setExpression('Visibility',expr)
        self.doc.recompute()
        validate(self.doc)


def validate(doc):
    bad=[(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State or 'Error' in o.State]
    assert not bad,bad[:10]


def check_part(o,s):
    a=o.Shape
    assert a.isValid() and len(a.Solids)==len(s.Solids),o.Name
    assert max(abs(u-v) for u,v in zip(bounds(a),bounds(s)))<.0002,o.Name
    assert abs(a.Volume-s.Volume)<.001,(o.Name,a.Volume,s.Volume)


def generate(target=TARGET):
    print('Building station source solids',flush=True)
    parts=inventory()
    gui=opening()
    doc=App.newDocument('Station')
    doc.Label='Station   /   distributed 450   /   mechanical review   /   HOLD'
    scene=Scene(doc)
    scene.fixed(parts['Station'])
    print('Native frame objects',len(doc.Objects),flush=True)
    scene.choices(parts)
    print('Joint variants',len(doc.Objects),flush=True)
    scene.refs()
    print('Recomputing native sheets',len(doc.Objects),flush=True)
    scene.recompute()
    view=gui.activeDocument().activeView()
    view.setCameraOrientation(App.Rotation(Z,29.).multiply(App.Rotation(X,59.)))
    view.fitAll()
    doc.recompute()
    validate(doc)
    doc.saveAs(str(target))
    print('Saved',target.name,len(doc.Objects),len(scene.sheet),'editable sheets',flush=True)
    App.closeDocument(doc.Name)


if __name__=='__main__':
    generate()
