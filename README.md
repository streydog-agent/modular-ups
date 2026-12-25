# Modular UPS

A portable 48 V power system designed to combine batteries of different voltages. Each battery has its own current-controlled boost converter. The sources connect in a chain to a controller and a removable AC inverter. A coded end cap closes the chain.

**L3.2 is the current engineering study. Power remains inhibited.** Battery loss calls for a latched shutdown and a verified cold restart. Uninterrupted output, hot swapping and continuous power ratings have yet to be demonstrated. The routed circuits now share two KiCad boards per battery module. The controller retains its clock board and the end cap uses one passive PCB. The full power system and production firmware remain incomplete. Keep batteries and appliances disconnected.

[Illustrated design review](l32/L32_Review.pdf) · [Design guide](l32/README.md) · [Roadmap](ROADMAP.md) · [Engineering milestones](https://github.com/streydog-agent/modular-ups/milestones) · [Open issues](https://github.com/streydog-agent/modular-ups/issues)

![Deployed compact system with the inverter on the left, controller, three source stations and tail cap](l32/mechanical/review/Row.png)

## Two boards per battery module

[Design and test results](consolidation/README.md) · [Copper and component locations](consolidation/review/Boards.pdf) · [Schematics](consolidation/review/Schematics.pdf) · [Offline interactive viewer](consolidation/review/Explore.html) · [FreeCAD source module](consolidation/mechanical/Source.FCStd)

![Battery module and rear face of Power with LM5170-Q1 and local drive](consolidation/review/Overview.png)

**The LM5170-Q1 is U501 on the back of [Power](consolidation/power/)**, centered at (43, 12) mm in KiCad. Open the [annotated layout](consolidation/review/Controller.png), [FreeCAD underside view](consolidation/mechanical/Power.FCStd) or [pin and loop review](consolidation/boost/). Both gate drives stay on Power. A dedicated pair runs to R501 on Control.

Each battery module still has **two PCBs**. Power carries the switching stage and center-fed reservoir at the cooled roof. [Control B](consolidation/control/) uses the rear of the floor PCB for the [10.5 V bias converter, analog command and fault trip](consolidation/aux/) and [phase generator, watchdog and shutdown latch](consolidation/phase/). A [13-wire harness](consolidation/mechanical/Harness.FCStd) connects them. Each end is identified in the [wire and pin map](consolidation/review/Harness.csv).

![Control board front and rear, with the phase engine and shutdown latch identified](consolidation/review/ControlFaces.png)

Three sources, the [installed clock master](boards/clock/ClockHead.kicad_pro) and [combined tail](consolidation/tail/) use eight PCBs in the routed subset. [KiCad checks](consolidation/review/Native.csv) passed on all three consolidated designs. A separate [controller head proposal](consolidation/head/) improves rear clearance but needs a thermal floor recess and new side contacts. The packed model retains the installed head.

**JP602 remains open.** Low-voltage rails, independent input and output isolation, cold enrollment, power wiring, hardware validation and release review remain outstanding. The [release checklist](consolidation/Release.md) links the evidence and outstanding work.

The [nine earlier layouts](boards/README.md) and [phase 1–4 evidence](engineering/README.md) remain available for comparison. **Fabrication and power remain on hold.**

## What fits in the kit

The current [packed](consolidation/mechanical/Packed.FCStd) and [deployed](consolidation/mechanical/Deployed.FCStd) FreeCAD files include the consolidated boards. The compact kit measures **314 × 282 × 224 mm** in FreeCAD, or **19.835 L**. That includes the 450 W class inverter, controller, three source housings, six clamps and leads, covers, tail and case. Batteries travel separately. The 1,500 W class inverter and its additional capacitor bank are a separate option.

| Original L3.2 configuration | Baseline FreeCAD assembly | Baseline STEP export |
| --- | --- | --- |
| Packed travel case | [Packed](l32/mechanical/models/L32_Packed.FCStd) | [Packed STEP](l32/mechanical/models/L32_Packed.step) |
| Three sources and compact inverter | [Deployed](l32/mechanical/models/L32_Deployed.FCStd) | [Deployed STEP](l32/mechanical/models/L32_Deployed.step) |
| Large inverter fit check | [Upgrade](l32/mechanical/models/L32_Upgrade.FCStd) | [Upgrade STEP](l32/mechanical/models/L32_Upgrade.step) |
| Fourteen-source example | [Expansion](l32/mechanical/models/L32_Expansion.FCStd) | [Expansion STEP](l32/mechanical/models/L32_Expansion.step) |

Download the [standalone viewer](l32/mechanical/review/L32_viewer.html) and open it locally in a WebGL 2 browser. Choose **Configure** to vary the chain from 1 to 16 stations, **Layers** to see packing order, or **Source** to inspect the power stage. The models reserve space for components. Physical fit, tolerance, sealing and cooling still need tests.

<details>
<summary>See the packing order and source module</summary>

| Travel case | Source module |
| --- | --- |
| ![Exploded case showing the three clamp pairs and removable inverter](l32/mechanical/review/Layers.png) | ![Source enclosure showing the fan inlet, docking face and isolated clock contacts](l32/mechanical/review/Source.png) |

</details>

## Electrical design

Open the project in KiCad 9 with its sibling library folder intact. Each hierarchy includes a representative source station. The 821 references include functional blocks and omitted parts. The [population table](l32/electrical/population.csv) records which parts each variant omits.

| Variant | Project | Schematic |
| --- | --- | --- |
| Compact | [Battery_L32](l32/electrical/kicad/Battery_L32.kicad_pro) | [PDF](l32/electrical/Battery_L32.pdf) |
| Expanded bank | [Upgrade_L32](l32/electrical/upgrade/Upgrade_L32.kicad_pro) | [PDF](l32/electrical/Upgrade_L32.pdf) |
| Instrument only | [Instrument_L32](l32/electrical/instrument/Instrument_L32.kicad_pro) | [PDF](l32/electrical/Instrument_L32.pdf) |

For the implemented controller, use the [Power schematic](consolidation/power/Power.kicad_sch) and [pin changes](consolidation/power/Capture.md). In the original system study see M05 for power conversion, M11 for the LM5170-Q1, M12–M14 for protection and cooling, and S18/M18 for clock distribution. The [net audit](l32/electrical/verification/net_audit.md) covers schematic connections. The earlier [L3.1 space study](l31/floorplan/README.md) contains only drawing-layer graphics. All system-level symbols remain excluded from direct board transfer. The routed cards have their own physical schematics.

| Quantity | L3.2 interpretation |
| --- | --- |
| Battery input | 10 A total average ceiling per source. The 9 A scheduling ceiling is further restricted by hardware. The nominal command limits are 8.50 A below the foldback transition and 6.02 A above it. |
| Output branch | 6 A continuous RMS including ripple, 8 A repetitive crest and 240 W mean are simultaneous design limits. At 48 V that limits mean export to 5 A before margin. |
| Dispatch | Provisional boost input budgets of 216 W through 24.4 V loaded upper bound and 208 W above that. No unqualified source receives permission. |
| Clock | The head distributes an isolated 100 kHz reference. Fixed phase slots give 120° spacing with three sources. A missing battery leaves a vacant slot during shutdown. |
| System output | Inverter nameplate and usable AC power differ. With the installed limiter, [24 / 18 / 12 V sources](consolidation/aux/Capacity.md) project about 159 W nominal and 147 W adverse at 88% net source efficiency. Three 24 V sources project 181 W and 168 W. Actual authorization is zero. |

**Input decision** — Keep the 10 A total average per battery. The [L3.3 feasibility study](studies/L33_Feasibility/Decision.md) found that the 15 A alternative needs new current scaling, protection coordination, capacitor and thermal qualification. Neither a higher input rating nor a 235 W operating setting is part of this baseline. The 240 W ceiling remains in force.

## Next work

Start with [#1 · the operating envelope](https://github.com/streydog-agent/modular-ups/issues/1) and the [phased roadmap](ROADMAP.md). The [verification index](TRACEABILITY.md) maps the earlier decisions, review findings and qualification checks to GitHub issues. For work remaining on the boards, follow [#21 · power routing](https://github.com/streydog-agent/modular-ups/issues/21), [#22 · sensing and controls](https://github.com/streydog-agent/modular-ups/issues/22), [#23 · controller and dock interfaces](https://github.com/streydog-agent/modular-ups/issues/23) and [#24 · the component atlas](https://github.com/streydog-agent/modular-ups/issues/24).

## Review and reproduce

The [integrated analysis](l32/checks/README.md) explains the assumptions behind the [thermal study](l32/thermal/README.md), [protection study](l32/protection/README.md), [clock RTL and simulation](l32/clock/README.md) and [dispatch results](l32/dispatch/Dispatch.csv). Check the [qualification register](l32/checks/Qualification.csv) before interpreting any pass. Thermal margins assume installed airflow. Capacitor fault interruption, contact isolation, trip timing and the real inverter response remain open.

Run these read-only checks from the root with Python 3.11 or later. Node.js adds viewer syntax validation.

```sh
python3 -B l32/checks/audit.py
python3 -B l32/clock/check_mapping.py
```

To regenerate the offline studies in a writable copy, use `bash l32/reproduce.sh` with NumPy, SciPy and Icarus Verilog 12. This replaces generated tables. The [reproduction instructions](l32/README.md#reproduction) cover optional KiCad, FreeCAD, Blender and report builds.

## Design history

| Stage | Evidence |
| --- | --- |
| Current L3.2 | [Synchronized module package](l32/README.md) and [qualification work](l32/checks/Qualification.csv) |
| L3.1 | [Engineering package](l31/README.md), [loop stability](l31/stability/README.md), [mixed-source study](l31/multisource/README.md), [actions](l31/review/Actions.csv) and [verification](l31/review/Verification.csv) |
| L3 | [Expandable mechanical concept](chain/README.md), [design review](tdr/README.md) and [36 findings](tdr/decisions/Findings.csv) |
| C3 and Rev D | [Fixed-slot concept](compact/README.md), [original requirements](references/Battery_Module_Design_RevD.md), [initial package](REV_D.md) and [open decisions](verification/issues.csv) |

Earlier models are retained for comparison. L3.2 supersedes their dimensions and calculations where they differ. Trace open decisions explicitly before changing the operating envelope. Supplier links and part candidates are recorded with each study.
