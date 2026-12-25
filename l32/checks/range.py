"""Source profile sensitivity, single-port guard readings without phase cancellation.
Bound measured input draw by the dispatch schedule. Model an unfavorable efficiency
from battery to head, so terminal branch loss adds to the indicated OUT_K mean.
Ideal conversion is an intentionally infeasible upper signal stress.
"""
from combined import save,H
from rating import Source
import numpy as np,sys,math
sys.path.insert(0,str(H.parent/'protection'))
from waveforms import sample
rows=[]
for i in range(104,316):
    hi=i/10
    src=Source(hi,hi)
    a=math.floor(1e3*src.cap+1e-8)*.001
    load=(a+src.error)*hi
    for eff in (.94,1.):
        for r in sample(('P',[hi],0),modes=('stress','cold'),slot_only=True,point=(a+src.error,eff)):
            if r['correction']!='trim':continue
            rows.append(dict(upper_V=hi,cmd_A=a,max_draw_W=load,eff=eff,network=r['condition'],
                       crest_A=r['peak_A'],rms_A=r['RMS_bound_A'],power_at_shunt_W=r['P_avg_bound_W'],
                       RMS_pickup_margin_A=r['RMS_margin_A'],peak_pickup_margin_A=r['peak_margin_A'],
                       representable=r['OR_positive'],authorized_W=0))
assert len(rows)==848
save('Range',rows)
for net in ['stress','cold']:
    for eta in [.94,1.]:
        for high in [False,True]:
            part=[r for r in rows if r['network']==net and r['eff']==eta and (r['upper_V']>24.4)==high and r['representable']]
            print(net,eta,high,len(part),*[round(max(r[q] for r in part),5) for q in ('crest_A','rms_A','power_at_shunt_W')],round(min(r['RMS_pickup_margin_A'] for r in part),5))
