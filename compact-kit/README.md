# K01 · Three-source mechanical integration

**Offline design review only. HOLD.** No purchasing, manufacture, assembly, battery attachment, firmware, power, field use or energized disconnection. Both poses are geometric studies. The full electrical installation still exceeds its available space. Nominal fit of represented parts cannot qualify an operating kit.

[Illustrated assembly book](Assembly.pdf) · [Changes to M01 and L32](ECN.csv) · [Board map](BoardMap.csv) · [Every occurrence by role](Roles.csv) · [Drawing packet](../manufacturing/kit-hardware/Drawings.pdf) · [Mechanical order reconciliation](../manufacturing/mechanical/) · [Tolerance and storage studies](../studies/kit-tolerances/)

![K01 dry 450 W carrier at left of the controller, three ventilated stations and the coded tail](views/Row.png)

|Pose|Native|Exchange|Inventory|Fit screen|Reopened|Station comparison|
|---|---|---|---|---|---|---|
|Transit|[Packed.FCStd](Packed.FCStd)|[Packed.step](Packed.step)|[3,459 objects](Packed.csv)|[9,742 candidates](PackedAudit.csv)|[9,801 solids](PackedReopen.csv)|[1,041 fitted instances](PackedBoards.csv)|
|Isolated bench|[Deployed.FCStd](Deployed.FCStd)|[Deployed.step](Deployed.step)|[3,459 objects](Deployed.csv)|[6,156 candidates](DeployedAudit.csv)|[9,801 solids](DeployedReopen.csv)|[1,041 fitted instances](DeployedBoards.csv)|

Open either FreeCAD file and expand a unit in the tree. Toggle individual decks to inspect boards and wiring. In Packed, **Lid and Clips are initially hidden**. Select their deck features and press Space to see the closed kit. All solids are present in both exchanges. The Members property follows the sequence of keys in the matching inventory deck. Each key is unique within its unit. The assembly groups are positioned snapshots. Edit the upstream native features, placement rules or kit construction script for a revision. [Role totals](RoleTotals.csv) distinguish actual mechanical order occurrences, board features, reserved functions and companion features of one supplier part.

## Decisions and limits

* Closed size with covers, cables, restraints, flat strap and labels is **314 × 282 × 224 mm, 19.834752 L** at nominal. Batteries and replacement spares are separate. Independent high-side dimensions produce **20.068977 L**. A proposed conditioned matching process for the represented kit gives 19.957550 L including 0.10 mm measurement uncertainty each way. Neither the loaded fit, the proposed process nor behavior at elevated temperature is validated. See [Case.csv](../studies/kit-tolerances/Case.csv), [RedlineCase.csv](../studies/kit-tolerances/RedlineCase.csv) and [the warmer-condition sensitivity](../studies/kit-tolerances/README.md).
* The two poses contain ten designed board copies from six board projects. Each of three 86 mm stations has Control and Power R1. The 80 mm head has Supervisor R0, front-entry ClockHead and the I1 auxiliary carrier PCB2501. The coded tail carries the combined termination board. No third station PCB. H23 is a separate bank mounting proxy, with no routed design. Further protection support, cabling, bank construction and OEM internals could change the full physical count.
* [I1](../consolidation/interfaces/), [station placement](../studies/source-floorplan/) and [W01](../studies/source-wiring/) define outstanding electrical tasks. The compact case cannot claim the 1,964 unplaced envelopes as installed. The best tested **loose** placement fits a 5% volume allowance across 97 available spaces. At 35%, 57 boxes remain outside the tested compact layout. A separate mixed study with a raised tray first succeeds at 22.048452 L, and a five-cell insert at 24.881988 L. These store disconnected envelopes. They omit operating terminations, supports and isolation. Do not add the study overlays to the compact board or order counts.
* [Expansion](../studies/kit-tolerances/Expansion.step) replaces the entire 450 W carrier. Its separate 1,500 W class study and additional bank span 520 × 282 × 109. [Expansion.csv](../studies/kit-tolerances/Expansion.csv) checks the head interface. No hot swap, AC release, simultaneous appliances or additional compact payload is modeled.

