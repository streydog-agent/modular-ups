"""LM5170-Q1 design sensitivity. No hardware interaction or operational limits."""
from pathlib import Path
from itertools import product
import csv, math, json
import numpy as np
D=Path(__file__).resolve().parent
parts={p['ref']:p for p in json.loads((D/'circuit.json').read_text())['parts']}
def value(ref):
    text=parts[ref]['value'].split()[0]
    for tag,mult in [('k',1e3),('R',1),('u',1e-6),('n',1e-9),('p',1e-12)]:
        if tag in text:
            return float(text.replace(tag,'.'))*mult
    raise ValueError(text)
def write(name,rows):
    with (D/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])+['release'],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:(round(float(v),7) if isinstance(v,(float,np.floating)) else v) for k,v in row.items()}|{'release':'HOLD'})
    print(name,len(rows))
RCS=.005
VCCmin=10.5*.95
VCCmax=10.5*1.05
def first_cross(y,target):
    idx=np.flatnonzero((y[:-1]>=target)&(y[1:]<target))
    if not len(idx): return None
    i=idx[0]
    return (i,(target-y[i])/(y[i+1]-y[i]))
def interp(x,cross):
    if cross is None: return None
    i,w=cross
    return x[i]+w*(x[i+1]-x[i])
def sweep():
    figures=[]
    # TI equations 14 and 24-29, fixed HV port. Rloop includes R501.
    rr,cc,chf=value('R528'),value('C516'),value('C517')
    ramp=value('R525')*value('C513')
    cases=[]
    for fs in (90e3,100e3,110e3):
        f=np.geomspace(1,fs/2,2048)
        s=2j*np.pi*f
        zfeed=[]
        for rbat,lbat,c,esr in product((.01,.05,.1),(.5e-6,2e-6,5e-6),(376e-6,470e-6),(.005,.020)):
            zfeed.append(abs(1/(1/(rbat+s*lbat)+1/(esr+1/(s*c)))))
        worst_feed=np.max(zfeed,axis=0)
        for lu,rm,gain,scale,delay,protection,sense in product((54.4,68.,81.6),(15,25,60),(.8,1.,1.2),(.50,1.,1.2),(0.,.5,1.),(0,20e3),(-1,0,1)):
            L=lu*1e-6
            R=rm*1e-3
            sL=(1+sense)*1e-9
            sC=value('C521')*(1-sense*.2)
            kff=1/(fs*ramp)
            zcomp=1/(1/(rr+1/(s*cc*scale))+s*chf+1/5e6)
            tf=(50*RCS*.001*gain)*zcomp/(kff*(R+s*L))
            # 110.5 mm each AWG30 at 100 C. Lumped 100 nH differential loop assumption.
            rsense=value('R571')+value('R572')+2*.049
            tf*=(1+s*sL/RCS)/(1+s*(rsense+s*100e-9)*sC)
            tf*=np.exp(-s*(50e-9+delay/fs))/((1+s/(2*np.pi*10e6))*(1+s/(2*np.pi*4e6)))
            if protection:tf/=1+s/(2*np.pi*protection)
            db=20*np.log10(abs(tf));phase=np.rad2deg(np.unwrap(np.angle(tf)))
            if phase[0]>0:phase-=360
            uc=first_cross(db,0)
            pc=first_cross(phase,-180)
            assert uc and np.sum(np.diff((db>=0).astype(int))!=0)==1
            fc=interp(f,uc);pm=180+interp(phase,uc)
            gm=-interp(db,pc) if pc else ''
            zreg=abs((R+s*L)*(1+tf))
            peak=worst_feed/zreg
            imax=np.argmax(peak)
            point=(fs,lu,rm,gain,scale,delay,protection,sense)
            labels={(100e3,68.,25.,1.,1.,.5,0,0):'Nominal',
                    (110e3,54.4,15.,1.2,.5,1.,20e3,-1):'Least phase margin',
                    (90e3,54.4,15.,.8,.5,1.,20e3,-1):'Highest impedance ratio'}
            if point in labels:
                for j in range(0,len(f),4):
                    figures.append(dict(case=labels[point],frequency_Hz=f[j],gain_dB=db[j],phase_deg=phase[j],peak_Z_ratio=peak[j]))
            cases.append(dict(fs_kHz=fs/1e3,L_uH=lu,R_mohm=rm,gain=gain,C516_uF=cc*scale*1e6,
                              delay_cycles=delay,added_pole_kHz=protection/1e3,Lshunt_nH=1+sense,C521_nF=sC*1e9,
                              unity_Hz=fc,phase_margin_deg=pm,gain_margin_dB=gm,
                              peak_abs_Zfeed_Zin=peak[imax],peak_at_Hz=f[imax]))
    write('Loop',cases)
    write('Bode',figures)
    norm=next(r for r in cases if (r['fs_kHz'],r['L_uH'],r['R_mohm'],r['gain'],round(r['C516_uF'],6),r['delay_cycles'],r['added_pole_kHz'],r['Lshunt_nH'])==(100,68,25,1,4.7,.5,0,1))
    print('nominal',norm)
    for subset in (cases,[r for r in cases if r['added_pole_kHz']==0]):
        print('range Hz, PM, GM, impedance, failed PM/GM, no phase crossing',len(subset),min(r['unity_Hz'] for r in subset),max(r['unity_Hz'] for r in subset),
          min(r['phase_margin_deg'] for r in subset),min(r['gain_margin_dB'] for r in subset if r['gain_margin_dB']!=''),
          max(r['peak_abs_Zfeed_Zin'] for r in subset),
          sum(r['phase_margin_deg']<50 or (r['gain_margin_dB']!='' and r['gain_margin_dB']<8) for r in subset),
          sum(r['gain_margin_dB']=='' for r in subset))
    print('min pm',min(cases,key=lambda r:r['phase_margin_deg']))
    print('min gm',min((r for r in cases if r['gain_margin_dB']!=''),key=lambda r:r['gain_margin_dB']))
    print('max ratio',max(cases,key=lambda r:r['peak_abs_Zfeed_Zin']))

