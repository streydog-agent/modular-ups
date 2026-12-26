#!/usr/bin/python3
"""Bounded electrical sensitivities for I1, including adverse starts and bias loss."""
from pathlib import Path
import csv,math,itertools
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):
    with (R/p).open() as f:return list(csv.DictReader(f))
def save(p,h,rows):
    with (D/p).open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(h.split());w.writerows(rows)
def static():
    base=next(q for q in read('consolidation/aux/Delivery.csv') if float(q['R_error_pct'])==.1 and float(q['mA'])==80 and float(q['Extra_mOhm'])==100)
    win=[q for q in read('consolidation/aux/Window.csv') if float(q['total_R_percent'])==.1]
    low=min(float(q['UV_fall_min']) for q in win)
    high=max(float(q['OV_rise_max']) for q in win)
    r=sum(float(base[x]) for x in ('Control_mOhm','Power_mOhm','Pair_mOhm','Extra_mOhm'))
    residual=(low-9.975)*1000-.08*r
    assert abs(residual-13.5537)<.001
    data=[]
    for dI,delay,c,esr,shared,l in itertools.product([0,.04,.08],[.5,2,8],[4.7,10,22],[10,50],[0,.025,.100],[0,50,200]):
        # dI A, uncorrected interval us, effective C uF, ESR mOhm, shared ohm, L nH over 0.5 us edge.
        sag=dI*(delay/c*1000+esr+l/.5)+shared*.08*1000
        lower=residual-sag;upper=(11.025-high)*1000-sag
        data.append([dI,delay,c,esr,shared,l,round(.08*r,4),round(residual,4),round(sag,4),round(lower,4),round(upper,4),int(min(lower,upper)>0),'HOLD'])
    save('Transient.csv','Step_A Response_us Ceff_uF ESR_mOhm Shared_ohm L_nH StaticDrop_mV Margin_mV Extra_mV Low_mV High_mV Inside Release',data)
    print('U501',round(residual,4),'mV. Transient misses',sum(not q[-2] for q in data),'of',len(data))
def loads():
    # Output allocation and explicit minimum load. Never double count the local gate converter.
    parts=[
    ('Head','HOLD12','HEAD_5V',5,.2,75,.70),('Head','HOLD12','BUS_5V',5,.08,75,.70),
    ('Head','HOLD12','RUN5_A',5,.10,75,.70),('Head','HOLD12','RUN5_B',5,.10,75,.70),
    ('Head','HOLD12','CLK_RAW',5,.25,75,.70),('Head','HOLD12','CAN_HEAD',5,.15,0,.80),
    ('Head','HOLD12','BR12',12,.08,430,.70),('Head','HOLD12','MON_RAW',12,.13,430,.70),
    ('Head','HOLD12','DOCK12',12,.035,430,.70),('Head','HOLD12','HEALTH12',12,.035,430,.70),
    ('Head','HOLD12','CUT12_A',12,.035,430,.70),('Head','HOLD12','CUT12_B',12,.035,430,.70),
    ('Station','TAP12','Control R1 incl U8103',12,5/12,0,.80),
    ('Station','TAP12','Safety, two ADC islands',12,.18,0,.80),
    ('Station','TAP12','CAN_5V',5,.12,0,.80),
    ('Station','TAP12','TEE12',12,.045,430,.70),('Station','TAP12','ISO12',12,.04,430,.70),
    ('Station','OVA12','OVP5_A',5,.040,75,.70),('Station','OVB12','OVP5_B',5,.040,75,.70),
    ('Battery','BAT_RAW','Fan',12,.23,0,.80),('Battery','BAT_RAW','Coils and drivers',12,.20,0,.80)]
    data=[];p={}
    for domain,node,rail,v,i,r,e in parts:
        load=v*i;pre=v*v/r if r else 0
        demand=(load+pre)/e
        p[node]=p.get(node,0)+demand
        data.append([domain,node,rail,v,round(i,5),r,round(pre,5),e,round(demand,5),round(demand-load,5),'allocation only'])
        if r:assert i+v/r < (.6 if v==5 else .25)
    save('Loads.csv','Domain Reservoir Allocation V Load_A Preload_ohm Preload_W Efficiency Input_W Overhead_W Scope',data)
    return p