## Assembly lineage

[ECN.csv](ECN.csv) controls this integration where it differs from individual drawings or assembly instructions. All dimensions are mm. The right-handed row axis +X points toward the tail. Controller reference is X−80 to 0. In Deployed, Source1/2/3 frames start at X0, 86, 172, Tail at 258 and compact AC receiver at −80. The empty closed case with all removed covers is parked at X−740. The bench image excludes that case for clarity.

The source import starts from [M01](../housings/source/Assembly.FCStd). It keeps the two existing laminate and non-via hole shapes, replaces both superseded terminal compounds with the 1,415 current [numbered pad records](Lands.csv) per station, substitutes a detailed WSK2512_T119_R1 package at R501 and adds the [120 new bodies](../studies/source-floorplan/Added.csv). Nominal 0.05 copper witness surfaces exclude track, via, mask and plating details. R501 still has the generic visualization in historical KiCad 3D. Its K01 model follows R580 body rules and R501 pin data. Use [the live board set](../consolidation/source-integration/) for electrical copper. K01-02 moves the **rear left S21 to X6 Y114.20 Z9** in station coordinates. The other three positions remain unchanged. [Regression.csv](../studies/kit-tolerances/Regression.csv) records the actual clashes under the old rule.

The [controller](../housings/controller/Assembly.FCStd) retains all installed MECH_ features except MECH_Reserved003. [The installed I1 carrier](../consolidation/interfaces/Carrier/Installed.csv) replaces only that 75 W block. H11 and H12 are solid blanks. Bank, crimp, dock, indicator, cutoff, fan, appliance and shutter shapes contain provisional reservations. The tail retains the [combined Tail design](../consolidation/tail/) and uses M01 common type-A furniture. Both plain transit guards use matching M01 furniture without an electrical code. Historical housing alternatives, motion tools and display-only overlays are excluded.

Each source adds 35 [W01 features](../studies/source-wiring/Features.csv), for 786 occurrences per station. The station comparison checks the membership of the 347 fitted references from [KiCad3D.csv](../studies/source-floorplan/KiCad3D.csv), solid counts and the inverse transformation of each transferred feature back to its reference geometry. R501 is flagged as the explicit visualization exception. These checks verify installed copies of reviewed geometry. Supplier package extrema, internal fit within assemblies and new departures still need review. Obstructed test points and unfinished harnesses are detailed in the [wiring work](../studies/source-wiring/README.md). Keep the legacy J406 bank-shutter and service-cover labels within their geometric roles. Use the electrical handoff table for terminal identity.

|Control and Power in one source|Controller internals with cover removed|Coded tail with end plate removed|
|---|---|---|
|![Source electronics cutaway](views/Station.png)|![Head internals](views/Control.png)|![Termination board and seats](views/Tail.png)|

## Cold motion rehearsal

These are poses for a future independently approved inert mock-up. Any actual kit requires established isolation of every source, controller bank and AC device, discharge, guarded verification at each retained energy point and an independent safe-state witness. Emergency stop, an unlit lamp, a masked face or an open latch does not establish isolation. If isolation, key release, proof sequence or restraint is uncertain, stop and quarantine in place.

|Closed|Upper layer|Lower layer|
|---|---|---|
|![Closed case](views/Case.png)|![Inverter and top harness](views/Open.png)|![Seated controller, row and covers](views/Lower.png)|

