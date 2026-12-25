"""Design checks only. No controller, control authority, or live source."""
import csv, math, itertools
from pathlib import Path
import numpy as np
here = Path(__file__).resolve().parent
def save(name, rows):
    with (here/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:w.writerow({k:round(float(v),8) if type(v) in (float,np.float64) else v for k,v in row.items()})
def limits():
    rows=[]
    # Independent adverse signs. Include the reference only once per corner.
    for name,ratio in [('peak',.5),('reverse',24.),('rms',8.50),('power',.156)]:
        for v in ([46,47,48,49,50,50.5] if name=='power' else [0]):
            vals=[]
            for t in itertools.product((-1,1),repeat=8):
                ref=2.5*(1+t[0]*.001)
                bias=.1*ref*(1+t[1]*.0005)
                pickup=ref/(1+ratio*(1+t[2]*.0005))+t[3]*.007
                gs=.2*(1+t[4]*.0225)
                off=.0035*t[5]
                k=(1+t[6]*.0005)/48
                if name=='rms':
                    vals.append((pickup+t[5]*.005)/(.25*gs*(1+t[7]*.055)))
                elif name=='power':
                    vals.append(v*(pickup*(1+k)-k*v-bias-off)/gs)
                else:vals.append((pickup-bias-off)/gs)
            rows.append(dict(path=name,terminal_V=v,unit='W' if v else 'A',min_trip=min(vals),max_trip=max(vals)))
    save('Limits',rows)
    # Concave quadratic has its maximum near 47.5 V. Bound directly.
    def pv(t):
        ref=2.5*(1+t[0]*.001)
        bias=.1*ref*(1+t[1]*.0005)
        detect=ref/(1+.156*(1+t[2]*.0005))+t[3]*.007
        gs=.2*(1+t[4]*.0225)
        k=(1+t[6]*.0005)/48
        b=detect*(1+k)-bias-.0035*t[5]
        v=min(50.5,max(46,b/(2*k)))
        return v*(b-k*v)/gs
    hi=max(pv(t) for t in itertools.product((-1,1),repeat=7))
    low=min(r['min_trip'] for r in rows if r['path']=='power')
    print('static min/max W',low,hi)
    assert hi+1.25<240 and low>216+1.25
    assert rows[2]['max_trip']<6 and rows[0]['max_trip']<8
    return rows[:3]
def short():
    # Zero initial current, ideal capacitor into series R/L until first current zero.
    # This is the prospective fault before any interruption, one feed at a time.
    rows=[]
    for node,c,v in [('source_min',.000752,52.5),('source_max',.001128,52.5),('compact',.050,50),('expansion',.160,50)]:
        for r,l in itertools.product([.025,.070,.100],[.1e-6,1e-6]):
            a=r/(2*l); w0=1/math.sqrt(l*c)
            w=math.sqrt(abs(w0*w0-a*a))
            if a<w0:
                tp=math.atan(w/a)/w; t0=math.pi/w
                def i(t):return v/(l*w)*np.exp(-a*t)*np.sin(w*t)
                remain=math.exp(-2*a*t0)
            else:
                tp=math.atanh(w/a)/w; t0=math.inf
                def i(t):return v/(2*l*w)*(np.exp((-a+w)*t)-np.exp((-a-w)*t))
                remain=0.
            en=.5*c*v**2
            ts=np.linspace(0,min(t0,.005),20001)
            acc=np.cumsum((i(ts)[1:]**2+i(ts)[:-1]**2)*.5*ts[1])
            t7=ts[1:][np.argmax(acc>=7)]*1e6 if acc[-1]>=7 else ''
            rows.append(dict(node=node,C_mF=c*1000,R_mohm=r*1000,L_uH=l*1e6,stored_J=en,peak_A=i(tp),peak_us=tp*1e6,
                         I2t_to_first_zero_A2s=en/r*(1-remain),first_7A2s_us=t7,L_R_us=l/r*1e6,release='HOLD'))
    save('Faults',rows)
    results=[]
    for vin in [24.4,31.5,32.0]:
        for delay in [2.,5.,10.]:
            L=54.4e-6
            i=20+delay*1e-6*vin/L
            j=math.sqrt(i*i+1e-6*vin**2/L)
            results.append(dict(Vin=vin,total_latency_us=delay,Icut_A=i,with_LV_FAST_A=j,saturation_margin_to_27A=27-j,
                             Vshunt_5mV_per_A=.005*j,L_mJ=1000*.5*L*j*j))
    save('Qiso',results)
def speed():
    rows=[]
    # 20 mV overdrive is needed for the comparator timing test condition.
    for us in (.5,1.,2.,5.,10.):
        imin=7.30939417+.020/(.2*.9775)
        for slope in (.1,.3,1.,5.):
            peak=imin+us*slope
            rows.append(dict(latency_us=us,adverse_start_A=imin,ramp_A_us=slope,cutoff_A=peak,margin_A=8-peak,max_ramp_A_us=(8-imin)/us))
    save('Speed',rows)
def shutdown():
    with (here/'Input_FineShutdown.csv').open() as f:
        inp=list(csv.DictReader(f))
    rows=[]
    for a in inp:
        case=a['case']
        # Conditional energy exposure from surviving local capacitors
        # available only on full release down to head voltage, conservatively.
        n={'A':3,'B':5,'C':14}[case]
        ext=.5*(n-1)*.001128*(52.5**2-48.9**2)
        p=float(a['survivors_peak_W'])
        tlo=float(a['t46_all_off_ms'])
        to=float(a['t48p9_reject_ms'])
        residual=.5*(n-1)*81.6e-6*12**2
        high=p*.000100+residual+ext
        rows.append(dict(case=case,lost=a['lost'],ref_V=a['ref_V'],all_off_to46_ms=tlo,held_to48p9_ms=to,
           held_to49p8_ms=a['t49p8_reject_ms'],droop_margin_vs_1ms=tlo-1,brake_margin_vs_100us_ms=to-.1,
           residual_L_mJ=residual*1000,possible_local_storage_J=ext,held_plus_L_C_J=high,
           unqualified_energy_margin_J=p*(to-.1)*.001-residual-ext))
    save('Shutdown',rows)
    assert len(rows)==24
if __name__=='__main__':limits(); short(); shutdown(); speed()
