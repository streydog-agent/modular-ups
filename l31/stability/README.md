# L3.1 loop stability and full-load ripple

Start with [the six-page review](Loop_review.pdf). This offline engineering study follows Rev D and the L3.1 48 V battery system at commit `648276c`. It changes no component, schematic, controller setting or operating limit. The candidate inverter input impedances, source sense filters, command delays and wiring parasitics are unmeasured. All power releases remain on hold.

## Decision

The proposed common PI is viable against a simple constant-power load when matched to the bank. Actual interconnection stability remains open. The highest-value work is to measure inverter input impedance at operating power, resolve the current-sense dynamics and check the high-mean ripple crest against brake pickup. Use the 3 kHz current-loop candidate, separate bank gains and 120 Hz rejection as comparison points. Preserve independent fault paths. There is no synchronization credit in the calculations.

| Reading order | What to look for |
|---|---|
| [M11, harness and sampled supervisor](control/README.md) | TI loop equations, gain and phase margin, battery-side impedance, gain schedule, exact hold, sampled resonance check and clipped periodic waveforms |
| [BUS48 Middlebrook study](port/README.md) | Complex source and load impedances with load sensing, winding counts, inverter resonance examples and uncompensated 120 Hz power demand |
| [Switching study](switching/README.md) | Pulse integration, local RMS, free-running phases, branch impedance, high-frequency bank response and invalid continuous-diode cases |

## How to compare the results

* `port/Ripple.csv` uses a frequency-domain response to a sinusoidal disturbance. Its unbounded power request reveals when the assumed linear response becomes questionable. The phasor model includes a 5 kHz command pole and a 200 Hz inverter admittance pole.
* `control/Periodic.csv` uses sampled control, a 3 kHz actuator, a flat constant-power load, a conservative actuator ceiling and tracking antiwindup. Its mean voltage can shift under clipping. The six-page review uses these results for the full-load 120 Hz table. The notch comparison assumes an exactly 60 Hz appliance and nominal timing. Measure line drift, actual double-line-frequency power, input buffering and timing jitter.
* `switching/Combined.csv` superposes switching extrema on the original L3.1 passive sinusoidal estimate at a fixed mean. This is closest to the notched case. Never add the three studies’ full peak-to-peak values together. The inverter’s own switching spectrum remains unknown. Discard phase bounds where OR_linear_positive is false.
* At 48.48 V mean an ideal 120 Hz rejection calculation gives the capacitance boundary `Cmin = 1/(2π × 120 × sqrt(((48.90−48.48−guard) × 48.48/1875)² − ESR²))`. For 2.438 mΩ ESR the values are 125.33 mF with zero guard and 143.37 mF with an illustrative 50 mV guard. This boundary ignores switching and protection tolerances. The proposed 120–160 mF effective window alone cannot meet the full high-mean condition.
* Load steps are a separate constraint. The earlier [step study](../analysis/Steps.csv) reached 45.576 V after a 3 ms response delay at 1,500 W with 120 mF and 2,194.45 W of available power in its worst phase. That delay is the command expiry boundary. Static impedance margin cannot establish recovery.

## Reproduce

Extract the project subset with its folder structure intact. From `l31/stability`, run `bash reproduce.sh` in a scratch copy. It overwrites the study outputs, checks numerical assertions and rebuilds the illustrated PDF. Python 3 with NumPy, SciPy, Matplotlib and ReportLab is required. The reference run used NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 and ReportLab 4.4.9. The code is offline. The switching script uses the included `../analysis/Ripple.csv`. The report text and reference assertions are specific to these cases and should be updated if assumptions change.

The archive includes the original [design basis](../../references/Battery_Module_Design_RevD.md), L3.1 [population](../electrical/population.csv), [net intent](../electrical/intended_nets.csv), [source budgets](../dispatch/Omissions.csv) and selected prior studies for traceability. The original project contains the CAD files, test plans and additional links in the historical reference documents.
