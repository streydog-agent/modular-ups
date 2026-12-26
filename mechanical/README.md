# DP2 · Direct-mounted power assembly

**HOLD for engineering review.** Both 10 µH AGP2923-103KL inductors and the existing APL90 reservoir now terminate directly on Power. The two front extensions free the back of the board for these three parts. Each source still contains two PCBs. The clearance checks below apply to the modeled parts and specified sensitivities. **C502 is inverted** in the illustrated source. The vendor documents upright through horizontal mounting. No operating pose has been approved. Hardware qualification, procurement and energized operation remain on hold.

**Start with the assemblies in this directory.** The [component models](parts/README.md) supply housing, controller and dock geometry. The [kit code](kit/) positions the case, clamps and auxiliary hardware. [Assembly tools](tools/) build and inspect the active boards. [Reports](reports/) hold the matching inventories and check results.

![Power module with the two inductors, cooling pads and inverted capacitor on the populated board](views/Direct.png)

| Seated model | FreeCAD | STEP | Inventory | Interference screen | Native and STEP readback |
|---|---|---|---|---|---|
| One source | [Source.FCStd](Source.FCStd) | [Source.step](Source.step) | [777](reports/Source.csv) | [Source](reports/SourceAudit.csv) | [Results](reports/SourceReopen.csv) |
| Packed kit | [Packed.FCStd](Packed.FCStd) | [Packed.step](Packed.step) | [3,432](reports/Packed.csv) | [Packed](reports/PackedAudit.csv) | [Results](reports/PackedReopen.csv) |
| Deployed kit | [Deployed.FCStd](Deployed.FCStd) | [Deployed.step](Deployed.step) | [3,432](reports/Deployed.csv) | [Deployed](reports/DeployedAudit.csv) | [Results](reports/DeployedReopen.csv) |

In Source, toggle a deck with Space. The housing, dock, trunk, fan, outer cooler and reserved volumes start hidden. The **Inspection only / poses in mm** sheet (Review) accepts 0 to 45 mm in **B2** for an exploded inspection. Return to 0 mm for measurement. Power includes both inductors, their copper walls and solder. Supports includes their independent floor mounts and the capacitor restraints. Cooling contains the collectors, insulating stack and diode pads. The exploded display illustrates grouping only. Its displacements do not certify assembly motion.

Each native source part has editable placement, a persistent inventory key and a generated solid or compound. The kit files group the same members into decks for performance. Open Packed with Lid and Clips hidden, then toggle either to see the closed case. All STEP files include hidden solids at rest. Regenerate geometry from [KiCad](../electronics/), [assembly code](tools/assemble.py) and [hardware dimensions](tools/hardware.py) to revise individual shapes. Pictures selectively hide layers and add inspection legends.

## Board and terminal registration

Power spans **68 × 85 mm overall**. Two 17 × 29 mm wings and two R0.80 inside corners take laminate area before drilling from 3,808 to **4,794.275 mm²**, up 25.9%. The opening preserves K501 and the inter-board loom. Both electronics clusters formerly at the rear now occupy the wings.

| PCB | KiCad local coordinates → station X, Y | Front Z | Back Z | Fitted STEP bodies |
|---|---|---:|---:|---:|
| Power | 77 − u, 107 + v | 90.5 | 88.9 | 128 |
| Control | 8 + u, 25 + v | 14 | 15.6 | 245 |

All dimensions are in mm. +X points to the tail, +Y to the rear, +Z toward the roof. Local v starts at −29 on Power. [Extraction](tools/extract.py) reads the real [outline and milling arcs](reports/Outline.csv), [540 footprints](reports/Components.csv), [1,498 numbered pad faces](reports/Lands.csv), [30 drills](reports/Drills.csv) and project-local STEP digests. The 1.60 Power envelope includes 1.16 dielectric, six 0.070 copper layers and two 0.010 masks. On the installed card, the outer copper lies at Z88.91–88.98 and 90.42–90.49, with the outer masks at 88.90 and 90.50. The six plated inductor and reservoir terminals use 12 recessed rings, with 0.010 mask relief and solder volumes beginning at the exposed copper. Six further recesses accept the masked thermal witnesses on the Cooling deck. Hiding Cooling exposes these local cuts. Other numbered contacts use K01's 0.05 allowance beyond the mask plane for solder and component seating. Elsewhere the laminate represents the stack as a whole. Routing, tenting, resin, ordinary fillets and vias are absent from these solids. KiCad controls manufacturing data.

