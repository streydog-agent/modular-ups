# Power PCB with local boost control

[KiCad project](Power.kicad_pro) · [Schematic](Power.kicad_sch) · [PCB](Power.kicad_pcb) · [Power.FCStd](../mechanical/Power.FCStd) · [Native checks](checks.json) · [Controller calculations](../boost/README.md)

**U501 is on the underside, between the two horizontal capacitors and the row of signal lands.** Open the KiCad board, use Find on U501 and select B.Cu. Its center is (43, 12) mm in the top projection. In the installed source this puts its exposed pad at (34, 119, 88.9) mm. The [offline viewer](../review/Explore.html) opens on the controller and identifies each pin.

![LM5170-Q1, shunt connections and bootstrap network](../review/Controller.png)

The 68 × 56 × 1.6 mm board contains the LM5170-Q1, local bias filtering and programming networks, gate drives, switching leg and reservoir. It replaces [BoostLeg and BulkBank](../../boards/power/README.md). The input disconnect and R501 stay on [Control](../control/). The design retains **10 A total average input** including auxiliaries, with simultaneous 6 A RMS, 8 A repetitive crest and 240 W mean branch limits. Lower scheduling limits still apply.

**Engineering hold.** This is a routed local circuit for design review. Do not fabricate, purchase, connect or energize it. Upstream bias, command, phase generation, protection, isolation, discharge, actual wiring and hardware validation remain open.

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

- C502 and C503 connect directly to HV_LOCAL and PGND. Removing J555, J558 and J559 eliminates the flying reservoir wires. C504–C509 bypass the leg. In2.Cu carries the can feed opposite the B.Cu return region. In1.Cu carries PGND. The proposed stack uses four 70 µm copper layers. The controller’s 0.50 mm pitch and 0.30 mm lands leave 0.20 mm between pads. Power now uses 0.20 mm minimum copper clearance and trace width across the project, down from 0.30 mm clearance and 0.25 mm width. The 0.30 mm hole clearance, 0.45 mm board edge clearance and 0.40 mm zone clearance are retained. No DRC exclusions are used. Review heavy-copper etching and voltage separation before choosing a manufacturing process.
- The F.Cu switch feed from J551 leaves the back face available for the controller. F.Cu and In2.Cu reinforce SW1 and LEG_H along the device row. J551 reaches the switch end of external L501. J552 is its paired return. J553 feeds external R502 at OUT_AN and J554 is the output return. Reserve dedicated sense conductors at R502. D502 is an unqualified switch clamp.
- The nominal 2.250 V command can exceed the 10 A battery limit with shunt and controller tolerances. The [offline command calculation](../boost/Command.csv) reduces the low-voltage target to 2.182931 V and falls further at high input voltage. A real limiter and measured error budget remain mandatory. The separate [open items](../boost/README.md) include the chip’s disabled startup switch test, the missing fail-safe trip source, loss of sync, bootstrap limits and differential sense protection.

## Physical fit

Local coordinates use the upper-left corner viewed from F.Cu. The front maps to (77 − u, 107 + v, 90.5) mm. B.Cu is at Z = 88.9 mm. The nominal gap to the connector backs at Z = 86 mm is 2.9 mm before lead protrusion. H551 and H552 are optional insulated locating holes. The assembly study uses separate edge supports.

The four [formed copper links](../mechanical/Links.csv) and their insulation replace straight wires that collided with the logic and relay volumes. Each 3.2 × 0.30 mm copper transition stops at Y = 100 mm. The [two Kelvin wires](../mechanical/SignalPaths.csv) reach Control. Eleven other wires have only local stub geometry. Finish their endpoints, current qualification, insulation, strain relief and access before using the assembly.

The four horizontal tab-up TO-220 footprints align the device centers with the existing X = 17.5, 33.5, 49.5 and 65.5 mm roof lanes. Their pad rows lie at Y = 131.35 mm. The contact model reserves Z = 91.3–96 mm for the switch bodies and 91.4–96 mm for the diodes under separate insulating interfaces to the Z = 97 mm roof. This leaves only 0.8 mm between the PCB front and the nominal body. Confirm package-specific bends, exposed tab voltage, electrical isolation and contact pressure against supplier drawings. The standard footprint contains a tab hole. **No fastener may extend through the board into the cans.** An insulated clamp and independent mechanical support are required.

