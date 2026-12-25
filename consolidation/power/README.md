# Combined commutation and reservoir PCB

[KiCad 9 project](Power.kicad_pro) · [schematic](Power.kicad_sch) · [PCB](Power.kicad_pcb) · [pin coordinates](interfaces.csv) · [verification](checks.json)

One 68 × 56 × 1.6 mm board replaces the [BoostLeg and BulkBank layouts](../../boards/power/README.md). The input disconnect moves to [Control](../control/). The battery limit remains **10 A total average**, including auxiliary current. The branch limits remain 6 A RMS, 8 A repetitive crest and 240 W mean simultaneously. The original lower scheduling limits and inhibition apply.

**Engineering hold.** No fabrication, purchase, connection or powered work. The converter controller, drivers, trip circuits, proof circuits, supply, protection and discharge hardware needed to operate this stage are incomplete.

## Electrical changes

- C502 and C503 terminate on the same PCB as D503, D504 and the six bypass capacitors. Each positive lead lands on HV_LOCAL and each negative lead lands on PGND. The former J555, J558 and J559 and their two flying wires are gone. This removes the two straight-wire collisions with C502 identified in the [prior review](../../engineering/Review.md).
- Four candidate 70 µm copper layers carry the switched current. F.Cu and In2.Cu reinforce LEG_H and SW1 between the Q502, Q503 and D503 terminals. SW1 reaches J551 on B.Cu with a five-via landing. D502 is the unqualified switch clamp. C504–C509 connect HV_LOCAL to the local return, with eight feed vias and twelve return vias. In1.Cu carries PGND. A second B.Cu return region faces the In2.Cu capacitor feed across the nominal 0.20 mm dielectric.
- J551 takes the switch end of the external L501. Pair the common return J552 with the input path. J553 is OUT_AN and feeds the separate R502 force terminal. J554 is the output return. Keep R502 Kelvin conductors separate from the force path. Never use a drive return for load current.
- J556 carries LO1 and the local Q502 source. J557 carries HO1 and the switching Q503 source. Local series gate resistors R512 and R513 and pull-downs R514 and R515 remain. Bound actual gate loop inductance, common source coupling, gate voltage, dead time, clamp response and power loss. The controller location and gate wiring are unresolved.
- Six front interfaces use local hand-solder footprints with no stencil apertures. Establish wire size, bend radius, protection from the thermal roof, fillet inspection, tooling access and separate strain relief. The reference numbers and polarity must match [interfaces.csv](interfaces.csv). A mating design still needs review.

## Physical fit

Local coordinates use the upper-left corner viewed from F.Cu. In the first source, the front copper maps to (77 − u, 107 + v, 90.5) mm. B.Cu is at Z = 88.9 mm. The nominal gap to the connector backs at Z = 86 mm is 2.9 mm before lead protrusion. H551 and H552 are optional insulated locating holes. The assembly study uses separate edge supports.

**Straight wire exits collide.** The [FreeCAD terminal trials](../mechanical/TerminalTrials.csv) show that 3.6 mm round leads straight from J551–J554 toward Y = 100 mm intersect the M06/M07 reserve. J551 and J554 also hit the relay reserve. A 4.2 × 1.4 mm folded transition envelope clears the nominal model with the two inner exits offset outward by 3.5 mm. This reserves space only. Conductor design, insulation, current capacity, forming, strain relief and installation access remain open.

The four horizontal tab-up TO-220 footprints align the device centers with the existing X = 17.5, 33.5, 49.5 and 65.5 mm roof lanes. Their pad rows lie at Y = 131.35 mm. The contact model reserves Z = 91–96 mm for bodies under separate insulating interfaces to the Z = 97 mm roof. This leaves only 0.5 mm between the PCB front and the nominal body. Confirm package-specific bends, exposed tab voltage, electrical isolation and contact pressure against supplier drawings. The standard footprint contains a tab hole. **No fastener may extend through the board into the cans.** An insulated clamp and independent mechanical support are required.

The rear [custom capacitor footprint](PowerCard.pretty/CP_13x42_Formed_P5.kicad_mod) turns both 5 mm pitch radial leads into the board. Positive is the square pad. C502 and C503 sit at Y = 140 and 155 mm, with bodies along −X. The model reserves 13 mm diameter, 42 mm length, 5 mm vent space and 3.5 mm between sleeve end and drill axis. At Z = 82 mm center the sleeve top is only 0.4 mm below B.Cu. Require approved preforming and independent restraint, check venting, dielectric separation, sleeve tolerances and tab heat. KiCad's 3D view alone cannot establish these clearances. Refer to [FreeCAD](../mechanical/).

## Electrical screening

Each 470 µF can sees the full DC link voltage. The pair stores 1.30 J at nominal 940 µF and 52.5 V. Discharge, contact proof and monitoring remain external. Check isolated energy and recovery against the [bank review](../../engineering/DC.md).

The far C503 path extends 15 mm beyond C502. [sharing.csv](sharing.csv) compares a matched pair and opposite ±10% ESR errors for 20, 33 and 95 mΩ can ESR, 470 µF and 10 nH each. Use hot copper resistivity at 100 °C. Sweep 3, 5 and 7.5 mm effective width to expose sensitivity to current spreading and pad voids. The extra series loop uses 30 mm of copper and an ideal broadside inductance estimate μ₀ × 0.27 mm × 15 mm / width. This is a sensitivity calculation. It omits two-dimensional spreading, bend ESL, can tolerances beyond ESR, via imbalance, mutual coupling, frequency dependence and wiring.

At 100 kHz with matched 33 mΩ cans, C502 carries 50.98% of the pair current at 7.5 mm width and 52.39% at 3 mm. Ten of the 36 matched points exceed the 52% design target. Opposing ESR variation reaches 58.39% in the sweep. Do not credit the legacy 52/48 split without a field solution or simultaneous can-current measurements at bias, temperature and age. Evaluate a symmetric center-fed layout, screened capacitor pairs or lower loading if the limit cannot be demonstrated. No operating margin is claimed.

## Reproduction

Use KiCad 9 with its stock symbol and footprint libraries and Python bindings. From this directory run `/usr/bin/python3 check.py` to repeat the checks. Run `/usr/bin/python3 build.py` in a disposable copy to regenerate the local library, board, schematic and settings.

The audit uses KiCad ERC, DRC with every track error and schematic parity. It checks all 46 numbered pads against both previous card netlists after eliminating four wire lands, and independently verifies each pad function against M05/M11 intent or the external interface map. It also checks physical device rows, capacitor polarity and absence of paste on wire lands. These checks establish local connectivity only.
