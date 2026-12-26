"""Unreleased next-iteration targets. Leave K01 and all purchasing unchanged."""
from clearance import *
def outer():
    current=rows(T/'CaseBudget.csv')
    deflection=[.08,.05,.12,.08,.04,.13,.04,.10,.01,.10,.05]
    assert len(current)==len(deflection)
    budget=[(p['axis'],p['feature'],int(p['count']),float(p['adverse_mm']),v) for p,v in zip(current,deflection)]
    write(T/'RedlineBudget.csv','axis feature count K01_mm proposal_mm subtotal_mm status',
           [[a,k,q,v,g,round(q*g,5),'HOLD'] for a,k,q,v,g in budget])
    delta=[round(sum(q*g for a,k,q,v,g in budget if a==axis),5) for axis in 'XYZ']
    assert delta==[.42,.42,.50]
    size=[314,282,224];gauge=[314.6,282.6,224.6]
    tests=[]
    for name,u,heat in [('conditioned principal limits',0,0),('include instrument uncertainty',.10,0),
                        ('plus 10 K free growth',.10,10),('plus 20 K free growth',.10,20)]:
        lengths=[round((x+d)*(1+70e-6*heat)+u,6) for x,d in zip(size,delta)]
        litres=math.prod(lengths)/1e6
        tests.append([name,u,heat,*lengths,round(litres,9),round(20-litres,9),
                      'within' if all(x<=g+1e-8 for x,g in zip(lengths,gauge)) else 'outside',
                      'under' if litres<20 else 'reject','HOLD'])
    write(T/'RedlineCase.csv','study uncertainty_mm delta_K width depth height litres margin_L gauge volume status',tests)
    print(tests,flush=True)
def targets():
    trial={
     'pilot plus 0.2 support step':(.30,.26,'limit loaded support step to 0.12 and pilot error to 0.14','matched platform'),
     'needed signed connector float':(.75,.62,'require documented usable travel each way after seal preload','new supplier data'),
     'assumed 25 sq mm lead radius':(55,50,'run straight into insulated tee. Require 55 radius at first downstream bend','new exit routing'),
     'S18 jacket tolerance':(.05,.035,'screen radial OD error 0.025 and locate to 0.010','select jacket'),
     'bank OD to rear panel':(.35,.25,'screen OD at most 31.30 including wrap and climate. Keep centre fixed','select cans'),
     'Head sliding shutter to source projection':(1.5,1.20,'wall 0.25 + face 0.15 + guard 0.10 + 2 sockets at 0.20 + 0.30 flex','replay'),
     'Source or head foot in pocket':(.30,.20,'foot 0.05 + wall 0.05 + 0.10 total registration and drift','replay'),
     'Inverter shield to rim':(.50,.41,'radial 0.25 + location 0.04 + shield 0.02 + 0.06 motion + 0.04 rotation','replay'),
     'A02 engaged vs one diameter trial':(5.50,4.45,'6 high A02 and M4 x 10 A03 with existing flange. Gauge actual full threads','new local trial'),
     'Case guide clearance':(.25,.19,'guide 0.06 + wall 0.08 + bow 0.05 under load','replay'),
     'Hinge flex take-up':(7.50,6.47445,'reserve at least 7.50 controlled free take-up across full stroke. Route and strain open','new clip routing')}
    for name,low,high,closedlo,closedhi in [('D17',2.50,2.60,1.90,2.06),('S20 or H20',.585,.615,.44,.46),
                                            ('L01',2.56,2.64,1.90,2.10),('S26',1.24,1.30,.95,1.02)]:
        rule='free %.3f to %.3f and all installed points %.3f to %.3f incl flatness'%(low,high,closedlo,closedhi)
        trial[name+' low squeeze']=(100*(1-closedhi/low),15,rule,'trial squeeze')
        trial[name+' upper squeeze']=(30,100*(1-closedlo/high),rule,'trial squeeze')
    out=[]
    for p in rows(T/'Stacks.csv'):
        name=p['feature']
        if p['screen']=='reject':assert name in trial,name
        if name not in trial:continue
        available,required,rule,kind=trial[name]
        assert available>required
        out.append([name,p['screen'],p['margin'],kind,round(available,6),round(required,6),round(available-required,6),p['unit'],rule,'HOLD'])
    assert len(out)==len(trial)
    write(T/'Redline.csv','feature K01_screen K01_margin study proposed_available proposed_demand arithmetic_margin unit requirement status',out)
def threads():
    parts=hardware([])
    # Preserve foot plane, screw head under-seat and the OEM carrier.
    carrier=[p for p in parts if p.unit=='Inverter'];tests=[];changed=[]
    for p in carrier:
        x,y,z,X,Y,Z=bounds(p.shape)
        if p.part=='A02':
            p.shape=inverter._rounded(x,y,z,X-x,Y-y,6,.30).cut(Part.makeCylinder(2,8,V((X+x)/2,(Y+y)/2,z-1)))
        elif p.part=='A03':
            p.shape=Part.makeCylinder(2,10,V((X+x)/2,(Y+y)/2,z))
        else:continue
        assert p.shape.isValid()
        changed.append(p)
    assert len(changed)==8
    for p in changed:
        clash=0
        for q in carrier:
            if p.uid==q.uid or not positive(bounds(p.shape),bounds(q.shape)):continue
            clash+=max(0,p.shape.common(q.shape).Volume)
        tests.append([p.uid,p.part,*bounds(p.shape),round(clash,6),'reject' if clash>1e-5 else 'nominal clear','HOLD'])
    write(T/'RedlineThreads.csv','location id x0 y0 z0 x1 y1 z1 clash_mm3 screen status',tests)
    print('Thread trial',tests,flush=True)
if __name__=='__main__':
    outer();targets();threads();main(True)
