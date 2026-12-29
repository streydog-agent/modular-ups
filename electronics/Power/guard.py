"""Conditional native OVPA and shared-bias checks for #46 / #98. No release limits."""
from math import log


def gate_bias():
    """DC screens, kΩ and mA. Component and pin assertions in check.py and inspection.py."""
    # SCLS380L §5.5, SBVS050N §6.5 and SLVSH28A §§6.5, 7.3.4. Retain the
    # original 1k / 10k case with the changed drive level to expose loss of margin.
    old = .44 * 10.1 / (.99 + 10.1)
    assert old > .4
    yield 'EN_old_low', 0, old, 'V', 'Rejected 1k / 10k with U1850 VOL 0.44 V, 1% arms before leakage'
    up, down = 4.7*.99, 4.7*1.01
    source = .0056  # Specified at 1.3 V only. Apply even when low for sensitivity.
    off = source*down
    low = (.44 + source*up)*down/(up+down)
    high = 3.8*up/(up+down)
    load = 5.25*(1/9.9 + 1/(2*up))
    assert off < low < .4 < 1.26 < high and load < 8 and 3.8 > .7*5.25
    yield 'EN_omitted', 0, off, 'V', 'R91701 absent, R91702 +1%, 5.6 µA source sensitivity'
    yield 'EN_low', 0, low, 'V', 'Hypothetical fitted divider, VOL 0.44 V, 5.6 µA source sensitivity'
    yield 'EN_high', high, (5.25+source*up)*down/(up+down), 'V', 'Hypothetical divider, MR_OK 3.8–5.25 V, opposing 1% arms'
    yield 'MR_load', 0, load, 'mA', 'R5812 and hypothetical EN divider, 5.25 V trial'
    # With J583 broken, the upstream source at MR is the internal pullup.
    req = 70*10.1/(70+10.1)
    broken = (5.25*req/70 + source*(req+up))*down/(req+up+down)
    assert broken < .4
    yield 'EN_wire_open', 0, broken, 'V', 'J583 open, 70k minimum MR pull, hypothetical divider, 5.6 µA source sensitivity'
    # U1850 output disabled with 5 V alive but 3.3 V lost. R5812 remains local
    # in both cases. DNP gives the greatest MR voltage, fitted gives higher EN.
    mr_z = (5.25/70 + .0025)*req
    en_z = (mr_z + source*(req+up))*down/(req+up+down)
    assert mr_z < .3*4.5 and en_z < .4
    yield 'MR_high_Z', 0, mr_z, 'V', 'U1850 disabled, +2.5 µA IOZ, R91701 absent, 5.25 V and 70k pull'
    yield 'EN_high_Z', 0, en_z, 'V', 'Same disabled output with hypothetical divider and 5.6 µA source sensitivity'
    # SBVS187G §6.5, SCLS790C and FPGA-DS-02056-4.7 tables 3.7 and 3.14.
    # Require inactive FPGA pulls. Only the FPGA senses BIAS_OK. Retain 1 µA leakage reserve.
    i = .0116  # 10 µA FPGA, 1 µA reserve, 2 x 300 nA open-drain leakage trial
    hi = (3.0-i*2.222)*9.9/(2.222+9.9)
    disconnected = .011*10.1
    assert hi > 2 and disconnected < .85 and 3.6/(2.2*.99)+.011 < 3
    yield 'BIAS_OK_high', hi, 3.6, 'V', '3.0–3.6 V source, 11.6 µA sink trial, no wire drop or return shift'
    yield 'BIAS_OK_open', 0, disconnected, 'V', 'J670 open, 10k +1%, 11 µA sourcing trial, no FPGA pull or keeper'
    # An unintended internal pullup defeats the open-wire default.
    assert .309*9.9 > .7*3.6
    yield 'BIAS_OK_open_at_2V', 2/10.1, 2/9.9, 'mA', 'Current to reach FPGA VIH through R8207 alone. Active pullup can exceed this'


