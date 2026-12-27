"""AGP2923 pair envelope and deterministic challenges, offline only."""
import argparse
import csv
from itertools import product
from math import exp, hypot, sqrt
import os
from pathlib import Path
import sys

os.environ['OPENBLAS_NUM_THREADS'] = '1'
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for name in ('analysis', 'outer-loop', 'thermal'):
    sys.path.insert(0, str(HERE.parent/name))

import numpy as np
from bridge import Model
from inputs import PROPOSED, RETAINED
from records import row, verify
from stage import pair as reference_pair, wave
from winding import Curve, joint_moments, pair, solve

PHASE = ('L501', 'L502')
IPK_MIN = 76.8*.999*.024375*38.5/5.1375
IPK_MAX = 76.8*1.001*.025625*62.25/4.8625


def read(path):
    with (ROOT/path).open() as f:
        return list(csv.DictReader(f))


def bindings():
    """Use the electrical terminal order and mechanical support of both devices."""
    pins = {(r['reference'], r['pin']): r['net'].strip('/')
            for r in read('electronics/Pins.csv') if r['board']=='Power'}
    used = {(r['board'], r['reference']): r['value'] for r in read('electronics/Parts.csv')
            if r['dnp']=='0'}
    mounts = read('electronics/Mounts.csv')
    assert used['Power','U501']=='LM5170QPHPRQ1'
    assert pins['U501','44']==pins['U501','42']=='AGND'
    assert pins['U501','40']=='SYNCIN' and pins['U501','29']=='VCCA_D'
    assert used['Power','R518']=='76k8 0.1%'
    for n, ref in enumerate(PHASE, 1):
        assert used['Power',ref]=='AGP2923-103KL 10uH'
        assert pins[ref,'1']==pins[f'R59{n}','4']==f'L{n}_IN'
        assert pins[ref,'2']==pins[f'Q{n+4}02','5']==pins[f'Q{n+4}03','1']==f'SW{n}'
        assert pins[f'R59{n}','1']=='L_IN'
        assert pins[f'Q{n+4}03','5']==pins['D503','1']==pins['D503','3']=='LEG_H'
        assert used['Power',f'R59{n}']=='CSS4J-4026K-5L00F'
        a = [r for r in mounts if r['part']==ref]
        assert sum(r['bore']=='NPTH' and not r['net'] for r in a)==4
        blades = [r for r in a if r['bore']=='PTH slot']
        assert len(blades)==2
        assert {(r['pin'],r['net']) for r in blades}=={('1',f'/L{n}_IN'),('2',f'/SW{n}')}
        for b in blades:
            assert (float(b['aperture_u_mm']),float(b['aperture_v_mm']))==(1.54,4.83)
    assert [float(r['peak_A']) for r in read('verification/outer-loop/Peak.csv')
            if float(r['R_ohm'])==76800. and int(r['corner'])] == [
        round(IPK_MIN,7), round(IPK_MAX,7)]
    time = [r for r in read('verification/review/Guide.csv') if r['feature']=='blade']
    assert min(float(r['min_plate_mm']) for r in time)<0 and 0<float(time[0]['min_plate_mm'])<.003


def scalars(legs):
    i = sum(x.average() for x in legs)
    top, rms, ac = joint_moments(legs)
    dtop, drms, _ = joint_moments(legs, True)
    mean = max(x.average() for x in legs)
    p = max(x.peak for x in legs)
    prms = sqrt(max(x.average(2) for x in legs))
    pac = sqrt(max(x.average(2)-x.average()**2 for x in legs))
    exc = max(x.peak-x.average() for x in legs)
    limits = dict(mean=i/12.5, rms=rms/13., crest=top/17., ac=ac/3., excursion=(top-i)/5.1,
                  phase_mean=mean/6.3, phase_rms=prms/8.1, phase_crest=p/15.,
                  phase_ac=pac/4.8, phase_excursion=exc/8.5)
    return dict(phase_A=mean, phase_rms_A=prms, phase_ac_A=pac, phase_crest_A=p,
                phase_exc_A=exc, boost_peak_A=top, boost_rms_A=rms, boost_ac_A=ac,
                boost_exc_A=top-i, D503_peak_A=dtop, D503_rms_A=drms,
                max_ratio=max(limits.values())), [k for k,v in limits.items() if v>1.+1.e-8]


