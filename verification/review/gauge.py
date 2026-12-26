"""Separate DP2 worst-bore inspection plate for the alignment study. FreeCAD 1.0."""
from math import pi
import sys
import FreeCAD as App
import Part
from common import HERE,CAD,rows,table
V = App.Vector
plate = HERE/'Gauge.FCStd'
step = HERE/'Gauge.step'
z = 88.9


def apertures():
    pilot = 0
    for row in rows(CAD/'Drills.csv'):
        r,n = row['ref'],row['pin']
        if r not in ('H551','H552','L501','L502','C502'):
            continue
        x,y = 77-float(row['u']),107+float(row['v'])
        w,h = float(row['drill']),float(row['depth'])
        if r.startswith('H'):
            assert w==h==2.7 and y==111.5 and x in (13.5,72.5)
            kind = 'Pilot'
        elif r=='C502':
            assert w==h==1.4
            kind = 'Reservoir'
        elif n:
            assert (w,h)==(1.54,4.83)
            kind = 'Blade'
        else:
            pilot+=1
            n='post '+str(pilot)
            assert w==h==2.24
            kind = 'Support'
        reserve = 0. if kind=='Pilot' else .05+.16
        yield [r,n,kind,x,y,w,h,w-reserve,h-reserve]


def build():
    import FreeCADGui as Gui
    Gui.showMainWindow()
    prefs = App.ParamGet('User parameter:BaseApp/Preferences/Document')
    prefs.SetInt('CountBackupFiles',0)
    prefs.SetBool('CreateBackupFiles',False)
    d = App.newDocument('Gauge')
    d.Label = 'DP2   /   GO screen   /   separate tooling study   /   HOLD'
    sheet = d.addObject('Spreadsheet::Sheet','Limits')
    sheet.Label = 'Trial dimensions in mm'
    for i,(title,value) in enumerate([('DP2    GO PLATE','HOLD'),
            ('Active thickness','1.70 mm'),('Radial transfer reserve','0.080 mm'),
            ('Diameter reduction','0.050 mm'),('Blade cutter','=1.54 mm - B4 - 2 * B3'),
            ('Slot travel','3.29 mm'),('Support','=2.24 mm - B4 - 2 * B3'),
            ('Reservoir','=1.40 mm - B4 - 2 * B3'),('H551 and H552','2.70 mm'),
            ('Use separately','no solder'),('Rear datum','88.90 mm')],1):
        sheet.set('A'+str(i),title)
        sheet.set('B'+str(i),value)
    sheet.setColumnWidth('A',240)
    sheet.setColumnWidth('B',120)
    sheet.setBackground('A1:B1',(0.19,0.34,0.43))
    sheet.setForeground('A1:B1',(1.,1.,1.))
    sheet.setBackground('B2:B4',(1.,.9,.73))
    d.recompute()
    edges=[]
    for r in rows(CAD/'Outline.csv'):
        if r['board']!='Power': continue
        def point(s):
            return V(77-float(r['u'+s]),107+float(r['v'+s]),z)
        edges.append(Part.Arc(point(''),point('Mid'),point('End')).toShape()
                     if r['uMid'] else Part.makeLine(point(''),point('End')))
    base = d.addObject('Part::Feature','Outline')
    base.Label = 'DP2 footprint   /   rear face'
    base.Shape = Part.Face(Part.Wire(edges))
    blank = d.addObject('Part::Extrusion','Blank')
    blank.Base=base
    blank.DirMode='Custom'
    blank.Dir=V(0,0,1)
    blank.setExpression('LengthFwd','Limits.B2')
    blank.Solid=True
    openings=[]
    for r,n,kind,x,y,_,_,w,h in apertures():
        radius = 'Limits.B'+str({'Blade':5,'Support':7,'Reservoir':8,'Pilot':9}[kind])+' / 2'
        def cylinder(at,offset=''):
            c=d.addObject('Part::Cylinder','Tool')
            c.Placement=App.Placement(V(x,at,z-1),App.Rotation())
            c.setExpression('Height','Limits.B2 + 2 mm')
            c.setExpression('Radius',radius)
            if offset:
                c.setExpression('Placement.Base.y',f'{y:.5f} mm {offset} Limits.B6 / 2')
            return c
        if h>w:
            web=d.addObject('Part::Box','Straight')
            web.setExpression('Length','Limits.B5')
            web.setExpression('Width','Limits.B6')
            web.setExpression('Height','Limits.B2 + 2 mm')
            web.Placement=App.Placement(V(x,y,z-1),App.Rotation())
            web.setExpression('Placement.Base.x',f'{x:.5f} mm - Limits.B5 / 2')
            web.setExpression('Placement.Base.y',f'{y:.5f} mm - Limits.B6 / 2')
            hole=d.addObject('Part::MultiFuse','Slot')
            hole.Shapes=[web,cylinder(y,'-'),cylinder(y,'+')]
            hole.Refine=True
        else:
            hole=cylinder(y)
        hole.Label=f'{r} {n}   /   {kind}'
        openings.append(hole)
    tool=d.addObject('Part::Compound','Apertures')
    tool.Links=openings
    cut=d.addObject('Part::Cut','Coupon')
    cut.Label='DP2   /   removable GO plate'
    cut.Base=blank
    cut.Tool=tool
    cut.Refine=True
    d.recompute()
    for obj in d.Objects:
        assert 'Invalid' not in obj.State,(obj.Label,obj.State)
        if hasattr(obj,'Shape'):
            obj.Visibility=obj==cut
    cut.ViewObject.ShapeColor=(.12,.56,.56)
    cut.ViewObject.LineColor=(.05,.15,.22)
    cut.ViewObject.LineWidth=1
    gui=Gui.activeDocument().activeView()
    gui.viewTop()
    gui.fitAll()
    d.saveAs(str(plate))
    cut.Shape.exportStep(str(step))
    App.closeDocument(d.Name)


