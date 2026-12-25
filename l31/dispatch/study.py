"""Reproduce the offline L3.1 examples. Standard library only."""
import csv,itertools
from dataclasses import replace
from pathlib import Path
from screening import bounds,Study,Station,Source,Proof,solve,transfer,trial
from life import Face,record
from model import evaluate

OUT=Path(__file__).resolve().parent

def write(file,header,rows):
    with open(OUT/(file+'.csv'),'w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split('|'))
        for row in rows:w.writerow([round(v,6) if type(v) is float else v for v in row])

def chain(order,loop=.35,uncertainty=0):
    return Study(tuple(Station('M%02d'%i,Source(24.,24.4) if v=='H' else Source(12.,12.2),loop)
                       for i,v in enumerate(order,1)),uncertainty)

def change(study,**kw):
    return replace(study,nodes=tuple(replace(n,source=replace(n.source,**kw))
                                    if n.source.lo==24 else n for n in study.nodes))

def assumptions(study,step=100,module=450):
    n=len(study.nodes)
    return Proof(enrolled=study.ids,age_ms=((0,0,0),)*n,all_taps_V=(48.,)*n,
                 profile=step,installed=module,echo=step,session_ok=True,
                 all_segment_proofs=((True,)*4,)*n,thermal_W=1500,transient_W=1500,
                 approved_VA=1500,approved_line_A=12.5,manual_reset=True,contacts_open=True,
                 loss_latched=False,isolation_confirmed=True,protection_ok=True,
                 service_ok=True,setting_fresh=True,decay_proved=True)

def transition(model,s):
    pre=solve(model)
    q=solve(model.omit(s))
    # Mixed command upper bound until the departing contribution is gone.
    stale=transfer(model,pre.commands_mA,q.commands_mA)
    isolated=model.omit(s)
    low=tuple(0 if j==s else v for j,v in enumerate(pre.commands_mA,1))
    after=transfer(isolated,low,q.commands_mA)
    assert after.feasible
    return q,stale

def cases():
    hhl=chain('HHL')
    mixed=replace(hhl,nodes=tuple(replace(x,lead_A=i) for x,i in zip(hhl.nodes,(10.,8.,6.))))
    many='H'*12+'LL'
    nodes=chain(many)
    aged=replace(nodes,uncertainty_mV=12,nodes=tuple(replace(n,loop_mohm=.75 if i==0 else .40) for i,n in enumerate(nodes.nodes)))
    return [('One source',chain('H')),('Three matched',chain('HHH')),
            ('Three sag',change(chain('HHH'),lo=21.5)),('Three mixed 10 8 6 A',mixed),
            ('Fourteen nominal',nodes),('Fourteen rebound',change(nodes,hi=26)),
            ('Fourteen first joint aged',aged),('Sixteen matched',chain('H'*16))]

def examples():
    summary=[];cases_out=[];faults=[]
    for key,model in cases():
        p=solve(model)
        losses=[transition(model,s) for s in range(1,len(model.nodes)+1)]
        worst=min(q.useful_W for q,r in losses)
        summary.append([key,len(model.nodes),p.useful_W,p.step(450),p.step(1500),worst,
                        min(q.step(450) for q,r in losses),min(q.step(1500) for q,r in losses),
                        sum(not r.feasible for q,r in losses),0])
        for s,(q,r) in enumerate([(p,p)]+losses):
            cases_out.append([key,s,' '.join(map(str,q.commands_mA)),q.floor_W,q.high_W,
                              q.current_A,q.rise_mV,model.uncertainty_mV,q.path_loss_W,q.useful_W,
                              q.step(450),q.step(1500),r.high_W,r.rise_mV,r.feasible,0])
        base=assumptions(model)
        for seam in range(len(model.nodes)):
            for pole in range(4):
                seams=list(base.all_segment_proofs)
                seams[seam]=tuple(i!=pole for i in range(4))
                result=trial(model,replace(base,all_segment_proofs=tuple(seams)))
                faults.append([key,seam+1,'P'+str(pole+1),result,0])
                assert result=='BREAK'
            for col,(field,age) in enumerate((('command',3),('status',60),('diagnostic',300))):
                ages=list(base.age_ms)
                ages[seam]=tuple(age if col==i else 0 for i in range(3))
                result=trial(model,replace(base,age_ms=tuple(ages)))
                assert result=='STALE'
                faults.append([key,seam+1,field+' age '+str(age)+' ms',result,0])
    write('Scenarios','Condition|Positions|Initial ceiling W|450 option step W|1500 option step W|Least settled after loss W|Worst 450 step W|Worst 1500 step W|Mixed vectors rejected|Authorized W',summary)
    write('Omissions','Condition|Departing position 0 means none|Estimated commands mA|Floor W|High W|Upper A|Rise mV|Added uncertainty mV|Path W|Useful W|450 option step W|1500 option step W|Stale high W|Stale rise mV|Stale upper fits|Authorized W',cases_out)
    write('Faults','Condition|Seam or station|Challenge|Guard result|Authorized W',faults)
    print(*summary,sep='\n')
    print(len(faults),'break and age checks')

def ramp(model,pre,resettled,omitted):
    """Quarter points before and after the isolated zero-current state.
    Conservative lower budget excludes the departing branch from the outset.
    """
    old=pre.commands_mA
    zero=tuple(0 if index==omitted else a for index,a in enumerate(old,1))
    packs=tuple(n.bounds for n in model.nodes)
    held=bounds(model,packs,zero)
    # Each interval spans all asynchronous node advances between these two
    # endpoints. No upper contribution is removed merely on issuing zero.
    high=[]
    for step in range(4):
        active=tuple(c if j!=omitted else (4-step)*c//4 for j,c in enumerate(old,1))
        high.append(bounds(model,packs,active))
    for step in range(1,5):
        reserve=tuple(c+(b-c)*step//4 for c,b in zip(zero,resettled.commands_mA))
        assert all(b>=a for a,b in zip(zero,reserve))
        high.append(bounds(model,packs,reserve))
    assert held.feasible and all(q.feasible for q in high)
    return held,max(q.rise_mV for q in high)

def permutations():
    with open(OUT.parents[1]/'tdr/decisions/Order_check.csv') as f:
        original={r['Head to tail']:r for r in csv.DictReader(f)}
    summary=[];results=[]
    for a,b in itertools.combinations(range(14),2):
        order=''.join('L' if j in (a,b) else 'H' for j in range(14))
        model=chain(order,.40)
        p=solve(model)
        ref=original[order]
        assert abs(float(ref['Command A'])*1000-max(p.commands_mA))<1e-5
        assert abs(float(ref['Rise mV'])-p.rise_mV)<.0000051
        assert abs(float(ref['Base W'])-p.useful_W)<.000501
        worst=1500.;frozen=1500.;stale_fails=0
        for s in range(1,15):
            q,r=transition(model,s)
            earlier=evaluate(order[:s-1]+'-'+order[s:],.4,enforce_path=True)
            assert abs(q.useful_W-earlier['useful_W'])<1e-6
            worst=min(worst,q.useful_W)
            held,ramp_rise=ramp(model,p,q,s)
            frozen=min(frozen,held.useful_W)
            stale_fails+=not r.feasible
            results.append([order,s,q.useful_W,q.step(1500),q.rise_mV,
                            r.current_A,r.high_W,r.rise_mV,r.feasible,held.useful_W,held.step(1500),ramp_rise,0])
        assert abs(worst-float(ref['Worst remaining W']))<.000501
        surviving=p.useful_W==1500 and worst==1500
        assert surviving==bool(int(ref['All omissions at 1500']))
        summary.append([order,p.useful_W,worst,p.useful_W==1500,surviving,stale_fails,frozen,frozen==1500,0])
    assert (len(summary),sum(q[3] for q in summary),sum(q[4] for q in summary))==(91,87,20)
    assert sum(q[7] for q in summary)==6
    assert all(q[7]>200 and q[11]<=200 for q in results)
    write('OrderSummary','Order|Base W|Least post-loss W|Initial 1500|All post-loss 1500|Stale overlap failures|Frozen least post-loss W|All frozen post-loss 1500|Authorized W',summary)
    write('OrderTransfers','Order|Departing position|Resettled useful W|1500 option step W|Resettled rise mV|Mixed high A|Mixed high W|Mixed rise mV|Mixed vector within bounds|Frozen survivors W|Frozen step W|Staged ramp peak rise mV|Authorized W',results)
    print('91 TDR orders and',len(results),'single omissions matched,',sum(q[5] for q in summary),'mixed vector violations before decay')

def wear():
    lines=[]
    for title,contact,pre in [('Count guards',None,0),('Proven clear guards',False,0),('Factory and repair',True,2)]:
        h=Face('H03-J106')
        src=Face('M01-J105A')
        ca=Face('G-A-01','cover')
        cb=Face('G-B-01','cover')
        for i in range(pre):record(h,src,('factory','repair')[i])
        for trip in range(1,101):
            record(h,src,'deployment')
            record(h,cb,'cover',contact)
            record(src,ca,'cover',contact)
            for face in (h,src,ca,cb):
                lines.append([title,trip,face.serial,face.count,face.status(),0])
                if face.status()=='INSPECT':face.inspect()
            if h.status()=='RETIRE':break
    # A fully joined three-source string stays together for normal travel.
    # Inspect each serialized physical face including cap and static seams.
    roster=[(Face('H03-J106'),Face('M01-J105A')),
            (Face('M01-J105B'),Face('M02-J105A')),
            (Face('M02-J105B'),Face('M03-J105A')),
            (Face('M03-J105B'),Face('H04-J107','cap'))]
    guard_a,guard_b=Face('G-A-01','cover'),Face('G-B-01','cover')
    for a,b in roster:
        for _ in range(2):record(a,b,'factory')
    for trip in range(1,50):
        a,b=roster[0]
        record(a,b,'deployment')
        record(a,guard_b,'cover')
        record(b,guard_a,'cover')
        if trip==16:
            for a,b in roster[1:]:record(a,b,'repair')
        for face in [f for pair in roster for f in pair]+[guard_a,guard_b]:
            lines.append(['Joined return case',trip,face.serial,face.count,face.status(),0])
            if face.status()=='INSPECT':face.inspect()
    write('Wear','Scenario|Trip|Serial|Cycles|Required disposition at return|Authorized W',lines)

if __name__=='__main__':
    examples()
    permutations()
    wear()
