# DP2 · Direct-mounted inductors

[Hardware](../README.md) · [Release status](requirements.md) · [Offline checks](workflow.md#offline-checks) · [Original PDF source](https://github.com/streydog-agent/modular-ups/blob/7fcb192cdc7b5420c7b140d3299a71171a463d19/direct-mount/package/brief.py)

**Engineering HOLD.** DP2 mounts both inductors on the underside of the Power board. The modeled parts fit at nominal dimensions. At a 35 °C inlet, the floor under the windings exceeds the 60 °C limit in the shared 450 W AC trial.

In the [station model](../mechanical/Source.FCStd), toggle Power, Supports and Cooling with Space. The [nest](../mechanical/Nest.FCStd) and [gauge](../verification/review/Gauge.FCStd) are separate tooling studies. See the [transfer record](../mechanical/reports/Transfer.csv). Set `Review.B2` to 30 mm for an exploded view and restore 0 mm before measuring.

| Power assembly | Roof and cooling duct |
| --- | --- |
| ![Power underside with the mounted inductors and capacitor](../mechanical/views/Mount.png) | ![Roof and cooling duct](../mechanical/views/Duct.png) |

[Board checks](../electronics/README.md) · [Station geometry](../mechanical/README.md) · [Independent review](../verification/review/) · [Timing and inhibits](../firmware/sync/)

## What changed

The 68 × 56 mm card gains two 17 × 29 mm extensions for the overvoltage circuits. The 68 × 85 mm U-shaped outline adds 25.9% laminate while leaving the center open for the relay and loom. The bridge row moves 5 mm. Both obsolete diode tab bores are removed. [Power](../electronics/Native.csv) has 166 footprints, 947 tracks and 284 vias. Both projects report zero ERC, DRC, unconnected and parity issues, including zone refill checks. The Power rules have no ignored categories. Control remains unchanged from DP1. Copper capacity, dynamic behavior and insulation still require qualification.

The [force paths](../electronics/PhasePaths.csv) run from the shared J562–J589 feed through R591 or R592 into winding pin 1. Pin 2 goes directly to SW1 or SW2. Four plated slots replace the four remote links. Eight unplated holes accept the support pins. Two separate floor arches take the 37 g bodies on insulated beds. The [30 g load trial](../mechanical/reports/Supports.csv) assigns 10.89 N to each winding. Bond strength, creep, ferrite loading and solder strain remain open.

All 13 inter-board signal lands stay in place. J675–J575 carries SYNCIN and J581–J681 returns the 90° monitor. At 100 kHz the three LM5170-Q1 channel pairs occupy ticks **0/500, 333/833 and 667/167** within 1,000 ticks. A cold vacancy leaves the corresponding pair empty. The [timing replay](../firmware/sync/check.py) covers 136 launch profiles, 18 incidents, 44 witness trials and 65,536 requests. Coherent false feedback can still pass. Verify signed currents, gate and Kelvin routing, phase loss, R580 discharge continuity, independent interruption and latched shutdown. The [hot return model](../verification/thermal/Balance.csv) predicts about 1.10 A through the J571/J671 bias return at 24 V and 240 W.

## Where the fit can fail

The [source audit](../mechanical/reports/SourceAudit.csv) checks 777 objects. Each kit contains 3,432. No modeled pair overlaps by more than 0.00001 mm³ at nominal dimensions. At 314 × 282 × 224 mm the packed case is **19.835 L**. The [upper tolerance stack](../mechanical/reports/Case.csv) reaches **20.069 L**. Batteries, spares, unplaced electronics and their connections remain outside the claim.

* **Blade insertion.** Four 1.54 × 4.83 mm finished slots have rounded ends. Under [guided insertion](../verification/review/Guide.csv), ±0.05 mm per axis and ±0.25° yaw plus pattern and transfer errors leave 0.053 mm at the low board opening and just 0.003 mm at the GO plate. At ±0.15 mm and 1° the large blade interferes by 0.127 mm. A 0.45 mm transverse shift fails all four slots.
* **Wire and metal motion.** With 0.45 mm movement, M06 and the J589 jacket each retain 0.05 mm. The [T1 edge to C527.2](../verification/review/Metal.csv) starts at 0.548 mm. Adding 0.10 mm solder growth loses the gap. Limiting motion to 0.20 mm leaves 0.248 mm. Qualify physical stops, rear fillets and continuous edge insulation. The [Q502 rear pickup](../verification/review/Dielectric.csv) spans 0.171 mm² of HB2 and 0.086 mm² of PGND under the mask.
* **C502.** The straight-lead capacitor sits perpendicular to Power, inverted with leads up and vent down. The documented upright-to-horizontal range excludes that pose. Require supplier acceptance, qualified restraint and safe discharge routing, or redesign. The [62 alternate positions](../mechanical/reports/ReservoirFit.csv) all collide. The [lead study](../verification/review/Capacitor.csv) also requires selection by measured pitch.

## Cooling decision

Four aluminum nitride tiles, a rear shoe and 35 fins improve the heat path. The [fan and duct curves](../verification/thermal/Pressure.csv) meet at **5.154 CFM and 188 Pa**. The fin and frame variation trial gives only 4.814 CFM against a 5 CFM minimum. Confirm through-flow independently of fan speed. Test seal leakage and exhaust pickup across three neighboring stations.

At a 24 V post, clean contacts, 30 °C room and 5 K intake warming, the 240 W DC trial predicts Q502 at 101.09 °C, L501 at 84.97 °C, body at 64.11 °C and **local floor at 65.57 °C**. The 30.57 K rise exceeds 30 K. Removing all intake warming still gives 60.57 °C against a 60 °C ceiling. At 28 V the same trial gives 63.81 °C on the floor at 35 °C intake.

Sharing 450 W AC requires 226.47 W DC per station in the partial system budget. At a 35 °C inlet, the clean floor estimates are **64.59/63.03 °C** at 24/28 V. With the floor included, the [5 W sweep](../verification/thermal/FloorIntercept.csv) last clears its temperature screens at 150/165 W clean or 120/135 W worn. These are model comparisons only. Better heat rejection or reduced demand, measured thermal margins and independent fault protection are required.

[Packed view](../mechanical/views/Packed.png) · [Deployed view](../mechanical/views/Deployed.png) · [Return to hardware](../README.md)
