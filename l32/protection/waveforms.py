"""Loss, phase and sensing screens. All station indices survive removal as through links."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from limits import save,limits

def sample(case, n=1024, *, aux_W=103, skew_ns=0., modes=None, slot_only=False, point=None,
           bus_override=None, forced_watts=None, stride=None, include_can=False):
    tag,u,ac=case
    allids=np.arange(1,len(u)+1)
    original=np.array(u,float)
    stress=(aux_W+ac/.8)/(.88*sum(original))
    for lost in range(len(u)+1 if tag in ("A","B","C") else 1):
        ids=allids[allids!=lost]; volt=original[allids!=lost]
        for mode,f,bus,bulk,branch in [('rated',100000.,48.,.033,.070),('stress',90000.,46.,.033,.070),
             ('cold',90000.,46.,.095,.100),('pll',75000.,46.,.033,.070),('pll_low_R',75000.,46.,.020,.020),('min_clock',67500.,46.,.033,.180),('cold_slow',67500.,46.,.095,.180)]:
            if modes and mode not in modes: continue
            if bus_override is not None: bus=bus_override
            mean=np.full(len(volt),stress) if mode=='rated' else np.minimum(9.1,216/(volt*61/60))
            vpost=volt if mode=='rated' else volt*61/60
            # Effective converter 88% for rated, 94% as adverse branch sensitivity.
            eff=.88 if mode=='rated' else .94
            if tag in ('T208','T216','T240') or forced_watts is not None:
                if forced_watts is not None: ac=forced_watts
                vpost[:]=31.5
                mean[:]=8 if ac<=216 else 9.1
                z=.00075+.9*branch
                # Solve OUT_K power before its HF covariance contribution.
                ic=2*ac/(bus+np.sqrt(bus**2+4*z*ac))
                eff=bus*ic/(mean[0]*31.5)
            if point is not None:
                mean[:]=point[0];vpost=volt;eff=point[1]
            q=vpost*eff/bus
            dc=q*mean
            path=np.minimum.outer(ids,ids)
            tee=bus+(.0004+.00035*path)@dc
            # Conservative effective local branch drop is split 90% after shunt.
            vout=tee+.9*branch*dc
            di=q*(1-q)*(tee+1.75+branch*dc)/f/54.4e-6
            pk=mean+di/2
            k=np.arange(1,n//2)[:,None]
            a=2j*np.pi*k
            s=a*f
            zbulk=bulk+s*1e-8+1/(s*470e-6)
            zcer=.003+s*1e-9+1/(s*4.7e-6)
            zc=1/(2/zbulk+1/zcer)
            zcan=.012+s*15e-9+1/(s*(.006 if tag=='C' else .032/6))
            zbus=(1/(6/zcan+1/(zcan/14+.002+s*100e-9)) if tag=='C' else zcan/6)+s*2e-9
            e=np.exp(-a*q)
            ip=((pk-(pk-di)*e)/a-di/q*(1-e)/a**2)*np.sinc(k*f*50e-9)**2
            Z=(.0004+s*20e-9+zbus)[:,:,None]+(.00035+s*20e-9)[:,:,None]*path
            zb=branch+s*100e-9
            eye=np.eye(len(volt))
            b=np.linalg.solve(Z+(zc+zb)[:,:,None]*eye,(zc*ip)[:,:,None]*eye)
            vt=Z@b+(.9*branch+s*90e-9)[:,:,None]*b
            for clocks in ['slots','free']:
                if slot_only and clocks!='slots':continue
                if clocks=='slots':
                    slot=np.round(1000*((ids-1)*(stride if stride is not None else (5 if tag=='C' else 1))%len(u))/len(u))/1000
                    # Opposite sides of a station-to-station skew budget, odd versus even.
                    slot=slot+f*skew_ns*1e-9*((ids%2)-.5)
                    r=np.exp(-a*(slot-q))
                    br=(b*r[:,None,:]).sum(axis=-1,keepdims=True)
                    vs=(vt*r[:,None,:]).sum(axis=-1,keepdims=True)
                else:br,vs=b,vt
                def env(x):
                    sig=np.fft.irfft(np.concatenate((np.zeros_like(x[0:1]),x)),n=n,axis=0)*n
                    return sig.max(axis=0).sum(axis=-1),sig.min(axis=0).sum(axis=-1),np.sqrt(2*(np.abs(x)**2).sum(axis=0)).sum(axis=-1)
                hi,lo,rip=env(br)
                _,_,vr=env(vs)
                valid=(dc+lo).min()>0
                # Three transfer comparisons using relative L/R error before amplifier.
                for corr in ['trim','high_trim','low_trim','untrimmed_5nH','untrimmed_0p5nH']:
                    if mode=='rated' and corr!='trim':continue
                    tau=dict(trim=1.,high_trim=1.1,low_trim=.9,untrimmed_5nH=2.5,untrimmed_0p5nH=.25)[corr]*1e-6
                    h=(1+s*tau)/(1+s*1e-6)/(1+s/(2*np.pi*1.1e6))
                    sensed=br*h[:,:,None]
                    sh,sl,sr=env(sensed)
                    power_pk=env((sensed+vs/(.2*48))/(1+s*1e-3*48/49)[:,:,None])[0]
                    row=dict(case=tag,lost=lost,condition=mode,kHz=f/1000,volts=bus,bulk_mohm=bulk*1000,branch_mohm=branch*1000,
                        phases=clocks,correction=corr,OR_positive=bool(valid),peak_A=max(dc+hi),min_A=min(dc+lo),
                        RMS_bound_A=max(np.hypot(dc,rip)),inductor_peak_A=max(pk),output_Vmax_bound=max(vout+env(vs)[0]),
                        covariance_bound_W=max(vr*rip),LP_ripple_bound_W=max(power_pk*vout),sense_peak_A=max(dc+sh),
                        sense_min_A=min(dc+sl),sense_RMS_bound_A=max(np.hypot(dc,sr)),
                        peak_margin_A=6.86722578-max(dc+sh),reverse_margin_A=.68057286+min(dc+sl),
                        RMS_margin_A=4.64945696-max(np.hypot(dc,sr)),P_avg_bound_W=max(vout*dc+vr*rip),
                        PWM_margin_to_8A=8-max(dc+hi),RMS_margin_to_6A=6-max(np.hypot(dc,rip)))
                    if include_can:
                        # Net into each local bank, then split across the two electrolytics and bypass.
                        injection=ip[:,:,None]*eye
                        bank=injection-b
                        if clocks=='slots': bank=(bank*r[:,None,:]).sum(axis=-1,keepdims=True)
                        row['can_52_A']=max(env(bank*(1.04*zc/zbulk)[:,:,None])[2])
                    yield row
if __name__=='__main__':
    rows=[]
    for c in [('A',[24,18,12],200),('B',[24,24,24,18,12],450),('C',[24]*12+[12,12],1500)]:
        rows.extend(sample(c))
    tests=list(sample(('T208',[31.5],208)))+list(sample(('T216',[31.5],216)))+list(sample(('T240',[31.5],240)))
    assert len(tests)==186 and len(rows)==1550
    save('Bench',tests)
    save('Waves',rows)
    for mode in ['rated','stress','cold','pll','pll_low_R','min_clock','cold_slow']:
        for phases in ['slots','free']:
            r=[a for a in rows if a['phases']==phases and a['correction']=='trim' and a['condition']==mode]
            v=[a for a in r if a['OR_positive']]
            print(mode,phases,len(v),'valid of',len(r),*[round(max(a[k] for a in v),4) for k in ['peak_A','RMS_bound_A','sense_peak_A','sense_RMS_bound_A','covariance_bound_W','LP_ripple_bound_W','P_avg_bound_W']])
