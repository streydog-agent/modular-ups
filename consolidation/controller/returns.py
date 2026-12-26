#!/usr/bin/python3
"""Independent via, inner plane fan-out and off-board differential path checks."""
from pathlib import Path
import csv,math,os
from collections import Counter
import pcbnew as k
D=Path(__file__).resolve().parent;os.chdir(D)
board=k.LoadBoard(str(D/'Supervisor.kicad_pcb'))
def xy(o):return tuple(k.ToMM(o.GetPosition()))
def name(o):return o.GetNetname().lstrip('/')
zones={name(z):z for z in board.Zones() if not z.GetIsRuleArea()}
assert set(zones)==set('HEAD_RET HEAD_3V3 AUX_R CAN_HEAD RUN_R_A RUN5_A RUN_R_B RUN5_B BUS_RET BUS_3V3'.split())
tracks=list(board.GetTracks())
vias=[v for v in tracks if isinstance(v,k.PCB_VIA)]
pads=[]
for fp in board.GetFootprints():
    for p in fp.Pads():
        w,h=k.ToMM(p.GetSize())
        if p.GetOrientationDegrees()%180:w,h=h,w
        pads.append((name(p),*xy(p),w/2,h/2,fp.GetReference()+'.'+p.GetNumber()))
gap=math.inf
for via in vias:
    x,y=xy(via)
    for n,u,v,w,h,tag in pads:
        if abs(x-u)>w+1 or abs(y-v)>h+1:continue
        d=math.hypot(max(0,abs(x-u)-w),max(0,abs(y-v)-h))-.225
        if d<gap:gap=d;closest=tag
assert gap>=.125-1e-6,(gap,closest)
print('Tightest conservative via to pad gap mm',round(gap,5),closest)
# Bound combined branch loss by charging the full allocated DC load to every
# routed segment + via in that net in series. Plane spreading is separate.
rho=.01724*(1+.00393*(85-20)) # ohm mm2 per metre
barrel=math.pi*(.2+.020)*.020
data=[]
for n,z in sorted(zones.items()):
    amps=.2 if n.startswith('HEAD') else .15 if n in ('CAN_HEAD','AUX_R') else .08 if n.startswith('BUS') else .10
    total=0;count=0;length=0
    for t in tracks:
        if name(t)!=n:continue
        if isinstance(t,k.PCB_VIA):
            count+=1;total+=rho*.0016/barrel
        else:
            assert t.GetLayer()==k.F_Cu
            length+=k.ToMM(t.GetLength());total+=rho*k.ToMM(t.GetLength())*.001/(k.ToMM(t.GetWidth())*.035)
    # All plane pads have through transitions, including local decoupling.
    qty=sum(1 for p in pads if p[0]==n)
    assert qty==count,(n,count,qty)
    data.append([n,qty,count,round(length,4),amps,round(total*1000,4),round(total*amps*1000,4),round(total*amps**2*1000,4),'HOLD'])
with open('Returns.csv','w') as f:
    out=csv.writer(f,lineterminator='\n')
    out.writerow('Zone Pads Vias Trace_mm I_screen_A Sum_series_mOhm_at_85C Sum_series_mV Sum_series_mW Status'.split());out.writerows(data)
routes={r['Net']:r for r in csv.DictReader(open('Lengths.csv'))}
for pair in [('CANH','CANL'),('RUN_A_P','RUN_A_N'),('RUN_B_P','RUN_B_N')]:
    a,b=[routes[n] for n in pair]
    assert a['Track_mm']==b['Track_mm'] and a['Signal_layers']==b['Signal_layers']=='F.Cu'
    assert a['Vias']==b['Vias']=='0'
for f in board.GetFootprints():
    assert all(name(p) not in {'SRC_SUM','BUS48','LOAD_BUS','LOAD_P','INV48_P','INV48_N','AUX12'} for p in f.Pads())
