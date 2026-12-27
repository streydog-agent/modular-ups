# Controller launches and witness

**Engineering hold · 0 units, 0 J.** The 450 W controller study replaces the temporary component spaces in the [dock](parts/dock/README.md). The [native detail](Selection.FCStd) and [STEP](Selection.step) put the selected parts, solder seats, wire corridors, start contact tails and receiver deck in the controller at installed coordinates. The full resting check retains 1,249 controller members, including the existing supervision, capacitor banks, frame, cooler and other hardware outside the detail. This is a mechanical allocation for #59, #60 and #63. It cannot establish safe DC interruption, electrical layout, thermal performance or assembly yield.

![Section through the controller and plan view of the monitor deck](views/Selection.svg)

## Installed population

Use X0 at the head stop, negative X into the controller. +Y runs from the front to the rear and +Z toward the lid. All dimensions are in millimetres.

| Review | Source |
|---|---|
| Plate and package extents | [Dimensions](reports/SelectionFit.csv) · [Reference map](reports/SelectionMap.csv) · [Selector placements](../verification/transfer/Placements.csv) |
| Wires and occupied neighbours | [Cuts](reports/SelectionCuts.csv) · [Bend vertices](reports/SelectionPoints.csv) · [Clearance](reports/SelectionRouteFit.csv) |
| Occupancy and motion | [Audit](reports/SelectionAudit.csv) · [Stroke and rejected pulse wires](reports/SelectionMotion.csv) · [Reliefs](reports/SelectionCutsOld.csv) · [Exchange check](reports/SelectionReopen.csv) |

The 393 [selector references](../electronics/distribution/SharedHead/TransferPins.csv) include 380 defined board rectangles, the seven sleeve, relay and upper positions, plus six carried functions. One Cincon U91001, the four C91001 cans and two C91003 cans stay on the [original launches](Startup.md). F2101 and R2101 keep the installed collector gauges. Reserve two unused R2504 lands at X−40.8…−38.2 Z63.6…65.0 on the interposer rear. The earlier footprint check skipped them. R91199, R91299 and R2504 remain unpopulated. Require the [transfer checks](../verification/transfer/) as well as this fit check. A rectangle includes its selected mounting allowance. Adjacent rectangle edges can meet where that allowance already includes the border. Copper, polarity, rework, dielectric clearance and toleranced courtyards require board review.

The 49 additional [press witness positions](../electronics/distribution/SharedHead/WitnessPins.csv) use the same single monitor card as the isolated low-voltage receiver reserve below. J97350 is the separate four-pin pressure insert in the dock. No station card is added.

### Mechanical handoff

| Element | X | Y | Z | Constraint |
|---|---|---|---|---|
| Cincon interposer | −73…−7 | 36.10…37.45 | 43…82 | Retain the clock notch and insulated terminations |
| Rear assemblies | −73…−26 and −26…−7 | 37.45…42.65 and 37.45…40.45 | 43…81 | No rear parts in the tail or terminal launches |
| RUN carrier | −28…−8 | 84…132 | 23.35…24.55 | 4.85 top and 1.45 lower allowance |
| K2501 | −24…−11 | 53.5…83 | 16.8…44.3 | Seat, housing and trimmed pins in separate checks |
| F2501 | −27…−18 | 85…130 | 30.4…39.4 | 45 × 9 × 9 including axial terminal protection |
| Pulse devices | −28…−8 | 70…105 | 67…84 | Two LTO100 and two pulse transformers plus R91121 |
| Witness card | −53.5…−29.5 | 84…121 | 70.9…72.1 | 24 × 37 common laminate, 888 mm² gross per face |
| Receiver and grant below | −52.6…−30.4 | 97…115.45 | 66.8…70.9 | 409.59 mm² continuous component rectangle |
| Low-voltage tail below | −49.65…−33.35 | 115.95…120.25 | 67.1…70.9 | 16 lands at 1 pitch, separate from the raw pair |

Build the four Ø1.90 non-plated holes at X−51.7 and −31.3, Y85.8 and 119.2. A split Ø1.64 dielectric peg with Ø2.90 foot starts on the Z65 branch carrier and has a 0.85 top capture above the 1.20 laminate. Install and stake before the spring box and upper cover. Test retention through shock, creep and temperature. Use an insulated sleeve around the flex at the lower clamp relief up to Z47.7. The 26-way tail at X−18.3 occupies a 13 × 0.32 section, neutral R4 and 77.20 length. Retain at least two returns and one RUN12 coil supply position. Keep K2501.21 MIRROR_HI and K2501.22 RUN_OPEN on their own protected cold pair.

Use a single two-face card on an existing controller panel, with the [host allowance](../verification/cost/redesign/Kit.csv) as a quote request only. Allow 26 × 39 gross panel area with a 1 border on all sides, four insulated standoffs, one 16-way welded tail, two raw sense pigtails, a dielectric shield and the thermal pad. No separate meter laminate or station order is assumed. For a price sensitivity only, 1,014 mm² is 13.67% of the 70 × 106 Control reference panel area. Straight area scaling of that board's three-unit low and plan allowances adds about $5.47 or $11.62 of bare material per head **if** it is incremental. This ignores fixed setup, panel utilization, stack compatibility, assembly, wiring and test. Do not add it again if the host quote includes this function.

