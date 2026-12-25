"""C stress snapshots with a unilateral ideal D504. Periodic harmonic balance."""
import sys
from pathlib import Path
import numpy as np
from roster import save
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phases'))
from phases import points,setup,RH,RS

def fft(x):
    return np.fft.rfft(x,axis=0)/len(x)
def wave(x):
    return np.fft.irfft(x,axis=0)*2*(len(x)-1)

def correct(i0,g):
    # u is reverse voltage relative to the constant diode drop.
    # g is the circular Green's function for applied u.
    active=i0<0
    for it in range(120):
        t,j=np.nonzero(active)
        if len(t)==0:return i0.copy(),np.zeros_like(i0),0
        G=g[t[:,None]-t[None,:],j[:,None],j[None,:]]
        w=np.linalg.solve(G,-i0[t,j])
        u=np.zeros_like(i0);u[t,j]=w
        i=i0+np.fft.irfft(np.einsum('fij,fj->fi',np.fft.rfft(g,axis=0),np.fft.rfft(u,axis=0)),axis=0)
        new=(active & (u>0)) | (~active & (i< -1e-10))
        if np.array_equal(active,new):
            assert np.min(i)>-1e-8 and np.min(u)>=0 and np.max(abs(i*u))<1e-8
            return i,u,it+1
        active=new
    raise ArithmeticError('contact iteration failed')

def compute(p,N=1024,store=False):
    fs=90000.
    L=54.4e-6
    v=48.
    n=len(p.ids)
    h,q,dc,tee,di,pk=setup(p,fs,L,v,1,N//2-1)
    br=np.fft.irfft(np.concatenate([np.zeros_like(h['branch'][:1]),h['branch']]),n=N,axis=0)*N
    victim=np.argmin(dc+br.min(axis=0).sum(axis=1))
    delay=-br[:,victim,:].argmin(axis=0)/N
    k=np.arange(1,N//2+1)[:,None]
    z=np.exp(-2j*np.pi*k/N)
    s=(1.5-2*z+.5*z*z)*fs*N
    zz=1/(1/(.020+s*1e-8+1/(s*470e-6))+1/(.003+s*1e-9+1/(s*4.7e-6)))
    zcan=.012+s*15e-9+1/(s*.006)
    zbus=1/(6/zcan+1/(zcan/14+.002+s*100e-9))+s*2e-9
    eye=np.eye(n)
    Z=(RH+s*20e-9+zbus)[:,:,None]+(RS+s*20e-9)[:,:,None]*np.minimum.outer(p.ids,p.ids)+(zz+.020+s*100e-9)[:,:,None]*eye
    Y=np.linalg.inv(Z)
    g=np.fft.irfft(np.concatenate([np.zeros_like(Y[:1]),Y]),axis=0)
    a=2j*np.pi*k
    e=np.exp(-a*q)
    ip=((pk-(pk-di)*e)/a-di/q*(1-e)/a**2)*np.sinc(k*fs*50e-9)**2
    rows=[]; trace=[]
    for name,delays in [('blocking',delay),('slots',(p.ids-1)/14-q)]:
        isig=np.einsum('kij,kj->ki',Y,zz*ip*np.exp(-a*delays))
        i0=wave(np.vstack([dc,isig]))
        i,u,it=correct(i0,g)
        assert np.allclose(i.mean(axis=0),dc)
        def bus(i):
            return 1000*wave(np.r_[0,fft(i.sum(axis=1))[1:]*zbus[:,0]])
        v1,v2=bus(i0),bus(i)
        rows.append(dict(loss=p.lost,state=p.state,phase=name,samples=N,victim=p.ids[victim],
                    min_linear_A=i0.min(),min_corrected_A=i.min(),max_corrected_A=i.max(),
                    blocking_pct=100*(u>1e-8).mean(axis=0).max(),peak_extra_reverse_V=u.max(),
                    bus_linear_mVpp=np.ptp(v1),bus_corrected_mVpp=np.ptp(v2),
                    head_corrected_Arms=i.sum(axis=1).std(),iterations=it))
        if store and name=='blocking':
            trace=[dict(us=t/fs/N*1e6,unrestricted_A=i0[t,victim],ideal_diode_A=i[t,victim],
                        additional_reverse_V=u[t,victim],bus_mV=v2[t]) for t in range(N)]
    if trace:save('Blocking_trace',trace)
    return rows
if __name__=='__main__':
    pts=[p for p in points('C') if p.lost in (0,1,12,13,14)]
    rows=[]
    for p in pts:
        for N in (1024,2048):
            rows+=compute(p,N,p.lost==0 and N==2048)
    save('Blocking',rows)
