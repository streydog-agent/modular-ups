# Power PCB with local boost control

[KiCad project](Power.kicad_pro) · [Schematic](Power.kicad_sch) · [PCB](Power.kicad_pcb) · [Power.FCStd](../mechanical/Power.FCStd) · [Native checks](checks.json) · [Controller calculations](../boost/README.md)

**U501 is on the underside, between the two horizontal capacitors and the row of signal lands.** Open the KiCad board, use Find on U501 and select B.Cu. Its center is (43, 12) mm in the top projection. In the installed source this puts its exposed pad at (34, 119, 88.9) mm. The [offline viewer](../review/Explore.html) opens on the controller and identifies each pin.

![LM5170-Q1, shunt connections and bootstrap network](../review/Controller.png)

The 68 × 56 × 1.6 mm board contains the LM5170-Q1, local bias filtering and programming networks, gate drives, switching leg and reservoir. It replaces [BoostLeg and BulkBank](../../boards/power/README.md). The input disconnect and R501 stay on [Control](../control/). The design retains **10 A total average input** including auxiliaries, with simultaneous 6 A RMS, 8 A repetitive crest and 240 W mean branch limits. Lower scheduling limits still apply.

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

- C502 and C503 connect directly to HV_LOCAL and PGND. Removing J555, J558 and J559 eliminates the flying reservoir wires. C504–C509 bypass the leg. In2.Cu carries the can feed opposite the B.Cu return region. In1.Cu carries PGND. The proposed stack uses four 70 µm copper layers. The controller’s 0.50 mm pitch and 0.30 mm lands leave 0.20 mm between pads. Power now uses 0.20 mm minimum copper clearance and trace width across the project, down from 0.30 mm clearance and 0.25 mm width. The 0.30 mm hole clearance, 0.45 mm board edge clearance and 0.40 mm zone clearance are retained. No DRC exclusions are used. Review heavy-copper etching and voltage separation before choosing a manufacturing process.
- The F.Cu switch feed from J551 leaves the back face available for the controller. F.Cu and In2.Cu reinforce SW1 and LEG_H along the device row. J551 reaches the switch end of external L501. J552 is its paired return. J553 feeds external R502 at OUT_AN and J554 is the output return. Reserve dedicated sense conductors at R502. D502 is an unqualified switch clamp.
- The nominal 2.250 V command can exceed the 10 A battery limit with shunt and controller tolerances. The [offline command calculation](../boost/Command.csv) reduces the low-voltage target to 2.182931 V and falls further at high input voltage. The [Control limiter](../aux/) now supplies a bounded analog command and secondary FAST_TRIP detector using separate force-pad taps. The [phase logic](../phase/) gates operation. Verify execution, latched shutdown, physical interruption, clock loss, bootstrap limits and differential sense protection. The chip’s startup switch test remains disabled.

## Physical fit

Local coordinates use the upper-left corner viewed from F.Cu. The front maps to (77 − u, 107 + v, 90.5) mm. B.Cu is at Z = 88.9 mm. The nominal gap to the connector backs at Z = 86 mm is 2.9 mm before lead protrusion. H551 and H552 are optional insulated locating holes. The assembly study uses separate edge supports.

The four [formed copper links](../mechanical/Links.csv) and their insulation replace straight wires that collided with the logic and relay volumes. Each 3.2 × 0.30 mm copper transition stops at Y = 100 mm. The [13 harness conductors](../mechanical/SignalPaths.csv) connect the two Kelvin taps and eleven other leads to Control. Qualify the modeled routes, joints, current capacity, insulation, restraint and tool access before using the assembly.

The four horizontal tab-up TO-220 footprints align the device centers with the existing X = 17.5, 33.5, 49.5 and 65.5 mm roof lanes. Their pad rows lie at Y = 131.35 mm. The contact model reserves Z = 91.3–96 mm for the switch bodies and 91.4–96 mm for the diodes under separate insulating interfaces to the Z = 97 mm roof. This leaves only 0.8 mm between the PCB front and the nominal body. Confirm package-specific bends, exposed tab voltage, electrical isolation and contact pressure against supplier drawings. The standard footprint contains a tab hole. **No fastener may extend through the board into the cans.** An insulated clamp and independent mechanical support are required.

The rear [custom capacitor footprint](PowerCard.pretty/CP_13x42_Formed_P5.kicad_mod) turns both 5 mm pitch radial leads into the board. Positive is the square pad. C502 and C503 sit at Y = 140 and 155 mm, with bodies along −X. The model reserves 13 mm diameter, 42 mm length, 5 mm vent space and 3.5 mm between sleeve end and drill axis. At Z = 82 mm center the sleeve top is only 0.4 mm below B.Cu. Require approved preforming and independent restraint, check venting, dielectric separation, sleeve tolerances and tab heat. KiCad's 3D view alone cannot establish these clearances. Refer to [FreeCAD](../mechanical/).

## Electrical screening

Each 470 µF can sees the full DC link voltage. The pair stores 1.30 J at nominal 940 µF and 52.5 V. Discharge, contact proof and monitoring remain external. Check isolated energy and recovery against the [bank review](../../engineering/DC.md).

### Center-fed capacitor pair

![Saved In2 and B copper and modeled branch current versus frequency](Balance.png)

The earlier copper fed C502 first and added 15 mm each way to C503. The [revised layout](reservoir.py) uses a broadside pair on In2.Cu and B.Cu, with a 4.7 mm trunk, a 2.8 mm transverse feed centered at Y = 40.5 mm, and two mirrored arms around the D504 tab hole. Eight return stitches meet In1 upstream. The In1 plane stops above the cans, so neither PGND barrel can bypass the intended branch geometry. The two faces have opposite-polarity pad clearances. All 83 component transforms and 591 routed track segments are unchanged. Only zone boundaries and stitching changed. The shield clears both locating holes by explicit corner setbacks.

