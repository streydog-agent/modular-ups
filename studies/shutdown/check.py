#!/usr/bin/python3
"""I1 interval and fault screens. All outputs locked. No hardware dependencies."""
from pathlib import Path
import csv,math,itertools
D=Path(__file__).resolve().parent
R=D.parents[1]
def rows(path):
    with (R/path).open() as f:return list(csv.DictReader(f))
def save(path,h,data):
    with (D/path).open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(h.split());w.writerows(data)
def decoder():
    old=rows('studies/controller-architecture/Codes.csv')
    misses=[x for x in old if x['Case']=='nominal' and x['Valid_ideal']=='False']
    assert len(misses)==6
    tests=[];selected=[]
    for loop,z,other,ro,test_r,rl,rh in [('DOCK',3320,2200,1930,7500,221000,182000),('HEALTH',2200,3320,1000,4020,143000,113000)]:
        # Bound reference plus independent divider, comparator offset and hysteresis, flash and board bias.
        def level(upper,r):
            a=1 if upper else -1
            b=1e5*(1+a*.001)
            return 2.5*(1+a*.0025)*b/(b+r*(1-a*.001))+a*.0095
        lo=(level(False,rl),level(True,rl))
        hi=(level(False,rh),level(True,rh))
        for label,r,challenge,leakage,series in [
            ('nominal',z,False,1e6,15),('other code',other,False,1e6,15),('challenge',z,True,1e6,15),
            ('short',0,False,1e6,15),('open',math.inf,False,1e6,15),
            ('wet 20k',z,False,2e4,15),('high R joint',z,False,1e6,300),('bridge correct code',z,False,1e6,15)]:
            vs=[];isrc=[];vl=[]
            for s,offset,rs,rr,load,leak,wire,sh in itertools.product((-1,1),repeat=8):
                iset=10e-6*(1+.02*s)
                output=ro*(1+.001*rr)
                if challenge:output=1/(1/output+1/(test_r*(1+.001*rr)+(wire+1)*2.5))
                i=iset+(iset*200e3*(1+.001*rs)+offset*.007)/output
                isrc.append(i)
                equiv=r*(1+.01*load)+(series if wire==1 else 0)
                # 400k burden and optional shunt. Open compliance loss cannot be mistaken for a guaranteed DC response.
                conduct=1/(400e3*(1+.001*sh))+(1/leakage if leak<0 else 0)
                if loop=='DOCK':conduct+=1/(82500*(1+.001*sh))
                v=i/(conduct+1/equiv) if equiv else 0
                vl.append(v)
                for a in (-1,1):vs.append(v*(1+.001*a)/(4-.002*a))
            accept=min(vs)>lo[1] and max(vs)<hi[0]
            reject=max(vs)<lo[0] or min(vs)>hi[1]
            band='inside' if accept else 'outside' if reject else 'ambiguous'
            detail='bounded DC' if max(vl)+2.05+2<=10.8 else 'compliance or open. physical response required'
            tests.append([loop,label,len(vs),round(1e3*min(isrc),5),round(1e3*max(isrc),5),
                          *[round(v,6) for v in [min(vl),max(vl),min(vs),max(vs),*lo,*hi]],band,detail,'HOLD'])
            if label=='nominal':
                assert accept and min(isrc)>1e-3,(loop,tests[-1])
                selected.append((loop,min(vs)-lo[1],hi[0]-max(vs)))
            if label in ('short','other code','challenge'):assert reject
            if label=='bridge correct code':assert accept
    save('Windows.csv','Loop Case Corners Imin_mA Imax_mA Ideal_terminal_lo_V Ideal_terminal_hi_V Ideal_sense_lo_V Ideal_sense_hi_V Lo_min Lo_max Hi_min Hi_max Band Compliance Status',tests)
    save('Recovered.csv','Loop Temp_C Old_current_offset Old_V Revised_min_low_mV Revised_min_high_mV Scope',
        [[r['Loop'],r['Temp_C'],r['Current_offset'],r['Voltage_V'],*[round(1000*v,3) for v in dict((n,(a,b)) for n,a,b in selected)[r['Loop']]],'replacement part tolerances only'] for r in misses])
    print('Rejected 6 R0 corners. Revised comparator margins in V',selected)
