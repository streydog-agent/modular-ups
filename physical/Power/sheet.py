"""Finite-volume DC sheet-current model of the saved KiCad filled copper.

Coordinates and all lengths are in mm. A cell-centred square sheet mesh
coarsens by factors of two only in uninterrupted copper. Every boundary
step, electrode and plated-hole wall retains a band of fine cells. The
sheet conductance is t/rho per square. Faces shared by unlike cell sizes
combine in parallel. Each plated bore has one equipotential ring on each
layer and five inter-layer shell resistances. See Review.md for exclusions.
"""
from dataclasses import dataclass
from math import pi
import os
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse import linalg as sp
import cairo
from board import *
import views, stack


def rho(deg_c):
    return 1.724e-5*(1.+.00393*(deg_c-20.))


@dataclass(frozen=True)
class Material:
    temperature: float=85.
    outer: float=.030
    inner: float=.015
    wall: float=.015

    def film(self,index):
        return self.outer if index in (0,5) else self.inner

    @property
    def resistivity(self):
        return rho(self.temperature)


@dataclass(frozen=True)
class Hole:
    pin: str
    x: float
    y: float
    width: float
    height: float

    def section(self,plate):
        # Round-ended slot or round plated hole. The specified bore
        # is finished size for PTH. Via drill assumptions are in Review.
        perimeter=pi*(min(self.width,self.height)+plate)+2*abs(self.width-self.height)
        return perimeter*plate


def dimensions(p,drill=False):
    w,h=xy(p.GetDrillSize() if drill else p.GetSize())
    if round(p.GetOrientationDegrees()/90)%2:
        return h,w
    return w,h


def key(p):
    return p.GetParentAsString()+'.'+p.GetNumber()


def render(c,layer,zones,segments,pads,vias):
    """Union of native filled polygons, tracks and pads before drilling."""
    c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_antialias(cairo.ANTIALIAS_NONE)
    c.set_source_rgba(1,1,1,1)
    for z in zones:
        if z.GetLayer()!=layer:
            continue
        poly=z.GetFilledPolysList(layer)
        for i in range(poly.OutlineCount()):
            for chain in [poly.Outline(i)]+[poly.Hole(i,k) for k in range(poly.HoleCount(i))]:
                for j,p in enumerate(chain.CPoints()):
                    (c.move_to if j==0 else c.line_to)(*xy(p))
                c.close_path()
            c.fill()
    for t in segments:
        if t.GetLayer()==layer:
            views.line(c,t.GetWidth()/1e6,[xy(t.GetStart()),xy(t.GetEnd())])
    for p in pads:
        if p.IsOnLayer(layer):
            views.pad(c,p)
            c.fill()
    for v in vias:
        c.arc(*xy(v.GetPosition()),v.GetWidth(F)/2e6,0,2*pi)
        c.fill()


def shape(grid,scale,x,y,w,h,tag,rounded=False):
    """Mark only cells inside the specified footprint and existing copper."""
    i,j=int((x-w/2)*scale),int((y-h/2)*scale)
    right,bottom=int((x+w/2)*scale)+1,int((y+h/2)*scale)+1
    xdist=np.abs((np.arange(i,right)+.5)/scale-x)
    ydist=np.abs((np.arange(j,bottom)+.5)/scale-y)[:,None]
    r=min(w,h)/2 if rounded else 0.
    area=grid[j:bottom,i:right]
    if r:
        inside=np.maximum(xdist-w/2+r,0)**2+np.maximum(ydist-h/2+r,0)**2<=r*r
    else:
        inside=(xdist<=w/2)&(ydist<=h/2)
    assert (inside & (area!=0)).any(),(x,y,w,h,tag)
    area[inside & (area!=0)]=tag


