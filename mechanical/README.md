# Dock study D.01

**Mechanical concept for review only.** Use the native FreeCAD 1.0 file to inspect and change nominal geometry. The supplier insert, latch articulation, hold-downs, tolerances and protective boundaries still require detailed engineering. The design has no fabrication, wet-service, electrical or mechanical approval.

## Read the assembly

- `DockReview.pdf` combines four sheets of shaded geometry, dimensioned FreeCAD TechDraw projections, interface notes and the equipment volume study. The images derive from the FreeCAD solids with rendering-only edge softening, color and label overlays.
- `freecad/DockStudy.FCStd` contains a spreadsheet, a head, one master converter with an App::Link instance, an operating end cap and two hidden transport covers. The muted blue, gray and dark volume blocks provide equipment space. They do not describe approved boards or connector geometry.
- `step/DockStudy.step` contains the entire 314-solid concept at its seated positions. Individual STEP files retain assembly coordinates. The two transport covers use a shoulder-local datum. `CoverA` protects a left A face and `CoverB` protects a right B face. Neither includes electrical contacts or codes. Hide the neighboring section before examining a cover. For the master enclosure, set the cover's X translation to 228 mm for A or 372 mm for B.
- From the operator position, +X runs toward the cap, +Y runs to the rear fins and +Z goes up from the floor. The front wall is Y = 0. Body shoulders of module 1 are at X = 228 and 372 mm. The module 2 shoulders are at X = 384 and 528 mm. Front and rear internal latch keepouts are included. Keep the inverter separate.

## Parameter study

Edit the blue cells of the FreeCAD spreadsheet, then recompute. Preserve a copy first. A single master drives the next converter. The nominal pitch is 156 mm. At 162 mm the reloaded model recomputed to 588 mm total width. No changed size automatically inherits the nominal interference checks. Some reserved volumes, guard features and mounting patterns use fixed sizes. The sheet has no automatic range enforcement.

| Study quantity | Nominal geometry | Evidence still needed |
|---|---|---|
| Installed pitch | 144 mm shell and 12 mm seam | Thermal and conductor limits must independently accept the pitch. The 16-place example occupies 2,760 mm before service allowances. |
| J105A / B | 102 × 78 mm insert envelope, centered at Y 130 and Z 136 mm | Replace both insert envelopes from controlled drawings. The 2 mm Travel variable adds axial space at B only. It has no relationship to the catalog's 2.4 mm float figure. |
| Dry joint | Two 4.5 mm shoulder lands and 3 mm compressed gasket | Select profile, material, compression force, adhesive or groove, boot, drainage and environmental test basis. The current seats and rear collars are provisional. |
| Location | Asymmetric guides engage sleeves 10 mm before the seated stop plane | Confirm supplier guide and pin travel, minimum float, skew, wear, locking strength and latch proof. Shoulder spacing is 22 mm at sleeve entry and 13 mm at nominal initial seal contact. |
| Harness | 90 mm between rear insert faces with a 50 mm deep bend allowance | Confirm flexible 25 mm² lead geometry, strain relief, minimum radii and hot aged resistance. The through conductor reservations are schematic and the board never carries neighbor current. |
| Thermal | 24 mm rear fin projection with insulating spreader provision | Close device losses, gap pads, case isolation, hot spot sensing, vent and convection tests before pitch freeze. |
| Service | Locked battery cover, front and rear latch envelopes, guarded controls and paired feet | The sealed electrical entry and interlock mechanism need proof. No human action or connector travel isolates power. A separate guarded clamp position is required before any battery-only release. |

## Verification record

`fit_results.csv` records all nominal positive-volume overlap candidates after bounding-box screening. The operating chain and both isolated cover fits had zero overlaps above 0.00001 mm³. The first model iteration had six guide sleeve to panel collisions. The revised sleeve relief follows the bearing outer diameter, eliminating the solid overlaps. Machining clearance and sealing tolerances remain open.

`approach_results.csv` samples three aligned seam approaches at ten offsets each. The largest opening is 32 mm beyond the seated position. Mechanical latches remain represented by parked rigid envelopes and the gasket retains its compressed study thickness. The check excludes lateral and angular errors, deformation and actual plug engagement. It cannot certify contact order or actuator behavior.

`geometry_inventory.csv` provides the assembled location and boundaries of each study volume. It is excluded from procurement. `exchange_results.csv` records CAD re-import counts, total solid volume and span. The total includes reserved volumes and cannot be converted to product mass. Hardware tests V27–V38 remain open.

## Rebuild a clean copy

From this folder, run the following in order on the supplied environment. The scripts overwrite the generated model and reports, so preserve manual edits in a separate copy.

```sh
./run_model.sh
/usr/bin/python3 project_model.py
./render.sh
python3 make_review.py
```

The geometry generator uses FreeCAD 1.0, Open CASCADE and Qt offscreen. It writes its own temporary home under `build/`. The Linux system Python handles FreeCAD. Blender 4.3 renders the tessellations with Cycles on CPU. The default Python runtime needs Pillow and ReportLab with Open Sans and DejaVu Sans Mono. The PDF and views use D.01 nominal dimensions and fixed annotations. Update projections, reference placements and callouts when the study changes.
