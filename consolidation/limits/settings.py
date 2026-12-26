"""Calculate *conditional* hardware pickups and physical intercepts, never a power authorization."""
from pathlib import Path
from math import isfinite, sqrt
import csv
from reservoir.parts import MPN, ripple_probe
D=Path(__file__).resolve().parent
E96=[100,102,105,107,110,113,115,118,121,124,127,130,133,137,140,143,
     147,150,154,158,162,165,169,174,178,182,187,191,196,200,205,210,
     215,221,226,232,237,243,249,255,261,267,274,280,287,294,301,309,
     316,324,332,340,348,357,365,374,383,392,402,412,422,432,442,453,
     464,475,487,499,511,523,536,549,562,576,590,604,619,634,649,665,
     681,698,715,732,750,768,787,806,825,845,866,887,909,931,953,976]
settings=[0]+[i*decade for decade in (1,10,100,1000) for i in E96]
assert len(E96)==len(set(E96))==96
def save(name,rows):
    with (D/(name+'.csv')).open('w') as stream:
        out=csv.DictWriter(stream,fieldnames=list(rows[0])+['authorized_W','release'],lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow(dict({k:round(v,7) if type(v)==float else v for k,v in row.items()},authorized_W=0,release='HOLD'))
def crossing(part,r,side):
    """Monotonic extremes including gain, bias, divider and offset. side +1 means late trip."""
    s=side
    ref=2.5*(1+s*.001)
    tap=ref/(1+(r/10000)*(1-s*.0005))
    if part=='R8405':
        return (tap+s*(.010+.0035+.005))/(.1*(1-s*.0225))
    if part=='R8408':
        # R501 +/-1.3%, 20 V/V +/-0.1%. Independent force taps add 0...0.5 milliohm.
        gain=20*(1-s*.001)*(.005*(1-s*.013)+(.0005 if s<0 else 0))
        return (tap+s*(.007+.0035+.005))/gain
    if part=='R535':
        return (tap+s*(.007+.0035)-.1*ref*(1-s*.0005))/(.2*(1-s*.0225))
    if part=='R546':
        rms=(tap+s*(.007+.005))/(1-s*.055)
        return (rms*(1+3*(1+s*.0005))+s*.0035)/(.2*(1-s*.0225))
    raise ValueError(part)

def select(part,allowable_A,extra_A):
    """Largest reachable pickup whose latest detection plus *measured* rise fits the path."""
    if any(type(v) not in (float,int) or not isfinite(v) for v in (allowable_A,extra_A)):
        return None
    if extra_A<0 or allowable_A<=extra_A:return None
    for i,r in enumerate(settings):
        early,late=[crossing(part,r,s) for s in (-1,1)]
        if late+extra_A>allowable_A:continue
        if early<=0:return None
        if part in ('R8405','R8408') and early*.09775<.054:return None
        if i:assert crossing(part,settings[i-1],1)+extra_A>allowable_A
        return r,early,late
    return None

def generate():
    fit=[]
    def trial(part,basis,limit,extra):
        result=select(part,limit,extra)
        assert result is not None
        r,early,late=result
        fit.append(dict(upper=part,scenario=basis,screen_A=limit,additional_rise_A=extra,
                        trial_E96_ohm=r,lower_ohm=10000,early_A=early,late_A=late,
                        late_plus_rise_A=late+extra,fitted='NO'))
        return early
    # Illustrate sensitivity. These are neither selected operating settings nor hot ratings.
    trial('R8405','U401 nominal coordination only',12*50/(43000*.001),0)
    trial('R8405','same plus illustrative ramp',12*50/(43000*.001),.020/.09775+50*.001312)
    # Component stress examples only. The hot winding and minimum transient
    # interrupt budget, once measured, must be evaluated simultaneously.
    for f in (90,100):
        pp=52.5e3/(4*54.4*f)
        target=sqrt(12**2-pp**2/12)
        trial('R8408',f'L501 12 Arms target at {f} kHz',target,0)
        trial('R8408',f'L501 target plus illustrative ramp {f} kHz',target,.020/.0985+50*.001312)
    # Current scale tests only. Fuse label is no proof of hot use. No pulse rating inferred.
    trial('R546','branch fuse catalog current only',10.,0)
    trial('R535','full 2.5 V comparator reference only',crossing('R535',0,1),0)
    save('Sensitivity',fit)
    for part in ('R8405','R8408','R546','R535'):
        for inv in (None,-1,0,float('nan'),float('inf')):assert select(part,inv,0) is None
        assert select(part,8,None) is None
        for i in range(1,2001):
            a=i/100
            b=select(part,a,.15)
            if b:assert b[1]>0 and b[2]+.15<=a
    # Command reach at U501.45. Extrapolation with dc gain uncertainty, never an allowable current.
    nominal=2.5*(1+1800/10000)/(1+109*(1/1e4+1/170e3))
    high=(2.5*1.004+.003+.000002*3920*1.0035)*(1+.18*1.0035/.9965)
    high=high/(1+99.65/10150)+.005
    print(f'U501 nominal {nominal:.5f} V, {4*nominal:.4f} A, high probe incl 0.1 A tracking {high*.0203/.004935+.1:.3f} A')
    # Test how much current is required at the goal. The bank pulse RMS
    # excludes circulating current. See reservoir/model.py for actual sharing estimates.
    table=[]
    for temp in (105,125):
        for f in (90,100):
            for v in (10.4,12,18,22,24,24.4,26,28,31.5):
                for eta in (.8,.88,.94):
                    need=240/(v*eta)
                    q=eta*v/48
                    pp=q*(1-q)*52.5e3/(54.4*f)
                    peak=need+pp/2
                    pulse=sqrt(q*(1-q)*need**2+q*pp**2/12)
                    clip=.0385*24.375e-6*68100*.999/.005065
                    table.append(dict(C502=MPN,kHz=f,temp_probe_C=temp,loaded_V=v,assumed_efficiency=eta,
                        goal_boost_A=need,goal_branch_A_at_46V=240/46,goal_branch_A_at_48V=240/48,
                        command_nominal_headroom_A=4*nominal-need,goal_winding_crest_A=peak,
                        goal_winding_RMS_A=sqrt(need*need+pp**2/12),U501_early_headroom_A=clip-peak,
                        total_local_pulse_RMS_A=pulse,C502_single_tone_probe_A=ripple_probe(f,temp)))
    save('Goal',table)
    print('PASS 8,000 divider fits, missing-data tests and',len(table),'goal probes')
if __name__=='__main__':generate()
