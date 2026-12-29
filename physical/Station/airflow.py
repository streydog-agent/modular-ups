"""Geometric ventilation screen and explicitly assumed fan/load sensitivities.

Use the native-derived closed triangles from views.py. Build a six-neighbour
air volume, restricting the exit to the fan annulus. No CFD or temperature
rating. Loss coefficients, density, inlet and outlet projections are probes.
"""
import sys,gzip,json,hashlib
from collections import Counter
from pathlib import Path
from math import pi
import numpy as np
from scipy import ndimage
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray,vtkPolyData
from vtkmodules.vtkImagingStencil import vtkPolyDataToImageStencil,vtkImageStencilToImage
from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
from datums import HERE,read
from procurement import save


# San Ace 9GA0412P6G001, pp.26–27. Manual readings from the example graph at
# 12 V, 100 percent. Endpoints from the table. Intermediate pressure in Pa.
CURVE=((0,318),(.04,302),(.08,257),(.12,217),(.16,172),(.20,125),
       (.23,112),(.27,107),(.30,101),(.34,82),(.38,47),(.42,0))
FRONT=[(34.2,72.2,z) for z in (37.,42.6,48.2,53.8)]+[
       (105.,118.,z) for z in (4.6,10.2,15.8,21.4,27.,32.6)]+[
       (36.,43.5,z) for z in (5.,10.6,16.2,21.8,27.,32.6)]
REAR=[(64.-u,64.+u,27.+5.35*i) for i in range(-3,4)
      for u in (min(19.5,26.45-abs(i)*5.35),)]


def grids(data):
    n=Counter()
    with gzip.open(data,'rb') as f:
        assert hashlib.sha256((HERE/'Station.FCStd').read_bytes()).hexdigest()==f.readline().decode().strip()
        while line:=f.readline():
            unit,key,parent,role,rgb,material,count,tri=json.loads(line)
            p=np.frombuffer(f.read(count*12),'<f4').reshape(count,3)
            ids=np.frombuffer(f.read(tri*12),'<i4').reshape(tri,3)
            n[unit]+=1
            if unit in ('Station','Power','Control','Harness','Budget') and key!='B1401Impeller':
                yield unit,key,p,ids
    assert [n[k] for k in ('Station','Harness','Power','Control')]==[597,635,1866,2397]
    print('CAD solids',n,flush=True)


def polygon(points,ids):
    p=vtkPoints()
    p.SetData(numpy_to_vtk(points,deep=True))
    c=vtkCellArray()
    c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,ids.size+1,3,dtype='i8'),deep=True),
              numpy_to_vtkIdTypeArray(ids.astype('i8').ravel(),deep=True))
    surface=vtkPolyData()
    surface.SetPoints(p)
    surface.SetPolys(c)
    return surface


def openings(x,z,slots):
    r=1.93
    keep=np.zeros((len(z),len(x)),bool)
    for a,b,h in slots:
        xd=np.maximum(0,np.abs(x-(a+b)*.5)-(b-a)*.5+r)
        zd=np.maximum(0,np.abs(z-h)-1.95+r)
        keep|=xd[None,:]**2+zd[:,None]**2<=r*r
    return keep


def area(slots):
    return sum((b-a)*3.90-(4-pi)*1.93**2 for a,b,h in slots)


