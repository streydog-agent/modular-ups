"""Trace-center fill audit, crude coupling screens and regulator corners. No operation assumed."""
from common import *
from collections import defaultdict,Counter
from itertools import product
from math import ceil,sqrt,log
import pcbnew as k
target='CLK_A CLK_B CLK_RX CLK_TX_S SYNCIN SYNCOUT EN_PWM NFAULT_D PWM_DRV CMD_A CSA1 CSB1 CSA_PROT CSB_PROT TAP_A TAP_B FAST_A FAST_B OVP_A OVP_B DUMP_G ISO_GATE V10_AUX ISO_SRC BR_I POST_AVG POST_ADC POST_KP POST_KN OUT_KP OUT_KN VPOST_A_IN OSC_IN CMD_PWM PACK_PWM CMD_FRESH WD_KICK FRONT_REQ HARD_OK POWER_OK RAILS_OK SCLK_N SCLK_P FDCAN_RX FDCAN_TX LO1 HO1 GL GH'.split()
report=[]
for name in ('Power','Control'):
    b=k.LoadBoard(str(OUT/name/(name+'.kicad_pcb')))
    planes=[(z.GetLayer(),z.GetNetname().lstrip('/'),z.GetFilledPolysList(z.GetLayer())) for z in b.Zones() if not z.GetIsRuleArea()]
    areas=defaultdict(Counter);vias=Counter();res=Counter()
    for t in b.GetTracks():
        n=t.GetNetname().lstrip('/')
        if n not in target:continue
        if t.GetClass()=='PCB_VIA':vias[n]+=1;continue
        layer=t.GetLayer();key=(n,b.GetLayerName(layer))
        thick=.035 if name=='Control' and layer in (k.In2_Cu,k.In3_Cu) else .070
        length=k.ToMM(t.GetLength());res[key]+=1.724e-2*1.3144*length/(thick*k.ToMM(t.GetWidth()))
        N=max(1,ceil(length/.15))
        for j in range(N):
            p=(j+.5)/N
            test=k.VECTOR2I(*[round(x*(1-p)+p*y) for x,y in zip(t.GetStart(),t.GetEnd())])
            under=set(s for l,s,z in planes if layer!=l and z.Contains(test))
            goals=['CLK_R_ISO'] if n in ('CLK_A','CLK_B') else ['PGND','AGND']
            found=next((g for g in goals if g in under),'none')
            areas[key][found]+=length/N
            if 'SW1' in under:areas[key]['SW1']+=length/N
    for (n,l),ct in sorted(areas.items()):
        report.append((name,n,l,vias[n],*[round(ct[g],5) for g in ['PGND','AGND','CLK_R_ISO','none','SW1']],round(res[n,l],6),'HOLD'))
write(OUT/'Returns.csv','board net layer all_net_vias projected_PGND_mm projected_AGND_mm projected_CLK_R_ISO_mm no_return_fill_mm over_SW1_mm sum_hot_mohm release',report)
# Symmetric probe of the capacitive pickup needed to break a 300 mV differential stress budget.
stress=[]
for i,di,C,dv in product([12,27],[1,100],[.1,1,5],[5,20]):
    shunt=i*5;esl=di*5;inj=C*dv # mV across 1 ohm
    stress.append([i,di,C,dv,shunt,esl,inj,300-shunt-esl-inj,'HOLD'])
write(OUT/'Pickup.csv','crest_A slope_A_per_us coupled_pF switch_V_per_ns static_mV series_5nH_mV coupled_1ohm_mV room_mV release',stress)
# Window ratios based on 0.4 V thresholds and actual Vout dividers.
rails=[]
for rail,r,uv,ov,L in [('V5',52.3,110.,120.,10.),('V3V3',31.2,69.8,76.8,6.8)]:
    for vin,current in product([10.8,12.,13.2],[.25,.5,1.,1.5]):
        v=.8*(1+r/10);u=.4*(1+uv/10);o=.4*(1+ov/10)
        ripple=v*(1-v/vin)/(L*1e-6*500e3)
        # stress only. 20% low L / 10% low frequency. Trial 85% conversion and 90 K/W.
        pk=current+ripple/(2*.8*.9);loss=v*current*(1/.85-1)
        rails.append([rail,vin,current,*[round(a,6) for a in [v,u,o,ripple,pk,loss,loss*90]],'HOLD'])
write(OUT/'Rails.csv','rail RET10_V trial_A nominal_V window_uv_V window_ov_V dI_pp_A stressed_peak_A heat_W rise_if90_K release',rails)
# Cold state truth and single open veto. A closed JP602 is deliberately included as a failure control.
logic=[]
for wd,fresh,ret,clk,rails,ext,arm,bridge in product((0,1),repeat=8):
    power=ret&clk&rails;hard=power&wd&fresh&ext
    upper=arm&hard&bridge
    assert bridge or not upper
    logic.append([wd,fresh,ret,clk,rails,ext,arm,bridge,power,hard,upper,'negative' if bridge else 'R1','HOLD'])
assert sum(x[10] for x in logic)==1
write(OUT/'Veto.csv','wd fresh ret clock rails ext remaining_conditions JP602 power_ok hard_ok possible_pwm scope release',logic)
