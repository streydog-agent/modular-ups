# #50 · Sampled head-voltage regulator

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](loop.py)

**Candidate for controller review.** A 1 kHz aggregate PI correction with a 120 Hz notch stabilizes the reduced, unsaturated small-signal model for 1–2 ms command latency. Saturation and long transport delay still defeat regulation. An unqualified or disconnected source cannot enter the dispatch set. No closed-loop hardware exists in this study.

[Poles and return](Poles.csv) · [Quantized steps](Step.csv) · [Trace](Trace.csv) · [Line cycles and individual limits](Handoff.csv) · [Line samples](Line.csv)

## Equilibrium and signs

Positive branch current exports to the 48 V head. A positive test current raises head voltage, which must reduce export. A constant-power sink has negative incremental admittance −P/V². The [frozen-command model](../../consolidation/limits/reservoir/stability.py) gives DC load-to-source damping ratios 1.014–1.034 for the 374 positive synchronized rows. The reproduced 665.5 W case is 1.026293 with **7.400 mS missing**. At 1 Hz through half the switching frequency, input ratios below unity do not exclude a slower growing pole. Exclude open or reversing D504 from this linearization.

For the sampled model let x be ΔVhead, y the individual ΔIexport vector, z the incremental inverter current and u an aggregate requested change in exported A. Form the branch-plus-trunk resistance matrix R from [the ladder](../reservoir-ripple/) with heterogeneous series terms. Compute each nominal HV = 48.6 + R·I. Let g = I/HV elementwise and M = (identity + diag(g)R)⁻¹. Use

```text
C dx/dt      = sum(y) − z
τi dyi/dt    = [M·(w × gain)]i u − [M·g]i x − yi
τload dz/dt  = −sum(I) x / 48 − z + demand step
```

Weights w = I/sum(I). One- and three-source probes use 24/18/12 V posts at 8 A and 88% net conversion, 25/70/100 mΩ branch terms, 32 and 50 mF. Source lags vary with slot from 0.09–0.72 ms in the full model. Test gain multiplier 1 ±13% with additional ±2.5% spatial variation, load poles at 0.12, 0.7 and 4 ms. These hypotheses need measured impedances. Exact zero-order-hold discretization by augmented matrix exponential, PI, filter states and integer delay queue provide closed-loop poles. A second check evaluates the plant resolvent on z = exp(j2πfT), 900 frequencies from 0.01 to 499 Hz, cross-checking the eigensolution against direct solves. Require all poles inside unity, phase margin ≥45° and sampled |1+L| ≥0.5 (sensitivity ≤2 on that grid). These design margins reserve phase and disturbance rejection for model error. They cannot guarantee robustness to other plants or multiple crossings.

## Controller interface for #17, #18 and #52

* Acquire isolated V_HEAD at 2 kHz. Dispatch at 1 kHz with ≤2 ms total age including complete conversion, arbitration, computation and station update. Proposed 12-bit 3.3 V, divide by 20, 16.11 mV per code, calibrated about 48 V. Latest sample in the model, ideal zero calibration. Bound anti-alias filter, gain, offset, rail drift, missed codes and clock skew separately. Independently inhibit on missed sequence or rail proof. No extrapolation through stale data.
* For the 1 ms period T, use r=0.85, c=cos(2π·120T), G=(1−2rc+r²)/(2−2c). Filter e = 48 − V_HEAD using G(1−2c z⁻¹+z⁻²)/(1−2rc z⁻¹+r²z⁻²). Implement transposed direct form II as in the model. The notch protects against chasing line ripple. Check drifting frequency and non-sinusoidal appliance current.
* Set Kp=2.5 A/V and Ki=35 A/(V·s), both scaled by verified Chead/32 mF. At each tick add Kp·e_filtered plus integral to independently scheduled feedforward. Increment memory by Ki T e_filtered only if the error would not deepen aggregate saturation. Bound complete commands, including prior held values, to verified per-pack, branch, slew, temperature and aggregate limits. Convert export through measured efficiency and loaded post bounds, round down and recheck using [host envelope](../current-envelope/). A command update must pass old/new overlap and proof checks before handoff.
* Initialize filter memory to a settled error, integrator to current correction minus proportional term. Handoff only from independently verified precharge and matching command/roster. The model starts from exact equilibrium. Reallocate only on an intact healthy chain with separately proven available headroom. A source loss or protection event clears demand, latches stop and discards the integrator. No survivor pickup, hot enrolment or automatic recovery.

The sampled single/three-source tests give minimum 62.80° and 0.746 return through 2 ms. At 12 ms the minimum is 12.42°. At 25 ms the worst pole reaches 1.0157. Frozen poles exceed one. In a separate line test, integrate every 50 µs with per-source lags and nonlinear constant-power load, coherent 120 Hz pulsation and an added 3% or 20% demand at 40 ms. Stress headroom of 8–16% per source, including one already at its own limit. Compare plain PI with the notch and intact-only redistribution. All +3% rows stay in 46–50 V over 180 ms. The 16-source case can fall below 47 V and leave little local carrier margin. A single saturated source cannot regulate a positive increment. The +20% cases include hard undervoltage failures. A short trace inside 46–50 V does not establish the tighter settled ±1% requirement. No current or inverter rating follows. Reconcile fixed slots, unlocked phases and disabled conduction in [the coupled check](../coupled-validation/).
