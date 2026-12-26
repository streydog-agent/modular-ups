# DP2 · Power distribution and station design

[Hardware](../README.md) · [Release status](requirements.md) · [Offline checks](workflow.md#offline-checks) · [Power diagram](PowerDomains.svg) · [Fuse schematic](../electronics/drawings/Fuse-Schematic.pdf)

**Engineering HOLD · 0 units, 0 J.** No signed release applies to this branch. The [safety requirements](requirements.md#auxiliary-power) and hardware lockouts still apply.

## Auxiliary power

The [power diagram](PowerDomains.svg) follows the paired conductors from the three station tees to the head and back to each tap. The [KiCad changes](../electronics/interfaces/Auxiliary.md) reduce the packaged SCW-family and UWS converters from six to four per station. With eleven at the head, that gives 23 instead of 29. The 20 × 3 W SCWN and 3 × 54 W UWS ratings sum to 222 W of nameplate capacity. Rail limits are local. The sum gives neither actual demand nor available system output. The count excludes U2501, local regulators, integrated isolated drivers and the LM5170 power stages.

The [interface parts register](../electronics/interfaces/Parts.csv) grows by 156 units, from 2,024 to 2,180 for the compact kit. Of these, 702 lack prices. The change does not establish a net cost saving.

| Boundary | Decision and remaining risk |
| --- | --- |
| One head | Keep U90007 on the meter and U90010 on the brake. A [shared supply](../verification/domains/RejectedMeter.csv) would require 1.991 W at the meter current limit against a 1.8 W hot allowance. They share HOLD12 upstream and BUS_RET downstream. Preserve both cut, run and loop channels. |
| One station | Keep U8107 on TAP12 and U90130 on its own floating input-cut secondary. Independent OVA12 and OVB12 stores feed U90088 and U90091. Their outputs share PGND. A common AUX12 failure can reach all three taps. |
| Tee gates | U90138 transfers drive energy and command across one barrier. Reference the gates to TAPSS at Q90009 and Q90010. Leave R90198 open. Retain the independent input cutoff, K501, K90011 and the two fuses. Verify loss of RET10 and the actual time to interrupt fault current. |
| Fan and coils | U90145 draws through R8400, F1401, K90015 and D90011. U90170 guards the output. A shorted regulator can exceed the fan limit [before cutoff](../verification/domains/Overshoot.csv). This local stage shares PGND and removes the old module’s internal barrier. Require independent opening of K90015, airflow proof and latched shutdown. Never feed this load from RET10. |

**Fan shutdown.** The [Cutoff sheet](../electronics/drawings/Cutoff-Schematic.pdf) separates converter enable BIAS_ALLOW from K90015 contact command BIAS_CLOSE. U90180 requires both port requests, PORT_HEALTH and PORT_LOCKED for PACK_PROOF. Loss of PACK_PROOF, RET_OK, BIAS_KEEP or the U90182 hold signal asynchronously clears U90181. A return to valid levels must never re-arm the contact. R90346 remains open.

The [fault review](../verification/domains/Risks.md) still needs proof of clear recovery before BIAS_ARM, a bounded handoff from BIAS_GRACE to INPUT_LOSS_N and shutdown during partial power loss. U90147 and U309 remain provisional. U90171 through U90174 condition slow edges. The open-drain Q90013 mirror separates the SAFE3 pull-up at R90174 from V3V3 at R8311 on Control. Verify the actual INPUT_LOSS at J7616 during collapse of either rail.

**Modularity.** A vacant battery position leaves the tap and through conductors in place. The retained load still includes the head and all three stations. The two vacant phase slots remain empty. The [six routed PCB designs](../verification/domains/Boards.csv), clock assignments and external through connections stay unchanged. The [offline checks](../verification/domains/challenges.py) compare all eight [cold occupancy patterns](../firmware/sync/Vacancies.csv), 256 arm cases and 2,048 bias transitions. They test the wiring and ideal logic only. A [single overvoltage or watchdog trip](../verification/domains/Review.md#what-can-still-go-wrong) can leave the other arm latched. A stuck BIAS_GRACE can mask input loss. Require independent cross-trip, a nonretriggerable timeout and proof of actual contact positions.

**Vacancy and expansion.** Three energized secondary loads would dissipate [1.016 W per vacant station](../verification/domains/Review.md#power-and-station-count) in bias resistors alone, above the 0.5 W example. The 14-station count of 67 instead of 95 is arithmetic only. Both the carrier current and [phase spacing](../firmware/sync/Spacing.csv) exclude that configuration.

**Placement.** The [FreeCAD gauges](../mechanical/Auxiliary.FCStd) test selected placements only. The [fan wire trial](../mechanical/reports/AuxTrials.csv) intersects the existing roof. The [feedthrough study](../mechanical/reports/AuxRuns.csv) tests four insulated leads in one proposed sleeve on a copy of the cooler. The new cutoff logic remains unplaced. The off-board circuits still require physical realization, insulation, heat removal and cable routing.

**Power margin remains open.** At 10.8 V the [retained trunk trial](../verification/domains/Chain.csv) needs 52.66 W. At 80% conversion that draws 65.8 W before wiring, above the original 60 W screen. [Output resistor losses](../verification/domains/Bleeds.csv) fall from 7.685 to 4.216 W at nominal voltage. This excludes conversion loss, tee drive and the local fan branch. At 80% capacitance and 10.6 V after a step, the [time to 10 V](../verification/domains/Stores.csv) is 9.97 ms for HOLD12, 6.20 ms for TAP12 and 14.01 ms for each OVP store. That TAP12 result assumes the new logic fits the existing allocation. Counting just the two [additional bias loads](../verification/domains/Risks.md#retained-protection-and-shutdown) above that allocation lowers it to 6.14 ms. None covers the illustrative 20 ms. Startup, selective clearing, undervoltage shutdown and safe discharge remain unproved.

## Front-panel fuse bay

Each station has two removable fuses on its positive branch. The cover has no interlock. [Cold service](requirements.md#fuse-service) needs independent proof that both sides of each fuse are dead.

## Follow one station

Open [Source.FCStd](../mechanical/Source.FCStd) for the installed parts and [Service.FCStd](../mechanical/Service.FCStd) for the 90° cover pose with F501 withdrawn. In KiCad, open [Disconnect](../electronics/interfaces/Disconnect/Disconnect.kicad_pro) and select [Fuses](../electronics/interfaces/Disconnect/Fuses.kicad_sch), sheet 2. The two sockets face forward at Z = 28.5 mm.

| Front position | Fixed socket and slotted carrier | Deep contact | Carrier contact |
| --- | --- | --- | --- |
| Left F501 · X = 32.5 mm | FH501 and FC501 | FH501.1 to K501.2 via T14 on OUT_F | FH501.2 to J104.1 via T15 on BUS_TAP |
| Right F1101 · X = 61 mm | FH1101 and FC1101 | FH1101.2 to Q90009.2 via T17 on TEE_F | FH1101.1 to J104.1 via T16 on BUS_TAP |

Both positions use a SCHURTER FEC 0031.1631 socket, a 0031.1613 carrier and a Littelfuse 0314010.MXP fast ceramic 10 A link. The [six sets](../verification/fuses/README.md) cost £52.56 ex VAT at the recorded quantities, or $67.20 using rounded [parts register](../electronics/interfaces/Parts.csv) prices. This excludes the cover, seals, wiring, spares and labor. The socket tab numbers are project assignments pending supplier and continuity checks.

The [net register](../electronics/interfaces/Signals.csv) places **J104.2 on TEE_N**, with K90011 between TEE_N and PGND. The direct PGND description in the [Rev D specification](specification.md) is historical. Keep separate return and pole checks. A fault at J104.1 can draw current through either link. T14 and T17 can each see a fault upstream of their own link. The [four routes](../mechanical/reports/FuseRuns.csv) total 141.85 mm before termination allowances. The two outer runs have individual sleeves. K501, J104 and tee terminations still require physical definition and fault qualification.

## What the model establishes

The bay sits below J101. Compared with the original DP2 front panel, the battery port rises 15 mm, the five status lamps 14 mm and the local proof keys 2 mm to Z = 48 mm. Two upper retainer allowances replace the lower J101 latch placeholder. The [revised pockets](../mechanical/reports/BayVolumes.csv) preserve the reserved volumes. Actual components still need placement and clearance checks.

* **Access.** All [72 clearance checks](../mechanical/reports/FuseAccess.csv) show zero interference. Two test factory tool access. The remaining 70 cover a flat blade, screw retraction, 48 sampled cover angles and both axial pulls with the local battery plug withdrawn and adjacent stations present. Allow 180 mm of free space in front. The [native readback](../mechanical/reports/ServiceReopen.csv) checks the saved extraction pose. Confirm carrier release, retention, grip, contact travel and cartridge tolerances on real parts before relying on this motion.
* **Fit.** The [contact checks](../mechanical/reports/FuseContacts.csv) and [wire paths](../mechanical/reports/FusePaths.csv) describe geometry. The [0.45 mm movement trial](../mechanical/reports/FuseFit.csv) leaves 0.05 mm between the T14 sleeve and P3 or P4, between Kelvin leads W01 and W02 and between W02 and FH501. Qualify restraint, strain relief, insulation and seal compression. Touch protection needs verification with either carrier partly released, absent or broken. The socket's IP40 rating gives no installed water protection claim.
* **Heat.** At 5 A with doubled link resistance and allocated joints, the [pair dissipates 1.675 W](../verification/fuses/Heating.csv). Each link contributes 0.525 W against an estimated allowance of 0.5 W at 65 °C local air. Measure the closed bay under hot, aged and ripple conditions. The original DP2 floor limit also remains exceeded.
* **Faults.** The link datasheet gives 10 kA at 125 V DC. At 52.5 V the [head bank stores 56.23 J](../verification/fuses/Storage.csv). A hypothetical 5 mΩ loop starts at 10.5 kA in an ideal discharge calculation. Establish actual current from each end, DC interruption, total clearing energy, containment and coordination. A current-limited fault may persist below fuse pickup. Retain independent hardware cutoff and latched shutdown.

## Direct-mounted inductors

In the [station model](../mechanical/Source.FCStd), toggle Power, Supports and Cooling with Space. The [nest](../mechanical/Nest.FCStd) and [gauge](../verification/review/Gauge.FCStd) are separate tooling studies. See the [transfer record](../mechanical/reports/Transfer.csv). Set `Review.B2` to 30 mm for an exploded view and restore 0 mm before measuring.

| Power assembly | Roof and cooling duct |
| --- | --- |
| ![Power underside with the mounted inductors and capacitor](../mechanical/views/Mount.png) | ![Roof and cooling duct](../mechanical/views/Duct.png) |

[Board checks](../electronics/README.md) · [Station geometry](../mechanical/README.md) · [Independent review](../verification/review/) · [Timing and inhibits](../firmware/sync/)

### Power board and controls

The 68 × 56 mm card gains two 17 × 29 mm extensions for the overvoltage circuits. The 68 × 85 mm U-shaped outline adds 25.9% laminate while leaving the center open for the relay and loom. The bridge row moves 5 mm. Both obsolete diode tab bores are removed. [Power](../electronics/Native.csv) has 166 footprints, 947 tracks and 284 vias. Both projects report zero ERC, DRC, unconnected and parity issues, including zone refill checks. The Power rules have no ignored categories. Control remains unchanged from DP1. Copper capacity, dynamic behavior and insulation still require qualification.

The [force paths](../electronics/PhasePaths.csv) run from the shared J562–J589 feed through R591 or R592 into winding pin 1. Pin 2 goes directly to SW1 or SW2. Four plated slots replace the four remote links. Eight unplated holes accept the support pins. Two separate floor arches take the 37 g bodies on insulated beds. The [30 g load trial](../mechanical/reports/Supports.csv) assigns 10.89 N to each winding. Bond strength, creep, ferrite loading and solder strain remain open.

All 13 inter-board signal lands stay in place. J675–J575 carries SYNCIN and J581–J681 returns the 90° monitor. At 100 kHz the three LM5170-Q1 channel pairs occupy ticks **0/500, 333/833 and 667/167** within 1,000 ticks. A cold vacancy leaves the corresponding pair empty. The [timing replay](../firmware/sync/check.py) covers 136 launch profiles, 18 incidents, 44 witness trials and 65,536 requests. The [timing bench](../firmware/sync/timing_tb.sv) still accepts coherent feedback with the converter absent and an inverted broadcast 5 µs late. Verify signed currents, gate and Kelvin routing, phase loss, R580 discharge continuity, independent interruption and latched shutdown. The [hot return model](../verification/thermal/Balance.csv) predicts about 1.10 A through the J571/J671 bias return at 24 V and 240 W.

## Where the fit can fail

The [station](../mechanical/reports/SourceAudit.csv), [packed](../mechanical/reports/PackedAudit.csv) and [deployed](../mechanical/reports/DeployedAudit.csv) audits include the relevant package gauges. No modeled pair overlaps by more than 0.00001 mm³ at nominal dimensions. At 314 × 282 × 224 mm the packed case is **19.835 L**. The [upper tolerance stack](../mechanical/reports/Case.csv) reaches **20.069 L**. Batteries, spares, unplaced electronics and their connections remain outside the claim.

* **Blade insertion.** Four 1.54 × 4.83 mm finished slots have rounded ends. Under [guided insertion](../verification/review/Guide.csv), ±0.05 mm per axis and ±0.25° yaw plus pattern and transfer errors leave 0.053 mm at the low board opening and just 0.003 mm at the GO plate. At ±0.15 mm and 1° the large blade interferes by 0.127 mm. A 0.45 mm transverse shift fails all four slots.
* **Wire and metal motion.** With 0.45 mm movement, M06 and the J589 jacket each retain 0.05 mm. The [T1 edge to C527.2](../verification/review/Metal.csv) starts at 0.548 mm. Adding 0.10 mm solder growth loses the gap. Limiting motion to 0.20 mm leaves 0.248 mm. Qualify physical stops, rear fillets and continuous edge insulation. The [Q502 rear pickup](../verification/review/Dielectric.csv) spans 0.171 mm² of HB2 and 0.086 mm² of PGND under the mask.
* **C502.** The straight-lead capacitor sits perpendicular to Power, inverted with leads up and vent down. The documented upright-to-horizontal range excludes that pose. Require supplier acceptance, qualified restraint and safe discharge routing, or redesign. The [62 alternate positions](../mechanical/reports/ReservoirFit.csv) all collide. The [lead study](../verification/review/Capacitor.csv) also requires selection by measured pitch.

## Cooling decision

Four aluminum nitride tiles, a rear shoe and 35 fins improve the heat path. The [fan and duct curves](../verification/thermal/Pressure.csv) meet at **5.154 CFM and 188 Pa**. The fin and frame variation trial gives only 4.814 CFM against a 5 CFM minimum. Confirm through-flow independently of fan speed. Test seal leakage and exhaust pickup across three neighboring stations.

At a 24 V post, clean contacts, 30 °C room and 5 K intake warming, the 240 W DC trial predicts Q502 at 101.09 °C, L501 at 84.97 °C, body at 64.11 °C and **local floor at 65.57 °C**. The 30.57 K rise exceeds 30 K. Removing all intake warming still gives 60.57 °C against a 60 °C ceiling. At 28 V the same trial gives 63.81 °C on the floor at 35 °C intake.

Sharing 450 W AC requires 226.47 W DC per station in the partial system budget. At a 35 °C inlet, the clean floor estimates are **64.59/63.03 °C** at 24/28 V. With the floor included, the [5 W sweep](../verification/thermal/FloorIntercept.csv) last clears its temperature screens at 150/165 W clean or 120/135 W worn. These are model comparisons only. Better heat rejection or reduced demand, measured thermal margins and independent fault protection are required.

[Packed view](../mechanical/views/Packed.png) · [Deployed view](../mechanical/views/Deployed.png) · [Return to hardware](../README.md)
