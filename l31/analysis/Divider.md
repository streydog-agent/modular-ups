# Divider loading and protection timing

The installed [drain budget](../electrical/verification/divider_budget.csv) includes additional permanent bleeds omitted from this divider-only sensitivity. The final known upgrade draw at sixteen positions is 0.672 mA, leaving approximately 328 µA for all remaining leakage.

**Keep precharge inhibited.** The proposed 2 MΩ divider brings the divider contribution below the 1 mA allocation for all four chain lengths. At 16 stations, about **456 µA** remains for the entire bank and other paths before uncertainty in those loads. A 100 pF sense node can consume more than the entire 10 µs local shutdown target. A09 and A10 need a joint review of leakage, sensing accuracy and fault response.

Run `python3 -B dividers.py` here to regenerate [432 cases](Divider.csv) using the standard library. The [original review](../review/Independent.md) records the 200 kΩ baseline. This study compares hypothetical 1/20 ladders of 95 + 95 + 10 kΩ and 950 + 950 + 100 kΩ. It assumes two continuously connected tap ladders per housing and two additional ladders at the selected source. Empty housings still count. Reconcile the actual fit, control states and auxiliary paths before using this allocation.

## Drain and timing are separate tests

The first two numerical columns use only nominal dividers at 32 V. Remaining columns assume 2 MΩ, worst loading at −0.1% resistance, an illustrative 0.4 mA aggregate additional drain, 180 mF reachable, no fixed diode drop and all bleeds open. The 180 mF case stresses the reachable limit independently of each bank's allowed range.

| Housings | 200 kΩ divider mA | 2 MΩ divider mA | Total mA | Remaining µA to 1 mA | Margin at 31.9 s, mV | Hold complete, s |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.640 | 0.064 | 0.464 | 536 | 56.71 | 24.73 |
| 3 | 1.279 | 0.128 | 0.528 | 472 | 55.29 | 24.81 |
| 14 | 4.784 | 0.480 | 0.880 | 120 | 47.49 | 25.31 |
| 16 | 5.420 | 0.544 | 0.944 | 56 | 46.07 | 25.40 |

At 16 stations the nominal 48 V loss of the 32 through-connected dividers drops from 369 to 36.9 mW. The following cases show why timing alone cannot authorize closure.

- One 22 kΩ bleed remaining closed with the 0.4 mA drain gives 2.396 mA and completes in 28.71 s. Require positive open proof regardless. Two closed bleeds raise the final residual to 85.42 mV and defeat guaranteed completion.
- With 2.4 mA other drain, the 31.9 s residual is 76.35 mV. Raising the independent meter error bound from 10 to 15 mV changes the completion estimate from 31.43 to 37.74 s. Both cases exceed the current allocation.
- Applying [Nichicon's](README.md) 2.21 mA rated leakage limit to just one can leaves only 5.88 mV timing margin and violates the current allocation. Six or twenty such drains prevent convergence. Rated leakage after five minutes at 80 V and 20 °C cannot predict the first 32 s. Measure all drains over voltage, temperature, aging and time.

## Calculation and limits

For N stations use R = 22.22 Ω, ladder resistance L, shunt conductance G = (2N + 2)/L + closed bleeds/22 kΩ, other current I and fixed downstream diode drop D. Only the LV ladder sits above D. The remaining ladders see the common capacitor voltage. Use A = input voltage − D. The equilibrium current is (AG + D/L + I)/(1 + RG). Series residual decays exponentially from A to R times that current with time constant RC/(1 + RG). The CSV sweeps 50, 160 and 180 mF. Positive D and 12 V rows are sensitivities. Real diode curves, separate local storage, transient bias, reverse paths and contact timing require a distributed model.

[Rev D §11](../../references/Battery_Module_Design_RevD.md) limits the indicated magnitude plus uncertainty to 98.01 mV at 21.78 Ω minimum. Reserving 10 mV each for positive indication error and the uncertainty guard gives a guaranteed true limit of 78.01 mV. Subtract residual at 31.9 s to allow the full 100 ms hold. Infinity means the bound cannot be reached. Keep the independent differential monitor and HV convergence checks.

## Protection tradeoff

The source resistance seen by the buffer rises from 9.5 to 95 kΩ. At 2 MΩ and ±0.1% independent resistor tolerance, opposite high and low arm errors plus 1 nA input leakage yield a 98.9 mV rail error bound at 51 V. At ±0.01% this falls to 11.6 mV. Leakage alone at 10 nA costs up to 19.0 mV. Add temperature drift, contamination, clamps, references, offset, ground error and noise. The loading and ratio calculations use separate adverse corners.

For an illustrative 48 to 52 V step with a 51 V threshold, ±0.1% and 1 nA, the latest static trip is 51.099 V. A single input pole gives 1.42 µs crossing delay at 10 pF and 14.17 µs at 100 pF. Even spending the full 10 µs would allow only about 71 pF for this step. Comparator, latch and gate delays need part of that time. Smaller overdrive can delay crossing further. Keep slow filtering after a fast, low-leakage buffer. Verify the entire protection path with extracted capacitance, ramp and step faults, and unpowered bias before selecting components.
