# #7 · Current pickup, arrest and calibration

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](accuracy.py)

**Leave R8405, R8408, R535, R546 and JP602 open.** The [threshold trials](Thresholds.csv) grant no fitted settings. [Reverse](Reverse.csv) and [clearance](Clearance.csv) show why pickup alone is inadequate. The script recomputes all eight [baseline divider fits](../../consolidation/limits/Sensitivity.csv) and 108 [goal current and ripple rows](../../consolidation/limits/Goal.csv), rejects unproved pack receipts and reproduces word 247/1000 only for the synthetic 7 A case.

| Sensor and sign | Path and response | Consequence |
|---|---|---|
| R8400, 2 mΩ discharge positive | TP8401/2 → R8401/2 → U8401 gain 50 → R8404/C8404, nominal 1 ms → U8211B fixed and U531 programmable | 0.1 V/A nominal. Both use POST_AVG. Unidirectional, cannot prove absence of reverse. |
| R501, 5 mΩ CSB positive during boost | Separate pad 1/4 taps via R8210/11 → U8210 gain 20 → U8211A fast and R8407/C8407 → U8403 slow | 0.1 V/A nominal. [Broad sensitivity](../../consolidation/aux/Trip.csv) spans 11.173–18.119 A. Complete isolation timing is independent of detection. |
| R502, 2 mΩ positive toward tee | TP1203/2 → R530/531 → U505 gain 100, 0.25 V bias → U530 and U539, also divided by four to U535 and U536 | 0.2 V/A before RMS input divider. U539 reverse magnitude 0.681–0.823 A on baseline errors. U535 is an RMS estimator. U531 no longer measures watts. |

Use [physical terminal mapping](../shunt-interfaces/), [pin checks](../../consolidation/limits/output/Path.csv) and [device references](../../l32/protection/Sources.csv). U538, U634 and U537 combine failures. U534 stores them. Require a separate hardware drive kill, external battery and auxiliary cutoff and branch isolation via TP1204. Prove latch retention through lost reference and both bias collapses. Shared shunt, ground, comparator supply, reference, Kelvin short or forced output can blind multiple paths. Treat correlated offsets algebraically, e.g. the same 2.5 V error controls both bias and reverse divider. Never use root-sum-square for worst-case shared errors.

## Error and time

[settings.py](../../consolidation/limits/settings.py) uses ±0.1% reference, ±0.05% effective divider ratios, ±2.25% installed shunt-plus-amplifier gain, 3.5 mV offsets, 10 mV U8211B or 7 mV other comparator errors, residual 5 mV where applicable. RMS has a separate 5.5% allowance. Boost uses ±1.3% on R501, ±0.1% amplifier and 0–0.5 mΩ force pickup. Require all installed errors including aging and covariance inside those envelopes. At 100 °C the 2 mΩ device alone can contribute 2.375% before aging. The baseline assumptions are therefore conditional on screening or compensation.

For the additional trials reserve 20 mV overdrive divided by conservative gain plus an upward slew times assumed effective lag (1.312 ms post and boost, 16.1 ms RMS and 5 µs crest). The latter two lags are sensitivities. No guaranteed transient response or frequency-independent gain is available. At 50 A/s, 11.97 A assumed boost bound gives a 12.1 kΩ trial and early 10.002 A, too low for the 24 V goal. A hypothetical 8 A RMS allowance gives just 0.135 A nuisance room in the 12 nH damped subset. A 500 A/s slew defeats that RMS fit. At 1 A/µs and 5 nH, a 2 mΩ element contributes 2.5 A apparent current before compensation. Negative early results mean lost discrimination. The [pack transient](../../consolidation/limits/pack/Steps.csv) explicitly allows immediate cap violations on steps. Deny loads without validated ramp, cold-start or independent step limiting.

## Proposed #26 and #28 evidence

1. Independently record serial, jumper state, resistor lot, mounting, thermal history, polarity and firmware identity. Check every open and shorted sense lead, each added force pickup, disconnected ground and every absent reference before admitting data.
2. In a separately approved contained fixture compare traceable four-terminal DC injection at zero and both signs across the temperature range. Bound residual per device with ratiometric and independent references, covariance, quantization and calibration expiry. Sweep reference load, common mode, gain and overdrive independently.
3. Characterize actual winding and branch carrier, skew, missing slot, 120 Hz, high crest factor and transients through the installed leads. Sweep C530 trim and Kelvin compensation. Compare U535 output with true integrated RMS across windows, record bandwidth loss, gain compression, under-reading and settling. Verify instantaneous reverse as well as sustained leakage.
4. Log earliest pickup, latest sustained overdrive, stop latency, residual rise, actual nontrip limit and physical extinction. Reverse the stimulus, stall readback, hold clear and remove bias. Reject missing evidence, pickup outside the budget, an obsolete pack word, rail saturation, exceeded crest, failed isolation or autonomous recovery. No threshold may be selected from a fuse rating or the 240 W goal.
