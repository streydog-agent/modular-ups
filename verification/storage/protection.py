"""Head brake, local absorption and alternate loss paths, offline only."""
from itertools import product
from math import log, sqrt

import bank as b

C502_MIN = 820e-6*.8*.85
C502_MAX = 820e-6*1.2*1.15
HOT_C = 1200e-6*.8*.75


def brake_threshold():
    for label, top, bottom, fb, re, ref, noise in (
            ('present_initial',185600,10000,None,.001,.001,.003),
            ('present_hot_trial',185600,10000,None,.002,.007,.006),
            ('new',184000,10000,732000,.0003,.001,.006),
            ('new_relaxed',184000,10000,732000,.0006,.0015,.008)):
        for s in (-1,0,1):
            t = top*(1+s*re)
            z = bottom*(1-s*re)
            rt = fb*(1-s*.01) if fb else None
            vin = 2.5*(1+s*ref)+s*noise
            # Low or high fixed output for a rising or falling crossing.
            def threshold(out):
                return vin*(1+t/z) + ((vin-out)*t/rt if rt else 0)
            on = threshold(.225 if s<0 else 0.)
            off = threshold({-1:5.25,0:5.,1:4.33}[s])
            # Conservative hysteresis for one fixed network. Re-evaluate if
            # offset, supply or the reference can move during a single event.
            hyst = (4.33-.225)*t/rt if rt else 0.
            yield dict(case=label, sign=s, rise_V=on, fall_V=off,
                       min_feedback_V=hyst, lower_slack_mV=(on-48.85)*1e3,
                       upper_slack_mV=(49.335-on)*1e3,
                       result='static_only' if 48.85<on<49.335 and hyst>0 else 'refuse')


def brake_power():
    for ohm,n,initial,cap in product((3.,5.6),(4,3),(49.335,52.5),(b.MIN,b.MAX)):
        rmin = ohm*.95/n
        rmax = ohm*1.05/n+.030
        # Include the initial head ESR step on the switching edge.
        peak = initial/rmin
        discharge = 47.60/rmax
        edge = peak*b.R*6/5
        # Resistor-only fall with no input after an abort, to below lowest release.
        release = 47.60
        time = (rmax+b.R)*cap*log(initial/release)
        full = .5*cap*initial**2
        dump = .5*cap*(initial**2-release**2)
        yield dict(R_each_ohm=ohm, populated=n, V0=initial, C_mF=cap*1e3,
                   peak_A=peak, minimum_A=discharge, surplus_A=discharge-b.IPEAK,
                   Nminus1_step_V=edge, peak_each_W=initial**2/(ohm*.95),
                   fall_ms=time*1e3, to_release_J=dump, full_short_J=full,
                   to_100J_replenished_ms=(100-full)/b.PLEG*1000,
                   result='current_only' if discharge>b.IPEAK else 'refuse')


def brake_rails():
    for rail, v, floor, p in (('BR12',10.9,9.5,.72),('BR5',4.70,4.5,.24)):
        for cap in (.000108,HOT_C):
            r = .060
            i = p/floor
            time = cap/2*(v*v-(floor+r*i)**2)/(p+r*i*i)
            # Charging the upper-bound 1800 uF trial at 35 mA net.
            upper = cap*1.5/.60
            yield dict(rail=rail, assumed_W=p, minimum_uF=cap*1e6,
                       V0=v, floor_V=floor, ESR_mohm=r*1e3, available_ms=time*1000,
                       at_1ms_V=sqrt(max(0,v*v-2*(p+r*i*i)*.001/cap))-i*r,
                       start_35mA_ms=upper*v/.035*1e3, inrush_mC=upper*v*1e3,
                       result='hold_only' if time>=.001 else 'refuse')


def local_threshold():
    # Threshold errors are allocations over temperature, bias, aging and time.
    # Include total differential input error incl bias, intrinsic hysteresis, etc.
    for case, upper, lower, ct, cb in (('present',7628000,400000,100,1907),
                                      ('new',7680000,400000,100,1920)):
        for s in (-1,0,1):
            pick = (2.5*(1+s*.0016)+s*.008)*(1+upper*(1+s*.0006)/(lower*(1-s*.0006)))
            allow = pick-(48.75+.2+.1)
            yield dict(case=case,sign=s,trip_V=pick,
                       diode_and_remaining_path_V=allow,
                       top_RC_us=upper*ct*1e-6,bottom_RC_us=lower*cb*1e-6,
                       result='DC_only' if pick<=50.81 else 'refuse')


