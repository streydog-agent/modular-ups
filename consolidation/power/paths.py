"""Audit critical routing against saved KiCad geometry after review/extract.py."""
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
power = next(b for b in json.loads((HERE.parent/'review/geometry.json').read_text()) if b['id']=='Power')
pads = {f'{p[0]}.{p[1]}':p for p in power['pads'] if p[1]}
assert len(pads)==195
assert pads['C502.1'][2:7]==['/HV_LOCAL',4.,45.5,2.8,2.8]
assert pads['C502.2'][2:7]==['/PGND',4.,35.5,2.8,2.8]
assert not any(name.startswith('C503.') for name in pads)
assert pads['U501.49'][2:7]==['/PGND',43.,12.,6.5,6.5]
assert pads['U501.49'][-1]==['B.Cu']
thermal = {(x,y,net,d,h) for net,x,y,d,h in power['vias'] if abs(x-43)<3.25 and abs(y-12)<3.25}
offset = (-1.65,-.55,.55,1.65)
assert thermal=={(43+x,12+y,'/PGND',.6,.3) for x in offset for y in offset}
# Check vendor pads independently of footprint generation. Use unrotated sizes.
for ref in ('D512','D513'):
    k,a = [pads[ref+'.'+i] for i in '12']
    assert k[5:7]==a[5:7]==[.63,.83]
    assert math.isclose(abs(k[4]-a[4]),2.23)
g,s,d = [pads['Q570.'+i] for i in '123']
assert g[5:7]==s[5:7]==d[5:7]==[.60,.47]
assert math.isclose(abs(g[4]-s[4]),1.3) and math.isclose(abs(g[3]-d[3]),1.9)
k,a = pads['D511.1'],pads['D511.2']
assert k[5:7]==[2.4,1.5] and a[5:7]==[1.05,1.5]
assert math.isclose(abs(k[3]-a[3])-(k[5]+a[5])/2,.65)

rows=[]
def copper(net, pins, layers=None, gate=False):
    """One row per signal. Sum all copper centerlines including any branches."""
    isnet = '/'+net
    terms={ref for ref,p in pads.items() if p[2]==isnet}
    if pins: assert terms==set(pins.split()),(net,terms)
    ts=[t for t in power['tracks'] if t[1]==isnet and (not layers or t[0] in layers)]
    vs=[v for v in power['vias'] if v[0]==isnet]
    used={t[0] for t in ts}
    assert ts and (not layers or used==set(layers))
    if net in ('CSA1','CSB1','CSA_PROT','CSB_PROT','GH','GL','HB1'):
        assert not vs and len(used)==1
    if net in ('LO1','HO1'):assert len(vs)==(2 if net=='LO1' else 1)
    if net in ('LO1','HO1','SW1','GL','GH','CSA1','CSB1'):
        # Each hand-routed path must physically reach the intended pad centers.
        ends={tuple(t[i:i+2]) for t in ts for i in (2,4)}
        for p in (('U501.24','Q503.3') if net=='SW1' else terms):
            assert tuple(pads[p][3:5]) in ends,(net,p)
        for v in vs:
            assert tuple(v[1:3]) in ends
    if gate:
        # R514/R515 branches go to source pulldowns. Count only the gate feed.
        ts=[t for t in ts if t[2]==t[4]]
        assert len(ts)==1 and math.isclose(abs(ts[0][3]-ts[0][5]),2.6375)
    length=[math.dist(t[2:4],t[4:6]) for t in ts]
    # Nominal 70 um foil, linear copper temperature coefficient. No pads,
    # barrels, planes, pins, return path, skin effect or package parasitics.
    rho=1.724e-8 * (1+.00393*80)
    r_hot=sum(rho * l/(.070*t[6])*1e6 for t,l in zip(ts,length))
    view='B.Cu return' if net=='SW1' else 'gate feed' if gate else 'all branches'
    rows.append([net,view,' '.join(sorted(used)),len(ts),len(vs),round(sum(length),4),
                 min(t[6] for t in ts),round(r_hot,4),' '.join(sorted(terms)),'HOLD'])
    return sum(length)

lo=copper('LO1','U501.20 R512.1',['B.Cu','In2.Cu','F.Cu'])
lo+=copper('GL','Q502.1 R512.2 R514.1',['F.Cu'],True)
ho=copper('HO1','U501.22 R513.1',['B.Cu','F.Cu'])
ho+=copper('GH','Q503.1 R513.2 R515.1',['F.Cu'],True)
copper('SW1','C512.2 D502.1 J551.1 Q502.2 Q503.3 R515.2 U501.24',['B.Cu'])
copper('HB1','C512.1 D511.1 U501.23',['B.Cu'])
for sign,i,j,k,diode,cap in (('A',579,571,36,1,522),('B',580,572,35,2,523)):
    copper('CS'+sign+'1',f'J{i}.1 R{j}.1',['B.Cu'])
    copper('CS'+sign+'_PROT',f'C521.{diode} C{cap}.1 D512.{diode} D513.{3-diode} R{j}.2 U501.{k}',['B.Cu'])
for net in ('COMP1','RAMP1','V10_AUX','VCCA_D','SYNCIN','SYNCOUT','FAST_TRIP','NFAULT_D','UVLO_D','CMD_A','EN_PWM'):
    copper(net,None)
with (HERE/'Paths.csv').open('w',newline='') as out:
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow('Net Scope Layers Segments Vias Trace_mm Min_width_mm Sum_hot_trace_mohm Net_members Release'.split())
    writer.writerows(rows)
print(f'PASS 16 thermal vias, vendor lands and signal routes. Gate feeds {lo:.3f} mm low and {ho:.3f} mm high.')
