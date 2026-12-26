"""Lossless controlled commutation plus lossy output branches, no D504 load."""
from spectrum import D, T,level,save,np
from scipy.integrate import solve_ivp
from math import sqrt
CASES={
 'R1':(557.6,.0294,.020,50.175),
 'full':(768,.00575,.004,T),
 'open':(672,.002+.030/7,.003+.008/7,T),
 'long':(672,.002+.030/7,.012+.008/7,T),
 'aged':(470.4,.004+.060/7,.006+.012/7,T)}
def transient(case,rise,cer,cut,dump,peak=27):
    cb,rb,lb,t=CASES[case]
    cc,rc,lc={2.35:(2.35,.006,.002),4.7:(4.7,.003,.001),9.4:(9.4,.002,.0005)}[cer]
    L=81.6;ld=.15
    # us, uH, uF, V, A, uJ. Allocate 512 uJ to the winding at t=0.
    i0=sqrt(peak**2+32**2/L);v0=level(t,1)
    z=[i0,0.,0.,v0,v0,0.,0.]
    e0=.5*(L*i0**2+(cc+cb)*v0**2)
    high=0;hot=0;energy=0;zero=None;prev=0
    def derivative(tt,s,save=False):
        i,b,d,vb,vc,w,h=s
        q=tt/rise if ramp else 1.
        dq=1/rise if ramp else 0.
        ac=i*q-b-d
        t0=(q*post/L+dq*i if active else 0.)+(vb+rb*b)/lb
        if on:t0+=dump*d/ld
        v=(vc+rc*ac+lc*t0)/(1+lc/lb+(lc*q*q/L if active else 0.)+(lc/ld if on else 0.))
        if save:return v
        return [(post-q*v)/L if active else 0.,(v-vb-rb*b)/lb,(v-dump*d)/ld if on else 0.,
            b/cb,ac/cc,i*post,rb*b*b+rc*ac*ac+dump*d*d]
    def extinct(t,y):return y[0]
    extinct.direction=-1;extinct.terminal=True
    for end in sorted(set([rise,2.,cut,cut+80.])):
        while prev+1e-9<end:
            ramp=prev<rise
            post=31.5 if prev<cut else 0.
            on=dump>0 and prev>=2.
            active=zero is None
            # Use event-driven diode turnoff. Include both one-sided voltage limits.
            sol=solve_ivp(derivative,[prev,end],z,method='DOP853',max_step=.004 if ramp else .04,
                          events=extinct if active else None,rtol=2e-8,atol=1e-9)
            assert sol.success
            waveform=derivative(sol.t,sol.y,True)
            if max(waveform)>high:
                high=max(waveform);hot=sol.t[waveform.argmax()]
            z=sol.y[:,-1];prev=sol.t[-1]
            i,b,d,vb,vc,w,h=z
            ac=i-b-d
            energy=max(energy,abs(.5*(L*i*i+lb*b*b+ld*d*d+cc*vc*vc+cb*vb*vb)-e0-w+h+.5*lc*ac*ac))
            if sol.status:zero=prev;z[0]=0.
    assert zero and energy<.002,(zero,energy)
    return dict(case=case,edge_ns=rise*1000,MLCC_uF=cer,cut_us=cut,dump_ohm=dump,initial_A=i0,
        zero_us=zero,peak_V=high,time_us=hot,room_V=52.5-high,post_mJ=w*.001,loss_mJ=h*.001,energy_error_nJ=energy*1000)
if __name__=='__main__':
    out=[]
    for k in CASES:
        for rise in [.05,.1,.25,.5]:
            for c in [2.35,4.7,9.4]:
                out.append(transient(k,rise,c,2.,0.))
        for t,r in [(5.,0),(90.,1.605),(90.,3.18)]:
            out.append(transient(k,.1,4.7,t,r))
        print(k,min(r['peak_V'] for r in out[-15:]),max(r['peak_V'] for r in out[-15:]),flush=True)
    save(D/'Commutation.csv',out)
