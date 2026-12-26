"""Leadframe contract, installed pad checks and conditional component losses."""
from pathlib import Path
from itertools import product
from math import sqrt
from run import ROOT,LIMITS,read,save

D=Path(__file__).parent

def valid(wires, upstream):
    # Independent test fixture port contract, including strict polarity.
    nets=['RAW_IN','POST_KP','BAT_RAW','POST_KN','OUT_AN','OUT_KP','OUT_K','OUT_KN']
    return (len(wires)==8 and not upstream and all(
        w['Net']==net and w['Port']==f'X{8501+i}' and w['Pin']==str(i%4+1)
        and w['Shunt']==('R8400' if i<4 else 'R502') for i,(w,net) in enumerate(zip(wires,nets))))


def study():
    ext=read(LIMITS/'Wiring/Endpoints.csv')
    assert valid(ext,[])
    for i,j in [(1,3),(5,7),(0,1)]:
        bad=[dict(r) for r in ext]
        bad[i]['Net'],bad[j]['Net']=bad[j]['Net'],bad[i]['Net']
        assert not valid(bad,[])
    assert not valid(ext,['U8103.1'])
    pins=read(ROOT/'l32/electrical/intended_nets.csv')
    raw=[r['Ref']+'.'+r['Pin'] for r in pins if r['Net']=='BAT_RAW']
    raw.remove('K8101.2')
    assert set(raw)==set('U8103.1 R305.1 Q401.1 U402.1 U403.1 TP401.1 TP3301.3'.split())
    nets={(r['PCB'],r['Signal']):r['Pins'].split() for r in read(ROOT/'consolidation/review/Nets.csv')}
    rows=[]
    for i,r in enumerate(ext):
        x,y,z=[(0,0,-17),(0,8,-1),(0,0,17),(0,8,1)][i%4]
        if i in (1,3,5,7):
            assert r['Endpoint'].split()[1]+'.1' in nets['Control',r['Net']]
        dest=raw if r['Net']=='BAT_RAW' else [r['Endpoint']]
        dest=['V5 regulator input TBD (old M08 U8103 removed)' if d=='U8103.1' else d for d in dest]
        for endpoint in dest:
            rows.append(dict(ref=r['Shunt'],pin=r['Pin'],terminal=['I2','E2','I1','E1'][i%4],
                         port=r['Port'],net=r['Net'],destination=endpoint,
                         local_x_mm=x,local_y_mm=y,local_z_mm=z))
    for a,net,end,p in [(1,'LV_FAST','Q562.5 and R8210.1','I2'),(2,'CSB1','J566.1','E2'),
                       (3,'CSA1','J567.1','E1'),(4,'L_IN','J562.1 and R8211.1','I1')]:
        assert set(end.split(' and ')+['R501.'+str(a)])<=set(nets['Control',net])
        rows.append(dict(ref='R501',pin=a,terminal=p,port='Control',net=net,destination=end,
                     local_x_mm='',local_y_mm='',local_z_mm=''))
    pcb=(LIMITS/'Control/Control.kicad_pcb').read_text().split('WSK2512_6332Metric_T1.19mm"')[1]
    assert pcb.count('(size 1.4 0.76)')==2 and pcb.count('(size 2.29 2.03)')==2
    save(D/'Terminals.csv', rows)
    stress=[]
    for ref,t,i in product(['R8400','R501','R502'],(25,70,100,125),(5,10,12,14,20,27)):
        R,ppm=(.005,35) if ref=='R501' else (.002,250)
        drift=.005+ppm*1e-6*(t-25)
        ohm=R*(1+drift)
        watts=min(1,(170-t)/100)
        stress.append(dict(ref=ref,ambient_C=t,rms_or_pulse_A=i,max_error_pct=drift*100,
                           upper_mV=ohm*i*1e3,heat_W=i*i*ohm,derated_W=watts,
                           intercept_A=sqrt(watts/ohm),pulse_100us_mJ=i*i*ohm*.1,
                           energy_70A2s_mJ=70*ohm*1e3,
                           max_ESL_error_mV_at_1A_per_us=5))
    save(D/'Duty.csv',stress)
    parallel=[]
    for r1,r2,p1,p2 in product((.00995,.01005),(.00995,.01005),(0,.0005),(0,.0005)):
        fraction=(r2+p2)/(r1+p1+r2+p2)
        transfer=(r1*fraction+r2*(1-fraction))/2
        parallel.append(dict(Ra_mohm=r1*1000,Rb_mohm=r2*1000,copperA_mohm=p1*1000,
                      copperB_mohm=p2*1000,fraction_A=fraction,
                      worst_element_W_at_12A=max(r1*fraction**2,r2*(1-fraction)**2)*144,
                      one_pickup_error_pct=100*(r1*fraction/.005-1),
                      buffered_mean_error_pct=100*(transfer/.005-1)))
    save(D/'Parallel.csv',parallel)
