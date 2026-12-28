"""Lift the two-leg Jacobian through the actual sample ages and held updates."""
from ctypes import POINTER,c_double
import numpy as np
from scipy.linalg import schur
from model import TRIAL, AGED, B7, FRESH, FOUR, HOT, BUILT, LARGE, RESCALE, replace

def discrete(engine,c,eps=1.e-5):
    size=9+13*c.n
    mat=np.zeros((size,size+c.n))
    op=np.zeros(5)
    ptr=POINTER(c_double)
    f=engine.lib.linear
    f.argtypes=[ptr,ptr,ptr,c_double]
    f.restype=c_double
    residual=f(c.config(),mat.ctypes.data_as(ptr),op.ctypes.data_as(ptr),eps)
    assert residual<2.e-6 and np.isfinite(mat).all(), (c,residual,op)
    return mat[:,:size],mat[:,size:],op

def lifted(a,b,c):
    # Zero-order hold. A rising actor is allocated in the time-domain replay.
    # Here retain every individual duty column for a second periodic check.
    n=len(a)
    m=np.eye(n+c.n)
    m[:n]=np.column_stack((a,b))
    k=c.epoch//10
    full=np.linalg.matrix_power(m,k)[:n]
    def aperture(us,j):
        tick=(c.epoch-us)/10
        assert 0.<=tick<=k
        prev=int(tick)
        past=np.linalg.matrix_power(m,prev)[j]
        return past+(tick-prev)*(past@m-past)
    sense=np.vstack((aperture(c.sample,3),aperture(c.sample-25.,5)))
    return full,sense

def controller(c,v,load):
    # Feedback matrix from bank V and LOAD A to energy and load feedforward.
    a=np.pi*120*c.epoch*1.e-6
    w=.5*np.cos(a)/(np.cos(a)-np.cos(3*a))
    kernel=np.array([w,.5-w,.5-w,w])
    power=np.array([load,v])
    track=-c.spare/500 if 12.<load*v<512. else 0.
    energy=.0408*v*(track*power-[1.,0.])
    return kernel,power,energy

def eigen(full,sense,c,params,extra=0):
    # For equal unsaturated commands use a single simultaneous small-signal
    # perturbation. Separately rotate one updating slot and hold the others.
    n=len(full)
    dim=n+c.n+8+1+extra
    f,power,energy=params
    ident=np.eye(dim)
    plant,cmd=ident[:n],ident[n:n+c.n]
    istate=ident[n+c.n+8]
    history=ident[n+c.n:n+c.n+8]
    b=sum(w*history[2*i:2*i+2] for i,w in enumerate(f))
    e=energy@b
    u=(power@b+c.kp*e+istate)/.35
    if extra:
        u,future=ident[-1],np.vstack((u,ident[-extra:-1]))
    else:
        future=np.zeros((0,dim))
    def update(actor):
        q=cmd.copy()
        if actor is None:
            q[:]=u/c.n
        else:
            q[actor]=u/c.n
        aug=np.vstack((plant,q))
        return np.vstack((full@aug,q,sense@aug,history[:-2],
                          istate+e*c.ki*c.epoch*1.e-6,future))
    rotate=np.eye(dim)
    for site in range(c.n):
        rotate=update(site)@rotate
    rho=lambda a:max(abs(np.linalg.eigvals(a)))
    return rho(update(None)), rho(rotate)**(1/c.n)

