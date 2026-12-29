# Distributed 450 · PCB fabrication and population review

**Engineering HOLD · 0 serialized units · 0 J.** The intentional opens prevent the as-drawn station from supplying the inverter. No release for purchasing, fabrication, assembly, programming, service or power. These are offline design files. There has been no supplier upload, order, process acceptance or hardware test.

## Start here

Open the board's review ZIP, then its fabrication PDF. Page 1 is the JLCPCB order card. Page 2 covers orientations and inspection. The remaining pages show the placement, actual mask and legend images, stencil apertures with pin 1, and each copper layer after drilling. Zoom the vector sheets for small references. Use the native geometry for measurements.

| Review ZIP | Design quantity | Outline, mm | Copper layers | SMT front / rear | Through-hole | Chassis loads | DNP | Hand joints |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Power-review.zip | 3 | 160 × 100 | 6 | 72 / 146 | 10 | 4 | 8 | 47 |
| Control-review.zip | 3 | 160 × 70 | 6 | 267 / 0 | 0 | 0 | 7 | 71 |
| Inverter-review.zip | 1 | 73 × 28 | 2 | 5 / 0 | 0 | 0 | 0 | 13 |

Counts after the design quantity are per board. The kit has seven boards, 1,460 SMT and 30 through-hole parts, 12 remote chassis resistors and 45 intentional DNP sites. Supplier minimum quantities, process loss and extra samples are separate. The 367 wire joints include the chassis leads. The two flush Inverter targets receive neither wires nor parts. The Interconnect project describes the harness and has no PCB.

* Each **bare-CAM.zip** is a single routed design. It contains all copper films in X2 stack order, front and rear mask, paste and legend, the profile centreline and separate metric Excellon PTH and NPTH files. Rear paste is intentionally empty except on Power. Use the X2 FileFunction attributes. The automatic KiCad 9.0.2 job manifest is omitted because its internal copper numbering does not match the emitted X2 layer ordinals. The PDF drill maps stay outside the photo data.
* Each **stencil ZIP** contains that side's paste and the profile, byte-identical to the CAM. Use the 1:1 artwork as supplied and review foil choice, release, registration, solder volume and voiding with the assembler. No automatic reductions or panel marks have been applied.
* **Assembly** holds the one-board SMT-BOM and SMT-CPL pair, hand-fit and hand-joint schedules, complete site and pad records, pin 1 and the exclusion list. Candidate MPNs require sourcing and feeder checks. No LCSC codes, machine-specific angle offsets or substitutes have been assumed. Never populate deliberate opens. The Power and Control files include the 31 numbered wire pairs.
* **Evidence** includes all-severity KiCad reports, effective rules, drill maps, every hole, layer extents, measured minima, route lengths and each stencil window. **Source** pairs the live electrical sheets with the routed physical project in KiCad 9 and preserves the relative library and model paths. Open the project under Source/physical. The occupied STEP solids are package proxies.
* The **Boards** directory also has Checks.csv, SHA256SUMS and the common Freeze folder. Validate with `sha256sum -c SHA256SUMS` there and inside any extracted review ZIP. The outer review ZIP includes source and drawings. Only the inner photo and foil sets contain pure CAM data.

All dimensions are in millimetres unless stated otherwise. Origin is the upper-left board corner viewed through the front. X increases to the right. The Gerber, Excellon and SMT-CPL files use Y up, giving negative board Y values. Inspection drawings, pin, drill and site CSVs use Y down. A rear view flips X for the observer. The CPL retains KiCad anchors and angles modulo 360 on both faces. Verify orientation against the component mark and the library-specific pad 1 before accepting a placement proof.

## Independent readback

The build checks the actual compressed images. It reconstructs X2 lines, round and rectangular apertures, rounded corners, filled contours and Excellon paths. It compares every copper flash, net, trace endpoint and width and each filled zone contour with the saved PCB. Every round bore and routed slot must match its type, size and centre. The largest per-axis displacement on the 1 µm drill grid is 0.0005 mm on Control, zero elsewhere. Profile arcs and straight centreline sections match the intended outlines.