def grid_nodes(material,offset,peak):
    """Material is 0 void, -1 film, positive imposed electrode or barrel."""
    heights=[material<0]
    for _ in range(peak):
        p=heights[-1]
        # Each 2x2 merged square must have a one-cell guard of uniformly
        # conductive neighbors at this level. This also balances the grid.
        nearby=ndimage.minimum_filter(p,size=3,mode='constant',cval=False)
        m=nearby[::2,::2]&nearby[1::2,::2]&nearby[::2,1::2]&nearby[1::2,1::2]
        heights.append(m)
    rows,cols=material.shape
    sizes=[]
    for k in reversed(range(len(heights))):
        step=1<<k
        valid=heights[k]&(material[::step,::step]<0)
        r,c=np.nonzero(valid)
        size=len(r)
        tags=np.arange(offset,offset+size,dtype=np.int32)
        material.reshape(rows//step,step,cols//step,step)[r,:,c,:]=tags[:,None,None]
        sizes.append(np.full(size,step,np.int16))
        offset+=size
    assert material.min()>=0
    return np.concatenate(sizes)


def occupied_bounds(film,alignment):
    # Align crops to both integer mm and the largest mesh square.
    # Coordinate indices and merge boundaries stay fixed board-wide.
    def active(a):
        nz=np.flatnonzero(a)
        if not len(nz):
            return slice(0,alignment)
        return slice(nz[0]//alignment*alignment,(nz[-1]//alignment+1)*alignment)
    return active(np.any(film,axis=1)),active(np.any(film,axis=0))


def faces(grid,axis):
    if axis==0:
        a,b=grid[:,:-1],grid[:,1:]
    else:
        a,b=grid[:-1],grid[1:]
    mask=(a!=b)&(a!=0)&(b!=0)
    return a[mask],b[mask],mask


class OpenElectrode(ValueError):
    """A modelled through path is open or under-resolved."""


class Network:
    """One KiCad net, ideal electrodes (port 0 is the reference)."""
    def __init__(self,board,name,ports,*,scale=16,max_step=.25,
                 source_face=0,contact=.70,material=Material()):
        self.name=name
        self.ports=list(ports)
        self.scale=scale
        self.material=material
        self.width=int(WIDTH*scale)
        self.height=int(HEIGHT*scale)
        self.peak=0
        while (2<<self.peak)<=max_step*scale and self.peak<5:
            self.peak+=1
        alignment=max(4,1<<self.peak)
        cols=(self.width+alignment-1)//alignment*alignment
        rows=(self.height+alignment-1)//alignment*alignment
        def wanted(t):
            return t.GetNetname().split('/')[-1]==name
        zones=[t for t in board.Zones() if not t.GetIsRuleArea() and wanted(t)]
        tracks=[t for t in board.GetTracks() if wanted(t)]
        vias=[t for t in tracks if t.Type()==pcb.PCB_VIA_T]
        copper=[t for t in tracks if t.Type()==pcb.PCB_TRACE_T]
        pads=[p for p in board.GetPads() if wanted(p)]
        ids={label:k+1 for k,group in enumerate(ports) for label in group.split()}
        assert set(ids)<={key(p) for p in pads},(name,set(ids)-{key(p) for p in pads})
        assert len(ports)>=2
        holes=[Hole(key(p),*xy(p.GetPosition()),*dimensions(p,True))
               for p in pads if p.GetDrillSizeX()]
        for via in vias:
            drill=via.GetDrillValue()/1e6
            holes.append(Hole('',*xy(via.GetPosition()),drill,drill))
        self.holes=holes
        self.barrel=np.zeros((6,len(holes)),np.int32)
        offset=len(ports)+1
        for z in range(6):
            for j,hole in enumerate(holes):
                if hole.pin in ids and z==source_face:
                    self.barrel[z,j]=ids[hole.pin]
                else:
                    self.barrel[z,j]=offset
                    offset+=1
        self.grid=[]
        self.windows=[]
        self.copper_mm2=[]
        sizes=[np.ones(offset,dtype=np.int16)]
        for z,layer in enumerate(CU):
            image=cairo.ImageSurface(cairo.FORMAT_A8,cols,rows)
            context=cairo.Context(image)
            context.scale(scale,scale)
            render(context,layer,zones,copper,pads,vias)
            image.flush()
            pixels=np.frombuffer(image.get_data(),np.uint8).reshape(rows,cols)
            grid=np.where(pixels,-1,0).astype(np.int32)
            for p in pads:
                label=key(p)
                if label not in ids or p.GetDrillSizeX() or not p.IsOnLayer(layer):
                    continue
                x,y=xy(p.GetPosition())
                w,h=dimensions(p)
                if label.startswith('J') and not label.startswith('JP') and w>1.5:
                    # Contact band on a hand soldered wire.
                    w=min(w*contact,1.6 if label[:5] in ('J7840','J7841') else 1.25)
                    h*=contact
                else:
                    w*=contact
                    h*=contact
                shape(grid,scale,x,y,w,h,ids[label])
            for j,hole in enumerate(holes):
                shape(grid,scale,hole.x,hole.y,hole.width,hole.height,
                      self.barrel[z,j],True)
            window=occupied_bounds(pixels,np.lcm(scale,alignment))
            self.windows.append(window)
            film=grid[window]
            occupied=np.count_nonzero(film)
            if holes:
                occupied-=np.count_nonzero(np.isin(film,self.barrel[z,:]))
            self.copper_mm2.append(occupied/scale**2)
            sizes.append(grid_nodes(film,offset,self.peak))
            assert film.min()>=0
            self.grid.append(grid)
            offset+=len(sizes[-1])
        self.size=np.concatenate(sizes)
        self.nodes=len(self.size)-1
        assert self.nodes==offset-1
        cross=np.array([hole.section(material.wall) for hole in holes])
        self.vertical=cross[None,:]/(material.resistivity*np.array(stack.sheet_spacing())[:,None])

    def edges(self,z,orientation):
        a,b,m=faces(self.grid[z][self.windows[z]],orientation)
        squares=2./(self.size[a]+self.size[b])
        return a,b,squares*self.material.film(z)/self.material.resistivity,m

    def matrix(self):
        n=self.nodes
        y=sparse.csr_matrix((n,n))
        for z in range(6):
            for o in (0,1):
                a,b,g,_=self.edges(z,o)
                y+=sparse.csr_matrix((g,(a-1,b-1)),shape=(n,n))
            if z==5:
                continue
            a,b=self.barrel[z:z+2]
            y+=sparse.csr_matrix((self.vertical[z],(a-1,b-1)),shape=(n,n))
        y=(y+y.T).tocsr()
        y.eliminate_zeros()
        _,labels=sparse.csgraph.connected_components(y,directed=False)
        nport=len(self.ports)
        if np.any(labels[:nport]!=labels[0]):
            separate=[self.ports[i] for i in np.flatnonzero(labels[:nport]!=labels[0])]
            raise OpenElectrode(f'{self.name} discontinuity at '+', '.join(separate))
        floating=labels!=labels[0]
        self.lost_area_mm2=float((self.size[1:][floating].astype(float)**2).sum()/self.scale**2)
        diag=y.sum(axis=1).A1
        diag[floating]+=1.
        return sparse.diags(diag,format='csr')-y

    def solve(self,verbose=False):
        g=self.matrix()
        if verbose:
            print(f'{self.name}: {self.nodes} nodes, {len(self.holes)} holes, '
                  f'{self.lost_area_mm2:.3f} mm2 isolated',flush=True)
        # Remove electrode 1 as reference. The nodal matrix is then SPD.
        y=g[1:,1:].tocsc()
        lu=sp.splu(y,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0.,
                   options=dict(SymmetricMode=True))
        n=len(self.ports)-1
        v=np.zeros((n,self.nodes+1))
        self.residual=0.
        for j in range(n):
            f=np.zeros(self.nodes-1)
            f[j]=1.
            b=lu.solve(f)
            self.residual=max(self.residual,float(np.max(np.abs(y@b-f))))
            v[j,2:]=b
        assert self.residual<1e-8,(self.name,self.residual)
        self.responses=v.T
        z=self.responses[2:2+n]
        assert np.allclose(z,z.T,rtol=1e-7,atol=1e-11)
        assert np.linalg.eigvalsh(z).min()>0
        self.impedance=z
        self.via_transfer=self.vertical[...,None]*(self.responses[self.barrel[:-1]]
                                                   -self.responses[self.barrel[1:]])
        return self

    def between(self,i,j):
        a=np.zeros(len(self.ports))
        a[i]=1.
        a[j]=-1.
        return a[1:]@self.impedance@a[1:]

    def transfer(self,loads):
        currents=np.asarray(loads,float)
        assert currents.shape[-1]==len(self.ports)
        assert np.max(np.abs(currents.sum(axis=-1)))<1e-8
        x=currents[...,1:]
        volts=x@self.impedance
        watts=(volts*x).sum(axis=-1)
        return volts,watts

    def rms_field(self,loads,weights):
        """Per-layer current density keyed to time-average Joule loss.

        Allocate each face loss to the adjacent cell halves in proportion
        to their lengths. The square root of loss/(rho*volume) gives RMS
        film J including x and y. Compare integrated dissipation against
        terminal power, independently including the vertical shell loss.
        """
        weighted=loads[:,1:]*np.sqrt(weights)[:,None]
        _,s,v=np.linalg.svd(weighted,full_matrices=False)
        active=s>1e-9
        modes=self.responses@(s[active,None]*v[active]).T
        total=0.
        for z,window in enumerate(self.windows):
            grid=self.grid[z][window]
            loss=np.zeros(self.nodes+1)
            for orientation in (0,1):
                a,b,g,_=self.edges(z,orientation)
                delta=modes[a]-modes[b]
                heat=g*np.einsum('ij,ij->i',delta,delta)
                part=self.size[a]/(self.size[a]+self.size[b])
                loss+=np.bincount(a,weights=heat*part,minlength=self.nodes+1)
                loss+=np.bincount(b,weights=heat*(1.-part),minlength=self.nodes+1)
            watts=float(loss.sum())
            total+=watts
            cells=np.bincount(grid.ravel(),minlength=self.nodes+1)
            volume=np.maximum(cells,1)*self.material.film(z)/self.scale**2
            j=np.sqrt(loss/(self.material.resistivity*volume))
            field=j[grid].astype(np.float32)
            occupied=grid>0
            if self.holes:
                occupied&=~np.isin(grid,self.barrel[z])
            field[~occupied]=0
            yield z,field,occupied,watts
        dropped=modes[self.barrel[:-1]]-modes[self.barrel[1:]]
        total+=np.sum(self.vertical*np.einsum('ijk,ijk->ij',dropped,dropped))
        expected=float(weights@self.transfer(loads)[1])
        assert abs(total-expected)<1e-7*expected+1e-11,(self.name,total,expected)

    def sample(self,pad,layer=F):
        """Observe a ground potential without adding an artificial bond."""
        x,y=xy(pad.GetPosition())
        index=self.grid[CU.index(layer)][int(y*self.scale),int(x*self.scale)]
        assert index>0,(self.name,key(pad))
        return self.responses[index]
