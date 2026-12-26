# Control C • Battery and branch current

[Review PDF](Current-review.pdf) · [KiCad project](Control/Control.kicad_pro) · [Routed PCB](Control/Control.kicad_pcb) · [Schematic PDF](Control.pdf) · [External shunts](Wiring.pdf) · [FreeCAD station](fit/Source.FCStd) · [Host receiver](../../engineering/controls/) · [Checks](Results.txt)

**Engineering hold.** Control C replaces Control B in the two-board source. Use the [APL90 Power PCB](../power/Power.kicad_pro) and [reservoir analysis](reservoir/README.md) together. A single 820 µF 80 V solid polymer C502 now supplies HV_LOCAL alongside the original ceramic bypasses. The 240 W value is a delivery target per module. No tested current rating exists for the complete hot path in either direction. Keep JP602 open. R8405, R8408, R535 and R546 are unpopulated threshold sites. No operation or fabrication is authorized.

## What sets the limit

| Location | Evidence | Consequence |
| --- | --- | --- |
| Battery terminals | [Input audit](input/README.md). BU-111 clip catalog rating 50 A. F101 interrupt rating, J101, K8101, K402, actual lead terminations, contact loss and hot performance remain open. U401 on the M04 design has nominal 13.95 A timed overcurrent pickup. | Determine total average, RMS and peak including all auxiliaries. U401 sees a subset of the current and its trip is time dependent. A 50 A clip and 13.95 A pickup cannot specify hot continuous draw. |
| Boost path | Q561/Q562, R501, L501, Q502/Q503, D503, reservoir and cooling. [Copper solve](CopperC.csv) gives 2.414 mΩ on Control at 100 °C using the fine grid. R501 marked 5 mΩ WSK2512 needs a full order code and resolution of the 1 W versus 2 W discrepancy. | The custom winding requires hot inductance, insulation, saturation and thermal data. Its 12 A RMS and 27 A transient requirements are unproved. U501 and U8211 peak limits depend on current ripple and sense error. |
| Reservoir | [KEMET APL90A821LH080](https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf) rated 15.9 A RMS at 105 °C and 11.2 A at 125 °C, both at 100 kHz under natural convection. | [Harmonic model](reservoir/Harmonics.csv) estimates 5.75 A equivalent in the reference synchronized 100 kHz three-source 240 W per station case. A 40 nH stress case reaches 11.30 A after one loss. Measure parasitics, ripple, temperatures, shutdown and local voltage. |
| Output after D504 | [Output audit](output/README.md). D504 catalog 30 A under specified cooling and duty, R502 four-wire 2 mΩ, K501 15 A resistive rating, J104 12 A nominal, F501 and F1101 10 A gPV each. | The smallest listed continuous component nameplate here is 10 A. Hot fuse and holder, actual routed path, relay heating, wire and connector derating, interruption and repetitive crest capability remain unknown. The fuses have a 13 A minimum breaking current. Use active interruption. |
| Original Control B | Command saturates at 8.495 / 6.018 A nominal. U530 at 6.867–7.309 A peak, U536 at 4.631–5.986 A RMS with added errors, U531 at 220.33–238.47 W, all conditional on sensor and wiring proof. | Flat DC at 46 V could encounter the earliest RMS trip near 213 W. With 1 A RMS AC ripple, the corresponding mean is 4.52 A or 208 W. These are pickup estimates. B remains archived for comparison. |
| Shared chain | Separate head and tee model in [Rev D §§40 and 49](../../references/Battery_Module_Design_RevD.md). | Keep aggregate rise, bus protection and inverter checks independent. The 64 A and 2,944 W host vetoes are existing system constraints. The unqualified J1051/J1052 and 25 mm² trunk allocation still require installed tests. |

[Goal.csv](Goal.csv) compares boost and winding requirements for 240 W to the conditional controller reach and crest estimates. At 24 V, 48 V head and assumed 88% delivery the goal requires **11.364 A average boost input plus auxiliaries**. At 28 V it requires 9.740 A. Output demand is 5 A mean at 48 V, 5.217 A at 46 V. At 24 V the 54.4 µH crest probe reaches 12.553 A at 100 kHz, only 52 mA below the U501 early estimate. At 90 kHz it reaches 12.685 A and exceeds that estimate. U8211 may trip earlier still. No rating follows.

For a rectifying interval fraction q, the unsplit local pulse has mean square q(1−q)I² + qΔ²/12 for triangular ripple Δ and fixed export. The [power network](reservoir/README.md) separately resolves C502, the ceramic group, C524 and the bus. Circulating current can exceed the unsplit estimate. The [input envelope](input/Envelope.csv) sweeps boost path stresses while [fault cases](input/Fault.csv) check the input interruption. On the HV side, [local rejection](reservoir/Rejection.csv), [loss of a source](reservoir/Removal.csv) and [coupled stability](reservoir/Stability.csv) remain explicit holds. Fixed source commands alone leave a low-frequency damping deficit in the ideal constant-power load model.

## Circuit changes