| Nominal result | Power | Control | Inverter |
|---|---:|---:|---:|
| Traces / vias | 950 / 662 | 2,595 / 675 | 45 / 2 |
| Planar length excluding pours and barrels | 4,085.615 | 8,169.113 | 126.292 |
| X2 net groups after drilling | 161 | 220 | 13 |
| Narrowest trace / project clearance | 0.20 / 0.20 | 0.16 / 0.15 | 0.40 / 0.25 |
| Smallest surface-pad dimension | 0.30 | 0.25 | 0.80 |
| Minimum different-net surface-pad gap | 0.20 | 0.15 | 0.85 |
| Minimum separate mask web | 0.20 | 0.15 | 0.75 |
| Via copper to mask opening | 0.20 | 0.20 | 0.55 |
| Minimum stencil web | 0.20 | 0.20 | 0.85 |
| Paste apertures front / rear | 297 / 438 | 880 / 0 | 12 / 0 |
| Minimum area ratio at 100 / 125 µm | 0.900 / 0.720 | 0.907 / 0.725 | 2.299 / 1.839 |

A separate Cairo rasterizer draws copper from the parsed Gerbers, removes the actual bores and labels four-connected islands on both 25 and 15.625 µm grids. Four mid-ring samples on every plated pad must agree on every traversed layer. Only plated barrels can join layers. Each connected group must correspond to exactly one X2 net and vice versa. Both grids gave the same group counts with no shorts, split nets or isolated copper. This finite-resolution test supplements exact vector comparison and DRC. It cannot predict etch variability or manufactured continuity.

Mask and paste checks use the actual side and aperture geometry. Power has nine common drain openings. Each comprises four overlapping extensions plus the same terminal 5. On Control and Inverter the plotted mask uses polygons. Their opening bounds differ by at most 0.0044 mm from the intended geometry, and area by less than 0.65%. Web measurements for those masks use conservative bounding boxes. Via-to-opening distances use the actual edges. All stencil flashes belong to fitted SMT sites. Area ratio divides the aperture area by its perimeter times foil thickness.

All route segments are horizontal, vertical or 45°. The final review retains the short controller escapes on Power, the mixed distribution and signal layer on Control and the separated dry-contact region on Inverter. Inspect the routing history in physical/Power/Review.md, physical/Control/Review/Final.md and physical/Inverter/README.md. The review sets use the last clean layouts, including the final Inverter legend adjustment. No geometry from the legacy boards under electronics is used.

## Electrical change boundary

The reference is `7abdb79ac80eb8f229a7bb1286c9587209930d1a`. The locked routed inputs are from `32e7c83e22c06070f15f5776a9082f4deca96f47`. The build exports both electrical hierarchies as KiCad XML. Freeze/Sheets.csv accounts for 39 sheets, 28 byte-identical and 11 reviewed. Changes.csv lists the exact part fields and removals. Pins.csv compares every former numbered pin. Inputs.csv binds the full source files by SHA-256. Tools.csv identifies the builder used for this delivery.

| Hierarchy | Sheets | Current references | Surviving numbered pins | Permitted delta |
|---|---:|---:|---:|---|
| Power | 10 | 290 | 706 | 14 package assignments |
| Control | 17 | 455 | 1,069 | 6 package assignments |
| Interconnect | 11 | 173 | 314 | Stock clamps, lead descriptions and in-line fuse arrangement |
| Inverter | 1 | 16 | 55 | U9122 package, bed lug, factory output and four field removals |

