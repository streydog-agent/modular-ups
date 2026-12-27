"""Current and heat readouts at the individual component planes."""
from math import hypot, pi, sqrt

import numpy as np

from junction import local, peak, rms, trace, wires
from records import row


def family(k):
    if k == 'C502':
        return 'APL90'
    if k in ('C552', 'C553', 'C554', 'C555'):
        return 'GYC'
    return 'WSLP' if k.startswith('R') else 'X7R'


def corrected(name, i, hz):
    # Between 10 and 100 kHz retain the lower correction in the GYC table.
    # The APL90 40 kHz value exceeds the 100 kHz factor.
    if family(name) == 'GYC' and hz < 100000.:
        return hypot(rms(i[1:]), sqrt(2.)*abs(i[0])/.75)
    return rms(i)


def line(layout):
    """120 Hz, independent upper disturbances, D504 conducting, 3 positions.

    Return the sum of magnitudes of the complex RMS responses. Input is
    driven by 0.30 RMS per station. Outputs have independent 0.30 RMS
    plus a common 8 RMS sink. This is not the outer-loop time history.
    """
    s = np.array([2j*pi*.000120])
    stores = {}
    for high in (False, True):
        p, y, links = local(layout, s, high)
        losses = {}
        for k, device in p.items():
            # Additional LF loss sensitivity. No ESR subtraction below
            # the HF trial. C502 has no tan delta limit in the source.
            tan = dict(APL90=.10, X7R=.10, GYC=.16)[family(k)]
            esr = max(.001*device.esr, tan/abs(s[0]*device.c))
            losses[k] = esr
            y[k] = 1./(1./y[k]+esr-.001*device.esr)
        if high:
            z = wires(layout, np.arange(1, 4), s)
            bank = z[2][0]
            # Four unit excitations are kept separate through the solve.
            drive = np.column_stack((.30*np.eye(3), np.zeros(3)))
            load = np.array([0., 0., 0., 8.])
            a = z[0][0]+np.eye(3)*.018
            v = np.linalg.solve(np.eye(3)+a*sum(y.values())[0], a@drive-bank*load)
            mag = max(np.sum(abs(v), axis=1))
        else:
            cable = .001*(layout.pack+layout.lead*s[0])
            mag = .3/abs(sum(y.values())[0]+1./cable)
        for k, z in y.items():
            stores[k] = (mag*abs(z[0]), losses[k])
        for k, ((r, _), fraction) in links.items():
            stores[k] = (abs(fraction[0])*stores['C502'][0], .001*r)
    return stores


def component(case, idx, m, hz, lf, dc):
    k = m.name
    f = family(k)
    x, u = trace(m.i), trace(m.v)
    i120, r120 = lf[k]
    eff = dict(APL90=.32, GYC=.15).get(f, 1.)
    test = dict(APL90=11.2, GYC=2.8).get(f)
    corrected_a = corrected(k, m.i, hz)
    together = hypot(corrected_a, i120/eff)
    ac_w = m.watts+i120**2*r120
    leakage = dict(APL90=656., GYC=224.).get(f, 0.)
    trial_w = ac_w+1.e-6*dc*leakage
    theta = dict(X7R=100., APL90=20., GYC=50., WSLP=35.)[f]
    lim = dict(X7R=105., APL90=105., GYC=105., WSLP=125.)[f]
    temp = 85.+trial_w*theta
    rating = dict(APL90=80., X7R=100., GYC=80.).get(f)
    return row(case=case, slot=idx, ref=k, part=f, uF=m.part.c,
               ESR_mOhm=m.part.esr, extra_mOhm=m.part.route, series_nH=m.part.loop,
               AC_A=rms(m.i), low_A=x.min(), high_A=x.max(),
               AC_V=rms(m.v), min_V=u.min(), max_V=u.max(), pp_V=np.ptp(u),
               dc_V=dc, V_left_HF_only=rating-dc-u.max() if rating else '',
               above_1MHz_A=rms(m.i[np.arange(1, len(m.i)+1)*hz > 1.e6]),
               equivalent_A=corrected_a, line_upper_A=i120, LF_ESR_ohm=r120,
               line_and_PWM_A=together, at_125_left_A=test-together if test else '',
               at_135_left_A=1.8-together if f == 'GYC' else '',
               switching_W=m.watts, switching_route_W=.001*m.part.route*rms(m.i)**2,
               line_W=i120**2*r120, heat_with_leak_W=trial_w, trial_K_W=theta,
               trial_C=temp, temp_headroom_C=lim-temp,
               need_max_K_W=min(1000., (lim-85.)/trial_w), W_left_70=3.-trial_w if f == 'WSLP' else '',
               life_evidence={'X7R': 'aging_and_loss_unspecified', 'GYC': '4000h_stress',
                              'APL90': '2000h_ripple_conflict', 'WSLP': 'pulse_life_unproven'}[f])


def bands(case, idx, item, hz):
    i, v = item.i, item.v
    split = [1, 2, 3, 4, 5, 6, 7, 11, 21, 51, 101, 201, len(i)+1]
    for a, b in zip(split, split[1:]):
        window = slice(a-1, b-1)
        yield row(case=case, slot=idx, ref=item.name, f0_Hz=hz, first=a, last=b-1,
                  AC_A=rms(i[window]), V_rms=rms(v[window]),
                  real_Arms=sqrt(2.)*i[a-1].real if a+1 == b else '',
                  imag_Arms=sqrt(2.)*i[a-1].imag if a+1 == b else '',
                  W=.001*item.part.esr*rms(i[window])**2)


def widest(q, keys, function):
    return max((function(p) for parts in q['parts'] for k, p in parts.items() if k in keys), default=0.)


def limits(q, hz):
    wave = trace(q['local'])
    return dict(post_A=max(rms(q['post'])), post_abs_A=max(peak(q['post'])),
                boost_abs_V=max(peak(q['boost'])), branch_A=max(rms(q['branch'])),
                branch_abs_A=max(peak(q['branch'])), head_abs_V=peak(q['head']),
                tap_pp_V=max(np.ptp(trace(q['tap']), axis=1)),
                local_abs_V=max(peak(q['local'])), local_high_V=max(q['local_dc']+wave.max(axis=1)),
                C502_A=widest(q, ('C502',), lambda p: rms(p.i)),
                link_W=widest(q, ('R580', 'R581'), lambda p: p.watts),
                X7R_out_A=widest(q, [f'C{k}' for k in (*range(504,510),524)], lambda p: rms(p.i)),
                X7R_in_A=widest(q, ('C551',), lambda p: rms(p.i)),
                GYC_out_A=widest(q, ('C554', 'C555'), lambda p: corrected(p.name, p.i, hz)),
                GYC_in_A=widest(q, ('C552', 'C553'), lambda p: corrected(p.name, p.i, hz)),
                cap_in_W=max(q['low_heat']), cap_out_W=max(q['high_heat']),
                D503_W=max(q['d503']), D504_W=max(q['d504']))


TRIAL = dict(post_A=.23, post_abs_A=.40, branch_A=.40, branch_abs_A=.80,
             head_abs_V=.020, tap_pp_V=.440, local_abs_V=.60, local_high_V=50.10,
             C502_A=11.2, link_W=3., GYC_out_A=2.8, GYC_in_A=2.8)


def breaches(metrics):
    return ' '.join(k for k, ceiling in TRIAL.items() if metrics[k] > ceiling) or 'arithmetic_only'
