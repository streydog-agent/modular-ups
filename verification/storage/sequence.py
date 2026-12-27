"""Passive precharge and conditional dead-state examples, SI internally."""
from itertools import product
from math import exp, log

import bank as b
from inventory import ROOT, rows

C551 = 2.2e-6*1.38
PILOT = b.MAX + b.LOCAL + C551
# Conservative endpoint with all three stores interconnected through failed barriers.
ALL_LOCAL = b.MAX + 3*(b.LOCAL + C551)
# Trial bounds on actual hot, isolated capacitances. Characterize all paths.
CIN = .001
COUT = .0036 + .1e-6*1.38
VPROOF = .40
T = 60.


def leak(v):
    # HeadZero and SourceZero test injectors grounded. Calculate the upper static
    # divider load, including three BUS_TAPs. No leakage credit against other draw.
    rz = 499e3*.999 + 1/(1/(567.1e3*.999) + 1/(3.90e6*.99))
    head = 16/rz + 1/970e3 + 6/9.7e6 + 1/(195.6e3*.999) + 2/(200.6e3*.999) + 3/1.94e6
    # U91241 bus tap across the reachable head, 0.1% installed trial.
    # K2501 opens all other U91011 draws during passive head precharge.
    head += 1/(201e3*.999)
    local = 8/rz + 2/1.94e6 + 2/8e6 + 1/320.1e3
    # Optional PhotoMOS. 10 uA per can switch, including one on CAP_P.
    return v*head+6*10e-6, v*local+10e-6+10e-6


def leakage():
    for v in (11.,24.,29.2,31.5):
        head, local = leak(v)
        for case, per, other in (('budget',.00010,0.),('T4_sensor_omitted',.00010,-v/(201e3*.999)), ('aged_example',.00025,0.),
                ('five_min_rated',b.LEAK,0.),('active_LM5170',.00010,.001),
                ('one_dump_closed',.0001,v/970), ('main_dump_closed',.0001,v/213.4)):
            c502 = .01*820*80*1e-6
            total = head+local+6*per+other+c502
            yield dict(post_V=v,case=case,head_network_mA=head*1000,leg_network_mA=local*1000,
                       C502_mA=c502*1000, one_LLS_mA=per*1000, other_mA=other*1000,
                       trial_total_mA=total*1000, left_to_3mA_uA=(.003-total)*1e6,
                       left_per_LLS_uA=(.003-head-local-c502-other)*1e6/6,
                       result='partial_only' if total<=.003 else 'refuse')


def ramp():
    # Include failure of either SET or DIV network, counting only the
    # remaining physically independent monostable in that case.
    times = {r['timer']: float(r['max_s']) for r in rows(ROOT/'verification/tap/Times.csv')}
    maximum = max(times['U97201'],times['U97203'])
    for v, (label,c), tol, ma in product((11.,24.,29.2,31.5),
            (('legacy',.055), ('one_pilot',PILOT), ('three_fault',ALL_LOCAL),
             ('local_only',b.LOCAL+C551)),(.01,.05),(1,2.5,3,3.2,3.5,4,16)):
        rmin = 22*(1-tol)
        rmax = 22*(1+tol)
        # 200 mOhm differential head path used only for RC convergence.
        # Treat the full drop as residual, even though it is not all across K402.
        r = rmax+.20
        meas = .088 if tol==.01 else .084
        assert meas+.010 <= min(.1,.0045*rmin)
        target = meas-.010
        i = ma*.001
        sec = None
        if r*i<target:
            sec = .100+r*c*log((v-r*i)/(target-r*i))
        # Model ramp to 48.4 V from a proved head starting no lower than post-4.5.
        # Separately demand measured forward drops, dV/dt and signed current.
        start = max(0.,v-4.5)
        rise = c/2*(48.4**2-start**2)/(12-.020*48.4)
        if label=='local_only':
            rise = 0.
        total = sec + rise + 2. if sec else None
        pk = v/rmin
        # RC with standing current. Stall is a separate credible failure.
        i2t = v*v*c/(2*rmin) + 2*v*c*i + i*i*(sec or maximum)
        yield dict(post_V=v, reach=label, C_mF=c*1000, R414_min_ohm=rmin,
                   R414_max_ohm=rmax, load_mA=ma, asymptote_mV=r*i*1000,
                   measured_limit_mV=meas*1000, design_residual_mV=target*1000,
                   ramp_s=rise, tail_incl_dwell_s=sec, hold_s=total, peak_A=pk,
                   stalled_W=v*pk, stalled_max_timer_J=v*pk*maximum,
                   RC_I2t_A2s=i2t, RC_upper_J=rmax*i2t,
                   result=('timing_only' if total and total<=20 and ma<=3 and
                           label in ('one_pilot','local_only') else 'refuse'))


def inverter():
    # Hypothetical input stores. The NTS data sheet does not supply these values.
    for cap, ma in product((.001,.002,.005,.010), (0.,.5,1.,5.,25.)):
        r = 105.
        v = 52.5
        asymptote = ma*.001*r
        goal = .078
        sec = r*cap*log((v-asymptote)/(goal-asymptote))+.1 if asymptote<goal else None
        yield dict(Ctrial_mF=cap*1000, off_mA=ma, R2401_min_ohm=95, R2401_max_ohm=105,
                   peak_A=v/95, stalled_W=v*v/95, Ccharge_J=cap*v*v/2,
                   asymptote_mV=asymptote*1e3, to_78mV_s=sec,
                   result='unknown_module' if sec else 'no_convergence')


