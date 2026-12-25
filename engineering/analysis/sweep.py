"""Design screens. No phase cancellation credit and no enabling output."""
import csv, os, sys, math
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
out=Path(__file__).resolve().parent
root=out.parents[1]/'l32'
sys.path[:0]=[str(root/x) for x in ('checks','protection','dispatch')]
import numpy as np
import modes
from waveforms import sample
from screening import Station, Source, Study, solve, STEPS

def save(name,rows):
    with (out/(name+'.csv')).open('w') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        wr.writeheader()
        for x in rows:
            wr.writerow({k:round(v,7) if isinstance(v,float) else v for k,v in x.items()})
    print(name,len(rows),flush=True)

def guards():
    data=[]
    for w in (208,216,235,240):
        for v in range(46,51):
            for a in sample(('forced',[31.5],w),modes=('stress','cold'),forced_watts=w,bus_override=v,include_can=True):
                if a['phases']!='slots' or a['correction']!='trim': continue
                data.append(dict(forced_W=w,**a,early_margin_W=220.32826616-a['P_avg_bound_W']-a['LP_ripple_bound_W'],authorized_W=0))
    save('Guard',data)

def banks():
    rows=[]
    for name,base in [('isolated',0),('compact',50),('additional',110),('both',160)]:
        for n in range(17):
            for ma in (0,1,2,2.5,3,3.5,4):
                c=(base+n*1.144)*.001
                if not c: continue
                r=22.22; delta=.07801; d=ma*r/1000
                t=r*c*math.log((32-d)/(delta-d))+.1 if d<delta else None
                a=math.exp(-31.9/(r*c))
                rows.append(dict(segment=name,connected=n,max_mF=c*1000,stored_50V_J=.5*c*2500,
                    leak_mA=ma,residual_mV=d*1000,time_s=t if t else 'unreachable',
                    deadline_leak_mA=1000*(delta-32*a)/(1-a)/r,proxy_pass=bool(t and t<=32),
                    allowed=False))
    save('Banks',rows)

def chains():
    dispatch=[]; rip=[]; stability=[]
    for order in ('H','HML','LMH','H'*12+'ML','LM'+'H'*12,'HHML'*4,'LMHH'*4):
        n=len(order)
        tag='C' if n>3 else 'A'
        v=[modes.PACK[x][0] for x in order]
        system=Study(tuple(Station(str(i),Source(x,x*61/60),.4) for i,x in enumerate(v)),10.)
        for lost in range(n+1):
            m=system.omit(lost) if lost else system
            p=solve(m)
            assert p.feasible
            limit=1500 if n>3 else 450
            for step in STEPS:
                dispatch.append(dict(order=order,lost=lost,rise_mV=p.rise_mV,upper_W=p.high_W,
                    lower_W=p.floor_W,usable_W=p.useful_W,step_W=step,within_step=step<=p.step(limit),
                    inverter_W=limit,authorized_W=0))
            if n==1 and lost: continue
            w=p.step(limit)
            while w and (103+w/.8)/(.88*sum(x for i,x in enumerate(v,1) if i!=lost))>min(
                    c/1000 for c in p.commands_mA if c):
                w=max(x for x in STEPS if x<w)
            modes.CASES[tag]=(order,w)
            for load,corner,delay in [('flat','spread_locked',1),('flat','spread_free',1),('LC','stress',2)]:
                plant=modes.Plant(tag,lost,load,corner)
                modes.check_multiport(plant)
                rho=float(max(abs(np.linalg.eigvals(plant.close(delay=delay)[0]))))
                stability.append(dict(order=order,lost=lost,step_W=w,input_A=plant.I,load=load,corner=corner,
                    delay_ms=delay,pole_radius=rho,stable=rho<1,authorized_W=0))
        # Pre-cut stress at the local 9.1 A or 216 W upper bound, not scheduled power.
        for skew in (0,-257,257):
            for x in sample((tag if n>1 else 'solo',v,0),n=512,skew_ns=skew,
                    modes=('stress','cold'),slot_only=bool(skew),stride=5 if n==14 else 1,include_can=True):
                if x['correction']=='trim':
                    rip.append(dict(order=order,skew_ns=skew,**x,authorized_W=0))
    save('Dispatch',dispatch);save('Poles',stability);save('Ripple',rip)
if __name__=='__main__':
    guards(); banks(); chains()
