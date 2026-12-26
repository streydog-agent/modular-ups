# Modular UPS · compact design review

**HOLD for engineering review.** Zero units and zero electrical energy authorized. Do not order parts, fabricate, assemble, program, connect batteries or apply power. No independent approval, measured rating or tested kit is available.

[Start here · illustrated guide](START-HERE.pdf) · [Packed and deployed](manufacturing/package/Poses.pdf) · [Package and review sequence](BUILD_PACKAGE.md) · [First-lot review](reviews/prototype/README.md) · [Open findings](reviews/architecture/Concerns.csv) · [Stage decisions](engineering/Signoff.csv)

![Compact K01 study with a dry 450 W carrier, controller, three sources and coded tail](compact-kit/views/Row.png)

**Read the [six correction sheets](manufacturing/package/Review-notes.pdf) before P01 or BT01.** The [30 named omissions](manufacturing/package/Omissions.csv) include three JP401 barriers and one Brake R5016 in addition to 26 board positions. Check [31 more I1 exclusions](manufacturing/package/AdditionalDNP.csv) separately. Unplaced circuits cannot earn inspection credit.

**Open [index.html](index.html) after extraction** for the offline review. Trace each board in the [electronics atlas](compact-atlas/index.html), explore the [purchasing estimate](manufacturing/purchasing/index.html) or look up a step, test and record in the [illustrated manual](manufacturing/build-test/Bench.pdf). Keep all folders together. GitHub shows the source of the local HTML tools. If your browser blocks local files, follow the [loopback instructions](manufacturing/package/README.md#open-the-offline-tools).

## The design under review

Three independent batteries would feed a nominal 48 V chain through three current-controlled boost stages. Each 86 mm source uses **two circuit boards** and one pair of clamp leads. The 80 mm controller carries a clock master, supervisor and auxiliary carrier. One coded tail terminates the chain. The removable inverter is a dry 450 W class candidate. The larger inverter and its bank travel separately. Batteries are outside the case.

| Compact design | Count | Review files |
| --- | ---: | --- |
| Power R1 + Control R1 | 3 pairs | [Current KiCad sources](consolidation/source-integration/) · [Copper](consolidation/source-integration/Copper.pdf) · [Source housing](housings/source/Assembly.FCStd) |
| Supervisor R0, ClockHead S18-front and Carrier I1 | 1 each | [Supervisor](consolidation/controller/) · [Clock](consolidation/head/ClockHead.kicad_pro) · [Carrier](consolidation/interfaces/Carrier/) · [Head housing](housings/controller/Assembly.FCStd) |
| Combined Tail | 1 | [KiCad](consolidation/tail/Tail.kicad_pro) · [Termination schedule](manufacturing/harnesses/Tail.csv) |
| Remaining electrical functions | Incomplete | [I1 schematics](consolidation/interfaces/Schematics.pdf) · [Endpoints](consolidation/interfaces/Handoff.csv) · [Harness](manufacturing/harnesses/Harness.pdf) |
| K01 transport and deployment | 1 kit | [Assembly book](compact-kit/Assembly.pdf) · [Both poses, STEP and inventories](compact-kit/) · [Changes to M01](compact-kit/ECN.csv) |

| Source cutaway | Upper tray | Deployed with six clamps |
| --- | --- | --- |
| ![R1 boards in a single station](compact-kit/views/Station.png) | ![K01 packed top layer with a protected clamp pair and inverter](compact-kit/views/Open.png) | ![Three source chain with each pair of leads laid out, no batteries](compact-kit/views/Deployed.png) |

The ten routed PCB instances are only part of the system. [Assembly prints and CAM](manufacturing/pcba/) show each of the six designs. Find U501, the LM5170-Q1, on Power R1's underside at (43, 12) mm. Each Power uses one KEMET APL90A821LH080 at C502. R580 separates CAP_P from HV_LOCAL. **A break can leave the reservoir charged and remove protection from the converter.** The [fault analysis](reviews/architecture/) also identifies missing C501 input bulk and an underspecified R501 shunt.

## Where the design falls short

* **Volume.** The represented case is 314 × 282 × 224 mm, or 19.835 L nominal. [High-side tolerances](studies/kit-tolerances/) reach 20.069 L before resolving 1,964 unplaced electrical envelopes, missing M3501 key hardware and incomplete cable routes. [FM01](studies/fit-remedy/Review.pdf) reaches 19.916 L in a revised case trial with loose envelopes. It leaves 1,628 working positions unresolved. No complete under-20 L fit has been demonstrated.
* **Power.** The 240 W source target and inverter nameplate give no operating setting. [Illustrative assumptions](studies/requirements/) allow at most 436 W AC before line losses from three ideal 240 W contributions. No pack profile, chain length or fault response has been qualified. Loss requires shutdown and a new cold session. No live exchange.
* **Manufacturing.** The [Power J7822 mask opening](studies/library-transfer/L01/J7822.svg) overlaps a via. A [Supervisor R0 zone refill](studies/library-transfer/README.md) changes two inner copper layers. Keep the original exports frozen for comparison.
* **Cost.** The [planning list](manufacturing/purchasing/) estimates about **$32,400** for the compact product. All 808 lines lack quotes. Additional services, fixtures, spares, freight, tax and unresolved parts are separate. All purchase quantities authorized today are zero.
* **Variants.** [Q01 shunt](studies/shunt-selection/), [CAN tap](manufacturing/harnesses/Tap.csv), [R2 distributed storage](studies/power-remedy/) and [FM01 fit work](studies/fit-remedy/) are independent studies. No alternative is part of the compact order or CAM. [1,500 W class expansion](studies/kit-tolerances/Expansion.step) requires separate design, packaging and qualification.

## Review the evidence

[Release sequence](BUILD_PACKAGE.md) · [Deliverables](verification/kit-deliverables.csv) · [Roadmap](ROADMAP.md) · [Traceability](TRACEABILITY.md) · [Package checks](manufacturing/package/) · [Open issues](https://github.com/streydog-agent/modular-ups/issues)

From a complete checkout or the full extracted package, use Python 3.11 or later with assertions enabled.

~~~sh
python3 -B manufacturing/package/verify.py --desk
~~~

The package verifier also checks the complete manifest in an extracted archive. See [native replay](studies/active-checks/) for dependencies, recorded results and an unresolved legacy Power copper variance. Offline checks do not grant permission to build or test.

<details>
<summary>Historical designs and decisions</summary>

* [Control C and single APL90 reference](consolidation/) and [reference release review](consolidation/Release.md). Its eight-board count and installed rear ClockHead describe an earlier configuration.
* [Nine earlier layouts](boards/), [L3.2 design and studies](l32/), [L3.1](l31/), [expandable concept](chain/), [design review](tdr/) and [fixed-slot concept](compact/).
* [Original Rev D requirements](references/Battery_Module_Design_RevD.md), [initial package](REV_D.md) and [decision log](verification/issues.csv).

</details>
