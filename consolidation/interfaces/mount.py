#!/usr/bin/python3
"""Carrier STEP envelope and nominal in-cabinet clash trial. All dimensions mm."""
from carrier import *
import sys
sys.path.append('/usr/lib/freecad-python3/lib')
import FreeCAD as App, Part
V=App.Vector
def quarter():
    # Vendor maximum extents, not a representation of mating or standoff detail.
    body=Part.makeBox(58.29,37.21,11.94,V(-29.145,-18.605,0))
    mark=Part.makeCylinder(.7,.45,V(-25.4,7.62,11.62))
    body=body.cut(mark)
    for i,(x,y) in enumerate(coords,1):
        body=body.fuse(Part.makeCylinder(.785 if i in (4,8) else .51,3.683,V(x,-y,-3.683)))
    body.exportStep(str(C/'Quarter.step'))
def bbox(o):
    q=o.BoundBox
    return [round(x,4) for x in (q.XMin,q.YMin,q.ZMin,q.XMax,q.YMax,q.ZMax)]
def common(a,b):
    x,y=a.BoundBox,b.BoundBox
    if any(min(getattr(x,c+'Max'),getattr(y,c+'Max'))-max(getattr(x,c+'Min'),getattr(y,c+'Min'))<1e-5 for c in 'XYZ'):return 0
    return a.common(b).Volume
def check():
    board=Part.read(str(C/'Carrier.step'))
    assert board.isValid()
    print('Local',bbox(board))
    board.rotate(V(),V(1,0,0),90);board.translate(V(-70.5,32.25,86))
    print('Placed',bbox(board),len(board.Solids))
    assert len(board.Solids)>=2 and bbox(board)==[-70.5,18.73,44.0,-10.5,34.353,86.0]
    # Separate bridge held at both walls by blind adhesive ledges. No metallic fasteners.
    cross=Part.makeBox(66,2.0,16,V(-73,36,57))
    web=Part.makeBox(8,3.5,16,V(-44.5,32.5,57))
    support=cross.fuse(web).removeSplitter()
    shim=Part.makeBox(8,.25,16,V(-44.5,32.25,57))
    items={'Carrier':board,'Bridge':support,'Film':shim}
    # Rear side cable allowance. Insulation termination at Z83, +Y exit after 6.5 mm bend.
    for i,x in enumerate([-59.5,-53.5,-27.5,-21.5],1):
        stub=Part.makeBox(3.2,2.2,6,V(x-1.6,32.25,77))
        rise=Part.makeCylinder(1,4,V(x,33.5,83))
        ring=Part.makeTorus(6.5,1,V(x,40,87),V(1,0,0))
        clip=Part.makeBox(4,9,9,V(x-2,31,87))
        tail=Part.makeCylinder(1,3,V(x,40,93.5),V(0,1,0))
        items['Wire'+str(i)]=stub.fuse(rise).fuse(ring.common(clip)).fuse(tail)
    cabinet=R/'housings/controller'
    doc=App.openDocument(str(cabinet/'Assembly.FCStd'))
    names=read(cabinet/'Inventory.csv')
    retained={p['object']:doc.getObject(p['object']).Shape for p in names if p['object']!='MECH_Reserved003'}
    audit=[];fails=[]
    for k,o in items.items():
        assert o.isValid()
        audit.append([k,*bbox(o),len(o.Solids),'HOLD'])
        for x,p in retained.items():
            overlap=common(o,p)
            if overlap>1e-5:fails.append([k,x,round(overlap,6)])
        retained[k]=o
    print('Interferences',fails[:12])
    write('Carrier/Installed.csv','Feature Xmin Ymin Zmin Xmax Ymax Zmax Solids Status',audit)
    write('Carrier/Clashes.csv','Feature Other Volume_mm3',fails)
    support.exportStep(str(C/'Bridge.step'))
    Part.makeCompound(list(items.values())).exportStep(str(C/'Installed.step'))
    assert Part.read(str(C/'Installed.step')).isValid()
    App.closeDocument(doc.Name)
    assert not fails
if __name__=='__main__':quarter() if 'package' in sys.argv else check()
