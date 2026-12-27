"""Periodic boost waveforms. V, A, microseconds, microhenries, microjoules.

Use volt-seconds as the independent variable. The differential-L curves
are sensitivities only. No extrapolation past the last bias point.
"""
from dataclasses import dataclass
from math import sqrt

import numpy as np
from scipy.optimize import brentq


@dataclass(frozen=True)
class Curve:
    l0: float
    shift: float = 0.  # zero selects constant incremental L

    def __post_init__(self):
        if self.l0 <= 0. or self.shift < 0.:
            raise ValueError('invalid differential inductance trial')

    @property
    def sections(self):
        if not self.shift:
            return [(0., 100., self.l0, 0.)]
        edge = [0., 30.*self.shift, 34.*self.shift, 37.*self.shift]
        return [(a, b, self.l0*(1.-.10*j), -.10*self.l0/(b-a))
                for j, (a, b) in enumerate(zip(edge, edge[1:]))]

    def incremental(self, i):
        for lo, hi, l, slope in self.sections:
            if lo <= i <= hi:
                return l+(i-lo)*slope
        raise ValueError('outside differential-L screen')

    def moment(self, i, power=0):
        """Integral x^power Ldiff(x) dx between 0 and i."""
        if i < 0.:
            raise ValueError('unilateral waveform')
        value = 0.
        for lo, hi, l, slope in self.sections:
            b, n = min(i, hi), power+1
            value += (l-slope*lo)*(b**n-lo**n)/n+slope*(b**(n+1)-lo**(n+1))/(n+1)
            if i <= hi:
                return value
        raise ValueError('beyond last bias point')

    def current(self, flux):
        """Invert integral Ldiff(x) dx with a stable quadratic root."""
        if not self.shift:
            return flux/self.l0
        x = np.asarray(flux)
        if x.min() < -1.e-9 or x.max() > self.moment(37.*self.shift)+1.e-8:
            raise ValueError('flux outside model')
        y = np.zeros_like(x, dtype=float)
        for lo, hi, l, slope in self.sections:
            f = np.clip(x, self.moment(lo), self.moment(hi))-self.moment(lo)
            y += 2.*f/(l+np.sqrt(l*l+2.*slope*f))
        return y


@dataclass(frozen=True)
class Pulse:
    core: Curve
    vl: float
    vh: float  # includes series drops
    period: float
    offset: float  # microseconds
    valley: float
    peak: float

    @property
    def swing(self):
        return self.core.moment(self.peak)-self.core.moment(self.valley)

    @property
    def rise(self):
        return self.swing/self.vl

    @property
    def fall(self):
        return self.swing/(self.vh-self.vl)

    @property
    def idle(self):
        return max(0., self.period-self.rise-self.fall)

    @property
    def knots(self):
        return [(self.offset+t) % self.period for t in (0., self.rise, self.rise+self.fall)]

    def average(self, power=1, high=False):
        di = self.core.moment(self.peak, power)-self.core.moment(self.valley, power)
        factor = 1./(self.vh-self.vl) + (0. if high else 1./self.vl)
        return factor*di/self.period

    def sample(self, time, high=False):
        t = (time-self.offset) % self.period
        flux = np.maximum(0., np.minimum(self.vl*t, self.swing-(t-self.rise)*(self.vh-self.vl)))
        out = self.core.current(self.core.moment(self.valley)+flux)
        return np.where(t >= self.rise, out, 0.) if high else out


def solve(core, vl, vh, period, mean, offset=0.):
    if not 0 < vl < vh or period <= 0. or mean < 0.:
        raise ValueError('passive conduction or reversal requires another model')
    full = vl*(1.-vl/vh)*period
    if not core.shift:
        slope = full/core.l0
        a = max(0., mean-.5*slope)
        b = a+slope if a else sqrt(2.*mean*slope)
    else:
        # With CCM the flux swing is fixed. A zero-current interval instead
        # fixes the valley and shortens the swing.
        top = 37.*core.shift
        critical = float(core.current(full))
        if mean*full <= core.moment(critical, 1):
            a = 0.
            b = brentq(lambda z: core.moment(z, 1)-mean*full, 0., critical)
        else:
            def excess(z):
                low = float(core.current(core.moment(z)-full))
                return core.moment(z, 1)-core.moment(low, 1)-mean*full
            b = brentq(excess, critical, top)
            a = float(core.current(core.moment(b)-full))
    pulse = Pulse(core, vl, vh, period, offset, a, b)
    assert abs(pulse.average()-mean) < 1.e-9
    assert abs(vl*mean-vh*pulse.average(high=True)) < 1.e-8
    return pulse


def pair(vl, vh, cores, mean, share=.5, skew=180., hz=100000.):
    t = 1.e6/hz
    return (solve(cores[0], vl, vh, t, mean*share),
            solve(cores[1], vl, vh, t, mean*(1.-share), skew*t/360.))


def joint_moments(legs, high=False):
    """Knot-aware quadrature of the simultaneous pair, including pulse edges."""
    t = legs[0].period
    k = np.unique([0., t, *legs[0].knots, *legs[1].knots])
    d = np.diff(k)
    ok = d > 1.e-10
    a, d = k[:-1][ok], d[ok]
    x, w = (NONLINEAR if any(p.core.shift for p in legs) else LINEAR)
    samples = (a[:, None]+d[:, None]*x).ravel()
    weights = (d[:, None]*w).ravel()/t
    y = sum(p.sample(samples, high) for p in legs)
    # Include the two one-sided values of every interval. At positive slope
    # convex L^-1(flux) gives its largest value at an interval boundary.
    ends = np.r_[a+1.e-11, a+d-1.e-11]
    top = max(sum(p.sample(ends, high) for p in legs))
    mu = sum(p.average(high=high) for p in legs)
    assert abs(y@weights-mu) < 1.e-7
    rms = sqrt(y**2@weights)
    return float(top), rms, sqrt(max(0., rms*rms-mu*mu))


def nodes(n):
    x, w = np.polynomial.legendre.leggauss(n)
    return .5*(x+1.), .5*w


LINEAR, NONLINEAR = nodes(2), nodes(16)