def stores(p):
    scan=[]
    for rail,n,c,imax in [('TAP12',3,.0047,1.8),('OVA12',1,.0022,.85),('OVB12',1,.0022,.85),('HOLD12',6,.0047,3.96)]:
        for temp,start,speed,derate in itertools.product((-20,25,70),(10.8,11.8,12.4),(.014,.020,.030),(1,1.25)):
            # Cold and aged cap derating beyond the 20 percent initial tolerance.
            cold=temp<0
            ceff=n*c*.8*(.75 if cold else 1)
            series=(.18 if cold else .09)/n+.045+.025
            load=p[rail]*derate
            i=load/9
            v0=start-i*series
            energy=.5*ceff*max(0,v0**2-9.25**2)
            ms=1000*energy/load
            inrush=n*c*1.2*speed*1000
            current=load/9+inrush
            eta=(v0-9.25)
            scan.append([rail,temp,start,derate,speed,round(ceff*1e3,3),round(v0,4),round(ms,3),round(inrush,3),round(current,3),imax,
                         round(start/speed,3),round(.5*n*c*1.2*start**2,3),int(ms>=10),int(current<imax),'HOLD'])
    save('Stores.csv','Rail Temp_C Start_V Power_scale Ramp_V_ms Ceff_mF Post_drop_V To_9p25_ms Capacitive_A Total_start_A Breaker_min_A Ramp_ms FET_slew_J Hold10 Start_current_ok Release',scan)
    for rail in p:
        q=[r for r in scan if r[0]==rail]
        if q:print(rail,round(p[rail],3),'W, min ms',min(x[7] for x in q),'peak',max(x[9] for x in q),'A')
def system(p):
    head=p['HOLD12'];node=p['TAP12']+p['OVA12']+p['OVB12']
    data=[]
    for n,stage,eff,drop,joint in itertools.product((1,3,14,16),('standby','active','startup'),(.8,.93),(.12,.55),(.001,.005)):
        # Explicit quiescent floor on converted and always preloaded islands. Cold standby remains a sensitivity.
        sh=head*({'standby':.70,'active':1,'startup':1.25}[stage])
        sn=node*({'standby':.5,'active':1,'startup':1.25}[stage])
        ext=sn*n+sh
        ip=sn/10.8
        voltage=11.58-drop-.4-joint*ip*n*(n+1)/2
        # Carrier copper at 100 C, 70 um. Include both poles but not contact heating.
        rho=1.724e-8*(1+.00393*80)
        ri=rho*.0415363/(.002*70e-6)
        ro=rho*.0415363/(.003*70e-6)
        supply=ext/10.8
        path_loss=joint*ip**2*n*(n+1)*(2*n+1)/6
        bus=(ext+path_loss+drop*supply+supply*supply*ro)/eff
        heat=bus*(1-eff)
        usable=ext<=75 and bus<=60 and sh<=12 and sn<=2 and voltage-supply*ro>=10.8
        data.append([n,stage,eff,drop,joint,round(sh,3),round(sn,3),round(ext,3),round(supply,3),round(voltage-supply*ro,3),
                     round(path_loss,3),round(bus,3),round(heat,3),round((bus/46)**2*ri+supply**2*ro,3),int(usable),'HOLD'])
    save('Trunk.csv','Stations Mode Eff OR_V Joint_ohm Head_W Each_W Total12_W I_10p8_A Tail_V Joint_W Bus_W Brick_heat_W Carrier_copper_W Targets_met Release',data)
    assert not any(q[-2] for q in data)
    data=[]
    for v,stall,iq in itertools.product((10.4,11,24,31.5),(1,2,3),(.03,.075)):
        load=(.23*stall+.2)*12
        ip=load/(.8*v)+iq
        data.append([v,stall,iq,load,round(ip,4),round(ip*v,3),int(ip<.8),'HOLD'])
    save('Battery.csv','Loaded_V Fan_multiplier IQ_A Output_W Post_A Input_W Below_legacy_0p8 Release',data)
    print('Active compact normal',round(head+3*node,3),'W before path and run converter')
def logic():
    faults='service_weld run_reverse P3 P4 CAN_backfeed power_dead V5loss V3loss monitor_dead OV_A_dead OV_B_dead ADC_stale shorted_stop trigger_stuck'.split()
    rows=[]
    for pair in itertools.chain([()],itertools.combinations(faults,1),itertools.combinations(faults,2)):
        tripped=False
        for i,s in enumerate(('dead','service bias','inspection','transfer','preload proof','demand hypothesis','loss','recover without reset')):
            untrusted=bool(pair) and i>=6
            if untrusted:tripped=True
            power=i>=1 and not (i==6 and any(z in pair for z in ('P3','P4','power_dead')))
            service_open=i>=4 and not (i==6 and 'service_weld' in pair)
            pg=power and not untrusted
            ready=pg and service_open and i>=5 and not tripped
            assert not ready or i==5 or not pair
            rows.append(['+'.join(pair) or 'healthy',s,int(power),int(service_open),int(pg),int(tripped),int(ready),0])
    save('Sequence.csv','Injection State Bias_visible Service_open Hypothetical_independent_detector_ok Latched_stop Model_ready Installed_authority',rows)
if __name__=='__main__':
    static();p=loads();stores(p);system(p);logic()