![Power viewed from the solder side, with the two magnetic pin fields and reservoir leads exposed for inspection](views/Power.png)

| Part | Center X, Y | Contact 1 | Contact 2 |
|---|---|---|---|
| L501 | 38, 148.75 | L1_IN at 35.385, 157.005 | SW1 at 40.615, 140.495 |
| L502 | 19, 148.75 | L2_IN at 16.385, 157.005 | SW2 at 21.615, 140.495 |
| C502 | 60, 147.5 | CAP_P at 60, 152.5 | PGND at 60, 142.5 |

[Registration](reports/Registration.csv) matches all 14 STEP leads to actual board openings. The inductor check independently maps [Coilcraft drawing 932-2](../verification/magnetics/) using X = Xc + y_down, Y = Yc − x_right. The four rectangular blades enter plated 1.54 × 4.83 **round-ended** slots. The eight Ø1.22 support pins enter Ø2.24 NPTHs without numbers, assigned nets or plated walls. Each force terminal and each C502 lead has a 0.025 copper wall allowance outside its intended finished opening, a filled joint witness and a 0.38 solder lip. Confirm finished dimensions, annular coverage and selective solder specifications with the fabricator. No formed phase links, link yokes, E55, auxiliary inductor PCB or remote capacitor feeder remain.

![Underside view of both reactor bodies, straight-lead capacitor and front extensions](views/Mount.png)

### Insertion and support

* **Use a fixture for insertion.** A 0.76 × 3.81 blade has 0.39 side clearance on the straight walls, but the minimum at its corners is **0.309565**. The transverse 0.15 displacement screen clears all blades and support pins. The 0.45 displacement screen intersects all four blade slots. The one-axis sensitivity alone gives no simultaneous XY or yaw limit. The guided screening budget below is tighter. Check actual blade section, pin pattern, skew, plating and tool runout before approving the process. The [adverse trials](reports/Adverse.csv) apply displacement to the unsoldered lead inside its finished opening.
* The 0.15 masked-side seat leaves **1.56** nominal projection above Z90.49 front copper, 1.06 with the shortest lead. The 0.38 witness lip leaves 0.68, or 0.48 if seating and thickness each increase another 0.10. Recheck with the actual copper and solder stack. Nominal tip-to-roof space is 4.95, with 3.80 remaining after 0.50 lead variation, 0.20 assembly stack and 0.45 approach.
* C502 retains straight Ø1.0 leads at 10 pitch, 4.0 from case to board. Trim witnesses end 0.91 above the modeled pads. A 1.05 lead in a 1.40 opening with 0.04 pitch error per side and 0.10 registration allowance leaves only **0.035**. Free pitch spanning 9 to 11 fails. Retain a validated sorting or fit gauge and check seal loads. A 0.25 open insulating sleeve, two take-up collars and two insulating stays transfer load to S30. The bottom vent is 19.0 above the floor, with 18.5 of modeled exclusion. See the orientation and restraint risks below.
* Each winding body has a separate open 6061 arch to S04, two 3 × 24 bonded feet, a 15 × 24 dielectric support bed and a compliant 7 × 9 upper locator clear of the terminals. Match the arch to the measured stack. With 0.20 foot bonds and an installed 0.80 bed, body height 22.73–23.75 requires arch height **56.02–55.00** respectively. The [1.00 free-pad sensitivity](reports/Stacks.csv) loses preload with an unmatched arch height. Keep bond thickness, flatness and cure conditions under control. A non-adhesive gap pad alone cannot retain a winding under inversion or side load.

![Exploded inspection of the plated pin fields, direct terminations, insulating seats and matching floor supports](views/Exploded.png)

