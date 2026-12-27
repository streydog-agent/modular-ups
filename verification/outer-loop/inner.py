"""One channel, exact affine triangle map and its locally linear sensitivities."""
from itertools import product
from math import exp, log, pi, tanh
import numpy as np
from inputs import RETAINED, PROPOSED
from records import row


def fixed(model, d, vl, vh, inductance, target):
    n = 42000 if d[1] > 1. else 3200
    return model.phase(d, vl, vh, inductance, target, n=n)


def jacobian(model, d, vl, vh, inductance, target):
    """One-period derivative. Outputs average winding and high-side current.
    Keep the perturbation away from the corner separating diode and CCM."""
    x = fixed(model, d, vl, vh, inductance, target)
    initial = np.array([*x[:3], vl, vh, target])

    def evaluate(q):
        return model.phase(d, q[3], q[4], inductance, q[5], initial=q[:3])[:5]

    if np.max(abs(evaluate(initial)-x[:5])) > 1e-6:
        raise ValueError('not at equilibrium')
    delta = np.maximum(abs(initial), 1.) * 1.e-5
    mat = np.column_stack([(evaluate(initial+v)-evaluate(initial-v))/(2*step)
                           for v, step in zip(np.diag(delta), delta)])
    return mat[:3, :3], mat[:3, 3:], mat[3:, :3], mat[3:, 3:]


def harmonic(model, f, d, vl, vh, inductance, target):
    a, b, c, r = jacobian(model, d, vl, vh, inductance, target)
    z = np.exp(2j*pi*d[6]*1e-6*f)
    y = np.linalg.solve(z[:, None, None]*np.eye(3)-a, np.broadcast_to(b, (len(f), 3, 3)))
    return c@y+r


def crossings(f, h):
    """Interpolate log frequency at the first descending unity and -180°."""
    mag = 20.*np.log10(np.abs(h))
    theta = np.unwrap(np.angle(h))*180./pi
    if theta[0] > 0.:
        theta -= 360.

    def cross(abscissa, value):
        q = np.flatnonzero((abscissa[:-1] >= 0.) & (abscissa[1:] < 0.))
        if not q.size:
            return None, None
        i = q[0]
        a = abscissa[i]/(abscissa[i]-abscissa[i+1])
        return f[i]*(f[i+1]/f[i])**a, value[i]*(1.-a)+value[i+1]*a

    fc, pm = cross(mag, theta+180.)
    fg, gm = cross(theta+180., -mag)
    return fc, pm, fg, gm


def loop_rows():
    """Compensator/inductor open loop in CCM, not a DCM transfer."""
    tests = [('fitted', RETAINED), ('first_trial', (200., .33, .0047, *PROPOSED[3:])),
             ('candidate', PROPOSED), ('extra_1us', PROPOSED)]
    f = np.geomspace(8., 49000., 2000)
    s = 2j*pi*f*1e-6
    rows = []
    for label, d in tests:
        cases = []
        for factors in product((8.1, 11.), (.013, .080), (.8, 1.2), (.8, 1.2),
                               (.9, 1.1), (.985, 1.015), (.93, 1.07), (.957, 1.043),
                               (3.45, 6.4), (9.95, 10.05056)):
            ind, rdc, gm, cc, hf, rc, ramp, gain, on, period = factors
            rc *= d[0]
            cc *= d[1]
            hf *= d[2]
            ramp *= d[5]
            k = period/ramp*exp(-on/ramp)
            z = 1./(s*hf+1./(rc+1./(s*cc)))
            lag = period*.5+.30+(1. if label == 'extra_1us' else 0.)
            loop = z*d[4]*gain*d[3]*gm/(s*ind+rdc)/k*np.exp(-s*lag)
            fc, pm, fg, gm_db = crossings(f, loop)
            cases.append((pm, gm_db, fc, fg, ind, rdc, gm, cc, hf, rc, ramp, gain, on, lag))
        for idx, name in enumerate(('min_PM', 'min_GM', 'min_fc', 'min_f180')):
            x = min(cases, key=lambda v: v[idx])
            rows.append(row(case=label, extremum=name, vectors=len(cases),
                            PM_deg=x[0], GM_dB=x[1], crossover_Hz=x[2], phase180_Hz=x[3],
                            L_uH=x[4], R_ohm=x[5], gm_mS=x[6], C_uF=x[7], CHF_nF=1e3*x[8],
                            Rcomp_ohm=x[9], ramp_us=x[10], gain_scale=x[11], on_us=x[12],
                            lag_us=x[13], screen='inside' if x[0] >= 50 and x[1] >= 8 else 'refuse'))
    return rows


def valid_index(x, tolerance):
    bad = np.flatnonzero(abs(x)>tolerance)
    return 1+int(bad[-1]) if bad.size else 0