The upper face has 509.75 mm² of [package rectangles](../verification/tap/Area.csv). Keep a 4.2 lateral exclusion from Y92.55 to 96.75 except the isolated U97300 body. Keep vias, traces and lower parts off the back of the raw island and beneath the barrier. The upper witness measure is upstream of the selector. Use dedicated START_P and START_N leads to the two fixed braid pads. The 0.4 dielectric sheet under the front and 0.70 heat interface under the receiver are separate regions. The 21 × 17.5 thermal footprint at Z66.10…66.80 needs a dielectric path to a real sink. At 1 W/(m·K) that one layer alone would contribute about 1.90 K/W at full contact. The sink, component contact pressure, interface ratings, actual loss, copper spreading and heat reaching the springs are unresolved. The old head allowances retain 8.636 cm³ for metering and 41.861 cm³ for branches in irregular volumes. Their contents still need actual placement.

Keep line measurement, current interruption, hazardous-voltage barriers and the AC side of X9621/T94010 outside this card. The old Meter population stays omitted. Require independent isolated outputs, challenge and loss-of-data shutdown. A copper-free band on a drawing cannot establish rated insulation, particularly with contamination, vias or a conducting heat spreader.

## Electrical and mechanical dependencies

* Use the [Finder 50.12 drawing](https://www.farnell.com/datasheets/2791276.pdf) with its actual ordering suffix. View from the pins in +Z, looking down. For rows at X−21.25 and −13.75, locate A1, 12, 11, 14 and A2, 22, 21, 24 at Y56.25, 71.25, 76.25, 81.25. Reserve 1.0 × 0.4 leads. Keep 12 and 24 insulated. Cut the 5 projections to 2.5 only under a supplier-qualified welded-tab process. Require confirmation of the pin drawing, including the 0.5 nominal discrepancy in the end datum, relay orientation, thermal damage and positive guidance. An untrimmed 5 lead reaches Z46.8 and invades the flex bend region. Coils and terminations need true support, lead relief and insulator details.
* Route P1 into F2101, then require R2101 and feed F2501 from the metered side. Bring its return to K2501.11 and take .14 to the R2501 side of the RUN carrier. Preserve the existing collector block. The link inside the carrier from the edge to R2501, Q91209, the return to the launch and the internal collector joints remain copper-layout work. P2 has one bonded pickup for the RUN plane. Require the single prescribed NT91001 boundary. Never bridge START_N into this return.
* The pulse data corridor carries seven signals plus two resistor leads. The lower group uses four formed 1.30 × 0.45 copper strips in a 7.2 × 1 insulated stack, heading to the upper devices. Resolve the two transformer isolation groups, terminations, insulation system, bends, clamps and hot pulse current. A 6.7 × 1.65 round-wire sleeve that clears at rest interferes with the moving return rack by up to 17.115 mm³ in the 13-state replay. The revised profile leaves at least 0.604 mm to the screened rack, cord and home follower.
* Treat each listed copper cross-section as a design requirement inside a jacket. The resistance screen uses 17.241 nΩ·m at 20 °C. The adverse value uses 125 °C, 0.00393/K, +2 length and 90% cross-section. No termination, contact, PCB, clamp or strap-to-pad resistance is included. The two START blades alone add 0.701 mΩ nominal and 1.138 mΩ adverse, beyond the separate [moving contact screen](reports/DockLink.csv). Heat, stress and fixture evidence are required before extending a link budget to the interposer.
* The closest nominal RUN conductor interval is 0.225 to a lower IC allowance. The P2 jumper passes within 0.270 of the sum-shunt gauge. F2501's tab passes 0.302 from the flex. The [adverse trial](reports/SelectionHot.csv) at 0.10 placement error per side plus 0.10 growth and wear consumes both the first and second margins. A selected 0.05 per side installation with 0.06 residual drift leaves 0.065 minimum in this screen. Hold the assembly pending tooling, local restraints, proven dielectric thickness, actual corner dimensions and hot-vibration tests. Use blanked edgewise contours and preformed tabs. Do not interpret the 0.50 corner at the fuse exit as a free-wire bending radius. Sleeve volume alone cannot qualify interruption, fuse construction, let-through or gas containment.

## Repeat the review

From the repository root use `mechanical/rebuild.sh verify` with the [toolchain](README.md). To replay just this view, use the same paths and offscreen environment and run `/usr/bin/python3 -B mechanical/tools/headloom.py verify`. The explicit `record` mode rewrites the exchange files, section and reports. On the native **Review** sheet, B2 separates the groups for inspection. Vary B3 from 3.60 to 4.10 to change the receiver height and follow it with the heat pad. The reader exercises both inputs and matches every solid against STEP. Only B2 = 0 and B3 = 4.10 have the published installed clearance audit.