def resistor():
    # Case temperature is not ambient. Values beyond the continuous limit need
    # a hot pulse curve and/or another part. No cold graph extrapolation.
    for ref, qty, w in (
            ('R414',1,31.5**2/20.9), ('R2401',1,52.5**2/95),
            ('R91106',1,31.5**2/11.4), ('R91106_split',2,31.5**2/22.8),
            ('R91206',1,11**2*3.465), ('R2103',1,52.5**2/(150*.95))):
        for case in (65,85,105):
            watts = (175-case)/1.5
            yield dict(ref=ref, units=qty, case_C=case, per_part_W=w,
                       per_part_rating_W=watts, steady_layer_C=case+w*1.5,
                       result='thermal_only' if watts>=w else 'hot_pulse_required')


def stores():
    # Name, maximum uF, initial V, maximum R, minimum R, closure latency s.
    # The bypassed, stuck-open and isolated cases must stay separate.
    return (
        ('can_NC',9792,52.5,1080,970,.001),
        ('can_910_trial',9792,52.5,1005.5,864.5,.001),
        ('can_NC_failed',9792,52.5,10.3e6,9.7e6,0.),
        ('head_main_only',58752,52.5,226.6,213.4,.020),
        ('head_revised_main_only',58752,52.5,157.5,142.5,.020),
        ('head_six_NC_only',58752,52.5,1080/6,970/6,.001),
        ('head_both',58752,52.5,1/(6/1080+1/226.6),1/(6/970+1/213.4),.020),
        ('head_revised_both',58752,52.5,1/(6/1080+1/157.5),1/(6/970+1/142.5),.020),
        ('head_permanent_only',58752,52.5,1/(6/10.3e6+1/1.03e6),1/(6/9.7e6+1/.97e6),0.),
        ('C502_legacy',1131.6,52.5,10300,9700,.020),
        ('C502_new',1131.6,52.5,8496,7954,.001),
        ('C502_one_divider_only',1131.6,52.5,1.0661e6*1.001,1.0661e6*.999,0.),
        ('HV_local_R580_open',13.21*1.38,52.5,339900,320100,0.),
        ('C502_and_local',b.LOCAL*1e6,52.5,8496,7954,.001),
        ('post_dock',1.,31.5,22660,21340,0.),
        ('pre_tap_trial',1.,31.5,1.03e6,.97e6,0.),
        ('primary_present_864',864,52.5,33000,33000,0.),
        ('primary_present_1080',1080,52.5,33990,32010,0.),
        ('primary_181',1000,52.5,7725,7275,0.),
        ('primary_221',1400,52.5,7725,7275,0.),
        ('output',COUT*1e6,13,3399,3201,0.),
        ('output_with_SYS12',COUT*1e6+199.1*1.38,13,3399,3201,0.),
        ('SYS12_split_trial',199.1*1.38,13,10300,9700,0.),
        ('SYS5_raw',376*1.38,6,10300,9700,0.),
        ('SYS3_raw',376*1.38,4,6690*1.03,6690*.97,0.),
        ('SYS10_raw',88.1*1.38,13,10620*1.03,10620*.97,0.),
        ('brake12_trial',1800+1.1*1.38,13,7725,7275,0.),
        ('brake5_trial',1800+2.3*1.38,6,7725,7275,0.),
        ('inverter_2mF_trial',2000,52.5,5356,5044,0.),
        ('inverter_5mF_trial',5000,52.5,5356,5044,0.),
    )


def dead():
    for name,uf,volts,high,low,tclose in stores():
        c = uf*1e-6
        decay = exp(-(T-tclose)/(high*c))
        at60 = volts*decay
        room = (VPROOF-at60)/(high*(1-decay))
        for microamps in (0.,10.,100.):
            current = microamps*1e-6
            v = at60 + high*current*(1-decay)
            threshold = VPROOF-high*current
            sec = (tclose+high*c*log((volts-high*current)/threshold)
                   if threshold>0 else None)
            # Unpowered, non-replenished dielectric absorption sensitivity.
            # A fraction of the combined C retains its original polarization.
            frac = max(0.,(VPROOF-v)/(volts-v)) if v<volts else 0.
            yield dict(island=name, worst_uF=uf, V0=volts, Rmax_ohm=high,
                       feed_uA=microamps, peak_W=volts**2/low, initial_J=.5*c*volts**2,
                       to_400mV_s=sec, V60=v, residual_mJ=.5*c*v*v*1e3,
                       at_500mV_mJ=.5*c*.5**2*1e3, feed_ceiling_uA=room*1e6,
                       hidden_C_max_pct=frac*100,
                       rebound_0p5pct_V=.995*v+.005*volts,
                       rebound_1pct_V=.99*v+.01*volts,
                       result='RC_only' if v<VPROOF else 'refuse')


def witness():
    for rin, source, segments in product((1e6,10e6,100e6), (1e3,1e6,10e6), (1,2)):
        actual = 5.
        indicated = actual/(1+source*segments/rin)
        yield dict(true_V=actual, source_ohm=source, meter_ohm=rin, meters=segments,
                   loaded_V=indicated, error_V=actual-indicated,
                   result='false_dead' if indicated<.5 else 'loading_only')


def tables():
    assert PILOT>.059 and ALL_LOCAL>.062
    assert all(r['result']=='timing_only' for r in ramp() if r['reach']=='one_pilot'
               and r['load_mA']==3 and r['R414_min_ohm']<21)
    return {'Leakage':leakage(), 'Ramp':ramp(), 'Dock':inverter(), 'Resistor':resistor(),
            'Decay':dead(), 'Loading':witness()}
