#!/usr/bin/python3
"""Cross-study consistency. Do not change other studies' operating points."""
from rails import *
def coupling():
    rows=[]
    for q in read('studies/safety-rails/Trunk.csv'):
        n=int(q['Stations'])
        if q['Mode']!='active':continue
        bus=float(q['Bus_W'])
        rows.append([n,q['Eff'],q['OR_V'],q['Joint_ohm'],q['Total12_W'],q['Bus_W'],round(bus-60,3),round(43+bus,3),
                     round(60000*float(q['Total12_W'])/1000,3),round(.2*float(q['Total12_W']),3),int(float(q['Tail_V'])>=10.8),0])
    save('Coupling.csv','Stations Eff OR_V Joint_ohm Trunk_W Bus_W Increment_W Replacing60_in103_W Proof60s_J Proof200ms_J Voltage_only Allowed_W',rows)
    leak=[]
    for n,v,stores in itertools.product((1,3,14,16),(12,24,32,48),('head','linked HV','all including LV equivalent')):
        source_count={'head':0,'linked HV':2*n,'all including LV equivalent':4*n}[stores]
        veto=2*(8+source_count)/1066100
        head=2/200600+1/195600+1/1e6+6/10e6
        ov=0 if not source_count else 2*n/8028000
        load=v*(head+veto+ov)*1e3
        leak.append([n,v,stores,*[round(v*x*1e3,5) for x in (head,veto,ov)],round(load,5),round(1-load,5),'HOLD'])
    save('Leakage.csv','Stations Equal_V Loads Static_head_mA Dead_veto_mA OVP_mA Partial_mA Margin_to_1mA Release',leak)
    # Distinct active proof allocation within Loads.csv. Input of monitors and chargers included in these targets.
    proof=[]
    for rail,v,channels,margin,allocation in [('OVP5_A/B',5,4,10,.04),('CUT12_A/B',12,8,3,.035)]:
        # Each extra lane includes a 1.2 mA reference path. 4 mA/dual is a conservative spending limit.
        for extras in (5,15,30):
            output=(1.2+channels/2*4+extras)*.001
            current=output if v==5 else 5*output/(v*.80)
            proof.append([rail,channels,extras,round(output,5),round(1e3*current+margin,3),allocation*1e3,
                          round(1e3*(allocation-current)-margin,3),'per lane / verify independently'])
    save('Proof.csv','Lane Residual_inputs Additional_scan_mA Demand5_A Total_including_fixed_mA Allocation_mA Room_mA Requirement',proof)
def alternative():
    # Theoretical break-even. No part substitutions into the I1 installed design.
    ans=[]
    for n,mode in itertools.product((3,14,16),('I1','no preloads','best-case 5 W Control','new allocation only','empty allocation only')):
        head=17.403;node=13.638
        if mode=='no preloads':
            head-=(5*25/75+6*144/430)/.7
            node-=(2*25/75+2*144/430)/.7
        if mode=='best-case 5 W Control':head=0;node=5
        if 'allocation' in mode:
            head=9.5;node=1.8 if mode.startswith('new') else .45
        joint=.005;drop=.12
        current=(head+n*node)/10.8
        ip=node/10.8
        loss=joint*ip**2*n*(n+1)*(2*n+1)/6
        tail=11.58-drop-.4-ip*joint*n*(n+1)/2-current*.0045
        bus=(current*10.8+loss+drop*current+current*current*.0045)/.80
        inside=node<=(.5 if mode.startswith('empty') else 2) and head<=12 and bus<=60 and tail>=10.8
        ans.append([n,mode,round(head,4),round(node,4),round(tail,4),round(bus,3),int(inside),0])
        assert not inside or 'allocation' in mode
    save('Alternatives.csv','Stations Trial Head_W Station_W Tail_V Bus_W Arithmetic_only Allowed_W',ans)
def copper():
    out=[]
    for i,t,d in itertools.product((2,5.4,6.94,8,17,37.5,44),(35,70,100),(.07,.058)):
        for net,length,width in [('RUN_IN',41.5363,2),('RUN12',41.5363,3),('handoff bar pair',400,5)]:
            # Independent current sweeps. Hand-off concept 200 mm per leg, 1 mm stock.
            if net.startswith('handoff') and d!=.07:continue
            thick=d if not net.startswith('handoff') else 1
            rho=1.724e-8*(1+.00393*(t-20))
            resistance=rho*length*.001/(width*thick*1e-6)
            out.append([net,i,t,width,thick,length,round(i/(width*thick),2),round(1000*resistance,4),round(i*i*resistance,4),
                round(1000*i*resistance,3),round(i*i*.001,4),'HOLD'])
    save('Copper.csv','Path A C Width_mm Thickness_mm Pair_mm A_mm2 mOhm W mV Each_joint_1mOhm_W Release',out)
if __name__=='__main__':coupling();alternative();copper()
