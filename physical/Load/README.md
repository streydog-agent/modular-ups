# Load · dock and inverter

**Design review · HOLD.** No purchase, physical assembly or energization. [Signoff](../../docs/Signoff.csv) controls. No battery eligibility, complete-product approval or 450 W operating claim follows from a geometric fit. The module ends at the factory face of an intact **MEAN WELL NTS-450-148GFCI**. The [user manual](../../docs/User-Manual.md) identifies the installation and branch-protection decision. Confirm the exact GFCI suffix, earthing, ventilation, protection and fault performance before any operation.

![Packed load module with the GFCI at the left, the reset controls facing forward and the protected docking joint at the right](Views/Packed.jpg)

[**Assembly and handling guide**](Assembly.pdf) · Eight A3 sheets cover both positions, the case seats, transfer keys, PCB carrier, weld details, protected terminals and all twenty conductors. Use the [drawings](Manufacture.md) and actual part records for dimensions. The appliance illustration uses the manufacturer's US enclosure with a provisional face for the GFCI option.

| Review | Start here |
|---|---|
| Open the design | [Load.FCStd](Load.FCStd) in FreeCAD 1.0. One 73 × 28 [populated PCB](../Inverter/README.md), [joint](../Station/README.md#contact-joint), dock, intact inverter envelope, bed, interlocks and 20 conductors. |
| Assemble the kit digitally | [Frames, setup and stowage](Pack.md) · [Poses](Exchange/Poses.csv) · [parts](Exchange/LoadParts.csv) · [envelopes](Exchange/Envelopes.csv) · [motion](Motion.csv) |
| Review wiring | [Wiring](Wiring.md) · [field deltas](Changes.csv) · [power and signals](ControlStock.csv) · [protective bond](Bond.csv) · [source records](Sources.csv) |
| Inspect the article | [Receiving and installation review](Inspection.md) · [A4 gauge](Intake.pdf) · [clearance results](Intake.csv) |
| Estimate stock | [BOM](BOM.csv) · [mass](Budget.csv) · [centres](Centres.csv) · [sheet profiles](Stock.csv) · [DXF](Flats) · [forming](Brake.csv) |
| Review the shop set | [Manufacture](Manufacture.md) · [flat drawings](Fabrication.pdf) · [detail drawings](Machining.pdf) · [hardware](Hardware.md) · [cone seating](Heads.csv) · [local support screen](Sole.csv) |
| Rebuild and challenge | [Replay](Resume.md) · [inputs](Basis.csv) · [native readback](Reopen.csv) |

The [factory face](Views/Factory.jpg) and [rear guards](Views/Rear.jpg) show the service points. The [sectioned dock](Views/Wiring.jpg) and [exploded carrier](Views/Board.jpg) omit neighbouring parts to show the switch bodies, wire entries and target openings.

## Review controls

In FreeCAD open the Review spreadsheet. Use Active = 0 for travel and 1 for the deployed joint. Enter 0 or 1 in Closed, PCB and Routes to hide or show the service panels, board or rolling harness and rocker flap. In deployment, Withdraw ranges from 0 to 28 mm and moves the terminal face for isolated service inspection. It does not animate screw removal. The Stock spreadsheet drives 16 native profiles. The remaining metalwork, wire paths, polarities, fasteners and received geometry regenerate from the Python sources. Restore the original values after trials. Any dimensional change requires regeneration, interference checks and a fresh stock review. Do not sum both wiring states.

## Fixed joint

All coordinates are millimetres in S01. The board transform is (−z−0.04, 169−y, 84−x). Keep the original loaded rail, power cavities, seat key and lock key datums. The dock's direct current path stays off the PCB. [Station](../Station/Exchange/Parts.csv) supplies the four mating sets shown in [the pose table](Exchange/Poses.csv). Count those sets once via the Load BOM and Station's QtyLoadDock column.

* **Carrier.** A stepped dielectric backing frame traps the four bored corners on Ø2.24 pilots. M2.5 fasteners stop inside the PPS posts. The thin bonded bezel extends 0.34 past the target datum, short of the X1 skin. Only J9191 at Y172 Z66 and J9192 at Y172 Z78 remain accessible. Both are blind against S01 and distinct. A 3.8 opening leaves 0.75 radial clearance around the 2.30 target. The 6 mm trial standoff clips a clock trace by 0.0101 mm³ at H1. A 4.4 shoulder leaves 0.60 nominal to copper. Screen pilot-to-hole motion, board hole position, trace etch, mask and pocket location together. At 2.80 maximum hole, 2.20 minimum pilot, 0.10 hole shift and 0.05 trace error the remaining simple stack is **0.15** before shoulder and eccentricity errors. At Ø4.45 maximum and 0.03 eccentricity it narrows to 0.095. A Ø4.8 shoulder fails by 0.05 even before those last two debits. Require measured registration before acceptance. Verify 0.14 film compression and retention after conditioning. The asymmetric fourth-hole pattern rejects reversal.
* **Seat.** A transfer plate attaches to S01 A at Y145 Z11/27 by two M3 screws. It holds the D4DS-K1 at Y75 Z17. The removed INV guard carries a separate tapped stowage plate on its X8.95 bushes. Keep that plate with the guard. A rear-mounted key at Y190.5 looks clear when seated but its bracket intersects 174.405 mm³ of the board substrate after 15 mm of withdrawal. The forward arm avoids this path.
* **Lock.** The common front bridge has a separate boss carrying the second D4DS-K1 at X−42 Y75. Captive mechanical joint restraint is required throughout. The switches prove only tongue insertion. They cannot prove bolt torque, contact continuity, isolation or safe release. Both keys can be engaged on the detached guarded assembly, which has no mating S7 input.
* **Control.** Preserve S90007.11/12 → S90008.11/12 → S9150.11/12 to the resistor. Keep 21/22 empty on both Omron bodies. Use 20 AWG through the Omron contacts, within the 43031-0002 range with only a matched applicator and above the ZBE102 bare-wire minimum. The preliminary 24 AWG schedule conflicts with the [Omron and Schneider instructions](Sources.csv). Validate the measured crimp and wet land against the trial cuts. The stop contact acts on the request. A broken remote lead can permit AC with the OEM switch ON.
* **F2101.** The SCHURTER FEC geometry in [Station](../Station/schurter.py) carries a 0314020.MXP gauge sample. Test the 24 × 102 clear extraction cylinder facing −Y. Contact heat, exit dressing, 10 AWG tab transition, holder short-circuit capability, hot RMS, first-flow and clearing duty remain unproved. At 0.75 and 0.90 illustrative derating, 20 A gives 13.50 A versus a 14.41 A RMS example. [Keep selection open](../../electronics/Inverter/Power.md#dc-current-and-fuse). Never infer dead conductors from an open fuse.

### Joint settings and replay

The [D4NS drawing](https://assets.omron.eu/downloads/latest/datasheet/en/d4ns_d4ns-sk_safety-door_switch_datasheet_en.pdf#page=10) permits 44–46.5 between rear face and key screw axis, ±1 transverse alignment and 0.5–3 shoulder gap. Trials set 45.25 and 1.65. Require the alignment at full insertion and throughout travel. A 1.4 lateral shift interferes with both front keyways. A simple ±0.4 per switch dimension, ±0.4 per key dimension and 0.3 registration error exceed the alignment budget. Individually gauge and adjust each key, check that all three A faces interchange, and retest after vibration and load. Reject an inability to meet both settings. Account for 15 N maximum insertion and 30 N maximum extraction on each switch, without using a tongue as a stop.
