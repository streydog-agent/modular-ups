# #51 · Removal and rejection timing

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](timing.py)

**Two separate stop paths.** A head demand stop within 1 ms passes the compact energy probe. A 100 µs source stop by itself does not ensure a safe head voltage during run-on. [Independent local overvoltage protection](../local-ovp/) has a much tighter physical cutoff budget.

[Demand loss of supply](Demand.csv) · [Load rejection](Reject.csv) · [Head traces](Bus.csv) · [Timing-independent ESR allowance](HeadPaths.csv)

## Source or trunk opens first

The [reference rows](../../consolidation/limits/reservoir/Removal.csv) use 47.52 V initially, 32 mF, 5.53 mΩ and 665.5 W. Recompute first crossing by refining 10 µs samples using d·t + 2×562.5 |sin(ωt/2)|/ω, ω=2π·120, d the lost mean W. Subtract ESR times (d+562.5)/46 from the remaining ideal voltage. Obtain **3.28 ms** for one equal lost source with unaltered survivors and **1.73 ms** all off. The longer number cannot be used for the required stop.

Then sweep 48 AC phases, 5 µs samples, 32 and 50 mF, 2 and 5.53 mΩ, three starting voltages, both orders of 240, 221.5 and 204 W, every omission. Survivors continue at prior mean only until drive cutoff at 100 µs. Also remove all immediately to bound a trunk break without capacitor support. The lowest sampled 1 ms all-off result is 46.567 V. At 2 or 3 ms some cases fail. ESR deduction pessimistically uses maximum load current while the ideal voltage remains above 46 V. Below it, values only flag failure. No free phase averaging, current boost or recovery allowed.

## Load opens first

Conservatively put each maximum local store above initial head voltage plus 81.6 µH at 27 A and 1 µF at 32 V into the head. Add continued drive n×240 W capped at the independent 2,944 W system constraint. Repeat a 100 µs rectangular release of stored energy with 2 µs integration, and compare selected 1 µs refinements. A provisional 0.75 Ω head brake asserts after 20 µs at 48.9 V and releases at 48.4 V per [DC review](../../engineering/DC.md). Ignore beneficial ESR while braking. Track brake joules and +0.2 V tap allowance. At 48.48 V, 3 sources, 5.53 mΩ and 100 µs drive the capacitor-only result is 49.032 V, yet the rectangular release plus ESR and tap rise reaches **50.253 V** with brake. Many-source rectangular peaks imply very high current. The assumed width is a sensitivity. No measured discharge waveform or worst-case bound exists.

[HeadPaths](HeadPaths.csv) separately sums the full residual energy and simultaneous maximum branch pulse drop without brake credit. For a *verified* 12 A crest per branch, 48.48 V launch and 100 µs run-on, 3 sources give 49.431 V at 5.53 mΩ. Sixteen at 120 mF give 50.510 V. The latter would require ≤2.873 mΩ head ESR, lower actual energy/crest, or proven diversion. Clipped command alone cannot bound the pulse. Include distributed inductance, switching spikes, brake delay and sensor error before any use. A stuck brake or prolonged source feed cannot be certified from a pulse-energy rating.

## Fault chain for #14, #18 and #32

| Onset | Proposed allocation through actual current extinction | Deny credit when |
|---|---|---|
| Missing pack, pilot, open trunk or through return | 100 µs detect + 100 µs independent isolated stop + 600 µs electronic demand interruption + 200 µs uncertainty = 1 ms | Physical demand remains, CAN-only detection, contact release substituted or another feed bridges open pole |
| Load loss or lost clock | 30 µs detect + 20 µs direct signaling + 30 µs gate suppression + 20 µs reserve = 100 µs | Any drive continues. Capture actual output current through final rectification and dump |
| Local voltage threshold | Independent 2 µs dump and cutoff budget from #46 | Head unreachable, dump stuck, threshold late or rail lost without proven cutoff |
| Stuck actuator | Trip second channel, retain latches, verify current/pole state and trapped voltage independently | Stop cannot be proved. Timing sensitivity at 4 ms is a failure, no indefinite-feed bound |

[Logic simulations](../../consolidation/phase/Incidents.csv) reach 27.095 µs for stalled XO. They leave only 2.905 µs in the detection allocation, with no proof of physical interruption. Retain independent proof supplies, force both run carriers off and lock all isolated segments. Require manual cold restart only after current, contact, thermal and voltage proof. With separately approved containment, capture P1–P4, clock, stop signals, every tap, gate currents, brake and load synchronously from before onset through discharge. Fail on late extinction, violation of 46–50 V during controlled delivery or a local overshoot. Characterize every lost position and both plug orders. No loss response may move phase slots.
