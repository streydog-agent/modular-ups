"""Physical K1 windows. Every entry is an adverse screen without a station grant."""
from dataclasses import dataclass
from itertools import product
from math import exp, log, sqrt, floor
import numpy as np
from peer import data

# Values use A, V, us, ohms. Words describe U531 only, never the LM5170 command.
TICKS=1600
STEP=25./TICKS
DELTA=21
RAW=.075
M1=.033
START=11.093074+.135
DYNAMIC=.18
OD=.20                         # 20 mV to obtain the comparator timing condition
INSTALLED=.18                  # End-to-end allocation both signs, subject to screen


@dataclass(frozen=True)
class Limit:
    name:str
    key:str
    cap:float
    request:float
    average:float
    top:float
    bottom:float=10000.
    overlap:bool=False

    @property
    def word(self):
        return floor(self.average/STEP)

    @property
    def other(self):
        return RAW + (START if self.overlap else 0)

    @property
    def main(self):
        return self.request+M1+.100

    @property
    def primary_error(self):
        # Non-thermal residuals plus whole ±40 K interval at 250 ppm/K.
        return .100+.011*self.word*STEP

    @property
    def backup(self):
        return threshold(self.top,self.bottom)


def threshold(a,b,ron=0.,pull=1.e6):
    # U307 in A4, both REF1 and the ladder use the same independent 3 V.
    # Divider loaded through the actual output pull-down R98214.
    r=1/(1/a+1/b)
    return 30*b/(a+b)*pull/(pull+r+ron)-15.


H=Limit('H_run','H',15.,11.452,12.35,787.)
L=Limit('L_run','L',10.,7.50,8.38,2740.)
P=Limit('H_pilot','H',15.,1.923076923,2.66,10000.,15000.,True)
# Reduced synthetic key. Requires an independently qualified reduced raw
# cutoff too. No reduced cold operation from the H/L S4 key alone.
R=Limit('reduced','custom',8.25,5.85,6.75,3570.)
PROFILES=(H,L,P,R)


def programs():
    for p in PROFILES:
        for z in (-DELTA,0,DELTA):
            w=p.word+z
            yield (p.name,p.key,p.cap,p.request,p.main,p.other,p.top,p.bottom,p.backup,
                   p.average,w,w/TICKS,w*STEP,w*STEP/10,p.word*STEP-p.average,
                   'new_raw_key' if p==R else 'conditional')


def pwm_extrema(p,c,r,hz,delay):
    """Exact two-pole response to every high and low. Keep R722/C722 load."""
    c*=1.e-9
    a=np.array([[(-1/r-1/10000.)/c,1/10000./c],
                [1/10000./1.e-9,-1/10000./1.e-9]])
    d,v=np.linalg.eig(a)
    x=np.linalg.inv(v)
    def step(us):
        return (v*np.exp(us*d*1.e-6))@x
    period=1.e6/hz
    state=np.ones(2)*(p.word*STEP)
    low=100.
    high=-100.
    sampled=[]
    for j in range(10):
        # Alternating 90 or 135 actual cycles, allowing the host four periods
        # to change. Use repeated worst unequal dwell as a rejection screen.
        for sign,n in ((-1,135 if delay<=0 else 90),(1,135 if delay>=0 else 90)):
            duration=period*(p.word+sign*DELTA)/TICKS
            up,down=step(duration),step(period-duration)
            for i in range(n+sign*delay):
                middle=25.+up@(state-25.)
                state=down@middle
                if j>=5:
                    low=min(low,state[0])
                    high=max(high,middle[0])
            if j>=5:
                sampled.append(state[1]-state[0])
    return low,high,max(abs(z) for z in sampled)


def pwm():
    for p,c,r,hz,slack in product(PROFILES,(70.,100.,135.),(9950.,10075.),(99497.,100508.),(-4,0,4)):
        lo,hi,load=pwm_extrema(p,c,r,hz,slack)
        # Residual readback error budget additional to the calibrated trip
        # error. Main tracking was already included in p.main.
        early=lo-p.primary_error
        latest=hi+p.primary_error+OD
        room=early-p.main-.100
        yield (p.name,c,r,hz,slack,lo,hi,load,early,latest,p.main,room,
               'inside_model' if room>0 else 'refuse')


