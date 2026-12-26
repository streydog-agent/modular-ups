"""Read saved KiCad fills and solve DC conductance screens on the input copper."""
from pathlib import Path
import csv,math,os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy import sparse as sp
import pcbnew as p
D=Path(__file__).resolve().parent
rho=1.724e-8*(1+.00393*80) # previous Control 100 C copper scenario
rs=rho/70e-6
layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]
depth=[0,.27,1.24,1.51]

def measure(board,net,port1,port2,box,h):
    x0,y0,x1,y1=box
    x=np.arange(x0+h/2,x1,h);y=np.arange(y0+h/2,y1,h)
    X,Y=np.meshgrid(x,y)
    labels=np.full((4,len(y),len(x)),-1,dtype=int)
    vias=[]
    # Filled polygon vertices are in absolute board coordinates.
    for zone in board.Zones():
        if zone.GetNetname().strip('/')!=net or zone.GetIsRuleArea():continue
        f=zone.GetFilledPolysList(zone.GetLayer())
        for i in range(f.OutlineCount()):
            assert f.HoleCount(i)==0
            line=f.Outline(i)
            pts=[p.ToMM(line.CPoint(k)) for k in range(line.PointCount())]
            mask=np.zeros(X.shape,bool)
            for (a,b),(c,d) in zip(pts,pts[1:]+pts[:1]):
                if d==b:continue
                j=(y>=min(b,d))&(y<max(b,d))
                cut=np.searchsorted(x,a+(c-a)*(y[j]-b)/(d-b))
                mask[j]^=np.arange(len(x))[None,:]<cut[:,None]
            labels[layers.index(zone.GetLayer()),mask]=0
    for t in board.GetTracks():
        if t.GetNetname().strip('/')!=net:continue
        a,b=p.ToMM(t.GetStart())
        if t.GetClass()=='PCB_VIA':
            if x0<a<x1 and y0<b<y1:
                vias.append((a,b,p.ToMM(t.GetWidth(p.F_Cu))/2,p.ToMM(t.GetDrillValue())))
            continue
        c,d=p.ToMM(t.GetEnd())
        w=p.ToMM(t.GetWidth())/2
        if max(a,c)+w<x0 or min(a,c)-w>x1 or max(b,d)+w<y0 or min(b,d)-w>y1:continue
        u=np.clip(((X-a)*(c-a)+(Y-b)*(d-b))/max(1e-15,(a-c)**2+(b-d)**2),0,1)
        labels[layers.index(t.GetLayer()),(X-a-u*(c-a))**2+(Y-b-u*(d-b))**2 <= w*w]=0
    # Ideal terminal interfaces. Alternate terminals of same net shorted only when listed together.
    terms=[]
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if not pad.GetNumber() or pad.GetNetname().strip('/')!=net:continue
            a,b=p.ToMM(pad.GetPosition())
            if not (x0<a<x1 and y0<b<y1):continue
            ident=fp.GetReference()+'.'+pad.GetNumber()
            bound=pad.GetBoundingBox()
            w,v=p.ToMM(bound.GetSize())
            mask=(abs(X-a)<=w/2)&(abs(Y-b)<=v/2)
            if pad.GetShape()==p.PAD_SHAPE_CIRCLE:mask=(X-a)**2+(Y-b)**2<=(w/2)**2
            k=1 if ident in port1.split() else 2 if ident in port2.split() else 0
            if k:terms.append(ident)
            for i,l in enumerate(layers):
                if pad.IsOnLayer(l):
                    labels[i,mask]=k
            if not k and pad.GetDrillSize().x:
                vias.append((a,b,min(w,v)/2,p.ToMM(pad.GetDrillSize().x)))
    assert set(terms)==set((port1+' '+port2).split()),(net,terms)
    n=2
    vertical=[]
    for a,b,r,drill in vias:
        keep=(X-a)**2+(Y-b)**2<=r*r
        ids=[]
        for i in range(4):
            hit=np.unique(labels[i,keep])
            if len(hit)==1 and hit[0]==-1:continue
            if hit[-1]>0:
                k=hit[-1]
            else:
                n+=1;k=n
            labels[i,keep]=k
            ids.append((k,depth[i]))
        for (i,z),(j,u) in zip(ids,ids[1:]):
            rv=rho*(u-z)/(math.pi*drill*25e-6)
            vertical.append((i-1,j-1,rs/rv))
    free=labels==0
    labels[free]=np.arange(n+1,n+1+int(free.sum()))
    n+=free.sum()
    edges=[]
    for a,b in ((labels[:,1:,:],labels[:,:-1,:]),(labels[:,:,1:],labels[:,:,:-1])):
        ok=(a>0)&(b>0)&(a!=b)
        edges.append(np.stack((a[ok]-1,b[ok]-1,np.ones(ok.sum()))))
    if vertical:edges.append(np.array(vertical).T)
    a,b,g=np.concatenate(edges,axis=1)
    lap=sp.coo_matrix((np.r_[g,g,-g,-g],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(n,n)).tocsr()
    _,cc=sp.csgraph.connected_components(lap,directed=False)
    assert cc[0]==cc[1],(net,h)
    live=(cc==cc[0]);live[1]=False
    mat=lap[live][:,live]
    rhs=np.zeros(mat.shape[0]);rhs[0]=1.
    z=sp.linalg.spsolve(mat,rhs)
    assert np.max(abs(mat@z-rhs))<1.e-8
    return dict(net=net,first=port1,last=port2,grid_mm=h,nodes=len(z),
                hot_mohm=round(1000*z[0]*rs,6),release='HOLD')

def main(control=None, output=D/"Copper.csv"):
    rows=[]
    for name in ('Control','Power'):
        path = control if name=='Control' and control else D.parents[1]/name.lower()/(name+'.kicad_pcb')
        b=p.LoadBoard(str(path))
        assert b.GetCopperLayerCount()==4
        if name=='Control':
            jobs=[('BOOST_IN','J560.1','Q561.5'),('ISO_SRC','Q561.2 Q561.3 Q561.4','Q562.2 Q562.3 Q562.4'),
                  ('LV_FAST','Q562.5','R501.1'),('L_IN','R501.4','J562.1'),('PGND','J561.1','J563.1')]
            box=(149,73,169,155)
        else:
            jobs=[('SW1','J551.1','Q502.2'),('SW1','J551.1','Q503.3'),
                  ('LEG_H','Q503.2','D503.1 D503.3'),('PGND','J552.1','Q502.3')]
            box=(22,0,68,29)
        for h in (.25,.15):
            for job in jobs:
                r=dict(board=name,**measure(b,*job,box,h))
                rows.append(r)
                print(r,flush=True)
    with output.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
