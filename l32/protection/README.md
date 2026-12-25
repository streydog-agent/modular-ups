# M12 • branch limits and independent shutdown

**Engineering hold.** Design the source path for 6 A continuous RMS including ripple, 8 A repetitive peak and 240 W continuous mean export. All three must hold simultaneously. At 46 V that limits average exported current to 5.217 A before guard bands. A sustained 6 A DC would require 276 W. Fault interruption is a separate requirement. No curve below permits powered operation or hot removal.

## Hardware

[guard.py](guard.py) defines the M12 KiCad page. [Sources](Sources.csv) lists the manufacturer's data reviewed. The source after D504 crosses the four-terminal 2 mΩ R502 and K501 before F501, J104 and the protected tee at F1101. Measure OUT_K immediately after R502. The new hardware works independently of firmware, CAN and the clock sequencer.

* U505 provides 0.25 V + 0.2 V/A. R530 and R531 total 1 Ω. Trim C530 so the differential RC equals the measured shunt L/R including pads and Kelvin traces. At 2 nH this gives 1 µF. The family range 0.5–5 nH corresponds to 0.25–2.5 µF. Determine error over bias and temperature. R550 limits rail injection into U530 and U539. Qualify rail-off backfeed, latch initialization and sequencing.
* U530 and U539 trip on positive peak or reverse current. U531 independently watches filtered current plus voltage to bound mean power. U535 and U536 monitor true RMS including DC. They share the shunt, analog front end and reference. A failed common sensor remains a hazard. Require monitored rails, reference supervision and pre-arm injection through every channel plus separate inductor, voltage, thermal and short protection. A shared sensor gives no independent single-fault coverage.
* The hard OR bypasses the storage latch. U534 presets asynchronously on any branch fault or missing POWER_OK. M13 qualifies the reset request into BR_CLEAR in the integrated capture. Reset requires a fresh edge while proved safe. U612 and U617 still need independent rail-loss enforcement. Verify reset timing, fault pulse capture, direct inhibit and default-off behavior with both rails missing.

## Pickup calculations

[Limits](Limits.csv) enumerates sign corners. Require the full gain chain to stay within ±2.25% including the 0.5% shunt, ±250 ppm/K at most 60 K from 25°C, INA241A4 gain, drift, loading and age. Budget 3.5 mV additional current-channel output error for offset, drift, input-filter mismatch and common mode. Require ±0.05% effective resistor ratios and ±0.1% reference including environment, and ±7 mV total comparator error including offset, hysteresis and noise. These are test requirements. The datasheets alone do not guarantee the combined values.

| Function | Static crossing range | Qualification needed |
|---|---:|---|
| Positive peak | 6.867–7.309 A | Total dynamic overshoot under 8 A |
| Reverse | −0.823 to −0.681 A | Check leakage and pickup after loss of bias |
| RMS | 4.649–5.966 A | Measure complete transfer including missed harmonics |
| Mean power | 220.33–238.47 W | Reserve 1.25 W for ripple covariance over the filter window |

For M12 let k = 10 kΩ / 480 kΩ and T = 2.5 / 1.156. U531 trips when the low-pass of (0.25 + 0.2 I + k V)/(1+k) exceeds T. Time constant is 0.980 ms. At each tolerance corner the permitted product of filtered means is a concave quadratic in V. Evaluate its vertex and endpoints across 46–50.5 V at OUT_K. Mean instantaneous power additionally includes voltage/current covariance. The 1.25 W allocation must cover this across switching, line ripple and bias trajectories. Validate energy above the ceiling during filter and cutoff delay separately. The 216 W dispatch cap provides static margin. It does not guarantee freedom from RMS trips for all battery profiles.

U535 divides the differential signal by four and drives a 1 µF averaging capacitor. The 10–16 kΩ output impedance gives a 10–16 ms RC scale. Verify actual settling and pulse heating. Require ±5.5% additional scale error and ±5 mV additional offset, including sensor bandwidth and RMS conversion. LTC1968 is specified only to 85°C ambient. Its 1% bandwidth figure of 500 kHz cannot prove coverage of arbitrary high harmonics. The 6 A figure is withstand capability. Normal currents must remain below the earliest pickup with margin.

[Speed](Speed.csv) adds 20 mV of comparator overdrive then computes the permitted positive ramp before 8 A. At 2 µs total effective latency the limit is 0.294 A/µs. Faster ramps can fail. The INA241A4 1.1 MHz bandwidth and 1 µs settling figures are typical. The TLV3201 delay depends on overdrive and supply. No 8 A hard clamp during faults is claimed.

## Load, clock and battery loss

