# Power PCB with local boost control

[KiCad project](Power.kicad_pro) · [Schematic](Power.kicad_sch) · [PCB](Power.kicad_pcb) · [Power.FCStd](../mechanical/Power.FCStd) · [Native checks](checks.json) · [Controller calculations](../boost/README.md)

**U501 is on the underside, between the APL90 reservoir and the row of signal lands.** Open the KiCad board, use Find on U501 and select B.Cu. Its center is (43, 12) mm in the top projection. In the installed source this puts its exposed pad at (34, 119, 88.9) mm. The [offline viewer](../review/Explore.html) opens on the controller and identifies each pin.

![LM5170-Q1, shunt connections and bootstrap network](../review/Controller.png)

The 68 × 56 × 1.6 mm board contains the LM5170-Q1, local bias filtering and programming networks, gate drives, switching leg and reservoir. It replaces [BoostLeg and BulkBank](../../boards/power/README.md). The input disconnect and R501 stay on [Control C](../limits/). The local HV reservoir is one KEMET APL90A821LH080. The 240 W output goal is conditional on the installed power path, load and admitted battery. Verify actual input, output and aggregate limits before operation.

**Engineering hold.** This is a routed local circuit for design review. Do not fabricate, purchase, connect or energize it. Control now supplies the local bias, command buffer, phase logic and independent peak detector. Upstream regulated rails, dispatch, verified isolation, discharge, assembly qualification and powered validation remain open.

## Trace the circuit

| Function | Physical path | Review focus |
| --- | --- | --- |
| Low side | U501.20 → R512 → Q502.1, R514 to PGND | 21.52 mm feed copper with two vias. The long run uses In2.Cu. Review common-source coupling and return inductance. |
| High side | U501.22 → R513 → Q503.1, R515 to SW1 | 6.55 mm feed copper with one via. U501.24 returns to Q503.3 through 15.19 mm of B.Cu including a 0.20 mm neck between D511 pads. |
| Floating drive supply | R511 → D511 → HB1, C512 to SW1 | Check first charge, reverse voltage, leakage, skipped cycles and capacitance at bias. |
| Inductor current | R501.3 → J567 → J579 → R571 → U501.36 and R501.2 → J566 → J580 → R572 → U501.35 | Both paths on Power stay on B.Cu without vias. C521 and D512/D513 span the pair. Verify the differential limit under an open wire. |
| Current loop | R528 and C516 in series, C517 in parallel at U501.26 | COMP1 has four vias. Check noise pickup and the real loop response. R525 and C513 feed RAMP1. |
| Control signals | J570–J582 on B.Cu | Use the [interface contract](../boost/Interfaces.csv) and [land coordinates](interfaces.csv). J575 expects a qualified 100 kHz local pulse. J581 is feedback. |
| Reference and thermal pad | R529 links AGND to PGND at the controller. Pad 49 returns to PGND. | The 16 exposed-pad vias use 0.30 mm finished holes on 1.10 mm centers. Specify filled, capped vias and qualify stencil, voiding and masking. Remove the earlier M03 NT301 bond. |

[Paths.csv](Paths.csv) reports sums of planar centerlines. The gate feeds omit the resistor bodies, pulldown branches, return paths and via barrels. Other signal rows include branches unless marked. The illustrative copper resistance uses nominal 70 µm foil at 100 °C. It excludes pad spreading, plating, component leads and switching effects. Use the [pin audit](Capture.md) for the functional differences from M11. The old external driver connections J556 and J557 are gone.

### Power path