The [load sensitivity](reports/Supports.csv) assigns all winding inertia to the support to estimate required capacity. At 30 g, one 37 g body gives 10.89 N, 0.030 MPa mean bed stress and, including the 23.33 g arch, 0.123 MPa mean foot stress. An idealized foot-group calculation gives 1.64 MPa peak bending stress at the edge. The load path requires a qualified compliant structural bond or additional retention. The test omits peel, shock amplification, tolerances, fatigue, creep, temperature effects, ferrite strength and real load sharing with solder joints. Verify lead strain and adhesive shear with actual samples and dynamic testing before crediting strain relief.

### Removable alignment tooling

![Bench fixture with independent L501, L502 and C502 nests under the loose Power board](views/Nest.png)

[Native bench fixture](Nest.FCStd) · [STEP](Nest.step) · [parts](reports/Nest.csv) · [readback](reports/NestReopen.csv) · [separate GO plate](../verification/review/Gauge.FCStd)

The tooling in [nest.py](tools/nest.py) stays on the bench. It adds no board or kit hardware. The saved fixture has the loose, populated Power board at its seated datum with all 14 unsoldered leads in place. Hide Card to expose the three holders and the pilot pins. The illustration lifts the card 14 mm.

1. Reference H552 on the round pilot, H551 on the relieved pilot, both at Y111.5 on a 59 baseline. Measure the actual holes in the plate and work. The nominal CAD pilot diameter of 2.695 presupposes precision matching to the measured 2.700 openings. With perfect registration the [play sensitivity](reports/Pilot.csv) uses 0.01561 of the 0.030 radial transfer budget. That leaves 0.01439 to cover every hole-location, profile, wear and repeatability error. A 2.690 pilot consumes 0.03122 and fails the budget. Ordinary nominal tooling holes offer no such guarantee. Sort, independently register optically or reject.
2. Measure the whole lead pattern and support each body in its own removable liner. Adjust each carrier before setting the two locks. Two Ø3.2 clearances on Ø2.0 shank envelopes provide 0.60 radial freedom. Match the nominal 1.00 shim beneath each inductor to its height (0.49–1.51) and a 0.15 upper locator. C502 bears on two narrow pads clear of its vent. Select the liner and carrier setting to the measured terminals. Never force pins into alignment by pushing on the case.
3. First check the complete pin field with the [1.70-thick gauge](../verification/review/Gauge.step), remove it and recheck registration before transferring to the board. The [transfer study](reports/Transfer.csv) checks the two independent descents from 8 above datum to seated at nine heights each. The 6.6-high pilots engage before the longest pins. The [guided sensitivity](../verification/review/Guide.csv) uses ±0.05 each axis and ±0.25° yaw on the inductor pair with additional pattern and transfer errors. Its conservative bound leaves just 0.002709 at the gauge and 0.052709 at the board. Verify the measured free fit, reject binding and prohibit forcing the gauge. For [C502](../verification/review/Capacitor.csv) require 9.92–10.08 free pitch and 0.060 total radial misregistration including transfer. In the Ø1.19 gauge, Ø1.05 wire plus 0.04 pitch deviation per lead and 0.03 centering exhaust the clearance. Select for positive measured margin. Verify pin straightness through thickness, lead seating, fully engaged lock location, exact profile, transfer drift, and final solder and inspection access with actual tools.

The fixtures represent locating and clearance geometry. Threads, compliant fitting, preload, release, metrology, tolerances and hot-process limits are open. The guide does not make out-of-tolerance parts fit.

### C502 orientation and restraint

