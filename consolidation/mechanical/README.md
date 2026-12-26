# Battery module with Control C and the KEMET APL90

**Keep two rigid PCBs for the routed circuitry in each source.** One sits below the dock wiring. The other puts the switching devices at the cooled roof and one APL90 polymer capacitor above L501. The 86 mm chain pitch, dock and enclosure stay unchanged. **Engineering hold** applies to fabrication, assembly and operation. Pending circuits, terminations, insulation and retention can still change the layout and board count.

**Find U501 on the underside of [Power.FCStd](Power.FCStd).** The U501 group contains the case, pin-one index, exposed pad and 48 leads. M11 contains the local support components. M05 contains the board, terminals, power switches and reservoir. Links shows the four candidate copper exits.

**Open [Control.FCStd](Control.FCStd) on B.Cu** for the phase logic and local bias supply. Flip to F.Cu for the input disconnect, guard and interlock. [Harness.FCStd](Harness.FCStd) isolates the 13 connections, 26 joint allowances and seven restraints. Toggle the Stakes group to see the wire paths inside the restraints.

Open [Source.FCStd](Source.FCStd) for the installed boards and harness. Toggle Housing, Cooling, Dock and Reserved in the tree to inspect the enclosure and reserved spaces. [Source.step](Source.step) includes all groups in module coordinates. [ExitStudy.step](ExitStudy.step) isolates the four proposed Power links and four Control wire trials. Its Power geometry duplicates the installed links. Open [Deployed](Deployed.FCStd) and [Packed](Packed.FCStd) for the three-source kit.

### Native KiCad 3D view

Open [Power.kicad_pro](../power/Power.kicad_pro) in KiCad 9 and switch to the PCB 3D Viewer for the components and copper together. Flip the assembly to see U501, the pin-one index and the horizontal polymer reservoir C502. Keep the [local model directory](../power/Shapes/) in place. It contains the same envelopes as Power.FCStd, including 48 separate controller leads, a pin-one mark, exposed pad and formed power-device leads. Most passives use rectangular tolerance envelopes.

[Control.kicad_pro](../limits/Control/Control.kicad_pro) uses its own [local shapes](../limits/Control/Shapes/). The [Control export check](../limits/fit/KiCad3D.csv) covers 164 populated components and 518 solids. Inspect the indexed phase engine and the nearby clock packages on B.Cu. JP602 remains open.

The [Power export check](KiCad3D.csv) compares 63 components and 131 solids after accounting for KiCad 9.0.2's mounting-face offsets in the exported STEP file. It uses centroid, volume and surface area to detect reversed components, stale dimensions or misplaced models. The complete installed model includes additional wire ends, insulation, support and enclosure geometry. Use the installed assembly for clearance review.

## Why two

The [area screen](OneBoard.csv) retains both routed floorplans without sharing area across opposite faces or moving infrastructure. The two board outlines total 11,228 mm². The proposed internal bounds span 74 × 149.5 × 88 mm. The table gives generous upper bounds for one axis-aligned flat board, before insertion, retention and edge margins.

| Plane | Usable area at most, mm² | Constraint |
| --- | ---: | --- |
| XY | 11,063 | Full width and depth |
| XZ | 6,512 | Full width and height |
| YZ near a side | 8,564 | Exclude an 82 × 56 rectangle inside a J105 termination keepout |
| YZ through the center | 11,173.45 | Exclude a 28.4 × 55.4 rectangle in L501, four Ø10 feedthroughs and the Ø11 control bundle |

The center bound applies at X = 28–58 mm. Each tee contains the corresponding circular feedthrough section. [FreeCAD trials](SinglePlaneTrials.csv) also place smaller 70 × 138 mm sheets at the roof and mid-height and a 138 × 84 mm sheet vertically at the center. They intersect 5, 19 and 15 retained objects respectively. Extending the floor card under L501 leaves 0.4 mm above it. Placing the horizontal 8.5 mm APL90 case over that extension at its existing XY location overlaps the magnetic envelope by 11,308 mm³.

A denser double-sided placement, angled assembly, rigid-flex or a redesigned magnetic and cooling stack could change the answer. This screen applies to retaining the present floorplans and fixed architecture. A compact single-board alternative would need a new layout, a short commutation path and a validated heat path to the roof.

