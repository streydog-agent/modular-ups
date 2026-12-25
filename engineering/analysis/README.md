# Electrical screens for the nine-card study

The [baseline](../BASELINE.md) fixes the battery limit at 10 A. All permissions remain zero. These are calculations using candidate values. No switching hardware, inverter impedance, gate delay, line waveform or component temperature was measured.

## Cold dispatch and loop study

[Dispatch.csv](Dispatch.csv) tests seven source orders, the intact chain and every single loss at each of ten setting values. H, M and L refer to loaded lower bounds of 24, 18 and 12 V. Use 0.4 mΩ per segment and at the head, 10 mV path uncertainty and 88% net delivery. A loss always means shutdown. The 740 rows evaluate subsequent cold sessions. Unused positions still carry the through path. Zero at one position assumes proven isolation.

[Poles.csv](Poles.csv) has 219 averaged, small-signal operating points. Each surviving roster starts at its highest projected step and drops to a lower step if equal commanded currents would exceed the scheduled cap. Loss of the only source has no equilibrium and receives no pole calculation. Use the [L3.2 plant](../../l32/checks/modes.py), including battery polarization, filter, constant-power load and command latency. Cases include locked and free spread with 1 ms delay and stressed LC loading with 2 ms. The state and impedance formulations agree at 7, 178, 2300 and 14000 Hz. The largest sampled pole magnitude is **0.991074**. See also the [earlier crossover study](../../l32/checks/Stability.csv). Pole location at feasible equilibria does not prove stability through a trip, BMS disconnect, current saturation or PLL acquisition.

[Ripple.csv](Ripple.csv) uses a different stress. All remaining sources reach their local upper bounds simultaneously at 94% delivery, 46 V and 90 kHz, including combinations above the allowed head dispatch. Each loss removes one injection while retaining its clock slot. The 14-source stride is five. Other lengths use one. Test a nominal slot pattern and alternating ±257 ns total skew perturbations, plus an arbitrary-phase envelope. Harmonics use a 512-point grid, the existing 50 ns edge, 54.4 µH and either 33/70 or 95/100 mΩ can/branch impedances. The heavier capacitor gets 52% of the calculated electrolytic pair current.

| Clock | Positive-current cases | Highest branch crest / RMS in those cases | Highest single-can RMS |
|---|---|---|---|
| Fixed slots including skew | 438 of 438 | 6.548 / 4.639 A | 2.360 A |
| Arbitrary phase bound | 112 of 146 | 7.084 / 4.948 A | 2.463 A |

Thirty of the 112 valid free-phase envelopes exceed the earliest sensed RMS trip. Another 34 free-phase rows fail the positive diode-current assumption. Those need a nonlinear model. The least fixed-slot sensed RMS margin is only 12 mA. Do not use cancellation for protection sizing. The instantaneous envelopes leave no permission to continue running after lost synchronization. [Guard.csv](Guard.csv) independently forces 208, 216, 235 and 240 W at 46–50 V, including the cold ESR case. See [protection calculations](../Protection.md) for the distinction between forced output and input scheduling.

## Propagation and power loss

[InstalledLine.csv](InstalledLine.csv) follows the [peer review](../Review.md) with unequal segments. Approximate 222.1 mm to the first tap, 222.7 mm between taps and 111.1 mm at the tail. Include 25% added length as a second sensitivity. Repeat all terminated 108/120/132 Ω, 4/12/24 pF and 19/74 Ω driver cases at 12.5 ps time steps. Wave delays are rounded to the nearest time step. The early −200 mV to late +200 mV interval stayed within 15 ns in 36/36 three-station cases, worst 6.063 ns. All 36 fourteen-station and all 36 sixteen-station cases exceeded it, up to 36.25 and 41.70 ns respectively. **Withhold expansion timing credit.** Measure actual threshold spread, isolation delay, wire lengths, supply drop and gate jitter. Revisit line loading or segmentation before treating the large kit as viable.

[Banks.csv](Banks.csv) enumerates compact, additional, combined and isolated reservoir groups, including trapped segments. It assumes screened bank maxima of 50 and 160 mF. See [DC review](../DC.md) for the failing unscreened case, leakage, precharge, discharge and contact tests. The [hold-up](../../l32/checks/Bus.csv) and [brake](../../l32/checks/Rejection.csv) studies still require physical cutoff, residual injection and surge tests.
