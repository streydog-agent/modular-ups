"""L3.1 digital, electrically inert dock coupon and separate return carrier."""
from pathlib import Path
import os,sys,csv
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'mechanical/source'))
from base import Assembly,App,Part,V,palette
import dock
import FreeCADGui as Gui, Spreadsheet

def write(name,cols,data):
    with (root/name).with_suffix('.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split('|'));w.writerows(data)

def limits(s):
    bb=s.optimalBoundingBox(False,False)
    return [bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax]

def onbase(items,offsets):
    placed=[]
    for g,n,c,s in items:
        d=s.copy()
        d.translate(V(*offsets[g]))
        placed.append((g,n,c,d))
    return placed

def build(return_box):
    a=Assembly()
    dock.cover_a(a)
    for i in range(1,2 if return_box else 3):dock.source(a,i)
    if not return_box:dock.tail(a)
    dock.cover_b(a)
    # Omit cards and electronics in the inspection mock-up. Retain surrogate
    # volumes for cable backs, tee, crimp sensors and contact guards.
    if not return_box:
        a.items[:]=[(g,n,c,s) for g,n,c,s in a.items if not n.startswith(('M0','Metrology'))]
    b=a.box
    if not return_box:
        poses={'Fixture':(0,0,0),'CoverA':(0,0,0),'Source1':(0,0,0),
               'Source2':(86,0,0),'Tail':(172,0,0),'CoverB':(254,0,0)}
        b('Fixture','Datum bed • isolated mock-up','case',-56,-24,-8,332,218,8,2)
        b('Fixture','Datum rule','trim',-51,-21,0,316,17,1,0.35)
        ticks=[]
        for x in range(-45,261,5):
            ticks.append(Part.makeBox(.4,10 if not x%10 else 6,.35,V(x-.2,-18,1)))
        a.add('Fixture','Pitch ruler • 5 mm marks','metal',Part.Compound(ticks))
        for x in (0,86,172,254):
            b('Fixture','Seated datum','orange',x-.6,-8,1,1.2,3,.5)
        for y in (41,125):
            b('Fixture','A cover support','dark',-50,y,0,46,11,10,.3)
            b('Fixture','Parked B cradle','blue',258,y,0,8,11,10,.3)
        for x in (-50,260):
            b('Fixture','Grip landing','blue',x,177,0,10,11,1,.4)
        moves={'CoverA':'-Controls.Gap','Source2':'86 mm + Controls.Gap',
               'Tail':'172 mm + Controls.Gap + Controls.TailGap'}
    else:
        poses={'Case':(0,0,0),'Lid':(0,0,0),'Source1':(20,12,8),
               'CoverA':(20,12,8),'CoverB':(106,12,8)}
        b('Case','Independent return box floor','case',0,0,0,126,198,4,.8)
        shell=Part.makeBox(126,198,120,V(0,0,4))
        shell=shell.cut(Part.makeBox(118,190,122,V(4,4,3)))
        a.add('Case','Open rigid shell','trim',shell)
        # Load paths at feet only. No lateral supports against either dock.
        for x in (30,78):
            for y in (30,144):
                b('Case','Isolated foot pad','seal',x,y,4,18,24,4,.65)
                for x0 in (x-6,x+19):b('Case','Foot side fence','ink',x0,y,4,5,24,8,.7)
                for y0 in (y-6,y+25):b('Case','Foot end fence','ink',x,y0,4,18,5,8,.7)
        for x in (25.5,96.2):b('Lid','Shoulder pad • fins free','seal',x,51,110,3.7,90,14,.45)
        b('Lid','Independent closure plate','case',0,0,124,126,198,4,.85)
        b('Lid','Quarantine marking','orange',9,13,128,9,172,2,.65)
        b('Lid','Serialized record reserve','dark',30,75,128,66,49,1,.35)
        moves={'Lid':'Controls.Lift'}
    return a,poses,moves

def review(return_box):
    name='Recovery' if return_box else 'DockCoupon'
    a,poses,moves=build(return_box)
    globalitems=onbase(a.items,poses)
    candidates,hits=a.check(globalitems)
    print(name,len(a.items),candidates,'hits',hits,flush=True)
    assert not hits
    localrows=[[g,n,*[round(v,4) for v in limits(s)]] for g,n,c,s in globalitems]
    write(name+'_inventory','Group|Feature|X0|Y0|Z0|X1|Y1|Z1',localrows)
    doc=App.newDocument(name)
    doc.Label='L3.1  /  '+('Detached source • recovery study' if return_box else 'Two-module inert dock coupon')
    doc.Comment='Inspection geometry in mm. No live parts, energized connections or fabrication release.'
    sheet=doc.addObject('Spreadsheet::Sheet','Controls')
    sheet.Label='00   /   Inspection poses'
    for i,w in zip('ABC',(242,116,522)):sheet.setColumnWidth(i,w)
    def row(i,*values):
        for key,t in zip('ABC',values):sheet.set(key+str(i),str(t))
    row(1,'L3.1  /  INERT STUDY','VALUE','MODEL CONTROLS   •   mm')
    if return_box:
        row(2,'Lid lift','0 mm','Set to 70 mm to inspect the two additional covers.')
        sheet.setAlias('B2','Lift')
        row(3,'Nominal external box','126 × 198 × 130','Separate contingency accessory. Excluded from the travel kit.')
    else:
        row(2,'A cover and source seam','0 mm','Set to 24 mm to inspect both seams. Keep within 0–25 mm.')
        row(3,'Additional cap opening','0 mm','Set to 24 mm to inspect J107. Keep within 0–25 mm.')
        sheet.setAlias('B2','Gap');sheet.setAlias('B3','TailGap')
        row(4,'Source pitch','86 mm','Neutral datum X0, X86 and X172. Surface marks every 5 mm.')
        row(5,'Cover B position','254 mm','Spare in blue cradle. No terminations in either cover.')
        row(6,'J107 loads','120 / 2200 / 3320','Ohms, nominal CAN / HEALTH / DOCK. All hardware proof open.')
    sheet.setBackground('A1:C1',(.05,.18,.26));sheet.setForeground('A1:C1',(1.,1.,1.))
    sheet.setBackground('B2:B2' if return_box else 'B2:B3',(.45,.85,.86))
    doc.recompute()
    groups={}
    for idx,(key,offset) in enumerate(poses.items(),1):
        g=doc.addObject('App::Part',key);groups[key]=g
        g.Label=f'{idx:02d}   /   '+key;g.Placement=App.Placement(V(*offset),App.Rotation())
        if key in moves:g.setExpression('Placement.Base.'+('z' if return_box else 'x'),moves[key])
    for i,(g,n,c,s) in enumerate(a.items,1):
        o=doc.addObject('Part::Feature','Mock');groups[g].addObject(o)
        o.Label=f'{i:03d}  /  '+n
        o.Shape=s
        vo=o.ViewObject
        vo.ShapeColor=tuple(int(palette[c][k:k+2],16)/255 for k in (0,2,4))
        vo.LineWidth=1.;vo.DisplayMode='Shaded';vo.Deviation=.18
    doc.recompute()
    assert not [(o.Name,o.State) for o in doc.Objects if 'Invalid' in o.State]
    def joined():
        return Part.Compound([doc.getObject(g).Shape for g in poses])
    combined=joined()
    extent=limits(combined)
    volume=combined.Volume;count=len(combined.Solids)
    direction=V(.52,-1,.87);direction.normalize()
    pos=V(*[(extent[i]+extent[i+3])/2 for i in range(3)])+direction*1400
    rot=App.Rotation(V(0,0,1).cross(direction),V(0,0,1),direction,'ZYX')
    Gui.activeDocument().activeView().setCamera('#Inventor V2.1 ascii\nOrthographicCamera {\n  viewportMapping ADJUST_CAMERA\n  position %f %f %f\n  orientation %f %f %f %f\n  nearDistance 1\n  farDistance 3700\n  focalDistance 1400\n  height %f\n}'%(*pos,*rot.Axis,rot.Angle,320 if return_box else 480))
    target=str(root/name)
    doc.saveAs(target+'.FCStd')
    combined.exportStep(target+'.step')
    App.closeDocument(doc.Name)
    doc=App.openDocument(target+'.FCStd');doc.recompute()
    rows=[]
    for label,shape in [('FreeCAD',joined()),('STEP',Part.read(target+'.step'))]:
        bb=limits(shape)
        dims=[round(bb[i+3]-bb[i],4) for i in range(3)]
        assert shape.isValid() and len(shape.Solids)==count
        assert max(abs(u-v) for u,v in zip(extent,bb))<.005
        assert abs(shape.Volume-volume)<max(.5,volume*1e-5)
        assert dims==([126,198,130] if return_box else [332,218,120]),dims
        rows.append([label,*dims,count,round(shape.Volume,3),candidates,len(hits)])
    if return_box:
        doc.Controls.set('B2','70 mm');doc.recompute()
        assert abs(doc.Lid.Placement.Base.z-70)<.001
    else:
        doc.Controls.set('B2','24 mm');doc.Controls.set('B3','24 mm');doc.recompute()
        assert abs(doc.CoverA.Placement.Base.x+24)<.001
        assert abs(doc.Source2.Placement.Base.x-110)<.001
        assert abs(doc.Tail.Placement.Base.x-220)<.001
    displaced={g:tuple(doc.getObject(g).Placement.Base) for g in poses}
    assert not a.check(onbase(a.items,displaced))[1]
    write(name+'_audit','Reload|X mm|Y mm|Z mm|Solids|Volume mm3|CAD candidate pairs|CAD overlaps',rows)
    App.closeDocument(doc.Name)
    print(name,'reopened',rows,'and checked inspection offsets',flush=True)

if __name__=='__main__':
    Gui.showMainWindow()
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
    App.ParamGet('User parameter:BaseApp/Preferences/Document').SetBool('SaveThumbnail',False)
    for recovery in (False,True):
        if len(sys.argv)==1 or sys.argv[1]==('Recovery' if recovery else 'DockCoupon'):review(recovery)