class Grid:
    def __init__(self,d,y0,y1):
        self.d=d
        self.x,self.y,self.z=[np.arange(lo+d/2,hi,d) for lo,hi in
                              ((2.,124.),(y0,y1),(1.5,56.5))]
        self.orig=np.array((self.x[0],self.y[0],self.z[0]))
        self.sizes=np.array(tuple(map(len,(self.x,self.y,self.z))))
        self.groups={k:np.zeros(tuple(self.sizes[::-1]),dtype=bool) for k in ('Station','Cards','Harness','Budget')}
        self.fan=(self.x[None,:]-64.)**2+(self.z[:,None]-27.)**2
        self.annulus=(self.fan>=10.5**2)&(self.fan<=18.95**2)
        self.entry=openings(self.x,self.z,FRONT)
        self.exit=openings(self.x,self.z,REAR)
    def apply(self,unit,a,b,points,ids):
        lower=np.maximum(0,np.ceil((a-self.orig)/self.d).astype(int))
        upper=np.minimum(self.sizes-1,np.floor((b-self.orig)/self.d).astype(int))
        if np.any(lower>upper):return
        if unit in ('Power','Control'):unit='Cards'
        proc=vtkPolyDataToImageStencil()
        proc.SetInputData(polygon(points,ids))
        proc.SetOutputSpacing(*([self.d]*3))
        proc.SetOutputOrigin(*self.orig)
        proc.SetOutputWholeExtent(*[int(v) for pair in zip(lower,upper) for v in pair])
        proc.SetTolerance(1e-6)
        image=vtkImageStencilToImage()
        image.SetInputConnection(proc.GetOutputPort())
        image.SetOutsideValue(0)
        image.SetInsideValue(1)
        image.SetOutputScalarTypeToUnsignedChar()
        image.Update()
        values=vtk_to_numpy(image.GetOutput().GetPointData().GetScalars())
        obj=values.reshape(tuple((upper-lower+1)[::-1])).astype(bool)
        where=tuple(slice(a,b+1) for a,b in zip(lower[::-1],upper[::-1]))
        self.groups[unit][where]|=obj
    def fitted(self,objects):
        space=np.ones_like(self.groups['Station'])
        for key in objects:
            space&=~self.groups[key]
        # Restrict inlet and outlet planes to purpose-made apertures. Do not
        # credit edges, screw reliefs, internal bypass or flow through a hub.
        for j,y in enumerate(self.y):
            if y<2.20:space[:,j,:]&=self.entry
            if y>201.8:space[:,j,:]&=self.exit
            if 181.8<=y<=201.8:space[:,j,:]&=self.annulus
        return space
    def cover(self,objects,erode):
        space=self.fitted(objects)
        # Extend the terminal planes before erosion so boundaries in the
        # stream direction do not trivially plug all the slots.
        if erode:
            edge=np.pad(space,((0,0),(1,1),(0,0)),'edge')
            space=ndimage.binary_erosion(edge,structure=np.ones((3,3,3),bool))[:,1:-1,:]
        connected,n=ndimage.label(space)
        common=np.intersect1d(np.unique(connected[:,0,:]),np.unique(connected[:,-1,:]))
        common=common[common>0]
        assert len(common)>0,(objects,n)
        through=np.isin(connected,common)
        sections=through.sum(axis=(0,2))*self.d**2
        j=np.where((self.y>10)&(self.y<181.8))[0]
        worst=j[np.argmin(sections[j])]
        return [sections[0],sections[worst],self.y[worst],sections[-1],float(through.sum())*self.d**3/1e3],sections
    def rays(self,objects,lower,upper):
        mask=(self.y>=lower)&(self.y<upper)
        return np.logical_and.reduce(self.fitted(objects)[:,mask,:],axis=1).sum()*self.d**2