- C502 connects directly to HV_LOCAL and PGND. C503 is retired. Removing J555, J558 and J559 eliminates the flying reservoir wires. C504–C509 bypass the leg. In2.Cu carries the reservoir feed opposite the B.Cu return region. In1.Cu carries PGND. The proposed stack uses four 70 µm copper layers. The controller’s 0.50 mm pitch and 0.30 mm lands leave 0.20 mm between pads. Power now uses 0.20 mm minimum copper clearance and trace width across the project, down from 0.30 mm clearance and 0.25 mm width. The 0.30 mm hole clearance, 0.45 mm board edge clearance and 0.40 mm zone clearance are retained. No DRC exclusions are used. Review heavy-copper etching and voltage separation before choosing a manufacturing process.
- The F.Cu switch feed from J551 leaves the back face available for the controller. F.Cu and In2.Cu reinforce SW1 and LEG_H along the device row. J551 reaches the switch end of external L501. J552 is its paired return. J553 feeds external R502 at OUT_AN and J554 is the output return. Reserve dedicated sense conductors at R502. D502 is an unqualified switch clamp.
- [Control C](../limits/) monitors total post and boost currents, retains FAST_TRIP, and uses separate branch RMS, crest and reverse protection. Keep the four threshold positions and JP602 open. The [phase logic](../phase/) gates operation. Verify command tracking, latched shutdown, physical interruption, clock loss, bootstrap limits and differential sense protection. The chip’s startup switch test remains disabled.

## Physical fit

Local coordinates use the upper-left corner viewed from F.Cu. The front maps to (77 − u, 107 + v, 90.5) mm. B.Cu is at Z = 88.9 mm. The nominal gap to the connector backs at Z = 86 mm is 2.9 mm before lead protrusion. H551 and H552 are optional insulated locating holes. The assembly study uses separate edge supports.

The four [formed copper links](../mechanical/Links.csv) and their insulation replace straight wires that collided with the logic and relay volumes. Each 3.2 × 0.30 mm copper transition stops at Y = 100 mm. The [13 harness conductors](../mechanical/SignalPaths.csv) connect the two Kelvin taps and eleven other leads to Control. Qualify the modeled routes, joints, current capacity, insulation, restraint and tool access before using the assembly.

The four horizontal tab-up TO-220 footprints align the device centers with the existing X = 17.5, 33.5, 49.5 and 65.5 mm roof lanes. Their pad rows lie at Y = 131.35 mm. The contact model reserves Z = 91.3–96 mm for the switch bodies and 91.4–96 mm for the diodes under separate insulating interfaces to the Z = 97 mm roof. This leaves only 0.8 mm between the PCB front and the nominal body. Confirm package-specific bends, exposed tab voltage, electrical isolation and contact pressure against supplier drawings. The standard footprint contains a tab hole. **No fastener may extend through the board into the polymer capacitor or its restraint.** An insulated clamp and independent mechanical support are required.

### C502 on the rear of Power

The [custom footprint](PowerCard.pretty/CP_APL90_LH_Formed_P10.kicad_mod) places the square **positive pad 1** at (4, 45.5) mm and round return pad 2 at (4, 35.5) mm as viewed from F.Cu. Both have 2.8 mm lands and 1.4 mm plated holes. The [KEMET APL90 datasheet](https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf), pp. 2–3 and 8, provides the LH dimensions and electrical ratings. Order code **APL90A821LH080** specifies the straight Type A leads. This design assumes separate forming and trimming of both 1 mm wires.

| Mechanical check | Model and outstanding evidence |
| --- | --- |
| Body | Maximum 54.3 × 24.5 × 8.5 mm with 56.9 mm maximum overall case length including the vent. The terminal end face is at X = 65.5 mm. The case extends along −X about Y = 147.5, Z = 82 mm. Verify clearance at the projecting vent and a safe relief path past the sidewall. |
| Lead form | 7.5 mm offset to the drilled axes. The [bend study](../mechanical/APLLeads.csv) assumes a 1.5 mm centerline radius. At 10 ±1 mm unformed pitch each lead can be 0.50 mm off center, exceeding the nominal 0.20 mm radial gap. Require an approved lead form, a pitch fixture, hole and placement tolerances, and a solder process check. Avoid force at either terminal seal. |
| Restraint | Two [insulated seats](../mechanical/Clamps.csv) at board coordinates u = 20 and 53 mm support an open-ended jacket. Verify clamp force, adhesive, vibration, dielectric barriers, assembly access and high-current connection temperatures. The component STEP shows the package. Refer to the [installed FreeCAD station](../mechanical/Source.FCStd) for its restraints. |

## Electrical screening

![C502 connection, lead locations, filled copper and clamp positions](Feeder.png)

