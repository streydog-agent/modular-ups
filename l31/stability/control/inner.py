"""LM5170-Q1 CCM inner-loop sensitivity. Run from anywhere. Inputs in SI unless marked."""
import itertools, csv
from pathlib import Path
import numpy as np
from scipy.optimize import brentq

OUT=Path(__file__).resolve().parent
networks=[('seed30',890,3.06,30.6),('seed3',890,3.06,3.3),('slower3',534,5.10,3.3)]

def gain(f, network, L=68., R=25., scale=1., fs=100., delay=.5, pole=0.):
    # Parameters in uH, mOhm, relative gain, kHz, switching cycles and kHz.
    _,Rc,Cc,Ch=network
    s=2j*np.pi*f
    z=1/(1/(Rc+1/(s*Cc*1e-6))+s*Ch*1e-9)
    g=50*.005*.001*scale*z/((1/9.6)*(R*.001+s*L*1e-6))
    # Optional lumped attenuation through CS filter. Comparator and IC bandwidths typical.
    g/= (1+s/(2*np.pi*10e6))*(1+s/(2*np.pi*4e6))
    if pole: g/=1+s/(2*np.pi*pole*1e3)
    return g*np.exp(-s*(delay/(fs*1000)+50e-9))

def calc(network,L,R,scale,fs,delay,pole):
    H=lambda f:gain(f,network,L,R,scale,fs,delay,pole)
    fc=brentq(lambda f:abs(H(f))-1,1,fs*500)
    pm=180+np.angle(H(fc),deg=True)
    if pm>180:pm-=360
    # Find first -180 crossing before fs/2. No extrapolation of GM above fs/2.
    f=np.geomspace(1,fs*500,500)
    ph=np.unwrap(np.angle(H(f)))
    ix=np.where(ph<=-np.pi)[0]
    f180=gm=None
    if ix.size:
        i=ix[0]
        f180=brentq(lambda x: H(x).imag,f[i-1],f[i])
        assert H(f180).real<0
        gm=-20*np.log10(abs(H(f180)))
    return [*network,L,R,scale,fs,delay,pole,fc,pm,f180,gm]
def main():
    with (OUT/'Inner.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('id R528_ohm C516_uF C517_nF L_uH R_mohm gain_multiplier fSW_kHz extra_delay_cycles CS_pole_kHz_or_0 fc_Hz PM_deg f180_Hz GM_dB'.split())
        for network in networks:
            for args in itertools.product([68,54.4,81.6],[25,15,60],[1,.8,1.2],[100,90,110],[.5,1.,0.],[0,20]):
                w.writerow(calc(network,*args))
if __name__=='__main__':main()
