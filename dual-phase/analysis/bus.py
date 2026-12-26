"""DP1 multi-tap ripple. Extends studies/reservoir-ripple/ripple.py at 1b243a9.
Original nonnegative D504 solver and network below. DP1 replaces single-pulse
drive with two zero-clamped ramps per source and updates DC/120 Hz demand.
"""
from itertools import product
import numpy as np
from stage import pair, wave, ISAT, AC450, FIXED, DIP
from control import pickup

TAU = 2*np.pi
# C502 uF, ESR mOhm, nH, external mOhm, combined ceramics uF, mOhm, nH,
# full branch mOhm. Inherit R1 feeder proxy, not an extraction of DP1.
NETWORKS = {
    'ref': (820, 7.5, 20, 14.396165, 4.7, 3, 1, 70),
    'aged': (557.6, 15, 40, 14.396165, 2.35, 6, 2, 100),
    'long': (820, 4, 40, 14.396165, 6.8, 1.5, .5, 70),
    'light': (656, 4, 20, 14.396165, 2.35, 1.5, .5, 20),
}
SOURCES = {
    'goal24': ((24, 24, 24), (240,)*3),
    'small24': ((24, 24, 24), ((100/.8+FIXED)/3,)*3),
    'small_reserved': ((24, 24, 24), ((100/.8+FIXED+45)/3,)*3),
    'light24': ((24, 24, 24), ((200/.8+FIXED)/3,)*3),
    'mid24': ((24, 24, 24), ((300/.8+FIXED)/3,)*3),
    'run28': ((28, 28, 28), (AC450,)*3),
    'reserve28': ((28, 28, 28), (AC450/.9,)*3),
    'different': ((24, 28, 31.5), (240,)*3),
    'mixed': ((24, 18, 12), tuple(v*.88*8 for v in (24, 18, 12))),
}


def harmonics(legs, h):
    """Fourier integral of every high-side ramp including its physical delay."""
    p = np.zeros(h.shape, dtype=complex)
    for x in legs:
        decay = np.exp(-h*x.off)
        term = (x.hi-x.lo*decay)/h-(x.hi-x.lo)*(1-decay)/(x.off*h*h)
        p += term*np.exp(-h*(x.phase+x.on))
    return p


def sources(key, missing, L, test):
    volts, power = SOURCES[key]
    ids = np.array([a for a in (1, 2, 3) if a != missing])
    drive = []
    for idx in ids-1:
        f = DIP if test == 'dip' else 100
        offset = (0, .333, .667)[idx]
        b, b2, shift, share = .81, .81, 180, 0.
        if test == 'skew':
            b2, shift, share = 1.1, (175, 185, 175)[idx], (.05, -.05, .05)[idx]
            offset += (0, .01235, -.01235)[idx]
        if test == 'aligned':
            offset = 0.
        if test == 'paired':
            b, b2, shift, share = .9, .93, (185, 175, 185)[idx], (.05, -.05, .05)[idx]
        # Refer net conversion losses to the input. Both legs cover
        # the same effective voltage ratio, but may operate in different modes.
        a = volts[idx]*.88
        drive.append(pair(a, 48, b*L, power[idx]/a, f, offset, shift, share, b2*L))
    return ids, drive
def diode(linear, admittance):
    """Nonnegative current and blocking voltage. Zero-mean current correction."""
    blocked = linear < -1e-9
    n = len(linear)
    u = np.zeros_like(linear)
    if not np.any(blocked):
        return linear, u, 0
    response = np.fft.irfft(admittance, n=n, axis=0)
    # Infeasible-start primal-dual barrier on candidate blocked samples.
    it = 0
    for _ in range(20):
        t, q = np.where(blocked)
        matrix = response[(t[:, None]-t) % n, q[:, None], q]
        dc = linear[t, q]
        gap, amps = np.ones(len(t)), np.ones(len(t))
        for _ in range(70):
            it += 1
            r = amps - dc - matrix @ gap
            product = gap*amps
            if abs(r).max() < 1e-10 and product.max() < 1e-15:
                break
            target = .12*product.mean()
            dg = np.linalg.solve(matrix + np.diag(amps/gap), r-amps+target/gap)
            di = matrix @ dg-r
            step = .995/max(1., (-dg/gap).max(), (-di/amps).max())
            gap += step*dg
            amps += step*di
        u[t, q] = gap
        i = linear+np.fft.irfft((admittance @ np.fft.rfft(u, axis=0)[..., None])[..., 0],
                                n=n, axis=0)
        if i.min() > -1e-8:
            assert np.max(abs(i*u)) < 1e-7
            return i, u, it
        blocked |= i < -1e-8
    raise ArithmeticError('No complementarity convergence')


