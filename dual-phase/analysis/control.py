"""Controller, timing and fault probes for DP1. No measured delays."""
from itertools import product
from math import exp, sqrt, log, hypot
import numpy as np
from stage import (FSLOW, FFAST, DIP, ISAT, TRIP_HIGH, IPK_EARLY, IPK_LATE,
                   RIPK, RHIGH, RLOW, Leg, filtered)


def crossing(y, *args):
    down = (y[:, :-1] >= 0) & (y[:, 1:] < 0)
    assert not (down.sum(axis=1) > 1).any()
    k, j = np.where(down)
    frac = y[k, j]/(y[k, j]-y[k, j+1])
    return tuple(np.broadcast_to(a, y.shape)[k, j]*(1-frac) +
                 np.broadcast_to(a, y.shape)[k, j+1]*frac for a in args)


def loop(n, b, f, rc, cc, hf, nominal):
    """TI Eqs 24-26. Crossover in the averaged CCM stiff-port model."""
    fs = f*1e3
    hz = np.geomspace(1, fs/2, 1024)
    s = 2j*np.pi*hz
    cases = [(.025, 1., 1., .5, 0, 1, 1)] if nominal else list(product(
        (.015, .06), (.75, 1.32), (.5, 1.2), (0, 1), (0, 1), (0., 5.), (.8, 1.2)))
    r, k, c, delay, pole, nh, cs = np.array(cases).T[:, :, None]
    path = s*n*b*1e-6 + r
    z = 1/(1/(rc+1/(s*cc*c*1e-6))+s*hf*1e-9+1/5e6)
    sense = (1+s*nh*1e-9/.005)/(1+s*(2+s*100e-9)*cs*100e-9)
    gain = k*.001*50*.005*fs*95.3e-6
    tf = gain*z*sense*np.exp(-s*(50e-9+delay/fs))/path
    tf /= (1+1j*hz/1e7)*(1+1j*hz/4e6)*(1+1j*hz*pole/2e4)
    phase = 180+np.rad2deg(np.unwrap(np.angle(tf), axis=1))
    db = 20*np.log10(abs(tf))
    fc, pm = crossing(db, hz, phase)
    minus_gm, = crossing(phase, db)
    assert all(db[:, 0] > 0)
    # Both legs perturb one LV source. Use common-mode factor 2, no mutual L.
    source = np.maximum.reduce([abs(1/(1/(rs+s*ls*1e-6)+1/(esr+1/(s*csu*1e-6))))
               for rs, ls, esr, csu in product((.01, .1), (.5, 2, 5), (.005, .02), (376, 470))])
    ratio = np.max(2*source/abs(path*(1+tf)))
    return dict(corners=len(cases), unresolved=len(cases)-len(fc), min_Fc_Hz=min(fc,default=""),
                max_Fc_Hz=max(fc,default=""), min_PM_deg=min(pm,default=""),
                finite_GM=len(minus_gm), min_GM_dB=-max(minus_gm) if len(minus_gm) else '',
                max_common_Zratio=ratio)


def loops():
    for n in ISAT:
        for name, rc, cc, hf in [('R1', 536., 4.7, 3.3), ('DP1', 61.9, 10., 22.)]:
            for label, b, f in [('typ', 1, 100), ('matched', .9, 100), ('trial', .81, 100),
                                ('lock_high', .81, FFAST), ('free_high', .81, 110),
                                ('free_low', .81, 90), ('dip', .81, DIP), ('low_L', .63, 100),
                                ('high_L', 1.10, 100)]:
                yield dict(nom_uH=n, comp=name, probe=label, L_uH=n*b, kHz=f,
                           **loop(n, b, f, rc, cc, hf, label == 'typ'))


def timing():
    for name, f in [('slots', 100), ('slow', FSLOW), ('fast', FFAST), ('OSC_low', DIP/.75),
                    ('OSC_high', 110*40/40.2/.999), ('stress', 110), ('dip', DIP)]:
        for boot, on in product((.12, .22, .47), (1.-31.5/46, .1, .05)):
            t = 1000/f
            duration = max(on*t-2*.1728, 0)
            # Q in uC, V = uC/uF. Bleed, HB and 350 uA hot D511/D611 leakage.
            q = .087 + (.001103+.00005+.00035)*(t-duration)
            k = 1-exp(-duration/(4.3*boot))
            yield dict(probe=name, kHz=f, on_fraction=on, bootstrap_uF=boot,
                       recharge_us=duration, first_empty_V=8.825*k,
                       steady_min_V=8.825-q/(boot*k) if k else 'no recharge',
                       gate_drive_mA=4*.087*f, gate_11V025_W=4*.087*f*11.025/1000,
                       duty_max=1-(.250+.1728)/t, linear_ramp_V=48*t/95.3,
                       exponential_ramp_V=48*(1-exp(-(t-.2)/95.3)),
                       VIN_for_valid_ramp_V=.6/(1-exp(-(t-.25)/(95.3*1.02))),
                       lock_intersection=.8*110*40/40.2/.999 < f < 1.2*DIP/.75)