def loop(engine,c,extra=0,eps=1.e-5):
    a,b,op=discrete(engine,c,eps)
    ticks,v,pin,current,residual=op
    full,sense=lifted(a,b,c)
    n=len(full)
    phi=full[:,:n]
    gamma=full[:,n:].mean(axis=1)
    weights,power,energy=controller(c,v,current)
    rho,periodic=eigen(full,sense,c,(weights,power,energy),extra)
    dt=c.epoch*1.e-6
    f=np.geomspace(.03,.5/dt,1300)
    z=np.exp(2j*np.pi*f*dt)
    # Complex unitary Schur reduction avoids an ill-conditioned modal inverse.
    # Solve the upper triangular resolvent for the complete frequency grid.
    t,u=schur(phi,output='complex')
    b=u.conj().T@gamma
    x=np.empty((n,len(z)),complex)
    for j in reversed(range(n)):
        x[j]=(b[j]+t[j,j+1:]@x[j+1:])/(z-t[j,j])
    state=u@x
    assert np.max(abs(state*z-phi@state-gamma[:,None]))<1.e-7
    obs=((sense[:,:n]@state+sense[:,n:].mean(axis=1,keepdims=True))/z).T
    h=np.polynomial.polynomial.polyval(1/z,weights)
    transfer=-h*(obs@power+(c.kp+c.ki*dt/(z-1))*(obs@energy))/.35/z**extra
    mag=20*np.log10(abs(transfer)+1.e-30)
    phase=np.unwrap(np.angle(transfer))*180/np.pi
    phase-=360*np.rint((phase[0]+180)/360)
    def interpolate(x,y):
        idx=np.where((x[:-1]>=0)&(x[1:]<0))[0]
        vals=[]
        for i in idx:
            r=x[i]/(x[i]-x[i+1])
            vals.append((f[i]*(f[i+1]/f[i])**r,y[i]+r*(y[i+1]-y[i])))
        return vals
    crosses=interpolate(mag,phase+180)
    pms=[(ff,(pm+180)%360-180) for ff,pm in crosses]
    gains=[]
    for i,ff in enumerate(f[:-1]):
        a0,a1=transfer[i:i+2]
        if np.sign(a0.imag)!=np.sign(a1.imag):
            r=a0.imag/(a0.imag-a1.imag)
            x=a0.real+r*(a1.real-a0.real)
            if x<0.:
                gains.append((ff*(f[i+1]/ff)**r,-20*np.log10(-x)))
    fc,pm=min(pms,key=lambda p:p[1])
    fg,gm=min(gains,key=lambda p:abs(p[1]))
    peak=1/min(abs(1+transfer))
    return dict(ticks=ticks,v=v,pin=pin,hold=extra,fc=fc,pm=pm,fg=fg,gm=gm,
                rho=rho,rotating=periodic,Ms=peak,residual_n=residual*1e9), (f,mag,phase)

def cases():
    yield 'trial',TRIAL,0
    yield 'trial lower',replace(TRIAL,battery=25.9,gain=.99,resistance=0.),0
    yield 'trial upper',replace(TRIAL,battery=26.8,gain=1.01,resistance=0.),0
    yield 'trial no input storage',replace(TRIAL,cf=0.),0
    yield 'trial upper C',replace(TRIAL,cap=86400.,rb=.0108),0
    yield 'trial early',replace(TRIAL,gm=1.2,cc=.8,tau=864.5,sample=1424.853),0
    yield 'trial slow',replace(TRIAL,gm=.8,cc=1.2,tau=955.5,lag=1.25),0
    yield 'trial held',TRIAL,1
    yield 'trial B7',BUILT,0
    yield 'trial aggressive',replace(TRIAL,kp=350.,ki=2300.),0
    yield 'mixed nominal',FRESH,0
    yield 'mixed endurance',AGED,0
    yield 'minimum delivery',HOT,0
    yield 'command high',replace(AGED,gain=1.06474,gm=1.2,cc=.8,tau=171.,sample=1424.85),0
    yield 'slow and long',replace(B7,tau=230.,gm=.8,cc=1.2,lag=1.25),0
    yield 'largest bank',LARGE,0
    yield '1 mOhm revised',replace(FRESH,**RESCALE),0
    yield '1 mOhm unchanged COMP',replace(FRESH,**dict(RESCALE,scale=1.)),0
    yield 'half load',replace(FRESH,demand=225.),0
    yield 'filtered input',replace(FRESH,lc=5.,cf=10000.),0
    yield 'unstable gain',replace(AGED,kp=360.,ki=2300.),0
    yield 'held age challenge',AGED,20
    yield 'four tap trial',FOUR,0
