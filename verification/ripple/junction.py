"""Switching-period current injection through two RLC networks and D504.

V, A, microseconds, microhenries and microfarads. Complex arrays hold
positive-frequency coefficients, excluding DC. Keep an odd point count so
that every positive bin has a distinct negative-frequency partner.
"""
from dataclasses import dataclass
from math import pi
from functools import lru_cache

import numpy as np

from winding import Curve, pair


def ac(x):
    return np.fft.rfft(x, norm='forward')[..., 1:]


def trace(x):
    n = x.shape[-1]
    dc = np.zeros((*x.shape[:-1], 1))
    return np.fft.irfft(np.concatenate((dc, x), axis=-1), n=2*n+1, norm='forward')


def rms(x):
    return np.sqrt(2.*np.sum(abs(x)**2, axis=-1))


def peak(x):
    return np.max(abs(trace(x)), axis=-1)


def watts(i, v):
    return 2.*np.sum((i*v.conj()).real, axis=-1)


@dataclass(frozen=True)
class Stage:
    vl: float = 21.6
    vh: float = 52.5
    total: float = 11.585
    share: float = .525
    delay: float = 0.
    skew: float = 175.
    l1: float = 9.
    l2: float = 11.
    bias: float = 0.

    def windings(self, hz):
        return pair(self.vl, self.vh, (Curve(self.l1, self.bias), Curve(self.l2, self.bias)),
                    self.total, self.share, self.skew, hz)


def charge(leg, t, high):
    """Exact cumulative ampere-microseconds, including a fractional cell."""
    x = t-leg.offset
    p = x % leg.period
    a = leg.core.moment(leg.valley)
    flux = np.maximum(0., np.minimum(leg.vl*p, leg.swing-(p-leg.rise)*(leg.vh-leg.vl)))
    i = leg.core.current(a+flux)
    integral = np.zeros_like(i)
    for lo, hi, l, slope in leg.core.sections:
        b = np.clip(i, lo, hi)
        integral += .5*(l-slope*lo)*(b*b-lo*lo)+(slope/3.)*(b**3-lo**3)
    integral -= leg.core.moment(leg.valley, 1)
    full = leg.average(high=high)*leg.period
    return (np.floor(x/leg.period)*full +
            np.where(p < leg.rise, 0. if high else integral/leg.vl,
                     full-integral/(leg.vh-leg.vl)))


@lru_cache(maxsize=96)
def source(stage, hz, bins, edge_ns):
    """Cell averages then unit-charge Gaussian commutation (10–90% width)."""
    t = 1.e6/hz
    n = 2*bins+1
    s = 2j*pi*np.arange(1, bins+1)/t
    sigma = .001*edge_ns/2.563103
    # Eightfold integration grid plus phase de-embedding of the half cell.
    dt = t/(8*n)
    times = np.arange(8*n+1)*dt
    legs = stage.windings(hz)
    waves = []
    for high in (False, True):
        current = sum(np.diff(charge(x, times, high))/dt for x in legs)
        dc = sum(x.average(high=high) for x in legs)
        assert abs(current.mean()-dc) < 1.e-8 and current.min() > -1.e-7
        waves.append((dc, ac(current)[:bins]*np.exp(.5*(s*sigma)**2-s*(stage.delay+.5*dt))))
    return s, *waves


@dataclass(frozen=True)
class Layout:
    # Nominal or installed trials, in nH and mOhm unless noted.
    lead: float = 830.
    pack: float = 50.
    branch: float = 310.
    pitch: float = 90.  # loop, both bars
    post: float = 112.
    bank: float = 20.
    bank_C: float = 39000.
    bank_R: float = 16.
    bulk_L: float = 60.  # includes the parallel link inductance
    bulk_R: float = 21.
    bulk_C: float = 557.6
    links: str = 'two'
    input_L: float = 25.
    output_L: float = 15.
    gyc: str = 'aged'
    ceramic: str = 'floor'
    c524: float = .010
    junction_nF: float = 2.
    characteristic: str = 'hot'


@dataclass(frozen=True)
class Store:
    c: float
    esr: float
    loop: float
    route: float = 0.

    def z(self, s):
        return .001*(self.esr+self.route+s*self.loop)+1./(s*self.c)


