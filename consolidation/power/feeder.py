"""Estimate C502 supply and return loss from saved KiCad In2/B fills. No operating authorization."""
import csv
from math import pi
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
import pcbnew as pcb
import reservoir

D=Path(__file__).resolve().parent
rho=1.724e-8*(1+.00393*80)
r_sq=rho/70e-6
l_pair_sq=4e-7*pi*.27e-3

def write(name,rows):
    with (D/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])+['qualified'],lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:round(float(v),9) if isinstance(v,(float,np.floating)) else v for k,v in r.items()}|dict(qualified=False))

def loop(s):
    return [pcb.ToMM(s.CPoint(i)) for i in range(s.PointCount())]

def copper(board,net,layer,expected):
    z,=[z for z in board.Zones() if z.GetNetname()=='/'+net and z.GetLayer()==layer]
    assert loop(z.Outline().Outline(0))==expected
    q=z.GetFilledPolysList(layer)
    assert q.OutlineCount()==1 and q.HoleCount(0)==0
    return loop(q.Outline(0))

def solve(poly,positive,pitch):
    # Scan convert KiCad's fractured filled polygons. Solve the hot copper as square
    # sheet resistors. Isolate the final feed by an equipotential cut at y=28.
    x=np.arange(pitch/2,10.,pitch)
    y=np.arange(28+pitch/2,49.,pitch)
    X,Y=np.meshgrid(x,y)
    mask=np.zeros_like(X,dtype=bool)
    for (xa,ya),(xb,yb) in zip(poly,poly[1:]+poly[:1]):
        if ya==yb: continue
        ir=(y>=min(ya,yb))&(y<max(ya,yb))
        index=np.searchsorted(x,xa+(y[ir]-ya)*(xb-xa)/(yb-ya))
        mask[ir]^=np.arange(len(x))[None,:]<index[:,None]
    labels=np.full(mask.shape,-2,dtype=int)
    labels[mask]=0
    assert mask[0].sum()>=8/pitch and not mask[0,x>9].any()
    # One equipotential landing. Merge all nodes in it before the solve.
    pad=(np.maximum(abs(X-4),abs(Y-45.5))<=1.4 if positive
         else (X-4)**2+(Y-35.5)**2<=1.4**2)
    pad &= mask
    assert pad.sum()*pitch**2>=4
    labels[pad]=1
    labels[0,mask[0]]=-1
    free=labels==0
    n=free.sum()+1
    labels[free]=np.arange(2,n+1)
    # Use -1 for the feed cut at y=28 (grounded node of the resistance solve).
    pairs=[]
    for a,b in ((labels[:-1],labels[1:]),(labels[:,:-1],labels[:,1:])):
        ok=(a!=-2)&(b!=-2)&(a!=b)
        pairs.append(np.stack((a[ok],b[ok])))
    a,b=np.concatenate(pairs,axis=1)
    a=np.where(a==-1,n,a-1)
    b=np.where(b==-1,n,b-1)
    one=np.ones(len(a))
    lap=coo_matrix((np.r_[one,one,-one,-one],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(n+1,n+1)).tocsc()[:n,:n]
    rhs=np.zeros(n)
    rhs[0]=1
    u=splu(lap).solve(rhs)
    assert 0<u[0]<10 and np.max(abs(lap@u-rhs))<1e-8
    return u[0]

def mesh():
    board=pcb.LoadBoard(str(D/'Power.kicad_pcb'))
    p=copper(board,'HV_LOCAL',pcb.In2_Cu,reservoir.supply())
    g=copper(board,'PGND',pcb.B_Cu,reservoir.return_path())
    copper(board,'PGND',pcb.In1_Cu,reservoir.quiet_plane())
    stitches={(x,y) for t in board.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetname()=='/PGND'
              for x,y in [pcb.ToMM(t.GetPosition())] if x<7 and y>16}
    assert stitches==set(reservoir.stitches())
    rows=[]
    for pitch in (.25,.125,.1):
        a,b=solve(p,True,pitch),solve(g,False,pitch)
        rows.append(dict(grid_mm=pitch,branch='C502',supply_squares=a,return_squares=b,
                    R_mohm=(a+b)*r_sq*1e3,L_nH_proxy=(a+b)/2*l_pair_sq*1e9))
    write('Mesh',rows)
    assert abs(rows[-1]['R_mohm']/rows[-2]['R_mohm']-1)<.025
    return rows

if __name__=='__main__':
    print(mesh())