def modes(model):
    rows = []
    for label, d in [('fitted', RETAINED), ('candidate', PROPOSED),
                     ('wide_min_pulse', (*PROPOSED[:8], .50, .10))]:
        for vl, vh, ind in ((23.25, 49.9, 10.), (21.6, 52.5, 8.1), (28.6, 48., 11.)):
            crit = vl*(vh-vl)*d[6]/(2.*ind*vh)
            for current in (.05, 2.25, 5., 6.3, .99*crit, 1.01*crit):
                n = 48000 if label == 'fitted' else 4000
                w = model.phase(d, vl, vh, ind, current, n=n, log=True)
                q = w[-500:]
                mode = 'CCM' if min(q[:, 2]) > 1.e-8 else 'DCM'
                tc = d[6]*valid_index(w[:, 3]/current-1., .01)
                settle = 'outside_span' if tc >= d[6]*n else 'settled'
                radius = ''
                if settle == 'settled':
                    mat = jacobian(model, d, vl, vh, ind, current)[0]
                    radius = max(abs(np.linalg.eigvals(mat)))
                rows.append(row(option=label, LV=vl, HV=vh, L_uH=ind, phase_target_A=current,
                                boundary_A=crit, mode=mode, final_A=np.mean(q[:, 3]),
                                peak_A=max(w[:, 5]), min_on_us=min(q[:, 6]),
                                min_valley_A=min(q[:, 2]), late_reverse_A=max(q[:, 8]),
                                skipped_cycles_last_500=np.count_nonzero(q[:, 6] == 0),
                                shortfall_us=np.sum(np.maximum(0., 1.-w[:, 3]/current))*d[6],
                                within_1pct_us=tc, sample_radius=radius, screen=settle))
    return rows


def crossing(model):
    rows = []
    for vl, vh, ind in ((23.25, 49.9, 10.), (28.6, 48., 11.)):
        crit = vl*(vh-vl)*10./(2.*ind*vh)
        for kind, r, c, hf, gm, ramp in [('nom',1.,1.,1.,1.,1.),
                                          ('slow',.985,1.2,1.1,.8,.93),
                                          ('fast',1.015,.8,.9,1.2,1.07)]:
            d = (PROPOSED[0]*r, PROPOSED[1]*c, PROPOSED[2]*hf, .001*gm, .25,
                 95.3*ramp, *PROPOSED[6:])
            for start, end in ((.95,1.05), (1.05,.95), (.999,1.001), (1.001,.999)):
                v0 = fixed(model,d,vl,vh,ind,start*crit)
                p = model.phase(d,vl,vh,ind,end*crit,n=2200,initial=v0[:3],log=True)
                errors = (p[:, 3]/crit-end)/(end-start)
                is_ccm = np.r_[v0[2],p[:, 2]] > 1.e-9
                toggles = np.count_nonzero(is_ccm[1:] != is_ccm[:-1])
                inside = max(abs(errors[-100:])) < .005 and max(p[:,5]) < 15.
                rows.append(row(case=kind, LV=vl, HV=vh, L_uH=ind, critical_A=crit,
                                from_ratio=start, to_ratio=end, mode_toggles=toggles,
                                within_1pct_step_us=10*valid_index(errors,.01),
                                peak_A=max(p[:,5]), largest_mean_A=max(p[:,3]),
                                residual_fraction=max(abs(errors[-100:])),
                                screen='settles' if inside else 'refuse'))
    return rows


def startups(model):
    rows = []
    for vl, vh, ind in ((23.25, 24., 8.1), (28.9, 29.3, 11.), (23.25, 49.9, 10.)):
        for current in (.10, .42, 2.25):
            for scale, preload, reset in ((1., 0., True), (1.2, 0., True),
                                           (.8, 2., True), (1., 0., False)):
                history = []
                state = [preload, 0., 0.]
                for n in range(1800):
                    ss = min(8., n*10.*25.e-6/(.022e-6*scale)*1e-6)
                    d = PROPOSED
                    x = model.phase(d,vl,vh,ind,current,initial=state,ss=ss)
                    history.append(x)
                    state = list(x[:3])
                    if reset:
                        # Clamp output coordinate only. Bracket an unclamped
                        # integrating COMP when the clamp implementation is unknown.
                        state[0] = min(state[0], ss-state[1]*d[1]/(d[1]+d[2]))
                q = np.array(history)
                nz = np.flatnonzero(q[:,6] > 0.)
                rows.append(row(LV=vl, HV=vh, L_uH=ind, target_A=current,
                                SS_scale=scale, COMP0_V=preload, SS_clamp=int(reset),
                                first_pulse_us=10*nz[0] if nz.size else '',
                                peak_A=max(q[:,5]), peak_mean_A=max(q[:,3]),
                                skipped_last_200=np.count_nonzero(q[-200:,6] == 0.),
                                final_A=np.mean(q[-200:,3]), late_reverse_A=max(q[:,8]),
                                screen='overcurrent' if max(q[:,5])>15. else 'illustration'))
    return rows


def limits():
    rows = []
    for uf in (.047,.068,.1,.18,.47):
        for scale in (.8, 1.2):
            tau = 3920.*uf*scale*(.999 if scale<1 else 1.001)
            ripple = 11.67970*tanh(10./(4.*tau))*.5
            rows.append(row(C_nF=uf*1e3, scale=scale, tau_us=tau,
                            settle_100mA_us=tau*log(11.6797/.1), half_ripple_mA=1000.*ripple,
                            quantization_mA=11.6797*1000./1600.+1.,
                            remain_mA=99.-11.6797*1000./1600.-1e3*ripple))
    return rows


def reports(model):
    return {'CCM.csv': loop_rows(), 'Modes.csv': modes(model),
            'Transitions.csv': crossing(model), 'Prebias.csv': startups(model),
            'Chopper.csv': limits()}