def scans():
    # Mean includes the positive 100 mA tracking allowance. The one-frame
    # vector intentionally checks a current above the repeated command.
    phases = (175., 185.)
    powers = (('A_pilot',24.,24.8,2.25),('A_forecast',24.,24.8,5.50),
              ('A_load',24.,24.8,10.324),('A_repeated',24.,24.8,11.485),
              ('A_once',24.,24.8,11.585),('B_repeated',26.,26.8,10.613),
              ('C_repeated',28.3,29.1,9.758),('240W_target',24.,24.8,240./(.85*24.)),
              ('18V_240W',18.,18.8,240./(.85*18.)),('10V4_240W',10.4,11.2,240./(.85*10.4)))
    for (label,post,up,request),minimum in product(powers,(7.2,8.1,9.0)):
        count, reject, cut, modes = 0, set(), 0, set()
        most, witness = {}, {}
        worst = -1.
        for v,h,g,l1,l2,s,a in product((.9*post,post,up),(48.,52.5),
                (99497.,100508.),(minimum,11.),(minimum,11.),(.475,.525),phases):
            legs = pair(v,h,(Curve(l1),Curve(l2)),request+.10,s,a,g)
            val, excluded = scalars(legs)
            count += 1
            modes.add('/'.join('CCM' if x.valley>1.e-10 else 'DCM' for x in legs))
            reject.update(excluded)
            cut += val['phase_crest_A']>=IPK_MIN
            most = {k:max(most.get(k,0.),z) for k,z in val.items()}
            if val['max_ratio']>worst:
                worst = val['max_ratio']
                witness = dict(worst_lv=v,worst_vh=h,worst_Hz=g,worst_L1=l1,worst_L2=l2,
                               worst_share=s,worst_deg=a)
        if request>11.679:
            reject.add('DAC')
        yield row(point=label,post=post,request_A=request,upper_A=request+.10,Lmin=minimum,
                  vectors=count,modes=' '.join(sorted(modes)),**most,**witness,
                  to_early_IPK_A=IPK_MIN-most['phase_crest_A'],early_hits=cut,
                  exclusions=' '.join(sorted(reject)) or 'none_in_current_screen')


def bias():
    # Two lookups of the same low-current slope, plus an intentionally
    # unbalanced gain case and an invalid single-phase redistribution.
    for condition, v, h, i, s in (
            ('bootstrap',23.25,24.05,2.25,.5),('forecast',23.25,49.9,5.5,.475),
            ('A',21.6,52.5,11.585,.525),('A_recovered',24.8,52.5,11.585,.525),
            ('B',25.,49.9,10.713,.475),('C',29.1,49.9,9.858,.5),
            ('untrimmed',24.8,52.5,11.585,.56),('lost_L501',24.8,52.5,5.503,0.),
            ('lost_L502',24.8,52.5,6.082,1.),('forced_survivor',24.8,52.5,11.585,1.),
            ('both_in_phase',24.8,52.5,11.585,.525)):
        angle = 0. if condition=='both_in_phase' else 175.
        for a,b,shift in ((10.,10.,0.), (9.,11.,1.), (9.,11.,.8), (11.,9.,.8),
                          (8.1,11.,0.), (9.,11.,0.)):
            legs = pair(v,h,(Curve(a,shift),Curve(b,shift)),i,s,angle)
            val,bad = scalars(legs)
            if not .475<=s<=.525:
                bad.append('sharing_or_loss')
            if not angle:
                bad.append('clock')
            for ref,x in zip(PHASE, legs):
                avg = x.average()
                loss = x.average(2)-avg*avg
                # Calculated copper only. Specified rise currents are no
                # substitute for actual harmonic and ferrite losses.
                yield row(scenario=condition,Vlow=v,Vhigh=h,share1=s,offset_deg=angle,
                          bias_scale=shift or 'fixed',ref=ref,L0=x.core.l0,
                          at_peak_uH=x.core.incremental(x.peak),
                          mode='missing' if avg==0 else 'DCM' if x.idle>1.e-9 else 'CCM',
                          rise_us=x.rise,deliver_us=x.fall,idle_us=x.idle,mean_A=avg,
                          valley_A=x.valley,crest_A=x.peak,rms_A=sqrt(x.average(2)),
                          ac_A=sqrt(loss),stored_uJ=x.core.moment(x.peak,1),
                          delta_flux_Vus=x.swing,Cu100_Rac5_W=.00336635*(avg**2+5*loss),
                          combined_peak_A=val['boost_peak_A'],combined_rms_A=val['boost_rms_A'],
                          D503_peak_A=val['D503_peak_A'],D503_rms_A=val['D503_rms_A'],
                          exclusions=' '.join(bad) or 'none_in_current_screen')


