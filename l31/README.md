# L3.1 • Expandable battery system

**Architecture review remains open. No board transfer, purchase, fabrication, powered operation or service permission.** These are editable engineering studies. Start with the [eight-page illustrated review](L31_Review.pdf), [offline 3D viewer](mechanical/review/L31_viewer.html) and [action register](review/Actions.csv).

## What is in the case

The closed CAD model measures **314 × 282 × 224 mm, 19.834752 L**. It contains one 450 W class inverter, a controller, three identical source housings, coded tail, transit covers, all six cable assemblies with clamps, lid, webbing and two shelves. The external batteries, larger inverter and optional recovery carrier travel separately. Only one inverter is fitted at a time. The proposed loaded gauge of 314.6 × 282.6 × 224.6 mm totals 19.968279 L. This is an acceptance target for inert trials. Nominal geometry alone cannot establish production tolerances, usable retention, cable springback or backpack fit.

### FreeCAD 1.0 and STEP

| Configuration | Native assembly | Exchange |
|---|---|---|
| Travel kit | [Packed](mechanical/models/L31_Packed.FCStd) | [STEP](mechanical/models/L31_Packed.step) |
| 450 W candidate | [Deployed](mechanical/models/L31_Deployed.FCStd) | [STEP](mechanical/models/L31_Deployed.step) |
| 1,500 W candidate with bank pod | [Upgrade](mechanical/models/L31_Upgrade.FCStd) | [STEP](mechanical/models/L31_Upgrade.step) |
| Fourteen positions | [Expansion](mechanical/models/L31_Expansion.FCStd) | [STEP](mechanical/models/L31_Expansion.step) |
| Raised targets, no batteries | [Reach](mechanical/models/L31_Reach.FCStd) | [Target positions](mechanical/review/Reach.csv) |
| Two-station inspection fixture | [Dock coupon](coupon/DockCoupon.FCStd) | [STEP](coupon/DockCoupon.step) |
| Optional carrier, 3.243 L | [Recovery](coupon/Recovery.FCStd) | [STEP](coupon/Recovery.step) |

Open the **00 / Fit study controls** spreadsheet in a main assembly. B2 opens the tray layers or separates the source stations. B3 lifts the packed controller or separates the AC module. Set both back to zero for the checked state. Use Fit all after moving parts. Motion illustrates the assembly sequence. The separate [packing checks](mechanical/packing/README.md), [interface tests](mechanical/interfaces/README.md) and [coupon](coupon/README.md) describe limits.

In the viewer, choose **Configure**, change the module count from 1 to 16, select either inverter and use **Separate**. **Inside** isolates the controller and upgrade bank allocations. Drag to orbit and scroll to zoom. Download the HTML to a local computer and open it in a WebGL 2 browser with DecompressionStream. The viewer includes all geometry and needs no network. The headless test exercised the generated HTML in memory, including all seven modes. The cloud browser blocks direct file URLs.

### KiCad 9

Extract the entire directory so the projects retain their local symbol library. Use [the compact project](electrical/kicad/Battery_L31.kicad_pro), [upgrade](electrical/upgrade/Upgrade_L31.kicad_pro) or [fixture](electrical/instrument/Instrument_L31.kicad_pro). The [electrical guide](electrical/README.md) links the three schematic PDFs, BOMs, wiring table, net audits, auxiliary power, service and stop assumptions. Each hierarchy depicts one repeatable source and a head. The [152-box PCB allocation](floorplan/README.md) is a separate user-layer drawing with no copper or footprints.

The compact and larger inverter docks share a main DC face, two monitored seats and the J405 isolated monitor feed. The upgrade adds a separate J406 connection to a fourteen-can bank on its own carrier. J406 reserves a 40 × 24 mm shutter for eight logical positions. HV and low-voltage separation, insertion travel, terminal routing and vent clearances need a supplier section. The shutters and service covers show where proof is required. They do not model working contacts.

## Review disposition

The [independent review](review/Independent.md) records the **first** L3.1 electrical pass, before corrections. It is retained for traceability. The final exports and [response](electrical/README.md) supersede its part counts and circuit descriptions. J406 now includes isolated diagnostics, state feedback and an independent trip. The updated schematic adds per-can proofs, independent mirror paths and bleed checks. The [divider comparison](analysis/Divider.md) isolates the change from 200 kΩ to 2 MΩ. The [installed drain budget](electrical/verification/divider_budget.csv) additionally includes permanent bleeds. At sixteen positions the upgrade leaves only 0.328 mA for other leakage. Check response time and noise together with leakage.

**Proposed requirements changes remain pending.** The 450 W kit uses a 32–50 mF effective window in place of the Rev D 120–180 mF range. The upgrade targets 120–160 mF. Neither can be accepted on nominal capacitance alone. Other assumptions include 120 V, a dry adjacent inverter, cold-only exchange, no accessory sockets, omitted field starter and separate transport for the large option. No 450 W limiter step has been added. The [dynamic and thermal report](analysis/README.md) documents failures and the [offline dispatch study](dispatch/README.md) distinguishes installed and post-loss ceilings. The [supervisory model](controls/README.md) is an offline requirements test. No firmware or powered specimen is supplied.

**Rev D §28 milestone 4** has schematic exports, BOMs, pin tables, maps, calculations, proposed owners and [verification records](review/Verification.csv). **Milestone 5** has the [single-station schematic review](electrical/verification/net_audit.md), digital coupon, dimensional inspection plan, simulated ordered chains, fault injection, wear and loss studies. The physical dead coupon, independent signoff, approved parts, thermal and fault qualification and footprint release remain outstanding. The [36 original findings](../tdr/decisions/Findings.csv) are covered by the 15 action records. Every inherited test and all six additional checks remain open. AI-assisted review is preliminary.

## Reproduce

Use a scratch copy. From this directory run `bash review/check.sh` with Python 3 and NumPy to refresh offline studies and cross-check the existing outputs. That script reads the exported netlists. To regenerate them, first run `bash electrical/rebuild.sh` with KiCad CLI 9. Follow the [floorplan](floorplan/README.md) and [fixture](coupon/README.md) instructions for those separate models. The mechanical scripts use Linux FreeCAD 1.0, system Python, Blender 4, Open Sans and DejaVu. Report generation also uses ImageMagick and ReportLab. Commands below replace generated files in the working copy.

```bash
cd mechanical
bash source/make.sh Packed Deployed Upgrade Expansion
export PYTHONPATH=/usr/lib/freecad/lib
for script in approach interface joint_check packing_check reach
do
  /usr/bin/python3 -B "source/$script.py"
done
unset PYTHONPATH
python3 -B source/budget.py
python3 -B source/verify.py
python3 -B source/viewer.py
bash source/render.sh Packed Open Lower Layers Deployed Exploded Large Expansion Dock Banks
cd ..
python3 -B review/report.py
```

The evidence snapshot in the release includes the relevant original Rev D requirements, TDR tables, original solver and dock schedule. Keep their relative paths intact. The full design history remains in the parent repository.