def drive():
    # Normal limits and sensitivity points. TI CSD19536KCS SLPS485C at 25 C.
    dt=4*value('R517')/1000+16
    print('DT eq 15 ns',dt)
    rows=[]
    for gatebias,ri,ciss,qgd in product((VCCmin,VCCmax),(1.4,2.8),(9.25,12.),(17,24)):
        r=ri+2.2+1.0 # 2.2 gate resistance, 1 ohm estimated driver sink
        # Constant-capacitance discharge to 2.1 V plus an illustrative Miller dwell.
        rc=r*ciss*math.log(gatebias/2.1)
        miller=r*qgd/3.5
        rows.append(dict(bias_V=gatebias,R_int_ohm=ri,Ciss_nF=ciss,Qgd_nC=qgd,RC_ns=rc,
           dwell_ns=miller,budget_nominal_ns=dt,discharge_remaining_ns=dt-rc-miller,
           RevD_table_40ns_remaining_ns=40-rc-miller,extra_body_loss_W=(2*dt-200)*1e-9*1.1*10.885*110e3))
    write('Deadtime',rows)
    print('min estimated timing headroom',min(r['discharge_remaining_ns'] for r in rows))
    # Bootstrap steady-state charge. Track the residual from previous cycles.
    rows=[]
    hot=[]
    for fs,vbat,vleg,cboot,leak,rcin in product((67.5e3,90e3,100e3,110e3),(10.4,24.,31.5),(46.,52.5),(.12e-6,.22e-6,.33e-6,.47e-6),(50e-6,350e-6,2e-3,10e-3),(0.,1.)):
        duty=1-vbat/vleg
        tchg=duty/fs-2*dt*1e-9
        assert tchg>0
        toff=1/fs-tchg
        q=153e-9+toff*(50e-6+leak+VCCmax/10e3)
        loss=1.0 # assumed bootstrap rectifier drop
        supply=VCCmin-loss-.15 # local step budget
        tau=(value('R511')+rcin)*cboot
        k=math.exp(-tchg/tau)
        droop=q/cboot/(1-k)
        vmin=supply-droop
        first=supply*(1-k)
        # Separately apply DFLS1100 100 V/125 C pulsed leakage to every bus voltage.
        target=hot if leak==350e-6 else rows
        target.append(dict(fs_kHz=fs/1e3,Vbat=vbat,Vleg=vleg,Ceff_nF=cboot*1e9,d_leak_mA=leak*1e3,extra_series_ohm=rcin,
                        charge_us=tchg*1e6,load_nC=q*1e9,droop_V=droop,vmin_V=vmin,margin_to_7V3_V=vmin-7.3,
                        V_first_charge_V=first,first_reaches_7V3=int(first>=7.3),avg_diode_mA=q*fs*1e3,
                        max_leak_target_mA=((supply-7.3)*cboot*(1-k)-153e-9)/toff*1e3-.05-VCCmax/10,
                        high_leak_power_W=leak*vleg*toff*fs))
    write('Bootstrap',rows)
    write('HotBootstrap',hot)
    for cap in (.12,.22,.33,.47):
        a=[r for r in rows if abs(r['Ceff_nF']-cap*1e3)<.0001]
        print('HB',cap,min(r['vmin_V'] for r in a),min(r['vmin_V'] for r in a if r['d_leak_mA']<=2),min(r['V_first_charge_V'] for r in a),min(r['max_leak_target_mA'] for r in a),max(r['avg_diode_mA'] for r in a))
    print('bias mA',2*153e-9*110e3*1e3+10)
    # Unverified rectifier recovery. Reserve an energy sensitivity, not an assumed Qrr for a Schottky.
    rec=[]
    for v,f,q,ileak in product((52.5,70,95),(100e3,110e3),(0,1e-9,5e-9,20e-9),(2e-3,10e-3)):
        rec.append(dict(Vreverse=v,margin_100V=100-v,fs_kHz=f/1e3,Qreverse_nC=q*1e9,leak_mA=ileak*1e3,
               recovery_W=q*v*f,reverse_conduction_W=ileak*v*.75,transition_mA_at_20ns=1e3*q/20e-9))
    write('Rectifier',rec)