def sanity():
    # Independent crosscheck against the old stage including all modes.
    for v,h,i,l,s,deg in product((10.4,24.,31.5),(48.,52.5),(.05,2.25,11.585,18.),
                                  (8.1,10.,11.),(.475,.525),(175.,180.,185.)):
        x = pair(v,h,(Curve(l),Curve(11.)),i,s,deg)
        z = reference_pair(v,h,l,i,share=2*s-1,shift=deg,L2=11.)
        for high in (False,True):
            t,r,_ = joint_moments(x,high)
            w = wave(z,high)
            assert abs(t-w.peak)<1.e-7 and abs(r-w.rms)<1.e-7
    for a in (8.1,9.,10.,11.):
        for shift in (.80,1.):
            c = Curve(a, shift)
            points = np.linspace(0.,37.*shift,139)
            assert np.max(abs(c.current(np.array([c.moment(p) for p in points]))-points))<1.e-9
            assert abs(c.incremental(30.*shift)/a-.90)<1.e-10
    assert abs(solve(Curve(10.),24.,48.,10.,6.).peak-12.)<1.e-9

def sense():
    """Periodic estimated current, first-order filter and shunt ESL zero."""
    for l, esl, tau in product((8.1,9.),(.1,.8,1.,1.2,2.,5.),(.16,.20,.24)):
        x = solve(Curve(l),24.8,52.5,1.e6/99497.,.525*11.685)
        up, down = x.vl/l,(x.vl-x.vh)/l
        zero = esl/5.  # nH / milliohm = us
        def next_error(e,slope,t):
            r = exp(-t/tau)
            return r*e+(1.-r)*(zero-tau)*slope
        def period(e):
            return next_error(next_error(next_error(e,up,x.rise),down,x.fall),0.,x.idle)
        e0 = period(0.)/(1.-exp(-x.period/tau))
        assert abs(period(e0)-e0)<1.e-10
        ep = next_error(e0,up,x.rise)
        ef = next_error(ep,down,x.fall)
        # Continue the descending line solely to estimate comparator error.
        # Even with zero decision late, D503 may physically block a reversal.
        def residual(t):
            return x.peak+down*t+next_error(ep,down,t)
        from scipy.optimize import brentq
        z = brentq(residual,0.,x.fall+4.)
        early = max(0.,x.fall-z)
        # Linear tail I²R is not counted a second time in the heat replay.
        yield row(L_uH=l,ESL_nH=esl,RC_ns=tau*1.e3,match_nF=zero*500.,
                  crest_A=x.peak,sensed_at_crest_A=x.peak+ep,at_zero_A=ef,
                  delay_to_zero_error_ns=(z-x.fall)*1.e3,
                  excess_body_diode_W=1.1*(-down)*.5*early**2/x.period,
                  late_at_50ns_A=max(0.,-down*(z+.05-x.fall)),
                  early_IPK_margin_A=IPK_MIN-x.peak-ep,
                  screening='reject' if abs(ep)>.15 or x.peak+ep>=IPK_MIN else 'slew_trial')


