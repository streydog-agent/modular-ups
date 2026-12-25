"""L3.2 combined cross-checks. Conservative separate stress screens, SI."""
import csv, math, itertools, sys
from pathlib import Path
from math import sqrt, exp, pi, hypot
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'dispatch'))
from evaluate import CASES,kit,solve,HEAD_AUX_W

def read(name):
    with (H.parent/name).open() as f:return list(csv.DictReader(f))
def save(name,rows):
    with (H/name).with_suffix('.csv').open('w',newline='') as s:
        w=csv.DictWriter(s,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows([{k:(round(v,7) if type(v) is float else v) for k,v in r.items()} for r in rows])
def cooling():
    # 14 parallel channels 3.6 x 9.0 x 92 mm, 15 fins, heat transfer
    # from base + both internal sidewalls only. Ignore guide and fin tips.
    area=14*(.0036+.018)*.092
    throat=14*.0036*.009
    # Fan rated power and the independent relay supply both draw local bias.
    # 1.5W + 1.0W and relay loss already included in the component study.
    dc=12**2/108
    efficiency=.82
    extra=(2.76+dc)/efficiency-dc
    # Nominal upstream rail headroom, no additional fan authority.
    branch=2.5+dc+extra
    print('Fan increment W, minimum auxiliary input A @ 10.4 V',extra,branch/10.4)
    t=read('thermal/Chain.csv')
    # Use highest local heat, conservative uniform array. Head rise <=15 K.
    p=max(float(r['W_peak']) for r in t)+extra
    tests=[]
    for pressure in (1,.75):
        for K in (10,20,40,80):
            # Lumped losses referred to fin throat incl turn, stepped pan, guard, filter and fins.
            # Linear interpolation between fan endpoints is a sensitivity ONLY.
            q0=14.8*.00047194745; P0=318.*pressure
            rho=1.165; cp=1006.
            a=.5*K*rho/throat**2
            q=2*P0/(P0/q0+sqrt((P0/q0)**2+4*a*P0))
            assert abs(a*q*q-P0*(1-q/q0))<1e-8
            delta=q/throat
            cap=q*cp*rho
            for h in (25.,40.,55.,70.,90.):
                UA=.9*area*h
                g=cap*(1-exp(-UA/cap))
                R=1/(g+1/2.2)
                rise=p*R
                tests.append(dict(fan_pressure_scale=pressure,loss_K=K,throat_mm2=1e6*throat,
                    area_m2=area,CFM=q/.00047194745,velocity_m_s=delta,pressure_Pa=a*q*q,
                    assumed_h=h,thermal_W=p,thermal_R_K_W=R,case_rise_K=rise,margin_K=30-rise,
                    air_rise_K=g*rise/cap,pass_30K=rise<30,required_h=-cap*math.log(1-(p/30-1/2.2)/cap)/(.9*area) if cap>p/30-1/2.2 else 'unreachable'))
    save('Cooling',tests)
    # Installed minimum measured through-flow qualification, no P-Q credit.
    tests=[]
    for cfm,h in [(0,0),(3,40),(5,55),(6,60),(7,70),(9,90)]:
        cap=cfm*.00047194745*1.165*1006.
        # Fan stalled with power applied is a fault. Use 4 K/W in still air.
        g=(cap*(1-exp(-.9*area*h/cap))+1/2.2) if cap else 1/4+.02947*9
        for tag in 'ABCQ':
            group=[r for r in t if r['case']==tag and r['thermal']=='forced']
            W=max(float(r['W_peak']) for r in group)+extra
            relay=max(float(r['relay_local_C'])-float(r['case_C']) for r in group)
            fet=max(float(r['FET_C'])-float(r['case_C']) for r in group)
            diode=max(float(r['diode_C'])-float(r['case_C']) for r in group)
            mag=max(float(r['L501_C'])-float(r['case_C']) for r in group)
            rise=max(15.,W/g)
            out=dict(case=tag,cfm=cfm,assumed_h_W_m2K=h,fan_plus_supply_increment_W=extra,
               local_bias_W=branch,R_K_W=1/g,load_W=W,body_rise_K=rise,body_C=30+rise,relay_C=30+rise+relay,
               fet_C=30+rise+fet,body_margin_K=30-rise,relay_margin_K=70-30-rise-relay,
               diode_C=30+rise+diode,magnetic_C=30+rise+mag,
               pass_case=(rise<=30 and 30+rise+relay<=70 and 30+rise+max(fet,diode)<=125 and 30+rise+mag<=100),measured=False)
            tests.append(out)
            if tag=='Q':print('Q',cfm,h,'R and rise',round(1/g,3),round(rise,2))
    save('Airgate',tests)
def banks():
    # Separate upper head bounds without relying on the active brake or a specific
    # oscillator. Local cap reaches the bus only through D504 (zero-drop adverse).
    out=[];ceiling=[];storage=[]
    for tag,(order,ac) in CASES.items():
        n=len(order); m=kit(order)
        c,r=(.120,.002438) if tag=='C' else (.032,.008127)
        for lo,hi in [(47.52,48.48),(47.78,48.02)]:
            # mean +/- full passive line amplitude, then add 50 mV unmeasured HF allowance.
            ar=ac/.8/lo
            peak=hi+ar*hypot(r,1/(2*pi*120*c))+.05
            low=lo-ar*hypot(r,1/(2*pi*120*c))-.05
            # Pessimistic initial reservoir extremes with ESR accounted separately.
            top=hi+ar/(2*pi*120*c)
            bot=lo-ar/(2*pi*120*c)
            watts=HEAD_AUX_W+2*ac/.8
            safe_v=46+.05+watts/46*r
            held_ms=1000*.5*c*(bot**2-safe_v**2)/watts
            ceiling.append(dict(case=tag,min_mean_V=lo,max_mean_V=hi,peak_V=peak,min_V=low,brake_margin_V=48.9-peak,
                hold_to46_ms=held_ms,margin_to_1ms=held_ms-1,assumed_HF_V=.05,
                pp_incl_HF_V=2*(ar*hypot(r,1/(2*pi*120*c))+.05)))
            # All branches may dump their reservoir and inductor energy, even the lost station.
            for j in range(n+1):
                limit=solve(m.omit(j) if j else m).high_W
                for v in (48.9,49.8):
                    # Worst repetitive per branch current 8 A until shutdown.
                    # 0.2 V for tap rise is allocated outside the 49.8 V head ceiling.
                    last=v-.05-r*8*n
                    available=.5*c*(last**2-top**2)
                    local=n*.5*((2*.000470*1.2+.000016)*(52.5**2-last**2)+81.6e-6*12**2)
                    # Count all drive, including the departing source, for a further 100 us.
                    delivered=.0001*solve(m).high_W
                    out.append(dict(case=tag,lost=j,top_mean_V=hi,threshold_V=v,
                        upper_survivors_W=limit,headroom_J=available,local_residual_J=local,
                        old_drive_100us_J=delivered,margin_J=available-local-delivered,
                        extra_absorption_J=max(0,local+delivered-available),passive_screen=available>=local+delivered))
            if tag in 'ABC':print(tag,hi,'brake V, ms to 46, margin J at 49.8',*[round(x,3) for x in (48.9-peak,held_ms,out[-1]['margin_J'])])
    save('Bus',ceiling);save('Rejection',out)
    for tag,base in [('Compact',50),('Upgrade',160)]:
        for n in range(1,17):
            local=n*(2*.470*1.2+.016)
            reach=base+local
            # Legacy 32 s charge proxy at 32 V, across 22.22 ohm with 78.01 mV effective margin.
            for mA in [0,1,3,4]:
                drop=mA*.02222
                sec=22.22*reach/1000*math.log((32-drop)/(.07801-drop))+.1 if drop<.07801 else None
                storage.append(dict(bank=tag,n=n,local_mF=local,total_mF=reach,room_to180_mF=180-reach,leakage_mA=mA,
                    sec=sec,inside_proxy=(reach<180 and sec is not None and sec<=32),qualified=False))
    save('Precharge',storage)
if __name__=='__main__':cooling();banks()
