"""Read-only trade study. Run with the modular-ups checkout at argv[1]. Python 3.11+, NumPy."""
from pathlib import Path
import math,sys,csv,os
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.dont_write_bytecode=True
repo=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[2]).resolve()
root=repo/'l32'
out=Path(__file__).resolve().parent
sys.path[:0]=[str(root/p) for p in ('dispatch','thermal','protection')]
from rating import Source,useful,HEAD_AUX_W
from thermal import stage
from screening import STEPS
from waveforms import sample
import numpy as np
def rows(f):
    with (root/f).open() as src:return list(csv.DictReader(src))
def write(name,data):
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        for r in data:w.writerow({k:round(float(v),6) if isinstance(v,(float,np.floating)) else v for k,v in r.items()})
p={r['Ref']:r['Value'] for r in rows('electrical/population.csv')}
for k,v in {'R401':'1m four-terminal','R402':'50R','R412':'43k','R501':'R_CS / 5m Kelvin','R518':'68.1k','R609':'100R','R610':'10k'}.items():
    assert p[k]==v
q=next(r for r in rows('checks/Airgate.csv') if r['case']=='Q' and r['cfm']=='5')
bias=float(q['local_bias_W']);rth=float(q['R_K_W'])
src=Source(24.,24.4)
err=src.error; aux=src.other; eta=src.eff_low
assert (err,aux,eta,HEAD_AUX_W)==(.10,.8,.88,103.)
def watts(V,amp,mode):
    s=Source(V,V*61/60)
    if mode=='existing':
        cmd=math.floor(s.cap*1000+1e-6)/1000
        return s.power(cmd)[0]
    if mode=='input only':
        candidate=min(amp-aux-err,216/s.hi-err)
        return (math.floor(candidate*1000)/1000-err)*eta*V
    if mode=='optimistic revised guards':
        # Upper illustration of benefit. Assume perfect output feedback and no incremental losses.
        return min(235.,(amp-aux-2*err)*eta*V)
    if mode=='absolute ceiling':return 240.
    raise ValueError
kits=[]
for tag,vs in [('HML',(24,18,12)),('HHH',(24,24,24))]:
    for mode,amp in [('existing',10),('input only',12.5),('input only',15),('optimistic revised guards',12.5),('optimistic revised guards',15),('absolute ceiling',None)]:
        W=[watts(v,amp,mode) for v in vs]
        reserve,ac,_=useful(sum(W))
        if mode=='existing':
            ref=next(r for r in rows('dispatch/Dispatch.csv') if r['order']==tag and r['lost']=='0' and r['loop_mohm']=='0.35' and r['eta']=='0.88')
            assert abs(float(ref['usable_W'])-ac)<.00001
        kits.append(dict(mix=tag,total_limit_per_battery_A=amp,scenario=mode,S1_DC_W=W[0],S2_DC_W=W[1],S3_DC_W=W[2],sum_DC_W=sum(W),
                  reserve_W=reserve,illustrative_AC_budget_W=ac,highest_existing_step_W=max(s for s in STEPS if s<=min(ac,450)),authorized_W=0))
write('Kit',kits)
for r in kits:print(r['mix'],r['scenario'],r['total_limit_per_battery_A'],round(r['illustrative_AC_budget_W'],2),r['highest_existing_step_W'])
print('3x ceiling AC',useful(3*240)[1],'W. Requirement per station for 450 W AC', (450/.8+HEAD_AUX_W)/.9/3)
print('breaker seed',12*50/(43000*.001),'A. ideal command upper bound',.02/.005*3.3*1e4/10100,'A vs 14.1 A')
limits=[]
for v in [10.4,12,18,20,22,24,24.4,28,31.5]:
    for eff in [.80,.88,.94]:
        for target in [235,240]:
            i=target/(v*eff)
            limits.append(dict(loaded_V=v,efficiency_assumed=eff,target_W=target,boost_mean_A=i,total_mean_A=i+aux,
                  command_for_lower_bound_A=i+err,battery_ceiling_needed_A=i+aux+2*err,
                  ISETA_needed_V=(i+err)/4,only_current_fits_12p5=(i+aux+2*err<=12.5),only_current_fits_15=i+aux+2*err<=15))