def stores(layout, high):
    """Each member has a separate complete series impedance."""
    parts = {}
    if high:
        parts['C524'] = Store(layout.c524, 3980. if layout.ceramic == 'loss' else 80., 8.)
    for j in range(6 if high else 1):
        key = f'C{504+j}' if high else 'C551'
        c = Store(1., 12., 3.) if high else Store(1., 5., 2.)
        if layout.ceramic == 'open_one' and not j:
            continue
        if layout.ceramic == 'loss':
            c = Store(1., 159., 3.)
        if layout.ceramic == 'high':
            c = Store(2.783, 6., 2.)
        if layout.ceramic == 'weak':
            c = Store(.50, 24., 5.)
        if layout.ceramic == 'last' and j:
            continue
        if layout.ceramic == 'graded':
            c = Store(1.+.04*j, 13.-.4*j, 3.3-.12*j)
        if layout.ceramic == 'mismatch':
            c = Store(2.2, 5., 1.) if not j else Store(.5, 24., 5.)
        parts[key] = c
    for j in range(2):
        key = f'C{(554 if high else 552)+j}'
        l = layout.output_L if high else layout.input_L
        g = Store(31.36, 48., l, 5.)
        if layout.gyc == 'none' or layout.gyc == 'single' and j:
            continue
        if layout.gyc == 'fresh':
            g = Store(56., 24., l, 5.)
        if layout.gyc == 'upper':
            g = Store(87.36, 24., l, 5.)
        if layout.gyc == 'cold':
            g = Store(31.36, 120., l, 5.)
        if layout.gyc == 'mismatch' and j == 0:
            g = Store(87.36, 24., 10. if high else 20., 2.)
        if layout.gyc == 'graded' and j == 0:
            g = Store(31.36*1.1, 48.*.9, l*.9, 4.5)
        parts[key] = g
    return parts


def local(layout, s, high):
    """Return admittances and the two-path division to the C502 lug."""
    parts = stores(layout, high)
    y = {k: 1./p.z(s) for k, p in parts.items()}
    factors = {}
    if high and layout.links != 'open':
        paths = {'R580': (10.5, 10.)}
        if layout.links != 'single':
            paths['R581'] = (10.5, 10.)
        if layout.links == 'unequal':
            paths['R581'] = (9.5, 3.)
        leg = {k: 1000./(r+s*l) for k, (r, l) in paths.items()}
        # Hold the common part fixed as links open or change.
        c = Store(layout.bulk_C, layout.bulk_R, layout.bulk_L-5., 5.)
        parts['C502'] = c
        y['C502'] = 1./(c.z(s)+1./sum(leg.values()))
        factors = {k: (paths[k], z/sum(leg.values())) for k, z in leg.items()}
    return parts, y, factors


def wires(layout, slots, s):
    eye = np.eye(len(slots))[None]
    runs = np.minimum.outer(slots, slots)[None]
    trunk = runs*(.002+.001*layout.pitch*s[:, None, None])+.0004
    bank = .001*(layout.bank_R+layout.bank*s)+1./(s*layout.bank_C)
    post = .030+.001*layout.post*s
    branch = .068+.001*layout.branch*s
    z = trunk+bank[:, None, None]+branch[:, None, None]*eye
    return z, trunk, bank, post, branch


# Table 3 data at 5/10/15/30 A, plus explicitly approximate knee sensitivities.
JF = np.array([0., .0001, .001, .01, .1, .5, 1., 2., 3., 4., 5., 10., 15., 30.])
VF = {
    'hot': np.array([0., .002, .008, .045, .130, .215, .245, .290, .320, .355,
                     .385, .475, .525, .605]),
    'room': np.array([0., .070, .135, .200, .274, .330, .360, .400, .430, .455,
                      .475, .555, .620, .740]),
    'stress': np.array([0., .090, .155, .220, .294, .350, .390, .435, .465, .490,
                        .515, .595, .660, .800]),
    'short': np.zeros_like(JF),
}


def mat(a, x):
    return np.einsum('fij,jf->if', a, x)


def solve_diode(z, drive, mean, cj, vf):
    """D504 series element, monotone forward table with parallel displacement.

    Unknowns are conductive i>=0 and v in vf(i)+N_[0,inf)(i).
    v = drive - Z (i + s Cj v) at AC, mean current imposed at DC.
    Apply Douglas–Rachford to the series network and diode graphs. At
    convergence the two conductive-current proxies coincide at every sample.
    """
    n = 2*drive.shape[-1]+1
    eye = np.eye(len(mean))[None]
    # A slope near the operating point limits stiff low-current iterations.
    k = np.clip(np.searchsorted(JF, np.min(mean)), 1, len(JF)-1)
    r = max(.02, min(2., (vf[k]-vf[k-1])/(JF[k]-JF[k-1])))
    a = eye+z*cj[:, None, None]
    inv = np.linalg.inv(a+z/r)
    direct = mat(inv, drive/r)
    adjust = inv@a
    table = vf+r*JF
    guess = mean-np.interp(mean, JF, vf)/r
    x = np.broadcast_to(guess[:, None], (len(mean), n)).copy()
    for step in range(4096):
        q = mean[:, None]+trace(direct+mat(adjust, ac(x)))
        reflected = 2.*q-x
        p = np.interp(r*reflected, table, JF)
        err = np.max(abs(p-q))
        if err < 2.e-10:
            assert np.max(p) < JF[-1]
            v = r*(reflected-p)
            return p, v, step+1
        x += 1.45*(p-q)
    raise RuntimeError(f'D504 iteration failed, current mismatch {err:g} A')


@dataclass
class Member:
    name: str
    i: np.ndarray
    v: np.ndarray
    part: Store

    @property
    def watts(self):
        return .001*self.part.esr*rms(self.i)**2


