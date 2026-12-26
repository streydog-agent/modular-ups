"""Power R1. Local sheet solve on *filled* polygons, plated copper vias and ideal contacts at 100 C.
For feeder sensitivity only. Deliberately excludes bus spreading before the cut and any AC claim.
"""
from common import *
import pcbnew as k
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
import math
b=k.LoadBoard(str(OUT/'Power/Power.kicad_pcb'))
rho=1.724e-8*(1+.00393*80)
sheet=rho/70e-6
def loop(s):return [k.ToMM(s.CPoint(i)) for i in range(s.PointCount())]
def pfill(n,l):
    polys=[]
    for z in b.Zones():
        if z.GetLayer()!=l or z.GetNetname()!='/'+n:continue
        filled=z.GetFilledPolysList(l)
        for i in range(filled.OutlineCount()):
            assert not filled.HoleCount(i)
            polys.append(loop(filled.Outline(i)))
    return polys
def barrel(length,drill,plating):return rho*length*1e-3/(math.pi*(drill+plating)*plating*1e-6)
def solve(n,step,plating,omit=None):
    # Use each terminal as one finite equipotential. Every via is a separate resistor.
    ret=n=='PGND';src=n=='HV_LOCAL'
    y0=16 if ret or src else 29
    width=15.5 if src else 9.5
    x=np.arange(step/2,width,step)
    y=np.arange(y0+step/2,28.5 if src else 39 if ret else 48.75,step)
    X,Y=np.meshgrid(x,y)
    def raster(loop):
        m=np.zeros(X.shape,dtype=bool)
        for (ax,ay),(bx,by) in zip(loop,loop[1:]+loop[:1]):
            if ay==by:continue
            ok=(y>=min(ay,by))&(y<max(ay,by))
            idx=np.searchsorted(x,ax+(y[ok]-ay)*(bx-ax)/(by-ay))
            m[ok]^=np.arange(len(x))[None,:]<idx[:,None]
        return m
    candidates=sorted((u,v,k.ToMM(t.GetDrill())) for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetname()=='/'+n
                     for u,v in [k.ToMM(t.GetPosition())] if (u<7.75 and 17<=v<24 if ret else u<6 and y0<=v<35))
    if not ret:assert len(candidates)==3
    def disk(x,y,r):return (X-x)**2+(Y-y)**2<=r**2
    def block(x,y,w,h):return (np.abs(X-x)<=w/2)&(np.abs(Y-y)<=h/2)
    # Number 0 ground, 1 test current. Paired internal nodes for each via.
    a=[];z=[];g=[];count=2+len(candidates)*(1 if ret else 2)
    for i,l in enumerate([k.B_Cu] if ret else [k.In2_Cu,k.F_Cu]):
        copper=np.logical_or.reduce([raster(p) for p in pfill(n,l)])
        label=np.where(copper,-1,-2)
        if i==0:
            if ret:contact=disk(4,35.5,1.4)
            elif src:contact=X>=x[-1]
            else:contact=block(4,45.5,2.8,2.8)
            label[copper&contact]=1
        else:
            contact=block(3.985,25.715,2.03,2.29) if src else block(2.715,31.685,2.03,2.29)
            label[copper&contact]=0
        assert (contact&copper).any()
        for j,(u,v,d) in enumerate(candidates):
            port=disk(u,v,d/2+.07)&copper
            assert port.any(),(n,u,v,d)
            label[port]=2+j+i*len(candidates)
        fresh=label==-1
        label[fresh]=np.arange(count,count+fresh.sum());count+=fresh.sum()
        for u,v in [(label[1:],label[:-1]),(label[:,1:],label[:,:-1])]:
            use=(u>=0)&(v>=0)&(u!=v)
            a.extend(u[use]);z.extend(v[use]);g.extend(np.ones(use.sum())/sheet)
    through=[]
    for j,(u,v,d) in enumerate(candidates):
        if omit==j:continue
        r=barrel(1.24,d,plating)
        a.append(2+j);z.append(0 if ret else 2+j+len(candidates));g.append(1/r)
        through.append((u,v,a[-1],z[-1],r))
    a=np.asarray(a);z=np.asarray(z);g=np.asarray(g)
    A=coo_matrix((np.r_[g,g,-g,-g],(np.r_[a,z,a,z],np.r_[a,z,z,a])),shape=(count,count)).tocsc()[1:,1:]
    rhs=np.zeros(count-1);rhs[0]=1
    # Weak shunt for orphan cells at clipped polygon edges. Require microampere-scale or better KCL.
    from scipy.sparse import eye
    u=np.r_[0,spsolve(A+eye(A.shape[0],format='csc')*1e-10,rhs)]
    assert max(abs(A@u[1:]-rhs))<1e-8
    fractions=[(x,y,(u[i]-u[j])/r) for x,y,i,j,r in through]
    assert abs(sum(p[-1] for p in fractions)-1)<1e-7
    return u[1]*1e3,fractions
detail=[];total=[]
for h,pl,removed in [(.125,.025,None),(.1,.025,None),(.08,.025,None),(.1,.018,None),(.1,.025,0),(.1,.025,1),(.1,.025,2)]:
    path=0
    for n in ['HV_LOCAL','CAP_P','PGND']:
        r,paths=solve(n,h,pl,None if n=='PGND' else removed)
        path+=r
        for x,y,f in paths:
            detail.append([h,pl,'none' if removed is None else removed,n,round(r,6),x,y,round(f,6),round(6.024*f,5),round(27*f,5),'HOLD'])
    wire=rho*2*16.25619e-3/(math.pi*.0005**2)*1000
    total.append([h,pl,'none' if removed is None else removed,round(path,6),round(wire,6),round(path+wire+10,6),round(6.024**2*path*.001,6),round((path+wire+10)*27,5),'HOLD'])
assert abs(total[1][3]/total[2][3]-1)<.04
write(OUT/'Sharing.csv','grid_mm plating_mm omitted_each_trio net section_mohm u_mm v_mm share at6p024_A at27_A release',detail)
write(OUT/'Feeder.csv','grid_mm plating_mm omitted_each_trio copper_mohm ideal_wire_mohm total_with_R580_mohm copper_W_at6p024 mV_at27 release',total)
print(*total,sep='\n')
