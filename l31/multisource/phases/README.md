# How switching phases affect the distributed bus

**Retain the free-running design assumption and hold power release.** Interleaving can lower head voltage spikes. A poor phase order can increase head RMS current. No schedule replaces the energy lost with a battery. [Rev D](../../../references/Battery_Module_Design_RevD.md) §§13, 16–17, 40–41 and 49 require independent protections. The proposed oscillator and SYNCIN wiring do not implement these interleaved schedules. No synchronization channel on safety pairs or live reassignment is assumed.

## Comparison at 48 V, 90 kHz and 54.4 µH

[Switching.csv](Switching.csv) includes both layouts for all three rosters. A and B below use one 470 µF bulk and an effective 4.7 µF ceramic at each HV_LOCAL (`bypass`). For C use two identical bulks and one ceramic (`buffer`) in **both** modes. This is a sensitivity study. Adding the second bulk in C adds 6.58 mF across fourteen stations and reopens precharge, inrush, leakage, layout, thermal and fault-energy checks.

Each cell compares **free / sequential slots / alternate order**. Free RMS assumes independent uniform phases. Columns ending in `RMS_bound_A` sum the individual RMS contributions, giving conservative limits. Free peak and p-p values are arbitrary-phase envelopes. The p-p envelope can combine extrema from different phase vectors. Fixed schedules use one periodic waveform. Free branch power multiplies separate current and tee-voltage maxima. Fixed branch power uses the simultaneous product.

| Head to tail, AC | Raw D503 sum AC RMS, A | Head AC RMS, A | BUS48 mV p-p | Branch peak, A | Worst C502 RMS per bulk, A |
|---|---|---|---|---|---|
| A · HML, 200 W | 5.92 / 3.64 / 3.56 | .692 / .373 / .459 | 23.35 / 13.25 / 13.86 | 4.76 / 4.70 / 4.70 | 3.50 / 3.46 / 3.53 |
| B · HHHML, 450 W stress | 7.91 / 4.36 / 4.45 | .668 / .467 / .305 | 24.25 / 9.32 / 9.47 | 5.11 / 4.65 / 4.85 | 3.51 / 3.52 / 3.46 |
| C · 12H then 2L, 1,500 W | 13.18 / 6.38 / 4.75 | .322 / .427 / .170 | 15.38 / 5.24 / 4.84 | 4.51 / 3.78 / 3.95 | 1.79 / 1.83 / 1.80 |

For C, adjacent sources near the head have similar transfer impedances. Spreading their pulses five slots apart improves cancellation there but raises the maximum branch peak over the sequential order. All D503 delivery edges coinciding yields 117.50 A peak before local storage, 0.701 A AC RMS at the head and 3.57 A peak at the worst branch. Coincidence alone misses worse branch peaks. A and B reach 25.34 and 42.66 A at the raw pulse sum.

**Conduction check.** Discard the network results on all 53 rows where `OR_positive=False`. All are free-phase C with one bulk. Its intact envelope at station 13 reaches −0.254 A, indicating D504 cutoff. [Blocking analysis](../checks/Blocking.csv) examines the nonlinear condition. With the same single bulk, the specific sequential and alternate phase patterns stay positive in this model. An unlocked installation could leave either state.

## Losing a battery

[Operating.csv](Operating.csv) enumerates each position from the head, through-conductors retained. H/M/L loaded posts are 24/18/12 V. Equal mean boost current is (100 W + AC W / 0.80) / (0.88 ΣVpost). With the failed branch isolated, `frozen` holds survivors at that current. `restored` recalculates it to balance the load and `limited` clips an impossible request to 9 A. These are fixed-voltage switching snapshots after the branch stops conducting. Deficit rows require bank discharge or load shedding. They cannot persist at fixed voltage. Decay, control delay, reclocking and disconnect transients require separate time-domain checks. Nominal balance gives no reserve or dispatch permission.

* A cannot recover any loss. Even the L loss leaves a 17.36 W DC deficit at 9 A. The largest branch peak at the command ceiling reaches 5.72 A with sequential slots.
* B cannot recover an H loss. Losing M needs 8.962 A nominally. A 9 A command with −0.10 A tracking error supplies 8.90 A, leaving B 4.612 W short. After M or L loss the respective nominal sequential peaks are 5.825 or 5.167 A. Rev D has no 450 W limiter step.
* C needs 7.793 A after H loss or 7.481 A after L loss. The table gives maxima across all fourteen omissions, independently by column. Slots and alternate order keep the lost position vacant. Re-spacing redistributes surviving QL edges uniformly in physical order.

