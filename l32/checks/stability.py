"""Recompute closed-loop poles and nominal single-crossing command margins."""
from modes import Plant,loop_metrics,check_multiport,V
import numpy as np
from combined import save,CASES
data=[]
for case,(order,w) in CASES.items():
    for i in range(len(order)+1):
        for load,corner,delay in [('flat','nominal',1),('flat','spread_locked',1),('flat','spread_free',1),('LC','nominal',2),('LC','stress',2)]:
            m=Plant(case,i,load,corner)
            if m.I>8.752:continue
            check_multiport(m)
            rho=np.max(abs(np.linalg.eigvals(m.close(delay=delay)[0])))
            fc,pm,gm,_=loop_metrics(m,delay=delay) if load=='flat' else ['']*4
            data.append(dict(case=case,lost=i,v=V,mean_A=m.I,load=load,corner=corner,delay_ms=delay,
                      crossover_Hz=fc,PM_deg=pm,GM_dB=gm,radius=rho,stable=bool(rho<1)))
save('Stability',data)
x=[r for r in data if r['PM_deg']!='']
print(len(data),max(r['radius'] for r in data),min(r['PM_deg'] for r in x),min(r['GM_dB'] for r in x))