def protection():
    # Independent comparator plus the integrated extrapolation. Assess
    # each arrest in flux space. Reject rather than continue past the data.
    for lv in (10.4,24.8,31.5):
        for label, core in [('constant',Curve(9.)),('low',Curve(8.1)),('stress',Curve(7.2)),
                            ('bias',Curve(9.,1.)),('hot_shift',Curve(9.,.8))]:
            for path, i, delay in (('active',14.2,.18),('late',14.2,.25),
                    ('EN_typ',14.2,2.),('local_OV',14.2,5.),('IPK_trial',IPK_MAX,.25),
                    ('IPK_slow',IPK_MAX,.75),('27A_stress',27.,0.)):
                # Source may remain live until both gates and front current
                # cease. Minimum rectifying node 46 V. Counterexample below.
                m = core.moment
                dv = 46.-lv
                injected = lv*delay
                stop = m(i)+injected
                beyond = stop>m(core.sections[-1][1])
                peak = '' if beyond else float(core.current(stop))
                if not beyond:
                    t = stop/dv
                    stored = m(peak,1)
                    source = stored-m(i,1)+stored*lv/dv
                    tail = 46.*stored/dv
                    assert abs(source+m(i,1)-tail)<1.e-7
                    i2t = (m(peak,2)-m(i,2))/lv+m(peak,2)/dv
                yield row(path=path,core=label,LV=lv,pickup_A=i,delay_us=delay,
                          to_15A_us=(m(15.)-m(i))/lv,arrest_A=peak,
                          min_L_uH='' if beyond else core.incremental(peak),
                          stored_uJ='' if beyond else stored,
                          source_after_pickup_uJ='' if beyond else source,
                          delivered_uJ='' if beyond else tail,
                          freewheel_us='' if beyond else t,
                          pickup_to_zero_us='' if beyond else t+delay,
                          blade_I2t_A2us='' if beyond else i2t,
                          screen='outside_curve' if beyond else
                          'exceeds_15A' if peak>15. else 'peak_trial_only')


