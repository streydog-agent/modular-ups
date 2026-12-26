"""Offline C502 APL90 model. No deployment commands or measured safety limits."""
from pathlib import Path
from itertools import product
from math import pi, sqrt, log
import csv
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from parts import CAP_UF, AGED_MIN_UF, AGED_MAX_UF, ESR_MOHM, RATED_V, ripple_probe

D = Path(__file__).resolve().parent
# bulk uF, ESR mΩ, total bulk-path nH, added PCB/lead mΩ, effective MLCC uF,
# MLCC mΩ and nH, branch mΩ. Illustrations only, never installed guarantees.
NETWORK = {
    "reference": (CAP_UF, ESR_MOHM, 12, 4, 4.7, 3, 1, 70),
    "light_damping": (656, 4, 20, 2, 2.35, 1.5, .5, 20),
    "aged": (AGED_MIN_UF, 15, 25, 8, 2.35, 6, 2, 100),
    "short_path": (820, 7.5, 4, 2, 4.7, 3, 1, 70),
    "long_path": (820, 4, 40, 2, 6.8, 1.5, .5, 70),
    "high_C": (AGED_MAX_UF, 7.5, 8, 4, 9.4, 2, .5, 70),
}
# The post voltages are loaded values, q and current refer to each boost path.
# Heterogeneous stations in physical tap order, 88% assumed net bus delivery.
DEMAND = 103 + 450 / .8
SOURCES = {
    "goal": ([24.,28.,31.5], [240.]*3),
    "450W_AC": ([24.,28.,31.5], [DEMAND/3]*3),
    "mixed_8A": ([24.,18.,12.], [.88*v*8 for v in (24.,18.,12.)])
}
HEAD = 48.
# Same compact ladder as the historical branch studies. Retain empty tap segments.
def active(case, missing):
    ii = np.arange(1,4)
    ids = ii[ii != missing]
    post, power = (np.array(a)[ids-1] for a in SOURCES[case])
    q = post*.88/HEAD
    i = power/(.88*post)
    return ids, q, i

def save(name, rows):
    with (D/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])+['release'],lineterminator='\n')
        w.writeheader()
        for row in rows:
            assert all(np.isfinite(v) for v in row.values() if isinstance(v,(float,np.floating)))
            w.writerow({k:(round(float(v),6) if isinstance(v,(float,np.floating)) else v)
                        for k,v in row.items()} | {'release':'HOLD'})

def paths(s, params):
    c,r,l,wire,cer,cr,cl,_ = params
    polymer = (r+wire)*1e-3+s*l*1e-9+1/(s*c*1e-6)
    ceramics = cr*1e-3+s*cl*1e-9+1/(s*cer*1e-6)
    vin = .020+s*2e-9+1/(s*10e-9) # C524 VIN bypass, trial ESR/ESL
    local = 1/(1/polymer+1/ceramics+1/vin)
    return local, local/polymer, local/ceramics, local/vin

def grid(s, ids, params):
    link = np.minimum.outer(ids,ids)
    head = .002+s*4.5e-9+1/(s*.032)
    lines = (.0004+s*20e-9)[:,None,None]+(.00035+s*20e-9)[:,None,None]*link
    lines += (params[-1]*.001+s*100e-9)[:,None,None]*np.eye(len(ids))
    return head, lines

def impedance():
    rows=[]
    # Fine sweep of damped peak near parallel cancellation. Include analytic
    # two-path undamped estimate in addition to localized sweep results.
    f=np.geomspace(1e5,5e6,8193)
    for key,params in NETWORK.items():
        z,p,m,_=paths(2j*pi*f,params)
        c,r,l,wire,cer,cr,cl,br=params
        fr=sqrt((1/(c*1e-6)+1/(cer*1e-6))/((l+cl)*1e-9))/(2*pi)
        assert f[0]<fr<f[-1]
        for mark,freq in [('fundamental',1e5),('third',3e5),('fifth',5e5),('ninth',9e5),
                          ('peak_Z',f[np.argmax(abs(z))]),('peak_polymer',f[np.argmax(abs(p))]),
                          ('peak_ceramic',f[np.argmax(abs(m))])]:
            z0,p0,m0,v0=paths(2j*pi*freq,params)
            assert abs(p0+m0+v0-1)<1e-10
            rows.append(dict(corner=key,test=mark,bulk_uF=c,bulk_ESR_mohm=r,bulk_path_nH=l,
                             wire_mohm=wire,MLCC_uF=cer,MLCC_mohm=cr,MLCC_nH=cl,branch_mohm=br,
                             no_damping_est_kHz=fr/1e3,f_kHz=freq/1e3,Z_mohm=abs(z0)*1e3,
                             C502_A_per_A=abs(p0),C502_phase_deg=np.angle(p0,deg=True),
                             MLCC_A_per_A=abs(m0),MLCC_phase_deg=np.angle(m0,deg=True),
                             C524_A_per_A=abs(v0)))
    save('Impedance',rows)

