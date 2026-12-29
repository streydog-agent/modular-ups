"""LD-70 dry strip and grillage calculation. Loads N, lengths mm.

Screen two local floor patches on the uninterrupted horizontal leg. Ideal
supports do not imply an accepted weld, pressure field or working load.
"""
from pathlib import Path
import csv,io,sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

HERE=Path(__file__).resolve().parent
YOUNG=193000.
SHEAR=YOUNG/(2*1.30)
# X at centre of web, Y extents. Sole tangent at X -63.90.
POSTS=((-89.30,126.,142.),(-70.50,127.,141.),(-70.50,163.,174.20))
PADS=((-79.50,125.),(-79.50,171.))


def grid(vals,pitch):
    a=sorted(set(vals))
    return np.array([a[0]]+[round(x,5) for v,w in zip(a,a[1:])
                              for x in np.linspace(v,w,1+int(np.ceil((w-v)/pitch)))[1:]])


def stiffness(s,t,fixed):
    """Euler-Bernoulli strips, transverse twist split across both directions."""
    xs=grid([-92.50,-63.90,-89.,-70.]+[p[0] for p in POSTS],s)
    ys=grid([61.,185.,115.5,134.5,161.5,180.5]+[q for p in POSTS for q in p[1:]],s)
    n=len(xs)*len(ys)*3
    free=np.ones(n,dtype=bool)
    a,b=np.meshgrid(xs,ys)
    ix=np.arange(0,n,3).reshape(a.shape)
    for x,y,k in zip(a.flatten(),b.flatten(),ix.flatten()):
        if x==xs[-1] or any(x==p and y0<=y<=y1 for p,y0,y1 in POSTS):
            free[k:k+(3 if fixed else 1)]=False
    row,col,data=[],[],[]

    def add(dof,matrix):
        u=len(dof)
        row.extend(dof[i//u] for i in range(u*u))
        col.extend(dof[i%u] for i in range(u*u))
        data.extend(matrix.ravel())

    for r,(coord,across,points) in enumerate(((xs,ys,ix),(ys,xs,ix.T))):
        for j,k in enumerate(points):
            width=.5*(across[min(j+1,len(across)-1)]-across[max(j-1,0)])
            inertia=width*t**3/12
            for p,q,h in zip(k,k[1:],np.diff(coord)):
                matrix=np.array([[12.,6*h,-12.,6*h],[6*h,4*h*h,-6*h,2*h*h],
                                 [-12.,-6*h,12.,-6*h],[6*h,2*h*h,-6*h,4*h*h]])
                add([p,p+1+r,q,q+1+r],YOUNG*inertia*matrix/h**3)
                add([p+2-r,q+2-r],2*SHEAR*inertia*np.array([[1.,-1.],[-1.,1.]])/h)
    K=coo_matrix((data,(row,col)),shape=(n,n)).tocsc()
    factor=splu(K[free,:][:,free])
    F=np.zeros((n,2))
    for i,(x,y) in enumerate(PADS):
        for j,l in enumerate(np.diff(ys)):
            if abs(ys[j]+l/2-y)>9.5:continue
            for k,w in enumerate(np.diff(xs)):
                if abs(xs[k]+w/2-x)>9.5:continue
                F[ix[j:j+2,k:k+2].flatten(),i]+=w*l/(4*19**2)
    assert np.max(np.abs(F.sum(axis=0)-1.))<1e-8
    Z=np.zeros_like(F)
    Z[free,:]=factor.solve(F[free,:])
    assert np.max(np.abs((K@Z-F)[free,:]))<1e-6
    return F,Z


def evaluate():
    with (HERE.parent/'Case'/'BearingFit.csv').open(newline='') as fp:
        base={r['Ref']:r for r in csv.DictReader(fp)}
    labels=['Base1','Base2']
    bounds=np.array([float(base[k]['Peak_2g_N']) for k in labels])
    for k in labels:
        assert float(base[k]['Bias_N'])==18.
    for fix in (True,False):
        for step,thick in ((2.,.80),(1.,.80),(1.,.78)):
            F,Z=stiffness(step,thick,fix)
            rule='Fixed' if fix else 'Vertical only'
            for i,k in enumerate(labels):
                # Separate trial loads. Both 2g maxima together are a
                # sensitivity, independent extrema need not coincide.
                for case,load in [('2g',bounds),('Preliminary',np.eye(2)[i]*35.),
                                  ('Bench',np.eye(2)[i]*100.)]:
                    u=(Z*load).sum(axis=1)
                    mean=np.dot(F[:,i],u)
                    peak=max(abs(u[F[:,i]>0]))
                    reach=[11.5,18.5][i]
                    pressure=load[i]/361.
                    stress=3*pressure*(reach/thick)**2
                    disp=pressure*reach**4/(8*YOUNG*(thick**3/12))
                    state='HOLD above 205 MPa' if stress>205. else 'HOLD'
                    yield [k,rule,step,thick,case,load[i],reach,round(stress,2),
                           round(disp,5),round(mean,5),round(peak,5),state]


if __name__=='__main__':
    f=io.StringIO()
    out=csv.writer(f,lineterminator='\n')
    out.writerow('Sole Support Pitch_mm Thickness_mm Scenario Applied_N StripL_mm Strip_MPa StripTip_mm MeanGrillage_mm PeakGrillage_mm State'.split())
    out.writerows(evaluate())
    p=HERE/'Sole.csv'
    if '--write' in sys.argv:p.write_text(f.getvalue())
    assert p.read_text()==f.getvalue()
    print(f.getvalue())
