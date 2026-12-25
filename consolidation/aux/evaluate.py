"""Offline sensitivities for the local bias, secondary trip and current command. No operating authorization."""
import csv
import json
import math
from itertools import product
from pathlib import Path

root=Path(__file__).resolve().parent
parts={p['ref']:p for p in json.loads((root/'parts.json').read_text())}
power={p['ref']:p for p in json.loads((root.parent/'boost/circuit.json').read_text())['parts']}
def val(ref):
    code=(parts|power)[ref]['value'].split()[0]
    for sym,m in [('R',1),('k',1e3),('M',1e6),('n',1e-9),('p',1e-12),('u',1e-6)]:
        if sym in code:
            return float(code.replace(sym,'.'))*m
    raise ValueError(ref)

def export(name,rows):
    with (root/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])+['release'],lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow({k:(round(v,8) if type(v)==float else v) for k,v in r.items()}|{'release':'HOLD'})
    print(name,len(rows))

def spans(rows):
    for k in rows[0]:
        x=[r[k] for r in rows]
        print(k,round(min(x),6),round(max(x),6))

def interval(x,t=.001):
    return (x*(1-t),x*(1+t))

def parallel(*rr):
    return 1/sum(1/r for r in rr)

def audit():
    # Independent transcription from the order-code drawings in README.
    pins={
        'U8103':'AUX_SW PGND AUX_FB AUX_RUN V5',
        'D8200':'V10_AUX AUX_SW',
        'U8200':'BIAS_OK PGND AUX_UV AUX_OV V3V3 BIAS_OK',
        'U8210':'TRIP_N PGND PGND PGND TRIP_I V3V3 PGND TRIP_P',
        'U8211':'FAST_TRIP TRIP_REF TRIP_I PGND BAT_SCALE TRIP_REF FOLD_HIGH V3V3',
        'U8220':'AGND AGND V3V3 V3V3 - CMD_REF',
        'U8221':'CMD_REF AGND AGND CMD_CHOP V3V3 CMD_PWM',
        'Q8220':'FOLD_HIGH AGND FOLD_D',
        'U618':'CMD_DRV AGND CMD_F CMD_DRV V3V3',
        'U619':'CMD_DRV AGND AGND CMD_BUF V3V3 EN_PWM',
    }
    for ref,p in parts.items():
        assert not {'AGND','PGND'}<=set(p['pins'])
        if ref[0] in 'UQD':
            assert pins[ref].split()==[v or '-' for v in p['pins']]
    assert parts['R8210']['pins']==['LV_FAST','TRIP_P']
    assert parts['R8211']['pins']==['L_IN','TRIP_N']
    assert parts['R609']['pins']==['CMD_BUF','CMD_A']
    assert parts['L8200']['value']=='SRN4018-4R7M'
    assert power['U501']['pins'][44]=='CMD_A'
    export('PinAudit',[dict(ref=r,order_code=parts[r]['value'],pin=i+1,terminal=name,net=net or 'NC')
                       for r in pins for i,(name,net) in enumerate(zip(parts[r]['names'],parts[r]['pins']))])