def errors():
    """Both shunts, hot and late. Distinguish actual unscreened part spread
    from the proposed calibration windows. No RSS discount."""
    for p,path,t,mode in product(PROFILES,('U531','U98208','old_50ppm'),(25,45,70,105,125),
                                 ('raw','life','screen')):
        prim=path=='U531'
        shunt=2 if prim else 1
        tcr=250 if prim else 50 if path=='old_50ppm' else 75
        t0=abs(t-25)
        setpt=p.word*STEP if prim else p.backup
        if mode=='screen':
            # Residual thermal change since the last installed calibration.
            temp=setpt*tcr*1.e-6*40
            scale=setpt*(.0010 if prim else .0015)
            center=.012
            comp=.035
            pickup=.015
            ladder=.015 if prim else .035
            layout=.015
        else:
            temp=setpt*tcr*t0*1.e-6
            # WSK post stressing is separately challenged in #44. Explicitly
            # reject the large +0.5 mOhm load-life excursion as a calibration.
            life=(.26 if prim else .01) if mode=='life' else 0.
            scale=setpt*((.005 if prim else .010)+life+.00021)
            center=setpt*(.002 if prim else .003)+(.003 if not prim else 0.)
            comp=.09 if prim else .11
            pickup=(39.1+(24. if prim else 0.))/1000./shunt
            # Up to 1 uA per ADC and analog switch is a trial, not guaranteed
            # contamination. R541 and R8404 each see two ADC samplers.
            rload=1/(1/p.top+1/p.bottom)
            ladder=.50 if prim else (4.e-6*rload*10+.005*2*30*p.top*p.bottom/(p.top+p.bottom)**2+.004)
            layout=.04
        error=sum((temp,scale,center,comp,pickup,ladder,layout))
        limit=p.primary_error if prim else INSTALLED
        yield (p.name,path,t,mode,setpt,tcr,temp,scale,center,comp,pickup,ladder,layout,
               error,limit,'within_allocation' if error<=limit else 'reject')


def pickup():
    for p in PROFILES:
        for case,actual,crest,extra,upstream in (
          ('bounded',p.main,.600,p.other,True),('no_tracking',p.main+.30,.600,p.other,True),
          ('high_ripple',p.main,1.20,p.other,True),('lost_raw_chain',p.main,.600,p.other,False),
          ('full_during_start',H.main,.600,RAW+START,True),
          ('pilot_R7k15',P.main,.600,RAW+START,True)):
            nominal=threshold(7150,10000) if case=='pilot_R7k15' else p.backup
            early=nominal-INSTALLED
            late=nominal+INSTALLED+OD
            total=actual+crest+extra
            arrest=late+extra+DYNAMIC
            why=('require_raw' if not upstream else 'nuisance' if actual+crest>=early else
                 'above_pack' if max(total,arrest)>=p.cap else 'missing_key' if p==R else 'S4_can_trip' if total>=12.552547396 else 'conditional')
            yield (p.name,case,actual,crest,extra,total,early,late,arrest,p.cap,
                   min(p.cap-max(total,arrest),early-actual-crest),why)


def arrest():
    # Backstop is the physical R401 chain while conversion overlaps a starter.
    # #7 owns measured slew, extinct current and the independent pole chain.
    for p in PROFILES:
        late=p.backup+INSTALLED+OD+p.other
        for slope,time in product((.001,.005,.010,.015,.030,.060,.120,.50,3.5),
                                  (4.,8.,12.,35.,100.,250.)):
            after=late+slope*time
            yield (p.name,slope,time,late,after,p.cap,(p.cap-late)/time,
                   'conditional' if after<p.cap and slope*time<=DYNAMIC else 'reject')


def slew(bounds):
    for p,us,rate in product(PROFILES,(700.,1000.,1350.),(.0001,.0005,.001,.01,.06,1.)):
        # First-order ramp into R8404/C8404, adversarial beginning at
        # steady command. Iterate to actual comparator overdrive.
        late=max(q[9] for q in bounds if q[0]==p.name)
        def y(t):
            return p.main+rate*(t-us*(1-exp(-t/us)))
        a,b=0.,1.e6
        for _ in range(72):
            mid=(a+b)/2
            if y(mid)<late:
                a=mid
            else:
                b=mid
        above=(p.main+rate*(b+12)+p.other)
        yield (p.name,us,rate,late,b,above,p.cap,'U531_only' if above<=p.cap else 'requires_fast_path')


def aggregate():
    limits=data('tap/Limits.csv')
    for p in (H,L,P):
        for r in limits:
            if r['key']!=p.key:
                continue
            early=float(r['earliest_A'])
            late=float(r['latest_post_A'])
            # Existing tap/Limits already includes 75 mA on the late side.
            for t,slope in product((8.,12.,35.),(.005,.015,.060,.10)):
                total=p.main+.60+p.other
                end=late+slope*t
                criterion='envelope' if early>=(12.6 if p.key=='H' else 8.55) and late<=(
                    14.1 if p.key=='H' else 9.75) else 'outside_envelope'
                yield p.name,r['case'],total,early,late,t,slope,end,p.cap,criterion,(
                    'conditional' if total<early and end<=p.cap and criterion=='envelope' else 'reject')


def startup():
    for q in data('transfer/Profiles.csv'):
        load=float(q['tap_A'])
        main=float(q['concurrent_A'])
        for name,x,tx in (('pilot',main,load),('primary_limit',main,START),('wrong_run',H.request,load)):
            active=x>0
            boost=x+M1+.100 if active else 0.
            total=boost+(.60 if active else 0.)+tx+RAW
            good=(q['trial']=='H_only' and name!='wrong_run' and total<12.552547396
                  and boost+(.6 if active else 0)<P.backup-INSTALLED)
            yield (name,q['module'],float(q['post_V']),float(q['eff']),float(q['secondary_W']),
                   tx,x,boost,total,12.552547396-total,q['trial'],'conditional' if good else 'reject')


