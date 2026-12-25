"""L3.2 cold dispatch, omission and trip integration. No external IO."""
from screening import *
from rating import HEAD_AUX_W,RMS_A,PEAK_A,WATTS
from pathlib import Path
import csv,itertools
from math import pi,hypot
ROOT=Path(__file__).resolve().parent
CASES=dict(A=('HML',200),B=('HHHML',450),C=('H'*12+'LL',1500),D=('HHH',300))
def write(n,rows):
    with open(ROOT/(n+'.csv'),'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows([{k:(round(v,7) if type(v) is float else v) for k,v in r.items()} for r in rows])
def kit(order,r=.35,guard=0,eta=.88):
    return Study(tuple(Station('S%02d'%i,Source(v,v*61/60,eff_low=eta),r)
        for i,v in enumerate([dict(H=24,M=18,L=12)[c] for c in order],1)),guard)
def image(model,w,inv):
    n=len(model.nodes)
    return Proof(enrolled=model.ids,age_ms=((1,20,50),)*n,all_taps_V=(48.,)*n,
        profile=w,installed=inv,echo=w,session_ok=True,all_segment_proofs=((True,)*4,)*n,
        thermal_W=1500,transient_W=1500,approved_VA=1500,approved_line_A=15,manual_reset=True,
        contacts_open=True,loss_latched=False,isolation_confirmed=True,protection_ok=True,service_ok=True,
        setting_fresh=True,decay_proved=True,cold_slot_readback=tuple((k*(5 if n==14 else 1))%n for k in range(n)),
        station_evidence=((True,)*8,)*n,bus_mean_V=47.9,measured_eta_upper=(.94,)*n)
def budgets():
    rows=[];tests=[]
    for tag,(order,load) in CASES.items():
        n=len(order)
        inv=1500 if tag=='C' else 450
        for r,guard,eff in [(.35,0,.88),(.40,10,.88),(.35,0,.80),(.35,0,.75)]:
            m=kit(order,r,guard,eff)
            for ix in range(n+1):
                survey=m.omit(ix) if ix else m
                t=solve(survey)
                assert t.feasible and t.high_W<=2944 and t.current_A<=64
                for node,amp in zip(survey.nodes,t.commands_mA):
                    assert node.bounds.power(amp/1000)[1]<=216.00001
                rows.append(dict(case=tag,order=order,lost=ix,loop_mohm=r,guard_mV=guard,eta=eff,
                     test_W=load,commands_mA=' '.join(map(str,t.commands_mA)),upper_W=t.high_W,
                     head_A=t.current_A,rise_mV=t.rise_mV,lower_W=t.floor_W,
                     DC_need_W=HEAD_AUX_W+load/.8,usable_W=t.useful_W,after_cold_W=t.step(inv),authorized_W=0))
        m=kit(order)
        p=image(m,solve(m).step(inv),inv)
        for j in range(n):
            for what in ['clock','guard','fan','air','hot','pack','component','calibration','slot','loss','brake','stale','eta_unknown','eta_outside']:
                q=Replay()
                assert q.commission(111,4,m,p)=='STUDY ONLY'
                if what=='loss':b=replace(p,loss_latched=True)
                elif what=='brake':b=replace(p,bus_mean_V=48.48)
                elif what=='stale':b=replace(p,age_ms=((3,10,20),)*n)
                elif what=='eta_unknown':b=replace(p,measured_eta_upper=())
                elif what=='eta_outside':b=replace(p,measured_eta_upper=tuple(.96 if i==j else .94 for i in range(n)))
                elif what=='slot':b=replace(p,cold_slot_readback=(0,)*n)
                else:
                    ev=list(p.station_evidence)
                    s=list(ev[j]);s['clock guard fan air hot pack component calibration'.split().index(what)]=False
                    ev[j]=tuple(s);b=replace(p,station_evidence=tuple(ev))
                assert q.next(111,5,m,b)==q.next(111,6,m,p)==q.commission(111,1,m,p)=='LOCKED'
                assert q.commission(112,1,m,p)=='STUDY ONLY'
                tests.append(dict(case=tag,pos=j+1,fault=what,veto=trial(m,b),same_session='LOCKED',authorized_W=q.authorized_W))
    write('Dispatch',rows);write('Veto',tests)
    for tag in CASES:
        x=[r for r in rows if r['case']==tag and r['eta']==.88 and not r['guard_mV']]
        print(tag,'upper/lower, post settings',x[0]['upper_W'],x[0]['lower_W'],[r['after_cold_W'] for r in x])
    print(len(tests),'latch tests')
if __name__=='__main__':budgets()
