"""Current-command plant on U501, TI SNVSAQ6D §§7.5, 8.3.5.3 and 9.2.1.2.5.

Analytical screens only. The output is a requested mean for BOTH windings,
never a measurement, permission, usable current, trip limit or gate timing.
"""
from math import exp, log, log10, pi, hypot

FREQ = 20_000
COUNTS = 8000  # TIM1 at 160 MHz, ARR 7999. Phase clock remains 100 kHz.
R_PHASE = .001
CAP = 9.1e-9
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
    # Driver levels are trial inputs, measured at the gated end of R8223.
    load = 1/(1/10_000 + 1/100_000)
    k = load/(load + 33 + 100)
    assert 3.0*k > 2.0 and .4*k < 1.0
    yield 'high', 3*k, 3.3*k, 'V', 'Gate at 3.0–3.3 V, no ground error or cable loss'
    yield 'low', 0, .4*k, 'V', 'Gate at 0–0.4 V under same assumptions'
    load_current = 3.3/10_000 + 3.3/(load+33+100)
    yield 'source', 0, load_current*1e3, 'mA', 'Total gate plus PA8 10k DC. Neglect monitor loading'
    # TI specifies GISETD at 100% duty at 10 kHz, see README.
    yield 'duty_step', GAIN/COUNTS*1000, GAIN/COUNTS*1000, 'mA', '160 MHz / 20 kHz, ideal one-tick resolution'
    yield 'duty_distortion', -GAIN*FREQ*10e-9, GAIN*FREQ*10e-9, 'A', '±10 ns duty distortion example'
    assert 1e3 <= FREQ <= 1e6 and GAIN == 125
    tmin, tmax = .95*TAU, 1.05*TAU
    fmin, fmax = 1/(2*pi*tmax), 1/(2*pi*tmin)
    assert fmax <= .01*FREQ
    yield 'decoder_pole', fmin, fmax, 'Hz', 'C601 ±5%, no resistance spread or probe'
    yield 'four_tau', 4e6*tmin, 4e6*tmax, 'us', 'TI Eq 1 nominal decoder R, residual exp(-4), excludes loop'
    atten = [20*log10(hypot(1,FREQ/f)) for f in (fmax,fmin)]
    assert min(atten) > 40
    yield 'first_harmonic', *atten, 'dB', 'Attenuation at 20 kHz, same filter assumptions'
    # Check the maximum against all timer counts. The 220 pF analog bypass
    # previously installed would fail TI's 40 dB criterion at the same carrier.
    assert max(range(COUNTS+1),key=lambda n:p2p(n/COUNTS,TAU)) == COUNTS//2
    assert 1/(2*pi*R_DECODER*220e-12) > .01*FREQ
    yield 'ISETA_pp', 1e3*p2p(.5,tmax), 1e3*p2p(.5,tmin), 'mV', 'Worst duty 50%, not winding ripple'
    yield 'ISETA_after_idle', *(3.125*exp(-.001/t) for t in (tmin,tmax)), 'V', 'After 1 ms low from 100% under decoder model'
    # Retain the 1568-count hazard. Both 11.452 A examples exceed the C1 ceiling.
    old_request = 11.452
    old_count = int(old_request/11.6797*1600)
    new_count = int(old_request/GAIN*COUNTS)
    assert GAIN*old_count/COUNTS > 2*old_request
    assert GAIN*new_count/COUNTS <= old_request < GAIN*(new_count+1)/COUNTS
    yield 'same_request', GAIN*new_count/COUNTS, GAIN*old_count/COUNTS, 'A', f'11.452 A example. New CCR {new_count} versus stale CCR {old_count}'
    assert old_count == 1568 and new_count == 732 and new_count > 540
    assert old_count*25/1600 == old_count*GAIN/COUNTS
    yield 'stale_1568', GAIN*1568/COUNTS, GAIN*1568/1600, 'A', 'Same count on new period vs stale complete waveform. Reject both'
    # C5 entrance contract. A static count does not establish period or pin duty.
    def admitted(period, count, high_before_arm=False):
        return period == COUNTS and 0 <= count <= 540 and not high_before_arm
    for period in (1600,8000):
        assert not admitted(period,1568)
    assert admitted(8000,540) and not admitted(8000,541)
    assert not admitted(8000,0,True) and not admitted(8000,540,True)
    # Short at the receiver downstream of both MCU and gate. Even the earliest
    # release delay cannot deplete C601 while pin 42 remains driven high.
    for ms in (12,28):
        stored = [GAIN*(1-exp(-.001*ms/t)) for t in (tmax,tmin)]
        assert min(stored)>124.99
        yield f"high_rearm_{ms}ms", *stored, "A", "Initial zero, pin 42 held high. Decoder only, EN low, injection survives a false rearm"
    maximum = GAIN*540/COUNTS
    crossing = [-1e6*t*log(1-maximum/GAIN) for t in (tmin,tmax)]
    assert min(crossing)>50 and max(crossing)<70
    yield "high_crossing", *crossing, "us", "Decoder equivalent reaches ceiling from zero at stuck high. No plant or detector credit"
    stale_decay = [1e3*t*log(GAIN/maximum) for t in (tmin,tmax)]
    yield "old_decay", *stale_decay, "ms", "After held high removed, time to ceiling only. Insufficient for zero proof"
    yield 'ceiling', GAIN*540/COUNTS, GAIN*540/COUNTS, 'A', 'High-profile study only. No operation below measured minimum pulse or without proof'
    yield 'equal_leg', 0, 1000*R_PHASE*GAIN*540/COUNTS/2, 'mV', 'Entire equal-leg sweep below TI 10 mV DC transfer test'
    for dt in (10,100,500):
        yield f'high_{dt}us', *(GAIN-(GAIN-10)*exp(-dt*1e-6/t) for t in (tmax,tmin)), 'A', 'High stuck after 10 A average. Decoder equivalent, no shutdown or plant'
    yield 'held_high_nominal', GAIN, GAIN, 'A', 'At 100% duty. EN low inhibits gates even with a stored command'
    yield 'gain_sensitivity', 2*3.063*.0197/.0010275, 2*3.188*.0203/.0009725, 'A', 'Full-scale arithmetic using noncoincident GISETD, GISETA and shunt corners'


if __name__ == '__main__':
    for label, lo, hi, unit, assumption in screen():
        print(f'{label:24} {lo:10.6f} .. {hi:10.6f} {unit:5} {assumption}')
