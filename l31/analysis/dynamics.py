"""L3.1 offline component screens only. Units in SI. No hardware authorization."""
import csv, math, itertools
from pathlib import Path
import numpy as np
OUT=Path(__file__).resolve().parent
def emit(stem,keys,table):
    with (OUT/(stem+'.csv')).open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(keys.split('|'))
        for row in table:w.writerow([round(x,7) if isinstance(x,(float,np.floating)) else x for x in row])
banks=[('Compact',6,.032,.050),('Upgrade',20,.120,.160)]
def charging():
    table=[];bleeds=[]; ripple=[]
    for mode,n,cmin,cmax in banks:
        for cap in [cmin,cmax,.180]:
            for leak_ma in [0,1,3,4,2.21*n]:
                r=22.22; C=cap; v=32; drop=r*leak_ma/1000
                true_limit=min(.100,.0045*21.78)-.020
                time=r*C*math.log((v-drop)/(true_limit-drop))+.1 if drop<true_limit else math.inf
                table.append([mode,n,1e3*C,leak_ma,1e3*drop,1e3*true_limit,time,'inside' if time<=32 else 'deny'])
            for r in [330,363]:
                V=51*math.exp(-60/(r*cap))
                bleeds.append([mode,1e3*cap,r,.5*cap*51**2,V,.5*cap*V*V,r*cap*math.log(51/5),r*cap*math.log(51/.5)])
        for load in ([100,200,300,450] if n==6 else [300,900,1200,1380,1500]):
            for mean in [47.52,48.,48.48]:
                freq=120; current=load/.80/mean
                # Individual LLS dissipation factor at 20 C, catalogue tolerance floor
                r_esr=.20/(2*math.pi*freq*.0068*.80*n)
                for r in [.002,r_esr]:
                    amp=current*math.hypot(r,1/(2*math.pi*freq*cmin))
                    ripple.append([mode,load,cmin*1000,mean,1000*r,current/math.sqrt(2)/n,amp*2,mean+amp,mean-amp,mean+amp<48.90 and amp*2<=1.20 and mean-amp>=46])
    emit('Precharge','Bank|Can count|Reachable mF|Assumed total drain mA|Final drop mV|Allowed true mV|Completion s|32 s screen',table)
    emit('Residual','Bank|mF|Discharge ohm|Initial J|V at 60 s|J at 60 s|s to 5 V|s to 0.5 V',bleeds)
    emit('Ripple','Bank|AC W|Minimum mF|Mean V|ESR mOhm|A rms per can ideal sharing|V pp|Peak V|Trough V|Below pickup and ripple limit',ripple)
    assert all(r[-1]=='deny' for r in table if r[3]>=4)
    assert all(r[-1]=='inside' for r in table if r[3]<=1)
    print('Precharge at 180 mF, 1 mA',table[11][-2],'s. Ripple and stored energy exported.')
def step(cap,load,delay,supply,esr,phases=48,dt=25e-6):
    # Initial 47.52 V. First response after delay. No brake and no closed-loop controller assumption.
    # Integrate exact pulsating AC energy and stepwise source work.
    phi=2*math.pi*np.arange(phases)/phases
    w=2*math.pi*120
    t=np.arange(0,.1000001,dt)[:,None]
    delivered=100*t+(supply-100)*np.maximum(0,t-delay)
    consumed=100*t+load/.80*(t+(np.sin(w*t+phi)-np.sin(phi))/w)
    e=.5*cap*47.52**2+delivered-consumed
    vc=np.sqrt(2*np.maximum(e,0)/cap)
    p=load/.8*(1+np.cos(w*t+phi))-(supply-100)*(t>=delay)
    # Approximate ESR using the voltage floor for discharging current.
    v=vc-esr*np.maximum(0,p)/46
    # Stop each trajectory when stored energy returns to its initial value.
    sample=np.arange(len(t))[:,None]
    recover=(sample>0)&(e>=e[0])
    first=np.where(recover.any(axis=0),recover.argmax(axis=0),len(t))
    active=sample<=first
    minv=np.min(np.where(active,v,1e6),axis=0)
    return minv.min(),int((minv<46).sum()),max(first)*dt*1000 if first.max()<len(t) else 'over 100'
