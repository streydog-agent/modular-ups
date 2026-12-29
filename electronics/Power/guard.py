"""Conditional native OVPA and shared-bias checks for #46 / #98. No release limits."""
from math import exp, log


def gate_bias():
    """DC screens, kΩ and mA. Component and pin assertions in check.py and inspection.py."""
    # SCLS380L §5.5, SBVS050N §6.5 and SBVS372C §§6.5, 8.3. Retain the
    # original 1k / 10k case with the changed drive level to expose loss of margin.
    old = .44 * 10.1 / (.99 + 10.1)
    assert old > .4
    yield 'EN_old_low', 0, old, 'V', 'Rejected 1k / 10k with U1850 VOL 0.44 V, 1% arms before leakage'
    up, down = 4.7*.99, 4.7*1.01
    source = .0056  # Stress assumption only. U8201 lists 10 nA typical at EN = 18 V.
    off = source*down
    low = (.44 + source*up)*down/(up+down)
    high = (3.8-source*down)*up/(up+down)
    load = 5.25*(1/9.9 + 1/(2*up)) + source
    assert off < low < .4 < .9 < high and load < 8 and 3.8 > .7*5.25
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
    # TPS7A2501 SBVS372C §6.5. PG valid only above input UVLO. Assume
    # 10 µA FPGA + 1 µA cable leakage, no keeper and 0.3 µA PG leakage.
    hi = (3.0-.0113*10.1)*46.53/(10.1+46.53)
    disconnected = .011*47.47
    sink = 3.6/9.9+.011
    assert hi > 2 and disconnected < .85 and sink < .5 and .4 < .85
    yield 'BIAS_OK_high', hi, 3.6, 'V', '3.0–3.6 V source, 11.3 µA sink trial, no wire drop or return shift'
    yield 'BIAS_OK_open', 0, disconnected, 'V', 'J670 open, 47k +1%, 11 µA sourcing trial, no FPGA pull or keeper'
    yield 'BIAS_OK_sink', 0, sink, 'mA', '3.6 V / 9.9k plus 11 µA. PG VOL 0.4 V at 500 µA in valid low state'
    assert .309*46.53 > 2
    yield 'BIAS_OK_open_at_2V', 2/47.47, 2/46.53, 'mA', 'Current to reach FPGA VIH through R8207 alone. Active pullup can exceed this'
    yield from linear_bias()


def linear_bias():
    # SBVS372C §§6.3–6.5, 9.1 and 9.3. Units V, kΩ, mA, nC and µF.
    nom = 1.24*(1+18/2.55)
    def corner(s):
        # ±0.1% initial plus opposite 25 ppm/K x 100 K drift per arm.
        a,b = 18*(1+s*.0035), 2.55*(1-s*.0035)
        return ((1.24+s*.012)*(1+a/b)*(1+s*.001)*(1+s*.005) + s*.0001*a)
    lo,hi = corner(-1),corner(1)
    assert 9 < lo < nom < hi < 12
    yield 'V10_regulated', lo, hi, 'V', 'Ref over temperature, line, load, resistor and ±100 nA FB trials. Requires BG_IN >= nominal + 0.5 V and 1–300 mA'
    vcca = lo - .010*24.9*1.01
    assert vcca > 9
    yield 'VCCA_DC', vcca, hi, 'V', '0–10 mA through R510 +1%, no wire drop, ripple or AGND shift'
    yield 'V12_drop_budget', 10.84-nom-.5, 12-nom-.5, 'V', 'Available for D8201, distribution and negative ripple at 10.84 and 12 V, preserving TI regulation conditions'
    for drop in (.25,.45):
        bg = 10.84-drop
        # These are sensitivity comparisons, not a transfer model in dropout.
        yield 'BG_in_margin_'+str(drop), bg-nom-.5, bg-hi-.180, 'V', '10.84 V minus assumed drop. Margins vs nominal+0.5 V and high corner+180 mV (150 mA test)'
    yield 'PG_rise_typ', .93*nom, .93*nom, 'V', 'No specified minimum rising threshold. 96.5% maximum with 10k pull and valid VIN'
    yield 'PG_fall_trial', .84*nom, .90*nom, 'V', '84% minimum to 90% typical at nominal. No specified maximum'
    yield 'U501_UVLO_fall', 7.6, 8.3, 'V', 'SNVSAQ6D §7.5. Both limits below the recommended 9 V minimum'
    yield 'U501_UVLO_rise', 8.1, 8.9, 'V', 'VCC rising. Check VCCA lag separately'
    # SNVSAQ6D Eq 60. Four gates, 100 kHz per phase. Infineon rev 2.5 table 6.
    drive = [4*q*100e-3 for q in (70,87)]
    yield 'Gate_charge', *drive, 'mA', '4 × 100 kHz × 70 or 87 nC at 50 V, 50 A, 0–10 V'
    resistive = hi*(1/(18+2.55)/.9965 + 1/(2.2*.99) + 2/9.9)
    dc = [i + 2*5 + resistive for i in drive]
    assert dc[1] < 99 < 300
    yield 'Bias_DC', *dc, 'mA', 'Gate charge, 5 mA logic per phase, divider, R7806 and one active gate pull per leg'
    yield 'Gate_edge', .087/2.2, 2*.087/1, 'V', '1–2 gate charges on 2.2 to 1 µF local effective. Excludes ESR, ESL and driver dynamics'
    yield 'Boot_edge', .087/.47, .087/.235, 'V', 'Single 87 nC step, C512 or C612 nominal to half, excludes rectifier, gate pull and switching loss'
    start = nom*(7.1+2.2+2*.47)
    yield 'Bias_ramp', start/10, start, 'mA', '1–10 ms nominal linear charge of VCC, VCCA and both boot caps. Separate from 99 mA DC trial'
    yield 'Bias_ramp_min', start/300, start/(300-99), 'ms', 'Charge / (300 mA less 0 or 99 mA) at nameplate. No inrush guarantee'
    # Compare accelerated loss of isolated input against the divider alone.
    # VOUT = 9.993 exp(-t/RC), C = 7.1 + 2.2. BG_IN initially 12 V and half C91706.
    t = 20  # ms
    retained = nom*exp(-t/((18+2.55)*1.0035*9.3))
    leakage = (12-retained+.3)*11/t
    assert .09 < leakage < 30
    yield 'BG_in_loss', leakage, leakage, 'mA', 'Total input drain to reach OUT minus 0.3 V at 20 ms. EN low, 11 µF from 12 V, 9.3 µF discharging through divider only'
    for ma in (99,300):
        rise = [((v-lo)*ma + v*1)/1000 for v in (12,12.51)]
        yield 'LDO_loss_'+str(ma), *rise, 'W', '12–12.51 V samples, no credit for D8201 drop, 1 mA ground assumption'
        yield 'LDO_rise_'+str(ma), *(p*73.3 for p in rise), 'K', 'TI 73.3 K/W reference only. Verify copper, nearby heat sources and transient junction'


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
    yield 'block_bias', *(v*v/2.178 for v in (10.,12.)), 'mW', 'R7806 at −1% and 10 V or 12 V, neglect Q7803 voltage'
    yield 'bank_energy', *(.5*(820+112+6*2.2+.01)*1e-6*v*v for v in (48.,1.185*typ)), 'J', 'Nameplates at 48 V and nominal OVPA, linked C502'


if __name__ == '__main__':
    for label, lo, hi, units, subject in screen():
        print(f'{label:18s} {lo:10.6f} .. {hi:10.6f} {units:5s} {subject}')
