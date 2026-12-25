"""L3.2 bounded thermal screening and current witnesses. Offline only."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from math import sqrt
import numpy as np
from itertools import product
import csv
ROOT=Path(__file__).resolve().parent
def write(name, rows):
    with (ROOT/(name+'.csv')).open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        for a in rows:
            writer.writerow({k:round(float(v),7) if isinstance(v,(float,np.floating)) else v for k,v in a.items()})
N=22
DCR=1.724e-8*2.50/(2.4e-6)*(1+.00393*(110-20))
AREA=351e-6
CASES={'A':('HML',200),'B':('HHHML',450),'C':('H'*12+'LL',1500)}
POST={'H':24.,'M':18.,'L':12.}
HIGH={'H':24.4,'M':18.3,'L':12.2}
CAP={k:min(9.,216/v-.1) for k,v in HIGH.items()}
CORNERS=[('locked',100,20,10),('hot',110,33,100),('slow',90,33,100),('clock_dip',67.5,33,100)]
BIAS=1.5+1.+12**2/108
def stage(vbat,iamps,v,irms,f_khz,esr,relay,p=None):
    if p is None: p=.88*vbat*iamps
    out=p/v
    q=out/iamps
    assert 0<q<1 and out<=irms
    f=f_khz*1000; leg=52.5
    di=q*(1-q)*leg/(f*54.4e-6)
    pk=iamps+di/2
    i2=iamps**2+di**2/12
    # ST forward fit, plus an explicit stress allocation for reverse leakage.
    d503=.475*out+.006*q*i2+1.4
    d504=.475*out+.006*irms**2+1.4
    conduction=.0032*2*i2
    overlap=.5*leg*pk*60e-9*f
    commutation=leg*(2*335e-9+548e-9)*f
    diode_free=1.1*pk*200e-9*f
    switching=overlap+commutation+diode_free
    driver=2*153e-9*10*f
    mag=i2*DCR+3.8
    shunt=.00205*irms**2
    contact=relay*1e-3*irms**2
    internal=(2*.023+.020)*irms**2
    input_path=.020*i2
    cap_pair=sqrt(q*(1-q)*iamps**2+q*di**2/12)
    can=cap_pair*.55
    cap_rating=2.86*(1 if f_khz>=100 else .94)
    caps=2*can**2*esr*.001
    total=sum([d503,d504,conduction,switching,driver,mag,shunt,contact,internal,input_path,caps])
    return dict(post_V=vbat,bus_V=v,battery_boost_A=iamps,delivered_W=p,DC_A=out,
                RMS_test_A=irms,kHz=f_khz,can_mohm=esr,contact_mohm=relay,IL_pp_A=di,IL_pk_A=pk,
                IL_rms_A=sqrt(i2),IL_IPK_low_margin_A=12.8-pk,Bmax_mT=1e3*81.6e-6*pk/(AREA*N),
                cap_per_can_A=can,cap_margin_A=cap_rating-can,can_pair_W=caps,
                D503_W=d503,D504_W=d504,Q_cond_W=conduction,Q_switch_W=switching,Q_gate_W=driver,
                L501_W=mag,R502_W=shunt,K501_W=contact,wire_fuses_W=internal,input_path_W=input_path,
                parts_W=total,eff88_budget_W=p*(1/.88-1),parts_vs_88_margin_W=p*(1/.88-1)-total,
                stage_W=max(total,p*(1/.88-1)))
COOL=[('blocked',5,8,35),('still',9,4,30),('spread',18,2.2,30),('forced',55,2.2,30)]
def temp(P,air,wall):
    k=.16; n=len(P)
    G=np.diag(np.full(n,air*.02947+1/wall))
    G[0,0]+=k
    for j in range(1,n):G[j-1:j+1,j-1:j+1]+=k*np.array([[1,-1],[-1,1]])
    w=np.asarray(P).copy()
    w[0]+=k*15
    z=np.linalg.solve(G,w)
    assert np.max(abs(G@z-w))<1e-9
    return z
def study():
    parts=[]; bank=[]
    for v,i,p in [(31.5,9.1,240.),(31.5,9.1,216.),(24.4,216/24.4,.88*216),
                  (18.3,9.1,.88*9.1*18.3),(12.2,9.1,.88*9.1*12.2)]:
        for bus,f,esr,relay in product((46.,50.),(67.5,75,90,100,110),(20,33),(10,100)):
            parts.append(stage(v,i,bus,6,f,esr,relay,p))
    write('Stress',parts)
    for case,(roster,ac) in {**CASES,'Q':('HHH',0)}.items():
        for lost in range(1 if case=='Q' else len(roster)+1):
            live=[c for n,c in enumerate(roster,1) if n!=lost]
            need=0 if case=='Q' else (103+ac/.8)/(.88*sum(POST[c] for c in live))
            for corner,f,esr,relay in CORNERS:
                local=[]; demand=0; ceiling=0; pk=0; cap=0; fethot=0; diodehot=0; maghot=0; relayhot=0
                for j,c in enumerate(roster,1):
                    cable=64**2*.0004
                    if j==lost:
                        local.append(2.5+cable)
                        continue
                    actual=min(CAP[c],need)+.1
                    demand+=.88*POST[c]*min(CAP[c],need)
                    ceiling+=HIGH[c]*actual
                    if case=='Q':
                        d=stage(31.5,9.1,46,6,f,esr,relay,240)
                    else:
                        out=.88*actual*POST[c]/46
                        irms=min(6,sqrt(8*out))
                        d=stage(POST[c],actual,46,irms,f,esr,relay)
                    pk=max(pk,d['IL_pk_A'])
                    cap=max(cap,d['cap_per_can_A'])
                    local.append(d['stage_W']+BIAS+cable)
                    fethot=max(fethot,.42*d['stage_W']+1.4*(d['Q_cond_W']+d['Q_switch_W']))
                    diodehot=max(diodehot,.42*d['stage_W']+2*max(d['D503_W'],d['D504_W']))
                    maghot=max(maghot,4*d['L501_W'])
                    relayhot=max(relayhot,1.5*(d['K501_W']+12**2/108))
                for mode,air,wall,amb in COOL:
                    T=temp(local,air,wall); rise=max(T)
                    R=1/(air*.02947+1/wall)
                    hot=amb+rise
                    bank.append(dict(case=case,lost=lost,corner=corner,thermal=mode,boost_need_A=need,
                        unsupplied_nom_W=max(0,103+ac/.8-demand) if case!='Q' else '',upper_sum_W=ceiling if case!='Q' else '',
                        total_upper_ok=ceiling<=2944 if case!='Q' else '',IL_pk_A=pk,can_A=cap,
                        W_peak=max(local),Rcase_K_W=R,case_hot_slot=1+np.argmax(T),rise_K=rise,case_C=hot,
                        rise_margin_K=30-rise,relay_local_C=hot+relayhot,relay_margin_K=70-hot-relayhot,
                        diode_C=hot+diodehot,FET_C=hot+fethot,L501_C=hot+maghot,
                        h_min_for_30K=max(0,(max(local)/30-1/wall)/.02947),
                        passes_targets=rise<=30 and hot+relayhot<=70 and hot+max(diodehot,fethot)<=125 and hot+maghot<=100,
                        authorized_W=0))
    write('Chain',bank)
    assert len(parts)==200 and len(bank)==26*16
    assert all(x['IL_IPK_low_margin_A']>0 for x in parts)
    assert all(x['passes_targets'] for x in bank if x['thermal']=='forced')
    assert any(not x['passes_targets'] for x in bank if x['thermal']=='spread')
    for key in ['IL_pk_A','IL_rms_A','cap_per_can_A','stage_W','L501_W','Q_switch_W','R502_W']:
        print('Peak',key,max(x[key] for x in parts))
    print('Minimum margin',min(x['cap_margin_A'] for x in parts))
    for mode,*_ in COOL:
        for case in 'ABCQ':
            subset=[x for x in bank if x['thermal']==mode and x['case']==case]
            print(mode,case,*['%s %.3f'%(k,max(x[k] for x in subset)) for k in ['rise_K','relay_local_C','FET_C','diode_C','L501_C','h_min_for_30K']])
def qualification():
    rows=[]
    for avg in [4.5,216/46,240/46,6.]:
        for crest in (6.,8.):
            duty=avg/crest
            rms=crest*sqrt(duty)
            rows.append(dict(avg_A=avg,peak_A=crest,rect_duty=duty,RMS_A=rms,passes_6A_RMS=rms<=6.,
                         mean_at_46V_W=46*avg,passes_240W=46*avg<=240.0001,
                         shunt_W=.00205*rms**2,at_100mohm_contact_W=.1*rms**2))
    write('Pulses',rows)
    print('hot DCR',DCR,'B @27 A mT',81.6e-6*27/(AREA*N)*1e3)
if __name__=='__main__':
    qualification();study()
