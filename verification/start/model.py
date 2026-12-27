"""Offline source envelopes. No circuit interfaces, firmware or hardware permits."""
from dataclasses import dataclass
from math import exp, log, sqrt
from loads import BUDGET, BUS, LIMITS

# SI. These are acceptance trials, not qualified limits.
ETA = .80
EXTRA = 2.0               # includes wiring and transfer logic
IN_LOW, IN_HIGH = 9., 75.
VSET = 12.
DV = VSET * (.010 + .002 + .002 + .0002 * 80) + .150
SOURCE_LO, SOURCE_HI = VSET - DV, VSET + DV
TRUNK_LO, TRUNK_HI = LIMITS['COIL_RAW']
FALL = .20                 # candidate full path drop ceiling to worst 12 V tap
OUTPUT_C = .0024
COLD_MIN_A = .0485 / (.0056 * 1.01)
COLD_MAX_A = .0615 / (.0056 * .99)
SHARED = .020              # common loop upstream of start tap
MAIN = .030                # independent post-tap path to LV_IN
AUX_BAT = .075             # independent battery load reserve
EFF_RAMP = .60             # lightly loaded boost ramp
EFF_RUN = .75              # loaded boost sensitivity
RAMP_W = 12.
SUPPORT_W = 85.
# R8221 (3.92k +0.1%) × C8223 (470n +20% trial). Include a separate lag.
TAU_US = 2214.
assert TAU_US > 3920 * 1.001 * 470e-9 * 1.20 * 1e6
IDLE_A = .017
RUN_R = .060
CAP = .000720
ESR = .020
BUS_ESR = .020
BUS_MIN = BUS['head'] * .8
BUS_MAX = .055             # includes attached leg(s), local bias parts and tolerance
assert BUS_MAX > (BUS['head'] + 3 * BUS['C502']) * 1.2


def load(stage):
    return BUDGET[stage]['SYS12_W'] + EXTRA


def cpl(v, r, watts):
    """High equilibrium of a resistive Thevenin source and constant power."""
    det = v*v - 4*r*watts
    if det <= 0:
        raise ValueError('no stable CPL point')
    return (v + sqrt(det)) / 2


def cold(post, watts, other_A=0., eta=ETA, loop=.080):
    # 'post' is a specified loaded floor at the battery posts.
    v = cpl(post - SHARED * (other_A + AUX_BAT), loop, watts / eta)
    a = watts / (eta * v)
    total = a + other_A + AUX_BAT
    return v, a, total, post - SHARED * total - MAIN * other_A


def precharge(v, r, c, idle, loop=.080):
    # Idle current assumed present from t=0. Peak and pulse energy below
    # overbound a non-negative load by summing idle and full RC peak terms.
    t = .100
    total = r + loop + ESR
    tau = total * c
    residual = total * idle + (v - total * idle) * exp(-t / tau)
    i_peak = v / total + idle
    i2t = (v / total)**2 * tau / 2 + 2 * v / total * idle * tau + idle**2 * t
    return dict(post_V=v, R_ohm=r, Cin_uF=c*1e6, idle_mA=idle*1000, peak_A=i_peak,
                peak_W=r*i_peak**2, upper_I2t_A2s=i2t, upper_R_J=i2t*r,
                residual_mV=residual*1000, at_100ms_V=v-residual,
                result='inside' if residual <= .30 and v-residual >= IN_LOW else 'reject')


def ramp(v, bank=BUS_MAX, leakage=.001):
    # Slowest 22 Ω +1%, with leakage and an 88 mV residual criterion.
    # Include 3 V diode-drop sensitivity for energy, never as closure credit.
    r = 22 * 1.01
    resid = .088
    if leakage * r >= resid:
        return None
    decay = r * bank * log((v - r * leakage) / (resid - r * leakage)) + .100
    current = RAMP_W / (10.4 * EFF_RAMP)
    before = cold(v, load('transfer'), current)
    bank_start = max(0, before[3] - 3 - resid)
    rise = .5 * bank * (48.4**2 - bank_start**2) / (RAMP_W - leakage * 48.4)
    return dict(post_V=v, R414_initial_A=v / 21.78, R414_initial_W=v*v/21.78,
                bank_energy_J=.5*bank*v*v, settle_s=decay, ramp_s=rise,
                to_handoff_s=decay+rise+2., overlap_A=before[2], LV_IN_V=before[3])


def hold(gap_us, watts=load('transfer'), c=OUTPUT_C * .8):
    # Worst discharge current is bounded by watts / floor while in window.
    # Include I²R heating and entire ESR step at that bound.
    floor = TRUNK_LO + FALL
    i = watts / floor
    w = watts + ESR * i*i
    v = sqrt(max(0, SOURCE_LO**2 - 2*w*gap_us*1e-6/c)) - ESR*i - FALL
    us = .5*c*(SOURCE_LO**2 - (floor + ESR*i)**2) / w * 1e6
    return dict(blackout_us=gap_us, trial_min_tap_V=v, max_blackout_us=us,
                UV_slack_mV=(v-TRUNK_LO)*1000, OV_slack_mV=(TRUNK_HI-SOURCE_HI)*1000,
                result='inside' if v >= TRUNK_LO and SOURCE_HI < TRUNK_HI else 'reject')


