"""K01 station-1 overlay, including shelf moves and conservative pad projections."""
import os,sys,math,csv,io
from pathlib import Path
sys.path.append('/usr/lib/freecad/lib')
import FreeCAD as A, Part
D=Path(__file__).resolve().parent
V=A.Vector
BUILD='--build' in sys.argv
def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))
def centered(x,y,z,w,d,h):
    return box(x-w/2,y-d/2,z,w,d,h)
def gap(a,b):
    a=a.BoundBox;b=b.BoundBox
    return math.sqrt(sum(max(0,getattr(a,q+'Min')-getattr(b,q+'Max'),
               getattr(b,q+'Min')-getattr(a,q+'Max'))**2 for q in 'XYZ'))
def model(r):
    # Simplified catalogue geometry, no polarity credit from the shell.
    p=r['board']=='Power'
    h,d,span,w,t=(10.3,10,11,10.3,1) if p else (7.7,6.3,7.3,6.6,.7)
    seat=centered(0,0,.18,w,w,.6)
    can=Part.makeCylinder(d/2,h-.78,V(0,0,.78))
    feet=[centered(a*span*.33,0,0,span*.34,t,.18) for a in (-1,1)]
    return Part.makeCompound([can,seat,*feet])
def body(r):
    p=r['board']=='Power'
    x,y,z=[float(r[c]) for c in 'XYZ']
    # A maximum toe span is only reserved in the near-land zone.
    side,h,w,d=(10.5,11.,12.8,2.5) if p else (6.8,8.15,8.9,1.6)
    return centered(x,y,z-h if p else z,side,side,h).fuse(
        centered(x,y,z-.30 if p else z,w,d,.30)).removeSplitter()
def save(name,rows):
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow('new counterpart gap_mm overlap_mm3 residual_045_mm status'.split())
    w.writerows([list(r)+['HOLD'] for r in rows])
    if '--check' in sys.argv:assert (D/name).read_text()==s.getvalue(),name
    else:(D/name).write_text(s.getvalue())
def study():
    d=A.openDocument(str(D.parents[1]/'compact-kit/Deployed.FCStd'))
    old={k:t.copy() for o in d.Objects if hasattr(o,'Members') and o.Label.startswith('Source1 ')
          for k,t in zip(o.Members.split(),o.Shape.childShapes(),strict=True)}
    assert len(old)==786
    A.closeDocument(d.Name)
    for key in (['R1_R580','R1_Power_Lands','R1_Control_Lands','MECH_Reserved004']+
        ['MECH_Power%03d'%i for i in range(79,86)]+['MECH_Boards%03d'%i for i in range(10,15)]):
        old.pop(key)
    parts=list(csv.DictReader((D/'Position.csv').open()))
    assert len(parts)==18
    new={r['ref']:body(r) for r in parts}
    orig=[];final=[]
    def compare(i,x,j,y,report):
        if gap(x,y)>2.5:return
        dist=x.distToShape(y)[0]
        overlap=x.common(y).Volume if dist<1.e-6 else 0.
        contact=(i.startswith('S22') and j in ['MECH_Power','MECH_Frame002','MECH_Frame003']) or j in ['MECH_Control','MECH_Power']
        report.append((i,j,round(dist,6),round(overlap,6),'seat' if contact else round(dist-.45,6)))
    for end,key in zip(('L','R'),('MECH_Boards007','MECH_Boards009')):
        t=old.pop(key)
        for name,y in new.items():compare(name,y,key,t,orig)
        t.translate(V(0,9,0))
        new['S22_'+end]=t
    for i,(name,x) in enumerate(new.items()):
        for key,y in list(old.items())+list(new.items())[:i]:
            compare(name,x,key,y,final)
    save('Original.csv',sorted(orig));save('Clearance.csv',sorted(final))
    # First retain K01's actual exclusion. A separate vendor request raises
    # the lower limit of the float envelope in a bounded subregion only.
    trunk=old["MECH_Trunk001"]
    assert 0<trunk.Volume<=22*90*64+1e-6
    request=trunk.cut(box(57,47,21,20,49,4)).removeSplitter()
    assert 0<trunk.Volume-request.Volume<=19*49*3+1e-6
    moves=[]
    for i,can in new.items():
        if not i.startswith(("C795","C796")):continue
        compare(i,can,"request_only",request,moves)
        assert abs(can.BoundBox.ZMax-trunk.BoundBox.ZMin-1.8)<1e-6
    assert len(moves)==10 and min(x[2] for x in moves)>1.
    save('FloatRequest.csv',moves)
    new['J105B_Request']=request

    for r in final:
        if r[3] or r[4]!='seat' and r[4]<.01:print(r)
    path=D/'Installation.FCStd'
    if BUILD:
        for r in (parts[0],parts[-1]):
            a=model(r);f=D/r['board']/(r['MPN']+'.step')
            a.exportStep(str(f));assert abs(Part.read(str(f)).Volume-a.Volume)<1e-4
        doc=A.newDocument('R2')
        for name,x in new.items():
            o=doc.addObject('Part::Feature',name)
            o.Label=name+'   /   '+('moved shelf' if name.startswith('S22') else 'R2 exclusion envelope' if name.startswith('C') else 'PROPOSAL ONLY   /   J105B float envelope')
            o.Shape=x
        doc.recompute();doc.saveAs(str(path));A.closeDocument(doc.Name)
    q=A.openDocument(str(path))
    assert len(q.Objects)==len(new)
    for obj in q.Objects:
        a=obj.Shape;b=new[obj.Name]
        assert a.isValid() and abs(a.Volume-b.Volume)<1e-5 and (a.BoundBox.Center-b.BoundBox.Center).Length<1e-4
    A.closeDocument(q.Name)
if __name__=='__main__':study()
