"""Non-electrical changes and one-dimensional thermal sensitivities, review only."""
from pathlib import Path
from collections import Counter
import csv,math
D=Path(__file__).resolve().parents[1]/'reports'
def rows(path):
    with open(path) as f:return list(csv.DictReader(f))
def save(name,header,records):
    with open(D/(name+'.csv'),'w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split()+['status']);w.writerows([*r,'HOLD'] for r in records)

def reports():
    calls=Counter(r['item'] for r in rows(D/'Source.csv') if r['key'].startswith('MP_') and r['item'])
    catalog={
        'L501':'AGP2923-103KL phase 1','L502':'AGP2923-103KL phase 2',
        'A1':'0.20 thermal structural floor bond','P1':'6061 hollow heat pedestal',
        'P2':'0.80 dielectric thermal bed','P3':'PEEK side stay with bonded overlaps',
        'P4':'PEEK terminal yoke 1.50','P5':'cured jacket saddle','P6':'cured L_IN anchor',
        'A2':'no-paste contact bond volume','A3':'slotted blade joint fill',
        'I1':'conformal jacket per formed blank incl 0.15 face',
        'M06':'insulated PGND envelope with new bends',
        'T1':'Cu shoe and upstand 0.70 floor','T2':'0.20 compliant collector interface',
        'T3':'0.45 lower dielectric gap pad','T4':'0.45 upper dielectric gap pad',
        'T5':'6061 bridge','T6':'0.20 bridge bond','T7':'PEEK bridge skirt',
        **{r['start']:'0.30 Cu formed strip to '+r['end'] for r in rows(D/'Formed.csv')}}
    assert set(calls)==set(catalog),(calls,catalog)
    delta=[]
    for k,label in catalog.items():
        scope='included in magnetics' if k in ['L501','L502'] else 'RFQ open'
        delta.append([k,'replace' if k in ('M06','J551') else 'new',label,calls[k],3*calls[k],scope])
    for k,n,t in [('CP-L501',1,'E55 custom magnetic assembly'),('S27',1,'E55 base shoe'),('S26',2,'removed TO220 MOSFET TIM only'),
                  ('L551',1,'obsolete SW1 tab exit'),('M05',1,'former SW1 extension'),('M08',1,'former L_IN return'),
                  ('F562A',1,'former L501 access foot'),('F562',1,'former Control bond')]:
        delta.append([k,'retire from DP1',t,-n,-3*n,'no new order'])
    save('Delta','ID change scope occurrences_source occurrences_kit cost_scope',delta)
    # Exact outer projection and sensitivity dimensions inherited from K01.
    output=[]
    for file,key in [('Case','configuration'),('RedlineCase','study')]:
        for p in rows(D.parent/'kit/reference'/(file+'.csv')):
            if p[key].startswith(('Mixed','Shelf')):continue
            w,d,h=[float(p[a]) for a in ('width','depth','height')]
            lit=w*d*h/1e6
            assert abs(float(p['litres'])-lit)<1e-6
            output.append([p[key],w,d,h,round(lit,8),round(20-lit,8),'reject' if lit>=20 else 'under'])
    save('Case','case width depth height litres margin_L volume',output)
    # One isolated heat path at a time. Inputs in mm, W/m.K. No measured performance.
    t,=[q for q in rows(D.parents[1]/'verification/analysis/Thermal.csv') if q['nom_uH']=='10' and q['post_V']=='24'
        and q['DC_target_W']=='240' and q['contact']=='clean' and q['stress']=='high']
    cases=[]
    def calc(variant,length,area,k):return [variant,length,round(area,6),k,length*1000/(area*k)]
    def node(variant,k):return [variant,'','','',k]
    def test(name,p,limit,steps):
        resistance=sum(s[-1] for s in steps)
        budget=(limit-60)/p
        cases.extend([[name,*s[:-1],round(s[-1],6),round(resistance,6),round(p,6),round(60+p*resistance,4),
                       round(budget-resistance,5)] for s in steps])
    test('either reactor',float(t['coil_each_W']),100,[
        calc('dielectric bed',.8,15*25,3),calc('6061 pedestal minimum webs',30.5,6*25,167),
        calc('floor bond',.2,15*25,2)])
    hot=float(t['switch_each_W'])+float(t['low_FET_cond_each_W'])
    test('low side upper only',hot,125,[node('junction to top allocation',20),
        calc('top TIM',.45,4.3*4,3),calc('6061 bridge over pad width',4.5,4.3*4,167),
        calc('roof bond over pad width',.2,4.3*4,2)])
    for ref,x in [('Q602',13.5),('Q502',30.5)]:
        test(ref+' lower only',hot,125,[node('junction to bottom allocation',.8),
            calc('bottom TIM',.45,4.9*5.4,3),calc('lateral copper',x-7.35,.70*5.6,385),
            calc('collector upstand',8.35,1.6*5.6,385),calc('dry collector interface',.2,1.6*5.6,3)])
    for d in ('D503','D504'):
        test(d,float(t[d+'_W']),125,[calc('retained S26 effective',1,120,3)])
    save('Conduction','path element length_mm area_mm2 k_W_mK element_K_W sum_K_W heat_W at_60C_base_C spare_K_W',cases)
    # Lead movement and housing corner trials are deliberately independent.
    trial=[]
    for p in rows(D/'Registration.csv'):
        for k,g in [('X',float(p['X_inset'])),('Y',float(p['Y_inset']))]:
            trial.append([p['part']+'.'+p['pin'],k,g,.45,round(g-.45,5)])
    trial.extend([['AGP depth','half pocket',(27.8-26.92)/2,.51/2,.185],
                  ['AGP width','half pocket',(17-16.97)/2,0.1,-.085],
                  ['AGP reach','after yoke + jacket + Cu',3.3-1.5-.15-.3,.5,.85],
                  ['AGP reach','above nominal lip',3.3-1.5-.15-.3-.5,.5,.35],
                  ['pad upper','compression room at 0.55 free',.55-.45,.15,-.05],
                  ['bed','compression room at 1.00 free',1-.8,.51,-.31]])
    save('Stacks','part dimension nominal_mm adverse_mm residual_mm',[[q,d,round(m,6),a,r] for q,d,m,a,r in trial])
if __name__=='__main__':reports()