1. Check the [hardware traveler](../manufacturing/kit-hardware/README.md), serial pairing and [inspection holds](../manufacturing/mechanical/Inspection.csv). Support the base. Release all four removable C09/C10 clips before raising the lid. No carrying credit for the strap.
2. Lift Harness3, Leaf2, Harness2, Leaf1 and Harness1 in this order. Support the coiled jacket, both jaws and guarded boot. Keep the insulating halves closed, without using the jaws to secure other cargo. Inspect each bottom leaf and guide ring for pressure or abrasion.
3. Clear all four P09/P10 keeper pairs together. Raise the dry 450 W carrier on the spine with G08 fitted. Lift the empty tray evenly. Raise the controller with its guards. Finally support all station feet and lift CoverA, the row, tail and J101 guards as one group. The [lift samples](../studies/kit-tolerances/Lift.csv) cover these eleven groups. They exclude release mechanisms and continuous flexible motion.
4. In the isolated bench pose, support every chassis and receiver independently. With authorized zero-energy proof, assign the removed covers and films to the case. Orient the row to the controller and tail codes. Align using the stop planes and pilots before a connector reaches its nose. Never draw a misaligned unit into position by the locks or use a connector as support. The dock float, tool access, jaw take-up, cable lengths at extreme angles, force insulation and closing sequence remain held. No battery connection or power-up is part of this rehearsal.
5. For repacking revisit isolation, inspect and record every masked face before storage. Reverse the group order. Fit only the coded tail at the far end, G06 at all J101 openings, CoverA at the exposed source end, CoverB at the head, G07 and G08 over the two closed AC interface faces. Seat the row at X24, 110, 196 with Y6 Z6 and tail at X282. The head and CoverB rotate +90° about Z then translate by (299, 262, 6). Fit the tray to the four C14 supports, the carrier to its sockets and all four keepers. Seat each harness around its own pegs, followed by its spacer sheet or lid. Check flat compression, latch witnesses and all three maximum case dimensions.
6. Stop on a snag, damaged insulation, unexpected resistance, missing proof, wrong tail, loose anchor, wet enclosure, bulge or pinched wire. Do not force separation or handle an uncertain-energy fault. Record serials, positions, observed damage and measurements. Segregate the full set, prevent reconnection and require independent disposition and repeat inspection.

[Jaw, keeper and boot study](../studies/kit-tolerances/JawStudy.pdf) · [Continuous post approach checks](../studies/kit-tolerances/JawApproach.csv)

![Isolated deployment with three complete clamp pairs and free jacket sweeps](views/Deployed.png)

## Reproduction

The recorded environment uses Debian, FreeCAD 1.0.0, KiCad 9.0.2 with pcbnew, NumPy, ReportLab, DejaVu fonts, Poppler and Blender 4.3.2 CPU rendering. Use a writable working copy with the [37 frozen inputs](Inputs.csv) intact. The geometry modes replace generated files in the K01 output directories. They use a private temporary home. No external data or supplier service is required.

```sh
bash compact-kit/rebuild.sh audit
bash compact-kit/rebuild.sh verify
bash compact-kit/rebuild.sh all
```

* **audit** validates upstream hashes, archive structure, poses, role counts, arithmetic, placement controls, supplier drawings, negative controls and order reconciliation using existing evidence. **verify** additionally reopens the two large FreeCAD and STEP poses and validates shape validity, member order, bounds, solid counts and volume. **all** regenerates board pad data, both assemblies, checks, part features, drawings, storage studies and studio images. **geometry** skips the Blender regeneration. **views** regenerates only illustrations and the book. **redline** repeats the proposed tolerance study. Use the repository-level audit for end-to-end electrical and release checks.
* [The checker](checks.py) considers 5,980,611 occurrence pairs per pose. It skips nonoverlapping bounding boxes at 0.000001 mm, reuses rigidly identical intra-station pairs and subdivides terminal compounds by solid. W01 sweep edges use conservative radial bounds. OpenCASCADE common volume above 0.00001 mm³ is an intersection. No such retained pairs appear in either [packed](PackedClashes.csv) or [deployed](DeployedClashes.csv) nominal pose. Face contacts, unresolved assemblies, chemistry and tool motion require separate qualification.
* The illustrations are CAD tessellations with service cutaways, labels and selected hidden groups. They do not replace the authoritative poses. Review the separate [adverse corner report](../studies/kit-tolerances/Corner.csv) before interpreting nominal fits. The archive remains on engineering HOLD.