def members(s, voltage, termination):
    parts, y, links = termination
    for k, p in parts.items():
        i = voltage*y[k]
        # C502 terminal-plane trial includes 4 nH internal. For every other
        # capacitor keep the complete mounted ESL in the observed voltage.
        l = 4. if k == 'C502' else p.loop
        v = i*(.001*(p.esr+l*s)+1./(s*p.c))
        yield Member(k, i, v, p)
    for k, ((r, l), share) in links.items():
        i = voltage*y['C502']*share
        yield Member(k, i, i*.001*(r+s*l), Store(0., r, l))


def solve(stages, layout=Layout(), hz=99497., bins=512, edge_ns=50., head_dc=48.69,
          slots=None):
    """Return currents positive toward the head or into a passive load."""
    m = len(stages)
    slots = np.array(np.arange(1, m+1) if slots is None else slots)
    assert m > 0 and m == len(set(slots)) and all(1 <= k <= 3 for k in slots)
    data = [source(stage, hz, bins, edge_ns) for stage in stages]
    s = data[0][0]
    winding = np.stack([x[1][1] for x in data])
    dc = np.array([x[2][0] for x in data])
    high = np.stack([x[2][1] for x in data])
    low_parts = local(layout, s, False)
    high_parts = local(layout, s, True)
    cable = .001*(layout.pack+layout.lead*s)
    boost = -winding/(1./cable+sum(low_parts[1].values()))
    post = -boost/cable
    zlocal = 1./sum(high_parts[1].values())
    wiring, trunk, bank, tap, branch = wires(layout, slots, s)
    z = wiring+zlocal[:, None, None]*np.eye(m)
    cj = .001*layout.junction_nF*s
    vf = VF[layout.characteristic]
    di, dv, steps = solve_diode(z, zlocal*high, dc, cj, vf)
    export = ac(di)+cj*ac(dv)
    local_v = zlocal*(high-export)
    head = bank*export.sum(axis=0)
    tee = head+mat(trunk, export)
    j104 = tee+tap*export
    out = tee+branch*export
    v_err = np.max(abs(trace(local_v-out-ac(dv))))
    cap_i = local_v*sum(high_parts[1].values())
    i_err = max(np.max(abs(high-cap_i-export)), np.max(abs(post-boost*sum(low_parts[1].values())-winding)),
                np.max(abs(di.mean(axis=1)-dc)))
    # Check reverse blocking at the diode, excluding capacitive current.
    blocked = (di == 0.)
    assert (not blocked.any() or np.max(dv[blocked]) <= 1.e-8)
    assert np.max(abs(dv[~blocked]-np.interp(di[~blocked], JF, vf))) < 1.e-7
    # Keep the same dc topology as the ac case, no assumed drop through
    # the head store and no dc credit for a blocking diode.
    trunk_R = .002*np.minimum.outer(slots, slots)+.0004
    v_dc = head_dc+trunk_R@dc+.068*dc+dv.mean(axis=1)
    losses = []
    currents = []
    for j in range(m):
        parts = list(members(s, boost[j], low_parts))+list(members(s, local_v[j], high_parts))
        currents.append({p.name: p for p in parts})
        consumed = np.zeros(2)
        for p in parts:
            which = int(p.name not in ('C551', 'C552', 'C553'))
            consumed[which] += p.watts+.001*p.part.route*rms(p.i)**2
        losses.append(consumed)
    low_heat, high_heat = np.stack(losses).T
    low_miss = watts(-boost, winding)-.001*layout.pack*rms(post)**2-low_heat
    diode_heat = np.mean(di*dv, axis=1)
    path_heat = (.068*np.sum(dc**2+rms(export)**2)+dc@trunk_R@dc+
                 watts(export, mat(trunk, export)).sum()+.001*layout.bank_R*rms(export.sum(axis=0))**2)
    delivered = head_dc*dc.sum()
    injected = v_dc@dc+watts(local_v, high).sum()
    high_miss = injected-(delivered+path_heat+diode_heat.sum()+high_heat.sum())
    assert max(abs(high_miss), np.max(abs(low_miss))) < 1.e-6
    assert i_err < 1.e-8 and v_err < 5.e-6
    # D503 heat is upstream of the imposed current plane. Linear continuation
    # past zero is not allowed. Tiny negative FFT residuals are clipped here only.
    inject = dc[:, None]+trace(high)
    assert inject.min() > -1.e-4 and inject.max() < JF[-1]
    d503 = np.mean(np.maximum(0., inject)*np.interp(inject, JF, vf), axis=1)
    return dict(s=s, low=winding, winding_dc=np.array([q.total for q in stages]),
                high=high, dc=dc, post=post, boost=boost, local=local_v, local_dc=v_dc,
                branch=export, di=di, dv=dv, head=head, tee=tee, tap=j104, parts=currents,
                steps=steps, v_err=v_err, i_err=i_err, input_err=max(abs(low_miss)),
                output_err=high_miss, local_power=v_dc*dc+watts(local_v, high), path_heat=path_heat, d503=d503, d504=diode_heat,
                low_heat=low_heat, high_heat=high_heat, injected=injected, delivered=delivered)
