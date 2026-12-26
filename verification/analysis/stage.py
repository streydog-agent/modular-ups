"""DP1 boost switching model. Units A, V, microsecond, microhenry, milliohm, kHz.
Purely numerical review. No output is a command, power rating or setting.
"""
from dataclasses import dataclass
from math import exp, hypot, sqrt
from itertools import product

# AGP2923, Doc 932-1, 25 C. Currents at minus 10%, 20%, 30% incremental L.
ISAT = {4.7: (63, 69, 72), 10: (30, 34, 37), 15: (20.5, 23, 24.5)}
TEST_V = (10, 10.4, 12, 18, 24, 28, 31.5, 32)
FSLOW = 1e5*(1-53e-6)/1005
FFAST = 1e5*(1+53e-6)/995
DIP = .75*90*40/40.2/1.001
RLOW, RHIGH = 5*(1-.0275), 5*(1+.0275)  # shunt stress, mOhm
IPK_EARLY = 38.5*.024375*.999/RHIGH  # A/kOhm extrapolated from TI test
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


def filtered(legs, r, esl, tau):
    """Return peak referred mV and error at end of an off ramp.
    Piecewise exact low-pass response to R*i + L*di/dt in periodic equilibrium.
    """
    seg = list(segments(legs, False))
    def run(y):
        maximum = y
        tail = None
        for dt, a, b, m in seg:
            start = r*a+(esl-r*tau)*m
            error = y-start
            if m and error/(tau*r*m) > 1:
                # stationary derivative, inside this interval if before dt
                from math import log
                turn = tau*log(error/(tau*r*m))
                if turn < dt:
                    maximum = max(maximum, start+r*m*(turn+tau))
            y = start+r*m*dt+error*exp(-dt/tau)
            maximum = max(maximum, y)
            if m < 0:
                tail = y/r-b
        return y, maximum, tail
    first = run(0.)[0]/(1-exp(-legs[0].T/tau))
    end, peak, tail = run(first)
    assert abs(end-first) < 1e-7
    return peak, tail


# INA241A2 and TLV9032 force-tap early/late mV, input-referred.
TRIP_LOW = (3135*10*.9965/(10*.9965+11*1.0035)-10)/(20*1.001)-.15
TRIP_HIGH = (3465*10*1.0035/(10*1.0035+11*.9965)+10)/(20*.999)+.15


def sense(legs):
    """Only the two local shunts feed U501. The sum separately feeds U8211."""
    peak = max(x.hi for x in legs)
    raw = max(filtered([x], RHIGH, 5, .2)[0] for x in legs)
    pickup = {}
    for label, esl, pad in [('ideal', 0, 0), ('tight', 5, .5), ('wide', 10, 1)]:
        # Include zero or positive ESL. For a falling slope the ideal corner
        # can be larger. The 2 ns input network is not the INA's bandwidth.
        high = max(filtered(legs, RHIGH+pad, n, .002)[0] for n in (0, esl))
        pickup['sum_'+label+'_margin_mV'] = TRIP_LOW-high
    return dict(leg_early_A=IPK_EARLY*RIPK, leg_ideal_margin_A=IPK_EARLY*RIPK-peak,
                leg_5nH_margin_mV=IPK_EARLY*RIPK*RHIGH-raw, **pickup)


def point(legs):
    lv, hv = wave(legs), wave(legs, True)
    x = legs[0]
    j = max(legs, key=lambda y: y.hi)
    assert abs(hv.avg*x.bus-lv.avg*x.v) < 1e-7
    return dict(leg1=x.mode, leg2=legs[1].mode, on1_us=x.on*x.T, off1_us=x.off*x.T,
                idle1_us=x.T*(1-x.span), boundary1_A=x.full/2, min1_A=x.lo, peak_A=j.hi,
                rms_leg_max_A=max(sqrt(y.ms) for y in legs),
                rms_Qlow_A=sqrt(j.ms*j.on/j.span), rms_Qhigh_A=sqrt(j.ms*j.off/j.span),
                mean_LV_A=lv.avg, peak_LV_A=lv.peak, pp_LV_A=lv.peak-lv.low,
                rms_R501_A=lv.rms, ac_LV_A=lv.ac, slope_sum_A_us=lv.slope,
                C551_2u2_only_pp_V=lv.qpp/2.2, LV470_only_pp_V=lv.qpp/470,
                avg_D503_A=hv.avg, rms_D503_A=hv.rms, peak_D503_A=hv.peak,
                cap_HV_rms_A=hv.ac, cap_charge_uC=hv.qpp, cap_557u6_only_pp_mV=hv.qpp*1000/557.6,
                cap_557u6_29m4_pp_mV=hv.vpp, **sense(legs))


def operating():
    for v, n in product(TEST_V, ISAT):
        for tag, b, bus, p, efficiency, f in (
                ('ideal', 1, 48, 240, 1, 100),
                ('nominal', 1, 49.75, 240, .88, 100),
                ('trial', .81, 49.75, 240, .88, 100),
                ('equal_450', .81, 49.75, AC450, .88, 100),
                ('reserve_450', .81, 49.75, AC450/.9, .88, 100),
                ('light', .81, 49.75, 40, .88, 100),
                ('clock_dip', .81, 49.75, 240, .88, DIP),
                ('low_L', .63, 49.75, 240, .88, FSLOW)):
            mean = p/(v*efficiency)
            legs = pair(v, bus, n*b, mean, f)
            yield dict(nom_uH=n, vin_V=v, probe=tag, eff_uH=n*b, kHz=f, span_V=bus,
                       target_W=p, eta=efficiency, command_margin_A=CMD-mean,
                       **point(legs))


def mismatch():
    """Paired worst metrics, independent witnesses. Include exact phase endpoints."""
    for n, v in product(ISAT, TEST_V):
        records = []
        for b, b2, shift, bias, f in product((.81, 1.1), (.81, 1.1),
                                              (175, 180, 185), (-.05, .05), (FSLOW, FFAST)):
            legs = pair(v, 49.75, n*b, 240/(.88*v)+.1, f,
                        shift=shift, share=bias, L2=n*b2)
            records.append(point(legs))
        out = {k: max(r[k] for r in records) for k in (
            'peak_A', 'rms_leg_max_A', 'peak_LV_A', 'pp_LV_A', 'rms_R501_A',
            'slope_sum_A_us', 'peak_D503_A', 'cap_HV_rms_A', 'cap_charge_uC')}
        out.update({k:min(r[k] for r in records) for k in records[0] if 'margin' in k})
        # Feasible RIPK interval allowing an illustrative clipping delay and
        # NO filter distortion. Saturation figures are 25 C probes.
        rmin = out['peak_A']/IPK_EARLY
        rise = 32/(.81*n)
        yield dict(nom_uH=n, vin_V=v, trials=len(records), **out,
                   min_RIPK_kohm=rmin, max_RIPK_25C_250ns_kohm=(ISAT[n][0]-.25*rise)/IPK_LATE,
                   late_at_min_plus_250ns_A=rmin*IPK_LATE+.25*rise,
                   fixed_late_plus_250ns_A=RIPK*IPK_LATE+.25*rise,
                   max_delay_at_min_25C_us=(ISAT[n][0]-rmin*IPK_LATE)/rise)
