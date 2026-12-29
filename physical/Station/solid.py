"""Small indexed wrapper around native OCCT solids. Model units are mm."""
from __future__ import annotations
from dataclasses import dataclass,replace
from itertools import combinations
from math import sin,cos,radians,sqrt
from pathlib import Path
import csv
import FreeCAD as App
import Part

V = App.Vector
X,Y,Z = V(1,0,0), V(0,1,0), V(0,0,1)
O = V()
SHELL, LID, SKIRT, ACCENT = '345169', 'D0DAE0', '213A49', '3BA795'
STEEL, BRASS, GOLD, TIN, AL = '9CA9B1','CD8F45','E5AC49','CBCFD3','B3C4CC'
WHITE, BLACK, RED, BLUE, GREEN, AMBER = 'E2E7DD','282D35','CC422B','2886AC','408D78','E19B3C'
PBT, NYLON, PC, SS = 'PBT-GF30 V-0','PA66 V-0','PC V-0','304 SS'
INS, CASE, GF = 'dielectric composite','5052-H32','PPS-GF40'
PURCHASE, CUT, TURN, FORM, LASER = 'supplier','machine','turn','laser + form','laser'
HOLD = 'HOLD'


def block(x,y,z,a,b,c):
    assert min(abs(a-x),abs(b-y),abs(c-z))>1e-6,(x,y,z,a,b,c)
    return Part.makeBox(abs(a-x),abs(b-y),abs(c-z),V(min(x,a),min(y,b),min(z,c)))


def xy(x,y,z,d,w,h):
    return block(x,y,z,x+d,y+w,z+h)


def prism(points,vec):
    return Part.Face(Part.makePolygon([V(p) for p in points+[points[0]]])).extrude(vec)


def combine(*args):
    return Part.makeCompound(list(args)) if len(args)>1 else args[0]


def union(*args):
    if len(args)==1:
        return args[0]
    return args[0].fuse(args[1:]).removeSplitter()


def bore(shape,*tools):
    return shape.cut(tools).removeSplitter() if tools else shape


def cyl(d,base,vector):
    """Full diameter and axial displacement from base."""
    return Part.makeCylinder(d/2,vector.Length,V(base),vector)


def ring(d,inner,p,direction):
    return cyl(d,p,direction).cut(cyl(inner,p,direction))


def cone(d,e,p,v):
    return Part.makeCone(d/2,e/2,v.Length,V(p),v)


def regular(af,p,v,n=6,phase=0):
    rad=af/(2*cos(radians(180/n)))
    u=X if abs(v.dot(X))<1e-7 else Z
    y=v.cross(u).normalize()
    points=[V(p)+rad*(u*cos(radians(a))+y*sin(radians(a)))
            for a in (phase+360*i/n for i in range(n))]
    return prism(points,v)


def roundrect(x,y,z,width,height,depth,r):
    """Rounded rectangle in XY extruded along Z."""
    a=xy(x,y,z,width,height,depth)
    e=[e for e in a.Edges if abs(e.tangentAt(0).z)>.999]
    return a.makeFillet(r,e)


def cs(d,head,p,v):
    """Threadless envelope, countersink included. ISO 90 degrees."""
    return union(cyl(d,p,v),cone(head,d,p,v*(.5*(head-d)/v.Length)))


def screw(d,p,v,*,flat=False,hexsize=None,head=None,h=None):
    """Partly detailed ISO head. Thread shown at major diameter."""
    if flat:
        head=head or 2*d
        h=(head-d)/2
        h0=0.2
        shape=union(cyl(head,p,v*(h0/v.Length)),
                    cone(head,d,V(p)+v*(h0/v.Length),v*(h/v.Length)),
                    cyl(d,p,v))
        hexsize=hexsize or .6*d
        depth={1.6:.60,2.:.75,2.5:.80}.get(d,.8*h-.01)
        key=regular(hexsize,V(p)-v*(.01/v.Length),v*((depth+.01)/v.Length))
    else:
        head=head or 1.8*d
        h=h or .68*d
        shape=union(cyl(head,p,-v*(h/v.Length)),cyl(d,p,v))
        hexsize=hexsize or .67*d
        key=regular(hexsize,V(p)-v*((h+.01)/v.Length),v*(.68*h/v.Length))
    return bore(shape,key)


def orient(shape,p,u,v,w):
    """Rigid local-to-world basis. Avoid reflection and general transformed B-reps."""
    tr=App.Placement(V(p),App.Rotation(u,v,w,'ZXY'))
    a=shape.copy()
    a.Placement=tr.multiply(a.Placement)
    return a


