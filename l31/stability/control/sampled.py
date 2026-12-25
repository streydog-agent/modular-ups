"""Sampled-data controller check with constant power on both sides. No hardware IO."""
import numpy as np
import csv,itertools
from pathlib import Path
from scipy.optimize import brentq
out=Path(__file__).resolve().parent
pi=np.pi
T=1e-3
# name, AC W, conservative delivery cap (W), bank type
cases=[('1H',0,187.968,0), ('3H',300,563.904,0),('4Hstress',450,751.872,0),
       ('3Hpod',300,563.904,1),('12H2L',1500,2443.584,1),('16H',1500,2291.77344,1),
       ('reserveOnly',1500,2194.45,1)]
banks=[(.032,.0408,.050),(.120,.136,.160)]
esrs=[.20/(2*pi*120*.0068*.8*n) for n in [6,20]]
def gains(idx):
    kp=2*pi*12*banks[idx][1]
    return kp,kp*2*pi*2.4
def filt(ff):
    w=pi*T*ff
    return ((1-w)/(1+w),w/(1+w)) if ff else (0.,0.)
def study(case,C,bank,d,ff,fi,scale,V,notch=False):
    name,pac,cap,idx=case
    r=esrs[idx]
    kp,ki=gains(bank)
    G=(pac/.8+100)/V**2
    a=np.exp(-2*pi*fi*T)
    beta=(1-a)/(2*pi*fi)
    h,b=filt(ff)
    rad=.94
    c=np.cos(2*pi*120*T)
    k=(1-2*rad*c+rad**2)/(2-2*c)
    def step(x):
        vc,i,j,f,*q=x # cap voltage, current equivalent dP/V, integrator, LPF state, pipeline
        v=vc+r*i
        tail=[]
        if notch:
            v0=v
            v=k*v0+q[0]
            tail=[-2*c*k*v0+2*rad*c*v+q[1],k*v0-rad**2*v]
            q=q[2:]
        y=b*v+f
        cmd=scale*((G-kp)*v+j-G*y)
        pipe=q+[cmd]
        u=pipe.pop(0)
        return np.array([vc+(beta*i+(T-beta)*u)/C,a*i+(1-a)*u,j-ki*T*v,h*y+b*v,*tail,*pipe])
    A=np.stack([step(v) for v in np.eye(4+d+2*notch)],axis=1)
    eig=np.linalg.eigvals(A)
    def loop(f):
        z=np.exp(2j*pi*f*T)
        U=(1-a)/(z-a)
        P=(T-beta+beta*U)/(C*(z-1))+r*U
        K=kp+ki*T/(z-1)-G*(1-b*(z+1)/(z-h))
        N=k*(z*z-2*c*z+1)/(z*z-2*rad*c*z+rad**2) if notch else 1.
        return scale*K*z**(-d)*P*N
    f=np.geomspace(.01,499.999,2400)
    H=loop(f)

    assert (np.diff(np.sign(abs(H)-1))!=0).sum()==1
    fc=brentq(lambda f:abs(loop(f))-1,.01,499.999)
    pm=180+np.angle(loop(fc),deg=True)
    if pm>180: pm-=360
    # Check all negative-real-axis crossings, excluding the zero at the notch.
    gm_candidates=[]
    for i in np.where(np.diff(np.sign(H.imag)))[0]:
        f180=brentq(lambda f:loop(f).imag,f[i],f[i+1])
        if loop(f180).real<-1e-8:
            gm_candidates.append(-20*np.log10(abs(loop(f180))))
    if abs(loop(500).imag)<1e-8 and loop(500).real<0:
        gm_candidates.append(-20*np.log10(abs(loop(500))))
    gm=min(gm_candidates,default=None)
    return [name,pac,C*1000,V,'large' if bank else 'small',idx==bank,d,ff,fi,scale,kp,ki,fc,pm,gm,max(abs(eig)),min(abs(1+H))]
def run(notch):
    with (out/('Notched.csv' if notch else 'Sampled.csv')).open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('roster AC_W mF V gain_family matched delay_ms ff_Hz inner_Hz scale Kp_A_per_V Ki_A_per_Vs fc_Hz PM_deg GM_dB max_pole_modulus min_return_difference'.split())
        for case in cases:
            idx=case[-1]
            for args in itertools.product(banks[idx],[idx,1-idx],[0,1,2],[0,20],[3000,5000],[1,.8,1.2],[47.52,48,48.48]):
                if notch and (args[1]!=idx or args[3]!=20):continue
                w.writerow(study(case,*args,notch=notch))
if __name__=='__main__':
    run(False)
    run(True)