def duty_steps(model):
    # Reuse the #50 switching controller with two actual current sensors.
    # During the transfer ramp missing response of one leg can hide behind
    # the aggregate. Gain mismatch and mid-flight opening are separate tests.
    for case, driver, v, h, now, then, prior, preload, loss in [
        ('retuned',PROPOSED,23.25,49.9,2.25,5.5,.100,0.,0),
        ('fitted',RETAINED,23.25,49.9,2.25,5.5,.47,0.,0),
        ('boundary_up',PROPOSED,24.,48.,9.,11.585,.1,0.,0),
        ('boundary_down',PROPOSED,24.,48.,11.585,9.,.1,0.,0),
        ('abrupt',PROPOSED,24.,48.,.25,11.585,.1,0.,0),
        ('SS',PROPOSED,23.25,24.05,0.,2.25,.1,0.,0),
        ('SS_stale',PROPOSED,23.25,24.05,0.,2.25,.1,2.,0),
        ('SS_skew',PROPOSED,23.25,24.05,0.,2.25,.1,2.,2),
        ('missing_L501',PROPOSED,24.8,52.5,11.585,11.585,.1,0.,1),
        ('missing_L502',PROPOSED,24.8,52.5,11.585,11.585,.1,0.,2)]:
        for gain in (.0,.05,.09):
            legs = []
            for index, l in enumerate((9.,11.),1):
                d = list(driver)
                d[4] *= (1.-gain if index==1 else 1.+gain)
                mem = [preload,0.,0.] if not now else model.phase(
                    d,v,h,l,now/2.,n=43000 if prior==.47 else 5000)[:3]
                w = []
                for k in range(1500):
                    target = then+(now-then)*exp(-10.*k/(3920.*prior))
                    ss = 8. if now or index==loss else min(8.,10.*k*25.e-6/.022)
                    pulse = model.phase(d,v,h,l,target/2.,initial=mem,ss=ss)
                    mem = pulse[:3].copy()
                    if not now and case=='SS':
                        mem[0] = min(mem[0],ss-mem[1]*d[1]/(d[1]+d[2]))
                    w.append(pulse)
                arr = np.array(w)
                if now and loss==index:
                    arr[:,3:]=0.
                legs.append(arr)
            both = np.array(legs)
            avg = both[:,:,3].sum(axis=0)
            residual = np.flatnonzero(abs(avg-then)>.01*then)
            final = both[:,-100:,3].mean(axis=1)
            share = max(final)/sum(final) if sum(final) else 1.
            peak = float(np.max(both[:,:,5]))
            yield row(case=case,gain_error=gain,from_A=now,to_A=then,
                      L501_mean_A=final[0],L502_mean_A=final[1],heavier_share=share,
                      high_cycle_mean_A=max(avg),L501_peak_A=max(legs[0][:,5]),
                      L502_peak_A=max(legs[1][:,5]),peak_cycle_rms_A=sqrt(both[:,:,9].max()),
                      actual_at_2ms_A=avg[200],L501_CC_DCM_changes=np.count_nonzero(
                          np.diff(legs[0][:,2]>1.e-8)),L502_CC_DCM_changes=np.count_nonzero(
                          np.diff(legs[1][:,2]>1.e-8)),
                      last_outside_1pct_us=10*int(residual[-1]) if residual.size else '',
                      screen='reject' if loss or share>.525+1.e-6 or peak>13.70
                          or abs(avg[-1]-then)>.1 else 'partial')


def sorting():
    # Bound a single phase using dI/dt <= V/Lmin. A waveform attaining the
    # peak must fit the inductor rise and fall triangles under its mean.
    for low, rec, command in ((24.,24.8,11.485),(26.,26.8,10.613),(28.3,29.1,9.758)):
        for threshold in (IPK_MIN,13.70):
            for ind in (7.2,8.1,8.6,8.8,9.,9.2,10.):
                # Max F at VH/2 clamped to the active LV range.
                v = min(rec,26.25)
                span = v*(1.-v/52.5)*1.e6/99497./ind
                allow = threshold-.15
                peak_room = allow**2/(2.*span) if allow<=span else allow-span/2.
                i = min(peak_room/.525,6.3/.525,12.5)
                cmd = int(1000.*min(command,i-.10))/1000.
                power = (cmd-.1)*low*.85
                yield row(loaded_V=low,recovery_V=rec,start_request_A=command,
                          first_pickup_A=threshold,guard_A=.15,min_diff_uH=ind,
                          zero_bias_min_if_10pct_uH=ind/.9,
                          mu_phase_max_A=peak_room,command_A=cmd,
                          branch_W_if_85pct=power,three_after_10pct_W=.9*(3.*power-1.860673),
                          screen='below_ripple_floor' if ind<8.1 else
                          'reduce_for_peak' if cmd<command else 'check_remaining_limits')

def coupled():
    # Both windings conducting. A phase held at zero by diode emulation
    # is modeled separately as open, not as a shorted winding.
    for low,high,k in product((9.,9.5,10.), (10.,11.), (0.,.01,.03,.05,.10)):
        mutual = k*sqrt(low*high)
        values = []
        for v,h,polarity in product((21.6,24.8,29.1),(48.,52.5),(-1.,1.)):
            m = polarity*mutual
            for a,b in product((v,v-h),repeat=2):
                x = (a*high-b*m)/(low*high-m*m)
                y = (b*low-a*m)/(low*high-m*m)
                values += [a/x,b/y]
        yield row(L1_uH=low,L2_uH=high,abs_k=k,M_uH=mutual,
                  least_V_over_slew_uH=min(values),most_V_over_slew_uH=max(values),
                  min_differential_eigen_uH=.5*(low+high-hypot(high-low,2.*mutual)),
                  screen='retest' if min(values)<9. or max(values)>11. else 'sampled')