def components():
    # Diodes DS30497 Rev 15-2 p2. A plateau is distinct from a ringing crest.
    rect=[]
    for plateau,crest in ((52.5,52.5),(52.5,70),(52.5,95),(70,70),(95,95)):
        duty=.75
        # Illustrative 20 ns rectangular crest within reverse interval, at 110 kHz.
        f=110e3
        tc=20e-9
        rms=math.sqrt((duty-f*tc)*plateau**2+f*tc*crest**2)
        q=crest*36e-12 # illustrative constant C at published 5 V point
        rect.append(dict(plateau_V=plateau,reverse_duty=duty,crest_V=crest,crest_ns=tc*1e9,fs_kHz=f/1e3,
            reverse_margin_V=100-crest,rms_V=rms,rms_margin_V=71-rms,
            edge_20ns_V_per_us=crest/tc/1e6,flat_C_36pF_nC=q*1e9,
            flat_C_20ns_mA=q/tc*1e3,VQf_mW=crest*q*f*1e3,
            leakage_at_350uA_mW=.35*(plateau*(duty-f*tc)+crest*f*tc)))
    write('DFLS1100',rect)
    # onsemi BAT54HT1/D Rev 9 p2. Forward thresholds are at TA=25 C.
    clamp=[]
    for i,vf in ((.1,.24),(1,.32),(10,.4),(30,.5),(100,.8)):
        clamp.append(dict(IF_mA=i,VF_max_V=vf,margin_250mV_mV=250-vf*1e3,
            margin_300mV_mV=300-vf*1e3,static_loss_mW=i*vf,
            stimulus_at_VF_max_V=vf+i*1e-3*(value('R571')+value('R572')+2*.049)))
    write('BAT54HT1G',clamp)
    # Diodes DS30206 Rev 16-2 p2. Pure RC illustration, not turn-on time.
    series=value('R573')
    bleed=value('R574')
    gate=3.3*bleed/(bleed+series)
    print('Q570 at 3.3V, gate V, step mA, DC uA, tau ns drive/open',
          gate,3.3/series*1e3,gate/bleed*1e6,50e-3/(1/series+1/bleed),50e-3*bleed)
    print('Sink uA at 1V, max effective sink R',(5-1)/30e3*1e6,30e3/(5-1))