| C across omissions | Head RMS, frozen / restored A | BUS48 p-p, frozen / restored mV | Branch peak, frozen / restored A |
|---|---|---|---|
| Free | .329 / .356 | 15.38 / 16.59 | 4.52 / 4.88 |
| Sequential slots | .440 / .476 | 5.41 / 5.88 | 3.87 / 4.19 |
| Re-spaced | .434 / .470 | 5.58 / 6.01 | 3.80 / 4.12 |
| Alternate order | .297 / .321 | 6.14 / 6.63 | 3.99 / 4.33 |

[Tracking.csv](Tracking.csv) includes independent ±0.10 A mean errors at 46, 48 and 48.48 V. At fixed delivery fraction, branch current is affine in battery currents including tee-drop effects on inductor ripple. Each time sample uses the sum of absolute sensitivities times 0.10 A. Free phases allow separate errors for each driving column, a conservative relaxation. Branch power bounds multiply separate current and tee-voltage maxima. The 46 V point leaves zero ripple margin.

[Witness.csv](Witness.csv) replays explicit phases maximizing a branch peak with all errors zero or +0.10 A. At 48 V intact B reaches 5.108 A and 245.19 W at branch 3 even with zero tracking error. With station 1 gone, restored C at 47 V and +0.10 A reaches **5.027 A at station 8** for about 161 ns above 5 A per cycle. At 46 V the same mean currents give 5.109 A. Compare actual sensor transfer, blanking and trip tolerances with both 5 A and 240 W. Neither predicted crossing certifies a trip.

## Timing and reproduction

* `slots` starts low-side QL at (position−1)/N cycles, `stride` multiplies that phase by 2, 2 or 5 for A, B or C modulo one. `respaced` uses surviving rank and count. `delivery_slots` spaces D503 starts instead. `coincident` aligns D503 starts. `skew` alternates ±100 ns on sequential slots. `collision` puts the last active QL start onto its predecessor.
* [Unlock.csv](Unlock.csv) gives 1,292 examples of any one active clock moving through all relative phases at a common frequency while the others retain their schedule. RMS averages over that phase and peak bounds sum extrema of the two groups. With intact C in alternate order, unlocking #2 raises the BUS48 envelope from 4.84 to 9.15 mV p-p.
* [Beats.csv](Beats.csv) resolves detuned clocks near 100 kHz at 68 µH, initially on sequential slots. The installed frequencies span 99.2–100.9 kHz for C, or 92–109 kHz with tenfold offsets. These are examples, with integer bins repeating over 10 or 1 ms. Each drive uses its own frequency for ripple, commutation and network impedance. Harmonics coinciding in frequency add as phasors. [100 µs blocks](BeatWindows.csv) in C over 10 ms span 0.082–0.461 A HF RMS, overall 0.293 A. The variation describes a beat envelope. A linear network does not generate a new difference-frequency spectral line. Frozen #1 losses are repeated snapshots, with no assumed 10 ms hold-up.
* The [prior switching model](../../stability/switching/README.md) defines parasitics and equations. Delivery fraction q = 0.88 Vpost / Vbus. During q, D503 passes the falling inductor ramp. Raw metrics integrate that ramp exactly before filtering. A 100 ns triangular smoothing kernel feeds the distributed ladder. The six head cans share 32 mF in A/B. C retains six head plus fourteen pod cans of 6 mF each. Paths use original station indices including empty positions. Ignore inverter HF emissions and line-frequency modulation in this calculation. C501 assumes smooth battery current. C502 loss assumes 20 mΩ per bulk.
* Run `bash reproduce.sh` here with Python 3 and NumPy. It replaces all local CSV files. Equal-frequency metrics use 4,096 samples per cycle, with 2,048 for tracking and single unlock. [Doubling](Refined.csv) the intact 90 kHz grid changed BUS48 p-p by ≤0.12%. [Doubling beat sampling](BeatRefined.csv) for intact 10 ms examples changed it by <0.003%. The checks also enumerate A's eight tracking-error vertices, compare the previous 14-source results and verify path equations, coverage and phase bounds. Numerical refinement does not validate unknown hardware.
