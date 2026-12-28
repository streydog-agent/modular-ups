"""Filter interaction, inner current compensation and measured-plane ripple trials."""
import itertools
from types import ModuleType
import sys
import numpy as np
from model import HERE, HI, FRESH, AGED, B7, TRIAL, BUILT, replace
sys.path.insert(0,str(HERE.parent/'storage'))
import sharing as rf
import bank

def ccm():
    # Separate CCM approximation from #50 with sense spread and both shunt trials.
    f=np.geomspace(40.,49000.,480)
    s=2j*np.pi*1e-6*f
    corners=list(itertools.product((8.1,11.),(.013,.080),(.8,1.2),(.8,1.2),
        (.90,1.10),(.985,1.015),(.93,1.07),(.957,1.043),(3.45,6.40),(9.95,10.05056)))
    ind,r,gm,cc,hf,rc,ramp,gain,on,period=np.array(corners).T[:,:,None]
    k=period/(95.3*ramp)*np.exp(-on/(95.3*ramp))
    for label,shunt,comp,delay in [('5 mOhm',1.,1.,.3),('1 mOhm unchanged',.2,1.,.3),
                                  ('1 mOhm trial',.2,5.,.3),('delay',1.,1.,2.3),
                                  ('long delay',1.,1.,12.3)]:
        z=comp/(s*.001*hf+1./(196*rc+1./(s*.33*cc)))
        h=z*.001*gm*.25*shunt*gain/((s*ind+r)*k)*np.exp(-s*(period*.5+delay))
        m=20*np.log10(abs(h))
        a=np.unwrap(np.angle(h),axis=1)*180/np.pi
        def first(x,y):
            i,j=np.where((x[:,:-1]>0)&(x[:,1:]<=0))
            assert len(i)==len(corners)
            frac=x[i,j]/(x[i,j]-x[i,j+1])
            return f[j]*(f[j+1]/f[j])**frac,y[i,j]+(y[i,j+1]-y[i,j])*frac
        fc,pm=first(m,a+180)
        fg,gainm=first(a+180,-m)
        for metric,values in [('phase',pm),('gain',gainm)]:
            j=values.argmin()
            yield dict(case=label,criterion=metric,vectors=len(corners),fc_Hz=fc[j],pm_deg=pm[j],
                       fg_Hz=fg[j],gm_dB=gainm[j],extra_us=delay,L_uH=corners[j][0],
                       incremental_ohm=corners[j][1],gm_mS=corners[j][2])

def ratio(c,f,cutoff):
    # Above the supervisor bandwidth. Positive incremental damping of a
    # constant-power exporter is omitted. No hidden low-impedance voltage source.
    s=2j*np.pi*f
    positions=np.arange(1,c.n+1)
    shared=np.minimum.outer(positions,positions)
    local=.020+s*60.e-9+1./(s*c.bulk*1e-6)
    z=(c.common+bank.FSUM+c.approach*1.e-6*s[:,None,None])+(c.pitch+c.line*1e-6*s[:,None,None])*shared
    z+=(c.branch+c.lb*1e-6*s+local)[:,None,None]*np.eye(c.n)
    store=c.rb+s*40e-9+1./(s*c.cap*1e-6)
    source=1./(1./store+np.linalg.inv(z).sum(axis=(1,2))-c.bias/c.setpoint**2)
    dock=source+c.dock+c.lc*1e-6*s
    effective=dock if not c.cf else 1./(1./dock+1./(c.rf+1./(s*c.cf*1e-6)))
    power=c.demand/c.eta
    pin=.5*(c.setpoint+np.sqrt(c.setpoint**2-4*c.dock*power))
    g=power/pin**2
    return effective,-effective*g/(1+s/(2*np.pi*cutoff)) if cutoff else -effective*g

