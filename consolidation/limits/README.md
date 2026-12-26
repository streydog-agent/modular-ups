# Control C • Battery and branch current

[Review PDF](Current-review.pdf) · [KiCad project](Control/Control.kicad_pro) · [Routed PCB](Control/Control.kicad_pcb) · [Schematic PDF](Control.pdf) · [External shunts](Wiring.pdf) · [FreeCAD station](fit/Source.FCStd) · [Host receiver](../../engineering/controls/) · [Checks](Results.txt)

**Engineering hold.** Control C replaces Control B in the two-board source. Retain the [Power PCB](../power/Power.kicad_pro). The 240 W value is a delivery target per module. No tested current rating exists for the complete hot path in either direction. Keep JP602 open. R8405, R8408, R535 and R546 are unpopulated threshold sites. No operation or fabrication is authorized.

## What sets the limit

| Location | Evidence | Consequence |
| --- | --- | --- |
| Battery terminals | [Input audit](input/README.md). BU-111 clip catalog rating 50 A. F101 interrupt rating, J101, K8101, K402, actual lead terminations, contact loss and hot performance remain open. U401 on the M04 design has nominal 13.95 A timed overcurrent pickup. | Determine total average, RMS and peak including all auxiliaries. U401 sees a subset of the current and its trip is time dependent. A 50 A clip and 13.95 A pickup cannot specify hot continuous draw. |
| Boost path | Q561/Q562, R501, L501, Q502/Q503, D503, reservoir and cooling. [Copper solve](CopperC.csv) gives 2.414 mΩ on Control at 100 °C using the fine grid. R501 marked 5 mΩ WSK2512 needs a full order code and resolution of the 1 W versus 2 W discrepancy. | The custom winding requires hot inductance, insulation, saturation and thermal data. Its 12 A RMS and 27 A transient requirements are unproved. U501 and U8211 peak limits depend on current ripple and sense error. |
| Reservoir | Two UHW2A471MHD cans, 2.86 A RMS each at 100 kHz and 105 °C. Maximum modeled share is 51.20% for matched parts or 60.00% unsorted. | For a 90 kHz screen with the assumed 0.94 frequency multiplier, the conservative all-duty average boost boundary is **10.445 A paired or 8.894 A unsorted**. At 100 kHz the figures are 11.129 A and 9.482 A. They exclude other heating, ESR aging, bus ripple, ambient effects and shutdown delay. |
| Output after D504 | [Output audit](output/README.md). D504 catalog 30 A under specified cooling and duty, R502 four-wire 2 mΩ, K501 15 A resistive rating, J104 12 A nominal, F501 and F1101 10 A gPV each. | The smallest listed continuous component nameplate here is 10 A. Hot fuse and holder, actual routed path, relay heating, wire and connector derating, interruption and repetitive crest capability remain unknown. The fuses have a 13 A minimum breaking current. Use active interruption. |
| Original Control B | Command saturates at 8.495 / 6.018 A nominal. U530 at 6.867–7.309 A peak, U536 at 4.631–5.986 A RMS with added errors, U531 at 220.33–238.47 W, all conditional on sensor and wiring proof. | Flat DC at 46 V could encounter the earliest RMS trip near 213 W. With 1 A RMS AC ripple, the corresponding mean is 4.52 A or 208 W. These are pickup estimates. B remains archived for comparison. |
| Shared chain | Separate head and tee model in [Rev D §§40 and 49](../../references/Battery_Module_Design_RevD.md). | Keep aggregate rise, bus protection and inverter checks independent. The 64 A and 2,944 W host vetoes are existing system constraints. The unqualified J1051/J1052 and 25 mm² trunk allocation still require installed tests. |

For the capacitor calculation, let q denote the interval fraction that delivers inductor current to the reservoir. A triangular ripple Δ gives pair mean-square current q(1−q)I² + qΔ²/12. Bound Δ by 52.5 V / (4 × 54.4 µH × f). Maximizing this expression over q yields a conservative mean-current intercept B + √(B² − Δ²/12), where B is single-can rated ripple divided by the largest share. [Goal.csv](Goal.csv) evaluates that all-duty sufficient condition. [Envelope.csv](input/Envelope.csv) instead samples q and estimates ripple point by point. A point outside the all-duty screen needs its own analysis. A 67.5 kHz disturbance is a separate shutdown case.

At 24 V and assumed 88% net delivery, 240 W requires **11.364 A average boost input plus auxiliaries**. At 28 V it requires 9.740 A. Output demand is 5 A mean at 48 V, 5.217 A at 46 V. At 24 V the paired 90 kHz capacitor screen alone corresponds to about 221 W. At 31.5 V it corresponds to about 290 W. These values isolate a single constraint. They cannot establish a rating or an AC budget. The [fault study](input/Fault.csv) separately checks the rise after detection and energy released from downstream capacitance.

## Circuit changes

