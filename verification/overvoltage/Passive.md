# No-dump load rejection · #46 → #47

**[Follow-up with native OVPA](Native.md)** — Use the switched replay to assess sustained boost delivery. The independent current source here can exceed available energy. In particular, the 70.36 V missed-stop case injects 77.09 mJ against at most 46.72 mJ available under the same source and crest assumptions. Keep it as a forced waveform.

**HOLD · 0 J.** The [evidence rule](../../docs/requirements.md#evidence-for-decisions) withdraws the former scalar voltage comparison. The imposed-current trial alone cannot establish the need for a separate voltage detector. The drawing remains inhibited. Compare the initial edge, continued injection and post-trip freewheel separately for each exposed part.

This is an offline check of [#46](https://github.com/streydog-agent/modular-ups/issues/46) and [#90](https://github.com/streydog-agent/modular-ups/issues/90) on main base 537e14d2f69b433c8862e9e335ab8efb31d26cdd, branch design/power-simplification. It uses [B1 storage](../../electronics/distribution/Assembly/BridgeDelta.csv) and zero dump current. The routed single-link assembly differs. Reproduce [Passive.csv](Passive.csv) with NumPy and SciPy from the repository root.

~~~sh
python3 -B verification/overvoltage/passive.py --check
~~~

[passive.py](passive.py) replays all 20 [A1 cases 423–442](Alternatives.csv) within 2 mV and the ten issue peaks within 5 mV. It reports the peak, time, end voltage, remaining winding energy and current. A trace ending during injection supplies no upper bound. The 2 ns and 1 ns maximum steps use finer launch meshes. KCL, both energy residuals and peak differences are in the table. Results are local to this imposed-current model.

## Open export path

An open D504, K501, lead or branch fuse strands HV_LOCAL while a head controller may continue demanding power. No export, head sink, reverse charge or dump credit. Intact D503 and winding rectification deliver current. The live 31.5 V source continues through freewheel. After the cubic current rise, hold each imposed current until veto measured from time zero, then integrate L di/dt = 31.5 − HV_LOCAL to unilateral zero. Once stopped this model cannot represent actual reverse leakage, rearm or a failed rectifier. The [baseline](README.md#load-loss-and-remaining-energy) defines the impedance model.

| Equal A per winding | Start V | Links 2 / 1 / 0 peak V at 1 µs veto |
|---|---|---|
| 15.00 | 50.91 | 52.009 / 52.019 / 53.095 |
| 25.22 | 50.91 | 52.758 / 52.775 / 56.100 |
| 25.22 | 53.39 | 55.238 / 55.255 / 58.189 |

* At 15 A each, zero links and **veto at the 50 ns edge end**, peak is still 52.710 V at 6.419 µs. The trial retains 68.72 µF. The local input is 6.271 mJ, including 2.475 mJ at veto and 3.758 mJ from the source after veto. ESR takes 0.055 mJ. A stop at the edge still leaves energy in the windings. The 15 + 2 A control peaks at 52.079 V with a 1 µs veto. Blind aggregate sensing in A1 case 430 allows 14.83 + 14.83 A and reaches 53.054 V.
* 25.22 A is the rounded [76.8 kΩ extrapolation](../outer-loop/Peak.csv). At 53.39 V without C502, 2 and 5 µs give 58.818 and 60.739 V. A 10 ns edge plus 1 nH on the ceramic branch gives 62.712 / 62.907 V with two / zero links at 5.063 ns. A missed veto at 50.91 V without C502 reaches 70.356 V at 25 µs and is still rising. End time truncates the exposure. Zero freewheel energy on a timed-out row means freewheel has yet to start.
* In the #7 stress trial, 750 ns of extra rise at 31.5 V increases 25.219642 A to 27.3674 A at 11 µH or 28.1363 A at 8.1 µH. The same L is used for decay. With 50.91 V and 1 µs to veto the respective two / zero link results are 52.916 / 56.844 V and 52.972 / 55.839 V. These are separate IPK and OV timing assumptions. The mixed case pairs the #6 biased 28.466034 A crest with independent 11 µH storage. Neither it nor the half-period stagger proxy (5 µs prior fall at fixed voltage in one winding, simultaneous receiver launch) models actual gate phasing or nonlinear L(i).

## Native detection and fallback

[U501.6](../../electronics/Parts.csv) sees HV_LOCAL. Enabled VINX at pin 4 supplies ramps and a 3 MΩ typical pullup to pin 9. R519 is 68.1 kΩ ±0.1% and C525 is 22 pF to AGND. [TI SNVSAQ6D](../outer-loop/Sources.csv) §§7.5, 8.3.17 and 8.3.10.3 specify 1.15 / 1.185 / 1.22 V rising, typical 100 mV hysteresis, typical 5 µs filtering and restart through SS after OV clears and SS falls below 0.23 V. OVPB is disabled in boost. With ideal VINX = VIN the divider yields 51.760 / 53.388 / 55.018 V. Even a perfect retuned divider that clears 50.10 V at 1.15 V must trip above 53.15 V at 1.22 V. Estimate the subsequent rise from actual propagation and winding energy. Pullup spread, VINX switch drop under ramp loading, pin leakage, temperature and maximum delay are unbounded here.

For OVPA rows start at 50.10 V in equilibrium. Solve pre-veto branch KCL and a first-order divider with τ = (3 MΩ ∥ R519) C525 ≈ 1.465 µs. At the sustained crossing add 5 µs plus the [87 nC gate example](Gate.csv) of 120.35 ns rounded together up to the 2 ns grid. This excludes unknown internal propagation. At 25.22 A each, C502 absent, crossings at 2.200 / 4.445 / 6.670 µs give veto at 7.322 / 9.566 / 11.792 µs and peaks **59.351 / 60.793 / 62.243 V**. With both links the typical and high cases still inject 50.44 A at 25 µs. A short excursion may be ignored entirely. At 27.3674 A and the high corner, zero links gives 63.083 V at 19.525 µs.

## Historical single local comparator trial

The [earlier 315 kΩ / 20 kΩ pickup](Pickup.csv) at 50.25 V needed selected parts to achieve 50.161–50.339 V. Ordinary drift corners failed. The previous single latched guard used **319 kΩ / 20 kΩ with 3.000 V**, nominally 50.85 V. For the `guard` rows, impose that start or an intermediate recognition trial at 51.30 V with 50 ns current rise and no other prebias. The latter is a test point pending actual overdrive, divider dynamics, supply, drift, latch and driver proof. The old 50.81 V recognition assumption does not apply.

| Winding currents A | At 50.85 V, 1 µs, links 2 / 0 | At 51.30 V, 1 µs, links 2 / 0 | At 51.30 V, no bulk, 0.2 / 5 µs |
|---|---|---|---|
| 15 + 2 | 51.473 / 52.021 V | 51.923 / 52.452 V | 52.262 / 53.403 V |
| 15 + 15 | 51.949 / 53.039 V | 52.399 / 53.456 V | 53.130 / 55.084 V |
| 25.22 each | 52.698 / 56.051 V | 53.148 / 56.424 V | 55.930 / 58.915 V |
| 27.3674 each | 52.856 / 56.795 V | 53.306 / 57.160 V | 56.636 / 59.806 V |

The 17 A total case without C502 reaches 52.452 V in the middle column and 53.403 V in the last column. Compare the duration and voltage with exposed part ratings. At 25.22 A each with both links the peak at 450 ns precedes a 1 µs veto. A comparator can limit continued injection. Its propagation delay prevents it from suppressing the first nanosecond-scale peak.

**Former comparator late case.** The [original static screen](https://github.com/streydog-agent/modular-ups/blob/173caf6ef2cdda0e37f24725698e86c03b77c464/electronics/Power/Guard.csv) reaches 51.586 V for the ±25 ppm/K trial. The 16 additional `guard_late` cases start at 51.60 V. Both EN and nFAULT have typical 2 µs filtering. Impose total 3 and 5 µs cessation times for sensitivity only. With both links, the early peak at 450 ns precedes either stop.

| Leg currents A | Both links, either delay | C502 absent, 3 µs | C502 absent, 5 µs |
|---|---:|---:|---:|
| 15 + 2 | 52.223 V | 53.216 V | 53.692 V |
| 15 + 15 | 52.699 V | 54.548 V | 55.365 V |
| 25.22 each | 53.448 V | 57.913 V | 59.174 V |
| 27.3674 each | 53.606 V | 58.717 V | 60.061 V |

These are imposed stress cases. Neither a guaranteed maximum delay nor a qualified voltage limit follows. Resolve installed inductance, commutation, permitted current and duration before accepting the cut.

**First edge from normal voltage.** Start instead at 50.10 V, impose a 10 ns rise and grant ideal instantaneous recognition at 51.30 V. The `guard_edge` cases use a separate adaptive solution through the rise. Differentiating KCL gives HV_LOCAL from the imposed current derivative plus the sum of (capacitor voltage + ESR drop) / ESL, all divided by the sum of reciprocal ESL. Record the trial pickup time, first crest and branch currents there. Then compare the full replay with a hypothetical veto 200 ns from pickup rounded up to the 2 ns mesh. A real pickup may miss the pulse entirely.

With 25.22 A each, both links and **no added neck**, pickup would occur at 0.939 ns. The first crest is 53.673 V at 5.062 ns. C502 takes just 0.201 A there, each hybrid 0.798 A and the ceramic bank 23.896 A. Adding 1 nH raises the first crest to 59.422 V intact or 59.617 V without C502. Even 15 A each and both links then give 55.644 V. Across 88 full replays the maximum absolute mesh difference was 4.953 mV, KCL residual below 0.153 pA and local and freewheel energy residuals below 0.000096 and 0.000004 nJ.

A failed pickup, SYS5 absent or high with gate bias live, or stuck drive still needs independent fail-off and physical source interruption. No dedicated rail or automatic restart credit. Verify latched gate inhibition through loss and return of every rail. The local stop cannot clear a replenished short. Keep the head trip, signed pack cut and isolated-store access proof separate.

## Voltage and storage handoff

| Node | Existing screen and first missing evidence |
|---|---|
| HV_LOCAL, CAP_P | 50.10 V normal study maximum. C502 and C554/555 80 V, direct ceramics 100 V. U501 VIN/VINX 85 V recommended HV maximum, 95 V absolute, 100 V for 50 ns per TI §§7.1–7.3. Loss of both hybrids and C502 at 25.22 A gives 87.087 V in this unclamped model. Check actual terminal voltages, hot life, divider and pickup limits. An isolated C502 can retain charge. |
| SW1/2 and LEG_H | Q502/503/602/603 100 V, D503 100 V blocking. TI SW positive absolute 95 V or 100 V for 20 ns, HB−SW 14 V absolute. D502/602 54 V standoff gives no clamp guarantee. Require local loop, dynamic forward recovery, signed gate stress and open-D503 tests before changing D507. |
| D504, branch, head | D504 100 V blocking, branch switches 100 V and fuse links 125 VDC per #46. K501, holders, D90008/9 and interruption still open. Head bank 80 V, Cincon input 9–75 V, NTS-450 project curve 42–66 V subject to suffix and temperature. Recompute connected export, selector and inverter terminal response independently. |

[#47](../ripple/README.md) should retain both input hybrids, two direct 31.36 µF / 53 mΩ / 15 nH output survivors and 6 µF / 2 mΩ / 0.5 nH effective ceramic trial. C502 at 557.6 µF has 31.25 mΩ / 60 nH through two links or 36.5 mΩ / 65 nH through one. Either common post break removes it. At 50.91 V the 50.44 A cubic 10 ns launch has maximum slope 7.566 A/ns. Each additional nH of shared inductance contributes 7.566 V at that instantaneous slope in the lumped model. The allowable inductance depends on actual device stress and coincident node voltage. Extract shared and mutual impedances. One surviving hybrid sees 49.065 A pulse crest at 25.22 A per winding without C502. Its earlier 3.286 A equivalent steady ripple already exceeds 2.8 A at 125 °C and 100 kHz. Require shutdown on loss, pulse data and new per-device spectra. Do not equate pulse crest with RMS.

Preserve the [alternative](Alternatives.csv) cases A2 455 and A3 477. Recalculate #5 leakage from actual paths. No new parts or savings booked. Actual PWM polarity and stagger, saturation, biased C(V), complete peak duration and individual current spectra, switch SOA and reverse charge remain open for #6/#7/#47. #14/#49 own rail fault inhibition, #51 interruption and #98 schematic disposition. [Release gates](../../docs/Signoff.csv) remain open.
