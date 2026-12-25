# L3.01 · Expandable battery system

The compact L3 keeps three independent battery inputs and accepts **one removable inverter at the controller’s left**. Extend the right side with identical converters and move the coded end cap to the new last position. The chain needs no shared rack or loose inter-module links. Changes are for isolated, discharged equipment only.

![L3 modular architecture](review/L3_overview.png)

**Start with the [six-page design review](review/L3_Design.pdf) or [interactive 3D viewer](review/L3_viewer.html).** Download the self-contained HTML file and open it in a browser with WebGL 2 and DecompressionStream. In **Configure**, select the inverter, move the source slider from 1 to 16 and spread the joints with **Separate**. Drag to orbit and scroll to zoom. The installed width excludes inspection gaps. **Deployed** shows three disconnected harnesses. **Packed**, **Upper tray**, **Lower tray** and **Layers** show the compact kit.

## FreeCAD models

| Native assembly | STEP | Configuration |
|---|---|---|
| [Packed](models/L3_Packed.FCStd) | [STEP](models/L3_Packed.step) | 314 × 282 × 224 mm closed. 19.834752 L with the compact inverter and without external batteries. |
| [Deployed](models/L3_Deployed.FCStd) | [STEP](models/L3_Deployed.step) | 450 W module. 664 × 284 × 112 mm row. About 818 × 912 mm with leads shown. |
| [Upgrade](models/L3_Upgrade.FCStd) | [STEP](models/L3_Upgrade.step) | Same three sources, 1,500 W inverter. 884 × 284 × 112 mm row. About 1,038 × 912 mm with leads shown. |
| [Expansion](models/L3_Expansion.FCStd) | [STEP](models/L3_Expansion.step) | 1,500 W module and 14-source reference chain, 1,830 × 284 × 112 mm. Leads and batteries omitted. |

Open **00 / Fit study controls** in FreeCAD 1.0. In the three deployed models set B2 to **34 mm** to space the chain and B3 to **65 mm** to separate the inverter. Use Fit all after a change. Leads follow their cases only for inspection. In the packed model try **45 mm** in B2 to lift the layers, then **30 mm** in B3 to lift the covered head. Both controls at **0 mm** restore the checked assembly. Dimensions and the STEP copies describe that nominal state. Select groups in the tree and press Space to hide them. Geometry is organized into named solids and subassemblies. Edit component dimensions in the generators.

### Component coordinates

Use the operator’s view with positive X toward the cap, Y to the rear, Z up. All separate STEP files use their own interface datum. The battery-facing edge is Y = 0 and feet sit on Z = 0. For N converters, the joined DC width is **106 + 86N mm**. The controller and optional inverter share a dedicated interface on the opposite side from the source chain.

| Part | Place its local origin at X | Assembly behavior |
|---|---:|---|
| [Compact](models/Part_Inverter.step) or [large](models/Part_Upgrade.step) inverter | −80 mm | Choose one. Housing grows to the left by 300 or 520 mm. |
| [Controller](models/Part_Head.step) | 0 | J106 is at the origin. The inverter face is at −80 mm. |
| [Repeated source](models/Part_Source1.step) | 86 × (i − 1) mm | Source i starts at 1. J105A faces left, J105B right. |
| [End cap](models/Part_Tail.step) | 86 × N mm | J107 carries the diagnostic codes and CAN termination. |

All these X positions are mating planes. Projecting guides and parked latch parts nest in adjacent cases. The 86 mm pitch therefore differs from the 95 mm overall length of a loose source with those features. Allow additional room for service and cooling.

## Packing and integration

- **Storage.** The [lower compartment](review/Lower.png) holds the three linked sources, tail and plain A guard in front. The controller stows crosswise with its plain B guard. The [removable tray](review/Open.png) carries the 450 W module behind three insulated harness layers. Each contains two clamps, two leads, one fuse cover and one guarded plug. The direct 48 V dock eliminates the C3 loose feed. Only the compact version has a modeled case. The 520 mm inverter needs its own protective transport. The empty tray bay would remain unused if the original case travels with the larger unit.
- **Power.** Changing an inverter leaves the battery budget unchanged. The conditional Rev D example with three loaded 24 V sources screens at 300 W AC with either option. The current limiter profiles skip from 300 to 600 W. Reaching 450 W would require an additional qualified setting. The larger option screens at 1,500 W from twelve suitable 24 V sources under the resistance and other bounds in [Power and fit](review/Power_and_fit.md). A 14-station mixed example includes a single-source omission allowance.
- **Scope change.** The compact controller has no qualified replacement for the original Victron converter. Keep both 12 V outlets locked out. The J105 side inserts, through wiring, controller bank, latch proof, converter cooling and AC protective components are space reservations. They need real part placement and tests. The case grows past 20 L with just 2 mm extra height. Treat the volume as a CAD target.
- **Safety.** No hot swapping. Power down, isolate all energy sources and prove discharge before any change. Direct docking is a revision to the original separate dry inverter installation. The complete site must meet AC ventilation, dryness and battery ignition separation requirements. A remote feed and any additional protection or cable routing it needs are outside the present volume estimate. This study has no fabrication or power authorization.

Read [source docking](review/Dock.md), [AC module interfaces](review/AC.md) and [power and volume limits](review/Power_and_fit.md) for assumptions, supplier sources and results. The original C3 and Rev D.01 KiCad files are unchanged. The [S04 logical signal list](review/S04_scope.csv) preserves the baseline interface requirements. No new pin assignment or circuit implementation is implied.

## Reproduce the model

From this directory on the supplied Linux environment, use the following commands. Save any manual edits elsewhere before rebuilding. The scripts write fresh files. Dependencies include FreeCAD 1.0 with its system Python and Qt offscreen, Blender 4.3, Python 3 with NumPy and ReportLab, Open Sans and DejaVu fonts, ImageMagick and Poppler. The build logs and tessellations stay in build/.

```sh
bash source/make.sh Packed Deployed Upgrade Expansion
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B source/approach.py
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B source/interface.py
python3 source/budget.py
python3 source/verify.py
python3 source/viewer.py
bash source/render.sh Packed Open Lower Layers Deployed Row Exploded Upgrade Large Expansion Dock
python3 source/review.py
```

For another native row length, run e.g. `bash source/make.sh N6`. N1 through N16 use the larger inverter without harnesses. The HTML viewer covers both variants at each length. Printed lettering on the images is a presentation layer. The viewer uses the CAD tessellation rounded to 1/32 mm. Use native geometry for dimension checks.

Each CAD build checks nominal simultaneous fit, saves FreeCAD and STEP, reopens both, compares dimensions and volume, and exercises the displacement controls. In review/, the audit files record reloads, the inventory files give part names and bounds, and the routing files report length and bend radius. These checks exclude motion between sampled poses, elastic deformation, live contact engagement, tolerance stack, cooling and electrical qualification.