def state():
    # Latch relations as drawn, evaluated after propagation. Consent held across loss is never a new edge.
    cases=[];unsafe=0
    for lost,mux,lie,driver,reset,consent in itertools.product(('FEED','INV'),range(4),range(4),range(4),(0,1),(0,1)):
        bit=1 if lost=='FEED' else 2
        prior=bool(mux&bit)
        lanes=[]
        for i in (0,1):
            local_truth=bool(lie&(1<<i))
            # Master protection in each channel independently verifies both FEED and INV.
            pickup=local_truth  # initial pickup true, async clear on !ok
            history=True        # Q held until physically proved cold reset
            arm=not history or local_truth
            returned=pickup and arm  # no subsequent qualified release or start
            lanes.append((prior and returned) or bool(driver&(1<<i)))
        exposed=all(lanes)
        if exposed:unsafe+=1
        assert not exposed or (driver==3 or prior and (lie|driver)==3)
        cases.append([lost,mux,lie,driver,reset,consent,int(prior),*map(int,lanes),int(exposed),0])
    save('Mux.csv','Loss Mux_stuck_mask False_witness_mask Cut_short_mask Reset_held Consent_held R0_prelink Lane_A Lane_B Both_faulted Installed_permission',cases)
    assert all(not r[-2] for r in cases if r[2]==0 and r[3]!=3)
    # Full trace, including repeated CPU requests after clearing the original hardware event.
    events=['P1','P2','P3','P4','clock','CAN stale','PACK_OC','WD dead','STOP','rail A','rail B','open Kelvin','dead stimulus',
            'stuck reset','wrong pod','profile stale','reverse current','shield backfeed','loss of flow','pilot','OVP A','OVP B','starter weld']
    trace=[]
    for incident in events:
        for lost in (0,1):
            latched=[True,True];history=True
            for t,phase in enumerate(['prior active hypothesis','event','physical signal restored','PWM burst','held reset','dead proof failed','release all','cold proof reset']):
                active_fault=t==1
                for lane in range(2):
                    clear=active_fault or (lost and t in (1,2)) or (t==5)
                    if clear:latched[lane]=False
                if t==7:history=False
                permit=all(latched)
                assert t==0 or not permit
                trace.append([incident,lost,t,phase,int(t==3),int(t==4),int(history),int(permit),0])
    save('Recovery.csv','Event Bias_loss Step State PWM_request Held_reset Retained_history Diagnostic_prelink Installed_permission',trace)
    print('Mux states',len(cases),'adverse combinations exposed',unsafe,'recovery states',len(trace))
def dead():
    names=['vA','vB','ip','in','time','mirror','isolation','stim','second_read','power','guard']
    truth=[]
    for mask in range(1<<len(names)):
        valid=[bool(mask&(1<<k)) for k in range(len(names))]
        proof=all(valid)
        truth.append([mask,*map(int,valid),int(proof),0])
    assert sum(q[-2] for q in truth)==1
    save('DeadTruth.csv','Mask '+' '.join(names)+' Eligible_for_review Physical_release',truth)
    decay=[]
    for net,c,r,v in [('CAP_P',.0011476,1e4,52.5),('HV_LOCAL',.0011476,1e4,52.5),
         ('each can',.00816,1e3,51),('head',.050,220,51),('pod',.110,100,51),
         ('TAP12',.01692,10000/3,13.2),('OV rail',.00264,10000,13.2),('HOLD12',.03384,10000/6,13.2)]:
        for bias in (0,5e-6,50e-6,1e-3):
            Rmax=r*1.01;asym=bias*Rmax
            sec=math.inf if asym>=.5 else c*Rmax*math.log((v-asym)/(.5-asym))
            decay.append([net,c,r,bias*1e6,round(asym,5),round(sec,4),round(.5*c*v*v,5),int(sec<60),'LOCKED'])
    save('Discharge.csv','Island Cmax_F R_ohm Feed_uA Vfinal Time_0p5_s Initial_J Under60 Access',decay)
def timing():
    incidents=rows('consolidation/phase/Incidents.csv')
    clock=max(float(x['logic_only_to_PWM_DRV_low_ns']) for x in incidents)/1000
    results=[]
    for tag,limit,d,s,a,reserve in [
        ('clock best study logic',100,clock,20,30,20),('pulse missing 2kHz',100,500,20,30,20),
        ('pulse missing 3kHz',100,333.333,20,30,20),('source loss electronic goals',1000,100,100,600,200),
        ('relay sensitivity',1000,100,100,4000,200),('AC full-cycle detection',1000,16666.667,100,600,200),
        ('local A or B goal',2,.65,.20,.80,.35),('slow local path',2,1.25,.25,1.5,.35)]:
        tot=d+s+a+reserve
        results.append([tag,limit,d,s,a,reserve,round(tot,4),round(limit-tot,4),'no physical credit'])
    save('Timing.csv','Event Limit_us Detect_us Signal_us Actuator_us Reserve_us Sum_us Margin_us Evidence',results)
    assert clock<=30
    print('Worst simulated clock logic',clock,'us')
if __name__=='__main__':decoder();state();dead();timing()
