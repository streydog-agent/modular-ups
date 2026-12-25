"""Estimate two-can sharing from saved KiCad In2/B fills. No operating authorization."""
import csv
from itertools import product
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
    # sheet resistors. Isolate the common feed by an equipotential cut at y=28.
    x=np.arange(pitch/2,23.,pitch)
    y=np.arange(28+pitch/2,53.,pitch)
    X,Y=np.meshgrid(x,y)
    mask=np.zeros_like(X,dtype=bool)
    for (xa,ya),(xb,yb) in zip(poly,poly[1:]+poly[:1]):
        if ya==yb: continue
        ir=(y>=min(ya,yb))&(y<max(ya,yb))
        index=np.searchsorted(x,xa+(y[ir]-ya)*(xb-xa)/(yb-ya))
        mask[ir]^=np.arange(len(x))[None,:]<index[:,None]
    labels=np.full(mask.shape,-2,dtype=int)
    labels[mask]=0
    assert mask[0].sum()>=4/pitch and not mask[0,x>6].any()
    for i,y0 in enumerate((30.5,45.5)):
        pad=(np.maximum(abs(X-19),abs(Y-y0))<=1.25 if positive
             else (X-19)**2+(Y-y0-5)**2<=1.25**2)
        pad &= mask
        assert pad.sum()*pitch**2>=4
        labels[pad]=i+1
    labels[0,mask[0]]=-1
    free=labels==0
    n=free.sum()+2
    labels[free]=np.arange(3,n+1)
    # Merge each equipotential landing to one unknown. -1 maps to grounded last node.
    pairs=[]
    for a,b in ((labels[:-1],labels[1:]),(labels[:,:-1],labels[:,1:])):
        ok=(a!=-2)&(b!=-2)&(a!=b)
        pairs.append(np.stack((a[ok],b[ok])))
    a,b=np.concatenate(pairs,axis=1)
    a=np.where(a==-1,n,a-1)
    b=np.where(b==-1,n,b-1)
    one=np.ones(len(a))
    lap=coo_matrix((np.r_[one,one,-one,-one],(np.r_[a,b,a,b],np.r_[a,b,b,a])),shape=(n+1,n+1)).tocsc()[:n,:n]
    rhs=np.zeros((n,2))
    rhs[:2]=np.eye(2)
    z=splu(lap).solve(rhs)[:2]
    assert abs(z[1,0]-z[0,1])<1e-8
    return np.array([z[0,0]-z[0,1],z[1,1]-z[0,1],z[0,1]])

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
        for j,name in enumerate(('C502','C503','common_from_y28')):
            rows.append(dict(grid_mm=pitch,branch=name,supply_squares=a[j],return_squares=b[j],
                        R_mohm=(a[j]+b[j])*r_sq*1e3,L_nH_proxy=(a[j]+b[j])/2*l_pair_sq*1e9))
    write('Mesh',rows)
    return rows

def ratios(a,b,f,esr,skew):
    s=2j*pi*f
    za=esr*(1-skew)+1/(s*470e-6)+s*1e-8+a['R_mohm']*.001+s*a['L_nH_proxy']*1e-9
    zb=esr*(1+skew)+1/(s*470e-6)+s*1e-8+b['R_mohm']*.001+s*b['L_nH_proxy']*1e-9
    return abs(zb/(za+zb)),abs(za/(za+zb))

def comparison(m):
    rows=[]
    cases={'matched':0.,'lower_near':.10,'lower_far':-.10}
    for a,b in zip(m[::3],m[1::3]):
        for f,esr,skew in product((120,90000,100000,1000000),(.02,.033,.095),cases):
            i,j=ratios(a,b,f,esr,cases[skew])
            rows.append(dict(grid_mm=a['grid_mm'],hz=f,can_esr_mohm=esr*1000,esr_corner=skew,
                     diff_loop_mohm=b['R_mohm']-a['R_mohm'],diff_loop_nH=b['L_nH_proxy']-a['L_nH_proxy'],
                     C502_ratio=i,C503_ratio=j,meets_52=bool(max(i,j)<=.52)))
    write('sharing',rows)
    return {c:{'max_ratio':round(float(max(max(r['C502_ratio'],r['C503_ratio']) for r in rows if r['esr_corner']==c)),8),
               'above_52_percent':sum(not r['meets_52'] for r in rows if r['esr_corner']==c)}
            for c in cases}

def pairing(m):
    # m_X = |X1-X2|/(X1+X2). Sweep all signs independently. Common L scaling
    # brackets the parallel-plate estimate, local arm error is independent.
    f=np.unique(np.r_[np.geomspace(120,1e6,1025),67500,90000,100000,110000])
    w=2*pi*f
    screens={
        'ideal_pair':(0.,0.,0.,0.,0.),
        'screened':(.02,.01,.01,.10e-3,.10e-9),
        'opposite_ESR':(.10,.01,.01,.10e-3,.10e-9),
        'unsorted':(.10,.20,.20,.10e-3,.10e-9)
    }
    rows=[]
    for name,esr,cap,lead in product(screens,(.02,.033,.095),(376e-6,470e-6,564e-6),(8e-9,10e-9,12e-9)):
        me,mc,ml,mr,mh=screens[name]
        worst=0.
        bound=1.
        n=0
        for a,b in zip(m[::3],m[1::3]):
            for k,dc,dl,dr,dh in product((.5,1.,2.),*([x,-x] if x else [0.] for x in (mc,ml,mr,mh))):
                n+=1
                ra=esr+a['R_mohm']*.001+dr
                rb=esr+b['R_mohm']*.001-dr
                xa=w*(lead*(1+dl)+k*a['L_nH_proxy']*1e-9+dh)-1/(w*cap*(1+dc))
                xb=w*(lead*(1-dl)+k*b['L_nH_proxy']*1e-9-dh)-1/(w*cap*(1-dc))
                # Opposite ±m_ESR preserves total impedance. A given can's maximum
                # occurs with the other branch's ESR high. Solve the 52% bound.
                denom=(ra+rb)**2+(xa+xb)**2
                for r,x,can in ((ra,xa,'C503'),(rb,xb,'C502')):
                    ratio_sq=((r+me*esr)**2+x*x)/denom
                    j=np.argmax(ratio_sq)
                    if ratio_sq[j]>worst:
                        worst=ratio_sq[j]
                        freq=float(f[j])
                        worst_can=can
                    if name=='screened':
                        b2=np.min(.52**2*denom-x*x)
                        bound=min(bound,(np.sqrt(max(0.,b2))-r)/esr)
        rows.append(dict(screen=name,mean_ESR_mohm=esr*1000,mean_C_uF=cap*1e6,mean_ESL_nH=lead*1e9,
                         m_ESR=me,m_C=mc,m_ESL=ml,arm_error_mohm=mr*1e3,arm_error_nH=mh*1e9,
                         spatial_cases=n,frequencies=len(f),peak_hz=freq,peak_can=worst_can,
                         max_ratio=np.sqrt(worst),meets_52=bool(worst<=.52**2),
                         allowable_m_ESR=bound if name=='screened' else ''))
    write('Pairing',rows)
    return {k:round(float(max(r['max_ratio'] for r in rows if r['screen']==k)),8) for k in screens}|{
            'allowable_m_ESR':round(float(min(r['allowable_m_ESR'] for r in rows if r['screen']=='screened')),8)}

def sharing():
    m=mesh()
    result=comparison(m)
    result['pairing']=pairing(m)
    assert not result['matched']['above_52_percent']
    assert result['pairing']['screened']<=.52
    return result

if __name__=='__main__':
    print(sharing())