def verify():
    d=App.openDocument(str(plate))
    d.recompute()
    coupon=d.Coupon.Shape
    assert len(coupon.Solids)==1 and coupon.isValid() and len(d.Apertures.Links)==16
    imported=Part.read(str(step))
    assert imported.isValid() and len(imported.Solids)==1
    area=4794+2*.8**2*(1-pi/4)
    for row,tool in zip(apertures(),d.Apertures.Links,strict=True):
        ref,n,kind,x,y,_,_,w,h=row
        b=tool.Shape.BoundBox
        expected=pi*w*w/4+w*(h-w)
        assert abs(b.XMin-x+w/2)<1.e-6 and abs(b.YMin-y+h/2)<1.e-6
        assert abs(b.XLength-w)<1.e-6 and abs(b.YLength-h)<1.e-6
        assert abs(tool.Shape.Volume-expected*3.7)<1.e-5
        area-=expected
        for shape in (coupon,imported):
            for a,c,rad in [(1,0,w/2),(-1,0,w/2),(0,1,h/2),(0,-1,h/2)]:
                for delta in (-.001,.001):
                    p=V(x+(rad+delta)*a,y+(rad+delta)*c,z+.85)
                    assert shape.isInside(p,1.e-6,False)==(delta>0),(row,p)
    for shape in (coupon,imported):
        assert abs(shape.Volume-area*1.7)<1.e-4 and abs(shape.BoundBox.ZMin-z)<1.e-6
    # Exercise the native expressions in memory. Leave the disk copy unchanged.
    before=coupon.Volume
    d.Limits.set('B3','0.070 mm')
    d.recompute()
    assert d.Coupon.Shape.isValid() and d.Coupon.Shape.Volume<before
    App.closeDocument(d.Name)
    print('Verified editable template and STEP, 16 openings. HOLD.',flush=True)


if __name__=='__main__':
    if '--write' in sys.argv:
        build()
    table('Gauge','ref pin aperture X_mm Y_mm board_w_mm board_h_mm plate_w_mm plate_h_mm',apertures())
    verify()
