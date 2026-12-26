#!/usr/bin/python3
"""Adversarial structural screens, including non-observable faults."""
from check import *
def live():
    q=[]
    for sig,leg in itertools.product(('intact','broken high arm','short to return'),('normal','test')):
        values=[];trips=[]
        for a,b,c,d,e,f,g,h,i in itertools.product((-1,1),repeat=9):
            r1=499e3*(1+.001*a);r2=499e3*(1+.001*b);r3=68100*(1+.001*c)
            rt=3900000*(1+.01*d)
            threshold=2.5*(1+.0025*e)*1000*(1+.001*f)/(137000*(1+.001*g)+1000*(1+.001*f))+.0095*h
            if leg=='normal':
                trips.append(threshold*(r1+r2+r3)/r3 if sig=='intact' else math.inf)
                values.append(0)
            else:
                rparallel=1/(1/(r2+r3)+(1/r1 if sig!='broken high arm' else 0))
                sense=5*(1+.05*i)*rparallel/(rt+rparallel)*r3/(r2+r3)
                values.append(sense);trips.append(threshold)
        q.append([sig,leg,len(values),round(min(values),6),round(max(values),6),round(min(trips),6),round(max(trips),6),
                  'residual at terminals' if leg=='normal' else 'at comparator with terminals grounded',0])
    assert q[0][6]<.5 and q[1][3]>q[1][6]
    save('Challenge.csv','Fault Phase Corners Zero_min_V Zero_max_V Trip_min_V Trip_max_V Basis Authority',q)
    # Uncertainty budget for two-pole low range instrumentation. High-side shunt metering alone is insufficient.
    q=[]
    for mv,u,noise,temp in itertools.product((.2,1,2,5),(1,10,25),(.2,3),(0,5)):
        bound=(u+noise+temp)/mv
        q.append([mv,u,noise,temp,round(bound,3),round(10-bound,3),'HOLD'])
    save('Current.csv','Shunt_mOhm Offset_uV Noise_uV Drift_uV Error_mA Residual_budget_mA Release',q)
def matrix():
    rows=[]
    for i in [1,2]:
        for poles in itertools.combinations(['P1','P2','P3','P4'],i):
            for loc in ('before tee','after tee'):
                for mask in range(4):
                    high='P1' in poles or 'P2' in poles
                    aux='P3' in poles or 'P4' in poles
                    a=high and not mask&1
                    b=aux and not mask&2
                    rows.append(['+'.join(poles),loc,int(high),int(aux),mask,int(a or b),'HOLD' if a or b else 'undetected possible',0])
    save('Opens.csv','Break Location HV_path_lost Bias_path_lost False_good_mask Independent_loss_seen Model Permission',rows)
    out=[]
    for victim,limit,r,impact in [('AUX12',23,.1,'both eFuses may fail together'),('AUX_R',5,.1,'CAN and isolated references displaced'),
        ('CLK5_ISO',5.5,1,'common-master supply collapse'),('CANH/L',12,60,'termination heating, bus proof invalid'),
        ('RUN_A/B',5.5,100,'simultaneous receivers overstressed'),('DOCK',5,3320,'coded tail overheated'),
        ('HEALTH',5,2200,'coded tail overheated'),('HP_DRV and LP_DRV',3.6,1e4,'common ready proof invalid'),
        ('METAL or PE',0,.1,'case rise and accessible current'),('P2',0,.01,'collector short and arc'),
        ('ADC divider input',5.5,1066100,'low power only if series resistance survives')]:
        for v in (32,52.5,66):
            for rsrc in (.02,10,1000):
                current=v/(r+rsrc)
                out.append([victim,v,rsrc,r,limit,round(current,6),round(current*current*r,6),round(current*r,4),
                            int(current*r>limit),impact,'no single-fault credit'])
    save('Bridges.csv','P1_to V Source_ohm Assumed_return_ohm Screen_V Prospective_A Return_W V_at_victim Exceeds Failure Status',out)
    # Stored charge and arc energy over a range, independent of breaker catalogue; no assurance of clamping.
    out=[]
    for bus,i,l,t in itertools.product((48,52.5),(8,20,44,80),(.02,.25,1,5),(.1,.5,2,600)):
        v=bus+l*i/t
        energy=bus*i*t*1e-3+.5*l*i*i*1e-3
        out.append([bus,i,l,t,round(v,4),round(energy,5),int(v>=100),'HOLD'])
    save('Commutation.csv','DC_V A L_uH Stop_us Unclamped_V Upper_rectangular_mJ FET_limit_reached Status',out)
if __name__=='__main__':live();matrix()
