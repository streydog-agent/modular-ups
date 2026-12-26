"""CP-L501 C01. Source station coordinates, dimensions in mm. Run in FreeCAD Python."""
from pathlib import Path
import csv,sys,math
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/'studies/source-wiring'))
from loom import App,Part,V,X,Y,Z,box,fillets
COL={'Core':'374B5B','Gap':'F4D9AA','Former':'F0EFE8','Wire':'CB7336','Film':'F3BF50','Pad':'E79A3B','Guard':'15798B','Seat':'167077','Resin':'80B6BC'}
def rows(fn,cols,data):
    with (D/(fn+'.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split()+['release'])
        for row in data:w.writerow([round(i,6) if isinstance(i,float) else i for i in row]+['HOLD'])
def bb(s):
    b=s.optimalBoundingBox(False,False)
    return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
def coil():
    # One continuous turn sequence. Rear axial jogs are tangent R7. Front changes
    # layer at the crown. Incoming and outgoing tails leave opposite window edges.
    v=[V(61.5,135.3,30.8)]
    rr=[]
    def pt(x,y,z,r):
        v.append(V(x+39,y+148.1,z))
        rr.append(r)
    for k in range(22):
        a,b,r,pitch=(10.90,12.80,2.90,2.5) if k<11 else (12.40,14.30,4.40,-2.3)
        z=30.8+2.5*k if k<11 else 58.3-2.3*(k-11)
        if k==11:
            pt(6,-12.8,z,8)
            pt(-6,-14.3,z,8)
        for x,y,h,rad in [(-a,-b,z,r),(-a,b,z,r),(-5.6,b,z,7),(5.6,b,z+pitch,7),(a,b,z+pitch,r),(a,-b,z+pitch,r)]:
            pt(x,y,h,rad)
    v.append(V(16.5,133.8,33))
    rows('Axis','index X Y Z tangent_radius',[(i,*a,r) for i,(a,r) in enumerate(zip(v,[0]+rr+[0]))])
    path=fillets(v,rr)
    plane=[v[0]+Z*i+Y*(.6*j) for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]]
    shape=path.makePipeShell([Part.makePolygon(plane+plane[:1])],True,False)
    print('Conductor',path.Length,shape.Volume/2.4,bb(shape),flush=True)
    assert abs(shape.Volume/2.4-path.Length)<.02
    return shape,path.Length
def profile(w,d,z,h,r):
    s=box(39-w/2,148.1-d/2,z,w,d,h)
    return s.makeFillet(r,[e for e in s.Edges if e.BoundBox.ZLength>.99*h])
def shell(t1,t2,z,h):
    def skin(t):return profile(20.4+2*t,24.2+2*t,z,h,2.2+t)
    return skin(t2).cut(skin(t1))
def stack():
    parts={}
    def add(k,f,s):
        assert s.isValid() and len(s.Solids)==1,(k,s.isValid(),len(s.Solids))
        parts[k]=(f,s)
    # Selected nominal blanks. Each butt plane at Z45. Five equal shim stacks.
    for top in [0,1]:
        z=17.4 if not top else 63.7
        t=26.3 if not top else 45
        core=box(11.5,137.7,z,55,20.8,8.9)
        for x in [11.5,57.8]:
            core=core.fuse(box(x,137.7,t,8.7,20.8,18.7))
        core=core.fuse(box(30.45,137.7,26.3 if not top else 60.145,17.1,20.8,3.555))
        add('E2' if top else 'E1','Core',core.removeSplitter())
    for i in range(5):
        z=29.855+i*7.4
        add('G'+str(i+1),'Gap',box(30.45,137.7,z,17.1,20.8,.69))
        if i<4:add('P'+str(i+1),'Core',box(30.45,137.7,z+.69,17.1,20.8,6.71))
    bore=profile(17.9,21.7,26.5,37,.50)
    former=profile(20.3,24.1,27,36,2.15)
    for z in (27,62):
        former=former.fuse(profile(28,30.4,z,1,2.5))
    add('B1','Former',former.cut(bore).removeSplitter())
    add('I1','Film',shell(1.40,1.50,32.2,24.7))
    # Conformal sealed overwrap stops short of the outgoing tail and the crossover.
    add('I2','Film',shell(2.90,3.05,34.3,25.5))
    copper,length=coil()
    add('W1','Wire',copper)
    # Finished machined copper terminals and insulation, including tab seats.
    inp=box(60.4,133.7,17.6,3.2,1,14.2)
    inp=inp.fuse(box(56.5,133.7,29.8,3.9,1,2))
    inp=inp.fuse(box(60.4,132.6,17.6,3.2,1.1,2.4))
    add('T1','Pad',inp.removeSplitter())
    sw=box(15,134.4,31.4,3.2,1,35.2)
    sw=sw.fuse(box(18.2,134.4,32,3.3,1,2))
    sw=sw.fuse(box(10,134.4,63.4,5,1,3.2))
    sw=sw.fuse(box(10,135.4,63.4,.90,5.40,3.2))
    add('T2','Pad',sw.removeSplitter())
    # Moulded exits captured in filled dielectric. Core-facing bond lands.
    resin=box(55.8,132.8,16.8,9.5,4.7,16)
    resin=resin.cut(inp).cut(box(55.8,134.5,29.65,5.8,1.6,2.3))
    add('F1','Guard',resin)
    add('A1','Resin',box(58,137.5,17.4,7.3,.2,15.4))
    resin=box(11,133,30.5,11.2,4.5,37)
    # Carry solid insulation around the return corner. 0.60 nominal to the ferrite.
    resin=resin.fuse(box(10.6,134.,62.4,0.90,7.80,5.1)).removeSplitter()
    resin=resin.cut(sw).cut(box(16.4,133.05,31.85,5.9,1.35,2.3))
    add('F2','Guard',resin)
    add('A2','Resin',box(11.5,137.5,30.5,8.6,.2,37))
    # Finished sandwich includes two locating G10 plates and controlled adhesive.
    for i,z1,z2 in [(1,16.2,17.2),(2,72.8,72.6)]:
        add('L'+str(i),'Seat',box(11,137.6,z1,56,21,1))
        add('A'+str(i+2),'Resin',box(11.5,137.7,z2,55,20.8,.20))
    add('A5','Resin',box(11.5,137.7,16,55,20.8,.20))
    return parts,length
def check(parts):
    table=[]; collisions=[]
    for i,(k,(f,s)) in enumerate(parts.items()):
        a=bb(s)
        table.append([k,f,*a,s.Volume])
        for n,(g,t) in list(parts.items())[:i]:
            b=bb(t)
            if min(min(a[j+3],b[j+3])-max(a[j],b[j]) for j in range(3))<=1e-6:continue
            c=s.common(t)
            if c.Volume>1.e-5:collisions.append([k,n,c.Volume])
    print('Internal overlaps',collisions,flush=True)
    assert not collisions
    rows('Geometry','mark family X0 Y0 Z0 X1 Y1 Z1 volume_mm3',table)
def k01(parts):
    prev=App.openDocument(str(ROOT/'compact-kit/Deployed.FCStd'))
    station={}
    for o in prev.Objects:
        if not hasattr(o,'Members') or not o.Label.startswith('Source1 '):continue
        for n,s in zip(o.Members.split(),o.Shape.childShapes(),strict=True):station[n]=s
    App.closeDocument(prev.Name)
    reserve=station.pop('MECH_Interfaces')
    hull=bb(reserve)
    for k,(f,s) in parts.items():
        a=bb(s)
        assert min(min(a[j]-hull[j],hull[j+3]-a[j+3]) for j in range(3))>=-1.e-5
        # Rounded reserve corners are bounded by inscribed centre strips.
        if min(min(a[j]-hull[j],hull[j+3]-a[j+3]) for j in range(3))<1.30:
            if k=="W1":assert a[0]>11.3 and a[3]<66.7 and a[2]>17.3 and a[5]<72.7;continue
            assert s.cut(reserve).Volume<1.e-5,(k,s.cut(reserve).Volume)
    checks=[('T2','W01_M05'),('T1','W01_F562A'),('A5','MECH_Boards015'),('L2','MECH_Boards011'),('L2','MECH_Boards012'),('F2','W01_M06'),('T2','W01_M06'),('T1','W01_M08'),('F1','W01_M08'),('L2','W01_M04'),('L2','MECH_Boards010'),('F2','W01_M05')]
    data=[]
    for i,(k,n) in enumerate(checks):
        s=parts[k][1];t=station[n]
        v=s.common(t).Volume;gap=s.distToShape(t)[0]
        assert v<1.e-5 and (gap<1.e-5 if i<3 else gap>0),(k,n,gap,v)
        data.append([k,n,gap,v,'joint' if i<3 else gap-.45])
    rows('Neighbours','mark K01_member gap_mm overlap_mm3 trial_residual_mm',data)
def export(parts):
    import FreeCADGui as Gui,Import
    Gui.showMainWindow()
    pref=App.ParamGet('User parameter:BaseApp/Preferences/Document')
    pref.SetInt('CountBackupFiles',0);pref.SetBool('CreateBackupFiles',False);pref.SetBool('SaveThumbnail',False)
    App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
    d=App.newDocument('CP_L501');d.Label='CP-L501 • C01   /   RFQ   /   HOLD'
    objs=[]
    for k,(f,s) in parts.items():
        o=d.addObject('Part::Feature',f)
        o.Label=k+'   /   '+f
        o.addProperty('App::PropertyString','Drawing','Manufacture');o.Drawing='CP-L501 C01 '+k
        o.addProperty('App::PropertyString','Release','Manufacture');o.Release='HOLD'
        o.Shape=s;o.ViewObject.ShapeColor=tuple(v/255 for v in bytes.fromhex(COL[f]))
        o.ViewObject.DisplayMode='Flat Lines';o.ViewObject.LineWidth=1
        if f in ('Guard','Film'):o.ViewObject.Transparency=58
        objs.append(o)
    d.recompute();view=Gui.activeDocument().activeView();view.viewAxonometric();view.fitAll()
    d.saveAs(str(D/'L501.FCStd'))
    Import.export(objs,str(D/'L501.step'))
    App.closeDocument(d.Name)
def reopen():
    d=App.openDocument(str(D/'L501.FCStd'));d.recompute()
    with (D/'Geometry.csv').open() as f:
        actual={r['mark']:r for r in csv.DictReader(f)}
    assert len(actual)==len(d.Objects)==26
    for o in d.Objects:
        row=actual[o.Label.split()[0]]
        assert abs(float(row['volume_mm3'])-o.Shape.Volume)<1.e-4
        assert max(abs(float(row[k])-v) for k,v in zip('X0 Y0 Z0 X1 Y1 Z1'.split(),bb(o.Shape)))<1.e-4
        assert o.Release=='HOLD'
    s=Part.makeCompound([o.Shape for o in d.Objects])
    ss=Part.read(str(D/'L501.step'))
    assert ss.isValid() and s.isValid()
    assert len(ss.Solids)==len(s.Solids)==len(d.Objects)
    assert abs(s.Volume-ss.Volume)/s.Volume<1.e-6 and max(abs(a-b) for a,b in zip(bb(s),bb(ss)))<1.e-4
    rows('Reopen','file solids volume_mm3 X0 Y0 Z0 X1 Y1 Z1 valid',[(key,len(t.Solids),t.Volume,*bb(t),t.isValid()) for key,t in [('L501.FCStd',s),('L501.step',ss)]])
    App.closeDocument(d.Name)
if __name__=='__main__':
    if '--build' in sys.argv or '--test' in sys.argv:
        a,length=stack();print('Shapes',len(a),flush=True)
        check(a);k01(a)
        if '--build' in sys.argv:export(a)
    if '--test' not in sys.argv:reopen()