def local_absorb():
    # At a positive crossing require internal X0 <= trip. Maximum source voltage
    # while freewheeling is 31.5 V. Lower clamp of 46 V for diode decay.
    for (name,c,r),i,t,trip in product(
            (('legacy_nominal',.000820,.010+.0105+.005),
             ('legacy_aged',C502_MIN,.0105+.021+.005),
             ('R580_open_ceramics_nominal',13.21e-6,0.),
             ('no_C502',0.,0.),
             ('dual_path',C502_MIN,.00525+.021+.005),
             ('single_survivor',C502_MIN,.0105+.021+.005),
             ('pair_20mohm_one_open',C502_MIN,.021+.021+.005)),
            (17.,30.), (5.,10.), (50.175,50.81)):
        # Independent 15 A bound on each phase. Assign peak stored energy to
        # both even in the 17 A total case. No active dump credit here.
        guard = 52.5-.1-r*i
        space = .5*c*(guard**2-trip**2)
        source = 31.5*i
        work = b.LEG_TAIL + source*t*1e-6
        yield dict(case=name, C_uF=c*1e6, ESR_path_mohm=r*1e3, I_A=i,
                   trip_V=trip, limit_X_V=guard, delay_us=t, magnetic_mJ=b.L_J*1e3,
                   tail_mJ=b.LEG_TAIL*1e3, need_mJ=work*1e3, available_mJ=space*1e3,
                   max_delay_us=(space-b.LEG_TAIL)/source*1e6,
                   minimum_uF=2*work/(guard**2-trip**2)*1e6 if guard>trip else None,
                   result='absorption_only' if space>=work else 'refuse')


def local_dump():
    for n,initial,amps in product((1,2), (50.81,52.5), (17.,30.)):
        peak = initial/(3*.95/n)
        sink = initial/(3*1.05/n+.03)
        energy = .5*b.LOCAL*initial**2
        yield dict(RD7801_count=n, V0=initial, charge_A=amps, peak_A=peak,
                   minimum_sink_A=sink, initial_each_W=initial**2/(3*.95),
                   full_J=energy, hot_stall_each_W=31.5**2/(3*.95),
                   result='sink_only' if sink>=amps else 'refuse')


def local_ripple():
    # Obtain an upper bound from the inherited waveform metrics rather than
    # subtracting unrelated maxima. D504 is separately limited to 7.3 A peak.
    from inventory import rows,ROOT
    data = rows(ROOT/'verification/envelopes/Waveforms.csv')
    for row in data:
        for d504 in (0.,1.0):
            # DC cancels in a stationary circuit. Give D503 its full RMS,
            # then add the measured maximum D504 AC in phase as an upper bound.
            rms = float(row['D503_rms'])+d504
            yield dict(floor_V=row['floor_V'], lower_uH=row['lower_uH'], point=row['point'],
                       D503_rms_A=float(row['D503_rms']), D504_extra_ac_A=d504,
                       C502_rms_A=rms, ESR_100k_mohm=15., can_W=.015*rms**2,
                       R580_pair_W=.00525*rms**2, R580_single_W=.0105*rms**2,
                       result='100k_only' if rms<=11.2 else 'refuse')


def tables():
    assert all(r['result']=='static_only' for r in brake_threshold() if r['case']=='new')
    assert all(r['result']=='absorption_only' for r in local_absorb()
               if r['case']=='single_survivor' and r['delay_us']==5)
    assert all(r['result']=='refuse' for r in local_absorb()
               if r['case']=='R580_open_ceramics_nominal')
    return {'Brake':brake_threshold(), 'BrakePower':brake_power(), 'BrakeHold':brake_rails(),
            'LocalTrip':local_threshold(),'Local':local_absorb(), 'LocalDump':local_dump(),
            'LocalRipple':local_ripple()}
