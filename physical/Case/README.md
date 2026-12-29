# Travel case and battery leads

**Offline geometry study · HOLD · zero units and zero joules.** The owner resumed [physical design](../Interface.md). Preserve all [release holds](../../docs/Signoff.csv) and the frozen connections at 7abdb79. This local packaging checkpoint covers issue 121, with further manufacturing work under 125 and independent review under 127. No purchase, construction, live battery, service or operating authority follows.

## Integrated case checkpoint

The [cold packing study](Travel.md) reaches **427 × 358 × 129.6 mm maximum allocated** (16.8110 × 14.0945 × 5.1024 in), **19.8114336 L**, including a 3 mm allowance on each outside span. The [span ledger](Outside.csv) and [mass study](Mass.csv) include the removable shelf, grip hardware and lid. This is a geometric and load-screening result. Conditions for an as-built claim, pending hardware, tape paths and owner handoff are listed in [Travel](Travel.md). The transcribed [contacts](Lands.csv) and [riser stock](Supports.csv) are a request to the two housing specialists. Recheck after integration. No delivered frame claims those proposed additions yet.

## Shared placements

[Station](../Station/Exchange/Poses.csv) at 77bcf27 and [load](../Load/Exchange/Poses.csv) at 713a4a4 supply 44 records in each posture. Use each selected row once. Read vectors as columns. [The loader](sources.py) verifies compressed STEP hashes, child counts, validity, component bounds and volumes and places the native KiCad assemblies. See [load integration](../Load/Pack.md) and [joint definitions](../Station/README.md#contact-joint) for the guard transfer. The [kit inventory](../../electronics/Interconnect/Kit.csv) and [load inventory](../../electronics/Inverter/Installation.csv) include functions still represented by spaces. Only batteries are outside the packed kit.

All dimensions are millimetres. Case X runs along the station row, Y from its control front to the load side and Z upward from the original pan base. The bonded stiffener extends to Z−1.60. The stowed geometry translates the station row by (16.30, 3.70, 1.90) and the complete load module by (407.90, 151, 2). The station hardware spans X4.60…419.40, Y4.05…207.30, Z2.50…88.20. The [load exclusion](../Load/Reservations.csv) spans X4.40…419.60, Y210…351.50, Z2.00…88.70. Keep all hard parts out of it. Only compliant seats and locators may enter the prism on the named upper and lower lands. The 1.00 partition runs at Y208.10…209.10. The shelf starts at Z89.95 and the upper liner ends at Z91.20. This leaves 1.25 nominal above the load exclusion and 32.60 to the lid underside.

## Placement trial

[The dimensional screen](gauge.py) fits a guarded jaw pair and one guarded moving plug per lane. It includes the full [28.868 screw travel envelope](../Station/Throat.csv) of the loose plug. Three 416 × 115 lanes sit at X4, Y4, 120 and 236, at the upper liner. Rotate the last by 180° about its centre. A row occupies X4.60…395.60, Y2.10…113.58 and Z0.815…29.80 in the lane frame. The keeper bands reach Z30.75. The rigid shell spans 424 × 355 × 126.60. The former 427 × 358 × 130 allocation reaches 20.025446 L with one more millimetre of height and fails.

The [cable curves](loom.py) have 500.00 free between two rear tangents in either posture. The 6.8 OD jacket and 5.4 bore enclose one maximum 3.46 OD force lead and two 1.30 OD thermal leads. The lay parallel-transports the triangle from [Boot](../Station/Boot.csv) without imposed twist. Minimum packed neutral radius is 43, against 42 assigned. The minimum jacket-to-jacket distance in the pair is 1.207 packed and 2.200 in the separated end fixture. Every bend uses the [torus check](../Station/radii.py). Diameter, torsion, rubbing, flex life and allowable bend still require a real composite.

The [jaw design and working limits](Clamps.md) include all six bare and insulated wire forms in [Cuts.csv](Cuts.csv) and [Lays.csv](Lays.csv). [Support locations](Supports.md) identify the custom frame features requested on the load side.

The [grip paths](breakout.py) preserve the individual cuts by allowing each core to slide within the sleeve. The B lead needs 4.189 of differential movement between postures. Clamp pockets use opposed circular bends with a small residual bow. The developed 10 AWG trial cut is 575.977. The two 24 AWG cuts are 607.056 and 608.732 for JAW1, 607.292 and 609.775 for JAW2. The shop schedule uses 576 ±1.5, 497…503 free and the measured [thermal trim offsets](Clamps.md#shop-fit-and-adverse-cases). All fall within the [650 allowances](../../electronics/Interconnect/Wires.csv). Validate the actual lay and unsupported length, strand extension, both pressure grips, temperatures and trim before accepting cuts.

* [Station sources](../Station/Sources.csv) give the 261G3-LPBK contact. Anderson DS-PP1545 page 31 includes 10 AWG class K. The page 42 1309G3 or 1309G8 loose-piece tooling entry reads 12–14 AWG alongside 5.3–2.1 mm². Verify this discrepancy, wire class and actual crimp. Its section here allows 5.50 bare and 3.70 insulated behind the shroud. A geometric clearance inside an undeformed terminal establishes no bond or contact force. Extraction tool 111038G2.
* 43031-0002 trial entry at J110 uses 2.70 bare plus 3.80 insulated. [Alpha 6712 and 6719](../Load/Sources.csv) are wire candidates. The nominal 6712 jacket is 1.092, with the full range spanning two Molex tools. Match measured OD to the specified tooling. No hand-tool assumption.
* Only J110.4/.5 and .9/.10 carry temperature. Positive JAW1 needs 0314020.MXP **before** W101. JAW2 carries W102 directly. The two insulated beads and four independent series resistors remain at the jaws. Preserve [C3](../../electronics/Interconnect/README.md), including the inhibited R31319.

## Replay and open items

Run from this checkout with stock Debian FreeCAD 1.0, Python 3, NumPy, SciPy and optional Blender 4.3.2. The preview directory receives a lighting study from the actual registered triangles.

~~~sh
physical/Case/run.sh sources
physical/Case/run.sh gauge
physical/Case/run.sh loom
physical/Case/run.sh breakout
physical/Case/run.sh clamp
physical/Case/run.sh operate
physical/Case/run.sh sequence
physical/Case/run.sh reach
physical/Case/run.sh forces
physical/Case/run.sh cuts
physical/Case/run.sh strain
physical/Case/run.sh supportfit
for test in pan locks handwell motion parking transit seating underside registration tapes mass deflect balance limits
do
    physical/Case/run.sh "$test" || exit 1
done
physical/Case/run.sh preview /tmp/case-view
~~~

The guarded, indexed jaws and the six harnesses now include their interior conductor and holder geometry. The early [composition](composition.py) omits the interiors of opaque shells for lighting. The lift tapes remain reserved volume. The outstanding acceptance sequence and pending integrated passes are in [Travel](Travel.md). The Case writer owns all jaw-side hardware after JBAT1 and J110. Station and internal Harness supply the other sides. Recheck both owner tables before the independent review.