All 2,144 surviving pin identities and net names match the reference. The 12 removed pins belonged only to J9301, J9302, W90001 and QF90001. INV90001.L and .N retain OEM_L and OEM_N with explicit no-kit-wire end markers. Both appliance GFCI receptacles share one 450 W design goal. Installer protection for both outlets remains open. The chassis bond is independent. The C3 stock change preserves all pin assignments. The red and black Mueller clamps, separate temperature leads and unfused section ahead of F101 still require physical validation.

The allowed mechanical edits include corrected patterns under existing names, such as the K501 and U9652 bores. H553 and H554 are board-only fixtures. Every fitted board MPN, side, placement anchor, rotation and native pad net is compared with the circuit and assembly records. Unplaced library pad 1 is rotated and reflected independently. K501 has two physical bores for pin 1. Each routed project has 57 active DRC categories, zero exclusions, zero findings, zero unconnected items and zero schematic parity differences. All four native ERC reports have zero findings.

## Process and release checks

The process screen uses [JLCPCB rigid-board capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) and the [six-layer offer](https://jlcpcb.com/6-layer-pcb) reviewed 26 December 2026. Verify the current quote, DFM preview, panel and actual stack. Request 1.60 mm FR-4, 1 oz outer copper, 0.5 oz inner where applicable, ENIG, green LPI and white ink. The six-layer saved stack is a model. No impedance, temperature or current rating has been established.

* The specific SMD rule permits 0.25 × 0.25 lands. The six-layer summary also gives a generic 1.0 mm pad figure. Clarify it in DFM or RFQ for Power and Control. Check the 0.25 same-net track spacing interpretation on connected features. Review the supplier's through-via treatment. Both faces are covered in the artwork. Do not use solder-mask plugging with its 0.35 mm opening clearance.
* The minimum ink stroke is 0.15 and minimum text height 1.0. Eight Inverter body marks were originally 0.12 and lay outside the KiCad text check. They now use 0.15. Copper, targets, placement, drill and occupied STEP stay fixed.
* Power relay bores use tighter targets than the standard +0.13/−0.08 PTH tolerance. Confirm the precision service on these soldered parts, gauge the bores and verify all four plated slots. Use finished hole sizes. Qualify mechanical retention, clearances, soldering and the 1 oz thermal margin against the [LM5170-Q1 guidance](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf).
* The 125 µm stencil comparison follows TI's examples for the U501 4.60 square opening, [DDF0008A](https://www.ti.com/lit/ds/symlink/ina241a.pdf) lands and [RGX0011A](https://www.ti.com/lit/ds/symlink/tps62147.pdf) mask-defined bars. A thinner foil changes delivered volume. Check U740 and U750 for exactly nine central and eight perimeter windows each. Qualify actual release and reflow.
* The measured minima file distinguishes nominal screens from demonstrated capability. The 0.01 via-to-paste separation and 0.10 stencil web are internal checks for overlap and thin foil bridges. All ink, finish, hole, spacing, thermal, electrical safety, fault and qualification holds remain in force. The open links and inhibitors must stay as drawn.

## Reproduce from the repository root

Use the full Git history containing both commits, KiCad CLI 9.0.2, its stock footprints and symbols, system Python 3.13 with pcbnew, NumPy, SciPy, pycairo, ReportLab and DejaVu Sans fonts. The build runs offline in temporary storage. The output directory must be new or empty. These commands show a full temporary check, a separate retained build and the fast digest check.

~~~sh
make layout
/usr/bin/python3 -B physical/Fabrication/build.py --check
/usr/bin/python3 -B physical/Fabrication/build.py --output /tmp/ups-boards
/usr/bin/python3 -B physical/Fabrication/build.py --verify /tmp/ups-boards
~~~

The fast check validates the source and tool digests, package contents and exact agreement between stencil and photo files. Regenerate to repeat the native and geometric tests. KiCad adds timestamps to its reports, Gerbers, maps and drills, so a new package has new hashes. Negative tests include a changed part and net, wrong face or angle, a 2 µm drill shift, added and missing paste, cut and bridged CAN and an altered package summary.