def bias():
    rt,rb=val('R8201'),val('R8202')
    print('Bias V nominal and fz Hz',1.23*(1+rt/rb)+60e-9*rt,1/(2*math.pi*val('C8202')*rt))
    rows=[]
    for t in (.001,.0035):
        v=[vf*(1+r1/r2)+ib*r1 for vf,r1,r2,ib in product((1.205,1.255),interval(rt,t),interval(rb,t),(0.,120e-9))]
        for a,b,c,iu,io in product(*(interval(val(ref),t) for ref in ('R8203','R8204','R8205')),
                                   (-25e-9,25e-9),(-15e-9,15e-9)):
            def uv(x):
                return x*(1+a/(b+c))+a*(iu+io*c/(b+c))
            def ov(x):
                return x*(1+(a+b)/c)+a*iu+(a+b)*io
            rows.append(dict(total_R_percent=t*100,U8103_low=min(v),U8103_high=max(v),
                 UV_fall_min=uv(.387),UV_fall_max=uv(.400),UV_rise_min=uv(.396),UV_rise_max=uv(.404),
                 OV_fall_min=ov(.387),OV_fall_max=ov(.400),OV_rise_min=ov(.396),OV_rise_max=ov(.404),
                 R8203_ohm=a,R8204_ohm=b,R8205_ohm=c,Iu_nA=iu*1e9,Io_nA=io*1e9))
    export('Window',rows)
    for r in (rows[:32],rows[32:]):
        spans(r)
    rows=[]
    # Rectangular volt-second and charge balance, CCM or DCM with a zero-current interval.
    # Device thermal stress uses separate pessimistic drain, transition and diode loss sensitivities.
    for vi,vo,ma,f,li in product((4.75,5.,5.25),(10.25,10.55,10.85),(50,65,80),
                                (1.15e6,1.6e6,1.85e6),(3.29e-6,3.76e-6,4.7e-6,5.64e-6)):
        io=ma/1e3
        von,voff=vi-.2,vo+.9-vi
        don=voff/(von+voff)
        doff=1-don
        di=von*don/(li*f)
        base=io/doff-di/2
        if base<0:
            base=0
            di=math.sqrt(2*voff*io/(li*f))
            don=di*f*li/von
            doff=di*f*li/voff
        peak=base+di
        il=(peak+base)/2*(don+doff)
        assert abs(doff*(peak+base)/2-io)<1e-10
        rms2=(base**2+base*peak+peak**2)/3
        pl=rms2*(don+doff)*.084*1.4
        pd=.9*io
        ps=(rms2*don*.85+vi*.003+(vo+.9)*f*(10e-9*(base+peak)/2+36e-12*(vo+.9)))
        cap=4.7e-6
        # Capacitor discharge during switch on plus end of rectifier pulse below load plus idle.
        ripple=io*(1-doff)/f+.5*max(0.,io-base)**2*li/voff
        rows.append(dict(V5_V=vi,V10_V=vo,load_mA=ma,f_MHz=f/1e6,L_uH=li*1e6,
            D_on=don,D_off=doff,Imin_A=base,Ipeak_A=peak,Irms_A=math.sqrt(rms2*(don+doff)),
            input_mA_at_70pct=ma*vo/(.70*vi),ripple_mV_no_ESR=1e3*ripple/cap,
            inductor_mW=pl*1e3,rectifier_mW=pd*1e3,converter_mW=ps*1e3,
            U8103_Tj_at_65C=65+210*ps,U8103_Tj_at_85C=85+210*ps))
    export('Bias',rows)
    spans(rows)

def limits():
    rows=[]
    # .35% includes a 100 K, 25 ppm/K matched-part temperature screen.
    for vr,ru,rd,ve in product(interval(3.3,.05),interval(val('R8212'),.0035),
                             interval(val('R8213'),.0035),(-.010,.010)):
        th=vr*rd/(ru+rd)+ve
        vb=[th*(1+ra/rb)+(th-out)*ra/rf
            for ra,rb,rf,out in product(interval(val('R8215'),.0035),interval(val('R8216'),.0035),
                                        interval(val('R8217'),.015),(0,.175,vr-.175,vr))]
        for inductance,rpad in product((0,1,5,10),(0,.25,.5,1.0)):
            didt=32/54.4 # A/us
            err=.00015+inductance*.001*didt
            lo=(th/(20*1.001)-err)/(.005*1.013+rpad*.001)
            hi=(th/(20*.999)+err)/(.005*.987+rpad*.001)
            add=32*32/54.4
            rows.append(dict(Vlogic_V=vr,R8212_ohm=ru,R8213_ohm=rd,comparator_error_mV=ve*1e3,
                Vref_effective=th,fold_earliest_V=min(vb),fold_latest_V=max(vb),
                L_sense_nH=inductance,force_added_mohm=rpad,trip_early_A=lo,trip_late_A=hi,
                margin_to_10p89_A=lo-10.89,margin_to_20_A=20-hi,
                peak_5us_1uF_A=math.sqrt((hi+5*didt)**2+add),
                remaining_time_to_27A_us=(math.sqrt(27**2-add)-hi)/didt))
    export('Trip',rows)
    spans(rows)
    print('Target envelope')
    spans([r for r in rows if r['L_sense_nH']<=5 and r['force_added_mohm']<=.5])
    return max(r['fold_latest_V'] for r in rows)

