# Load · replay and remaining decisions

This is a local mechanical and wiring design on `design/distributed-450`. The [user manual](../../docs/User-Manual.md) and [receiving review](Inspection.md) reflect the owner's decision to end the kit at the unmodified factory AC outlets. Keep the remaining PCB logic, pin assignments, seat chain, OFF request and protective functions unchanged. Apply only the [physical part choices](Changes.csv) against the field ledger. **HOLD · zero units and zero joules.**

## Reproduce from the checkout

Check the [input hashes](Basis.csv) and [supplier evidence](Sources.csv) first. Use stock Debian FreeCAD 1.0 with its system Python, NumPy, SciPy, ReportLab and Noto Sans / DejaVu Sans Mono. The `python3` on PATH must also provide ezdxf. The launcher isolates its FreeCAD profile, requires no saved user preference and runs offscreen. Headless OpenGL messages may appear. Check process exit, reported numbers and document readback.

~~~sh
cd physical/Load
./run.sh check
./run.sh verify
./run.sh geometry
./run.sh travel
./run.sh service
./run.sh shop
./run.sh handling
/usr/bin/python3 -B balance_load.py
~~~

| Test | Expected nominal disposition |
|---|---|
| check | Reopen five gzipped STEP files, verify SHA-256, order, solid validity, volumes and extents. Then place 422 solids in Packed / Load. Deployed / Row contributes 360 from this table and its separated parking plate contributes three to UnusedCovers. Add the corresponding Station table per [Pack](Pack.md). |
| verify | Reopen the self-contained document and compare to the exchange. Exercise deployment, cover visibility, service slide and a temporary stock edit, then revert. The display alternatives are mutually exclusive. |
| geometry | Compare the regenerated adapter, appliance, PCB and mating parts. Reject any nominal positive interference above 0.00001 mm³. Verify both vent projections separately. Whole row, case and joint engagement remain integration tests. |
| travel | Sweep the rigid bodies, compare 197 cable poses and repeat exact common volume at nine travel stations. See [scope and limitations](Pack.md#evidence-and-limits). |
| service | Verify seat, actuator, board pilot rejection, both targets, rocker, fuse, pole cover and tool access, factory face gauges, control runs and FG jumper. Test the shifted keys, oversize support and other intentional failures. |
| shop | Recalculate the development and machining tables. Parse all 28 production DXFs, check geometry and file hashes, reproduce the BOM and weight model and read back 45 detailed parts. |
| handling | Exercise shop and field sequences, tool approaches, all 26 countersunk seats and the local sole calculation. The independent 100 N sensitivity case on Base2 exceeds the elastic screen and remains recorded. |
| balance | Recalculate trial centres, split-span sensitivity and the mass proxy. Use actual measured mass properties to qualify support. |

Regenerate intentionally and together. `./run.sh update` rewrites the exchange. `./run.sh native` rebuilds the assembly and readback. STEP serializer differences can change hashes. For approved mechanical changes rerun `production.py --write`, `control.py --write`, `earth.py --write`, `receipt.py --write`, `motion.py --write` and `balance_load.py --write` with system Python as applicable. Rebuild `flats.py --write` and `bill.py --write` with PATH Python before recomputing mass. Re-run the read-only set after updating the associated drawings and downstream pose manifests.

For drawing regeneration, `./run.sh details` extracts the projected edges in a temporary profile, verifies detail tables and writes Fabrication.pdf, Machining.pdf and Intake.pdf. Regenerate the geometric ledgers separately with `project.py --write`, `tighten.py --write` and `sole.py --write` after an approved design change. With Debian Blender 4.3, ImageMagick and a compatible CPU, `./run.sh views` makes the supporting review illustrations. Append one or more view names, for example `./run.sh views Latch Board`, for a selective update. `./run.sh guide` rebuilds Assembly.pdf once those images exist. The renders provide orientation only. Camera, masking, explode vectors and materials are in [render.py](render.py). Lighting noise can vary between renders. The extended, factory and latch illustrations precede a small edge adjustment on the underside of the LD-99 rocker plinth. Refer to the final STEP, DXF and shop set for that joint.

## Qualification before any build

* Prove [exact appliance fit](Inspection.md), guarded handling and site protection. Obtain the manufacturer's approval of the proposed DC source, ventilation and grounding provisions.
* Verify [joint registration and fasteners](README.md), full travel, cold key transfer, tool access, strain isolation and all interchanges with physical tolerances, repeated motion and shipping shock.
* Confirm strand, terminal, tooling, solder, pull, protective continuity, touch barriers, insulation, fire properties, clearances and the actual fuse's safe interruption envelope. Resolve every installation and output hazard including the open-remote failure mode.
* Validate occupied case, dynamic loads, wetting and fatigue, thermal margins and single faults. The local checks are the designer's review. Independent integration and a separate release decision remain mandatory.

The superseded experiment at `b7fb0dd` retained a failed handling case and was withdrawn. Its former auxiliary path also intersected the DC wire at 122.5 of travel. The current assembly has no such accessory. The negative evidence remains in history. Replaying a prior native file or substituting US face geometry invalidates this review.
