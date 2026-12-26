# DP2 · Modular UPS with two direct-mounted inductors

Both Coilcraft AGP2923-103KL 10 µH inductors now mount on the underside of the expanded Power PCB. The three removable sources retain the existing Control boards, 86 mm station pitch and six phase positions. **Nominal fit passes in CAD. The cooling requirement fails at the shared 450 W AC target with a 35 °C inlet.** The hottest case estimate is the floor under the two winding supports.

**Engineering HOLD.** Keep JP602, R535, R546, R8405 and R8408 open. No purchase, fabrication, assembly, programming, battery connection or energized operation is approved. The plots, fixture designs, simulations and offline checks establish no operating rating.

![Underside of the Power board with supports hidden, showing L501, L502 and C502](mechanical/views/Mount.png)

## Open the design

In the combined archive, start with **DP2-Review.pdf**. Extract the entire directory before opening either application. The smaller KiCad and FreeCAD downloads contain separate viewing subsets. Use the combined archive for cross-references and replay.

| Question | Native files | Inspection evidence |
|---|---|---|
| How do the blades land? | KiCad 9 [Power](kicad/Power/Power.kicad_pro) and [Control](kicad/Control/Control.kicad_pro) | [Mounting drawing](kicad/drawings/Power-Mounting.pdf) in front projection, [board checks](kicad/README.md) |
| Where are the supports and thermal paths? | FreeCAD 1.0 [Source](mechanical/Source.FCStd) or [STEP](mechanical/Source.step) | [Mechanical study](mechanical/README.md), [exploded Power](mechanical/views/Exploded.png), [roof](mechanical/views/Duct.png) |
| Do all three stations fit? | [Packed](mechanical/Packed.FCStd) and [Deployed](mechanical/Deployed.FCStd) | [Packed audit](mechanical/PackedAudit.csv), [deployed audit](mechanical/DeployedAudit.csv) |
| How would insertion be checked? | Separate [Nest](mechanical/Nest.FCStd) and [Gauge](review/Gauge.FCStd) or [gauge STEP](review/Gauge.step) | [Transfer](mechanical/Transfer.csv), [joint and tolerance review](review/README.md) |
| How hot does it get? | [Thermal calculations](thermal/README.md) | [Temperatures](thermal/Heat.csv), [local floor limits](thermal/FloorRequired.csv), [independent checks](review/HeatCheck.csv) |

In Source, toggle Power, Supports and Cooling with Space. Set **Review.B2** to 30 mm for an exploded inspection and restore 0 mm for measurement. In Gauge the trial dimensions occupy B2–B4. The gauge and nest are bench tooling. Keep all project libraries, copyright notices and local models beside the KiCad files.

## What changed

The 68 × 56 mm card gains two 17 × 29 mm extensions for the overvoltage circuits. The 68 × 85 mm U-shaped outline adds 25.9% laminate while leaving the center open for the relay and loom. The bridge row moves 5 mm. Both obsolete diode tab bores are removed. [Power](kicad/Native.csv) has 166 footprints, 947 tracks and 284 vias. Both projects report zero ERC, DRC, unconnected and parity issues, including zone refill checks. The Power rules have no ignored categories. Control remains unchanged from DP1. Copper capacity, dynamic behavior and insulation still require qualification.

The [force paths](kicad/PhasePaths.csv) run from the shared J562–J589 feed through R591 or R592 into winding pin 1. Pin 2 goes directly to SW1 or SW2. Four plated slots replace the four remote links. Eight unplated holes accept the support pins. Two separate floor arches take the 37 g bodies on insulated beds. The [30 g load trial](mechanical/Supports.csv) assigns 10.89 N to each winding. Bond strength, creep, ferrite loading and solder strain remain open.

All 13 inter-board signal lands stay in place. J675–J575 carries SYNCIN and J581–J681 returns the 90° monitor. At 100 kHz the three LM5170-Q1 channel pairs occupy ticks **0/500, 333/833 and 667/167** within 1,000 ticks. A cold vacancy leaves the corresponding pair empty. The [timing replay](review/timing.sh) covers 136 launch profiles, 18 incidents, 44 witness trials and 65,536 requests. Coherent false feedback can still pass. Verify signed currents, gate and Kelvin routing, phase loss, R580 discharge continuity, independent interruption and latched shutdown. The [hot return model](thermal/Balance.csv) predicts about 1.10 A through the J571/J671 bias return at 24 V and 240 W.

## Where the fit can fail