def dynamics():
    table=[]; rej=[]; check=[]
    for mode,n,clo,chi in banks:
        for load,supply in ([(100,563.904),(200,563.904),(300,563.904),(450,751.872)] if n==6 else [(300,563.904),(1200,2194.45),(1500,2194.45)]):
            demand=100+load/.8
            for C,lag in itertools.product((clo,chi),(.001,.003,.005,.010)):
                esr=.20/(2*math.pi*120*.0068*.8*n)
                low,fail,t=step(C,load,lag,supply,esr)
                recharge=.5*C*(47.52**2-46**2)/(supply-demand)*1e3
                table.append([mode,load,supply,C*1000,esr*1e3,lag*1000,low,fail,t,recharge,fail==0 and recharge+lag*1e3<=100])
            # Independent 48.9 to 49.8 V rejection window, conservative energy at initial bank minimum.
        for p in ([665,900,2944] if n==6 else [1975,2944]):
            e=.5*clo*(49.8**2-48.9**2)
            rej.append([mode,p,clo*1e3,e,1e6*e/p,48.9**2/.75,100/p*1000])
        for load,supply in [(300,563.904),(1500,2194.45)]:
            if (mode=='Compact')!=(load==300):continue
            normal=step(clo,load,.003,supply,.002)
            fine=step(clo,load,.003,supply,.002,96,12.5e-6)
            check.append([mode,load,normal[0],fine[0],abs(normal[0]-fine[0])])
    emit('Steps','Bank|AC W|Source W|mF|ESR mOhm|Delay ms|Worst V|Phases below 46 of 48|Last return ms|46 V recovery ms ideal mean|Lower screen only',table)
    emit('Rejection','Bank|Residual W|Min mF|J window|Ideal window us|Brake W at 48.9 V|100 J divided by residual ms',rej)
    emit('Convergence','Bank|AC W|Coarse V|Fine V|Absolute difference V',check)
    for r in table:
        if r[5]==3 and r[3] in [32,120]:print(r)
    assert min(a[6] for a in table)<46 and max(a[6] for a in table)>46
    assert max(a[-1] for a in check)<.02

def thermal():
    # Three equally spaced heat nodes plus links to ambient, with sensitivity to a hot controller.
    # Each node includes a module body. Its own stage-to-case rise is added separately.
    results=[];trips=[]
    for condition,air,wall,ambient in [('spread',18.,2.2,30.),('still',9.,4.,30.),('blocked',5.,8.,35.)]:
        for rated,eta in itertools.product((100.,150.,200.,225.),(.88,.92,.95)):
            loss=rated*(1/eta-1)
            for hot_head in (0.,15.):
                g=air*.02947+1/wall
                k=.16 # assumed coupling W/K between adjacent sources
                # A neighboring hotter controller contributes through the left interface.
                G=np.array([[g+2*k,-k,0],[-k,g+2*k,-k],[0,-k,g+k]])
                w=np.array([loss+1.5+k*hot_head,loss+1.5,loss+1.5])
                rises=np.linalg.solve(G,w)
                assert max(abs(G@rises-w))<1e-9
                results.append([condition,air,wall,ambient,rated,eta,loss,hot_head,1/g,*rises,ambient+rises[1]+.42*loss,max(rises)<30])
    for current,wear,rth,lag in itertools.product([14.48,57.92,64],[.10,.50,1.0],[4,10,20],[2,8]):
        p=current**2*wear/1000; steady=30+p*rth
        # Trial weakest limit 85 C. Reject values without measured gradient and bounded post-trip energy.
        ceiling=85-5-3-7-2-(lag+.1)*p/3
        trips.append([current,wear,rth,lag,p,steady,ceiling,steady>=ceiling])
    emit('Middle','Case|Roof W per m2 K|Other case path K per W|Ambient C|Stage W|Efficiency|Stage loss W|Head rise K|Combined path K per W|First K|Middle K|Last K|Middle stage C|All case rise under 30 K',results)
    emit('Trip','Through A|Pole mOhm|Thermal K per W|Sensor lag s|Loss W|Steady pole C|Illustrative sensor ceiling C|Requires action',trips)
    for r in results:
        if r[4]==200 and r[5]==.88 and r[7]==15:print(r[0],r[10],r[12])
    assert any(r[-1] for r in results) and not all(r[-1] for r in results)
if __name__=='__main__':
    charging()
    dynamics()
    thermal()