**Operating hold.** [KEMET A4121_APL90, page 5](https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf#page=5) describes upright through horizontal mounting, requires body clamping for the vibration rating, calls for case insulation and requires an open vent. In the current board orientation the two leads exit upward and the vent faces the floor. This inverted pose needs explicit manufacturer acceptance or redesign for a documented orientation before any powered use.

The [in-bay comparison](reports/ReservoirFit.csv) removes C502 and its local restraints, then checks only the case and vent against the rest of the station. Even this smaller prerequisite collides in **all 62 samples**.

| Candidate | Interference |
|---|---|
| Straight on F.Cu, 4.0 standoff | Tip reaches Z151.4 through the roof at Z97 |
| Same holes, horizontal, 6.5 elbow allocation | Left end X−3.4 hits both coils and sidewall. Right end X123.4 hits sidewall and output loom |
| Horizontal, rotated hole pair | Rearward reaches Y210.9 through the rear rail. Forward hits installed parts at every sampled Z25–82 in 1.0 increments |

These tests omit elbows, insulation, support, gas clearance, matching the revised pads and lead inductance. They rule out the sampled simple rotations. A different bay or qualified capacitor arrangement would require a new electrical, cooling and mechanical check. Changing the orientation of the deployed system would alter vent, airflow, stability, cable and mounting conditions. No such change is assumed.

The installed open sleeve ends at Z30.6. The lower collar starts 7 above the vent exclusion and the tube clears the board by 4. The full 10 × 12 × 19 axial projection is open to the floor. The floor still intercepts a downward discharge. Verify gas temperature, pressure, exhaust path and protection against debris and electrolyte. A free axial projection alone cannot establish safe venting.

Each collar bears on an isolating stay over 15 × 5, continued to the S30 seat. The [reaction study](reports/ReservoirSupport.csv) follows the [earlier sensitivity range](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/apl90-mount/) with 14 g at 30 g acceleration and 18 g at 50 g. Using the mid-body mass center and supports on 23 pitch gives a peak nominal reaction of 7.77 N in the higher trial. Crediting only half of one stay gives 0.235 MPa mean stress and 71.93 N mm offset moment at S30. Verify clamping pressure and grip, heat and creep, insulation to terminals and shunt, and the entire load path through the support. Bond capacity, seal strength and fatigue remain unknown.

## Cooling installation

![Exploded copper bridge over both half bridges, four ceramic feet, upper pads and tab insulators](views/Cooling.png)

The installed design uses a stepped copper cap across all four switches. Four AlN seats reach the masked front plane. A separate 1.85-thick reverse copper shoe wraps around the left edge to the roof. The [hardware list](reports/Hardware.csv) identifies the new elements and quantities. These are engineering allocations, with sourcing and process validation open.

| Path | Installed stack to collector | Shared outlet |
|---|---|---|
| Four molded switch tops | 4.3 × 4.0 insulating interface, 0.300 thick | 4.65 copper cap + 0.20 roof interface |
| Front SW1, SW2 | 0.070 Cu + 0.010 mask + 0.175 dielectric bond + 0.50 AlN + 0.10 bond | 5.2 × 2.5 AlN to 4.6 × 1.9 copper foot |
| Front LEG_H, two locations | Same layer thicknesses | 4.6 × 1.7 AlN to 4.0 × 1.1 copper foot |
| Reverse Q502 / Q602 | 0.080 Cu and mask allocation + 0.450 dielectric | 5.4 × 4.6 / 5.4 × 4.8 shoes to T1 |
| D503 / D504 | 1.00 insulating tab interface | 11.5 × 24 / 11.6 × 24 to S05 |

[Exact stack heights](reports/ThermalStack.csv) reference the installed board. The gaps are 0.175 from the front mask to AlN and 0.450 from the reverse mask to T1. An extra 0.020 of outward finish leaves 0.155 for the tile bond or 0.430 for the reverse dielectric. Insulation, voids, minimum bond thickness and pressure govern acceptance. Screen every seated stack and reject assemblies outside validated limits. A nominal 0.40 free upper pad targeting 0.30 installed loses preload under +0.15 gap growth. Demonstrate actual dimensional control and dielectric strength.

The four [F.Cu fill screens](reports/FootZone.csv) cover every 0.05 grid site on their intended nets. The rear film represents a physical envelope. [Electrical coverage](../verification/thermal/Coverage.csv) accounts for the smaller effective reverse copper. See the [thermal study](../verification/thermal/) for installed contact areas, fan passages, heat loads, loss sharing and conditional operating limits. Geometry alone cannot establish cooling performance.

![Exploded roof assembly showing the grille, green inlet gasket, fan, two orange flow-sensing allocations and fin channels](views/Duct.png)

S10 now has 35 fins, 0.50 × 8.90 × 92 plus a 0.10 root bond, at 70.9/34 pitch. The 34 nominal gaps are 1.5853. A trial with two 0.05 edge errors and two 0.10 placement errors leaves 1.2853. Check bow, bond squeeze-out, debris, actual pressure drop, airflow supervision and loss of flow. Three 7.20 VMQ posts and one 2.20 post lower the 40 mm fan by 0.50. The S13 underside has 0.25 local relief over the fan frame, X8.7–50.3 and Y16.7–58.3, around an untouched central Ø34.2 area. Grille slot area stays unchanged. Verify the 0.75 remaining thickness under transport load, edge condition and deflection. Frame clearance is 1.05 nominal or 0.10 after +0.50 fan thickness and +0.45 relative motion. The +1.10 lift trial interferes. Apply a physical clearance gauge and verify the full swept fan envelope.

S13G is a replaceable closed-cell dielectric seal within the 41.6 square relief. Its 39 square footprint has a Ø37.6 inlet, a minimum 0.70 web and four Ø4.2 mounting reliefs. Each face seats on [355.22 mm²](reports/Inlet.csv). The circular opening leaves 1,110.36 mm² and a nominal 0.80 radial allowance over the Ø36 frame inlet. Keep the compressed edge, adhesive and flash clear of every slot and the rotor. The 1.30 free grade compresses to 1.05 nominal (19.2%). Select free height near measured gap divided by 0.80, including adhesive. The gauge trials constrain installed variation to the smaller of ±0.10 or ±8% of free thickness to stay within 10–30% compression. At the tallest fan this requires ±0.055. The independent 0.45 housing stress trial above would exceed the seal control range. Check leakage, gasket compression set, replacement, retention, post shear and grille deflection. The seal cannot certify fan flow.

The [installed thermal analysis](../verification/thermal/) still fails the 60 °C enclosure test. At a 24 V post and a 35 °C intake, the clean 240 W DC trial reaches 64.11 °C at the body, 61.53 °C at the roof and 65.57 °C locally under the winding supports. A component-level gain from the new copper paths cannot establish an operating rating. The [production sensitivities](../verification/thermal/Gauges.csv) require metered and inspected bond lines. A 1.016 free winding pad targeting 0.80 needs selected arch height and a controlled gap. The [rear copper inspection](../verification/review/Dielectric.csv) finds 0.257 mm² on other nets under Q502, comprising [0.171 mm² of HB2 and 0.086 mm² of PGND](../verification/review/README.md). Use continuous, independently qualified dielectric over that footprint. Do not credit the solder mask for isolation.

## Cable routing and installed clearances

![Cutaway from the rear, showing direct mounts, routing, thermal collector and lower Control board](views/Station.png)

The [wire ledger](reports/WireRuns.csv) and [bend coordinates](reports/WirePaths.csv) replace W01 routes M03, M04, M06 and M07. M03 turns around the right extension, M04 clears the inverted capacitor, M06 passes between S03 and T1, and M07 ends at the revised K90011 allocation. The insulated J589–J562 common input uses a single 3.2 × 0.30 blank about 98.63 long. Validate edgewise offsets, insulation, pull relief and copper loss. The four W01 runs are swept insulation envelopes, with open endpoints marked by an asterisk. The 13 inter-board connections retain their original lands and wire destinations, including SYNCIN, SYNCOUT, CSA1 and CSB1.

The M06/M07 electronics reserve moves away from the wings. The original 11,994 mm³ now occupies three pockets at X58–78 Y43–77 Z87–96, X8–28 Y65–77 Z87–96 and X30–55 Y43–63 Z65–72.428. This preserves allocated volume only. The [floorplan review](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/source-floorplan/) still requires component-level placement, clearance, thermal and connector validation.

The 0.45 relative-closure sensitivity follows [W01](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/source-wiring/) for flexible runs. Applying it to selected installed features below is a conservative check. It does not define electrical spacing or allow this much pin travel after soldering.

| Pair | Gap | After 0.45 |
|---|---:|---:|
| PGND M06 to wall or T1 | 0.500 | 0.050 |
| M06 to U611 | 0.700 | 0.250 |
| Output force M04 to J105B reserve | 0.950 | 0.500 |
| L502 to S22 shelf | 0.515 | 0.065 |
| Winding cases, at max short dimension | 2.030 | 1.580 |
| Maximum-length winding to T1 | 0.585 | 0.135 |
| D504 to R580 | 0.573 | 0.123 |

[Clearances](reports/Clearances.csv), [contact checks](reports/Contacts.csv), [adverse shapes](reports/Adverse.csv) and [stack sensitivities](reports/Stacks.csv) separate nominal fits from failure cases. Retain and guide M06 through the side passage. A 0.05 residual cannot support an uncontrolled hand bend. The J589 jacket also leaves 0.05 to Control under this trial. For opposite 0.45 movement of the two windings the remaining case clearance is 1.13. Require a go/no-go check over the entire route plus a qualified strain restraint, vibration and thermal-cycle test. The [bond insets](reports/Pads.csv) on J589 and J562 are 0.90. The fixed J563 joint keeps an inherited 0.20 inset, leaving 0.05 under a 0.15 assembly target. A 0.45 placement error would overrun it by 0.25. Gauge and secure the joint separately. The T1-to-C527.2 diagonal allowance of 0.5483 also disappears under 0.45 approach plus 0.10 solder overrun. Inspect fillets, control T1 with a fixture and provide qualified insulation around the shoe. See the [independent review](../verification/review/).

All [16 populated loose-board approaches](reports/Access.csv) clear an ideal straight Ø1.4 inspection probe. Closed access is obstructed. Eight inherited driver gauges clear the changes. [Roof lifts](reports/Lift.csv) check eight sampled offsets through 40 after fastener removal and release of thermal bonds. No continuous path, solder tool, cycle sequence, hot work, field replacement or powered-access approval follows from these tests.

## Kit and repeatability

![Bench arrangement with three sources, head, tail, clamps and 450 W dry inverter carrier](views/Deployed.png)

![Open compact transit case](views/Packed.png)

Both kit configurations keep ten board copies, all three identical sources at 86 pitch, the unchanged head, tail, six clamps and six stored or deployed leads. Occupied packed dimensions remain **314 × 282 × 224 mm**, or **19.834752 L** nominal. The [high-side stack](reports/Case.csv) can exceed 20 L. Lead bend and insulation tolerances, complete protection and connections, spare parts, batteries and unplaced electronics remain outside this fit claim.

Each assembly is screened for solid common volume greater than 0.00001 mm³ after a positive three-axis box filter. The two kit poses reuse checked source-internal pairs only after rigid placement and solid inventory verification. The [source](reports/SourceClashes.csv), [packed](reports/PackedClashes.csv) and [deployed](reports/DeployedClashes.csv) reports document intersections. Reopening checks every native member, the 30 and 0 mm inspection poses, and STEP validity, aggregate volume, bounds and solid count.

Run with Debian FreeCAD 1.0, KiCad 9 Python bindings and optionally Blender 4.3. Run in this directory. The wrapper creates a temporary settings directory. The geometry and all modes regenerate the files locally and can take several minutes. Rebuild the separate [GO plate](../verification/review/) first if the aperture drawing changes.

The default `bash rebuild.sh` runs `verify`. It compares fresh FCStd and STEP readbacks with the saved `*Reopen.csv` reports for Source, Packed, Deployed and Nest. A missing or changed report fails verification. Only `geometry` and `all` replace these reports. Run regeneration in a separate worktree and review the differences.

```sh
bash rebuild.sh audit      # Live PCB extraction against the stored mechanical ledger
bash rebuild.sh verify     # Also reopen FCStd and STEP
bash rebuild.sh geometry   # Rebuild assemblies, reports and readback
bash rebuild.sh views      # Recreate the illustrations
bash rebuild.sh all        # Full sequence
```
