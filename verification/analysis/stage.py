"""Dual-phase boost switching model. Units A, V, microsecond, microhenry, milliohm, kHz.
Purely numerical review. No output is a command, power rating or setting.
"""
from dataclasses import dataclass
from math import sqrt

RLOW, RHIGH = 5*(1-.0275), 5*(1+.0275)  # shunt stress, mOhm
IPK_LATE = 62.25*.025625*1.001/RLOW
RIPK = 76.8
CMD = 8*2.5*1.18 / (1+(9530+109)*(1/10000+1/170000))
FIXED = 116.9115
AC450 = (450/.8 + FIXED)/3


@dataclass(frozen=True)
class Leg:
    v: float
    bus: float
    L: float
    mean: float
    phase: float = 0.   # fraction of cycle at start of LOW-side pulse
    f: float = 100.

    def __post_init__(self):
        if not (0 < self.v < self.bus and min(self.L, self.mean, self.f) > 0):
            raise ValueError('Requires positive current, frequency and L in boost')

    @property
    def T(self):
        return 1000/self.f

    @property
    def full(self):
        return self.v*(1-self.v/self.bus)*self.T/self.L

    @property
    def span(self):
        return min(1., sqrt(2*self.mean/self.full))

    @property
    def on(self):
        return (1-self.v/self.bus)*self.span

    @property
    def off(self):
        return self.v/self.bus*self.span

    @property
    def lo(self):
        return max(0., self.mean-self.full/2)

    @property
    def hi(self):
        return self.lo+self.full*self.span

    @property
    def mode(self):
        if abs(self.mean-self.full/2) < 1e-10:
            return 'BCM'
        return 'CCM' if self.lo > 0 else 'DCM'

    @property
    def ms(self):
        return self.span*(self.lo**2+self.lo*self.hi+self.hi**2)/3

    @property
    def delivered(self):
        return .5*(self.lo+self.hi)*self.off

    def at(self, t, high):
        """Instantaneous A and A/us. Input t in periods. Avoid knots."""
        t = (t-self.phase) % 1
        if t < self.on:
            return (0., 0.) if high else (self.lo+self.T*t*self.v/self.L, self.v/self.L)
        if t < self.span:
            m = (self.v-self.bus)/self.L
            return self.hi+self.T*(t-self.on)*m, m
        return 0., 0.


def pair(v, high, L, mean, f=100, offset=0, shift=180, share=0, L2=None):
    return (Leg(v, high, L, mean*(1+share)/2, offset, f),
            Leg(v, high, L2 or L, mean*(1-share)/2, offset+shift/360, f))


def segments(legs, high):
    """Yield both limiting sides of each interval for the aggregate."""
    T = legs[0].T
    assert all(x.T == T for x in legs)
    knots = sorted([0., 1.] + [(x.phase+t) % 1 for x in legs for t in (0., x.on, x.span)])
    for a, b in zip(knots, knots[1:]):
        dt = (b-a)*T
        if dt > 1e-11:
            values = [x.at((a+b)/2, high) for x in legs]
            mid, slope = (sum(z) for z in zip(*values))
            yield dt, mid-slope*dt/2, mid+slope*dt/2, slope


@dataclass(frozen=True)
class Wave:
    avg: float
    low: float
    peak: float
    ms: float
    slope: float
    qpp: float
    vpp: float

    @property
    def rms(self):
        return sqrt(self.ms)

    @property
    def ac(self):
        return sqrt(max(0, self.ms-self.avg**2))


def wave(legs, high=False, c=557.6, esr=29.396):
    """Exact charge (uC) and C+R excursions (mV), constant source/load."""
    avg = sum(x.delivered if high else x.mean for x in legs)
    starts, qs, volts = [], [], []
    q = ms = slope = 0.
    for dt, a, b, m in segments(legs, high):
        slope = max(slope, m)
        starts.extend((a, b))
        ms += dt*(a*a+a*b+b*b)/3
        for t in (0., dt, *(((avg-a)/m, (avg-a)/m-esr*c/1000) if m else ())):
            if 0 <= t <= dt:
                x = q+t*(a-avg+m*t/2)
                qs.append(x)
                volts.append(x*1000/c+esr*(a-avg+m*t))
        q += dt*((a+b)/2-avg)
    assert abs(q) < 1e-7
    return Wave(avg, min(starts), max(starts), ms/legs[0].T, slope,
                max(qs)-min(qs), max(volts)-min(volts))
