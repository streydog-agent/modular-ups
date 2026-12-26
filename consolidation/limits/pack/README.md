# Control C programmable battery pickup

**Offline study only. Every result holds HARD_OK low and authorizes 0 W.** There is no timer, MCU, write path, or contact control. The words below are conditional design examples. A comparator on a filtered current cannot by itself enforce a hard instantaneous ceiling. The separate U8211B limit and all hardware, input, temperature and output constraints must still apply.

R8400 must see **all** battery draw before any auxiliary, standby or converter tap. Its 2 mΩ Kelvin output and U8401 INA241A3 gain of 50 produce nominally 100 mV/A relative to PGND. R8404/C8404 filter POST_AVG. U531 trips the hardware latch when POST_AVG exceeds PACK_SET. TP8403 drives U8402 S, with 10 kΩ pull-down. High selects BR_REF at B2, low selects PGND at B1. R541/C537 average the result. The nominal scale is 25 A times duty. This scale does not qualify a 25 A load. The pack circuit is unidirectional and cannot prove absence of reverse current.

## Selection and dispatch

[Examples.csv](Examples.csv) uses the synthetic [current receipts](../../../engineering/controls/Current.csv). Select the lower of the characterized battery and system ceilings. USER_LIMIT additionally takes the lesser of that ceiling and the user's mA value. A zero user request disables. USE_QUALIFIED explicitly means no additional user ceiling. The existing hardware upper limit belongs in the qualified system bound. This model does not recalculate it.

| Synthetic receipt | Total cap | Highest steady word | Ramp study word | Earliest to latest pickup at study word | Boost estimate |
|---|---:|---:|---:|---:|---:|
| pack_program | 7 A | 258 | 247 | 5.663–6.711 A | 4.762 A |
| battery | 6 A | 219 | 208 | 4.715–5.708 A | 3.814 A |
| system | 10 A | 375 | 364 | 8.511–9.717 A | 7.610 A |

Use a hypothetical 1,000-count period at 100 kHz. For 7 A the ideal 280-count word can trip as late as 7.560 A. Word 258 bounds steady pickup at 6.994 A. Word 259 reaches 7.020 A. With the dynamic allowances below, 247 bounds arrest at 6.981 A while 248 reaches 7.007 A. The recommended **study** command is the lesser of the host command bound and early pickup less auxiliary upper current and tracking allowance, rounded strictly below the earliest whole-mA pickup. For the 7 A example this subtracts 800 mA, 100 mA and one mA of integer resolution from 5,663 mA. Each allowance is deducted once per bound. Command gain calibration and converter tracking still need proof. A resistor clamp that permits higher current must be supplemented by independent limiting for the actual pack.

## Error budget and dynamics

[model.py](model.py) enumerates candidate integer words, rounds current limits outward and rejects unusable thresholds. The following values are qualification assumptions where manufacturer coverage is incomplete.

| Quantity | Study bound and evidence needed |
|---|---|
| Front end | ±2.25% gain and ±3.5 mV output offset including shunt temperature, aging, wiring and common mode. A 0.5% shunt with 250 ppm/K over 60 K uses 2.0 percentage points. Confirm actual installed self-heating. Reject ideal DC exceeding the shunt's 1 W screen. Require hot derating and actual RMS separately. |
| U531 | ±7 mV aggregate comparator error including offset, hysteresis, common-mode and noise. Add ±5 mV POST_AVG ripple after filtering. Verify this at the pin including ground movement and load pulsation. |
| Passives and reference | Both 10 kΩ ±1%, both 100 nF effective 80–120 nF. BR_REF 2.5 V ±0.1% including switched load. Allow ±0.5 mV total leakage/bias error and ±0.25 mV settling residual. Verify V5, V3V3, reference stability and backfeed when one rail fails. |
| Switch and timer | Frequency 99–101 kHz, effective pulse width ±2 counts including jitter, dead time and asymmetry. Use 0–25 Ω switch resistance per state. Allocate ±6 pC per edge reaching C537. The typical 3 pC test at different loading is **not** a guaranteed maximum. Verify both charge polarities and duty distortion. |

For a fixed high and low state the normalized high endpoint is `(1−exp(−p x))/(1−exp(−x))`. Here x is the sum of the two interval-to-time-constant ratios and p is the high-state fraction of x. The low endpoint is one minus the same function at 1−p. Bound p using the common resistor and opposite switch-resistance extremes. Use maximum x for ripple. Two charge impulses per cycle contribute at most `2 Q (1/Cmin + fmax Rmax_total)` under the charge allocation, or 12.422 mV. The result bounds the full ripple envelope, not just its average. Use the low setpoint and largest sensor gain for nuisance pickup, the high setpoint and smallest gain for latest pickup. Exclude thresholds too close to the amplifier's 50 mV gain-test floor.

The ramp study assumes settled initial conditions and positive total mean slew **≤50 A/s**. It adds the longest post-filter lag of 1.212 ms, 20 mV overdrive at minimum gain and another 100 µs to arrest further rise, totaling 270.2 mA. The 100 µs must cover the complete remaining path including amplifier dynamics, comparator, latch, gate inhibit and residual current. No release evidence establishes it. [Steps.csv](Steps.csv) gives a separate RC sensitivity. A step from 5.662 to 10 A exceeds 7 A immediately and could take 514 µs to arrest under the assumed latency. A stale high PWM approaches 2.5 V and can defeat this user limit. An open or low PWM decays slowly and does not prove a trip at zero draw.

## Conditions for any future implementation

1. Keep independent HARD_OK low and isolate the battery for invalid or expired data, wrong pack, cap disagreement, rail failure, pulse disagreement, missing readback or unqualified dynamics. The host CSV has no physical freshness proof. Its regression explicitly substitutes synthetic proof. The model defaults to missing proof.
2. Before any cold enable, independently verify actual PWM frequency, width, edge continuity and PACK_SET voltage against the selected pack and signed limits. Allow at least 12 ms after stable rails, reference and waveform for settling. A full-scale 2.51 V error decays below 0.13 mV at 1.215 ms maximum time constant. Do not change duty under load. On staleness or a lower requested cap withdraw permission immediately. Require fresh proof and a deliberate reset under isolation.
3. Calibrate actual shunt and INA gain, offset, ripple and comparator pickup at temperature. Sweep the loaded reference, PWM states, duty error, filter tolerances and both pickup directions. Inject open Kelvin, shorted shunt, stuck PWM, failed rail and auxiliary load steps. Require a separate disconnect for loads remaining after PWM disable. Prove a bounded current rise or add a faster independent per-pack limiter.

Run `python3 -B model.py` and `python3 -B test_model.py -v` here with the standard library. The tests check host policies, invalid inputs, all integer word ordering, highest admissible words and direct RC endpoint calculations. References include TI [INA241A](https://www.ti.com/lit/ds/symlink/ina241a.pdf), [TLV3201](https://www.ti.com/lit/ds/symlink/tlv3201.pdf), [SN74LVC1G3157](https://www.ti.com/lit/ds/symlink/sn74lvc1g3157.pdf), [REF5025E](https://www.ti.com/lit/ds/symlink/ref50.pdf) and Vishay [WSK2512](https://www.vishay.com/docs/30108/wsk2512.pdf).
