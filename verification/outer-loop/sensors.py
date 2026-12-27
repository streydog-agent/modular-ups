"""Measurement headroom, CMR limitations, analog filtering and held commands."""
from itertools import product
from math import pi,sin,cos,log10
import numpy as np
from inputs import OMEGA,QUALITY,bank
from records import row
from survey import step
from studies import handoff_case
from inputs import corner,handoff


def alias():
    # A single 1 kHz control aperture is consumed from the 8 ksps streams.
    # A coherent multiple of either clock can look like slow load or offset.
    w=2.*pi
    for corner,factor,q in [('slow',.80,QUALITY),('nom',1.,QUALITY),
                             ('high',1.20,QUALITY),('high_Q',1.2,.90)]:
        pole=OMEGA*factor*1.e6
        for hz in (12.,119.8,240.,500.,1000.,2000.,4000.,8000.,12000.,
                   90000.,99497.,100000.,100508.,200000.,300000.,1000000.):
            x=hz*w/pole
            g=1./(1.-x*x+1j*x/q)
            f8=abs(hz-8000.*round(hz/8000.))
            f1=abs(hz-1000.*round(hz/1000.))
            # The load estimator is applied *after* sampling. Its gain is
            # not bounded by the analog Nyquist bandwidth in the raw path.
            a=2.*cos(w*.120)
            gain=abs((2.*cos(w*f1*.001)-a)/(2.-a))
            lag_us=(1.+x*x)/(q*((1.-x*x)**2+(x/q)**2)*pole)*1.e6
            yield row(case=corner,fc_Hz=pole/w,Q=q,hz=hz,sample_alias_Hz=f8,
                      control_alias_Hz=f1,filter_dB=20.*log10(abs(g)),lag_us=lag_us,
                      phase_deg=np.angle(g)*180./pi,
                      per_V_input_mV=abs(g)*1000.,predictor_per_W=gain*abs(g),
                      screen='characterize_alias')


def readback():
    # Include ∆I caused by denominator variation of the head-current channel.
    for ambient in (25.,55.,85.,125.):
        for amps in (-6.,0.,1.,11.,22.23,25.,35.):
            a=1.5+.040*amps
            error=(8.e-6+abs(ambient-25.)*.10e-6)/.0002
            half=3./4096./2.
            count=a/3.*4096.
            yield row(temp_C=ambient,load_A=amps,pin_V=a,ADC_count=count,
                      LSB_mA=1000.*half*2./.040,raw_offset_mA=error*1000.,
                      worst_A_with_0p5pct=error+.005*abs(amps)+half/.04,
                      total_budget_A=.050+.005*abs(amps)+half/.04,
                      range_only='linear_trial' if .05<a<2.95 else 'rail',
                      screen='calibrate' if error<=.05 else 'needs_temperature_correction')


def sense():
    # Independent per-leg shunt and GCS extremes. GCS(10mV) only at 25 C,
    # GCS(50mV) at the stated conditions. Neither is a command calibration.
    for mv,gain in [(10.,(45.,51.)),(50.,(49.25,50.75))]:
        for g1,g2,r1,r2 in product(gain,gain,(.9725,1.0275),(.9725,1.0275)):
            a,b=50./(g1*r1),50./(g2*r2)
            peak=max(a,b)/(a+b)
            scale=.5*(a+b)
            yield row(at_mV=mv,Gcs1=g1,Gcs2=g2,R1_mohm=r1*5.,R2_mohm=r2*5.,
                      untrimmed_ratio=scale,larger_share=peak,
                      nominal_equivalent_shift_A=11.485*(scale-1.),
                      screen='calibration_required' if peak<=.525 else 'share_refuse')


def peak():
    for resistor in (40000.,60400.,76800.):
        for sign in (-1,0,1):
            r=resistor*(1.+.001*sign)
            current=(25.+.625*sign)*1.e-6
            gain={-1:.0385,0:.048,1:.06225}[sign]
            shunt=.005*(1.-.0275*sign)
            voltage=current*r
            threshold=gain*voltage/shunt
            yield row(R_ohm=resistor,corner=sign,source_uA=current*1e6,
                      Vpin=voltage,gain_mV_V=gain*1e3,shunt_mohm=shunt*1e3,
                      peak_A=threshold,eq13_typical_A=1.10e-6*resistor/.005,
                      screen='test_condition' if resistor==40000. else 'extrapolation_only')


def convergence(model):
    for task in ('normal','pilot','loss'):
        for h in (2.,1.,.5):
            if task=='pilot':
                p,d=corner(bank(handoff(h_us=h,event_us=40260.,duration_us=70000.)),'slow')
                y,z=model.run(p,d,spacing=2.)
            else:
                p,d=step('AAA','slow',0.,970.,h_us=h,duration_us=83000.,selected=True)
                if task=='loss':
                    p.update(stop_us=64500.,lost=1,duration_us=64900.)
                y,z=model.run(p,d,spacing=2.)
            selection=y['usec']>=p['event_us']
            yield row(case=task,h_us=h,head_min_V=np.min(y['bus'][selection]),
                      cap_min_V=np.min(y['bank'][selection]),peak_post_A=np.max(y['battery0']),
                      max_phase_A=np.max(y['peak0']),primary_min_V=z['min_pri'],
                      confirm_us=y['confirm'][-1],peak_fixed_point_nV=z['max_res']*1.e9,
                      screen='grid_sensitivity')


def reports(model):
    return {'Alias.csv':list(alias()),'Monitor.csv':list(readback()),
            'Sharing.csv':list(sense()),'Peak.csv':list(peak()),
            'Convergence.csv':list(convergence(model))}
