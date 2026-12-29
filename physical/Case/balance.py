"""Small-motion contact screen. N, kg, mm, static equivalent acceleration.

Two uncoupled grillages exchange opposing normal loads through six rigid
payloads. Axial pads are independent linear springs, calibrated at zero
axial gravity. Recovery, creep and pressure must be measured individually.
"""
from dataclasses import replace
from functools import lru_cache
from math import sqrt
from itertools import product
from deflect import *
from bearings import lands


# Trial C.G. in housing coordinates. Height h is the signed lever between
# lateral stops and assumed C.G., which is varied below by sensitivity.
MIDDLE={'Station':(63.,104.,-35.),'LoadBranch':(-384.,130.,42.),
        'LoadOEM':(-198.,135.,43.),'LoadAdapter':(-42.,133.,43.)}
DEBIT={'Station':(5.,8.,6.),'LoadBranch':(3.,7.,6.),
       'LoadOEM':(10.,8.,7.),'LoadAdapter':(6.,9.,6.)}
BODIES=('S01','S02','S03','LoadBranch','LoadOEM','LoadAdapter')


def samples():
    for land in lands():
        for key,c in land.centres():
            unit=key[:3] if land.owner=='Station' else land.owner
            if key.startswith('Skid'):
                for side in (-1.,1.):
                    delta=side*land.width/4.
                    strip=replace(land,x=land.x+delta,width=land.width/2.,press=land.press/2.)
                    yield key+('L' if side<0. else 'R'),unit,strip,c.x+delta,c.y
            else:
                yield key,unit,land,c.x,c.y


def transfer(rows,deck,step):
    """Contact-plane response to positive unit nodal thrust and 1 g.
    Cast each reaction through the same four-point patches as deflect.
    """
    model=Screen(deck,step,.75)
    q=np.zeros((model.size,len(rows)))
    for j,(_,unit,t,x,y) in enumerate(rows):
        if t.upper==deck:
            for node,share in model.weights(x,y,t).items():
                q[node,j]=share
    f=-(DESIGN['Deck'] if deck else 1.30)*GRAVITY*model.tributary
    if deck:
        for x,y in ((128.,49.5),(296.,305.5)):
            ids=[model.nodes[a,b] for a,b in model.nodes if b==y and abs(a-x)<54.]
            f[ids]+=TOTAL*GRAVITY/(2.*len(ids))
    sub=q[model.active]
    response=sub.T@model.solve(np.column_stack((sub,f[model.active])))
    return response[:,:-1],response[:,-1]


def shear(owner,cg):
    # Resolve the yaw moment at one round pin and one longitudinal slot.
    a,b=[t for t in lands() if t.owner==owner and t.pin]
    start=np.array([a.x,a.y])
    unit=(np.array([b.x,b.y])-start)
    length=np.linalg.norm(unit)
    v=np.array([-unit[1],unit[0]])/length
    r=cg-start
    slot=np.outer(v,np.array([-r[1],r[0]])/length)
    datum=np.eye(2)-slot
    return np.array([np.linalg.norm(p,2) for p in (datum,slot)])*DESIGN[owner]*2.*GRAVITY


@lru_cache(None)
def matrices(step):
    rows=list(samples())
    count=len(rows)
    C,f=transfer(rows,True,step)
    C0,f0=transfer(rows,False,step)
    C+=C0
    f+=f0
    assert np.max(abs(C-C.T))<1.e-6
    return rows,count,C,f


def study(step=8.,sole=.425,top=.750):
    rows,count,C,f=matrices(step)
    # Below is positive in the support reaction sense. B maps body
    # translation and two slopes into the respective contact elevations.
    B=np.zeros((count,18))
    bias=np.array([t.press for _,_,t,_,_ in rows])
    sign=np.array([-1. if t.upper else 1. for _,_,t,_,_ in rows])
    for i,(_,unit,t,x,y) in enumerate(rows):
        col=3*BODIES.index(unit)
        B[i,col:col+3]=1.,t.x-MIDDLE[t.owner][0],t.y-MIDDLE[t.owner][1]
    # Preserve all top target thrusts. Redistribute sole contact locally
    # to match the resultant. The long OEM skid needs longitudinal bias.
    normals=sign[:,None]*B
    pick=sign>0.
    q=normals[pick,:]
    bias[pick]-=q@np.linalg.solve(q.T@q,normals.T@bias)
    assert max(abs(normals.T@bias))<1.e-6
    assert min(bias)>0.
    travel=np.where(sign>0.,sole,top)
    compliance=travel/bias
    A=C*np.outer(sign,sign)+np.diag(compliance)
    e=A@bias
    # Axial displacements are unknown. Close all force/moment equations
    # simultaneously with deflection, then screen non-negative pressure.
    M=np.block([[A,normals],[normals.T,np.zeros((18,18))]])
    setup=np.linalg.solve(M,np.r_[e,np.zeros(18)])
    assert max(abs(setup[:count]-bias))<1.e-5
    inv=np.linalg.inv(M)
    force0=np.zeros((count+18,3))
    force0[:count,2]=f*sign
    # Trial common offsets in x, y and h, with the independent deviations
    # below each body. A box support-function sum bounds independent signs.
    deviations=[]
    pinloads={}
    for j,unit in enumerate(BODIES):
        owner='Station' if j<3 else unit
        col=count+3*j
        g=GRAVITY*DESIGN[owner]
        x,y,h=MIDDLE[owner]
        dx,dy,dh=DEBIT[owner]
        force0[col:col+3]=g*np.array([[0.,0.,1.],[h,0.,0.],[0.,h,0.]])
        for px,py,ph in ((dx,0.,0.),(0.,dy,0.),(0.,0.,dh)):
            change=np.zeros_like(force0)
            change[col:col+3]=g*np.array([[0.,0.,0.],[ph,0.,px],[0.,ph,py]])
            deviations.append(inv@change)
        if j>=3:
            pins=np.array([shear(owner,np.array([x+i*dx,y+k*dy]))
                           for i,k in product((-1.,1.),repeat=2)])
            pinloads[owner]=np.max(pins,axis=0)
    nominal=inv@force0
    # Exact bound over the trial box in C.G. coordinates and arbitrary
    # acceleration direction for the linear (closed) solution. Independent
    # X/Y offsets affect only column 3. Other offsets affect columns 1,2.
    dz=np.abs(nominal[:,2])+sum(abs(m[:,2]) for m in deviations)
    planar=np.zeros_like(dz)
    for terms in product((-1.,1.),repeat=len(BODIES)):
        du=sum(signum*d[:,:2] for d,signum in zip(deviations[2::3],terms))
        planar=np.maximum(planar,np.linalg.norm(nominal[:,:2]+du,axis=1))
    envelope=np.hypot(dz,planar)
    # Independent shim or compression error. Worst sign sum per contact.
    trim=np.sum(abs(inv[:count,:count]),axis=1)*.04
    opening(rows,bias,compliance,inv,nominal,deviations)
    assert min(bias-envelope[:count]-trim)>0.
    assert min(bias-2.*envelope[:count]-trim)<0.
    return rows,bias,e,compliance,nominal[:count,:],envelope[:count],trim,pinloads


