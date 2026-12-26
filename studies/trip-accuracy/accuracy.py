"""Guard reproduction plus dynamic and common-gain sensitivities."""
from pathlib import Path
from itertools import product
from math import sqrt
from run import LIMITS,ROOT,STUDIES,read,save,module
import settings
D=Path(__file__).parent
pack=module('pack_trials',LIMITS/'pack/model.py')


def study():
    ref=read(LIMITS/'Sensitivity.csv')
    goals=read(LIMITS/'Goal.csv')
    assert len(ref)==8 and len(goals)==108
    for g in goals:
        amp=240/(float(g['loaded_V'])*float(g['assumed_efficiency']))
        q=5/amp
        delta=q*(1-q)*52500/(54.4*float(g['kHz']))
        assert abs(amp+delta/2-float(g['goal_winding_crest_A']))<1e-6
        assert abs(sqrt(amp**2+delta**2/12)-float(g['goal_winding_RMS_A']))<1e-6
    for r in ref:
        p=r['upper']
        trial=settings.select(p,float(r['screen_A'])+1e-7,float(r['additional_rise_A']))
        assert trial[0]==int(r['trial_E96_ohm'])
        assert abs(trial[1]-float(r['early_A']))<1e-6
        assert abs(trial[2]-float(r['late_A']))<1e-6
    receipts=read(ROOT/'engineering/controls/Current.csv')
    assert all(pack.from_row(r,False).study_word==0 for r in receipts)
    eligible=next(r for r in receipts if r['case']=='pack_program')
    assert pack.from_row(eligible,True).study_word==247
    rows=[]
    for part,screen in [('R8405',13.95),('R8408',11.97),('R535',12.),('R546',8.)]:
        for rate in [50,500,50000]:
            # +20 mV guaranteed-overdrive requirement at amplifier equivalent output.
            gain={'R535':.1955,'R546':.046,'R8405':.09775,'R8408':.0985}[part]
            delay={'R535':5e-6,'R546':.0161,'R8405':.001312,'R8408':.001312}[part]
            rise=.020/gain+rate*delay
            case=settings.select(part,screen,rise)
            R,early,late=case or ('','','')
            rows.append(dict(part=part,assume_A=screen,slew_A_s=rate,rise_A=rise,
                             trial_ohm=R,early_A=early,late_A=late,
                             arrest_A=late+rise if case else '',feasible=bool(case),fit=False))
    assert any(not r['feasible'] for r in rows)
    save(D/'Thresholds.csv',rows)
    signed=[]
    for temp,L,slope,delta in product((70,100,125),(.5,5),(.01,1,10),(-1,1)):
        gain=.005+.00025*(temp-25)+.001
        sign=delta
        error=L*slope/2
        ref=2.5*(1+sign*.001)
        reverse=(ref*.1*(1+sign*.0005)+.0035*sign-ref/(1+24*(1+sign*.0005))
                  +.007*sign)/(.2*(1-sign*gain))
        signed.append(dict(temperature_C=temp,ESL_nH=L,slope_A_us=slope,
                         corner='late' if sign>0 else 'early',static_error_pct=100*gain,
                         installed_2p25_budget=gain<=.0225,
                         uncompensated_equivalent_A=error,reverse_magnitude_DC_A=reverse,
                         adverse_magnitude_at_5us_A=reverse+sign*error+5*slope))
    save(D/'Reverse.csv',signed)
    # Critical distinction between an attainable divider and nuisance immunity.
    goals=[r for r in read(STUDIES/'reservoir-ripple/Cases.csv') if r['model']=='damped']
    compare=[]
    for trial in rows:
        if not trial['feasible']:continue
        key={'R535':'crest_A','R546':'branch_RMS_A'}.get(trial['part'])
        if not key:continue
        peak=max(float(r[key]) for r in goals)
        compare.append(dict(part=trial['part'],screen=trial['assume_A'],trial_ohm=trial['trial_ohm'],
                            comparison=key,worst_A=peak,early_room_A=trial['early_A']-peak,
                            latest_room_A=trial['assume_A']-trial['arrest_A'],fit=False))
    save(D/'Clearance.csv',compare)
