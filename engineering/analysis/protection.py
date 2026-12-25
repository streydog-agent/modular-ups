#!/usr/bin/env python3
"""Independent sizing sensitivities. Inputs and evidence limits in ../Protection.md."""
from pathlib import Path
from itertools import product
from math import log,sqrt
import csv,json

here=Path(__file__).resolve().parent
def read(p):
    with (here/p).open() as f:return list(csv.DictReader(f))

# TI LM74930-Q1 Eqs 3, 4, latch R413 across C405. From discharged state.
# Lower charging current additionally subtracts a possible simultaneous sink.
def ms(uA,vt,c_nF,r_k):
    return -r_k*c_nF*.001*log(1-vt/(uA*r_k*.001))
timers={
    'timed_pickup_nominal_A':12*50/(43000*.001),
    'timer_nominal_82p3uA_ms':ms(82.3,1.2,68,100),
    'timer_nominal_85uA_ms':ms(85,1.2,68,100),
    'fast_estimate_ms':ms(97,1.1,68*.90,101),
    'slow_estimate_ms':ms(65-3.15,1.4,68*1.10,99),
    'retry_equilibrium_high_V':3.5*101*.001,
    'HV_short_trip_A_screen':[17.4/1.013,22/.987],
    'LV_short_trip_A_screen':[16.5/1.013,24/.987],
}

# Guard upper/lower pickup corners with unchanged divider and sensor gain.
def rms(extra,off):
    values=[]
    for a,b,c,d,e,f in product([-1,1],repeat=6):
        ref=2.5*(1+a*.001)
        threshold=ref/(1+8.50*(1+b*.0005))+c*.007+d*off
        gain=.25*.2*(1+e*.0225)*(1+f*extra)
        values.append(threshold/gain)
    return [min(values),max(values)]
windows={'baseline':rms(.055,.005),'tighter_trial':rms(.03,.003)}
guard=read('Guard.csv')
summary={}
for watts in [208,216,235,240]:
    rows=[r for r in guard if int(r['forced_W'])==watts]
    assert len(rows)==10 and all(r['OR_positive']=='True' for r in rows)
    maximum=max(float(r['sense_RMS_bound_A']) for r in rows)
    margins={k:min(float(r[k]) for r in rows) for k in ['peak_margin_A','reverse_margin_A','RMS_margin_A','early_margin_W']}
    assert abs(windows['baseline'][0]-maximum-margins['RMS_margin_A'])<.00001
    summary[watts]=dict(rows=len(rows),max_sense_rms_A=maximum,trial_rms_margin_A=windows['tighter_trial'][0]-maximum,**margins)
# Preserve 27 A target, assuming a linear inductor and full capacitor energy transfer.
delay=[]
for cap in [0,1,3.2,10]:
    L=54.4
    limit=(sqrt(27**2-cap*32**2/L)-20)*L/32
    delay.append(dict(downstream_uF=cap,latency_limit_us=limit,at_10us_A=sqrt((20+10*32/L)**2+cap*32**2/L)))
# Increment to the Q stress case for the new path only. Includes 70 µm copper proxy from boards/power/verify.py.
q=next(r for r in read('../../l32/checks/Airgate.csv') if r['case']=='Q' and int(r['cfm'])==5)
loads=[]
for mult in [1,1.5,2]:
    rho=1.724e-8*(1+.00393*80)
    squares=48/14+5/4+4/2+67/23
    copper=squares*rho*1000/70e-6 + rho*1.6e-3/(3.141592654*.4e-3*25e-6)*1000/4*3.5
    r_mohm=5+2*2.53*mult+copper
    extra=10**2*(r_mohm-20)*.001
    W=float(q['load_W'])+extra
    loads.append(dict(fet_factor=mult,resistance_mohm=r_mohm,extra_W=extra,Q_plus_W=W,
                      rise_K=W*float(q['R_K_W']),thermal_ceiling_K_W=30/W))
joints=[dict(added_mohm=r,loss_at_64A_W=64**2*r/1000,drop_at_64A_mV=64*r) for r in [.05,.1,.25,.4,.5,1.0]]
result={'timer':timers,'rms_pickup_A':windows,'guard_by_forced_W':summary,'LV_FAST':delay,
        'Q_cooling_sensitivity':loads,'joint':joints,'powered_release':False}
def compact(x):
    if isinstance(x,dict):return {k:compact(v) for k,v in x.items()}
    if isinstance(x,list):return [compact(v) for v in x]
    if isinstance(x,float):return round(x,6)
    return x
(here/'Protection.json').write_text(json.dumps(compact(result),indent=2)+'\n')
