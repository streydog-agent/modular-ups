"""M01 analytic recipe and native FreeCAD part tree. Coordinates in installed mm."""
import csv, json, sys, math
from pathlib import Path
from dataclasses import dataclass, field
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path.insert(0,str(ROOT/'l32/mechanical/source'))
from base import App, Part, V, palette
from itertools import product
P=json.loads((D/'parameters.json').read_text())
REV=P['revision']
def output(path,columns,rows):
    with open(path,'w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns.split())
        w.writerows(rows)

def axe(k): return V(*{'X':(1,0,0),'Y':(0,1,0),'Z':(0,0,1)}[k])
def box(x,y,z,w,d,h): return Part.makeBox(w,d,h,V(x,y,z))
def cyl(x,y,z,r,h,axis='Z'): return Part.makeCylinder(r,h,V(x,y,z),axe(axis))
def bounds(s):
    b=s.optimalBoundingBox(False,False)
    return [round(i,6) for i in [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]]
def compound(shapes):
    return Part.makeCompound(shapes) if len(shapes)>1 else shapes[0].copy()
def positive(a,b):
    return min(min(a[k+3],b[k+3])-max(a[k],b[k]) for k in range(3))>1e-6

@dataclass
class Op:
    kind:str
    xyz:tuple
    dims:tuple
    axis:str
    radius:float
    subtract:bool
    note:str

    def shape(self,doc=None):
        base=V(*self.xyz)
        if self.kind=='Block':
            ref=Part.makeBox(*self.dims,base)
            idx=[i+1 for i,e in enumerate(ref.Edges) if getattr(e.BoundBox,self.axis+'Length')>1e-6]
            if doc:
                out=doc.addObject('Part::Box','Block')
                out.Length,out.Width,out.Height=self.dims
                out.Placement=App.Placement(base,App.Rotation())
                if self.radius:
                    fil=doc.addObject('Part::Fillet','Rounds')
                    fil.Base=out
                    fil.Edges=[(i,self.radius,self.radius) for i in idx]
                    out.Visibility=False
                    out=fil
            else:
                out=ref.makeFillet(self.radius,[ref.Edges[i-1] for i in idx]) if self.radius else ref
        else:
            if doc:
                out=doc.addObject('Part::'+self.kind,self.kind)
                if self.kind=='Cylinder':out.Radius,out.Height=self.dims
                else:out.Radius1,out.Radius2,out.Height=self.dims
                out.Placement=App.Placement(base,App.Rotation(axe('Z'),axe(self.axis)))
            elif self.kind=='Cylinder':out=Part.makeCylinder(*self.dims,base,axe(self.axis))
            else:out=Part.makeCone(*self.dims,base,axe(self.axis))
        if doc and self.note:out.Label=self.note
        return out

@dataclass
class Line:
    code:str
    title:str
    material:str
    category:str
    price:float
    color:str
    stage:str
    note:str
    ops:list=field(default_factory=list)
    shapes:list=field(default_factory=list)
    def block(self,x,y,z,w,d,h,r=0,axis='Z',cut=False,note=''):
        self.ops.append(Op('Block',(x,y,z),(w,d,h),axis,r,cut,note))
        return self
    def bore(self,x,y,z,r,d,axis='Z',cut=True,note=''):
        self.ops.append(Op('Cylinder',(x,y,z),(r,d),axis,0,cut,note))
        return self
    def taper(self,x,y,z,r1,r2,d,axis='X'):
        self.ops.append(Op('Cone',(x,y,z),(r1,r2,d),axis,0,False,'Taper'))
        return self
    def construct(self,doc=None):
        out=None
        for op in self.ops:
            f=op.shape(doc)
            if out is None: out=f
            elif doc:
                old=out
                out=doc.addObject('Part::Cut' if op.subtract else 'Part::Fuse','Remove' if op.subtract else 'Join')
                out.Base,out.Tool=old,f
                old.Visibility=f.Visibility=False
                out.Refine=True
                doc.recompute()  # keep each OCC operation below the offscreen progress-dialog threshold
            else:
                out=out.cut(f) if op.subtract else out.fuse(f)
                out=out.removeSplitter()
        if doc:
            doc.recompute()
            out.Label=self.code+'  /  '+self.title
        return out
    def place(self,*offsets):
        ref=self.construct()
        assert ref.isValid() and len(ref.Solids)==1,(self.code,len(ref.Solids))
        for pt in offsets or [(0,0,0)]:
            s=ref.copy()
            s.translate(V(*pt))
            self.shapes.append(s)
        return self

class Kit:
    def __init__(self,name):
        self.name=name
        self.assy=ROOT/'housings'/name
        self.shop=ROOT/'manufacturing'/name
        self.lines={}
        self.ref=[]
        self.tools=[]
    def line(self,code,title,mat,price,col,stage,note='',cat='MAKE'):
        assert code not in self.lines,code
        self.lines[code]=line=Line(code,title,mat,cat,price,col,stage,note)
        return line
    def refpart(self,group,name,color,s):
        self.ref.append((group,name,color,s.copy()))
    def items(self):
        return [(l.stage,l.code+'  /  '+l.title,l.color,s) for l in self.lines.values() for s in l.shapes]+self.ref

def mount(a,head):
    """Shared floor and lid joints. Z upward for lid screws, mirrored at floor."""
    xy=list(product((-69,-11),(11,261))) if head else list(product((7,79),(11,163)))
    return xy

def chrome(a):
    """Headed screw envelopes with modeled hex-key access. Threads shown at major."""
    head=a.name=='controller'
    ztop=104 if head else 102
    for side,z in (('Top',ztop-2.2),('Base',7.2)):
        for x,y in mount(a,head):
            s=(cyl(x,y,z if side=='Top' else z-2,1.9,2)
               .fuse(cyl(x,y,z-8 if side=='Top' else z,1,8)))
            a.lines['F08'].shapes.append(s)
            a.tools.append((side+' driver at '+str((x,y)),cyl(x,y,z+2 if side=='Top' else z-42,1.95,40)))
    if head:
        for u,v in P['supervisor_holes']:
            x,y,z=P['supervisor_base']
            z+=P['supervisor_thickness']
            a.lines['F06'].shapes.append(cyl(x+u,y+v,z,1.9,2).fuse(cyl(x+u,y+v,z-6,1,6)))
            a.tools.append(('Board driver at '+str((x+u,y+v)),cyl(x+u,y+v,z+2,1.95,40)))

def lidholes(a,top,base,front,rear):
    a.line('F08','M2 x 8 socket screw','A4-70 ISO 4762',.38,'metal','Fasteners',
           'M2 x 0.4-6g. Dry assembly and retention test required.',cat='BUY')
    h=104 if a.name=='controller' else 102
    for x,y in mount(a,a.name=='controller'):
        for l,z,cb in [(top,h-5,h-2.2),(base,5,4.9)]:
            l.bore(x,y,z-.1,P['lid_clearance_diameter']/2,5.2,note='Through clearance')
            l.bore(x,y,cb,2.15,2.3,note='Head counterbore 2.20 deep')
        rail=front if y==11 else rear
        for z in (8.9,h-5-6.5):
            rail.bore(x,y,z,1,6.6,note='M2 x 0.4-6H full 6.5')
            rail.bore(x,y,8.9 if z==8.9 else z-1.0,.8,7.6,note='Pilot depth 7.5 flat')
    for l in (top,base,front,rear):l.place()
    chrome(a)

def load(path):
    """Immutable frozen assemblies carry detailed installed PCB and wiring geometry."""
    d=App.openDocument(str(ROOT/path))
    rows=[]
    for g in d.Objects:
        if hasattr(g,'Group'):
            for p in g.Group:
                if hasattr(p,'Shape'):
                    rows.append((g.Name,p.Label,p.Shape.copy()))
    App.closeDocument(d.Name)
    return rows
