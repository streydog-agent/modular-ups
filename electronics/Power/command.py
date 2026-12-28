"""Current-command plant on U501, TI SNVSAQ6D §§7.5, 8.3.5.3 and 9.2.1.2.5.

Analytical screens only. The output is a requested mean for BOTH windings,
never a measurement, permission, usable current, trip limit or gate timing.
"""
from math import exp, log10, pi, hypot

FREQ = 100_000
COUNTS = 1600  # STM32 trial timer 160 MHz, ARR 1599
R_PHASE = .005
CAP = 1.8e-9
R_DECODER = 100_000  # typical only
TAU = R_DECODER * CAP
GAIN = 2 * .0625 / R_PHASE  # TI Eq 10 at duty 1, identical shunts


def p2p(duty, tau):
    """Steady decoder swing in V for exponential charge/discharge of C601."""
    hi = exp(-duty / (FREQ * tau))
    lo = exp(-(1-duty) / (FREQ * tau))
    peak = 3.125 * (1-hi)/(1-hi*lo)
    return peak * (1-lo)


def screen():
    # 33R launch and 100R receiver series, R610 parallel typical ISETD pull.
    # Driver levels are trial inputs, measured at the PA8 end of R8223.
    load = 1/(1/10_000 + 1/100_000)
    k = load/(load + 33 + 100)
    assert 3.0*k > 2.0 and .4*k < 1.0
    yield 'high', 3*k, 3.3*k, 'V', 'PA8 at 3.0–3.3 V, no ground error or cable loss'
    yield 'low', 0, .4*k, 'V', 'PA8 at 0–0.4 V under same assumptions'
    load_current = 3.3/10_000 + 3.3/(load+33+100)
    yield 'source', 0, load_current*1e3, 'mA', 'High-state DC including 10 kΩ at PA8, neglect monitor loading'
    # TI specifies GISETD at 100% duty at 10 kHz, see README.
    yield 'duty_step', GAIN/COUNTS*1000, GAIN/COUNTS*1000, 'mA', '160 MHz / 100 kHz, ideal one-tick resolution'
    yield 'duty_distortion', -GAIN*FREQ*10e-9, GAIN*FREQ*10e-9, 'A', '±10 ns duty distortion example'
    assert 1e3 <= FREQ <= 1e6 and GAIN == 25
    tmin, tmax = .95*TAU, 1.05*TAU
    fmin, fmax = 1/(2*pi*tmax), 1/(2*pi*tmin)
    assert fmax <= .01*FREQ
    yield 'decoder_pole', fmin, fmax, 'Hz', 'C601 ±5%, no resistance spread or probe'
    yield 'four_tau', 4e6*tmin, 4e6*tmax, 'us', 'TI Eq 1 nominal decoder R, residual exp(-4), excludes loop'
    atten = [20*log10(hypot(1,FREQ/f)) for f in (fmax,fmin)]
    assert min(atten) > 40
    yield 'first_harmonic', *atten, 'dB', 'Attenuation at 100 kHz, same filter assumptions'
    # Check the maximum against all timer counts. The 220 pF analog bypass
    # previously installed would fail TI's 40 dB criterion at the same carrier.
    assert max(range(COUNTS+1),key=lambda n:p2p(n/COUNTS,TAU)) == COUNTS//2
    assert 1/(2*pi*R_DECODER*220e-12) > .01*FREQ
    yield 'ISETA_pp', 1e3*p2p(.5,tmax), 1e3*p2p(.5,tmin), 'mV', 'Worst duty 50%, not winding ripple'
    yield 'ISETA_after_idle', *(3.125*exp(-.001/t) for t in (tmin,tmax)), 'V', 'After 1 ms low from 100% under decoder model'
    # Legacy current scaling would command more than twice the intended mean.
    old_request = 11.452
    old_count = int(old_request/11.6797*COUNTS)
    new_count = int(old_request/GAIN*COUNTS)
    assert GAIN*old_count/COUNTS > 2*old_request
    assert GAIN*new_count/COUNTS <= old_request < GAIN*(new_count+1)/COUNTS
    yield 'same_request', GAIN*new_count/COUNTS, GAIN*old_count/COUNTS, 'A', f'11.452 A example. New CCR {new_count} versus stale CCR {old_count}'
    for dt in (10,100,500):
        yield f'high_{dt}us', *(GAIN-(GAIN-10)*exp(-dt*1e-6/t) for t in (tmax,tmin)), 'A', 'High stuck after 10 A average. Decoder equivalent, no shutdown or plant'
    yield 'held_high_nominal', GAIN, GAIN, 'A', 'At 100% duty. EN low inhibits gates even with a stored command'
    yield 'gain_sensitivity', 2*3.063*.0197/.0051375, 2*3.188*.0203/.0048625, 'A', 'Full-scale arithmetic using noncoincident GISETD, GISETA and shunt corners'


if __name__ == '__main__':
    for label, lo, hi, unit, assumption in screen():
        print(f'{label:24} {lo:10.6f} .. {hi:10.6f} {unit:5} {assumption}')