def impedance():
    f=np.geomspace(30.,50000.,4096)
    cases=[
        ('no buffer',FRESH,0),
        ('bank aged',replace(AGED,cf=10000.),0),
        ('long cable',replace(B7,cf=300.,lc=10.),0),
        ('long cable 70 mOhm',replace(B7,dock=.070,cf=1000.,lc=20.),2000),
        ('low damping',replace(FRESH,dock=.020,rf=.002,cf=47.,lc=20.),0),
        ('2 kHz bandwidth',replace(FRESH,dock=.020,rf=.002,cf=47.,lc=20.),2000),
        ('1 kHz bandwidth',replace(FRESH,dock=.020,rf=.002,cf=47.,lc=20.),1000),
        ('trial',TRIAL,0),('trial B7',BUILT,0)]
    rows=[]; charts={}
    for label,c,bw in cases:
        z,t=ratio(c,f,bw)
        k=abs(t).argmax()
        # Separate analytical witness. RLC cable fed from a stiff source with
        # constant negative conductance at the capacitor terminals, including ESR.
        pin=.5*(c.setpoint+np.sqrt(c.setpoint**2-4*c.dock*c.demand/c.eta))
        g=c.demand/c.eta/pin**2
        L=c.lc*1e-6; C=c.cf*1e-6
        if C:
            tau=1/(2*np.pi*bw) if bw else 0.
            roots=np.roots([L*C*tau,L*C*(1-g*c.rf)+C*(c.dock+c.rf)*tau,
                tau+C*(c.dock+c.rf-c.dock*g*c.rf)-L*g,1-c.dock*g])
            pole=max(roots.real)
        else:
            pole=''
        rows.append(dict(case=label,C_mF=c.cap/1000.,dock_mOhm=c.dock*1e3,
            wire_uH=c.lc,filter_uF=c.cf,filter_mOhm=c.rf*1000,bandwidth_Hz=bw or 'ideal CPL',
            peak_Hz=f[k],effective_ohm=abs(z[k]),minor_ratio=abs(t[k]),
            min_return_difference=min(abs(1+t)),stiff_source_pole_per_s=pole))
        charts[label]=(f,abs(t))
    assert rows[4]['minor_ratio']>1 and rows[4]['stiff_source_pole_per_s']>0
    assert rows[5]['minor_ratio']>1 and rows[6]['minor_ratio']<1 and rows[2]['minor_ratio']<1
    return rows,charts

def ripple(trial):
    model=rf
    layout=rf.MIX
    gain=600*HI
    if trial:
        # Reuse B3 in an isolated temporary namespace with just the three
        # present R values changed. Assert both AC and DC matrix changes.
        source=HERE.parent/'storage/sharing.py'
        src=source.read_text()
        assert src.count('.002*np.minimum.outer')==1
        assert src.count('.002+.001*layout.pitch')==1 and src.count(')+.0004')==2
        src=src.replace('.002+.001*layout.pitch','.004+.001*layout.pitch').replace(
            '.002*np.minimum.outer','.004*np.minimum.outer').replace(')+.0004',')+.001')
        model=ModuleType('trial_sharing')
        model.__file__=str(source)
        exec(compile(src,str(source),'exec'),vars(model))
        model.BR=TRIAL.branch
        gain=540*1.01
        layout=replace(rf.MIX,bank_C=TRIAL.cap,bank_R=TRIAL.rb*1e3,pitch=150.,branch=500.)
    # Re-solve the B3 nonlinear network at frozen beat phases without giving
    # the unlocked comparison a different command, edge or physical network.
    stages=[rf.Stage(vl=v,total=25.*gain/1600) for v in (23.,24.,25.)]
    rows=[]; charts={}
    phase=[('locked',rf.LEGS),('locked skew',(0.,3.384,6.616)),('collision',(0.,0.,0.))]
    # Station clocks at 0, +100 and -100 ppm. Beat repeats over 100 ms.
    phase.extend(('beat',tuple((np.array(rf.LEGS)+np.array([0.,-1.,1.])*k*10/36)%10))
                 for k in range(36))
    for j,(label,offset) in enumerate(phase):
        a=[replace(stage,delay=delay) for stage,delay in zip(stages,offset)]
        q=model.close(a,layout,1e5,512,50.,47.6,[1,2,3])
        v=rf.trace(q['bus'])
        hf=max(abs(rf.trace(q['hv'])).max(axis=1))
        rows.append(dict(profile='trial' if trial else 'B2',case=label,beat_ms=(j-3)*100./36 if j>=3 else '',
                         slot2_us=offset[1],slot3_us=offset[2],feed_RMS_A=rf.rms(q['feed']),
                         bank_pp_mV=1e3*np.ptp(v),HV_RF_max_mV=hf*1e3,
                         export_AC_A=max(rf.rms(q['out'])),post_AC_A=max(rf.rms(q['post'])),
                         bank_RF_heat_mW=rf.rms(q['feed'])**2*layout.bank_R))
        if j in (0,2):
            charts[label]=(np.arange(len(v))*10/len(v),rf.trace(q['feed']))
    beat=np.array([r['feed_RMS_A'] for r in rows[3:]])
    assert np.sqrt(np.mean(beat**2))>rows[0]['feed_RMS_A']
    return rows,charts
