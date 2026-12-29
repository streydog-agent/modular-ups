"""Pairwise jacket clearance for smooth centre curves on a 0.50 mm mesh."""
from loadkit import *
import numpy as np
from scipy.spatial import cKDTree

PITCH=.50

def arr(v):
    return np.array([v.x,v.y,v.z])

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