def split(s, par, mismatch):
    c, r, l, wire, cer, cr, cl, _ = par
    # Keep total ceramic capacitance unchanged. Stress one low-Z device.
    d = np.array([1.5, .9, .9, .9, .9, .9]) if mismatch else np.ones(6)
    f = np.array([.55, 1, 1, 1, 1, 1]) if mismatch else np.ones(6)
    C = 1e-6*np.r_[c, cer*d/6, .012 if mismatch else .010]
    R = 1e-3*np.r_[r+wire, cr*6*f, 15 if mismatch else 20]
    L = 1e-9*np.r_[l, cl*6*f, 1 if mismatch else 2]
    Z = R + s[:, None]*L + 1/(s[:, None]*C)
    z = 1/(1/Z).sum(axis=1)
    frac = z[:, None]/Z
    assert abs(frac.sum(axis=1)-1).max() < 1e-9
    return z, frac, C, R


def network(s, ids, par, cap, branch):
    line = np.minimum.outer(ids, ids)
    head = .002 + s*4.5e-9 + 1/(s*cap)
    path = .0004 + s[:, None, None]*20e-9
    path = path + (.00035+s[:, None, None]*20e-9)*line
    path += (branch+s[:, None, None]*100e-9)*np.eye(len(ids))
    return head, path



