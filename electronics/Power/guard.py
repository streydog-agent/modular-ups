"""Conditional native OVPA and shared-bias checks for #46 / #98. No release limits."""
from math import log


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
    yield 'MR_open', 0, 5.25*10.1/(70+10.1), 'V', 'R5812 +1%, MR 70k typical, before leakage. No cable-break qualification'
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
