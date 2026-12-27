"""K401/R414/K402 precharge, closure, resistor and measurement stresses."""
from math import exp,log,sqrt,atan
from itertools import product
from records import row
from pilot import leakage,C_G
from inputs import TRANSFER,PRIMARY
from energy import root


def tails():
    for item in leakage():
        if item['case'] not in ('matched','named_DCL','all_rated'):
            continue
        post=item['post_V']
        # 220k/20k low-side branch allocated separately to monitor U405.
        # Its other ladder loads PROT ahead of K401, already under input allowance.
        divider=post/(240000.*.999)*1000.
        for name,rs,tol,limit,err in [
                ('original',22.,.05,84.,10.),
                ('lower_R',11.,.05,45.,2.),
                ('proposed',22.,.05,92.,2.),
                ('selected_R',22.,.02,95.,1.),
                ('laboratory',22.,.01,97.3,.5),
                ('ideal_measurement',22.,.01,98.,0.)]:
            j=(item['subtotal_mA']+divider)*1.e-3
            rmin=rs*(1.-tol)
            rmax=rs*(1.+tol)
            r=rmax+.20
            permitted=min(100.,4.5*rmin)
            goal=(limit-err)*.001
            assert limit+err<=permitted
            # Charge for 48.4 V from a separately observed post-4.5 V.
            ramp=.5*C_G*(48.4**2-(post-4.5)**2)/(24.-.04*48.4)
            remaining=20.-2.-ramp
            q=exp(-(remaining-.10)/(r*C_G))
            imax=(goal-post*q)/(r*(1.-q))
            applicable=min(.00375,imax) if name=='proposed' else imax
            tail=hold=None
            if j*r<goal:
                tail=.100+r*C_G*log((post-r*j)/(goal-r*j))
                hold=tail+ramp+2.
            heat=post**2/rmin
            i2t=post**2*C_G/(2.*rmin)+2.*post*C_G*j+j*j*(tail or 27.002)
            # No heatsink credit beyond a demonstrated <=85 C case.
            pmax=(175.-85.)/1.5
            ok=hold and hold<=20. and j<=applicable and heat<pmax and post<=29.2
            yield row(loading=item['case'],option=name,post_V=post,
                      Rmin_ohm=rmin,Rmax_ohm=rmax,measured_mV=limit,error_mV=err,
                      allowed_true_mV=permitted,true_goal_mV=goal*1000.,
                      added_divider_uA=divider*1e3,known_mA=j*1e3,
                      time_limit_mA=imax*1e3,trial_limit_mA=applicable*1e3,
                      remaining_all_uA=(applicable-j)*1e6,
                      asymptotic_mV=j*r*1000.,tail_dwell_s=tail or '',ramp_s=ramp,
                      with_2s_s=hold or '',peak_A=post/rmin,RC_A2s=i2t,
                      pulse_J=i2t*rmax,stall_W=heat,stall_27s_J=heat*27.002,
                      hot_continuous_W=pmax,case_C_limit=175.-heat*1.5,
                      screen='arithmetic_only' if ok else 'refuse')


def detector():
    # Trial two 110k+110k over 20k identical Kelvin dividers,
    # k=1/12, 180 V/V difference gain, centred at 1.5 V.
    for label,mismatch,ratio,off,ib,trip,other in [
            ('held',10.,.00020,9.,.70,.009,.00021),
            ('untrimmed',100.,.0010,12.,.90,.012,.00030),
            ('open',10000.,.01,12.,2.,.012,.00030)]:
        for v in (24.,29.2,31.5):
            cm=v*mismatch*1.e-6
            vamps=(3.+2./180.)*off*1e-6*12.
            bias=ib*1e-9*(2.*220000.+2.*1000.*12.)
            # Mismatch between gain resistors acts on the attenuated
            # common mode. Each ratio is limited independently.
            stage=2.*ratio*abs(v-1.5*12.)/(1.+180.*(1.-ratio))
            gain=ratio*.094
            comp=trip/15.
            total=cm+vamps+bias+stage+gain+comp+other
            yield row(option=label,upper_post_V=v,divider_ratio_diff_ppm=mismatch,
                      each_ratio_ppm=1.e6*ratio,each_amplifier_uV=off,each_bias_nA=ib,
                      comp_total_mV=trip*1e3,divider_CM_mV=cm*1000.,
                      offset_mV=vamps*1000.,bias_mV=bias*1000.,
                      stage_CM_mV=stage*1000.,gain_mV=gain*1000.,
                      ref_and_noise_mV=other*1000.,input_total_mV=total*1e3,
                      low_threshold_mV=92.-1000.*total,high_threshold_mV=92.+1000.*total,
                      screen='acceptance_target' if total<=.002 else 'refuse')


def closure():
    # Exact passive scalar RLC step. No voltage/equilibration credit
    # for a branch hidden by a diode. No hot switching authorization.
    for label,c in [('low',177.756e-6),('local',C_G-.058752),('all',C_G)]:
        for delta,r,l in product((.094,.30,1.),(.003,.010,.030,.065),(.5e-6,.83e-6,2.e-6)):
            a=r/(2.*l)
            b=1./(l*c)
            if a*a<b:
                w=sqrt(b-a*a)
                peak_time=atan(w/a)/w
            else:
                w=sqrt(a*a-b)
                peak_time=log((a+w)/(a-w))/(2.*w) if w else 1./a
            ideal=delta*sqrt(c/l)
            peak=ideal*exp(-a*peak_time)
            # All leakage and the 0.60 A raw excursion remain charged.
            pin=root(24.-.035*(peak+.075)-.120*.135,.120,TRANSFER/.8+PRIMARY)
            total=peak+.075+.0045+.135+.60+(TRANSFER/.80+PRIMARY)/pin
            yield row(island=label,C_mF=1e3*c,residual_mV=1e3*delta,
                      R_mohm=r*1e3,L_uH=l*1e6,step_uJ=.5*c*delta**2*1.e6,
                      zero_R_A=ideal,first_peak_us=peak_time*1e6,peak_A=peak,
                      total_S01_A=total,first_pickup_A=12.553,
                      screen='scalar_only' if total<12.553 and delta<=.094 else 'refuse')


def reports():
    return {'Tail.csv':list(tails()),'U405.csv':list(detector()),'Bypass.csv':list(closure())}