def solve(ids, drives, par, n=512, mismatch=True, head_V=48.):
    m = len(ids)
    khz = drives[0][0].f
    f = khz*1000
    branch = par[-1]*1e-3
    a = np.arange(1, n//2+1)
    h = TAU*1j*a
    s = h*f+n*f*(a/(n/2))**8
    s[-1] = s[-1].real
    z, frac, C, R = split(s, par, mismatch)
    head, links = network(s, ids, par, .032, branch)
    net = links+head[:, None, None]
    y = np.linalg.inv(net+z[:, None, None]*np.eye(m))
    drive = np.stack([harmonics(d, h) for d in drives], axis=1)
    drive *= np.sinc(a*f*50e-9)[:, None]**2
    drive[-1] = 0
    dc = np.array([sum(x.delivered for x in d) for d in drives])

    def time(x, dc):
        return np.fft.irfft(np.concatenate((dc[None], x)), axis=0, n=n)*n

    low = np.array([TAU*120j])
    zl, fl, *_ = split(low, par, mismatch)
    hp, lp = network(low, ids, par, .032, branch)
    line = np.linalg.solve(lp[0]+hp[0]+zl[0]*np.eye(m),
                           np.ones(m)*hp[0]*max(dc.sum()-FIXED/head_V, 0))
    linear = (y @ (z[:, None]*drive)[..., None])[..., 0]
    ac = time(linear, np.zeros(m))
    victim = np.argmin(dc+ac.min(axis=0)-abs(line))
    slow = -(line*np.exp(-1j*np.angle(line[victim]))).real
    base = dc+slow+ac
    current, u, it = diode(base, np.concatenate((np.zeros_like(y[:1]), y)))
    b = np.fft.rfft(current, axis=0)[1:]/n
    v = z[:, None]*(drive-b)
    vb = (net@b[..., None])[..., 0]
    assert abs(vb-v-np.fft.rfft(u, axis=0)[1:]/n).max() < 1e-8
    ripple = time(v, np.zeros(m))
    vline = time(vb, np.zeros(m))
    pulse = time(drive, np.zeros(m))
    # HF energy + rectified loss check. Include the floating DC shift
    # of the local rail during D504 blocking. SI watts averaged over one cycle.
    power = np.mean(pulse*ripple-ripple*(pulse-current)
                    -vline*current-u.mean(axis=0)*current, axis=0)
    residual = abs(power).max()
    assert residual < 1e-7
    assert abs(current.mean(axis=0)-dc-slow).max() < 1e-8
    local = head_V+.6+links[0].real@dc-u.mean(axis=0)
    # Frozen LF sample for nonlinear correction, plus LF amplitude envelopes.
    lf = abs(zl[0]*line)
    peaks = local+lf+ripple.max(axis=0)
    rms = np.sqrt(acrms(current)**2+dc**2+abs(line)**2/2)
    crest = current.max(axis=0)-slow+abs(line)
    im = (drive-b)[:, :, None]*frac[:, None, :]
    il = abs(line[:, None]*fl)/np.sqrt(2)
    amps = np.sqrt(acrms(time(im, np.zeros((m, 8))))**2+il**2)
    eq = np.sqrt((amps[:, 0]**2-il[:, 0]**2)/(1 if khz >= 100 else .95)**2
                 +(il[:, 0]/.32)**2)
    loss = amps**2*R
    loss[:, 0] = amps[:, 0]**2*par[1]*.001
    return dict(local_peak_V=peaks.max(), tap=int(ids[peaks.argmax()]),
                nuisance_margin_mV=1000*(pickup(-1)-peaks.max()),
                D504_blocked_pct=100*(u>1e-8).mean(axis=0).max(), D504_max_rms_A=rms.max(),
                D504_peak_A=crest.max(), C502_raw_rms_A=amps[:, 0].max(),
                C502_extrapolated_equiv_A=eq.max(), max_ceramic_A=amps[:, 1:7].max(),
                R580_W=.010*amps[:, 0].max()**2, C502_ESR_W=loss[:, 0].max(),
                head_carrier_pp_mV=1000*np.ptp(time(head*b.sum(axis=1), np.array(0.))),
                head_120Hz_pp_mV=2000*abs(hp[0]*(line.sum()-max(dc.sum()-FIXED/head_V,0))))


def acrms(x):
    return x.std(axis=0)



def shared():
    for n, case, test, lost in product(ISAT, SOURCES, ('slots','paired','skew','dip','aligned'), range(4)):
        ids, ds = sources(case, lost, n, test)
        # Sum at ideal common node and at local banks first, then solve
        # the independent head ladder for each assumed network.
        hv = wave(sum(ds, ()), True, 32000, 2.)
        report = dict(nom_uH=n, roster=case, phase=test, missing=lost,
                      active_legs=2*len(ids), kHz=ds[0][0].f, DC_W=hv.avg*48,
                      open_sum_AC_A=hv.ac, open_sum_peak_A=hv.peak,
                      max_lumped_AC_A=max(wave(legs, True).ac for legs in ds))
        for name, par in NETWORKS.items():
            yield dict(**report, network=name, **solve(ids, ds, par))


def remedies():
    # Design probes, including deliberately optimistic routes. Leave all
    # installed divider values fixed and recheck both timing resolutions.
    options = dict(ref=NETWORKS['ref'], aged=NETWORKS['aged'],
                   shorter=(820, 7.5, 12, 14.396165, 4.7, 3, 1, 70),
                   more_C=(820, 7.5, 12, 12, 9.4, 2, .5, 70),
                   tighter=(820, 7.5, 12, 12, 9.4, 2, .5, 40),
                   tighter_aged=(557.6, 15, 12, 12, 9.4, 2, .5, 40),
                   longer_aged=(557.6, 15, 20, 14.396165, 9.4, 2, .5, 40))
    for case, (option, params) in product(
            ('small_reserved', 'light24', 'mid24', 'run28', 'reserve28'), options.items()):
        samples = []
        for lost, test in product(range(4), ('slots','paired','skew','dip','aligned')):
            ids, ds = sources(case, lost, 10, test)
            pair_runs = [solve(ids, ds, params, n) for n in (512, 1024)]
            worst = max(r['local_peak_V'] for r in pair_runs)
            rest = {k:max(r[k] for r in pair_runs) for k in (
                'C502_raw_rms_A','max_ceramic_A','R580_W','D504_peak_A','D504_max_rms_A')}
            samples.append(dict(worst_V=worst, test=test, lost=lost, **rest,
                                delta_V=abs(pair_runs[0]['local_peak_V']-pair_runs[1]['local_peak_V'])))
        worst = max(samples, key=lambda x:x['worst_V'])
        locked = max(x['worst_V'] for x in samples if x['test'] in ('slots','paired','skew'))
        yield dict(roster=case, trial=option, sweeps=len(samples)*2, locked_max_V=locked,
                   max_V=worst['worst_V'], worst=worst['test'], lost=worst['lost'],
                   room_mV=1000*(pickup(-1)-worst['worst_V']),
                   **{k:max(s[k] for s in samples) for k in (*rest, 'delta_V')})
