# #18 · Mixed chains and reproducible power review

**HOLD.** Offline proposal against repository input `876dc5e9ac5a9cff747ad632e049e5878e8400f1`. No qualified current profile, confirmed physical shutdown, purchasing, enabled image, energy or independent signoff. The [release gates](../../engineering/GATES.md) remain controlling. The results support design review for one through sixteen positions. The 240 W source and 450 W compact inverter are goals.

## Reproduce all fourteen studies

From the repository root, with Python, NumPy, SciPy, jsonschema and a C11 compiler named cc, run

```sh
python3 -B studies/coupled-validation/run.py --check
```

Tested on Linux with Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, jsonschema 4.26.0 and GCC 14.2.0. The runner forces one OpenBLAS thread. It recomputes each table in memory and compares the checked-in text. The C comparison builds a temporary host-only program. Omit `--check` to regenerate only these studies. For a subset append directory names in the order used by [run.py](run.py), for example `--check local-ovp reservoir-ripple`. Later stages read the saved earlier CSVs. Full regeneration is required after an input change. Rounding is for reports only. Small floating-point differences across stacks need numerical reconciliation. Sources and executable assumptions are listed next to each table. All input evidence stays read-only.

| Owner issue | Deliverable and adverse finding |
|---|---|
| [#2](../current-envelope/) | Versioned synthetic profiles compared with the C receiver. No battery data can qualify a profile |
| [#5](../input-protection/) | Disconnect, precharge and fault duty. Pack interruption and hot paths unproved |
| [#6](../boost-stage/) | Controller, bootstrap, switching and integrated margins. Open sense and commutation not contained |
| [#7](../trip-accuracy/) | Signed and dynamic pickups. Fast step defeats slow trip |
| [#8](../branch-interruption/) | Dual-ended capacitor fault and latching isolation. Fuse clearing unresolved |
| [#9](../bank-states/) | Conduction states, 181.5616 mF oversize and leakage conflicts |
| [#12](../thermal-design/) | Loss and thermal sensitivity. 5 CFM insufficient at combined stress |
| [#44](../shunt-interfaces/) | Shunt contracts, drawing and alternate. R501 nameplate shortfall |
| [#45](../winding/) | Hot magnetic and pickup sweep. No verified biased saturation curve |
| [#46](../local-ovp/) | Earlier local clamp and separate interruption. 104 mV cutoff-only margin under explicit unproved prerequisites |
| [#47](../reservoir-ripple/) | Periodic D504 blocking, individual capacitor currents, damping and nuisance trips |
| [#50](../outer-loop/) | Sampled feedback and line-step sensitivity. Saturation and delayed command failures |
| [#51](../loss-timing/) | Separate source-first and load-first budgets. Head ESR can defeat rejection |

## #18 · Coupled checks

[Model](chain.py) · [Mixed operating points](Mixed.csv) · [Every single loss](Removal.csv)

Use 1, 3, 14 and 16 positions, forward and reverse order, and retain each slot after one loss. The three posts are 24/18/12 V. Longer rosters use two 12 V sources and the rest 24 V. Synthetic winding means vary by position from 7.5–8 A at 88% conversion. Rbranch varies with post and position. Battery links vary from 10–85 mΩ, 0.5–4.5 µH with 376–517 µF filters and 5 mΩ ESR. Use 32 mF compact, 120 mF expanded, 20 nH total C502 path, 12 mΩ external, 656 µF polymer at 4 mΩ and spread ceramics from #47. Demand matches available DC at the test point. This creates control stress beyond some inverter ratings. Empty single-slot chains appear in the transient check only. Loss rows in Mixed are **hypothetical rebalanced equilibria**. The actual response is shutdown and lockout.

At 160 logarithmic frequencies from 1 Hz to half carrier, apply [the inner-loop high-delay transfer](../../consolidation/limits/reservoir/stability.py) to the ladder and compare converter input ratios, loaded head impedance against a 120 µs first-order negative load and the smallest singular value of I+Zpassive·Ysource. Across the 296 probes the smallest singular value is 0.961 and peak input and load ratios 0.348 and 0.800. These continuous-conduction probes cannot validate a blocked diode, saturation or delayed DC regulation. Independently linearize the slow 1 kHz regulator at the same mean currents and resistance matrix. Report sampled poles, return margin and 3% step minimum. Use #50 for coherent line ripple, delay, sharing limits, the 20% overload and frozen controls.

| Carrier / fault sensitivity | Delay probe | Min phase margin | C502 equivalent max | Branch crest max | D504 blocking probes |
|---|---:|---:|---:|---:|---:|
| 100 kHz fixed slots | 1 ms | 67.25° | 4.37 A | 5.18 A | 0 |
| 110 kHz alternate ±0.02 cycle skew | 2 ms | 62.33° | 4.32 A | 5.29 A | 0 |
| 67.5 kHz clock dip | 12 ms | 12.42° | 4.44 A | 5.40 A | 0 |
| 90 kHz adverse free phases | 4 ms | 52.43° | 4.81 A | 4.96 A | 61 |

Carrier and latency are paired stress probes, without asserting a causal relationship. 110 kHz can exceed the [estimated lock range](../../consolidation/boost/). Free and missing-clock cases are faults even where the slow model is stable. Fixed phase fractions are rounded to 1/1000 of a period, independent of removed sources. Each periodic solve uses 256 points for screening, compared with the finer #47 checks in three-source cases. Max branch RMS 3.608 A, hottest ceramic 0.816 A and C524 8.77 mA are probes. A diode flag invalidates the associated CCM control inference. No beat cancellation or hardware ride-through credit. The models share test points but are separate time scales. They do not jointly integrate a switching converter, asynchronous drifting clocks, packet handoff, contact arc and inverter control.

The 68 single-loss cases at 47.52 V initial, 5.53 mΩ ESR and 1 ms load stop give a minimum 46.100 V with all outputs immediately off. A 16-position forward case leaves only 100 mV for additional uncertainty. [Head release](../loss-timing/) uses a separate fast rectangular energy sensitivity, producing as much as 54.77 V including far-tap allowance, even with a brake. This case fails. Simultaneous crest and ESR requirements, actual branch current extinction and local clamps must resolve that gap. No bus service may depend on the nominal PI settling time.

## Evidence plan

1. At #28 after separate authorization, identify incremental battery, EMI filter, control and inverter impedances at each operating point, thermal extreme, DC bias and slot. Record synchronized current and differential voltage with phase-calibrated channels. Compare injected multiport transfer responses and singular values, including crossover. Check below 1 Hz separately. Reopen on a new crossover, poles outside unity, PM <45°, sampled return <0.5, unexpected D504 blocking or disagreement with measured current limits.
2. At #31 record all station means, branch RMS and positive/negative peaks, C502, each MLCC, load and HF crest for reorders, tap resistance, duty saturation, phase skew and loss. Validate every command transition with independently measured sag, thermal and actuator evidence. Unknown limits deny admission. Require fixed cold slots and complete inhibition after lost clock.
3. At #32 characterize both causal orders, each missing battery, broken trunk segment, stuck drive, failed brake and dead guard supply. Compare actual extinction at 100 µs and 1 ms separately from the 2 µs local cutoff, including residual injection after gates stop. Reject unbounded supply, failed proof, false reset, 46–50 V controlled-window violation, 52.5 V local excess or any exceeded part limit. Require separate independent review before changing any stage.

## Joint envelope for the next design review

[Envelope.csv](Envelope.csv) adds 5,544 simultaneous probes in 72 hardware and operating corners. Use **three equal sources** with the original 0/333/667 slots at 100 kHz, a synthetic DC load with 120 Hz pulsation, the same 20 nH damped network, and 78.06/168.06 mΩ branch paths from the clean/worn component budget. Sweep loaded post, mean head 47.7, 47.8 or 48 V, and 5 or 7 CFM per 35 °C effective inlet. These are study points. Do not change the control target on this evidence.

For each of 4.0–11.6 A in 0.1 A steps solve the component loss balance, use actual output/winding ratio as duty in the 512-point nonlinear network, and deduct any excess bypass, damper and branch ripple heat over the assumed loss floors. Report the highest passing probe and why the next one fails. A failed low witness identifies an entirely unsuccessful grid, with zero valid points. A grid point does not guarantee every intermediate current or a safe endpoint. Check the following concurrently.

* Reserve 0.1 A for tracking against nominal command reach and the adverse overcurrent probes rounded downward. Reject R501 heating above 0.7 W and D504 blocking. Compare C502 with the 11.2 A extrapolation. These are prerequisites only.
* Keep the local peak below earliest #46 pickup after adding 100 mV sense error, 120 mV assumed head drift and 20 mV convergence allowance. This last allowance comes from the three-source #47 grid comparison, not a hardware accuracy guarantee. Any terminal transient above the separate 650 mV fault allowance invalidates the cutoff result for all rows.
* Reserve 3 K on case, winding, seam, relay, can, jaw and switching hot-spot targets. Include the separate 64 A two-pole seam heat stress even though the synthetic three-source load draws less. Report the largest temperature excess. Negative means thermal room. Temperature transfer functions, hold-up and carrier bounds still need validation together.

At a 47.7 V head, clean contacts and 7 CFM the 24 V and 28 V rows reach **202.47 W** and **227.33 W** respectively. At 48 V, 24 V post and the same cooling, early OVP excludes the next point above 181.16 W. That value is a scenario result only. The sole configuration reaching the 240 W goal on this grid uses 31.5 V loaded, 47.7 V head, 7 CFM and clean joints. The first goal witness needs 8.6 A boost plus 0.279 A of auxiliary draw for 241.22 W, with 59 mV nuisance margin and 0.49 K thermal room. There is no positive allowance for battery recovery above the 31.5 V upper input boundary. Three times this synthetic load exceeds the compact inverter case. Do not infer an available setting. The 47.7 V proposal also needs new #50/#51 regulation, hold-up and startup evidence. The test does not credit a measured battery, voltage recovery profile, branch pulse or hot-fuse rating, device life, fitted protection, or parasitic and sensor bounds. These omissions keep **every row ineligible**. Optional per-pack reductions apply through #2 after all other conditions are met.