[Waves](Waves.csv) covers 3, 5 and 14 stations, all 22 single omissions and three intact chains. A lost source delivers zero. The through path and physical phase slots remain. All other currents are frozen at their starting values. The 200, 450 and 1,500 W AC cases apply at 48 V and 88% net efficiency in the rated rows. Stress rows place all branches at independent ceilings, including 0.10 A tracking allowance, at 46 V and trial 94% efficiency. Some rows deliberately exceed aggregate operating limits. They are static stress snapshots. Use no reallocation credit.

The harmonic ladder uses 54.4 µH, two 470 µF bulks, 4.7 µF effective bypass, 100 ns smoothed edges, 20 nH and 0.35 mΩ per segment and the L3.1 bank model. Bulk impedance limits are used as ESR sensitivities. The locked sequence rounds the low-side slot to 1/1000 period with stride five for 14 and one otherwise. Free peaks and RMS bounds sum the individual extrema or AC norms, with DC added separately. A 1.1 MHz pole follows the shunt and correction network. Different phase vectors can produce different extrema. Never use rows with OR_positive false to infer currents through D504.

| Case | Locked A peak / RMS | Arbitrary phase A peak / RMS bound |
|---|---:|---:|
| 90 kHz, 33 mΩ per can, 70 mΩ branch | 5.43 / 4.47 | 5.82 / 4.55 |
| 75 kHz, same network | 5.50 / 4.48 | 5.86 / 4.57 |
| 67.5 kHz, 33 mΩ, 180 mΩ branch | 4.95 / 4.43 | 5.18 / 4.46 |
| 90 kHz, 95 mΩ, 100 mΩ branch | 6.39 / 4.63 | 7.00 / 4.93 on 12 usable envelopes only |

The 95 mΩ case loses forward conduction in 13 free envelopes. It can cause a nuisance trip. The 33 mΩ case with untrimmed 5 nH can indicate 4.740 A RMS against the earliest 4.649 A threshold. **Require measured shunt compensation.** The 75 and 67.5 kHz cases model possible reduced switching frequency during clock disturbances. They omit actual PLL dynamics, malformed pulses, switch faults and switching sequences at shutdown.

[Bench](Bench.csv) tests a separate 31.5 V single-source hardware envelope with requested 208/216/240 W at OUT_K before covariance. At 46 V and 90 kHz the 216 W row reaches 4.692 A RMS, risking a nuisance trip. Use a lower per-profile bound, for example 208 W in this sensitivity, or tighten and qualify sensing. The 240 W row intentionally tests the hardware and should trip the power guard.

## Fault separation and timing

Use [the integrated checks](../checks/README.md) for the new 47.90 V target and 103 W head allowance. The historical comparison below retains the old reference, old load and smaller residual estimate for traceability.

[Shutdown](Shutdown.csv) reuses the L3.1 48-angle × five time-offset study, frozen as [input](Input_FineShutdown.csv). With all drive gone and demand retained, the first 46 V crossing is 2.02 ms in B at 47.52 V. With all demand gone and surviving drive retained, B reaches 48.9 V in 0.851 ms at 48 V. B and C can already exceed brake pickup at 48.48 V reference. The 1 ms demand-off and 100 µs source-off columns are candidate targets only. The energy sensitivity subtracts survivor inductors at 12 A and 81.6 µH and reservoirs at 1.128 mF falling from 52.5 to 48.9 V from the nominal held-source energy allowance. These independent stress assumptions can exceed the allowance even at a centered reference. They omit the lost branch, actual diode commutation and brake action. Verify residual injection, brake and gate paths before allowing power.

[Qiso](Qiso.csv) evaluates Rev D §39. At 32 V, 20 A pickup, 5 µs isolation and 1 µF remaining on LV_FAST, the 54.4 µH case reaches 23.35 A. Verify nonlinear saturation and flyback before crediting the 3.65 A margin to the proposed 27 A hot target. This upstream cutoff cannot stop C502 or the head bank discharging.

[Faults](Faults.csv) examines individual prospective capacitor feeds into 25–100 mΩ and 0.1–1 µH. Even a 1.128 mF local bank at 52.5 V can exceed 700 A at 70 mΩ. F501 and F1101 each protect a feed direction. The Eaton PV-10A10F catalog lists 7 A²s pre-arcing, 70 A²s clearing at 1,000 V DC, 13 A minimum interruption and 1–3 ms time constant. The simulated L/R is only 1–40 µs. Crossing 7 A²s is a comparison only. No clearing time follows. Verify the 48 V capacitive interruption, upstream selectivity, arc energy, conductor and diode withstand and multi-feed faults. K501 has no mirror proof and a mechanical release delay. It cannot provide fast interruption. Keep isolation and powered release blocked.

Run `bash reproduce.sh` in this folder with Python 3 and NumPy. It replaces generated tables. All rows are model predictions.