def command():
    for rp, path, rs, gain in product((85, 170, 340), (-1, 0, 1),
                                      (RLOW, 5, RHIGH), (19.7, 20., 20.3)):
        # Bias sweep, not TI tolerance. 109 ohms includes R609 and U619.
        p = 1/(1/(10*(1-.001*path))+1/rp)
        series = .109+9.53*(1+.001*path)
        v = 2.95*p/(series+p)
        i = v*gain/rs
        yield dict(pulldown_kOhm=rp, divider_sign=path, shunt_mOhm=rs,
                   mV_per_V=gain, ISETA_V=v, mean_each_A=i, total_A=2*i,
                   filter_us=.22*series*p/(series+p), open_wire_decay_us=.22*p,
                   monitor_each_V=9.09*(.025+rs*i*.005))


def transfer():
    for n, v, esl, cap in product(ISAT, (12, 24, 31.5), (0, .5, 1, 1.2, 2.5, 5), (80, 100, 120, 250, 500)):
        leg = Leg(v, 49.75, n*.81, 240/(.88*v*2))
        tau = cap*.002
        peak, tail = filtered([leg], RHIGH, esl, tau)
        gain = (1+2j*np.pi*.1*esl/RHIGH)/(1+2j*np.pi*.1*tau)
        yield dict(nom_uH=n, vin_V=v, mode=leg.mode, ESL_nH=esl, filter_nF=cap,
                   exact_match_nF=500*esl/RHIGH, RC_us=tau, mismatch_us=esl/RHIGH-tau,
                   gain_100k=abs(gain), phase_deg=np.angle(gain, deg=True),
                   indicated_crest_A=peak/RHIGH, actual_crest_A=leg.hi,
                   crest_error_A=peak/RHIGH-leg.hi, at_off_end_error_A=tail,
                   trip_margin_mV=RIPK*IPK_EARLY*RHIGH-peak,
                   raw_abs_100A_us_mV=27*RHIGH+100*esl)


def pickup(sign):
    # Nominal divider 7.628M / 400k. R1 local detector with overdrive allowance.
    return (1+19.07*(1+sign*.0005))*(2.5*(1+sign*.001)+sign*.007+(.005 if sign>0 else 0))+sign*.1


def failure():
    for n, b, legs in product(ISAT, (.81, .63), (1, 2)):
        l = n*b
        rise = 32/l
        # n simultaneous shorts, all see 32 V. For one bad leg assign all
        # stored input energy to it. For two assume equal split and zero coupling.
        late = (TRIP_HIGH+legs*10*rise)/RLOW
        for name, start in [('aggregate20', 20), ('force_late_wide', late),
                            ('force_late_1nH', (TRIP_HIGH+legs*rise)/RLOW),
                            ('IPK_late_each', legs*RIPK*IPK_LATE)]:
            def peak(t, c=1):
                return hypot(start/legs+rise*t, 32*sqrt(c/(legs*l)))
            def delay(i):
                allowed = i*i-1024/(legs*l)
                return (sqrt(allowed)-start/legs)/rise if allowed > 0 else 'impossible'
            yield dict(nom_uH=n, eff_uH=l, faults=legs, probe=name, start_sum_A=start,
                       sum_slope_A_us=legs*rise, each_after_250ns_A=peak(.25),
                       each_after_1us_A=peak(1), each_after_2us_A=peak(2),
                       each_after_5us_A=peak(5), sum_after_5us_A=legs*peak(5),
                       each_after_5us_470u_A=peak(5, 470),
                       to_27A_each_us=delay(27), to_27A_sum_us=delay(27/legs),
                       to_Isat10_us=delay(ISAT[n][0]),
                       conditional_E5_mJ=legs*.5*1.1*n*peak(5)**2/1000,
                       each_guard_100nF_A=53*sqrt(.1/l),
                       residual_for_2A_nF=4000*l/53**2)