def trims():
    # U701 timing errors and R401 substitution are evaluated jointly. Desired
    # main limit can be fractional. Quantize towards lower pickup always.
    for requested in (0.,.1,.5,1.,2.57,3.,4.785,6.391,7.999,8.31,10.60,12.21,12.211,12.5,15.):
        n=floor(requested/STEP)
        for cal in (-.05,0.,.05):
            # subtract the installed *signed* feedback offset before flooring
            word=floor((requested-cal)/STEP)
            corrected=word*STEP+cal
            valid=0<word-DELTA and word+DELTA<TICKS and requested<=H.average
            yield (requested,n,cal,word,word-DELTA,word+DELTA,corrected,requested-corrected,
                   'requires_profile' if valid else 'reject')


def select():
    for p in PROFILES:
        # Compute the largest backup setting for an arbitrary requested cap,
        # then round resistance up. Never infer permission from the key.
        for cap in (4.35,7.,8.25,9.70,10.,11.75,13.,14.,15.,16.):
            top=max(p.top,0.)
            wanted=cap-INSTALLED-OD-DYNAMIC-p.other
            if wanted<=0. or cap>p.cap or p.overlap:
                yield p.name,cap,None,None,None,None,None,'reject'
                continue
            b=p.bottom
            ideal=max(top,b*(30./(15.+wanted)-1.)/(1+b/1.e6))
            chosen=float(np.ceil(ideal))
            nominal=threshold(chosen,b)
            max_cmd=min(p.request,nominal-INSTALLED-.600-.100-M1-.001)
            end=nominal+INSTALLED+OD+DYNAMIC+p.other
            assert end<=cap+1.e-9
            yield (p.name,cap,ideal,chosen,nominal,max_cmd,end,
                   'requires_rekey' if cap<p.cap or p==R else 'conditional')


def injection():
    for p,voltage,rc,post,zero in product(PROFILES,(2.95,3.,3.05),(.70,1.35),
                                          (0.,.020),(0.,5.)):
        # Test quiescent zero, never inject during operation. Q98200
        # represents a measured sink resistance and cannot lift the limit.
        ratio=1/(1/p.top+1/p.bottom+1/1.e6)
        clamped=(voltage*ratio/p.top)*(470+zero)/(ratio+470+zero)
        final=(voltage*10000.+post*5050.)/15050.
        limit=(p.word*STEP+p.primary_error+OD)/10.
        tau=rc*5050./15050.
        cross=tau*log((final-post)/(final-limit)) if final>limit else None
        clear=rc*log((final-post)/.001)
        yield p.name,voltage,rc,post,zero,clamped,final,cross,clear,(
            'conditional' if clamped<1.45 and cross is not None and cross<=2 and clear<=12 else 'reject')


def thermal():
    for t,i,life,ppm in product((45,70,85,105,125,155),(2.65,12.26,15.,29.66),(0.,.01),(50,75)):
        factor=(1+.01)*(1+ppm*(t-25)*1.e-6)*(1+life)
        resistance=1.e-3*factor
        heat=i*i*resistance
        rating=8*min(1.,(170-t)/100)
        yield (t,i,life,ppm,resistance*1000,heat,rating,i*(t-25)*ppm*1.e-6,
               i*(t-25)*(ppm-50)*1.e-6,.016/(i*ppm*1.e-6),
               'comparison' if ppm==50 else 'deviation_required' if heat<rating else 'reject')


def compensation(pwm_rows):
    for p,dt,ppm in product(PROFILES,(4,12,40,55,80,100),(250,75,50)):
        raw=min(t[5] for t in pwm_rows if t[0]==p.name)
        error=.100+p.word*STEP*(.001+ppm*dt*1.e-6)
        allowed=raw-error-M1-.10-.10
        demand=min(allowed,p.request)
        yield (p.name,dt,ppm,error,allowed,p.request,demand,max(p.request-allowed,0.),
               'outside_temperature' if dt>40 else 'no_raise' if allowed>=p.request else 'derate')


def references():
    for p,br,k3,supply in product(PROFILES,(0.,.98,1.,1.025,1.10),(0.,.97,1.,1.025,1.10),
                                   (.90,1.,1.025,1.10)):
        primary=p.word*STEP*br
        backup=p.backup*k3
        # Deliberately allow an ADC sharing its VDD to be fooled. Common
        # proportional bias can pass ratios, hence a separate supply window.
        ratio=abs(br/supply-1.)<=.0048 and abs(k3/supply-1.)<=.005
        own=3.22<=3.345*supply<=3.43
        shift=br!=1. or k3!=1.
        yield (p.name,br,k3,supply,primary,backup,ratio,own,
               'common_blind' if shift and ratio and own else 'needs_supply' if shift and ratio else
               'nominal' if ratio and own else 'reject')
