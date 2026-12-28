"""Inspect the B7 comparison model with FreeCAD. The trial must stay on HOLD."""
from collections import defaultdict
from math import ceil, dist, pi
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import FreeCAD as App
import Part
import FreeCADGui as Gui
import model

HERE = Path(__file__).resolve().parent
FILE = HERE / 'Trial.FCStd'
V = App.Vector
COLORS = dict(shell='c4cdd4', oem='336d9e', pcb='14786a', logic='36a083', wire='d6adaa',
              mag='884c29', force='cd793a', signal='755dae', fuse='e7b840', sense='35a2a9',
              hot='e07145', relay='615576', guard='8095a8', air='94d9ec', fan='30475b',
              bias='005e86', metal='91a7b0', fins='469ebd', can='4286ac', lock='5f6a75',
              pos='c0392b', neg='223746', switch='384758')


def bulk(box):
    return Part.makeBox(*box.size,V(*box.xyz))


def tube(c):
    """Pipe on a smooth spine. The analytical check uses the sampled gauges in model.py."""
    if len(c.path)==2:
        start,end=map(lambda p: V(*p),c.path)
        return Part.makeCylinder(c.diameter/2,c.length,start,end-start)
    if not c.ends:
        points=[V(*c.path[i]) for i in (0,1,91,181,182)]
        start,a,b,d,end=points
        spine=Part.Wire([Part.makeLine(start,a),Part.Arc(a,b,d).toShape(),Part.makeLine(d,end)])
        section=Part.Wire(Part.makeCircle(c.diameter/2,start,a-start))
        return spine.makePipeShell([section],True,False)
    # Sample the analytical gauge and keep tangents continuous. Profile start
    # direction follows transported normal to avoid a seam winding round the loft.
    nodes=[c.path[0]]
    for i,p in enumerate(c.path[1:-1],1):
        if dist(nodes[-1],p)>=7 or max(dist(c.path[i-1],p),dist(c.path[i+1],p))>7:
            nodes.append(p)
    nodes.append(c.path[-1])
    points=[]
    for p,q in zip(nodes,nodes[1:]):
        n=max(1,ceil(dist(p,q)/9))
        points.extend(V(*[i+(j-i)*t/n for i,j in zip(p,q)]) for t in range(n))
    points.append(V(*c.path[-1]))
    profiles=[]
    up=V(0,0,1)
    for i,p in enumerate(points):
        before=p-points[i-1] if i else points[1]-p
        after=points[i+1]-p if i+1<len(points) else before
        direction=(before.normalize()+after.normalize()).normalize()
        up=(up-direction*up.dot(direction)).normalize()
        circle=Part.Circle(p,direction,c.diameter/2)
        circle.XAxis=up
        profiles.append(Part.Wire(circle.toShape()))
    return Part.makeLoft(profiles,True,False)


def inventory(scenes):
    """Each member keyed by scene and module. Group identical geometry styles per module."""
    for scene in scenes:
        groups=defaultdict(list)
        for b in scene.items:
            groups[b.group,b.kind].append(b)
        for (group,kind),boxes in groups.items():
            yield scene.name,group,kind,boxes,None
        for c in scene.cables:
            kind='pos' if c.lead.endswith('+') else 'neg' if c.lead.endswith('-') else 'signal'
            yield scene.name,c.lead,kind,[],c


def identifier(pose,group,kind):
    return f'{pose} / {group} / {kind}'


def make(scenes):
    doc=App.newDocument('Trial')
    doc.Label='B7   /   clearance gauges only   /   HOLD'
    views={}
    for pose,g,k,boxes,c in inventory(scenes):
        group=g if not c else 'Cable spans'
        if (pose,group) not in views:
            node=doc.addObject('App::Part','Group')
            node.Label=f'{pose}  •  {group}'
            views[pose,group]=node
        o=doc.addObject('Part::Feature','Gauge')
        o.Label=identifier(pose,g,k)
        o.addProperty('App::PropertyString','Status','Review')
        o.Status='Engineering HOLD'
        o.addProperty('App::PropertyStringList','Items','Review')
        o.Items=[b.name for b in boxes] if not c else [c.lead]
        o.Shape=tube(c) if c else Part.makeCompound([bulk(b) for b in boxes])
        views[pose,group].addObject(o)
        color=COLORS[k]
        o.ViewObject.ShapeColor=tuple(int(color[i:i+2],16)/255 for i in (0,2,4))
        o.ViewObject.LineWidth=1
        o.ViewObject.Transparency=75 if k in ('air','shell') else 0
    for (pose,group),v in views.items():
        if pose=='Deployed' or group=='Case':
            v.Visibility=False
    doc.recompute()
    view=Gui.activeDocument().activeView()
    view.viewAxonometric()
    view.fitAll()
    with TemporaryDirectory(dir=HERE) as scratch:
        trial=Path(scratch)/FILE.name
        doc.saveAs(str(trial))
        App.closeDocument(doc.Name)
        trial.replace(FILE)


def verify(scenes):
    doc=App.openDocument(str(FILE))
    doc.recompute()
    assert all('Invalid' not in o.State for o in doc.Objects)
    members={o.Label:o for o in doc.Objects if o.TypeId=='Part::Feature'}
    for pose,g,k,boxes,c in inventory(scenes):
        o=members.pop(identifier(pose,g,k))
        assert o.Status=='Engineering HOLD'
        assert list(o.Items)==([b.name for b in boxes] if not c else [c.lead])
        solids=o.Shape.Solids
        assert len(solids)==(1 if c else len(boxes)) and o.Shape.isValid(),o.Label
        if c:
            expected=c.length*pi*(c.diameter/2)**2
            err=abs(o.Shape.Volume/expected-1)
            assert err<.003,(o.Label,err)
            for end in [c.path[0],c.path[-1]]:
                assert o.Shape.distToShape(Part.Vertex(*end))[0]<.02,o.Label
            continue
        for shape,b in zip(solids,boxes):
            bound=shape.BoundBox
            actual=(bound.XMin,bound.YMin,bound.ZMin,bound.XMax,bound.YMax,bound.ZMax)
            assert dist(actual,b.xyz+b.end)<1e-5 and abs(shape.Volume-b.volume)<1e-5,b
    assert not members
    print('B7 FreeCAD solids, bounds and cable volumes match. Engineering HOLD.',flush=True)
    App.closeDocument(doc.Name)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['--write'],['--check'])
    scenes=model.packed(),model.deployed()
    if '--write' in sys.argv:
        Gui.showMainWindow()
        Gui.getMainWindow().hide()
        make(scenes)
    else:
        verify(scenes)
