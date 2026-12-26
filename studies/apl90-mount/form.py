"""Dimensioned split die concept in local coordinates. Face datum X0. Positive lead at Y+5."""
from pathlib import Path
import FreeCAD as App,Part,math
D=Path(__file__).resolve().parent
V=App.Vector
doc=App.newDocument('AP90')
App.ParamGet('User parameter:BaseApp/Preferences/Document').SetInt('CountBackupFiles',0)
def add(group,name,shape):
    assert shape.isValid(),name
    o=doc.addObject('Part::Feature',name);o.Label=name;o.Shape=shape;group.addObject(o)
def block(x,y,z,a,b,c):return Part.makeBox(a,b,c,V(x,y,z))
def lead(y,r):
    p=V(0,y,0);m=V(7.5-r,y,0);n=V(7.5,y,r);j=V(7.5,y,9.4)
    q=V(7.5-r+r/math.sqrt(2),y,r-r/math.sqrt(2))
    rail=Part.Wire([Part.makeLine(p,m),Part.Arc(m,q,n).toShape(),Part.makeLine(n,j)])
    return rail.makePipeShell([Part.Wire([Part.makeCircle(.5,p,V(1,0,0))])],True,True)
def tool(r):
    group=doc.addObject('App::DocumentObjectGroup','Trial'+str(int(10*r)))
    leadset=[lead(y,r) for y in [-5,5]]
    for body,y in zip(leadset,[-5,5]):
        add(group,'Plus' if y>0 else 'Return',body)
        target=7.5+9.4+(math.pi/2-2)*r
        assert abs(body.Volume-target*math.pi/4)<.0001
    # Terminal face gauge, full relief around both 2.5 mm long proxy seals.
    datum=block(.05,-13,-4.5,2.6,26,9)
    for y in [-5,5]:datum=datum.cut(Part.makeCylinder(3,3,V(0,y,0),V(1,0,0)))
    add(group,'Floating_face_stop',datum)
    # Collet grooves. Release upper insert in +Z, lower in -Z. Mandrel withdraws along Y.
    for z in [-2.5,0]:
        jaw=block(2.95,-9,z,1.6,18,2.5)
        for y in [-5,5]:jaw=jaw.cut(Part.makeCylinder(.54,2.,V(2.8,y,0),V(1,0,0)))
        add(group,'Seal_side_clamp',jaw)
    # Removable lower radius uses a transverse pin with through access from either side.
    radius=r-.50
    mandrel=Part.makeCylinder(radius,26,V(7.5-r,-13,r),V(0,1,0))
    # Alternate form requires a relief cut by the mandrel in the upper jaw.
    if r>2:
        upper=group.Group[-1]
        upper.Shape=upper.Shape.cut(Part.makeCylinder(radius+.10,28,V(7.5-r,-14,r),V(0,1,0)))
    add(group,'Forming_pin',mandrel)
    gauge=block(5.75,-9,6.9,3.5,18,1.6)
    for y in [-5,5]:gauge=gauge.cut(Part.makeCylinder(.675,2,V(7.5,y,6.8)))
    add(group,'Removable_1p35_gauge',gauge)
    for i,o in enumerate(group.Group):
        for other in group.Group[:i]:assert o.Shape.common(other.Shape).Volume<1.e-5,(o.Name,other.Name)
    for ob in group.Group:
        if r>2:ob.Placement=App.Placement(V(0,34,0),App.Rotation()).multiply(ob.Placement)
for r in [1.5,2.6]:tool(r)
doc.recompute();doc.saveAs(str(D/'AP90.FCStd'))
model=Part.makeCompound([o.Shape for o in doc.Objects if hasattr(o,'Shape')]);model.exportStep(str(D/'AP90.step'))
native=Part.read(str(D/'AP90.step'))
assert native.isValid() and len(native.Solids)==len(model.Solids)
print(len(model.Solids),'fixture study solids')