def screen():
    # TI SNVSAQ6D §§7.5, 8.3.10 and 8.3.17. Units kΩ, pF, µs.
    # No limits published for the internal pullup, VINX loss or hysteresis.
    arms = (68.1 * .999, 68.1 * 1.001)
    ratios = [1 + 3000 / r for r in reversed(arms)]
    typ = 1 + 3000 / 68.1
    pickup = (1.15 * ratios[0], 1.22 * ratios[1])
    assert 51.75 < pickup[0] < 51.77 and 55.01 < pickup[1] < 55.03
    yield 'OVPA_pickup', *pickup, 'V', '1.15–1.22 V pin, R519 ±0.1%, 3 MΩ typical, VINX = VIN'
    yield 'OVPA_release', 1.05 * ratios[0], 1.12 * ratios[1], 'V', 'Same corners with typical 100 mV hysteresis'
    rc = [r * 3000 / (r + 3000) * .022 * tol for r, tol in zip(arms, (.95, 1.05))]
    yield 'OVPA_RC', *rc, 'us', 'C525 ±5%, no parasitics, excludes typical 5 µs glitch filter'
    # Constant net discharge down through the hysteresis window. No residual
    # injection, phase current, ESR jump or sudden reconnection in this trial.
    for name, cap in [('intact', 626.32), ('C502_open', 68.72)]:
        charge = cap * .1 * typ  # µC
        yield 'decay_' + name, charge / 100, charge / 1, 'ms', 'Legacy reduced-cap trial, 100 to 1 mA, typical hysteresis'
    # C514 initial tolerance, ISS and SS thresholds typical only.
    ss = 22 * (1 - .23) / .025
    yield 'SS_to_PWM', .9 * ss, 1.1 * ss, 'us', '0.23 to 1 V with 25 µA, 22 nF ±10%, after release'
    # TPS3808G50 SBVS050N §§6.5–6.6, 7.3.4. Retain the historical single-cap discharge as a counterexample.
    sense = (4.65 * .98, 4.65 * 1.02)
    yield 'SENSE_fall', *sense, 'V', 'TPS3808G50 full-temperature threshold'
    yield '5V_fall', *(100 * log(5/v) for v in reversed(sense)), 'us', 'Historical R7810 and C7807 only. C1 has other loads and caps'
    yield 'C1_5V_fall', *(1500 * log(5/v) for v in reversed(sense)), 'us', 'R7810 and 1.5 uF nominal direct. No load, tolerance, peer rail or backfeed'
    yield 'MR_open', 0, 5.25*10.1/(70+10.1), 'V', 'R5812 +1%, MR 70k minimum, R91701 absent. No cable-break qualification'
    yield from gate_bias()
    yield 'RESET_release', 12, 28, 'ms', 'CT open, after SENSE and MR recover'
    assert 11 * .99 > 10  # Minimum pullup in §7.3.4
    permit = [v * d / (u+d) - i * u*d / (u+d) for v,u,d,i in
              [(sense[0], 11.11, 99, .0004), (5.25, 10.89, 101, 0)]]
    yield 'PERMIT_gate', *permit, 'V', 'Before falling trip to 5.25 V trial, 1% arms, 0.4 to 0 µA sink'
    yield 'reset_sink', 0, 5.25/10.89, 'mA', 'Pullup contribution only, 5.25 V trial, RESET at ground'
    yield 'enable', *(v/1.12 for v in (3.,3.3)), 'V', 'At U501 for given J573 levels, two 100k sinks and R607'
    yield 'block_bias', *(v*v/2.2 for v in (10.62,11.025)), 'mW', 'R7806 enabled, neglect Q7803 voltage'
    yield 'bank_energy', *(.5*(820+112+6*2.2+.01)*1e-6*v*v for v in (48.,1.185*typ)), 'J', 'Nameplates at 48 V and nominal OVPA, linked C502'


if __name__ == '__main__':
    for label, lo, hi, units, subject in screen():
        print(f'{label:18s} {lo:10.6f} .. {hi:10.6f} {units:5s} {subject}')