The rear [custom capacitor footprint](PowerCard.pretty/CP_13x42_Formed_P5.kicad_mod) turns both 5 mm pitch radial leads into the board. Positive is the square pad. C502 and C503 sit at Y = 140 and 155 mm, with bodies along −X. The model reserves 13 mm diameter, 42 mm length, 5 mm vent space and 3.5 mm between sleeve end and drill axis. At Z = 82 mm center the sleeve top is only 0.4 mm below B.Cu. Require approved preforming and independent restraint, check venting, dielectric separation, sleeve tolerances and tab heat. KiCad's 3D view alone cannot establish these clearances. Refer to [FreeCAD](../mechanical/).

## Electrical screening

Each 470 µF can sees the full DC link voltage. The pair stores 1.30 J at nominal 940 µF and 52.5 V. Discharge, contact proof and monitoring remain external. Check isolated energy and recovery against the [bank review](../../engineering/DC.md).

The far C503 path extends 15 mm beyond C502. [sharing.csv](sharing.csv) compares a matched pair and opposite ±10% ESR errors for 20, 33 and 95 mΩ can ESR, 470 µF and 10 nH each. Use hot copper resistivity at 100 °C. Sweep 3, 5 and 7.5 mm effective width to expose sensitivity to current spreading and pad voids. The extra series loop uses 30 mm of copper and an ideal broadside inductance estimate μ₀ × 0.27 mm × 15 mm / width. This is a sensitivity calculation. It omits two-dimensional spreading, bend ESL, can tolerances beyond ESR, via imbalance, mutual coupling, frequency dependence and wiring.

At 100 kHz with matched 33 mΩ cans, C502 carries 50.98% of the pair current at 7.5 mm width and 52.39% at 3 mm. Ten of the 36 matched points exceed the 52% design target. Opposing ESR variation reaches 58.39% in the sweep. Do not credit the legacy 52/48 split without a field solution or simultaneous can-current measurements at bias, temperature and age. Evaluate a symmetric center-fed layout, screened capacitor pairs or lower loading if the limit cannot be demonstrated. No operating margin is claimed.

## Native models and verification

[Shapes](Shapes/) contains 15 local STEP models for 64 components. The board references these files directly. The [STEP comparison](../mechanical/KiCad3D.csv) matches all 130 component solids to [Power.FCStd](../mechanical/Power.FCStd) by position, area and volume relative to each mounting face. Wire pads and locating holes have no fitted component. Envelopes simplify package details. Use FreeCAD for the installation, insulation and harness geometry.

KiCad 9.0.2 checks cover 83 footprints, 197 numbered contacts, 591 track segments, 113 vias and 15 filled zones. The [capture audit](CapturePins.csv) compares functional pin names and terminal assignments against the circuit definition and earlier studies. The PCB check independently compares the saved board with an exported schematic netlist. It also checks can polarity, TO-220 lead rows and drills, terminal paste exclusions and the local model references.

Follow the [repository checks](../README.md#reproduction). In a disposable copy, regenerate the inputs from the repository root with the following commands. Use KiCad 9 with its stock libraries and Python bindings and a C++17 compiler. Keep the adjacent boost and control libraries and the Shapes folder together.

```sh
python3 -B consolidation/boost/design.py
python3 -B consolidation/boost/footprint.py
/usr/bin/python3 -B consolidation/power/capture.py
/usr/bin/python3 -B consolidation/power/build.py
/usr/bin/python3 -B consolidation/power/audit_capture.py
/usr/bin/python3 -B consolidation/power/check.py
python3 -B consolidation/verify.py
```

If packages or placements change, regenerate the FreeCAD source and run [step_models.py](../mechanical/step_models.py) in the [FreeCAD environment](../mechanical/README.md#rebuild). Rerun the STEP comparison and kit validation. These commands overwrite generated artifacts.
