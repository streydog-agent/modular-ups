# Battery and station operating envelope

[Design basis](../../docs/requirements.md) · [Fixture limits](../../docs/fixture-permissions.md) · [Control implementation](../../firmware/controls/README.md) · [Reproduce the study](#replay)

**Engineering HOLD. Zero eligible batteries, zero authorized watts, zero units, zero joules.** This is an offline sizing and refusal study for [#2](https://github.com/streydog-agent/modular-ups/issues/2) against the reviewed #1 baseline `a4c3c45` and the #3 clarification `ee5b570`. The [installed path register](Paths.csv) has blank physical limits. The [pack register](Catalog.csv) has no qualified profiles. Blank means unavailable. [Synthetic test inputs](Trial.json) exercise the calculations without filling either register. No configuration is safe to build, program, connect or energize based on this study.

**450 W continuous is a conditional design path.** Three stations each need at least **228.93 W of sustained branch capability including recovery reserve** under the central assumptions. A 100 mA full readback span leaves **229.52 W** per station, just **1.60 W** system surplus after reserve. At the earlier 200 mA span the same arithmetic is **3.85 W short**. A wider voltage window with better conversion efficiency is a second conditional path. An uncontrolled 450 W load step fails the energy screen. The prior 35 °C inlet thermal results also fail. A battery with more stored energy cannot resolve either shortfall.

## Source selection

| Candidate for future characterization | Manufacturer evidence | Disposition |
| --- | --- | --- |
| Three independent [RELiON RB24V40](https://www.relionbattery.com/products/lithium/rb24v40) packs | [Data sheet](https://relion-battery.s3.us-east-1.amazonaws.com/docs/product/RELiON-Data-Sheet_RB24V40.pdf), 2021-09-22 pp. 1–2. 25.6 V, 40 Ah, 1,024 Wh nominal, 30 A maximum continuous, 22 V recommended disconnect. 70 A peak for 7.5 ±2.5 s. BMS overcurrent 120 ±15 A at 9 ms, voltage cut 16 V and short response 200–600 µs. | Preferred size for the 24 V study. At 24 V the candidate runs near 10.3 A boost, about 0.26 C before auxiliary draw. Test loaded voltage ≥24 V for the 450 W claim. Require earlier system shutdown than BMS cutoff. Resolve the sheet's inconsistent 18.4 V reconnect and 2.0 V/cell annotation, exact revision, tolerance and reclose behavior. |
| [RELiON RB100](https://www.relionbattery.com/products/lithium/rb100) comparison | [Data sheet](https://relion-battery.s3.us-east-1.amazonaws.com/docs/product/RELiON-Data-Sheet_RB100.pdf), 2023-03-16 p. 1. 12.8 V, 100 Ah, 1,280 Wh nominal, 100 A maximum continuous, 11 V recommended disconnect. BMS overcurrent 280 ±50 A at 9 ±4 ms and voltage cut 8 V. | More nominal energy per pack, much lower watts at the same board current. Even the optimistic synthetic three-pack 12 V case gives **349.44 W DC** at the head before reserve and auxiliaries. Require a separate 12 V key and measured release above 11 V plus uncertainty. |
| [Power-Sonic PSL-BT-24500](https://www.power-sonic.com/wp-content/uploads/datasheets/psl-bt-24500.pdf) | Version 1.2 pp. 1–2 gives 25.6 V and 50 Ah. The stated 25 A to 10 V capacity test conflicts with eight cells protected at 2.5 V each. | Defer pending corrected manufacturer data. The 50 Ah runtime row is generic. |

[Source identities and hashes](Sources.csv) identify the documents used. Verify current production data before qualification. Neither a catalog overcurrent threshold nor a fuse bounds the prospective DC fault. A BMS can disconnect and reclose while the system is unpowered. Require cell monitoring, measured interruption and independent latched cuts. Use only inspected, standalone packs compatible with the common negative after the battery cuts close. No series taps, pack paralleling, external chargers, shared grounds, unknown rework or BMS trip hunting. Other chemistries and pack families need their own data and lower limits.

Both RELiON models have **M8 × 1.25 threaded terminals**, with 193 and 265 mm centers respectively. A bolt head is an unqualified jaw landing. Require supplier-compatible insulated and restrained post hardware, proven separate force and sensing bites, retention, reach, source fuse, temperature lag and fault containment. Three adapter pairs, guards and restraints must enter #70/#71 and #11 if the kit supplies them. Keep pack-supplied hardware explicit and separate. See the [jaw design](../../docs/specification.md#04-clamp-assembly-and-electrical-taps). No terminal approval follows from the 25 mm jaw opening.

## Power budget at BUS48

[Delivery.csv](Delivery.csv) compares the same 450 W demand across 27 scenarios. Arithmetic success means the modeled power and drop tests fit. It grants no setting. The central case uses the following boundaries.

| Term | Basis at 450 W AC |
| --- | --- |
| Inverter | Assume **90% full-load** efficiency, hence 500 W at its input. The [NTS-450-148US sheet](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) pp. 2–3 gives 91% typical on a 450 W linear load at 50 V DC, default 110 V AC. Require a measured lower bound at selected 120 V, voltage extremes, temperature and load waveform. The horizontal derating plot begins reducing output above 40 °C. |
| Inverter wiring and cuts | Assume 20 mΩ and 45 V minimum at the pins. Unbuffered unity-PF load gives 11.11 A mean, 13.61 A RMS, 22.22 A crest. Wire heat is 3.704 W. Calculated minimum 45.56 V leaves little room above the 44 ±1 V alarm. Check actual inrush, impedance and contacts. |
| Head and three taps | [Staged run load](../start/Stages.csv) 72.9588 W includes 2 W for wiring, switching and additional logic. Add an unvalidated #78 allowance of 55 mA at 5 V per station through 80% conversion. Total 73.99005 W at SYS12. At 80% Cincon efficiency and 60 mΩ run path, solve the high-voltage root of V² − 46 V × V + RP = 0. Total **92.731 W** drawn from the head. Count U2501/U91001 once. No separate pack-side fan or coil debit. |
| Other head loads | Retain **20 W** for additional controls, bleeds, bank losses and uncertainty beyond the explicit maps. [Rev D §23](../../docs/specification.md#23-load-admission-and-recovery-reserve) also reserved 20 W idle when using *incremental* conversion efficiency. The full-load ratio includes idle. The separate 80% incremental trial adds **both** 20 W terms and needs 259.93 W per station. Measure the non-saving 12 W typical inverter idle separately during transitions. |
| Transport | Use 1 mΩ per P1/P2 segment conductor plus a 0.4 mΩ head loop. Sum downstream branch RMS bounds, then add all auxiliary magnitudes to P2 for a conservative heat comparison. Charge the whole P2 upper once. Maximum total transport cost **1.861 W**. Positive P3–P6 wire loss 0.037 W fits inside the 2 W above in this trial. Auxiliary currents assume constant loads at the [lowest tap windows](../../electronics/distribution/SharedHead/Windows.csv). Check dynamic currents separately. |
| Capacity and reserve | Three × 229.521 W less transport gives 686.702 W. Retain the full static export bound for transport and heating. Reserve the maximum of 45 W, 10% of that capacity and an ideal recovery requirement. Restoring 55 mF from 46 to 48 V in 100 ms less 2 ms lag and 2.214 ms response allowance requires 53.974 W before incremental losses. The 68.670 W reserve leaves 618.032 W against **616.435 W** steady demand. Verify incremental loss, brake, source response and storage independently. |

At 89% inversion the deficit is 4.10 W. At 88% it is 9.94 W. A 10 A middle source loses 67.24 W versus the requirement. Mixed 24/18/12 V falls short by 150.21 W. The high mix uses 24, 28 and 30.7 V loaded minima with 31.5 V as the last **upper** bound. A reading at 31.5 V itself leaves no uncertainty margin. The 18 V and high-voltage inputs are generic arithmetic probes. Verify all orders and the actual physical roster with #52.

P2 current toward the head equals the sum of outward auxiliary currents less P1 export. Its sign can reverse. Never infer continuity from its magnitude. The rise screen uses absolute currents, 113 mV in the design case plus 10 mV error versus 200 mV. At 2 mΩ per pole both rise and [tap windows](../shared/README.md) fail. Verify actual loaded endpoint voltages, simultaneous spectra and all contacts, including near cancellation. The inherited host assumes 0.4 mΩ **loop** resistance. Its acceptance alone cannot validate this six-way trunk.

## Current envelope

[Paths.csv](Paths.csv) defines signed measurement locations for #7 and #44. Resolve total current directly on both force poles. Account for all thermal, Kelvin, protection and guard bias outside R9670. R8400 misses cold current. R501 sees aggregate conversion, R591/R592 see individual windings and R502 sees export before the two links. Measure every shunt's sign and both sense paths before using it. An opposing current never creates extra discharge permission. Any unqualified reversal, lost pickup, phase failure or mismatch forces a latched stop.

| Window key | Required measurements and comparison |
| --- | --- |
| dc | Maximum sliding signed means over 100 ms and 1 s and sustained operation. True RMS over a switching cycle, 100 ms, 1 s and the component thermal interval. Evaluate heating in either direction, including hot starts and accumulated duty. |
| fast | Positive and negative instantaneous extremes, time above each limit, pulse widths, repetition and I²t through extinction. Start with a 5 MHz observation bandwidth comparison and prove faster device-level response with sufficient bandwidth, anti-aliasing and skew control. A supervisory sample cannot bound switching crests. |
| pack | Also apply every manufacturer and characterized pack/BMS duration, actual state of charge, conditioning, cell, health and temperature limit. Require signed discharge and independently verified no reverse feed. |
| ac | At 60 Hz capture each actual line cycle and each 120 Hz power period, nominally 16.67 and 8.33 ms. Use synchronized full cycles for mean power and true RMS, rolling 100 ms for 12 nominal power periods, and independent instantaneous protection. Track frequency error and partial periods. A moving average must never delay cutoff. |
| start | Bound every cold, precharge, crossover, recovery and staged pickup event separately, including a held 30 s session, ≤50 µs break and ≤20 ms run proof. No duty dilution into long windows. |

For each path and window compute the allowed mean in whole mA. Ratings must already include uncertainty, part tolerances, age, temperature, hardware nuisance pickup and the worst applicable derating.

~~~text
Iwave = min(mean_limit, floor(sqrt(RMS_limit² − AC_RMS²)), peak_limit − positive_excursion)
Ipack = min(pack, BMS, characterization, time-matched voltage-sag current, optional lower setting)
Iphase_pair = min(Iwave_phase1 / max_share1, Iwave_phase2 / max_share2)
Pbranch_hi = min(branch_mean_limit × Vbranch_min, any real physical power guard)
Iboost_hi = min(aggregate, phase_pair, hot converter, sag at delivery floor,
                Pbranch_hi / (Vpost_recovered × eta_upper))
Ipost_hi = min(Ipack, post waveform, wiring, thermal, Iboost_hi + Iother, nontrip)
Istatic = max(0, min(calibrated_reach, floor(Ipost_hi − Iother − positive_tracking_error)))
Isustain = max(0, min(Istatic, floor(Ipost_hi − Iother − positive_tracking_error − readback_span)))
Pbranch_lo = Vpost_loaded × eta_lower × max(0, Isustain − negative_tracking_error)
~~~

Use the minimum across all applicable simultaneous boundaries. [limits.py](limits.py) rounds upper demand up and guaranteed delivery down. The conversion ratios are measured from post voltage × **boost current** to the branch, including all main-path drops. The separate 75 mA trial is for other post draw only. [Trial.json](Trial.json) uses 84% lower, unity upper, ±100 mA tracking, 46 V branch floor and 11.679 A nominal [command reach](../analysis/stage.py). The 84% is a target for a new measurement. The earlier [balance](../thermal/Balance.csv) at 24 V and 226.47 W gives about 86.9% using boost current in its high clean trial and 84.2% in its combined clean trial. Its older power paths cannot qualify this target.

| Synthetic boundary | Mean / total RMS / crest, A | Zero-mean RMS / positive excursion, A |
| --- | --- | --- |
| Post | 15 / 15.5 / 17 | 0.30 / 0.60 |
| Boost | 12.5 / 13 / 17 | 3 / 5.1 |
| Each phase | 6.3 / 8.1 / 15 | 4.8 / 8.5 with maximum 52.5% mean share per leg |
| Branch | 6.3 / 6.5 / 8.5 | 0.5 / 1.0 |

These are **simultaneous design requirements to challenge**, with no installed rating. [Waveforms.csv](Waveforms.csv) reuses only the [DP2 triangle model](../analysis/stage.py) at the calculated run, reserve and static upper commands. Retain that transient upper stress even when repeated operation is lower. Sweep independent inductance endpoints, ±5% current split about equal, 175–185°, 99.497–100.508 kHz, effective LV from 90% of loaded minimum through recovered post voltage and 48–52.5 V effective HV. The 8.1–11 µH sampled endpoints fit these boost and phase assumptions. Reducing one or both to 7.2 µH breaks them. Different corners give each maximum. D503 pulses differ from R502 current. Require actual capacitor/filter response, DCM and reverse-current tests, switching transients, bias and thermal proof before accepting either ripple reduction. With unsmoothed boost ripple assigned at the posts the power budget fails by 240 W.

At 6.3 A mean and 0.5 A AC RMS, a [21 mΩ hot link trial](../fuses/README.md#drop-and-heat) dissipates 0.839 W per link. This barely fits the 0.9 W estimate at 60 °C local air and exceeds 0.5 W at 65 °C. The latter limits total RMS to 4.879 A before additional derating. The [previous floor sweep](../thermal/FloorIntercept.csv) at 24 V gives a clean 230 W temperature-only comparison at 25 °C inlet, 150 W at 35 °C and 120 W worn at 35 °C. No thermal release follows. Validate both continuous and worst upper-command exposure with the installed filters, changed losses, neighbors, seals, aged joints and fan faults.

## Sag, recovery and expiry

Use synchronized **post** voltage and current intervals. The loaded floor determines available watts. The recovered ceiling protects the branch even if voltage rises while an old command is still live. A single resistance from a data sheet cannot provide both. The RB24V40 sheet quotes ≤40 mΩ at 50% state of charge. Establish an upper envelope over temperature, state, history, age, current, BMS switching and all response durations.

For discharge measured in mA, voltage in mV and resistance in mΩ, bound additional current at each horizon by the following calculation. Lower and upper subscripts include calibration, noise, timing and fit uncertainties.

~~~text
I_sag = I0_low + floor(1000 × (V0_low − V_target) / R_high)
V_target_safety = max(V_pack_min, V_floor) + margin
V_target_delivery = V_delivery + drift
~~~

The 24 V example uses 22.0 V minimum, 22.5 V floor and 300 mV margin, subject to earlier guard, cell and temperature cutoffs. Test 40, 50, 55 and 60 mΩ upper bounds for 100 ms, 1 s, 10 s and sustained demand. Use the lowest resulting current and require support at all intermediate durations. For delivery also remove the post excursion and 75 mA other draw before applying the boost cap. Retain the tighter limit through decay. Negative sag room, missing data, excessive recovery or insufficient voltage margin vetoes the point. Estimate incremental resistance from bounded load steps in both directions, with separate relaxation and hysteresis terms. Reject small or confounded signals, drift and extrapolation outside the qualified range. A BMS opening requires a fault stop.

### Next-frame current margin

A single accepted command can fail at the next readback. For a signed mean measurement with ±e error, the reported centre can be e high and the interval upper another e higher. Allow the full **2e** in the command bound. Include quantization, filter leakage, age, skew, untracked current change and repeatability in that span. Apply it to both current comparisons in the receiver. Keep ±100 mA command tracking, 75 mA other draw and the separate **600 mA positive excursion** to the early analog trip. A fast or aliased crest entering a mean sample invalidates these assumptions. Verify synchronized filtering and transient behavior. Never delay instantaneous protection to obtain the mean.

[Cycles.csv](Cycles.csv) uses the [real receiver](../../firmware/controls/receive.c) for three successive frames. The first establishes the request. The second uses the loaded current. The last tests repetition or latch retention. The legacy rows preserve the earlier paired-voltage samples to expose the readback failure in isolation.

| 24.0–24.8 V | Request | Actual mean upper | Readback upper | C result against 11.760 A |
| --- | --- | --- | --- | --- |
| Original reserve request, ±100 mA high error | 11.456 A | 11.631 A | 11.831 A | Second frame latches off |
| Static ceiling, ±100 mA centred reading | 11.585 A | 11.760 A | 11.860 A | Second frame latches off |
| Reserve request, ±50 mA high error | 11.456 A | 11.631 A | 11.731 A | Repeats with 29 mA room |
| Sustained ceiling, ±50 mA high error | 11.485 A | 11.660 A | 11.760 A | Repeats on the boundary |
| One mA beyond sustained ceiling, ±50 mA high error | 11.486 A | 11.661 A | 11.761 A | Second frame latches off |

The old 11.585 A static ceiling gave 231.537 W and 7.04 W system margin for a single calculation. The old 200 mA span reduces that to 11.385 A, 227.505 W and a **3.846 W deficit** after whole-mW rounding. The proposed 100 mA span gives 11.485 A and 229.521 W. This scheduling margin must be added upstream of the C receiver. It can accept an excessive sustained request if the current measurement happens to be low. The table also tests stale samples and commands with current already flowing.

### Dynamic voltage and alternative margins

[Recovery.csv](Recovery.csv) tests simultaneous voltage and current error bounds on a synthetic line. Use 3,000 µs total sample life including transport, scheduling, age uncertainty and clock error. Add 50 µs of voltage/current sampling skew and 100 µs through **physical current extinction**. Never restart the age counter on forwarding or spend a separate allowance on each link. Enforce the shorter of the command and evidence deadlines. For this 3,150 µs horizon allow 1,000 mV/s residual drift plus 4 mV ringing at each end. Bound additional load or full release from the measured pair by 50 mΩ, including all short-time impedance effects.

~~~text
D = ceil(1000 × 3150 / 1000000) + 4 = 8 mV
V_lo = V0_low − ceil((15000 − I0_low) × 50 / 1000) − D
V_hi = V0_low + voltage_span + ceil(I0_high × 50 / 1000) + D
require V_delivery ≤ V_lo ≤ V_hi ≤ V_recovered ≤ V_pack_max
~~~

Require an independent 15 A event ceiling. For the 800 mV window the synthetic true voltage is 24.775 V minus 50 mΩ × **actual post mean**. For the 900 mV window the intercept is 24.825 V. Independently move both observed intervals to their low and high errors. Use the lowest and highest integer mV readbacks whose full intervals contain the synthetic true voltage, including quantization. The earlier ±100 mA, ±10 mV errors can miss the 800 mV window by 13 mV. Even ±50 mA, ±10 mV can miss by 8 mV. The ±50 mA, ±4 mV case retains 4 mV at worst through 11.660 A actual. The wider ±100 mA, ±20 mV case retains 17 mV through 11.513 A actual. At 11.631 A the 4,250 µs skew stress reaches the zero-margin boundary. Skew of 5,250 µs, a 51 mΩ response or 3 V/s residual slew each breaks the narrow trial at one or more points. Neither stress widens the 50 µs design allocation.

[Bins.csv](Bins.csv) sweeps overlapping windows at 1 mV spacing. At 24.000–24.800 V, 10.324 A commanded covers steady demand and **11.456 A** covers reserve. The smallest spare over 4,401 windows is 27 mA after allocating 100 mA from 127 mA available. Each half-volt group reports its worst remaining current margin. The branch-only max_recovery_mV includes the readback span. Apply the pack ceiling separately. At 24.0–29.2 V full recovery the same readback budget leaves only **9.724 A** sustained and 194.019 W per branch, a 94.26 W system deficit.

| Trial at 24 V loaded with 90% inverter | Sensor error per side | Boost / Cincon | Surplus at 24 V after reserve | Worst remaining current room |
| --- | --- | --- | --- | --- |
| 800 mV narrow | ±50 mA, ±4 mV | 84% / 80% | 1.60 W | 27 mA over 4,401 windows |
| 900 mV wide, baseline losses | ±100 mA, ±20 mV | 84% / 80% | −6.40 W | Refuse |
| 900 mV wide, lower bias losses | ±100 mA, ±20 mV | 84% / 87% | 1.08 W | 9 mA over 4,301 windows |
| 900 mV wide, both improved | ±100 mA, ±20 mV | 85% / 85% | 6.35 W | 90 mA over 4,301 windows |

**These are targets, with no demonstrated sensor accuracy or efficiency.** The [Rev D post channel](../../docs/specification.md) example has a 19.3 mV nominal code step before other errors. A ±4 mV total error needs a demonstrated high-resolution path. Even ±20 mV needs end-to-end calibration. For existing sensing, prioritize the wider interval and simultaneous converter measurements. The [Cincon comparison](../start/README.md) quotes 88.5% at 36/48 V. Prove the lower ratio at actual bus load and temperature. At 87% the bus bias falls from 92.731 to 85.252 W. Raising the loaded pack point to 26 V alone gives a 6.44 W deficit with baseline losses because recovered voltage also rises. Faster proof cannot erase measurement error. Even reducing the entire 3,150 µs exposure to zero saves just 4 mV per edge under the stated residual slew, insufficient to recover the 8 mV miss.

Validate every term including movement between intervals, delayed cell relaxation, absolute calibration, filter group delay, BMS transients and stop latency. Any unbounded change, age or slew violation requires independent inhibition and a latched stop. Do not credit this bound for an open terminal, backfeed or surge. Use the full qualified recovery range if necessary, recomputing the lower power ceiling before accepting demand.

### Calibration and profiles for #7, #17, #44 and #52

Bind the pack serial, cell configuration, BMS revision, terminal hardware, harness, board and calibration revisions, firmware, slot order and lower user setting to a cold session. Protect identity and measurements from substitution. Preserve raw timestamped traces, temperature, state and health intervals, charge history, uncertainty, qualification scope and expiry. Renew after changes or faults. The synthetic trial uses 20–25 °C inclusive with ±1 °C error inside that window, lower health ≥80%, lower state of charge ≥20%, and separate 30-day calibration and profile expiries. These exercise refusal logic. Set real intervals from measured drift, cycle history and manufacturer constraints. A stale, revoked or absent prerequisite makes the source unavailable.

Calibrate each signed voltage, current and temperature path independently over range and temperature. Include zero, both polarities, traceable loads, source/sink steps, common-mode rejection, offsets, gain, reference and shunt drift, ADC/DAC quantization, clipping, saturation, anti-aliasing, settling, timing and thermal lag. Verify independent pickup and readback, ripple, current slope, time to arrest, extinction, bypass currents and failed sensors with each supply absent. Preserve uncorrelated reference traces for #7. Use the [fixture permissions](../../docs/fixture-permissions.md) for separate future decisions.

## Host comparison and optional limits

[Host.csv](Host.csv) compares the integer bounds with the actual [C budget](../../firmware/controls/current.c) and [receiver](../../firmware/controls/receive.c). The supplied host has **no actuator**. [limits.py](limits.py) separately screens missing identity, direction, individual phase proof, temperatures, calibration, age, recovery and sag. It projects both phase constraints and delivery sag into converter_ma. An upstream rejection clears verified. The C routine alone does not perform these measurements or compute each phase. Store representable qualified bounds in its 16-bit mA fields. Never truncate a 100 A catalog value into one.

* C_budget_mA precedes the receiver checks. accepted_ma and low_mw are one-frame results. sustained_ma and sustained_mw include room for the next readback and still need the complete dynamic proof. C_accept applies to the entire ordered roster and must match roster_ok. A failed middle position inhibits every request. C_plus_1mA tests increasing that row alone and always fails. Positive results here remain at **0 W authorized**.
* With no user cap the 15 A trial needs verified pickup no earlier than 12.60 A and no later than 14.10 A. Subtract 0.60 A positive excursion to obtain 12.00 A mean nontrip. Allow at most 0.70 A additional rise from latest pickup through arrest, giving 14.80 A against 15 A. At 7 A/µs that allowance buys only 100 ns for the entire fault response. The 100 µs orderly extinction assumption cannot serve as the fault limit. Require a measured independent bound or reject the current class.
* A weak 10 A source and a user reduction to 10 A both need an appropriate physical setting. The trial uses 8.55–9.75 A plus ≤0.20 A rise. Subtract ripple, 75 mA other draw and 100 mA tracking from 8.55 A to get **7.775 A** static, then reserve 100 mA for mean readback to obtain **7.675 A** sustained. These 10 A arithmetic comparisons do not imply a matching B24 key or starter entitlement. The 7 A request lacks a qualifying hardware setting and fails. A requested increase fails upstream even if the C minimum would clamp it. Zero requires physical disconnection of every battery path including all sensing, bias and the starter. A proven cold vacancy retains the through path and consumes no battery current.
* [host.c](host.c) also tests pending commands. When the recovered upper rises to 29.2 V with 11.585 A pending, the receiver latches off even with a new zero or 9.824 A request. In the opposite direction it holds the old voltage until measured decay, releasing the new room on a subsequent frame. A command age of 2,999 µs passes this isolated check and 3,000 µs fails. No new call means no C timeout execution. #17 and #50 need independent deadline enforcement, including clock loss, measured decay and physical shutdown.

## Startup and source roles

[Startup.csv](Startup.csv) and [Transfer.csv](Transfer.csv) adapt the [cold-start study](../start/README.md) to proposed #78 burdens. Keep the [force path distinction](../../docs/fixture-permissions.md) between the present interfaces and future Q9673, R9670, Q9674 and R9672. Budget total hot loops of 35 mΩ common, 120 mΩ **including common** to the cold input and 30 mΩ additional for main. Count post bias outside both branches, all precharge pulses, gates, monitor supplies, protection and stores. The assumptions include 75 mA per battery and 55 mA additional at SYS5 per station. Reject higher measured burdens until recalculated.

Only S01 can supply the starter. Another qualified pilot such as S02 uses its own battery, fixed ticks 333/833 and the same common clock. No automatic fallback. Use the higher of precharge and staged demands, with 80% Cincon efficiency, simultaneous 12 W ramp at 60% efficiency and ≥10.4 V LV input, 85 W transfer support at 75%, and the following fan pickup. Add tracking and excursions to converter demand and ripple to the cold branch. Verify 11.49 V minimum SYS12 and every tap window through the sequence. Fan 3 pickup reaches 74.710 W, or 6.503 A rounded up, before AC. Simultaneous pickup reaches 97.750 W and exceeds 8.3 A. Keep it inhibited.

* The 24 V same-source example requires 5.245 A pre-transfer and 4.978 A at fan 2. Only **15 A B24 class H** is under consideration for cold admission in #78. Its 10 A B12 class is run-only. Any other voltage/class pairing in the comparisons is a synthetic sensitivity with no proposed key. Independently bound the latest LM5069 pickup, concurrent draw and any pulse through extinction. A favorable mean cannot qualify a pulse or a stuck switch.
* All 10 A rows are sensitivity cases only. At 11 V on S01 with 18 V pilot, S01 requires 8.079 A. It has only 471 mA to the early aggregate trip and the cold branch has 571 mA to the R91101 pickup. Neither fits the assumed 600 mA excursion. The 12/18 V split fits this mean and ripple comparison. A 12 V same-source 10 A case reaches 10.321 A and fails. The low-voltage probes grant no permission at a pack's recommended disconnect.
* [startup.py](startup.py) shifts the original cold input for common resistance and concurrent ramp, then replays 50 µs break, 576/884 µF and 9/11 A recharge endpoints. A 2 ms converter lag at 24 V gives minima of 23.190 V primary and 47.048 V bus. At 11 V split, 884 µF and 9 A with 10 ms lag cross the 46 V floor. A transfer result alone ignores the earlier pack and pickup vetoes. Verify staged recovery, complete break on both poles, no fallback and verified handoff before applying load.

## Ripple, steps and loss of power

The following are inputs to **#9, #13, #33, #50, #51 and #52**. Prove the actual inverter spectrum, source step response, bus capacitance and ESR including tolerance, aging and isolation failures. Exclude inaccessible local capacitance and failed paths. Require the 46–50 V bus range, settled cycle mean within 48 V ±1% by 100 ms and continuous ripple ≤1.2 V peak to peak at all active taps.

[Ripple.csv](Ripple.csv) assumes full 450 W sinusoidal unity-PF power ripple at 119.8 Hz, a 46 V lower bus, 90% efficiency and complete ripple absorption at the head. At 32.64 mF effective and 20 mΩ bank ESR, the trial gives **7.686 A RMS**, 1.18 W bank loss charged to the 20 W other-load allowance and 0.986 V peak to peak by sinusoidal quadrature. The sum of magnitudes is 1.320 V, above the limit. Verify actual phase, damping, harmonics, ESR and ripple sharing before using the smaller value. At PF 0.8 the 562.5 VA demand is outside this example even if ripple fits. Apply the ac and fast windows to the bus and to any 120 Hz component passed to the batteries. No averaging relief for instantaneous pickup.

### Commanded increments and plug-in loads

[Steps.csv](Steps.csv) starts at 47.90 V minus 120 mV mean tolerance and 600 mV ripple. This assumed run center needs separate proof after the 48.2–48.4 V handoff. Test an aligned linear load increment ending at 450 W. Use 32.64 mF, 20 mΩ ESR, 100 mV further voltage error and the incremental ESR step. The available energy is ½C times the difference of squared voltages down to the guarded floor. [dynamics.py](dynamics.py) charges the full deficit over a 2 ms lag plus a 2.214 ms first-order response area. Add the worst phase excursion 2ΔP/ω at the power ripple frequency and a conservative allowance for wire and bank heating over response and two ripple periods. This is a sufficient-energy screen. It cannot establish a real inverter's response.

| Load change | Usable energy | Required by model | Consequence |
| --- | --- | --- | --- |
| 100 W controlled increment | 1.493 J | 0.931 J | 0.562 J spare. At 10 ms lag the same increment fails. |
| 150 W controlled increment | 1.417 J | 1.379 J | Only 0.038 J spare. 175 W fails. |
| 450 W plugged in at once | 0.965 J | 3.853 J | **2.888 J short. No step claim.** |

For a controllable load, investigate ≤100 W commanded increments with measured restoration of the bank and reserve before each. An appliance switched on or plugged into an energized outlet can demand its full input or more immediately. A software ramp, DC precharge or continuous watt setting does not impose an appliance ramp. #13 and #33 must characterize inrush, VA, PF, crest, cycle phase, potential regeneration, actual DC input energy and independent hard interruption through extinction. Qualify each load class or refuse it. At unchanged assumed voltage headroom and ESR the 450 W energy screen would require about **130 mF effective**, reopening precharge, storage, fault, brake, time, cost and case limits. Alternative responses require measured proof. No surge or ride-through credit.

### Unexpected source loss and load rejection

[Loss.csv](Loss.csv) starts from the adverse ripple edge and allows an additional 100 mV uncertainty. With all sources absent, the trial at 20 mΩ ESR takes up to **1,134.52 W** including the unbuffered inverter crest and bank heating. Only 0.906 J remains, about **798 µs**. A proposed 1 ms detection-to-extinction delay fails. The 2 mΩ example reaches 1,398 µs. #9 and #50 must verify a faster independent stop with margin, lower impedance, additional available storage or lower demand, including failure of the common supply. Measure the time to actual current cessation. No survivor increase.

On sudden load loss, three 7.3 A branch crests at 50 V give 1,095 W. Starting from 48.02 V plus 0.60 V ripple, reserve 0.20 V rise below the 49.635 V early-trip trial as well as ESR and error. At 20 mΩ this leaves 0.441 J against 0.110 J at 100 µs. #51 must bound local inductive energy, overshoot, brake dissipation, saturation, path opens, propagation and extinction independently. The head calculation supplies no energy credit through an open link, return, R580 or blocked switch.

## Runtime and extensions

[Runtime.csv](Runtime.csv) assumes equal steady shares and stops at the first exhausted or otherwise limited source. Use **measured usable post Wh** to the first applicable cutoff at actual load, temperature, age and BMS state. Keep reserve available for transient recovery. The central 206.099 W branch share corresponds to 253.415 W per battery after division by 84% and adding 29.2 V times 75 mA bias plus 201 mA for both tracking extremes and rounding. Allow 30 s at 29.2 V × 15 A, 8 s inverter startup at modeled running draw and a separate 5 Wh transient allowance, 9.213 Wh total per pack. Replace this allowance with measured starts, events and stops.

* Three hours requires at least **769.46 Wh usable per pack** in this scenario. At 80% usable of 1,024 Wh the comparison gives 3.20 h. Another 20% age reduction gives 2.55 h. One pack at 614.4 Wh reduces the first-stop result to 2.39 h. These are sensitivities with no measured runtime claim.
* Larger qualified packs increase energy at fixed output without changing station count. Review prospective fault current, aging, terminals and attachment for each pack. No live exchange. An interrupted cold replacement requires a new session.
* A fourth identical station at the same 450 W and 819.2 Wh each would give about 4.06 h, **27% longer**, after an estimated 116.38 W bus bias. SYS12 alone approaches 92.8 W against 95.37 W at 11.49 V × 8.3 A before pickup derating. **All other chain lengths are excluded.** The three-position startup schedule does not extend automatically. Requalify roles, order, clock and slots, through currents, taps, cooling, protection, storage, transport and timing for every expansion.

## Replay

From the repository root with Python 3.10+ and GCC with undefined-behavior sanitizer available, run the read-only check.

~~~sh
python3 -B verification/envelopes/check.py --check
~~~

[check.py](check.py) verifies the disabled registers and byte-compares twelve generated tables. [replay.py](replay.py) compiles a temporary C harness to check 73 budget and receiver rows, 47 three-frame sequences, pending-command behavior and one-mA excesses. The other checks exercise 92,712 readback cases, 13,003 voltage intervals and 4,608 switching cases. After reviewing a deliberate input revision, use the separate --write option to regenerate only these tables and inspect the changes. No generated table, compiler result or register edit grants physical permission.