def kits(heat):
    # No reserve release. Illustrate heat of maximum repeated request and
    # capacity at negative tracking error using the same hypothetical floor.
    stacks = [r for r in read('verification/outer-loop/Stack.csv')
              if r['case'] in ('unity','stronger_U405','stronger')]
    for item in stacks:
        eta = float(item['boost_floor'])
        for v, cmd in ((24.,11.485),(26.,10.613),(28.3,9.758)):
            request = (cmd-.1)*v*eta
            available = 3.*(int(1000.*request)/1000.)-1.860673
            spare = .9*available-float(item['need_W'])
            for r in heat:
                if (r['post_V']!=v or abs(r['boost_A']-cmd-.1)>1.e-6 or
                    r['air']!='installed' or r['contact']!='screen' or not r['blade_K_W']):
                    continue
                failed = []
                if spare<=0.: failed.append('budget')
                if r['efficiency_excluding_aux']<eta: failed.append('conversion')
                if r['to_floor_limit_K']<0.: failed.append('floor')
                if max(r['L501_C'],r['L502_C'])>97.: failed.append('winding')
                # Two independently assessed link losses, same R comparison
                # as #2. At 65 C the 0.5 W illustration is much narrower.
                limit = (r['DC_W']/46.)**2+.5**2
                estimates = .021*limit
                yield row(case=item['case'],test=r['test'],post=v,request_adc_A=cmd,
                          input_floor=eta,needed_W=float(item['need_W']),
                          three_margin_W=spare,inlet_C=r['inlet_C'],
                          to_floor_limit_K=r['to_floor_limit_K'],
                          trial_post_to_branch=r['efficiency_excluding_aux'],
                          predicted_link_each_W=estimates,at_65C_W_left=.50-estimates,
                          at_60C_W_left=.90-estimates,
                          independent_6p3A_W=.021*(6.3**2+.5**2),
                          failures_except_fuse=' '.join(failed) or 'none_in_subset')



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('--check',action='store_true')
    dest.add_argument('--write',action='store_true')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Leave assertions enabled')
    bindings()
    sanity()
    from heating import thermal, blades
    reports = {'Envelope.csv':list(scans()), 'Bias.csv':list(bias()), 'Arrest.csv':list(protection()),
               'Sense.csv':list(sense()), 'Steps.csv':list(duty_steps(Model())),
               'Selection.csv':list(sorting()),'Temperature.csv':list(thermal(read)),
               'Blades.csv':list(blades(read))}
    reports['Coupling.csv'] = list(coupled())
    reports['Kits.csv'] = list(kits(reports['Temperature.csv']))
    a,b,c = (q for q in reports['Envelope.csv'] if q['point']=='A_repeated')
    assert 'phase_excursion' in a['exclusions'] and b['early_hits'] and not c['early_hits']
    s = {x['case']:x for x in reports['Steps.csv'] if not x['gain_error']}
    assert s['SS_stale']['screen']==s['fitted']['screen']=='reject'
    assert s['SS']['L501_peak_A'] < 2. and s['boundary_up']['L502_CC_DCM_changes']==1
    assert all(s['missing_'+k]['screen']=='reject' for k in PHASE)
    assert any(r['screen']=='outside_curve' for r in reports['Arrest.csv'])
    assert min(x['max_core_each_for_floor_W'] for x in reports['Temperature.csv'])<0.
    verify(HERE,reports,args.write)
    print('HOLD | Two direct AGP2923-103KL, zero admitted commands')


if __name__=='__main__':
    main()
