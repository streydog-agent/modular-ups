"""Offline U531 battery-current comparator study. No output or power authority."""
from dataclasses import dataclass, asdict
from pathlib import Path
from functools import lru_cache
from math import ceil, floor, expm1, exp, log
import csv

D=Path(__file__).resolve().parent
SOURCE=D.parents[2]/'engineering/controls/Current.csv'
# SI units internally, integer milliampere inputs and outward-rounded results.
COUNTS=1000
FMIN,FMAX=99000,101000
RMIN,RMAX,RON=9900,10100,25
CMIN,CMAX=80e-9,120e-9
WIDTH_ERROR=2
VREF=2.5
KMIN,KMAX=.100*(1-.0225),.100*(1+.0225)
TAU_POST=RMAX*CMAX
TAU_SET=(RMAX+RON)*CMAX
RAMP=50.0       # A/s, conditional maximum positive slope of total mean draw
LATENCY=100e-6  # assumed from reaching overdrive to arrest of current rise
OVERDRIVE=.020
# Residual charge reaching C537 per transition is an unverified test allocation.
# Two impulses per period. 1/(1-exp(-x)) <= 1+1/x upper bounds accumulation.
Q=6e-12
VQ=2*Q*(1/CMIN+FMAX*(RMAX+RON))
SET_UNCERTAINTY=VQ+.0005+.00025   # charge, leakage, residual after 12 ms
DIFFERENTIAL_ERROR=.0035+.007+.005  # INA, comparator, POST_AVG ripple
DYNAMIC_A=OVERDRIVE/KMIN+RAMP*(TAU_POST+LATENCY)

def cap_max(fraction,x):
    """Periodic high endpoint for a low-pass with total exponent x."""
    return expm1(-fraction*x)/expm1(-x)

@lru_cache(None)
def envelope(word):
    if type(word) is not int or not 1<=word<COUNTS:
        raise ValueError('not a candidate word')
    lo=max(0,(word-WIDTH_ERROR)/COUNTS)
    hi=min(1,(word+WIDTH_ERROR)/COUNTS)
    # Same series resistor in both states. Bound on/off asymmetry separately.
    a=RON/RMIN
    p_low=lo/(1+(1-lo)*a)
    p_high=hi*(1+a)/(1+hi*a)
    x=1/(FMIN*RMIN*CMIN)
    vlow=VREF*.999*(1-cap_max(1-p_low,x))-SET_UNCERTAINTY
    vhigh=VREF*1.001*cap_max(p_high,x)+SET_UNCERTAINTY
    early=(vlow-DIFFERENTIAL_ERROR)/KMAX
    late=(vhigh+DIFFERENTIAL_ERROR)/KMIN
    # Beyond the input range or near the amplifier floor there is no linear
    # pickup claim. The threshold can be below the 0–20 mV zero-current rail.
    valid=early*KMIN-.0035>.050 and (late+DYNAMIC_A)*KMAX+.0035<3.135-.2
    return dict(low_set_mV=floor(1e6*vlow)/1000,high_set_mV=ceil(1e6*vhigh)/1000,
                early_mA=floor(early*1000),late_mA=ceil(late*1000),
                arrest_mA=ceil((late+DYNAMIC_A)*1000),linear=valid)

@dataclass(frozen=True)
class Result:
    reason:str
    cap_mA:int=0
    static_word:int=0
    study_word:int=0
    set_low_mV:float=0
    set_high_mV:float=0
    pickup_early_mA:int=0
    pickup_late_mA:int=0
    arrest_ceiling_mA:int=0
    estimated_boost_mA:int=0
    HARD_OK:int=0
    authorized_W:int=0
    release:str='HOLD'