write('Power',limits)
def ripple(vin,mean,power,bus,f,bulk=.033,path=.07,n=2048):
    # Single-station specialization of thermal/ripple.py. Match OUT_K prior to HF covariance.
    r=.00075+.9*path
    dc=2*power/(bus+math.sqrt(bus**2+4*r*power))
    d=dc/mean
    di=d*(1-d)*(bus+.00075*dc+1.75+path*dc)/(f*54.4e-6)
    peak=mean+di/2
    k=np.arange(1,n//2)
    a=2j*np.pi*k;s=a*f
    shape=np.exp(-a*d)
    drive=((peak-(peak-di)*shape)/a-di/d*(1-shape)/a**2)*np.sinc(k*f*50e-9)**2
    can=bulk+1e-8*s+1/(470e-6*s)
    cer=.003+1e-9*s+1/(4.7e-6*s)
    local=1/(2/can+1/cer)
    head=(.012+15e-9*s+1/(s*(.032/6)))/6
    down=.00075+path+s*142e-9+head
    ac=drive*local/(down+local)
    ic=(drive-ac)*local/can
    assert np.allclose(2*ic+(drive-ac)*local/cer+ac,drive)
    sig=np.fft.irfft(np.r_[0,ac*np.exp(a*d)],n=n)*n+dc
    assert min(sig)>0
    can_hot=1.04*np.sqrt(2*np.sum(np.abs(ic)**2))
    rate=2.86*(.94 if f<100000 else 1)
    return can_hot,rate,sig.max(),np.sqrt(np.mean(sig**2)),dc
tests=[]
for v,mean,power in [(24.,8.852,24*8.852*eta),(24.,235/(eta*24),235.),(22.,235/(eta*22),235.),(18.,14.2,18*14.2*eta),(12.,14.2,12*14.2*eta)]:
    for f,bus in [(100,48),(100,46),(90,46),(110,46),(67.5,46)]:
        t=stage(v,mean,bus,6.,f,33.,100,power)
        hc,rate,peak,rms,dc=ripple(v,mean,power,bus,f*1000)
        check=ripple(v,mean,power,bus,f*1000,n=4096)
        assert abs(check[0]-hc)<.0001
        if f in [90,100] and (f,bus) in [(100,48),(90,46)]:
            case='rated' if bus==48 else 'stress'
            verify=next(sample(('P',[v],0),n=2048,point=(mean,bus*dc/(v*mean)),modes=(case,),slot_only=True))
            assert abs(verify['peak_A']-peak)<1e-6 and abs(verify['RMS_bound_A']-rms)<1e-6
        # Retain conservative L3.2 composite thermal stresses independently of waveform.
        w=t['stage_W']+bias+64**2*.0004
        tests.append(dict(loaded_V=v,nominal_branch_W=power,boost_A=mean,total_battery_A=mean+aux,kHz=f,bus_V=bus,
                     L_rms_A=t['IL_rms_A'],L_peak_A=t['IL_pk_A'],margin_12Arms=12-t['IL_rms_A'],margin_12p8Apeak=12.8-t['IL_pk_A'],
                     hotter_can_A=hc,can_screen_A=rate,can_margin_A=rate-hc,branch_peak_A=peak,branch_rms_A=rms,
                     composite_loss_W=w,case_rise_K=w*rth,margin_to30K=30-w*rth,authorized_W=0))
write('Stress',tests)
for x in tests:
    if (x['kHz'],x['bus_V']) in [(90,46),(100,48),(100,46)]:print(' '.join(str(round(x[k],3)) for k in ('loaded_V','nominal_branch_W','kHz','bus_V','L_rms_A','L_peak_A','hotter_can_A','can_margin_A','case_rise_K')))
storage=[dict(stations=n,cans_each=c,high_mF=160+n*(c*.470*1.2+.016),room_mF=20-n*(c*.470*1.2+.016)) for n in [14,16] for c in [2,3]]
write('Storage',storage)
