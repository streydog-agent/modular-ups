"""Static budget and order sensitivity for the three common tests. Offline only."""
from pathlib import Path
from itertools import permutations,combinations
import sys,csv
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'dispatch'))
from screening import Station,Source,Study,solve,STEPS
from math import pi,sqrt
packs={k:Source(v,v*61/60) for k,v in zip('HML',[24,18,12])}
cases={'A':('HML',200),'B':('HHHML',450),'C':('H'*12+'LL',1500)}

def orders(text):
    if len(text)<10:
        yield from sorted(set(''.join(p) for p in permutations(text)))
    else:
        for pair in combinations(range(14),2):
            yield ''.join('L' if j in pair else 'H' for j in range(14))
def save(name,rows):
    with (HERE/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:w.writerow({k:round(v,8) if isinstance(v,float) else v for k,v in row.items()})
def analyze():
    refs,summary,allorders=[],[],[]
    for lab,(base,load) in cases.items():
        demand=100+load/.80
        inv=450 if lab!='C' else 1500
        for loop,unc in [(.35,0),(.4,0),(.4,10)]:
            group=[]
            for string in orders(base):
                kit=Study(tuple(Station(str(i+1),packs[k],loop) for i,k in enumerate(string)),unc)
                data=[]
                for loss in range(len(string)+1):
                    proj=solve(kit.omit(loss) if loss else kit)
                    v=sum(packs[k].lo for i,k in enumerate(string,1) if i!=loss)
                    cmd=demand/(.88*v)
                    row=dict(case=lab,order=string,test_W=load,dc_W=demand,loop_mohm=loop,guard_mV=unc,
                        lost=loss,removed=string[loss-1] if loss else '-',physical_A_for_balance=cmd,
                        max_common_cmd_A=max(proj.commands_mA)/1000,lower_W=proj.floor_W,
                        surplus_W=proj.floor_W-demand,upper_W=proj.high_W,rise_mV=proj.rise_mV,
                        after_reserve_W=proj.useful_W,supports_test_W=proj.useful_W>=load,
                        highest_scheduled_W=proj.step(inv),authorized_W=0)
                    data.append(row)
                    if string==base:refs.append(row)
                item=dict(case=lab,order=string,loop_mohm=loop,guard_mV=unc,
                     pre_W=data[0]['after_reserve_W'],worst_post_W=min(r['after_reserve_W'] for r in data[1:]),
                     supported_omissions=sum(r['supports_test_W'] for r in data[1:]),
                     all_omissions=all(r['supports_test_W'] for r in data[1:]),pre_fits=data[0]['supports_test_W'])
                group.append(item);allorders.append(item)
            summary.append(dict(case=lab,loop_mohm=loop,guard_mV=unc,orders=len(group),
                       initial_fits=sum(g['pre_fits'] for g in group),
                       any_one_fits=sum(g['pre_fits'] and g['all_omissions'] for g in group),
                       weakest_pre_W=min(g['pre_W'] for g in group),
                       weakest_any_one_W=min(g['worst_post_W'] for g in group)))
    save('Roster',refs);save('Order',allorders);save('Sensitivity',summary)
def passive():
    rows=[]
    for case,(_,ac) in cases.items():
        qty=20 if case=='C' else 6
        r=.20/(2*pi*120*.8*.0068*qty)
        for c in ([.120,.136,.160] if case=='C' else [.032,.0408,.05]):
            for v in (47.52,48.,48.48):
                i=ac/.8/v
                amp=i*abs(complex(r,-1/(2*pi*120*c)))
                rows.append(dict(case=case,ac_W=ac,mF=c*1000,v_mean=v,esr_mohm=r*1000,peak_V=v+amp,
                             min_V=v-amp,pp_V=2*amp,brake_margin_mV=(48.9-v-amp)*1000,
                             bank_rms_A=i/sqrt(2)))
    save('Passive',rows)
if __name__=='__main__':
    analyze();passive()
