"""Motion screening on FreeCAD meshes and circular sweep centre lines.

Rigid contact indications are retested on exact shapes. Triangle and time
sampling do not establish absence of interference between sample poses.
"""
from loadkit import *
from math import inf
from itertools import combinations
import numpy as np
from scipy.spatial import cKDTree
import MeshPart
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray

DEFLECTION=.025
PITCH=1.
IDENTITY=(O,X,Y,Z)

def arr(v):
    return np.array([v.x,v.y,v.z])

def frame(f):
    return arr(f[0]),np.vstack([arr(p) for p in f[1:]])

def nodes(run,pitch=PITCH):
    pts=[]
    for r in run.reaches:
        n=int(ceil(r.length/pitch))
        f=np.arange(n,dtype=float)/n
        st=arr(r.start)
        if r.rad:
            a=f*r.angle
            c=arr(r.centre)
            q=c+(st-c)*np.cos(a[:,None])+r.rad*arr(r.tangent)*np.sin(a[:,None])
        else:q=st+f[:,None]*arr(r.end-r.start)
        pts.append(q)
    return np.vstack([*pts,arr(run.pos)])

class Stock:
    def __init__(self,key,path,od):
        self.key=key
        self.path=path
        self.r=od*.5
        self.points=nodes(path)
        self.tree=cKDTree(self.points)
        # Maximum centre-curve sag to the straight chord approximation.
        self.sag=.125*PITCH**2/path.minimum

    def apart(self,other):
        d=self.tree.query(other.points)[0].min()
        # For the nearest chord pair use the nearer end of each chord.
        # If both feet are internal the offset is orthogonal to both.
        # If a foot is at its endpoint no correction for that chord.
        return sqrt(max(0.,d*d-PITCH**2))-self.sag-other.sag-self.r-other.r

    def selfgap(self):
        reach=np.cumsum(np.r_[0.,np.linalg.norm(np.diff(self.points,axis=0),axis=1)])
        pairs=self.tree.query_pairs(2*self.r+3.,output_type='ndarray')
        a,b=pairs.T
        far=reach[b]-reach[a]>4.*self.r+4.
        if not far.any():return 2.8
        d=np.linalg.norm(self.points[a[far]]-self.points[b[far]],axis=1).min()
        return sqrt(max(0.,d*d-PITCH**2))-2*self.sag-2*self.r

class Solid:
    def __init__(self,key,shape):
        self.key=key
        self.shape=shape
        self.children=shape.Solids
        boxes=np.array([bounds(s) for s in self.children])
        self.mid=.5*(boxes[:,:3]+boxes[:,3:])
        self.half=.5*(boxes[:,3:]-boxes[:,:3])
        # Avoid OCC's relative per-edge tessellation on long arc edges.
        raw=MeshPart.meshFromShape(Shape=shape,LinearDeflection=DEFLECTION,
                                  AngularDeflection=.10,Relative=False)
        pts,tris=raw.Topology
        self.xyz=np.asarray([(v.x,v.y,v.z) for v in pts])
        vertex=vtk.vtkPoints()
        vertex.SetData(numpy_to_vtk(self.xyz,deep=True))
        tri=vtk.vtkCellArray()
        tri.SetData(3,numpy_to_vtkIdTypeArray(np.asarray(tris,dtype=np.int64).ravel(),deep=True))
        self.mesh=m=vtk.vtkPolyData()
        m.SetPoints(vertex)
        m.SetPolys(tri)
        self.index=vtk.vtkStaticCellLocator()
        self.index.SetDataSet(m)
        self.index.BuildLocator()
        self.d=vtk.reference(0.)
        self.sub=vtk.reference(0)
        self.cell=vtk.reference(0)
        self.near=[0.,0.,0.]
        self.box=np.array(bounds(shape)).reshape((2,3))
        self.known={}

    def gap(self,wire,f=IDENTITY,clip=None):
        p,b=frame(f)
        x=(wire.points-p)@b.T
        if clip is not None:x=clip(x)
        reach=wire.r+2.
        inside=np.all((x>=self.box[0]-reach)&(x<=self.box[1]+reach),axis=1)
        if not inside.any():return 1.85
        q=x[inside]
        key=(round(wire.r,5),q.round(6).tobytes())
        if key in self.known:return self.known[key]
        test=self.index.FindClosestPointWithinRadius
        d2=reach*reach
        for u in q:
            if test(u,reach,self.near,self.cell,self.sub,self.d):d2=min(d2,float(self.d))
        result=sqrt(max(0.,d2-.25*PITCH**2))-wire.sag-wire.r-DEFLECTION
        self.known[key]=result
        return result

class Moved:
    def __init__(self,base,f=IDENTITY):
        self.base=base
        self.f=f
        self.key=base.key
        p,b=frame(f)
        xyz=base.xyz@b+p
        self.box=np.array((np.min(xyz,axis=0),np.max(xyz,axis=0)))
        self.mid=base.mid@b+p
        self.half=base.half@np.abs(b)
    def exact(self):
        return orient(self.base.shape,*self.f)
    def gap(self,w,clip=None):
        return self.base.gap(w,self.f,clip)
    def hit(self,other):
        if np.any(np.minimum(self.box[1],other.box[1])-np.maximum(self.box[0],other.box[0])<-.06):
            return 0.
        a=self
        b=other
        tag=(b.key,tuple(tuple(round(v,6) for v in r) for r in a.f+b.f))
        if tag not in self.base.known:
            test=np.all(np.abs(a.mid[:,None,:]-b.mid[None,:,:])<a.half[:,None,:]+b.half[None,:,:],axis=2)
            volume=0.
            for i,j in zip(*np.where(test)):
                s=orient(a.base.children[i],*a.f)
                t=orient(b.base.children[j],*b.f)
                volume+=intersection(s,t)
            self.base.known[tag]=volume
        return self.base.known[tag]