* **Post current.** Use [the wiring drawing](Wiring/Harness.kicad_sch) to split K8101.2 from BAT_RAW at R8400. Use a four-terminal 2 mΩ candidate with the same gain and thermal evidence required for R502. TP8401 and TP8402 feed matched rear pairs to U8401 INA241A3. The 50 V/V gain gives 100 mV/A. R8404 and C8404 low-pass at nominal 1 ms. U8211B compares POST_AVG with the fixed divider at R8405/R8406. Keep the upstream starter absent. Retained safety power must be independent. Account for all upstream bias, clamp sensing currents and bypass paths in the measurement error or deny admission. Verify reverse insertion, floating common mode and broken Kelvin leads before connection.
* **Boost.** The analog range no longer switches near 22 V. U618 uses R8420/R8222 for gain 1.18. The nominal 100% command through U619, R609 and R610 is 2.916 V at U501.45 or 11.665 A nominal. The high-gain sensitivity reaches 12.25 A including tracking. This is command reach only. U8403 compares a 1 ms filtered TRIP_I to R8408/R8409. Fast U8211A continues to feed both J682 and the local inhibit. The slow and fast boost paths share R501 and U8210. A failed common sensor can defeat both. Validate the new gain, slew, PWM ripple, feedback loop, loss of synchronization and current decay.
* **Output.** R502 remains external, after D504. Sense through TP1203/TP1202. U530 limits crest, U535/U536 monitor true RMS and U539 detects reverse flow. Select R535 and R546 separately from the measured waveform, hot branch and transient constraints. The old voltage summing resistors and TP1201 are removed. Verify the entire waveform bandwidth and hot diode, relay, fuse and copper limits before using a current-only profile.
* **Independent shutdown.** Two spare NOR gates in U538 combine post and boost. U634 adds PACK_OC. U537 merges the result with RMS, reverse and crest. BRANCH_TRIP both interrupts the command and uses U534 for sticky storage. TP1204 must also force independent external disconnection of auxiliary and battery current. Verify rail-loss behavior, K8101 and isolation driver operation, contact opening, fault energy, partial-power faults and latched recovery. Stopping U501 alone cannot open a welded contact or disconnect a failed supply.

## How to set a current

Use [settings.py](settings.py) to solve for the smallest E96 upper arm whose **latest** pickup plus measured rise still fits the allowed path. The lower arms are 10 kΩ. The [trial fits](Sensitivity.csv) are conditional arithmetic, all marked unfitted. R535's zero-ohm row shows the measurement range at full reference. The R8408 trials now use the unproved 12 A RMS winding objective at two clocks. A repetitive peak rating is missing. Do not substitute that row or a fuse nameplate for an operating limit.

Prove reference ±0.1% under switched load, effective divider ratios ±0.05% over temperature and aging, post and output gain ±2.25%, offsets ≤3.5 mV and comparator errors ≤10 mV for U8211B or ≤7 mV for the other comparators. Include the modeled 5 mV residual ripple and separate RMS bandwidth and offset allowances. For the U8210 force taps the study assumes 0–0.5 mΩ added pickup, ±1.3% on R501 and ±0.1% amplifier gain. Measure the installed transfer including inductance or re-fit. The wider [U8211 uncertainty study](input/README.md) can bind sooner. Key every setting to its assembly, calibration, reservoir installation and environmental range. The open upper arms pull the thresholds toward ground. JP602 and physical isolation remain necessary.

The [host model](../../engineering/controls/README.md#battery-draw-per-module) derives the highest permissible whole-mA request for the measured mean, RMS, ripple, crest, sag and thermal constraints. A certified physical power constraint is optional. At cold enrollment select USE_QUALIFIED or USER_LIMIT in mA for each battery. Zero in USER_LIMIT mode means verified isolation. No command can raise the pack or board limits.

U8402 and U531 implement a second programmable post-current trip at TP8403. The [pack calculation](pack/README.md) solves for the highest duty word compatible with a stated bound. Verify the duty, age and TP8404/TP8405 readback independently before asserting HARD_OK. Reject late arrest, stale settings, mismatched identities or an old command that could still exceed the new cap. In the synthetic 7 A example, a 100 kHz PWM and the assumed bounded ramp yield word 247/1000. Even this setting cannot stop an instantaneous load step from exceeding the target. The external supervisor, actuator, shunt integration, production calibration and hardware-in-the-loop evidence remain open.

## Reproduction

After regenerating the review index and copper geometry, run the following from the repository root with the [existing setup](../README.md#reproduction). Generation overwrites only the corresponding study files. The review PDF uses ReportLab, PyMuPDF and Liberation Sans.

```sh
/usr/bin/python3 -B consolidation/limits/revision.py
python3 -B consolidation/limits/wiring.py
kicad-cli sch export pdf -o consolidation/limits/Control.pdf consolidation/limits/Control/Control.kicad_sch
kicad-cli sch export pdf -o consolidation/limits/Wiring.pdf consolidation/limits/Wiring/Harness.kicad_sch
bash consolidation/limits/fit/run.sh
/usr/bin/python3 -B consolidation/limits/input/copper.py
/usr/bin/python3 -B consolidation/limits/resistance.py
python3 -B consolidation/limits/settings.py
python3 -B consolidation/limits/input/screen.py
python3 -B consolidation/limits/reservoir/model.py
python3 -B consolidation/limits/reservoir/stability.py
python3 -B consolidation/limits/output/evaluate.py
sh engineering/controls/test.sh
python3 -B consolidation/limits/check.py
python3 -B consolidation/limits/report.py
```

The [fit study](fit/README.md) preserves two boards per station and checks existing harness clearances. See the [kit audit](../review/Kit.csv) for both poses. Resolve R8400, external terminations, restraints and new wires, then repeat the installation and transport checks before any release.
