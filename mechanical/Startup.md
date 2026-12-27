# Module 1 startup mechanism

[FreeCAD](Startup.FCStd) · [STEP](Startup.step) · [Station schematic](../electronics/distribution/SharedStation/StartTap.kicad_sch) · [Head schematic](../electronics/distribution/SharedHead/SharedHead.kicad_pro) · [Transfer study](../verification/start/README.md)

**Engineering HOLD · zero units, zero energy.** Only the head carries the mating plug and enabling key. Each station uses the same receptacle, spring return, pushbutton and two boards. No raw battery lead runs through the chain. Contact shapes are custom design envelopes. Prototype fit, connector ratings, mechanical actuation and measured power transfer remain open.

![FreeCAD exploded inspection with the output and input capacitors and carrier at left, transfer insert above and keyed dock and START mechanism to the right](views/Startup.png)

## Relationship to the fitted controller

This is the early mechanical regression. Keep its ten opposed and bypass gauges and the single small Q91109 box for comparison. The [current selection](Selection.md) uses ten PG-TDSON-8 switch positions and two larger D2PAK-3 pass positions at Q91109 and Q91209. The latter had no early box. The check reads the [T4 pin register](../electronics/distribution/SharedHead/TransferPins.csv) for both switch banks. Use the [current dock](parts/dock/README.md) for the moving pair, independent home and seat proofs, and the six permanent ways.

## Inspection

The two files show one occupied head-to-station interface with the button held. The [native and STEP readbacks](reports/StartupReopen.csv) match on 116 solids, volume and extents. In FreeCAD select a group and use Space. Turn on **Housing and context** under both assemblies to inspect the changed S01, S03 and H03 profiles, nearby pilot, clock pair housing and latch. Use Fit All after toggling. Set Review.B2 to 35 mm to separate the two faces or 0 mm to seat them. Separation is a diagram, with the held mechanism frozen. The rendering also turns over the transfer insert to expose its switches.

The [deployed and packed screen](reports/StartupAudit.csv) uses all three stations, controller, tail, inverter, battery cables, clamps, transport hardware and the [shared supply gauges](Shared.md). Both assemblies retain exactly two station PCBs per position. The [fit register](reports/StartupFit.csv) gives installed limits in mm and nearest positive gap, excluding coincident seats. Positive clearance checks are capped at 4 mm. X points toward the tail, Y toward the rear and Z upward. Coordinates below use deployed station 1. All three modules have 86 mm pitch.

## Selection by position

* **Head J91005** sits between the clock cassette and the upper pilot. Pin 1 is positive at Y20.5 Z55.75. Pin 2 is the cold return at Y28.5 Z61.75. Two Ø5.4 passages carry independent bushings through H03. A third locating feature at Y20.5 Z66.75 depresses the J9671 permission plunger. Keep both poles and their sensing separate from the permanent return. Preserve the head-side two-pole isolation required for the [handoff](../verification/start/README.md).
* **Station J9671** has two recessed contacts and one permission guide on the left wall. S03 takes three Ø5.4 passages. The [contact checks](reports/StartupAccess.csv) find all three seats at station 1. The released plungers at 2 and 3 remain 5.08 mm or more from the preceding module. Neither neighbor has a right-side J91005. In the packed pose all station mechanisms are released, the controller is stowed separately and its transport cover has no enabling dog.
* **Local START** occupies an S01 Ø5.6 passage at X15.25 Z60. The Ø4.9 cap has 0.75 mm trial travel and the plunger moves 1.5 mm. A Ø14 flat finger gauge can press the first button with 0.50 mm clearance to surrounding hardware. The 19 sampled fuse-cover positions stay at least 13.75 mm from additions. Validate press force, positive return, proof of both poles, lock against forced downstream actuation, retention, dust protection and a qualified dead-front contact system. Establish a contact sequence in which the coupler is fully seated and the key present before K9671 can close. Do not credit the static geometry as an interlock test.
* **Internal allocation.** F9671 has 13 × 6 × 6, K9671 has 21 × 13 × 15 and X9671 with Q9671–2 has 15 × 13 × 8. [Recesses](reports/StartupPockets.csv) consume 8.30 cm³ of each left-hand sensing reserve, leaving 39.31 cm³. The earlier JawP, JawN and Raw [allowances](../electronics/interfaces/PartitionFit.csv) totaled 38.98 cm³. This small volume excess provides no shape or isolation proof. The revised sensing interface, profile selector, pole monitor, insulating supports, terminals and real mechanism need detailed placement. The fuse is an upstream internal allocation distinct from the two external service cartridges.

