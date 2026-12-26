# Power schematic review

[Native schematic](Power.kicad_sch) · [LM5170-Q1 library](Power.kicad_sym) · [Pin-by-pin check](CapturePins.csv) · [Circuit definition](../boost/circuit.json) · [TI datasheet](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf)

Open **Power.kicad_pro** in KiCad 9. Keep the sibling boost and control directories for the local PHP and wire-pad footprints. The drawing uses one A2 sheet so its named connections resolve locally. The center of the upper row is U501. The upper left contains the switching devices and reservoir. The upper right lists the 13 signal and bias terminals. The lower panels show the electrically connected support networks.

**Engineering hold.** This is a schematic of the converter board. The [Control C networks](../limits/) now provide bias, command, phase generation and trip detection through the [harness](../mechanical/SignalPaths.csv). Power delivery, interruption, magnetic hardware and the complete assembly still require verification. Keep fabrication, assembly and operation on hold.

## Follow the switching path

| Function | Path on Power | Boundary to the rest of the module |
| --- | --- | --- |
| Reservoir | C502.1 → HV_LOCAL, C502.2 → PGND. C504–C509 remain across the same rails. | One 820 µF, 80 V KEMET APL90A821LH080 on the rear replaces both previous 470 µF capacitors. Test the [assembled path](README.md#electrical-screening) before setting limits. |
| Low-side drive | U501.20 → R512 → Q502 gate. R514 returns to PGND. | J551 is the switching end of L501. J552 is the return. |
| High-side drive | U501.22 → R513 → Q503 gate. R515 returns to SW1. U501.23 and C512 form the floating supply with the rectifier at D511. | Gate drive is local. J556 and J557 have been removed. |
| Current sense | R571/R572 feed U501.36/.35. C521 and the antiparallel D512/D513 span the filtered pair. | J579 → Control J567 → R501.3 on the inductor side. J580 → Control J566 → R501.2 on the supply side. Verify common-mode transients independently. |
| Compensation | U501.26 sees C517 in parallel with the series R528 and C516 branch. R525 and C513 create the ramp for U501.28. | Verify the loop using actual inductance, shunt and harness parasitics, hot characteristics, capacitance at bias and source impedances. |
| Synchronization | J575 drives SYNCIN at U501.40. J581 exposes SYNCOUT at U501.41. R1802 supplies the local input pulldown. | Verify pulses from the [phase engine](../phase/) at J575. Clock loss requires a separate hardware inhibit because the internal oscillator can run independently. |
| Startup and trip | J572 controls UVLO, J573 controls EN1 and J576 drives ISETA. J582 drives Q570 to pull nFAULT low. J574 exposes nFAULT. | Verify input thresholds, reset sequencing and independent interruption. Q570 alone cannot detect an open FAST_TRIP lead. |

## Differences from the original study

- C503 is retired. C502 retains the positive and negative nets from M05 and changes to the [APL90 Type A footprint](PowerCard.pretty/CP_APL90_LH_Formed_P10.kicad_mod). The audit checks the exact order code, footprint and polarity.

- The old conceptual R501 symbol called its Kelvin output pin 4. **Control uses physical pad 3 for CSA1 and pad 2 for CSB1.** On the installed WSK2512 footprint, force current goes through pads 1 and 4. Follow the [physical cross-board check](../review/Kelvin.csv).

- The [original pin study](../../l32/electrical/intended_nets.csv) expressed D511 as anode first. Its physical pin 1 is the cathode on HB1, with pin 2 on BOOT_R. The audit remaps the original charging diode, steering diodes and MOSFETs by function before comparing node names.
- The 48-lead TI PHP package has an exposed pad numbered 49 locally and tied to PGND. Pins 3, 5, 7, 16, 21 and 32 have no connection. HO2 and LO2 are also intentionally open. EN2 is tied to AGND. CSA2, CSB2 and SW2 go to PGND. HB2 is biased from V10_AUX. The parked channel still has ramp, compensation and bypass parts.
- U501.38 is an unused analog current source. TI SNVSAQ6D §8.4.2, figure 8-26 shows grounding that monitor. This board-specific symbol gives that terminated pin a passive ERC type to distinguish it from a driven voltage output. The independent audit requires the AGND tie explicitly. Channel 1 retains an output pin type. The schematic marks supply entry, analog bias, returns and bootstrap with PWR_FLAG. Each of these indicates the intended source for electrical checks. Supply availability and safe sequencing require separate evidence.
- R529 forms the AGND to PGND link. R526 now references AGND. Keep the power return and signal reference separate through the wiring so J577 does not form a second power return. Confirm the current and fault paths at installation.
- C601, R607 and R610 implement local command conditioning previously shown on M06. The SYNCIN pulldown uses the M18 reference R1802. The previous M11 R523 was a no-fit shorting option. The earlier M11 block placeholders and probe groups do not imply separate installed devices.
- R521 intentionally disables the LM5170-Q1 startup MOSFET check in the external-disconnect configuration of TI figure 8-17. The external cutoff, failure detection, contact proof, independent latched shutdown and verified cold restart remain essential. Confirm level translation before connecting any nFAULT or SYNCOUT monitor to a logic input.

## Tabbed power devices

Q502, Q503, D503 and D504 use the [D140 local footprint](PowerCard.pretty/TO-220-3_Horizontal_TabUp_D140.kicad_mod). The STPS30100ST drawing in [ST DS5095 Rev 2](https://www.st.com/resource/en/datasheet/stps30100st.pdf), page 6, table 4, permits lead dimensions b = 0.88 mm and c = 0.70 mm. The 1.124 mm rectangular diagonal exceeds a 1.10 mm round hole. A nominal 1.40 mm finished plated hole gives about 0.138 mm radial clearance for a perfectly centered maximum-size lead. Each 2.10 mm pad has a nominal 0.35 mm annular ring and 0.44 mm copper gap to the adjacent pad. Confirm finished holes, lead tolerances, forming accuracy, insulation, soldering and lead insertion with the manufacturer. The wider b1 shoulder must stay outside the hole.

The local file derives from [KiCad Community Package_TO_SOT_THT](https://gitlab.com/kicad/libraries/kicad-footprints/-/blob/9.0.2/Package_TO_SOT_THT.pretty/TO-220-3_Horizontal_TabUp.kicad_mod) version 9.0.2, © 2025 KiCad Community. It retains the [CC BY-SA 4.0 license](https://creativecommons.org/licenses/by-sa/4.0/) with the [KiCad library exception](https://www.kicad.org/libraries/license/). The changes cover the library name, description and pad and hole sizes for pins 1–3. Their 2.54 mm pitch, tab clearance hole of 3.50 mm, artwork, outlines and model reference stay as supplied.

## Reproduce

From this directory run `/usr/bin/python3 -B audit_capture.py` to check the saved schematic against L3.2, the revised design and an independent terminal map. The script runs all-severity ERC, exports a KiCad XML netlist and writes [CapturePins.csv](CapturePins.csv). It checks 195 numbered positions including all 49 U501 contacts and the eight intentional opens. Two mechanical holes bring the footprint count to 82. No live measurements enter these checks.

To regenerate the schematic and project-local symbol from a clean copy, run `/usr/bin/python3 -B capture.py`. This replaces any manual edits to both files. Then rerun the audit and board checks.