* **Post current.** Use [the wiring drawing](Wiring/Harness.kicad_sch) to split K8101.2 from BAT_RAW at R8400. Use a four-terminal 2 mΩ candidate with the same gain and thermal evidence required for R502. TP8401 and TP8402 feed matched rear pairs to U8401 INA241A3. The 50 V/V gain gives 100 mV/A. R8404 and C8404 low-pass at nominal 1 ms. U8211B compares POST_AVG with the fixed divider at R8405/R8406. Keep the upstream starter absent. Retained safety power must be independent. Account for all upstream bias, clamp sensing currents and bypass paths in the measurement error or deny admission. Verify reverse insertion, floating common mode and broken Kelvin leads before connection.
* **Boost.** The analog range no longer switches near 22 V. U618 uses R8420/R8222 for gain 1.18. The nominal 100% command through U619, R609 and R610 is 2.916 V at U501.45 or 11.665 A nominal. The high-gain sensitivity reaches 12.25 A including tracking. This is command reach only. U8403 compares a 1 ms filtered TRIP_I to R8408/R8409. Fast U8211A continues to feed both J682 and the local inhibit. The slow and fast boost paths share R501 and U8210. A failed common sensor can defeat both. Validate the new gain, slew, PWM ripple, feedback loop, loss of synchronization and current decay.
* **Output.** R502 remains external, after D504. Sense through TP1203/TP1202. U530 limits crest, U535/U536 monitor true RMS and U539 detects reverse flow. Select R535 and R546 separately from the measured waveform, hot branch and transient constraints. The old voltage summing resistors and TP1201 are removed. Verify the entire waveform bandwidth and hot diode, relay, fuse and copper limits before using a current-only profile.
* **Independent shutdown.** Two spare NOR gates in U538 combine post and boost. U634 adds PACK_OC. U537 merges the result with RMS, reverse and crest. BRANCH_TRIP both interrupts the command and uses U534 for sticky storage. TP1204 must also force independent external disconnection of auxiliary and battery current. Verify rail-loss behavior, K8101 and isolation driver operation, contact opening, fault energy, partial-power faults and latched recovery. Stopping U501 alone cannot open a welded contact or disconnect a failed supply.

## How to set a current

Use [settings.py](settings.py) to solve for the smallest E96 upper arm whose **latest** pickup plus measured rise still fits the allowed path. The lower arms are 10 kΩ. The [trial fits](Sensitivity.csv) are conditional arithmetic, all marked unfitted. R535's zero-ohm row shows the measurement range at full reference. A repetitive peak rating is missing. Do not substitute that row or a fuse nameplate for an operating limit.

Prove reference ±0.1% under switched load, effective divider ratios ±0.05% over temperature and aging, post and output gain ±2.25%, offsets ≤3.5 mV and comparator errors ≤10 mV for U8211B or ≤7 mV for the other comparators. Include the modeled 5 mV residual ripple and separate RMS bandwidth and offset allowances. For the U8210 force taps the study assumes 0–0.5 mΩ added pickup, ±1.3% on R501 and ±0.1% amplifier gain. Measure the installed transfer including inductance or re-fit. The wider [U8211 uncertainty study](input/README.md) can bind sooner. Key every setting to its assembly, calibration, capacitor pair and environmental range. The open upper arms pull the thresholds toward ground. JP602 and physical isolation remain necessary.

The [host model](../../engineering/controls/README.md#battery-draw-per-module) derives the highest permissible whole-mA request for the measured mean, RMS, ripple, crest, sag and thermal constraints. A certified physical power constraint is optional. At cold enrollment select USE_QUALIFIED or USER_LIMIT in mA for each battery. Zero in USER_LIMIT mode means verified isolation. No command can raise the pack or board limits.

U8402 and U531 implement a second programmable post-current trip at TP8403. The [pack calculation](pack/README.md) solves for the highest duty word compatible with a stated bound. Verify the duty, age and TP8404/TP8405 readback independently before asserting HARD_OK. Reject late arrest, stale settings, mismatched identities or an old command that could still exceed the new cap. In the synthetic 7 A example, a 100 kHz PWM and the assumed bounded ramp yield word 247/1000. Even this setting cannot stop an instantaneous load step from exceeding the target. The external supervisor, actuator, shunt integration, production calibration and hardware-in-the-loop evidence remain open.

## Reproduction

Run the following from the repository root with the [existing setup](../README.md#reproduction). Generation overwrites only the corresponding study files. The review PDF uses ReportLab, PyMuPDF and Liberation Sans.

```sh
/usr/bin/python3 -B consolidation/limits/revision.py
python3 -B consolidation/limits/wiring.py
kicad-cli sch export pdf -o consolidation/limits/Control.pdf consolidation/limits/Control/Control.kicad_sch
kicad-cli sch export pdf -o consolidation/limits/Wiring.pdf consolidation/limits/Wiring/Harness.kicad_sch
bash consolidation/limits/fit/run.sh
/usr/bin/python3 -B consolidation/limits/input/copper.py
/usr/bin/python3 -B consolidation/limits/resistance.py
python3 -B consolidation/limits/input/screen.py
python3 -B consolidation/limits/output/evaluate.py
sh engineering/controls/test.sh
python3 -B consolidation/limits/check.py
python3 -B consolidation/limits/report.py
```

The [fit study](fit/README.md) preserves two boards per station and checks existing harness clearances. The previous 19.835 L full-kit model uses Control B. Complete R8400 installation and new wires and rerun both full-kit poses before claiming packed volume for C.