The contact shrouds have 0.55 radial room nominal. A 0.45 relative approach would leave 0.10. The wall bushings have 0.25 radial room and the plunger guide has 0.15. Require tighter local control of guide alignment and molded seats. No seal rating, contact wipe or tolerance stack is established.

## Carrier and heat path

The [Cincon CQB100W8-36S12N](https://www.cincon.com/productdownload/Datasheet-CQB100W8-series.pdf) occupies 57.9 × 36.8 × 12.7, with 4.8 leads. The unengaged M3 insert positions and all eight pins match the standard underside drawing on page 10. In the [routed Carrier](../electronics/Carrier/Carrier.kicad_pcb), map local coordinates u, v to X = −41.25 − (u − 30), Z = 62.75 + v − 21. The board spans Y30.2–31.8. [Registration](reports/StartupCarrier.csv) checks the KiCad STEP against the installed FreeCAD geometry and maps the eight terminals and five rear lands. U2501 and U91001 identify one device. R2504 remains absent. At maximum pin diameter, the nominal radial room of 0.075 for small pins and 0.125 for the two larger pins cannot cover independent ±0.25 positional variation. Require supplier pattern tolerances, a finished-hole inspection and assembly fixture review.

The 0.30 dielectric pad and 2.2 front spreader seat on the rear of stop rail H01. [Nominal contact](reports/StartupThermal.csv) from a 0.03 interference probe is 2,113 mm² across the pad and 1,809 mm² at H01. With 3 W/(m·K) for the pad, its ideal slab alone gives approximately 0.047 K/W. At 73.68 W output and a trial 80% efficiency the converter dissipates 18.42 W. For 40 °C ambient and 105 °C case limit the entire path must stay below 3.53 K/W before any margin. No cooling performance is established by the contact test. H01 material, baseplate preload, bond stack, isolation to accessible hardware, stop-button temperature and conduction to ambient need qualification at low line and in the occupied kit.

The new leadframe reservation replaces the earlier bridge. The notch clears the J3801.4 clock return by 1.025. It holds eleven switch, shunt, control and pulse-resistor gauges. A formed reservoir seat carries [Panasonic FS](https://industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/ABA0000C1255.pdf) C91001A–D (four EEU-FS1K181, 180 µF 80 V) and C91003A–B (two EEU-FS1E122, 1,200 µF 25 V). Use maximum Ø10.5 × 22, 5 pitch, Ø0.65 leads and stagger centers by 10.6 across X and 3.35 vertically. The nearest cans clear one another by 0.617. The lowest row has 0.60 above the Carrier. The vent ends have 2.5 to the front rail. Qualify vent direction, clamping, pitch variation, creepage, actual component placement and cooling. The leadframes, rear power contacts, signal and gate routing, interlock parts and remaining control circuitry are incomplete. No additional PCB is assumed.

## Replay

From the repository root use Debian FreeCAD 1.0 and system Python.

~~~sh
work=$(mktemp -d)
export HOME="$work" XDG_CONFIG_HOME="$work" XDG_RUNTIME_DIR="$work" XDG_CACHE_HOME="$work" XDG_DATA_HOME="$work" TMPDIR="$work"
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
/usr/bin/python3 -B mechanical/tools/startup.py verify "$work" --kits
~~~

Omit `--kits` for checks alone. The option saves full occupied FreeCAD inspection copies in the temporary directory. The [builder](tools/startup.py) applies the [same geometry](tools/coldparts.py) at each station. It loads the existing assemblies and their inventory bounds, applies the shared exclusions and gauges, removes the old seven-member carrier and replaces three wall profiles and one sensing pocket design. Position 1 alone receives the key in deployment. Each added part is checked against every other member in both poses, with bounding-box pruning followed by Open CASCADE intersection tests. No nominal intersection exceeded 0.00001 mm³. All panel edits are subtractive, so inherited static pairs retain the earlier checks. Nominal packed volume remains 19.834752 L. The [20.069 L outer tolerance case](reports/Case.csv) still exceeds the target.

Use `record` instead of `verify` only to regenerate the model, STEP and reports. The `view` and `record` actions save Startup.tri in scratch for the Blender renderer. These checks leave the [return-path conflict](Shared.md#six-way-interface-and-return), broader shared-rail release conditions and manufacturing approval open.