@dataclass(frozen=True)
class Transfer:
    post: float = 11.
    bus: float = 48.2
    capacity: float = CAP * .8
    current: float = 9.
    delay_us: int = 50
    boost_lag_us: int = 2000
    boost_tau_us: float = TAU_US
    bank: float = BUS_MIN
    rise_us: int = 5
    series: float = 3.465
    threshold: float = 10.
    eta: float = ETA
    loop: float = .080
    watts: float = load('transfer')


def node(q, ec, eb, drive, limit, series=0.):
    """Solve pin and bus voltages including input and bus ESR.

    ec and eb are internal capacitor voltages. A bounded hot-swap element
    in the run loop charges ec only after fresh two-pole off proofs. A
    prescribed boost current drives the bus terminal, outside bus ESR.
    """
    p = q.watts / q.eta
    b = eb + BUS_ESR * drive
    supply = RUN_R + BUS_ESR + series
    trial = cpl(ec + ESR*limit, ESR, p)
    if b - supply*limit >= trial:
        amps, pin = limit, trial
    else:
        r = 1 / (1/supply + 1/ESR)
        pin = cpl(r*(ec/ESR + b/supply), r, p)
        amps = (b-pin)/supply
        if amps < 0:
            amps, pin = 0., cpl(ec, ESR, p)
    return pin, b-BUS_ESR*amps, amps, amps-p/pin


def transfer(q, step_us=2., record=None):
    """Integrate both banks by midpoint rule. A switch acts on sampled dV.

    Force <= 0.5 us steps through the open interval and limiter turn-on.
    Integrate separately through bypass settling. Also run a 0.5 us
    convergence check. Report the first violation without claiming recovery.
    """
    p = q.watts / q.eta
    ec, _, _, _ = cold(q.post, q.watts, eta=q.eta, loop=q.loop)
    eb = q.bus
    initial = .5 * (q.capacity*ec*ec + q.bank*eb*eb)
    vin_low, bus_low = ec, eb
    peak_in = peak_limiter = peak_r = dissipated = r_heat = net = 0.
    bypass, cleared, trip = None, None, None

    def solve(us, x, y):
        on = us - q.delay_us
        frac = 1 - exp(-max(0., (on-q.boost_lag_us) / q.boost_tau_us))
        drive = SUPPORT_W * frac / 48.5
        limit = q.current * min(1., max(0., on/q.rise_us))
        return drive, *node(q, x, y, drive, limit, q.series if bypass is None else 0.)

    t = 0.
    while t <= 20000:
        injection, vin, bus, amps, cap = solve(t, ec, eb)
        if bypass is None and t >= q.delay_us and bus-vin <= q.threshold:
            bypass = t
            injection, vin, bus, amps, cap = solve(t, ec, eb)
        vin_low, bus_low = min(vin_low, vin), min(bus_low, bus)
        peak_in = max(peak_in, p/vin)
        series = q.series if bypass is None else 0.
        peak_r = max(peak_r, amps*amps*series)
        peak_limiter = max(peak_limiter, amps*(bus-vin-series*amps))
        if record is not None:
            record.append((t, vin, bus, amps))
        if vin_low < IN_LOW or bus_low < 46. or bus > 50. or vin > IN_HIGH:
            trip = 'input window' if vin_low < IN_LOW or vin > IN_HIGH else 'bus window'
            break
        if bypass is not None and bus-vin <= .30 and amps < .99*q.current and cleared is None:
            cleared = t
        if t == 20000:
            break
        h = min(step_us, .5) if t < q.delay_us+10 else step_us
        h = min(h, 20000-t)
        dt = h * 1e-6
        inj, v, b, a, ic = solve(t+h/2, ec+dt*.5*cap/q.capacity,
                                  eb+dt*.5*(injection-amps)/q.bank)
        ec += dt * ic / q.capacity
        eb += dt * (inj-a) / q.bank
        diss = a*(b-v)
        r_heat += dt * a*a*series
        dissipated += dt * diss
        net += dt * (inj*b - diss - ESR*ic**2 - BUS_ESR*(inj-a)**2 - p)
        t += h

    delta = .5 * (q.capacity*ec*ec + q.bank*eb*eb) - initial
    assert abs(delta-net) < 5e-4
    assert peak_in <= 14.
    # After 20 ms, hold the same boost support until 48 V, then taper.
    # Bound linear time using the full 48 V target charge and largest
    # modeled steady demand with 0.3 V path drop. No credit for ESR rebound.
    reserve = injection - p/(46.-.30)
    recharge = ((q.bank*max(0., 48.05-eb) + q.capacity*max(0., 48.05-ec))/reserve
                if cleared is not None and reserve > 0 else None)
    return dict(post_V=q.post, bus_start_V=q.bus, Cin_uF=q.capacity*1e6, limit_A=q.current,
                R_run_ohm=q.series, bypass_at_V=q.threshold,
                BBM_us=q.delay_us, lag_us=q.boost_lag_us, tau_us=q.boost_tau_us,
                bank_mF=q.bank*1e3, efficiency=q.eta, path_ohm=q.loop, source_W=q.watts,
                min_input_V=vin_low, min_bus_V=bus_low, peak_converter_A=peak_in,
                series_peak_W=peak_r, series_J=r_heat, remainder_peak_W=peak_limiter,
                remainder_J=dissipated-r_heat, path_J=dissipated, bus_sample_V=bus,
                bypass_ms=None if bypass is None else bypass*.001,
                within_300mV_ms=None if cleared is None else cleared*.001,
                recharge_bound_ms=None if recharge is None else 20.+recharge*1000,
                result=trip or ('timeout' if cleared is None else
                                'inside' if reserve > 0 else 'insufficient support'))
