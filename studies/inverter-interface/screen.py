#!/usr/bin/python3
"""Dry 120 V captive US inverter study. Diagnostic state only. No operating profiles."""
from pathlib import Path
import math,csv,itertools
D=Path(__file__).resolve().parent
R=D.parents[1]
def save(name,h,data):
    with (D/name).open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(h.split());w.writerows(data)
def ratings():
    electrical=[];loss=[];charge=[]
    for model,w,bank,esr,peak in [('NTS-450-148US',450,.032,.00553,900),('NTS-1700-148US',1500,.120,.003,3000)]:
        for ac in [100,200,300,w,peak]:
            for v,e,pf in itertools.product([46,48,50],[.80,.91],[.7,1.]):
                dc=ac/e;i=dc/v
                # Single-phase sinusoid. PF changes both ripple magnitude and current crest. No negative power admission.
                ripple=dc/pf
                capI=ripple/v/math.sqrt(2)
                z=-v*v/dc
                droop=ripple/(2*math.pi*120*bank*v)
                electrical.append([model,ac,pf,v,e,round(ac/pf,3),round(ac/pf/120,4),round(i,4),round((dc+ripple)/v,4),round(z,4),round(capI,4),round(droop,4),
                                   int(ac in (100,200,300) or ac==1500),0])
        # Separate first millisecond demand and full-cycle. Worst starting phase by integration.
        for t,aux,actualC in itertools.product([.1,.5,1,1.5,2,4,1000/60],[103,125],[bank,bank*.8]):
            p=w/.8
            s=t/1000
            E=(p+aux)*s+2*p*abs(math.sin(math.pi*120*s))/(math.tau*120)
            sq=47.52**2-2*E/actualC
            low=math.sqrt(sq)-esr*(2*p+aux)/46 if sq>0 else 0
            loss.append([model,t,aux,round(actualC*1000,3),round(E,5),round(low,5),int(low>=46),'HOLD'])
        for c,r,leak in itertools.product((.2,1,4,8),(95,105),(0,.001,.005,.012)):
            # 0.2 V is a sensitivity, not a released close criterion.
            final=r*leak
            time=math.inf if final>=.2 else c*r*math.log((52.5-final)/(.2-final))
            charge.append([model,c,r,leak*1000,round(52.5/r,5),round(52.5**2/r,5),round(.5*c*1e-3*52.5**2,5),round(time,3),'HOLD'])
    save('Demand.csv','Model AC_W PF Bus_V Eff VA Arms DCmean_A DCpeak_A Incremental_ohm I120rms_A V120peak_V Listed_step Allowed_W',electrical)
    save('Loss.csv','Model Cut_ms Fixed_W Cmin_mF Demand_J Vprobe Above46 Release',loss)
    save('Start.csv','Model C_mF R_ohm Leak_mA Initial_A Initial_W C_J Tail_ms Release',charge)
    print('1 ms analogue',*[q for q in loss if q[1]==1 and q[2]==103 and q[3] in (32,120)])
def identity():
    ids=[];settings=[]
    for body,requested,profile,blank,pod,seat,lock,proof in itertools.product(('C','X'),('C','X','?'),('C','X','?'),*[range(2)]*5):
        rightbank=(blank and not pod) if body=='C' else (pod and not blank)
        ok=body==requested==profile and rightbank and seat and lock and proof
        ids.append([body,requested,profile,blank,pod,seat,lock,proof,int(ok),0])
    assert len([x for x in ids if x[-2]])==2
    save('Identity.csv','Body ID Contactor_ID Blank Pod Seat Lock Bank_proof Profile_match Authorization',ids)
    steps=(0,100,200,300,600,900,1200,1260,1380,1500)
    # Four-wire sense of the physical one-hot relay bank, returns encoded step and complement.
    for body in 'CX':
        for command,readback,bad in itertools.product(steps+(450,),steps,('clean','stale','open','bridge','moving','wrong_complement')):
            supported=command in (steps[:4] if body=='C' else steps)
            index=steps.index(readback)
            relay_mask=1<<index
            word=(index<<4)|(15^index)
            if bad=='open':relay_mask=0
            if bad=='bridge':relay_mask|=1<<((index+1)%10)
            if bad=='wrong_complement':word^=1
            valid=(relay_mask.bit_count()==1 and word>>4==((word&15)^15)==relay_mask.bit_length()-1 and
                bad not in ('stale','moving') and readback==command and supported)
            settings.append([body,command,readback,bad,hex(relay_mask),hex(word),int(valid),0])
    assert not any(q[-2] for q in settings if q[1]==450 or q[3]!='clean' or q[1]!=q[2])
    save('Echo.csv','Body Command_W Measured_W Condition Selector_mask Echo Diagnostic_match Authorized_W',settings)
    print('ID probes',len(ids),'selector probes',len(settings))
def mapping():
    out=[]
    for q in csv.DictReader((R/'studies/controller-architecture/Mating.csv').open()):
        j=q['Ref']
        if j=='J106':continue
        p=q['Pin']
        if j=='J404':
            i=(int(p)-1)//2
            role=['dry A permit','dry B permit','mirror A','mirror B','line pulse','limiter healthy','inverter key','contactor key','limit request','physical echo','dead load','manual reset'][i]
            flow='head to appliance' if i in [0,1,8,11] else 'appliance to head'
            release='open all cuts on loss' if i!=11 else 'no latch cleared'
        else:
            role,flow,release={'J401':('shrouded DC','head to inverter','prove both poles dead'),
              'J402':('remote operational NC','local only','open can start'),
              'J403':('expansion status option','local only','absent compact'),
              'J405':('isolated monitor only','head to appliance','remove both grants'),
              'J406':('expansion only','cold link','locked blank compact')}[j]
        out.append([j,p,q['Net'],role,flow,release,'functional only','HOLD'])
    save('Common.csv','Ref Pin Net Function Flow Lost Cavity Release',out)
if __name__=='__main__':ratings();identity();mapping()