[Mesh.csv](Mesh.csv) uses the **saved KiCad filled polygons**. The [solver](balance.py) samples each face on 0.25, 0.125 and 0.10 mm grids and solves a square-resistor network. It holds the incoming trunk at Y = 28 mm equipotential, merges each pad into one terminal, and injects unit current into each can in turn. Subtracting the mutual term from each driving-point resistance separates the two branch impedances from the common path. The hot sheet uses 70 µm copper and 1.724 × 10⁻⁸ Ω·m at 20 °C with a 0.00393/K coefficient to 100 °C.

At 0.10 mm mesh spacing the model predicts **2.268 and 2.299 mΩ** for the C502 and C503 supply-plus-return branches. The common portion below the cut adds 2.275 mΩ. For 5 A RMS into the pair split evenly, this region alone dissipates about 85 mW. Add upstream common copper, vias, leads and local current crowding before thermal qualification. The narrowest branch section is 2 mm. Field spreading, high-frequency resistance, via inductance and actual stackup need verification.

The inductance proxy uses μ₀ × 0.27 mm times the average of the two face square counts. This yields 1.189/1.205 nH for the two branches. The approximation assumes opposing currents on parallel layers, ignores fringing and lead mutual coupling, and becomes less representative where the pads separate.

| Ripple sensitivity | Largest modeled can fraction |
| --- | ---: |
| Matched 470 µF, 10 nH, three ESR values and four spot frequencies | 50.036% |
| Opposite ±10% ESR, same spot frequencies | 54.89% |
| Broader matched sweep | 50.074% |
| Screened pairs including residual arm imbalance | 51.20% |
| Opposite ±10% ESR including residuals | 54.95% |
| Unsorted ±10% ESR with ±20% C and ESL illustration | 60.00% |

[sharing.csv](sharing.csv) covers 20, 33 and 95 mΩ can ESR at 120 Hz, 90 kHz, 100 kHz and 1 MHz on each of the three numerical grids. All 36 matched results stay below 52%. At 33 mΩ and 100 kHz on the finest grid, C502 carries 50.022% by magnitude. The ratios use |Zother / (Z502 + Z503)|. Because the branch phases may differ, their magnitudes need not add to 100%.

[Pairing.csv](Pairing.csv) spans 1,029 frequency samples from 120 Hz to 1 MHz, three grids, three mean ESRs, three mean capacitances from 376 to 564 µF and three mean lead ESLs from 8 to 12 nH. The copper inductance multiplier varies from 0.5 to 2. The screened cases add opposite ±0.10 mΩ and ±0.10 nH residuals per arm. This is a sensitivity range, independent of the actual distribution of purchased parts.

**Screen pairs using m = |X₁ − X₂| / (X₁ + X₂).** Target m ≤ 2% for ESR and ≤ 1% each for capacitance and ESL, corresponding to largest-to-smallest ratios of 1.0408 and 1.0202. For the screened C, ESL and copper cases, solving |Zother| ≤ 0.52 × |Z502 + Z503| for opposing ESR variation yields a limiting m of 3.837%. Equal and opposite ESR shifts preserve the denominator. The stricter 2% target retains modeling margin. Verify actual ESR versus frequency, temperature, DC bias and age. Measure both can currents simultaneously under load, clock disturbance and removal. The pair model excludes interaction with the ceramic bank, source wiring and inverter. Revisit upstream loop inductance and link overshoot because of the longer common feed. The 52% split and can ripple rating remain unqualified.

## Native models and verification

[Shapes](Shapes/) contains 15 local STEP models for 64 components. The board references these files directly. The [STEP comparison](../mechanical/KiCad3D.csv) matches all 130 component solids to [Power.FCStd](../mechanical/Power.FCStd) by position, area and volume relative to each mounting face. Wire pads and locating holes have no fitted component. Envelopes simplify package details. Use FreeCAD for the installation, insulation and harness geometry.

KiCad 9.0.2 checks cover 83 footprints, 197 numbered contacts, 591 track segments, 116 vias and 15 filled zones. The [capture audit](CapturePins.csv) compares functional pin names and terminal assignments against the circuit definition and earlier studies. The PCB check independently compares the saved board with an exported schematic netlist. It also checks can polarity, TO-220 lead rows and drills, terminal paste exclusions and the local model references.

Follow the [repository checks](../README.md#reproduction). In a disposable copy, regenerate the inputs from the repository root with the following commands. Use KiCad 9 with its stock libraries and Python bindings, NumPy, SciPy, Matplotlib for the figure and a C++17 compiler. Keep the adjacent boost and control libraries and the Shapes folder together.

```sh
python3 -B consolidation/boost/design.py
python3 -B consolidation/boost/footprint.py
/usr/bin/python3 -B consolidation/power/capture.py
/usr/bin/python3 -B consolidation/power/build.py
/usr/bin/python3 -B consolidation/power/audit_capture.py
/usr/bin/python3 -B consolidation/power/check.py
/usr/bin/python3 -B consolidation/power/draw_balance.py
python3 -B consolidation/verify.py
```

If packages or placements change, regenerate the FreeCAD source and run [step_models.py](../mechanical/step_models.py) in the [FreeCAD environment](../mechanical/README.md#rebuild). Rerun the STEP comparison and kit validation. These commands overwrite generated artifacts.
