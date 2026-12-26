"""Independent fit test using K01 occurrences, not an empty courtyard assumption."""
from pathlib import Path
import math,sys,csv
sys.path.append('/usr/lib/freecad/lib')
import FreeCAD as A,Part
D=Path(__file__).resolve().parent
V=A.Vector
def box(x,y,z,w,d,h):return Part.makeBox(w,d,h,V(x,y,z))
def write_step():
    # mm. Local CAD Y up, unlike the footprint. Square bends, split feet, FeCr bridge.
    bodies=[box(-2.65,-3.3,2.11,5.3,6.6,.52)]
    for sign in [-1,1]:
        solid=box(3.03,-3.3,0,.43,6.6,2.63)
        for y,h in ((-3.3,4.9),(2.6,.7)):
            solid=solid.fuse(box(3.46,y,0,1.57,h,.43))
        solid=solid.fuse(box(2.65,-3.3,2.11,.38,6.6,.52)).removeSplitter()
        if sign<0:solid=solid.mirror(V(),V(1,0,0))
        bodies.append(solid)
    shape=Part.makeCompound(bodies)
    path=D/'Control/Shapes/CSS4J.step'
    path.parent.mkdir(exist_ok=True)
    shape.exportStep(str(path))
    reopened=Part.read(str(path))
    assert reopened.isValid() and abs(reopened.Volume-shape.Volume)<1e-5
def bound(s):
    b=s.BoundBox
    return [(b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax)]
def dist(a,b):return math.sqrt(sum(max(x-v,u-y,0)**2 for (x,y),(u,v) in zip(a,b)))
def check():
    # Max bounding box with additive height tolerance and standoff. Include a second
    # box to reserve the entire new solder-land projection to depth 0.25.
    env=box(63-3.45,102.5-5.155,13.95-3.05,6.90,10.31,3.05)
    skin=box(63-3.65,102.5-5.30,13.7,7.3,10.6,.25)
    test=env.fuse(skin)
    a=bound(test); near=[]; skipped=[]
    d=A.openDocument(str(D.parents[1]/'compact-kit/Deployed.FCStd'))
    for o in d.Objects:
        if not hasattr(o,'Members') or not o.Label.startswith('Source1 '):continue
        for key,shape in zip(o.Members.split(),o.Shape.childShapes(),strict=True):
            if key in ['R1_R501','R1_Control_Lands']:
                skipped.append(key);continue
            gap=dist(a,bound(shape))
            if gap>3:continue
            if key=='MECH_Control':
                # Nominal laminate top copper plane 0.05 mm above F.Cu lands.
                assert abs(gap-.05)<1e-4
            s=test.distToShape(shape)[0]
            near.append([key,round(gap,5),round(s,5),round(s-.45,5) if key!='MECH_Control' else 'land space','HOLD'])
    A.closeDocument(d.Name)
    assert sorted(skipped)==['R1_Control_Lands','R1_R501']
    assert all(r[2]>0 for r in near)
    with (D/'Clearance.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('K01_key box_gap_mm shape_gap_mm residual_after_045mm status'.split())
        w.writerows(sorted(near))
if __name__=='__main__':
    if '--build' in sys.argv:write_step()
    check()