def shift(shape,vec):
    a=shape.copy()
    a.translate(vec)
    return a


def bounds(s):
    b=s.optimalBoundingBox(False,False)
    return b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax


def positive_overlap(a,b,eps=1e-6):
    return all(min(u,v)-max(x,y)>eps for x,y,u,v in zip(a,b,a[3:],b[3:]))


def intersection(a,b):
    """Return actual positive common volume, after a broad phase."""
    if not positive_overlap(bounds(a),bounds(b)):
        return 0.
    return a.common(b).Volume


@dataclass
class Item:
    ref: str
    part: str
    label: str
    group: str
    shape: object
    color: str
    material: str
    process: str
    origin: str = ''
    unit: str = ''
    role: str = ''
    family: str = ''
    note: str = ''
    native: object = None
    def at(self,v=None,basis=None,**meta):
        a=self.shape
        if basis:
            a=orient(a,*basis)
        if v is not None:
            a=shift(a,v)
        return replace(self,shape=a,**meta)


class Model:
    def __init__(self,name,group=''):
        self.name=name
        self.group=group or name
        self.items={}
    def add(self,ref,label,shape,color=SHELL,material=PBT,process=CUT,part='',**spec):
        assert ref not in self.items,ref
        assert not shape.isNull() and shape.Solids and shape.Volume>1e-6,ref
        group=spec.pop('group',self.group)
        self.items[ref]=Item(ref,part or ref,label,group,shape,color,material,process,
                             unit=self.name,**spec)
        return self.items[ref]
    def merge(self,sub,v=None,basis=None,prefix='',**meta):
        for k,p in sub.items.items():
            name=prefix+k
            assert name not in self.items,name
            self.items[name]=p.at(v,basis,ref=name,**meta)
        return self
    @property
    def shape(self):
        return Part.makeCompound([p.shape for p in self.items.values()])
    def collisions(self,other=None,threshold=1e-5):
        left=list(self.items.values())
        b={id(o):bounds(o.shape) for o in left}
        if other is not None:
            right=list(other.items.values())
            b.update({id(o):bounds(o.shape) for o in right})
            combos=((p,q) for p in left for q in right)
        else:
            combos=combinations(left,2)
        for p,q in combos:
            if positive_overlap(b[id(p)],b[id(q)]):
                v=p.shape.common(q.shape).Volume
                if v>threshold:
                    yield p.ref,q.ref,round(v,6)
    def strict(self):
        """Detect BOP-only errors, even in shapes that pass isValid()."""
        bad=[]
        for p in self.items.values():
            for number,solid in enumerate(p.shape.Solids):
                try:
                    solid.check(True)
                except Exception as err:
                    issues=sorted(set(str(err).splitlines()[1:]))
                    bad.append((p.ref,number,issues))
        return bad
    def check(self,*,verbose=True):
        invalid=[]
        for k,p in self.items.items():
            if not p.shape.isValid():
                invalid.append(k)
        overlap=list(self.collisions())
        if verbose:
            print(self.name,len(self.items),'parts',len(self.shape.Solids),'solids',
                  tuple(round(x,3) for x in bounds(self.shape)),flush=True)
            if invalid: print('Invalid',invalid)
            if overlap: print('Overlaps',*overlap,sep='\n')
        return invalid,overlap
    def export(self,file):
        """One source item per STEP component. OCC colors assigned in FCStd."""
        import Import
        file=Path(file)
        file.parent.mkdir(exist_ok=True,parents=True)
        doc=App.newDocument('Exchange')
        for p in self.items.values():
            o=doc.addObject('Part::Feature','Body')
            o.Label=p.ref+' · '+p.label
            o.Shape=p.shape
        doc.recompute()
        Import.export(doc.Objects,str(file))
        App.closeDocument(doc.Name)
        return file
    def verify_step(self,file):
        s=Part.read(str(file))
        assert s.isValid() and len(s.Solids)==len(self.shape.Solids),(file,len(s.Solids))
        assert max(abs(a-b) for a,b in zip(bounds(s),bounds(self.shape)))<.001
        assert abs(s.Volume-self.shape.Volume)<max(.005,.00001*s.Volume)
        return len(s.Solids),s.Volume
    def rows(self):
        for p in self.items.values():
            x,y,z,a,b,c=bounds(p.shape)
            yield [self.name,p.group,p.ref,p.part,p.label,p.material,p.process,
                   len(p.shape.Solids),round(p.shape.Volume,4),*[round(k,4)+0. for k in (x,y,z,a,b,c)],
                   p.color,p.origin,p.role,p.note,HOLD]
