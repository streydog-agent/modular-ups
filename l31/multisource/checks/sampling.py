"""First order alias study, 1 kHz samples of the HF ladder. No hardware control."""
import sys
from pathlib import Path
import numpy as np
from roster import save
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phases'))
from phases import points,setup,OFFSETS,schedules
pi=np.pi

def v_to_bus(p,aperture):
    # A sensor error enters the voltage channel only. For the flat load,
    # physical source/load slopes cancel. Approximate baseband filter phase.
    f=np.fft.fftfreq(1000,.001)
    f[0]=1e-7
    z=np.exp(2j*pi*f*.001)
    T=.001
    alpha=np.exp(-2*pi*3000*T)
    beta=(1-alpha)/(2*pi*3000)
    P0=(1-alpha)/(z-alpha)
    C,r,cn=(.12,.002438,.136) if p.case=='C' else (.032,.008127,.0408)
    P=((T-beta+beta*P0)/(C*(z-1))+r*P0)/z
    G=(p.info['AC_W']/.8+100)/48**2
    gi=(p.info['AC_W']/.8)/48**2
    kp=2*pi*12*cn
    K=kp*(1+T*2*pi*2.4/(z-1))
    w=pi*T*20
    F=w*(z+1)/((1+w)*z-(1-w))
    c=np.cos(2*pi*120*T)
    R=.94
    notch=(1-2*R*c+R**2)/(2-2*c)*(z*z-2*c*z+1)/(z*z-2*R*c*z+R**2)
    H=(1+1j*f/5000)**-2 if aperture else 1.
    Y=-P*notch*(K-G)/(1+P*notch*((K-G)*H+gi*F))
    Y[0]=-1.
    return Y

def solve(p,N=1024):
    rows=[]
    for mode,off in [('detuned',OFFSETS),('near',np.array([11,-13,7,17,-19,23,-29,31,-37,41,-43,47,-53,59])),
                     ('locked',np.zeros(14,int)),('locked_drift',np.full(14,10))]:
        freq=100000+off[p.ids-1]
        h,q,dc,*_=setup(p,freq,68e-6,48.,2 if p.case=='C' else 1,N)
        b=h['branch']
        low=np.fft.irfft(np.concatenate([np.zeros_like(b[:1]),b]),n=2*N+2,axis=0)*(2*N+2)
        assert min(dc+low.min(axis=0).sum(axis=1))>0
        for assignment in (['slots','stride'] if mode.startswith('locked') else ['slots']):
            delay=dict(schedules(p,q,100000))[assignment]
            k=np.arange(1,N+1)[:,None]
            freq_hz=k*freq
            V=h['bus'][:,0,:]*np.exp(-2j*pi*k*delay)
            for filt in (False,True):
                filtered=V/(1+1j*freq_hz/5000)**2 if filt else V
                spec=np.zeros(1000,dtype=complex)
                np.add.at(spec,freq_hz%1000,filtered)
                spec+=np.conj(spec[(-np.arange(1000))%1000])
                samp=np.fft.ifft(spec).real*1e6
                out=spec*v_to_bus(p,filt)
                true=np.fft.ifft(out).real*1e6
                if mode=='locked':assert np.ptp(samp)<1e-8
                rows.append(dict(case=p.case,lost=p.lost,state=p.state,clocks=mode,initial_phase=assignment,
                     harmonics=N,analog='two_5kHz_poles' if filt else 'point',
                     error_dc_mV=samp.mean(),error_mVpp=np.ptp(samp),induced_mVpp=np.ptp(true),
                     peak_abs_induced_mV=max(abs(true)),induced_dc_mV=true.mean(),
                     sensor_bound_mV=2e3*np.sum(abs(filtered.sum(axis=1)) if mode.startswith('locked') else abs(filtered))))
    return rows
if __name__=='__main__':
    data=[]
    for lab in 'ABC':
        p=next(points(lab))
        for N in (1024,2048):data.extend(solve(p,N))
    save('Sampling',data)