KEMET specifies 820 µF ±20%, 80 V and 7.5 mΩ maximum ESR at 20 °C and 100 kHz. With natural convection the **100 kHz ripple ratings** are 19.4 A at 85 °C, 15.9 A at 105 °C and 11.2 A at 125 °C. These ratings apply to capacitor current. Qualify cooling inside the module, repetitive peak voltage including overshoot, actual harmonics and useful lifetime. The datasheet lists 2,000 hours at 125 °C under rated voltage and ripple for operational lifetime. Its separate endurance test applies no ripple. Clarify the qualification conditions with KEMET.

At 52.5 V, C502 stores 1.130 J nominal and 1.356 J at the upper tolerance, excluding bypasses. Its lower initial corner is 656 µF. Recheck load rejection, overvoltage timing, precharge, bleed, stored energy and both steady and transient behavior with the [reservoir analysis](../limits/reservoir/). D503 separates the reservoir from the switch leg. D504 feeds the branch. Discharge and external interruption remain separate requirements.

The [copper geometry](reservoir.py) routes HV_LOCAL on In2.Cu with PGND on the adjacent B.Cu layer. The feed from y = 28 mm is 8.2 mm wide before opposite-polarity pad clearance. Eight return vias meet the In1.Cu ground plane upstream. The end of that plane avoids a parallel shunt at C502.2. Both contours pass to the left of the D504 tab hole as seen from F.Cu.

[Mesh.csv](Mesh.csv) uses the **saved KiCad filled polygons**. The [solver](feeder.py) rasterizes each layer on 0.25, 0.125 and 0.10 mm grids and solves the square-resistor network from an equipotential cut at y = 28 mm to each land. It uses 70 µm copper with resistivity 1.724 × 10⁻⁸ Ω·m at 20 °C and a 0.00393/K coefficient to 100 °C.

The finest grid estimates **1.070 mΩ** for the two feeder segments together. At an illustrative 5 A RMS that portion dissipates about 27 mW. The estimate excludes solder, plating, upstream copper, terminal seals, bends, barrel resistance and switching effects. The 0.561 nH parallel-plate proxy uses µ₀ × 0.27 mm times the average number of squares. This omits the unequal path lengths at the 10 mm pitch, via fields, fringing and the leads. Measure the installed impedance including the bypass network before assigning trip thresholds or ripple credit.

## Native models and verification

[Shapes](Shapes/) contains 15 local STEP models for 63 components. The board references these files directly. The [STEP comparison](../mechanical/KiCad3D.csv) matches the component solids to [Power.FCStd](../mechanical/Power.FCStd) by position, area and volume relative to each mounting face. Wire pads and locating holes have no fitted component. Envelopes simplify package details. Use FreeCAD for the installation, insulation and harness geometry.

KiCad 9.0.2 checks cover 82 footprints, 195 numbered contacts, 591 track segments, 116 vias and 15 filled zones. The [capture audit](CapturePins.csv) compares functional pin names and terminal assignments against the circuit definition and earlier studies. The PCB check independently compares the saved board with an exported schematic netlist. It also checks can polarity, TO-220 lead rows and drills, terminal paste exclusions and the local model references.

Follow the [repository checks](../README.md#reproduction). In a disposable copy, regenerate the inputs from the repository root with the following commands. Use KiCad 9 with its stock libraries and Python bindings, NumPy, SciPy, Matplotlib for the figure and a C++17 compiler. Keep the adjacent boost and control libraries and the Shapes folder together.

```sh
python3 -B consolidation/boost/design.py
python3 -B consolidation/boost/footprint.py
/usr/bin/python3 -B consolidation/power/capture.py
/usr/bin/python3 -B consolidation/power/build.py
/usr/bin/python3 -B consolidation/power/audit_capture.py
/usr/bin/python3 -B consolidation/power/check.py
/usr/bin/python3 -B consolidation/power/draw_feeder.py
python3 -B consolidation/verify.py
```

If packages or placements change, regenerate the FreeCAD source and run [step_models.py](../mechanical/step_models.py) in the [FreeCAD environment](../mechanical/README.md#rebuild). Rerun the STEP comparison and kit validation. These commands overwrite generated artifacts.