def opening(rows,bias,D,system,nominal,deviations):
    """Sample loss of lower contact with unilateral (zero tension) supports."""
    n=len(rows)
    rays=np.array([xyz for xyz in product(range(-2,3),repeat=3) if max(map(abs,xyz))==2])
    rays=2.*rays/np.linalg.norm(rays,axis=1)[:,None]
    matrix=system[:n,:n]
    pins=[j for j,(_,_,t,_,_) in enumerate(rows) if t.pin]
    worst=0.
    travel=0.
    pinch=0.
    least=1.e6
    proof=0.
    opens=set()
    cache={}
    for signs in product((-1.,1.),repeat=3):
        # Eight aligned centre-of-mass corners across the bodies for this
        # sensitivity. Independent worst-case boxes remain in the linear run.
        along=nominal+sum(v*signs[j%3] for j,v in enumerate(deviations))
        for trim in (-.04,.04):
            cases=bias[:,None]+along[:n]@rays.T+trim*np.sum(matrix,axis=1)[:,None]
            for q in cases.T:
                p=q.copy()
                extra=np.zeros(n)
                for it in range(15):
                    active=tuple(np.where((p<-1.e-7)|(extra>1.e-7))[0])
                    if not active:
                        break
                    if active not in cache:
                        cache[active]=np.linalg.inv(matrix[np.ix_(active,active)])
                    extra.fill(0.)
                    extra[list(active)]=-cache[active]@q[list(active)]
                    p=q+matrix@extra
                    if np.min(p)>-1.e-7 and np.min(extra)>-1.e-7:
                        break
                assert min(p)>-1.e-6 and min(extra)>-1.e-6
                assert max(abs(p*extra))<1.e-5
                worst=max(worst,max(extra))
                opens.update(rows[j][0] for j in np.where(extra>1.e-7)[0])
                displacement=(p-bias)*D-extra
                travel=max(travel,max(abs(displacement[pins])))
                pinch=max(pinch,max(abs(displacement)))
                least=min(least,min(p[pins]))
                proof=max(proof,max(p[i]/t.proof for i,(_,_,t,_,_) in enumerate(rows)))
    print('Unilateral',len(rays)*16,'cases','opening sites',sorted(opens))
    print('Max gap, pin travel, overall motion, minimum pin force, peak proof ratio',
          *np.round((worst,travel,pinch,least,proof),4))
    assert opens and least>0. and proof<1.
    return worst,travel,pinch,least,proof


def report(folder):
    rows,bias,e,k,r,env,trim,pins=study()
    for owner,out in pins.items():
        print('2g peak pin forces',owner,*np.round(out,2))
    for g in (1.,1.5,2.):
        low=bias-g*env-trim
        high=bias+g*env+trim
        i=np.argmin(low)
        print('Worst',g,'g',rows[i][0],round(low[i],3),'N','gap count',sum(low<=0),
              'max N',round(max(high),3),'max compression',round(max(high*k),3))
    with (folder/'BearingFit.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Ref','Group','CaseX','CaseY','Bias_N','ShimPlusRecovery_mm','TrialRate_Npermm',
                    'DeltaX_Nperg','DeltaY_Nperg','DeltaZ_Nperg','Bound_Nperg','Trim_N','Floor_2g_N','Peak_2g_N'])
        for i,(tag,unit,t,x,y) in enumerate(rows):
            w.writerow([tag,unit,*[round(float(a),5) for a in
                 (x,y,bias[i],e[i],1./k[i],*r[i],env[i],trim[i],bias[i]-2*env[i]-trim[i],bias[i]+2*env[i]+trim[i])]])


if __name__=='__main__':
    if '--write' in sys.argv:
        report(HERE)
    else:
        with TemporaryDirectory() as d:
            report(Path(d))
            assert (Path(d)/'BearingFit.csv').read_bytes()==(HERE/'BearingFit.csv').read_bytes()