The [source audit](mechanical/SourceAudit.csv) checks 777 objects. Each kit contains 3,432. No modeled pair overlaps by more than 0.00001 mm³ at nominal dimensions. At 314 × 282 × 224 mm the packed case is **19.835 L**. The [upper tolerance stack](../dual-phase/mechanical/Case.csv) reaches **20.069 L**. Batteries, spares, unplaced electronics and their connections remain outside the claim.

* **Blade insertion.** Four 1.54 × 4.83 mm finished slots have rounded ends. Under [guided insertion](review/Guide.csv), ±0.05 mm per axis and ±0.25° yaw plus pattern and transfer errors leave 0.053 mm at the low board opening and just 0.003 mm at the GO plate. At ±0.15 mm and 1° the large blade interferes by 0.127 mm. A 0.45 mm transverse shift fails all four slots.
* **Wire and metal motion.** With 0.45 mm movement, M06 and the J589 jacket each retain 0.05 mm. The [T1 edge to C527.2](review/Metal.csv) starts at 0.548 mm. Adding 0.10 mm solder growth loses the gap. Limiting motion to 0.20 mm leaves 0.248 mm. Qualify physical stops, rear fillets and continuous edge insulation. The [Q502 rear pickup](review/Dielectric.csv) spans 0.171 mm² of HB2 and 0.086 mm² of PGND under the mask.
* **C502.** The straight-lead capacitor sits perpendicular to Power, inverted with leads up and vent down. The documented upright-to-horizontal range excludes that pose. Require supplier acceptance, qualified restraint and safe discharge routing, or redesign. The [62 alternate positions](mechanical/ReservoirFit.csv) all collide. The [lead study](review/Capacitor.csv) also requires selection by measured pitch.

## Cooling decision

Four aluminum nitride tiles, a rear shoe and 35 fins improve the heat path. The [fan and duct curves](thermal/Pressure.csv) meet at **5.154 CFM and 188 Pa**. The fin and frame variation trial gives only 4.814 CFM against a 5 CFM minimum. Confirm through-flow independently of fan speed. Test seal leakage and exhaust pickup across three neighboring stations.

At a 24 V post, clean contacts, 30 °C room and 5 K intake warming, the 240 W DC trial predicts Q502 at 101.09 °C, L501 at 84.97 °C, body at 64.11 °C and **local floor at 65.57 °C**. The 30.57 K rise exceeds 30 K. Removing all intake warming still gives 60.57 °C against a 60 °C ceiling. At 28 V the same trial gives 63.81 °C on the floor at 35 °C intake.

Sharing 450 W AC requires 226.47 W DC per station in the partial system budget. At a 35 °C inlet, the clean floor estimates are **64.59/63.03 °C** at 24/28 V. With the floor included, the [5 W sweep](thermal/FloorIntercept.csv) last clears its temperature screens at 150/165 W clean or 120/135 W worn. These are model comparisons only. Better heat rejection or reduced demand, measured thermal margins and independent fault protection are required.

## Reproduce the offline checks

Run from the directory containing `direct-mount/`. In the full ZIP verify `sha256sum --check --quiet SHA256SUMS` before opening files. Use a working copy for CAD replay. The combined ZIP includes the selected historical inputs for these checks. Background documents outside DP2 may refer to other parts of the full repository.

Use Debian Python 3.11+ with NumPy and SciPy, KiCad 9 including pcbnew and stock libraries, and FreeCAD 1.0 with Part. The timing replay also uses GCC with UBSan, ARM Cortex-M4 GNU C, Icarus 12, Yosys 0.52 and ABC. See [tool setup](../firmware/kit/README.md). The optional view rebuild uses Blender 4.3.

```sh
(cd direct-mount/kicad && /usr/bin/python3 -B verify.py)
bash direct-mount/mechanical/rebuild.sh audit
bash direct-mount/review/check.sh
bash direct-mount/thermal/check.sh
bash direct-mount/review/timing.sh
bash direct-mount/mechanical/rebuild.sh verify
```

The last command reopens the native assemblies and STEP files and takes several minutes. To regenerate the illustrated review and ZIPs in a new directory, install Open Sans TTF, ReportLab, Pillow and PyMuPDF. These scripts read the saved CAD views and render both KiCad boards.

```sh
out="$(mktemp -d)"
python3 -B direct-mount/package/brief.py "$out"
python3 -B direct-mount/package/bundle.py "$out"
(cd "$out" && sha256sum --check DP2-SHA256SUMS.txt)
```
