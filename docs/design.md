# DP2 · Power distribution and station design

> **Centralized reference.** This document records an earlier design. Use the [distributed plan](implementation-plan.md) and [current roadmap](roadmap.md) for new work. Earlier issue numbers, circuit settings and action lists are historical.

[Hardware](../README.md) · [Release status](requirements.md) · [Offline checks](workflow.md#offline-checks) · [Power diagram](PowerDomains.svg) · [Fuse schematic, p. 6](../electronics/drawings/archive/StationInterfaces-Schematic.pdf#page=6)

**Engineering HOLD · 0 units, 0 J.** No signed release applies to this branch. The [safety requirements](requirements.md#auxiliary-power) and hardware lockouts still apply.

## Auxiliary power

The [shared-rail design](../electronics/distribution/README.md) places all four auxiliary conversions in the head. U91001 represents the new Cincon converter on the revised U2501 carrier once. U91002, U91003 and U91004 derive SYS5, SYS3V3 and SYS10V5 from SYS12. The [inventory](../verification/shared/Migration.csv) includes local regulators and isolated power devices omitted from the previous module count. The change retires 63 of 64 identified positions and replaces the carrier module, plus an unresolved isolated coil supply function, and adds three stages. Replacement sensing, gate drive, branch control and wiring still need parts and space. Net savings remain unknown.

| Decision | Consequence to prove |
| --- | --- |
| Permanent bus return | W9601 connects J9601.P2 to the station high-current return and J104.2. NT91001 bonds the head. K90011, its drive and its indication are gone. P2 carries both auxiliary return and opposing export current. The [segment study](../verification/shared/Segments.csv) finds zero net current at about 2.603 A export per station. Prove continuity independently under cancellation and prove shutdown on loss. |
| Separate battery switching | Both poles of K8101 and K90008 remain in series upstream of the bond. Verify all four contacts and each isolated raw pack. No raw negative jumper or alternate return via sense, shields, service equipment, clock, CAN or metalwork. |
| Separate protected taps | F90010 and F90011 feed the two overvoltage branches. Both depend on SYS5. A failed-high regulator can damage both. SYS3V3 loss can blind X9617 and remove X9620 control. The [loss cases](../electronics/distribution/Failure.csv) show which functions lose bias together when SYS12 fails. Require passive gate discharge and independent physical interruption, including with welded contacts or failed sensors. |
| Fan and coils | The unheld SYS12 branch passes through F1401, K90015 and X9640. Prove pickup and shutdown separately from the gate drivers. The [pickup trial](../verification/shared/README.md) needs 1.095 A against the inherited 0.95 A lower limit. No automatic retry. |
| Isolation | Rework jaw sensing, AC measurement and floating gate drive before sharing control power. Keep the AC side behind a qualified measurement barrier. ISO_SRC, LOCSS and TAPSS are switching nodes. Neither these nor the Kelvin pairs may carry bus return current. |

**Startup and margins.** The [cold-start circuit](startup.md) feeds an isolated Cincon 9–75 V primary through two guarded input paths. Its negative floats during transfer. Remove the old output OR and service feed. [Sequenced demands](../verification/start/Stages.csv) include the shared controller, fan and coil timing and a 2 W service allowance. All-at-once pickup is excluded. The 8.3 A converter rating still requires thermal derating, proof of capacitive startup and line transient tests. The [transfer replay](../verification/start/README.md) separates input storage, bus energy, regulator dropout and clock assumptions. The accepted cases depend on actual battery profiles and boost response. No physical handoff has been demonstrated.

**What carries over.** Each station still uses Power and Control. A vacant pack leaves both phase slots vacant and must preserve all through paths. Budget all three installed taps. The original phase schedule remains in force. The [base models](../mechanical/README.md) preserve the earlier geometry. The [shared-rail fit study](../mechanical/Shared.md) checks selected replacement envelopes against the packed kit. Replace the old four-way power connection with a physically incompatible six-way interface. P4 has changed from return to +5 V. The new converter host, tap protection, high-current P2 bond, keyed contacts and harness have no verified installation. M07 ends at the retired K90011 allocation. Both [T19 replacement trials](../mechanical/reports/SharedReturn.csv) encounter obstructions on the way to J104.2.

## Front-panel fuse bay

Each station has two removable fuses on its positive branch. The cover has no interlock. [Cold service](requirements.md#fuse-service) needs independent proof that both sides of each fuse are dead.

## Follow one station

Open [Source.FCStd](../mechanical/Source.FCStd) for the installed parts and [Service.FCStd](../mechanical/Service.FCStd) for the 90° cover pose with F501 withdrawn. In KiCad, open [Disconnect](../electronics/interfaces/Disconnect/Disconnect.kicad_pro) and select [Fuses](../electronics/interfaces/Disconnect/Fuses.kicad_sch), sheet 2. The two sockets face forward at Z = 28.5 mm.

| Front position | Fixed socket and slotted carrier | Deep contact | Carrier contact |
| --- | --- | --- | --- |
| Left F501 · X = 32.5 mm | FH501 and FC501 | FH501.1 to K501.2 via T14 on OUT_F | FH501.2 to J104.1 via T15 on BUS_TAP |
| Right F1101 · X = 61 mm | FH1101 and FC1101 | FH1101.2 to Q90009.2 via T17 on TEE_F | FH1101.1 to J104.1 via T16 on BUS_TAP |

Both positions use a SCHURTER FEC 0031.1631 socket, a 0031.1613 carrier and a Littelfuse 0314010.MXP fast ceramic 10 A link. The [six sets](../verification/fuses/README.md) cost £52.56 ex VAT at the recorded quantities, or $67.20 using rounded [parts register](../electronics/interfaces/Parts.csv) prices. This excludes the cover, seals, wiring, spares and labor. The socket tab numbers are project assignments pending supplier and continuity checks.

The [shared station](../electronics/distribution/SharedStation/SharedStation.kicad_sch) fixes J104.2 at STN_RET_HIGH_CURRENT. The older [net register](../electronics/interfaces/Signals.csv) describes the superseded switched return. A fault at J104.1 can draw current through either link. T14 and T17 can each see a fault upstream of their own link. The [four routes](../mechanical/reports/FuseRuns.csv) total 141.85 mm before termination allowances. The two outer runs have individual sleeves. K501, J104 and tee terminations still require physical definition and fault qualification.

## What the model establishes

The bay sits below J101. Compared with the original DP2 front panel, the battery port rises 15 mm, the five status lamps 14 mm and the local proof keys 2 mm to Z = 48 mm. Two upper retainer allowances replace the lower J101 latch placeholder. The [revised pockets](../mechanical/reports/BayVolumes.csv) preserve the reserved volumes. Actual components still need placement and clearance checks.

* **Access.** All [72 clearance checks](../mechanical/reports/FuseAccess.csv) show zero interference. Two test factory tool access. The remaining 70 cover a flat blade, screw retraction, 48 sampled cover angles and both axial pulls with the local battery plug withdrawn and adjacent stations present. Allow 180 mm of free space in front. The [native readback](../mechanical/reports/ServiceReopen.csv) checks the saved extraction pose. Confirm carrier release, retention, grip, contact travel and cartridge tolerances on real parts before relying on this motion.
* **Fit.** The [contact checks](../mechanical/reports/FuseContacts.csv) and [wire paths](../mechanical/reports/FusePaths.csv) describe geometry. The [0.45 mm movement trial](../mechanical/reports/FuseFit.csv) leaves 0.05 mm between the T14 sleeve and P3 or P4, between Kelvin leads W01 and W02 and between W02 and FH501. Qualify restraint, strain relief, insulation and seal compression. Touch protection needs verification with either carrier partly released, absent or broken. The socket's IP40 rating gives no installed water protection claim.
* **Heat.** At 5 A with doubled link resistance and allocated joints, the [pair dissipates 1.675 W](../verification/fuses/Heating.csv). Each link contributes 0.525 W against an estimated allowance of 0.5 W at 65 °C local air. Measure the closed bay under hot, aged and ripple conditions. The original DP2 floor limit also remains exceeded.
* **Faults.** The link datasheet gives 10 kA at 125 V DC. At an illustrative 52.5 V the [head bank stores 56.23 J](../verification/fuses/Storage.csv). A hypothetical 5 mΩ loop starts at 10.5 kA in an ideal discharge calculation. Establish actual current from each end, DC interruption, total clearing energy, containment and coordination. A current-limited fault may persist below fuse pickup. Retain independent hardware cutoff and latched shutdown.

## Direct-mounted inductors

In the [station model](../mechanical/Source.FCStd), toggle Power, Supports and Cooling with Space. The [nest](../mechanical/Nest.FCStd) and [gauge](../verification/review/Gauge.FCStd) are separate tooling studies. See the [transfer record](../mechanical/reports/Transfer.csv). Set `Review.B2` to 30 mm for an exploded view and restore 0 mm before measuring.

| Power assembly | Roof and cooling duct |
| --- | --- |
| ![Power underside with the mounted inductors and capacitor](../mechanical/views/Mount.png) | ![Roof and cooling duct](../mechanical/views/Duct.png) |

[Board checks](../electronics/README.md) · [Station geometry](../mechanical/README.md) · [Independent review](../verification/review/) · [Timing and inhibits](../firmware/sync/)

### Power board and controls

The 68 × 56 mm card gains two 17 × 29 mm extensions for the overvoltage circuits. The 68 × 85 mm U-shaped outline adds 25.9% laminate while leaving the center open for the relay and loom. The bridge row moves 5 mm. Both obsolete diode tab bores are removed. [Power](../electronics/Native.csv) has 166 footprints, 947 tracks and 284 vias. Both projects report zero ERC, DRC, unconnected and parity issues, including zone refill checks. The Power rules have no ignored categories. The base Control input remains unchanged from DP1. See the [population changes](../electronics/distribution/Assembly/Population.csv) for the review variant. Copper capacity, dynamic behavior and insulation still require qualification.

The [force paths](../electronics/PhasePaths.csv) run from the shared J562–J589 feed through R591 or R592 into winding pin 1. Pin 2 goes directly to SW1 or SW2. Four plated slots replace the four remote links. Eight unplated holes accept the support pins. Two separate floor arches take the 37 g bodies on insulated beds. The [30 g load trial](../mechanical/reports/Supports.csv) assigns 10.89 N to each winding. Bond strength, creep, ferrite loading and solder strain remain open.

All 13 inter-board signal lands stay in place. J675–J575 carries SYNCIN and J581–J681 returns the 90° monitor. At 100 kHz the three LM5170-Q1 channel pairs occupy ticks **0/500, 333/833 and 667/167** within 1,000 ticks. A cold vacancy leaves the corresponding pair empty. The [timing replay](../firmware/sync/check.py) covers 136 launch profiles, 18 incidents, 44 witness trials and 65,536 requests. The [timing bench](../firmware/sync/timing_tb.sv) still accepts coherent feedback with the converter absent and an inverted broadcast 5 µs late. Verify signed currents, gate and Kelvin routing, phase loss, R580 discharge continuity, independent interruption and latched shutdown. The [hot return model](../verification/thermal/Balance.csv) predicts about 1.10 A through the J571/J671 bias return at 24 V and 240 W.

## Where the fit can fail

The [station](../mechanical/reports/SourceAudit.csv), [packed](../mechanical/reports/PackedAudit.csv) and [deployed](../mechanical/reports/DeployedAudit.csv) audits include the relevant package gauges. No modeled pair overlaps by more than 0.00001 mm³ at nominal dimensions. At 314 × 282 × 224 mm the packed case is **19.835 L**. The [upper tolerance stack](../mechanical/reports/Case.csv) reaches **20.069 L**. Batteries, spares, unplaced electronics and their connections remain outside the claim.

* **Blade insertion.** Four 1.54 × 4.83 mm finished slots have rounded ends. Under [guided insertion](../verification/review/Guide.csv), ±0.05 mm per axis and ±0.25° yaw plus pattern and transfer errors leave 0.053 mm at the low board opening and just 0.003 mm at the GO plate. At ±0.15 mm and 1° the large blade interferes by 0.127 mm. A 0.45 mm transverse shift fails all four slots.
* **Wire and metal motion.** With 0.45 mm movement, M06 and the J589 jacket each retain 0.05 mm. The [T1 edge to C527.2](../verification/review/Metal.csv) starts at 0.548 mm. Adding 0.10 mm solder growth loses the gap. Limiting motion to 0.20 mm leaves 0.248 mm. Qualify physical stops, rear fillets and continuous edge insulation. The [Q502 rear pickup](../verification/review/Dielectric.csv) spans 0.171 mm² of HB2 and 0.086 mm² of PGND under the mask.
* **C502.** The straight-lead capacitor sits perpendicular to Power, inverted with leads up and vent down. The documented upright-to-horizontal range excludes that pose. Require supplier acceptance, qualified restraint and safe discharge routing, or redesign. The [62 alternate positions](../mechanical/reports/ReservoirFit.csv) all collide. The [lead study](../verification/review/Capacitor.csv) also requires selection by measured pitch.

## Cooling decision

The following figures reproduce the earlier thermal study. Recalculate losses and airflow with the shared supply, revised fan branch and higher auxiliary demand.

Four aluminum nitride tiles, a rear shoe and 35 fins improve the heat path. The [fan and duct curves](../verification/thermal/Pressure.csv) meet at **5.154 CFM and 188 Pa**. The fin and frame variation trial gives only 4.814 CFM against a 5 CFM minimum. Confirm through-flow independently of fan speed. Test seal leakage and exhaust pickup across three neighboring stations.

At a 24 V post, clean contacts, 30 °C room and 5 K intake warming, the 240 W DC trial predicts Q502 at 101.09 °C, L501 at 84.97 °C, body at 64.11 °C and **local floor at 65.57 °C**. The 30.57 K rise exceeds 30 K. Removing all intake warming still gives 60.57 °C against a 60 °C ceiling. At 28 V the same trial gives 63.81 °C on the floor at 35 °C intake.

Sharing 450 W AC requires 226.47 W DC per station in the partial system budget. At a 35 °C inlet, the clean floor estimates are **64.59/63.03 °C** at 24/28 V. With the floor included, the [5 W sweep](../verification/thermal/FloorIntercept.csv) last clears its temperature screens at 150/165 W clean or 120/135 W worn. These are model comparisons only. Better heat rejection or reduced demand, measured thermal margins and independent fault protection are required.

[Packed view](../mechanical/views/Packed.png) · [Deployed view](../mechanical/views/Deployed.png) · [Return to hardware](../README.md)