def removal():
    for n, event, currents, t, c in (
            (n, event, currents, t, c)
            for n in ISAT
            for event, currents in [('one27', (27, 0)), ('split27', (13.5, 13.5)),
                                    ('two27', (27, 27)), ('late_both', (IPK_LATE*RIPK,)*2)]
            for t, c in product((0, 2, 5), (557.6, 13.21, 2.36))):
        i = sum(currents)
        l = n*1.10
        twice_uJ = l*sum(x*x for x in currents) + 32**2  # 1 uF input
        v = sqrt((pickup(1)+i*t/c)**2+twice_uJ/c)+.65
        max_v2 = (52.5-.65)**2-twice_uJ/c
        yield dict(nom_uH=n, event=event, total_A=i, delay_us=t, effective_C_uF=c,
                   energy_mJ=twice_uJ/2000, freewheel_0p5_ms=max(currents)*l/500,
                   latest_pickup_V=pickup(1), local_peak_V=v, room_V=52.5-v,
                   max_delay_us=(sqrt(max_v2)-pickup(1))*c/i if max_v2>0 else 'impossible',
                   sink_margin_at48_A=48/1.605-i)


def trip_budget():
    # Vpost applied through the short until Q_ISO extinguishes current,
    # followed by full downstream capacitive energy dumped into one winding.
    for v, l, i, cx in product((24, 32), (6.3, 8.1, 9.0), (18, 20, 25.22),
                                (0., .1, 1, 2.2, 10, 470)):
        def peak(t):
            return hypot(i+t*v/l, v*sqrt(cx/l))
        def tmax(amps):
            available = amps*amps-v*v*cx/l
            return (sqrt(available)-i)*l/v if available > 0 else 'impossible'
        yield dict(source_V=v, eff_uH=l, initial_A=i, downstream_uF=cx,
                   current_1us_A=peak(1), current_2us_A=peak(2), current_5us_A=peak(5),
                   cutoff_for_27A_us=tmax(27), cutoff_for_30A_us=tmax(30),
                   max_Cx_for_1us_27A_uF=(27**2-(i+v/l)**2)*l/v**2)


def rejection():
    # Inherit 32mF head and 120 Hz load from studies/loss-timing. All off
    # gives the earliest nonnegative mean deficit without support.
    from math import sin, pi
    for watts in (100, 200, 300, 450):
        mean = watts/.8+116.9115
        for lost in (1, 2, 3):
            delta = mean*lost/3
            def left(t):
                extra = 2*watts/.8*abs(sin(120*pi*t))/(240*pi)
                return sqrt(max(0, 47.52**2-2*(delta*t+extra)/.032))-.00553*(delta+watts/.8)/46
            tick = next(j for j in range(1, 10001) if left(j*1e-5) < 46)
            a, b = (tick-1)*1e-5, tick*1e-5
            for _ in range(25):
                mid = .5*(a+b)
                if left(mid) > 46:
                    a = mid
                else:
                    b = mid
            yield dict(AC_W=watts, lost=lost, survivor_each_W=mean/3,
                       lost_W=delta, first_to_46_ms=1000*b, after_1ms_V=left(.001),
                       after_2ms_V=left(.002), after_3ms_V=left(.003))


def link():
    # DP1 preliminary four strap lengths, mm, not installed extraction.
    from math import asinh, pi
    def partial(mm):
        return .2*mm*(log(2*mm/3.5)+.5+.2235*3.5/mm)
    def mutual(mm, pitch):
        return .2*(mm*asinh(mm/pitch)-hypot(mm,pitch)+pitch)
    rho = 1.724e-8*(1+.00393*80)
    for name, lin, sw in (('L501', 63.864, 36.689), ('L502', 47.472, 53.258)):
        r = rho*(lin+sw+6.46*(3.2/1.881-1))*1e6/(3.2*.3)
        m = mutual(31, 5.23)
        loop = partial(lin)+partial(sw)-2*m
        for gap in (.15, .5, 2.):
            # Hypothetical overlap against nearby metal, relative eps=3.
            pf = 8.854e-3*3*sw*3.2/gap
            yield dict(link=name, LV_length_mm=lin, SW_length_mm=sw, R100_mOhm=r,
                       link_7A_W=.049*r, skin100k_mm=1000*sqrt(rho/(pi*1e5*4e-7*pi)),
                       LV_partial_nH=partial(lin), SW_partial_nH=partial(sw),
                       opposite_mutual_nH=m, pair_nH=loop, delta_uH_percent=100*loop/8100,
                       mutual_32V_mV=m*32/8.1, overlap_gap_mm=gap, overlap_pF=pf,
                       induced_52V_20ns_mA=pf*52/20, energy_loss_100k_W=pf*52**2*1e-7)