def screens(data,write=False):
    duct=Grid(.5,.5,203.5)
    intake=Grid(.25,.75,20.)
    outlet=Grid(.25,181.75,203.25)
    for unit,key,p,ids in grids(data):
        lo,hi=p.min(0),p.max(0)
        for g in (duct,intake,outlet):
            g.apply(unit,lo,hi,p,ids)
    groups=('Station','Cards','Harness','Budget')
    rows=[['Occupancy','Grid_mm','Erosion_cells','Entry_mm2','InternalMin_mm2','MinY_mm',
           'Exit_mm2','Connected_cm3','State']]
    summary=[['Y_mm','Shell_mm2','Cards_mm2','Installed_mm2','Allowance_mm2','Eroded_mm2','State']]
    profiles=[duct.y]
    for label,n,erode in (('Shell',1,0),('Cards',2,0),('Installed',3,0),('Allowance',4,0),('Eroded',4,1)):
        result,profile=duct.cover(groups[:n],erode)
        rows.append([label,duct.d,erode,*[round(float(v),4) for v in result],'HOLD'])
        print(rows[-1],flush=True)
        profiles.append(profile)
    summary.extend([*map(float,row),'HOLD'] for row in zip(*profiles,strict=True))
    assert np.all(np.diff(np.asarray(profiles[1:]),axis=0)<=0.)
    save('Ventilation',rows,write)
    save('SectionsAir',summary,write)
    sight=[['Region','Y0_mm','Y1_mm','Slots','ExactFlat_mm2','Grid_mm','AxialOpen_mm2','State']]
    for name,grid,slots,ranges in (
        ('Intake',intake,FRONT,((.75,2.2),(.75,10.),(.75,20.))),
        ('Exhaust',outlet,REAR,((201.8,203.25),(197.,203.25),(181.75,203.25)))):
        opening=area(slots)
        for i,(a,b) in enumerate(ranges):
            ray=grid.rays(groups,a,b)
            if i==0:assert abs(ray/opening-1.)<.05,(name,ray,opening)
            sight.append([name,a,b,len(slots),round(opening,3),grid.d,ray,'HOLD'])
            print(sight[-1],flush=True)
    save('Sight',sight,write)


def crossings():
    rows=read(HERE/'Sight.csv')
    throat=float(read(HERE/'Ventilation.csv')[3]['InternalMin_mm2'])
    inlet,outlet=[float(rows[i]['AxialOpen_mm2']) for i in (1,4)]
    duty=read(HERE.parent/'Power/Evidence/Heat.csv')
    hot=max(float(r['Subtotal_W']) for r in duty)
    assumed=max(float(r['Assumed_boost_loss_W']) for r in duty)
    loads={r['Stage']:float(r['Brick_output_W'])+float(r['Brick_loss_80pct_W'])
           for r in read(HERE.parents[1]/'electronics/Control/Supply.csv') if r['Role']=='key'}
    aux,high=[round(loads[k],4) for k in ('run','run_trial')]
    curves=np.array(CURVE)
    def equilibrium(k,fi,fo,delta=0):
        if fi*fo==0:return 0.,0.
        factor=k*(1.15/2.)*sum((1.e6/(a*60.))**2 for a in (inlet*fi,throat,outlet*fo))
        lo,hi=0.,.42
        for i in range(60):
            m=(lo+hi)*.5
            dp=np.interp(m,*curves.T)+delta
            if dp>factor*m*m:lo=m
            else:hi=m
        return m,m*m*factor
    sensitivity=[['Test','K_each','Inlet_fraction','Outlet_fraction','Curve_shift_Pa','Flow_m3_min',
                  'Loss_Pa','Power_subtotal_W','Assumed_loss_W','Aux_run_W','Aux_trial_W',
                  'MixedRise_K','TrialRise_K','State']]
    for label,k,fi,fo in [('Easy',.5,1.,1.),('Trial',1.5,1.,1.),('Tortuous',4.,1.,1.),
                          ('Half intake',1.5,.5,1.),('Half exhaust',1.5,1.,.5),
                          ('Both half',1.5,.5,.5),('Plugged intake',1.5,0.,1.),
                          ('Plugged exhaust',1.5,1.,0.),('Stopped',1.5,1.,1.)]:
        for bias in ((-10,0,10) if fi*fo and label!='Stopped' else (0,)):
            q,p=equilibrium(k,fi,fo,bias) if label!='Stopped' else (0.,0.)
            rises=[round((assumed+w)/(1.15*1005.*q/60.),3) if q>0 else 'No forced-flow solution'
                   for w in (aux,high)]
            sensitivity.append([label,k,fi,fo,bias,round(q,5),round(p,3) if q else 'No balance',
                                hot,assumed,aux,high,*rises,'HOLD'])
    assert sensitivity[5][5]>sensitivity[11][5]>sensitivity[17][5]>0
    assert all(r[5]==0 for r in sensitivity[-3:])
    return sensitivity


if __name__=='__main__':
    writing='--write' in sys.argv
    if '--mesh' in sys.argv:
        screens(Path(sys.argv[sys.argv.index('--mesh')+1]),writing)
    save('Cooling',crossings(),writing)