## Installed coordinates

All positions use mm. The local KiCad origin is the upper left of each outline looking at F.Cu. Positive t points out of F.Cu. The back is at t = −1.6. See [terminal centers](Lands.csv), [Power footprints and package limits](PowerBounds.csv), [all solid bounds](Inventory.csv) and [station placements](Poses.csv).

| Board | Module coordinates (X, Y, Z) | Laminate bounds | Functions |
| --- | --- | --- | --- |
| [Control](../limits/) | (8 + u, 25 + v, 14 − t) | X 8–78, Y 25–131, Z 14–15.6 | Guard, interlock, phase logic, bias supply and input disconnect |
| [Power](../power/) | (77 − u, 107 + v, 90.5 + t) | X 9–77, Y 107–163, Z 88.9–90.5 | U501 boost control, gate drives, bypass, switching devices and reservoir |

The clock land rows at X = 42.5 and 49.5 mm pass between the sensing and M04/M08 volumes. The four TO-220 centerlines remain at X = 17.5, 33.5, 49.5 and 65.5 mm with lead rows at Y = 131.35 mm. Their tabs face the separate 1 mm insulating interfaces.

### Polymer reservoir C502

The [KEMET APL90A821LH080](https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf#page=2) replaces both radial electrolytics. Inspect C502 in the Power detail, then the jacket, both clamps and the insulated seats under **Supports** in the installed source. Toggle **Reserved** to see the vent path and shunt envelope. The installed body uses the maximum 54.3 × 24.5 × 8.5 mm limits at X = 11.2–65.5, Y = 135.25–159.75 and Z = 77.75–86.25. The positive mark is beside pin 1 on the face toward L501. The full length allowance L2 = 56.9 mm ends at X = 8.6. A simplified 10 mm wide vent projection spans the last 2.6 mm. The wall is 2.6 mm beyond that end and the model explicitly keeps the first 2.0 mm of the relief path unoccupied. Confirm the actual vent size, minimum free path, gas discharge direction and dielectric distances with the supplier before approving the case.

- **Leads.** [The preform study](APLLeads.csv) uses the straight A termination with 1 mm wire, nominal 10 mm pitch and a custom bend toward Power. The lead exits follow the case center plane at Z = 82. The two holes at X = 73 align with positive HV_LOCAL at Y = 152.5 and PGND at Y = 142.5. The trial centerline has a 7.5 mm setback from the face, 1.5 mm bend radius and 9.4 mm rise to the trimmed tip. The developed length is 16.26 mm. The termination A stock lengths of 42 and 40 mm allow trimming. The end seals are clearance proxies. The specified ±1 mm pitch variation could require a lateral correction of 0.5 mm per wire. The 1.4 mm hole leaves only 0.20 mm nominal radial clearance. A fixture must set final pitch to the actual finished holes without loading the seals. Obtain approval for lead forming and check solder fill and sealing integrity.
- **Retention.** The [two bands](Clamps.csv) wrap an open-ended 0.25 mm insulating jacket. Each 4 mm wide band is 0.75 mm thick and attaches to the underside of Power through a 4 × 13 × 1.65 mm insulating seat and bond allowance. The 14 g catalog weight at an assumed 30 g gives 4.12 N. Loading a single seat at half effective area gives 0.158 MPa mean shear. The two seats clear the nearest modeled drill edges by 2.75 and 3.75 mm. Specify compliant take-up for smaller cases. Prove clamp pressure, adhesive compatibility, dielectric strength, board deflection, peel, shock, heat and vibration on assembled samples. Keep both the safety vent and the electrode seals clear. The support geometry is a proposal and carries no structural or thermal rating.
- **R502.** The provisional shunt space now spans X = 69–78, Y = 133–162 and Z = 16.5–79.5. This 9 × 29 × 63 mm reservation exceeds the original 8 × 29 × 70 mm volume by 1.25%. The shorter, wider shape clears the APL90 leads and J563 exit. Confirm the shunt and conductor layout in this envelope. R8400, its high-current joints and the five additional Control C signal connections still require installation and a new fit review.

The [change list](Delta.csv) tracks replaced or reserved bodies from [L3.2](../../l32/mechanical/source/). The previous M01, M12, M18 and local capacitor board blocks yield to the new layouts. R502 has a dedicated external volume. M02P, M02N and M03 share a sensing reservation at X = 9–41, Y = 18–40, Z = 15.6–80.6 mm. M04/M08, M06/M07 and the clock loom retain provisional volumes. None of these volumes establishes that the outstanding functions fit on the two routed PCBs. The former M18 phase card site now overlaps Power. Control now carries the clock receiver, phase engine, qualification logic and local bias converter. The original M04/M08 and M06/M07 allocations remain intact while the other supply, sensing, supervisory and protection functions are unresolved.

## Controller and current feedback

[U501 pad coordinates](U501.csv) use the actual KiCad placement. Pin 49 is at X = 34, Y = 119 and Z = 88.9 mm. The PHP0048C body faces down. The model checks the mirrored pad sequence against the [TI drawing 4226381/A](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf). It uses a 7.2 mm body, 9.2 mm span, 1.2 mm total height, 0.08 mm seating allowance and 4.6 mm exposed pad. The lead profile, index mark and molding are simplified. Verify mold flash, fillets, pad 49 solder coverage, thermal vias and the heat path on an actual assembly.

The following package envelopes include external terminations. Add the 0.08 mm seating allowance to each height. Final component selection still requires thermal and electrical review.

| Reference | Package or device | X × Y × height before rotation, mm | Drawing |
| --- | --- | --- | --- |
| D511 | DFLS1100Q-7, PowerDI123 | 3.90 × 1.93 × 1.00 | Diodes DS30497 Rev 15-2 |
| D512 and D513 | BAT54HT1G, SOD-323 | 2.70 × 1.35 × 1.00 | onsemi case 477, 98ASB17533C issue L |
| Q570 | BSS138W-7-F, SOT323 | 2.45 × 2.20 × 1.10 | Diodes DS30206 Rev 16-2, A1 + A2 maxima |

## Installed harness

[Signal paths](SignalPaths.csv) use the actual Power and Control pads. The eleven new Control B.Cu lands sit on Y = 99 at 2 mm pitch from X = 11 through 31 mm. In ascending X order they are J671, J670, J672, J676, J677, J681, J675, J673, J678, J674 and J682. Each mates to the like-named Power net at its J5xx counterpart. Moving the row left preserves J104, which has just 0.70 mm above Control.

The harness uses Ø0.60 mm insulated sweeps with a minimum axis radius of 1.80 mm. The eleven wires form three rows between P4 and the data bundle, merge into a vertical row at X = 31 to the left of J104, then fan out below the fixed dock. The Kelvin pair descends separately, crosses beneath the floating dock and turns around the right edge of Control. [Bend coordinates](SignalBends.csv) give tangent intersections before rounding. The combined axis length is 1,289.47 mm between joint allowances.

| Function | Power | Control | Axis length, mm | Estimated wire at 100 °C, mΩ |
| --- | --- | --- | ---: | ---: |
| Bias supply | J570 | J670 | 108.395 | 50.11 |
| Bias return | J571 | J671 | 112.511 | 51.96 |
| CSA1 | J579 | J567 | 107.924 | 49.82 |
| CSB1 | J580 | J566 | 106.475 | 49.17 |

[Wire estimates](WireStudy.csv) use 0.0507 mm² copper, 17.24 nΩ m at 20 °C and 0.00393/K. They include 1.30 mm per joint, reduced to 1.15 mm on the shunt end, and a 1% forming allowance. Contact resistance, stranding and solder wicking remain unmeasured. The 1,336.20 mm budget is for analysis only. Verify the actual gauge, insulation, bend rating, slack, voltage drop, common-mode pickup, current-sense response and edge timing with a sample harness before fixing lengths.

### Restraint and dimensional checks

- [SR1–SR7](StrainRelief.csv) represent insulating material formed around the wires in a fixture. SR1 and SR2 support the Power and Control rows. SR3 and SR4 restrain the two faces at the Kelvin turn. SR5 is a supported comb on Control. SR6 and SR7 hold the relative spacing midway between boards and have no housing attachment. Choose a dielectric compatible with the jacket, board coating, operating temperature and rework procedure. Check curing, edge abrasion and peel on coupons.
- [Joint fit](JointFit.csv) checks all 26 joint envelopes within their rounded lands. The minimum nominal inset of 0.20 mm leaves 0.05 mm after 0.15 mm total relative error. The 0.05 mm elevation at a contact is the modeled copper thickness. Solder wetting, crowding, fillets and strain relief efficacy still require samples.
- [Harness clearances](HarnessClearance.csv) cover all 78 wire pairs, the nearest external body and component to each wire and restraint, and the nearest restraint to each joint. The minimum jacket gap is 0.20 mm between Kelvin wires. The trial budget gives each wire 0.025 mm radial growth and 0.05 mm lateral wander. The tightest sidewall gap is 0.50 mm. Its budget includes 0.025 mm radial growth, 0.15 mm wire placement, 0.15 mm fixture position and 0.125 mm motion. Both leave only 0.05 mm. Restraint checks allow 0.15 mm on each solid plus 0.125 mm motion. Stake to joint allows 0.10 mm per feature. These are proposed dimensional targets. Independent 0.5 mm relative motion consumes several gaps.
- [Anchor loads](AnchorLoads.csv) assign the entire loom inertia to each board anchor separately. The mass estimate uses the 0.65 mm upper jacket diameter, densities of 8.96, 2.2 and 1.5 g/cm³ for copper, insulation and restraint respectively, and excludes the solder. A 30 g test scenario puts about 0.59 N on one anchor. At half effective footprint the largest mean shear demand is 0.28 MPa at SR3. Peel, comb bending, resonant response and insertion loads need separate tests.

Fixture the boards at the installed spacing before forming the wires. Prove that both ends can be attached and inspected before adding the restraints and closing the dock. Verify continuity and polarity with no energy applied. Test the assembly sequence, flex life, retention, shock, temperature and dielectric separation on representative samples. No production wire, adhesive or qualification rating is selected here.

## Formed power exits and device leads

The [exit tests](TerminalTrials.csv) compare the straight Ø3.60 mm lead with a formed copper transition at each J551–J554 pad. All four straight paths intersect M06/M07. J551 and J554 also hit K501. The modeled [links](Links.csv) rise 4.60 mm in two 48° bends with a 1.20 mm inside radius. J551 offsets −3.50 mm in X and J554 offsets +3.00 mm to straddle the K501 allocation. Each link occupies a 3.20 × 0.30 mm annealed copper blank, a 3.20 × 4.80 × 0.20 mm bond allowance and a 3.60 × 0.60 mm outer insulating envelope. They end at Y = 100 mm. Their overhead portions leave 1.20 mm to the roof and 1.20 mm to the logic reserve. The jackets have 1.40 mm pair separation.

The resistance estimate uses 1.724 × 10⁻⁸ Ω m at 20 °C and 0.00393/K. It accounts for narrower effective section across the diagonal web. At 100 °C and a test value of 10 A DC, the worst modeled segment alone dissipates about 48 mW. Confirm forming strain, plating, cover retention, joints, current crowding, switching inductance, vibration and temperatures before relying on the geometry. The wire connection or continuation beyond the modeled section remains open.

[Device lead checks](Formed.csv) use [TI KCS0003B drawing 4222214/B](https://www.ti.com/lit/ds/symlink/csd19536kcs.pdf) and [ST DS5095 Rev 2, table 4](https://www.st.com/resource/en/datasheet/stps30100st.pdf). The prior 1.10 mm drill could not pass the maximum 0.88 × 0.70 mm diode lead on the diagonal. The MOSFET lead maximum is 0.90 × 0.47 mm. The 1.40 mm design diameter leaves 0.138 mm nominal radial clearance for the diodes and 0.192 mm for the MOSFETs before hole tolerances, misalignment and lead pitch variation. Confirm finished holes and insertion with the board house.

Moving the cases to Y = 137.65 mm leaves at least 0.77 mm from the wide lead shoulder to the start of the bend. The 1.60 mm centerline bend preserves at least 2 mm of untrimmed lead length in this geometric estimate. The four package envelopes remain over separate insulating interfaces. Use an independent insulated clamp after qualification. The PCB access holes are at Y = 148.01 mm. The package holes are now at Y = 150.60–150.65 mm. Keep all four bores free of through-board fasteners, which could enter the capacitor space.

## Fit checks and open work

- The [source audit](Audit.csv) covers 580 features representing 1,809 solids. The broad phase found 560 candidate pairs for the detailed intersection check. [Interference tests](Interference.csv) found no pair with common volume above 0.00001 mm³ among changed parts or against retained objects. That check excludes unchanged pairs and pairs within a compound. The script reopens the source and all three native details and checks the source STEP solid count and volume.
- The model imports the board outline, contact pads and component holes from KiCad. The land solids are 0.05 mm thick. [Controller package assumptions](driver.py) use explicit component allowances. Older small devices use an approximate body occupying 74% of each footprint bound. The [rear Control model](backface.py) uses nominal package bodies, simplified rectangular terminations and the height allowances in [placement.csv](../limits/Control/placement.csv). JP602, R535, R546, R8405 and R8408 remain unpopulated. The [second Control check](ControlBounds.csv) tests the full KiCad bounds of 169 packages including the five unfilled positions against external solids, [cable segment bounds](SignalRegions.csv) and the four Control wire trials. On B.Cu, the smallest external gap for a populated footprint is 0.725 mm at U612 beside F501. The unpopulated JP602 option has 0.60 mm. R8310 and R8311 clear their respective fuse envelopes by 2.95 mm. These checks omit actual solder profiles, vias, copper tracks, some hardware, full power cabling and production tolerances.
- [Clearances](Clearance.csv) show 2.65 mm from the maximum case to Power and 3.75 mm from C502 to L501. The two band clamps reduce the winding clearance to 2.75 mm. The intended seat contacts bridge the space to Power. Verify tolerances, electrical separation, clamp load, board bow, vibration, temperature and venting. The thermal interface uses the full 1 mm to the roof. The sensing and M04/M08 reservations touch the rear Control face. Allow insulation and restraint before installing those functions. The eight edge seats represent support positions only. The two polymer clamps have additional dedicated seats.

The full source including dock details spans X = −1.5–93.5, Y = 0–173.75 and Z = 0–112 mm. The script records both PCBs in packed, deployed, upgrade and 14-source expansion poses. The [packed and deployed kit checks](../review/Kit.csv) include the other modules. For each configuration the check reuses intersections between identical source parts under a common rigid transform. Every pair between different units uses the installed geometry. Independent audits of [Power](InstalledPower.csv), [Control C](InstalledControl.csv), the [harness](InstalledHarness.csv), [supports](InstalledSupports.csv) and [reserved space](InstalledReserved.csv) compare the saved solids in all six placements with their standalone detail or source groups. The supports check includes both C502 clamps, seats and the dielectric jacket. The reserved check includes vent access and the revised R502 space. They check each solid's volume, surface area and centroid after removing the module translation. The 450 W class kit retains the **314 × 282 × 224 mm** case, **19.834752 L nominal**. The loaded kit still requires a physical gauge test.

## Rebuild

Run from the repository root with KiCad 9 Python bindings and the Debian FreeCAD modules.

```sh
/usr/bin/python3 consolidation/review/extract.py
bash consolidation/mechanical/run.sh
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B consolidation/kit.py --parallel
/usr/bin/python3 -B consolidation/mechanical/kit_audit.py
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B consolidation/mechanical/step_models.py
/usr/bin/python3 -B consolidation/mechanical/check_step.py
bash consolidation/limits/fit/run.sh
```

Omit `--parallel` to run the two configurations sequentially. The source model uses current Power and Control C geometry, the controller circuit list and the original module shell. The STEP check compares both active boards with their fitted KiCad models. Regenerating STEP files can change timestamps without changing geometry. The kit uses this source, the separate tail and the retained clock master. The [revised controller termination and pocket](../head/Head.FCStd) remain a separate internal fit study. The packed kit uses the prior head and its existing external dimensions.