def limits():
    rmin,rmax=RCS*.987,RCS*1.013
    print('R501',rmin,rmax)
    print('IPK sensitivity A',38.5e-3*24.375e-6*value('R518')*.999/rmax,
          .048*25e-6*value('R518')/RCS,62.25e-3*25.625e-6*value('R518')*1.001/rmin)
    print('OVPA V',1.15*(1+3e6/(value('R519')*1.001)),1.185*(1+3e6/value('R519')),1.22*(1+3e6/(value('R519')*.999)))
    print('OVPB V',1.185*(1+1e6/value('R520')))
    print('IOUT, V',[(v*5e-3+25e-6)*value('R527') for v in (0,.045,.050)])
    print('Clock range',110e3*.8*4e4/value('R516')/.999,90e3*1.2*4e4/value('R516')/1.001)
    print('Clock dip pk',9.1+52.5/(8*54.4e-6*67.5e3))
    print('Cutoff 5us 20 A, 1uF',math.sqrt((20+5e-6*32/54.4e-6)**2+32**2*1e-6/54.4e-6))
    print('Kff amplitude startup condition, VINX minimum',.6/(1-math.exp(-(1/110e3-.25e-6)/(value('C513')*value('R525')*1.02))))
    rows=[]
    for v in (10.4,12.,18.,23.,24.,24.4,24.41,28.,31.5):
        # Upper loaded battery estimate. Reuse baseline budget with current uncertainty.
        pcap=216 if v<=24.4 else 208
        lim=min(9.1,pcap/v)
        cmd=math.floor((lim-.1+1e-10)*1000)/1000
        a=(1+100*(1/value('R610')+1/170e3))
        worst=cmd/4*.0203/rmin
        vmax=lim*rmin/.0203
        rows.append(dict(loaded_upper_V=v,nominal_A=cmd,target_ISETA_V=cmd/4,estimated_R609_input_V=cmd/4*a,
                nominal_wc_boost_A=worst,nominal_wc_plus_aux_A=worst+.8,nominal_wc_boost_W=worst*v,
                model_pin_ceiling_V=vmax,example_5mV_reserve_V=vmax-.005,nominal_A_after_reserve=(vmax-.005)*4,
                example_total_A_at_ceiling=lim+.8,hardware_authorized_A=0))
    write('Current',rows)
    print(rows[0],rows[-1])

def sense():
    rows=[]
    for lsh,leadL,res,cap in product((0.,1.,2.),(30.,100.,250.),(.037,.049,.100),(80.,100.,120.)):
        r=value('R571')+value('R572')+2*res
        l=leadL*1e-9
        c=cap*1e-9
        def pair(f):
            s=2j*math.pi*f
            return (1+s*lsh*1e-9/RCS)/(1+s*c*(r+s*l))
        delay=1e9*(r*c-lsh*1e-9/RCS)
        p=pair(100e3)
        rows.append(dict(Lshunt_nH=lsh,Lpair_nH=leadL,one_leg_ohm=res,C_nF=cap,
            zero_cancel_target_nF=lsh/RCS/r,low_frequency_delay_ns=delay,pair_natural_kHz=1e-3/(2*math.pi*math.sqrt(l*c)),
            damping=r/2*math.sqrt(c/l),gain100k=abs(p),phase100k_deg=math.degrees(np.angle(p)),
            phase5k_deg=math.degrees(np.angle(pair(5e3))),
            apparent_Ierror_at_100uA_differential_bias_A=(r/2)*1e-4/RCS))
    write('Sense',rows)
    print('nominal sense',next(r for r in rows if [r[k] for k in list(r)[:4]]==[1.,100.,.049,100.]))
    print('phase limits at 100k',min(r['phase100k_deg'] for r in rows),max(r['phase100k_deg'] for r in rows))
if __name__=='__main__':
    sweep()
    drive()
    components()
    limits()
    sense()
