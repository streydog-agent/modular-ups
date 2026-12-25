# C3.01 · Compact three-source FreeCAD study

**314 × 266 × 224 mm closed, 18.709 L.** This is the bounding box of the modeled hard case including the inverter, protection enclosure, cables, six clamps and flat strap. Only the external batteries are excluded from the kit. Weight was unconstrained. A bag needs an opening and internal dimensions that will pass the case. Litres alone cannot establish backpack fit.

![Case closed, tray open and equipment laid out](review/C3_comparison.png)

## Inspect the design

- [Illustrated review](review/C3_Design.pdf) covers both poses, the [exploded stack](review/Layers.png), controller, and first physical checks.
- Download [the interactive viewer](review/C3_viewer.html) and open locally in a current browser with WebGL 2 and DecompressionStream. Drag to rotate and scroll to zoom. **Layers** hides the outer tub and tray for visibility. The viewer uses display meshes with coordinates rounded to 1/32 mm.
- [Packed FreeCAD assembly](models/C3_Packed.FCStd) · [Deployed FreeCAD assembly](models/C3_Deployed.FCStd) · [Packed STEP](models/C3_Packed.step) · [Deployed STEP](models/C3_Deployed.step).
- [Size calculations and supplier references](review/Size_budget.md) include the 11.61 L DC and harness allocation, the alternative 218 mm case and the effects of larger parts.

In FreeCAD 1.0, open **00 / Fit study controls**. In the packed file, enter **45 mm** in B2 and use Fit all to spread the layers. Select individual groups and press Space to hide or restore them. B3 pulls the center cartridge forward for inspection with the case and plugs hidden. It does not move the lead or check service motion. Reset both blue cells to **0 mm** for the audited state. The spreadsheet sizes describe this state only. Groups in the tree contain named solids. Source dimensions and cable routing are in the Python generators.

## Space savings and tradeoffs

1. Three 70 × 165 × 102 mm converter cartridges and a controller share a **300 × 250 × 112 mm** chassis. The rear gallery, common backplane and protected input sockets replace separate docking faces and the coded end cap. Capacity is fixed at three positions. This requires a new interlock, termination, isolation and cooling design. The Rev D.01 electrical and mechanical baseline stays separate.
2. The upper tray stores one pair of leads per layer. Each pole has a provisional 6.5 mm six-conductor jacket, about 495 mm from clamp exit to plug including the fuse cover or boot. Each pair terminates at a single grouped connector. The [Mueller BU-111](https://www.muellerelectric.com/product_files/1046/DS-BU-111-%40.pdf) dimensions anchor the clip envelopes. Wiring, sensor covers, terminations, cable flex and simultaneous reach to actual battery terminals still need physical checks.
3. The rear bay holds the [MEAN WELL NTS-450-148](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF) body envelope, a terminal guard and a provisional AC protection pod. The detached feed stows over the inverter. It uses 443 mm of flexible cable between two 34 mm boots. The 48 V, 120 V AC class candidate sizes the enclosure only. Its 450 W nameplate establishes no system power rating. Recheck voltage settings, cutoffs, restart, independent protection and thermal limits. Rev D's larger inverter remains a separate option for the original system.
4. The deployed scene spans **900.56 × 907.86 × 112 mm** with the empty case set aside. The clamps are disconnected and the inverter is outside the case. Battery positions, safe separation, strain relief, ventilation and working access require extra room.

## What is verified

The two zero-offset models contain 524 and 450 solids respectively. The build checks exact intersections of candidate feature pairs, validates containment in the assigned packed bays and reopens each native model and STEP export. The audit CSVs report the source intersections and each file's reloaded dimensions, volumes and solid counts. The same six leads appear in both configurations. See the routing CSVs for length and sampled bend radii.

**Packaging study only.** No physical prototype or powered test has been performed. The modeled cartridges and controller reserve space for electronics. In particular the bus storage and metering bay offers 0.376 L, and the AC protection shell offers at most 0.437 L before wall thickness. Internal component fit, clearances, complete protection hardware, cooling, retention, assembly access, cable springback and manufacturing tolerances remain open. Do not fabricate or energize from this model. Use the case only for cold, isolated and discharged equipment.

## Reproduce the study

Run from this directory. The build used Linux, FreeCAD 1.0 with distribution Python and the module paths in make.sh, Blender 4.3, Python with NumPy and ReportLab, Poppler, Open Sans and DejaVu fonts. The scripts replace the generated files. Save edits separately.

```sh
bash source/make.sh Packed Deployed
python3 source/budget.py
python3 source/verify.py
python3 source/viewer.py
bash source/render.sh Deployed Packed Open Layers DC
python3 source/review.py
```

The CAD build uses Qt offscreen and writes logs and intermediate tessellations to build/. Check for SUCCESS in both logs. The rendered images add presentation lettering and a ground plane to the FreeCAD meshes. STEP exports retain the solids, with group names, controls and finishes available in the native documents.
