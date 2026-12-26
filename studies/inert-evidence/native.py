"""Offline FreeCAD drawing support used by IE01 and FM01."""
from pathlib import Path
import FreeCAD as App, Part, FreeCADGui as Gui
from FreeCAD import Vector as V
Gui.showMainWindow()
prefs=App.ParamGet('User parameter:BaseApp/Preferences/Document')
prefs.SetBool('CreateBackupFiles',False)
prefs.SetBool('SaveThumbnail',False)
App.ParamGet('User parameter:BaseApp/Preferences/View').SetBool('AnimationEnabled',False)
TEAL='007C80'
INK='234155'
GREY='ABC0C5'
ORANGE='E6933E'
def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))
def cylinder(x,y,z,r,h):
    return Part.makeCylinder(r,h,V(x,y,z))
def limits(s):
    b=s.optimalBoundingBox(False,False)
    return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
def overlap(a,b):
    return all(min(a[i+3],b[i+3])>max(a[i],b[i])+1e-6 for i in range(3))
def create(directory,name,items,check=True):
    """Use analytic, editable primitives for uncut parts and positioned feature shapes for booleans."""
    doc=App.newDocument(name)
    doc.Label=name+'  /  offline study  /  HOLD'
    previous=[]
    for label,arg,color in items:
        if isinstance(arg,tuple):
            x,y,z,*dims=arg
            if len(dims)==2:
                o=doc.addObject('Part::Cylinder','Pin')
                o.Radius,o.Height=dims
            else:
                o=doc.addObject('Part::Box','Block')
                o.Length,o.Width,o.Height=dims
            o.Placement=App.Placement(V(x,y,z),App.Rotation())
            doc.recompute()
        else:
            o=doc.addObject('Part::Feature','Profile');o.Shape=arg
        o.Label=label
        o.ViewObject.ShapeColor=tuple(int(color[k:k+2],16)/255 for k in (0,2,4))
        o.ViewObject.Transparency=60 if color==GREY else 0
        o.ViewObject.DisplayMode='Flat Lines'
        if check:
            a=limits(o.Shape)
            for b,p in previous:
                if overlap(a,b) and o.Shape.common(p.Shape).Volume>1e-5:
                    raise ValueError((label,p.Label))
            previous.append((a,o))
    doc.recompute()
    v=Gui.activeDocument().activeView()
    v.viewAxonometric();v.fitAll()
    native=directory/(name+'.FCStd')
    step=directory/(name+'.step')
    doc.saveAs(str(native))
    base=Part.makeCompound([o.Shape for o in doc.Objects])
    base.exportStep(str(step))
    App.closeDocument(doc.Name)
    saved=App.openDocument(str(native))
    saved.recompute()
    results=[]
    for suffix,shape in [('FCStd',Part.makeCompound([o.Shape for o in saved.Objects])),('STEP',Part.read(str(step)))]:
        err=abs(base.Volume-shape.Volume)
        drift=max(abs(a-b) for a,b in zip(limits(shape),limits(base)))
        if len(shape.Solids)!=len(base.Solids) or not shape.isValid() or err>.01 or drift>.001:
            raise RuntimeError((name,suffix,err,drift))
        results.append([name,suffix,len(shape.Solids),round(shape.Volume,5),round(err,7),round(drift,7),'HOLD'])
    App.closeDocument(saved.Name)
    return results
