"""Periodic complementary D504 solution. SI unless columns state otherwise."""
from itertools import product
from pathlib import Path
import numpy as np
from run import read, save, LIMITS
import model as prior

D = Path(__file__).parent
TAU = 2*np.pi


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


def solve(ids, q, mean, par, khz, phase, cap=.032, branch=None, n=512, mismatch=False, head_V=48.):
    """phase=None finds phases minimizing the most exposed branch."""
    m = len(ids)
    f = khz*1000
    if branch is None:
        branch = par[-1]*1e-3
    a = np.arange(1, n//2+1)
    h = TAU*1j*a
    # Real positive loss near Nyquist regularizes blocked-edge discontinuities.
    # The Nyquist bin is purely real, as required by a real discrete signal.
    s = h*f + n*f*(a/(n/2))**8
    s[-1] = s[-1].real
    z, frac, C, R = split(s, par, mismatch)
    head, links = network(s, ids, par, cap, branch)
    net = links+head[:, None, None]
    y = np.linalg.inv(net+z[:, None, None]*np.eye(m))
    delta = q*(1-q)*52.5/(54.4e-6*f)
    ph = np.exp(-h[:, None]*q)
    ip = ((mean+delta/2-(mean-delta/2)*ph)/h[:, None]
          -delta/q*(1-ph)/h[:, None]**2)*np.sinc(a*f*50e-9)[:, None]**2
    ip[-1] = 0

    def time(x, dc):
        return np.fft.irfft(np.concatenate((dc[None], x)), axis=0, n=n)*n

    # Freeze the line-frequency phase at the most negative instant for
    # the worst branch. Correct the HF network without varying its DC delivery.
    low = np.array([TAU*120j])
    zl, fl, *_ = split(low, par, mismatch)
    hp, lp = network(low, ids, par, cap, branch)
    dc = q*mean
    line = np.linalg.solve(lp[0]+hp[0]+zl[0]*np.eye(m),
                           np.ones(m)*hp[0]*max(dc.sum()-103/head_V, 0))
    if phase is None:
        transfer = y*(z[:, None]*ip)[:, None, :]
        traces = time(transfer, np.zeros((m, m)))
        victim = np.argmin(dc-abs(line)+traces.min(axis=0).sum(axis=1))
        delay = -traces[:, victim].argmin(axis=0)/n
    else:
        delay = phase-q
    drive = ip*np.exp(-h[:, None]*delay)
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
    # Internal dielectric excursion for each branch, separate from terminal ESL.
    cap_wave = time(im/(s[:, None, None]*C), np.zeros((m, 8)))
    dielectric = cap_wave.max(axis=0)+local[:, None]+abs(line[:, None]*fl/(low[0]*C))
    info = dict(linear_min_A=base.min(), diode_min_A=max(0., current.min()),
                blocked_pct=100*(u>1e-8).mean(axis=0).max(), gap_V=u.max(), iterations=it,
                balance_nW=residual*1e9, branch_RMS_A=rms.max(), crest_A=crest.max(),
                worst_tap=int(ids[peaks.argmax()]), local_peak_V=peaks.max(),
                equiv_A=eq.max(), room_125C_A=11.2-eq.max(), room_105C_A=15.9-eq.max())
    return info, np.stack((amps.max(axis=0), loss.max(axis=0), dielectric.max(axis=0)), axis=1)


def acrms(x):
    return x.std(axis=0)


def study():
    old = read(LIMITS/'reservoir/Harmonics.csv')
    assert len(old) == 576
    cases, parts = [], []
    controls = 0
    for ix, r in enumerate(old, 1):
        target = r['OR_positive'] == 'False'
        key, lost, hz, clock = r['sources'], int(r['missing_tap']), float(r['kHz']), r['clock']
        ids, q, avg = prior.active(key, lost)
        par = prior.NETWORK[r['network']]
        phase = None if clock == 'free' else np.round((ids-1)/3, 3)
        args = (ids, q, avg, par, hz, phase)
        initial, _ = solve(*args, n=512)
        if not target:
            assert initial['iterations'] == 0
            if clock == 'slots':
                assert abs(initial['equiv_A']-float(r['C502_100k_equiv_A'])) < .003
                controls += 1
        for mode in ['matched', 'spread', 'damped'] if target else ['matched']:
            point = args
            if mode == 'damped':
                # Short geometry plus explicit resistance in polymer path.
                point = (ids, q, avg, (par[0], par[1], 12, 12, *par[4:]), hz, phase)
            if target:
                thin, _ = solve(*point, n=512, mismatch=mode != 'matched')
                final, channels = solve(*point, n=1024, mismatch=mode != 'matched')
                deltas = [abs(final[k]-thin[k]) for k in ('equiv_A','local_peak_V','crest_A')]
            else:
                final = initial
                deltas = ['']*3
            cases.append(dict(row=ix, source=key, lost=lost, kHz=hz, clock=clock,
                              network=r['network'], uncertain=target, model=mode, **final,
                              delta_A=deltas[0], delta_V=deltas[1], delta_crest_A=deltas[2]))
            if target:
                for ref, (a, w, v) in zip([502, *range(504,510), 524], channels):
                    parts.append(dict(row=ix, model=mode, ref='C'+str(ref), rms_A=a,
                                      ESR_W=w, dielectric_peak_V=v))
    assert len(parts) == 87*3*8 and controls == 253
    assert any(r['iterations'] for r in cases)
    for source, lost, name, f, expected in [('goal',0,'reference',100,5.75),
                                           ('450W_AC',0,'reference',100,5.31),
                                           ('goal',1,'long_path',110,11.30)]:
        value = next(prior.harmonics(source,lost,name,f))['C502_100k_equiv_A']
        assert abs(value-expected) < .006
    save(D/'Cases.csv', cases)
    save(D/'Elements.csv', parts)
    mounting(old)



def mounting(old):
    """Damping sensitivity, max across the blocked-risk rows per design cell."""
    rows = []
    candidates = [r for r in old if r['OR_positive'] == 'False']
    for inductance, added in product((12,20,25,30,40), (2,12,22,32)):
        samples = []
        for r in candidates:
            key, lost = r['sources'], int(r['missing_tap'])
            ids, q, avg = prior.active(key, lost)
            par = prior.NETWORK[r['network']]
            phase = None if r['clock']=='free' else np.round((ids-1)/3,3)
            design = (par[0],par[1],inductance,added,*par[4:])
            info, parts = solve(ids,q,avg,design,float(r['kHz']),phase,n=512,mismatch=True)
            info.update(strip_W=parts[0,0]**2*(added-2)*.001,
                        polymer_W=parts[0,1],ceramic_A=parts[1:7,0].max())
            samples.append(info)
        rows.append(dict(L_nH=inductance,series_mohm=added,tests=len(samples),
                         blocked=sum(r['iterations']>0 for r in samples),
                         **{k:max(r[k] for r in samples) for k in
                            ['equiv_A','strip_W','polymer_W','ceramic_A','crest_A','local_peak_V']}))
    save(D/'Mounting.csv',rows)