def study(*,battery_mA,system_mA,aux_high_mA,tracking_mA,command_limit_mA,
          policy,programmed_mA,proof_current=False,isolated=False):
    """Hypothetical scheduling receipt. The supplied proofs are synthetic."""
    fields=(battery_mA,system_mA,aux_high_mA,tracking_mA,command_limit_mA,programmed_mA)
    if any(type(v) is not int or not 0<=v<=65535 for v in fields):
        return Result('invalid_units_or_range')
    if proof_current is not True or isolated is not False:
        return Result('missing_proof_or_isolation')
    if policy=='USE_QUALIFIED' and programmed_mA==0:
        limit=min(battery_mA,system_mA)
    elif policy=='USER_LIMIT':
        limit=min(battery_mA,system_mA,programmed_mA)
    else:
        return Result('invalid_policy')
    if not limit or not command_limit_mA:
        return Result('disabled')
    # No inferred U8211B limit. Reject even ideal DC beyond the shunt's
    # un-derated 1 W design screen. Installed thermal approval is separate.
    if (limit/1000)**2*.002*1.0225>1:
        return Result('outside_shunt_screen')
    def highest(field):
        return max((w for w in range(1,COUNTS)
                    if envelope(w)['linear'] and envelope(w)[field]<=limit),default=0)
    static=highest('late_mA')
    guarded=highest('arrest_mA')
    if not guarded:
        return Result('no_linear_solution')
    e=envelope(guarded)
    command=min(command_limit_mA,e['early_mA']-aux_high_mA-tracking_mA-1)
    if command<=0:
        return Result('insufficient_dispatch_margin')
    return Result('conditional_study',limit,static,guarded,e['low_set_mV'],e['high_set_mV'],
                  e['early_mA'],e['late_mA'],e['arrest_mA'],command)

def from_row(row,proof_current=False):
    # Require the host's calculated cap to agree with the local policy.
    try:
        keys='battery_mA system_mA aux_high_mA tracking_mA command_limit_mA programmed_mA post_limit_mA isolated'.split()
        if any(not row[k].isascii() or not row[k].isdigit() for k in keys):
            return Result('invalid_receipt')
        x={k:int(row[k]) for k in keys}
        cap=x.pop('post_limit_mA')
        if x['isolated'] not in (0,1) or row['authorized_W']!='0' or row['release']!='HOLD':
            return Result('invalid_receipt')
        x['isolated']=bool(x['isolated'])
        result=study(**x,policy=row['policy'],proof_current=proof_current)
        if result.study_word and result.cap_mA!=cap:
            return Result('cap_disagreement')
        return result
    except (KeyError,ValueError,TypeError,AttributeError):
        return Result('invalid_receipt')

def save(name,rows):
    with (D/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def generate():
    with SOURCE.open() as f:
        inputs=list(csv.DictReader(f))
    rows=[]
    for r in inputs:
        result=from_row(r,proof_current=True)
        rows.append(dict(case=r['case'],policy=r['policy'],user_mA=r['programmed_mA'],
                         host_cap_mA=r['post_limit_mA'],aux_mA=r['aux_high_mA'],
                         tracking_mA=r['tracking_mA'],host_command_mA=r['command_limit_mA'],
                         **asdict(result)))
    save('Examples',rows)
    sample=next(r for r in rows if r['case']=='pack_program')
    # Conditional step sensitivity from settled, scheduled maximum total draw.
    # POST_AVG exponential must reach the latest pickup plus 20 mV overdrive.
    initial=(sample['estimated_boost_mA']+int(sample['aux_mA'])+int(sample['tracking_mA']))/1000
    threshold=sample['pickup_late_mA']/1000+OVERDRIVE/KMIN
    steps=[]
    for final in (6.5,7,7.5,8,10,12):
        td=TAU_POST*log((final-initial)/(final-threshold)) if initial<threshold<final else None
        steps.append(dict(start_A=initial,step_A=final,latest_overdrive_A=round(threshold,6),
                          time_to_overdrive_us=ceil(td*1e6) if td else 'unbounded',
                          with_example_latency_us=ceil((td+LATENCY)*1e6) if td else 'unbounded',
                          exceeds_user_on_step=final>sample['cap_mA']/1000,release='HOLD'))
    save('Steps',steps)
    print('7 A receipt',sample)
    print('Charge mV',VQ*1e3,'set residual mV',2.51e3*exp(-.012/TAU_SET),'dynamic A',DYNAMIC_A)

if __name__=='__main__':
    generate()