def command(fold):
    rows=[]
    # Significant command harmonics before the additional C601 low-pass.
    for step,duty,cap,freq,corner in product((0,1),(0.,.1,.25,.5,.75,.9,1.),(.22e-6,.47e-6,.564e-6),
                                              (100e3,200e3),(-1,0,1)):
        vref=2.5*(1+corner*.004)
        upper=val('R8221')*(1-corner*.0035)
        lower=val('R8222')*(1+corner*.0035)
        ron=(20.,9.,0.)[corner+1]
        rdis=(0.,7.,9.)[corner+1]
        if step:
            lower=parallel(lower,val('R8223')*(1+corner*.0035)+(0.,.6,5.)[corner+1])
        hi=upper+ron
        tau_h=parallel(hi,lower)*cap
        tau_l=parallel(upper+rdis,lower)*cap
        h=math.exp(-duty/freq/tau_h)
        l=math.exp(-(1-duty)/freq/tau_l)
        full=vref*lower/(hi+lower)
        vmax=full*(1-h)/(1-h*l)
        vmin=vmax*l
        vmean=(full*duty/freq+(vmin-full)*tau_h*(1-h)+vmax*tau_l*(1-l))*freq
        load=parallel(val('R610')*(1+corner*.015),(100e3,170e3,1e99)[corner+1])
        att=load/(load+val('R609')*(1-corner*.0035)+ron)
        # ±2 uA hypothetical integrator leakage, ±3 mV buffer, ±5 mV residual pin uncertainty.
        err=corner*(.003+2e-6*parallel(hi,lower))
        vpin=max(0.,(vmax+err)*att+corner*.005)
        boost=vpin*.0203/.004935+.1
        high=31.5 if step else fold+.25
        rows.append(dict(fold_high=step,duty=duty,Ceff_nF=cap*1e9,f_kHz=freq*1e-3,
            corner=corner,high_tau_us=1e6*tau_h,ripple_mV=1e3*(vmax-vmin)*att,
            mean_pin_before_error_V=vmean*att,pin_peak_with_error_V=vpin,
            nominal_A=4*vmean*att,boost_max_A=boost,total_max_A=boost+.8,
            loaded_upper_V=high,boost_power_W=high*boost,
            power_headroom_W=(208 if step else 216)-high*boost))
    export('Command',rows)
    for flag in (0,1):
        spans([r for r in rows if r['fold_high']==flag])
        print('100% nominal',next(r for r in rows if r['duty']==1 and r['corner']==0 and r['fold_high']==flag))
    assert min(r['power_headroom_W'] for r in rows)>0
    assert max(r['total_max_A'] for r in rows)<10
    # A topology change while energized is out of scope. Expose the stale request failure.
    high=max(r['pin_peak_with_error_V'] for r in rows if not r['fold_high'])
    low=max(r['pin_peak_with_error_V'] for r in rows if r['fold_high'])
    tau=max(r['high_tau_us'] for r in rows if r['fold_high'])
    t=math.log((high-low)/(1.580944-low))*tau
    print('folded stale request',high,low,t,'us to 31.5V screen')
    print('discharge 1% us, V3V3 on and lost',[(r*val('C601')*1.2*math.log(100)*1e6) for r in
                                               (val('R609')*1.0035+9,val('R610')*1.015)])

if __name__=='__main__':
    audit()
    bias()
    command(limits())