def harmonics(case, missing, corner, khz, n=1024):
    params=NETWORK[corner]
    ids,q,i=active(case,missing)
    f=khz*1e3
    pp=q*(1-q)*52.5/(54.4e-6*f)
    pk=i+pp/2
    dc=q*i
    k=np.arange(1,n//2)
    a=2j*pi*k
    s=a*f
    z,hp,hm,hv=paths(s,params)
    head,lines=grid(s,ids,params)
    network=lines+head[:,None,None]
    eye=np.eye(len(ids))
    # Fourier series of each falling triangular segment during rectifier
    # conduction. The boxcar squared represents a 100 ns triangular edge filter.
    e=np.exp(-a[:,None]*q)
    ip=((pk-(pk-pp)*e)/a[:,None] - pp/q*(1-e)/a[:,None]**2)*np.sinc(k*f*50e-9)[:,None]**2
    drive=ip[:,:,None]*eye
    out=np.linalg.solve(network+z[:,None,None]*eye,z[:,None,None]*drive)
    local=drive-out
    assert np.max(abs(network@out-local*z[:,None,None]))<1e-9
    assert np.max(abs((hp+hm+hv)[:,None,None]*local + out - drive))<1e-9
    # Optional 120 Hz pulsating current imposed at the inverter head. Current
    # sources held fixed. Excludes DC rail displacement and slow voltage loops.
    sl=2j*pi*np.array([120.])
    zl,phl,_,_=paths(sl,params)
    zh,ll=grid(sl,ids,params)
    # AC ripple only, synthetic 80% inverter efficiency and 103W constant DC.
    lf_rms=max(0,dc.sum()*HEAD-103)/HEAD/sqrt(2)
    line_lf=np.linalg.solve(ll[0]+zh[0]+zl[0]*eye,np.ones(len(ids))*zh[0]*lf_rms)
    polymer_lf=abs(line_lf*phl[0])
    dc_local=HEAD+.6+(.0004+.00035*np.minimum.outer(ids,ids)+params[-1]*.001*eye)@dc
    phase=np.round(1000*(ids-1)/3)/1000
    for mode in ['slots','free']:
        def resolve(x):
            return ((x*np.exp(-a[:,None,None]*(phase-q))).sum(axis=2,keepdims=True)
                    if mode=='slots' else x)
        def rms(x):
            return np.sqrt(2*np.sum(abs(x)**2,axis=0)).sum(axis=-1)
        def excursion(x):
            # Bound continuous extrema of each retained trigonometric
            # polynomial by the sample maximum plus a second derivative
            # bound on linear interpolation. Free-phase columns add by norm.
            m=8192
            samples=np.fft.irfft(np.concatenate([np.zeros_like(x[:1]),x]),n=m,axis=0)*m
            error=np.sum(abs(x)*((2*pi*k/m)**2/4)[:,None,None],axis=0)
            return (np.max(abs(samples),axis=0)+error).sum(axis=-1)
        br=resolve(out)
        bulk=resolve(local)
        poly=rms(bulk*hp[:,None,None])
        mlcc=rms(bulk*hm[:,None,None])
        # Use the datasheet 100 Hz correction for the 120 Hz estimate.
        scaled=np.hypot(poly*15.9/ripple_probe(khz,105),polymer_lf/.32)
        ripple=excursion(bulk*z[:,None,None])+sqrt(2)*abs(line_lf*zl[0])
        def terminal(freq):
            return params[1]*1e-3+freq*4e-9+1/(freq*params[0]*1e-6)
        terminal_ripple=excursion(bulk*(hp*terminal(s))[:,None,None])+sqrt(2)*polymer_lf*abs(terminal(sl[0]))
        loaded_rms=np.sqrt(dc**2+rms(br)**2+abs(line_lf)**2)
        peak=excursion(br)+sqrt(2)*abs(line_lf)
        # Constant-R thermal sensitivity at carrier frequencies. No extrapolated
        # frequency-dependent lifetime or thermal certification.
        heat=(poly**2+polymer_lf**2)*params[1]*1e-3
        yield dict(sources=case,missing_tap=missing,network=corner,kHz=khz,clock=mode,
                   DC_total_W=dc.sum()*HEAD,boost_crest_A=max(pk),post_boost_max_A=max(i),
                   net_HF_local_RMS_A=max(rms(bulk)),C502_HF_RMS_A=max(poly),
                   C502_120Hz_RMS_A=max(polymer_lf),C502_100k_equiv_A=max(scaled),
                   C502_headroom_105C_A=15.9-max(scaled),C502_headroom_125C_A=11.2-max(scaled),
                   C502_ESR_proxy_W=max(heat),C502_thermal_rise_20K_per_W=max(heat)*20,
                   C502_thermal_rise_50K_per_W=max(heat)*50,
                   MLCC_group_HF_RMS_A=max(mlcc),C524_HF_RMS_A=max(rms(bulk*hv[:,None,None])),
                   local_V_peak_bound=max(dc_local+ripple),C502_V_peak_bound=max(dc_local+terminal_ripple),
                   branch_RMS_A=max(loaded_rms),
                   branch_peak_bound_A=max(dc+peak),branch_min_bound_A=min(dc-peak),
                   OR_positive=bool(min(dc-peak)>0))

def stress():
    rows=[]
    for case,loss,corner,khz in product(SOURCES,range(4),NETWORK,[67.5,90,100,110]):
        rows.extend(harmonics(case,loss,corner,khz))
    save("Harmonics",rows)
    convergence=[]
    for corner,khz in product(NETWORK,[67.5,90,100,110]):
        for low,high in zip(harmonics("goal",0,corner,khz),harmonics("goal",0,corner,khz,n=2048)):
            delta={k:abs(low[k]-high[k]) for k in ("C502_HF_RMS_A","MLCC_group_HF_RMS_A","branch_RMS_A","local_V_peak_bound")}
            convergence.append(dict(network=corner,kHz=khz,clock=low['clock'],**delta))
            assert delta['C502_HF_RMS_A']<.001 and delta['MLCC_group_HF_RMS_A']<.001
    save("Convergence",convergence)
    for key in NETWORK:
        valid=[r for r in rows if r['network']==key and r['OR_positive']]
        print(key,"valid",len(valid),"max equiv A",max((r['C502_100k_equiv_A'] for r in valid),default=None))

def rejection():
    rows=[]
    for c,volts,post,crest,delay in product([AGED_MIN_UF,656,CAP_UF,984,AGED_MAX_UF],
                                            [51,52,52.5],[0,24,31.5],[12.6,18.12,27],[0,10,50]):
        # Local D504 no longer exports. Useful energy budget through inhibit
        # includes battery work during final current decay through D503.
        C=c*1e-6
        L=81.6e-6
        W=0 if post==0 else post*crest # deliberate sustained upper input sensitivity
        gate=sqrt(volts**2+2*W*delay*1e-6/C)
        peak=post+sqrt((gate-post)**2+L*crest**2/C)
        energy=.5*L*crest**2
        assert abs(.5*C*(peak**2-gate**2)-energy-C*post*(peak-gate))<1e-10
        rows.append(dict(C502_uF=c,trip_V=volts,post_V=post,crest_A=crest,delay_us=delay,
                         trip_to_52V5_mJ=500*C*(52.5**2-volts**2),inhibit_V=gate,
                         inductor_mJ=energy*1e3,post_decay_mJ=C*post*(peak-gate)*1e3,
                         energy_peak_V=peak,headroom_52V5_V=52.5-peak,
                         headroom_80V_before_edges_V=RATED_V-peak,
                         stored_52V5_J=.5*C*52.5**2,ideal_bleed_10k1_s=10100*C*log(52.5/.5)))
    save('Rejection',rows)

def removal():
    rows=[]
    # Worst phase at each t. 103 W ancillary + 450 W AC / 0.8. At t=0
    # survivors freeze at original draw. Head bank alone feeds any deficit.
    omega=2*pi*120
    for survivors,cap,esr in product([2,0],[32,50],[2,5.53]):
        deficit=DEMAND*(1-survivors/3)
        def minimum(t):
            drop=deficit*t+2*(450/.8)/omega*abs(np.sin(omega*t/2))
            v=sqrt(max(0,47.52**2-2*drop/(cap*.001)))
            return v-(deficit+450/.8)*esr*.001/46,drop
        lo=0
        hi=1e-5
        while minimum(hi)[0]>46:
            lo=hi
            hi+=1e-5
            assert hi<.1
        for _ in range(40):
            mid=(lo+hi)/2
            if minimum(mid)[0]>46:lo=mid
            else:hi=mid
        for dt in [.5,1,2,3,5,10]:
            v,e=minimum(dt*.001)
            rows.append(dict(AC_W=450,survivors=survivors,head_mF=cap,head_ESR_mohm=esr,
                             mean_deficit_W=deficit,delay_ms=dt,worst_energy_shortfall_J=e,
                             lower_V_probe=v,first_46V_screen_ms=hi*1e3))
    save('Removal',rows)

if __name__=='__main__':
    impedance()
    stress()
    rejection()
    removal()
