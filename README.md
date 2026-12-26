# Modular UPS

A portable 48 V power system designed to combine batteries of different voltages. Each battery has its own current-controlled boost converter. The sources connect in a chain to a controller and a removable AC inverter. A coded end cap closes the chain.

**The current source uses [Power with a single KEMET APL90](consolidation/power/Power.kicad_pro) and Control C. Power remains inhibited.** [Current limits and evidence](consolidation/limits/README.md) · [KiCad Control project](consolidation/limits/Control/Control.kicad_pro) · [Schematic](consolidation/limits/Control.pdf) · [Shunt wiring](consolidation/limits/Wiring.pdf) · [FreeCAD station](consolidation/limits/fit/Source.FCStd)

[Original L3.2 design review](l32/L32_Review.pdf) · [Design guide](l32/README.md) · [Roadmap](ROADMAP.md) · [Engineering milestones](https://github.com/streydog-agent/modular-ups/milestones) · [Open issues](https://github.com/streydog-agent/modular-ups/issues)

![Original L3.2 deployed compact system with the inverter on the left, controller, three source stations and tail cap](l32/mechanical/review/Row.png)

## Two boards per battery module

[Current design and test results](consolidation/README.md) · [Copper and component locations](consolidation/review/Boards.pdf) · [Schematics](consolidation/review/Schematics.pdf) · [Offline interactive viewer](consolidation/review/Explore.html) · [FreeCAD source module](consolidation/mechanical/Source.FCStd)

![KEMET APL90 on the underside of Power, installed supports and electrical review](consolidation/review/Polymer.png)

**The LM5170-Q1 is U501 on the back of [Power](consolidation/power/)**, centered at (43, 12) mm in KiCad. Open the [annotated layout](consolidation/review/Controller.png), [FreeCAD underside view](consolidation/mechanical/Power.FCStd) or [pin and loop review](consolidation/boost/). Both gate drives stay on Power. A dedicated pair runs to R501 on Control.

Each battery module has **two PCBs**. One **820 µF, 80 V APL90A821LH080** at C502 replaces two 470 µF, 100 V electrolytics. The six ceramic bypass capacitors remain. See the [ripple and stability study](consolidation/limits/reservoir/) and [system bank calculations](consolidation/System.md). Control C adds post, boost and programmable pack trips. All 13 existing harness connections remain. The external post shunt and supervision wiring still need physical integration.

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

For the original L3.2 geometry, download the [standalone viewer](l32/mechanical/review/L32_viewer.html) and open it locally in a WebGL 2 browser. Choose **Configure** to vary the chain from 1 to 16 stations, **Layers** to see packing order, or **Source** to inspect the power stage. The models reserve space for components. Physical fit, tolerance, sealing and cooling still need tests.

<details>
<summary>See the original L3.2 packing order and source module</summary>

| Travel case | Source module |
| --- | --- |
| ![Exploded case showing the three clamp pairs and removable inverter](l32/mechanical/review/Layers.png) | ![Source enclosure showing the fan inlet, docking face and isolated clock contacts](l32/mechanical/review/Source.png) |

</details>

## Electrical design

Open [Power](consolidation/power/Power.kicad_pro), [Control C](consolidation/limits/Control/Control.kicad_pro) and [Tail](consolidation/tail/Tail.kicad_pro) in KiCad 9 with their libraries intact. The [variant table](consolidation/review/Reservoir.csv) gives the current reservoir quantities for compact, expanded and instrument builds.

The following L3.2 projects preserve the historical 821-reference functional hierarchy, including the superseded capacitor pair. Use the [original population table](l32/electrical/population.csv) only to interpret those drawings.

| Archived variant | Project | Schematic |
| --- | --- | --- |
| Compact | [Battery_L32](l32/electrical/kicad/Battery_L32.kicad_pro) | [PDF](l32/electrical/Battery_L32.pdf) |
| Expanded bank | [Upgrade_L32](l32/electrical/upgrade/Upgrade_L32.kicad_pro) | [PDF](l32/electrical/Upgrade_L32.pdf) |
| Instrument only | [Instrument_L32](l32/electrical/instrument/Instrument_L32.kicad_pro) | [PDF](l32/electrical/Instrument_L32.pdf) |

For the implemented controller, use the [Power schematic](consolidation/power/Power.kicad_sch) and [pin changes](consolidation/power/Capture.md). In the original system study see M05 for power conversion, M11 for the LM5170-Q1, M12–M14 for protection and cooling, and S18/M18 for clock distribution. The [net audit](l32/electrical/verification/net_audit.md) covers schematic connections. The earlier [L3.1 space study](l31/floorplan/README.md) contains only drawing-layer graphics. All system-level symbols remain excluded from direct board transfer. The routed cards have their own physical schematics.

| Quantity | Control C design basis |
| --- | --- |
| Battery input | The [host model](engineering/controls/README.md#battery-draw-per-module) uses the lowest applicable battery, board, hot-path and optional user limit. Total draw includes auxiliaries. No fixed 10 A cutoff. |
| Output branch | 240 W is the delivery goal. Compute mean, RMS and crest constraints separately using the installed path, waveform and protection data. |
| Dispatch | [Program each pack](consolidation/limits/pack/README.md) at cold enrollment. Require verified trip bounds and readback. Keep JP602 and the four threshold arms open for review. |
| Clock | The head distributes an isolated 100 kHz reference. Fixed phase slots give 120° spacing with three sources. A missing battery leaves a vacant slot during shutdown. |
| System output | The [previous Control B estimate](consolidation/aux/Capacity.md) of 181 W nominal for three 24 V batteries cannot be carried over to C. Usable AC capacity remains unverified. |

**Rating decision.** The [earlier feasibility study](studies/L33_Feasibility/Decision.md) documents a 10 A versus 15 A trade. Current limits now require evidence from the installed power path. [Control C](consolidation/limits/) remains inhibited until those measurements are available.

## Next work

The [compact build package](BUILD_PACKAGE.md) tracks the complete controller, both housings, supplier files, order sheets, programming, assembly and test records. Review the [deliverables checklist](verification/kit-deliverables.csv) before using any export. [#74](https://github.com/streydog-agent/modular-ups/issues/74) collects the candidate files. [#77](https://github.com/streydog-agent/modular-ups/issues/77) reconciles them with a tested kit. The current designs remain on hold.

Start with the [unassigned offline issues](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Aagent-ready%20no%3Aassignee) and [assignment guide](ROADMAP.md#assign-parallel-work). The [roadmap](ROADMAP.md) identifies the inputs, board owners and independent review stages. The [evidence index](TRACEABILITY.md) connects release findings to design work and later physical verification. The current [release hold](consolidation/Release.md) applies to every variant.

## Review and reproduce

Follow the [current reproduction instructions](consolidation/README.md#reproduction) for the routed boards and FreeCAD assemblies. The earlier [integrated analysis](l32/checks/README.md) explains the assumptions behind the [thermal study](l32/thermal/README.md), [protection study](l32/protection/README.md), [clock RTL and simulation](l32/clock/README.md) and [dispatch results](l32/dispatch/Dispatch.csv). Check the [qualification register](l32/checks/Qualification.csv) before interpreting any pass. Thermal margins assume installed airflow. Capacitor fault interruption, contact isolation, trip timing and the real inverter response remain open.

Run these read-only checks from the root with Python 3.11 or later. Node.js adds viewer syntax validation.

```sh
python3 -B l32/checks/audit.py
python3 -B l32/clock/check_mapping.py
```

To regenerate the offline studies in a writable copy, use `bash l32/reproduce.sh` with NumPy, SciPy and Icarus Verilog 12. This replaces generated tables. The [reproduction instructions](l32/README.md#reproduction) cover optional KiCad, FreeCAD, Blender and report builds.

## Design history

| Stage | Evidence |
| --- | --- |
| Power APL90 and Control C | [Design](consolidation/README.md) and [release review](consolidation/Release.md) |
| Original L3.2 | [Synchronized module package](l32/README.md) and [qualification work](l32/checks/Qualification.csv) |
| L3.1 | [Engineering package](l31/README.md), [loop stability](l31/stability/README.md), [mixed-source study](l31/multisource/README.md), [actions](l31/review/Actions.csv) and [verification](l31/review/Verification.csv) |
| L3 | [Expandable mechanical concept](chain/README.md), [design review](tdr/README.md) and [36 findings](tdr/decisions/Findings.csv) |
| C3 and Rev D | [Fixed-slot concept](compact/README.md), [original requirements](references/Battery_Module_Design_RevD.md), [initial package](REV_D.md) and [open decisions](verification/issues.csv) |

Earlier models are retained for comparison. Use the consolidated designs for the current hardware. Trace open decisions explicitly before changing the operating envelope. Supplier links and part candidates are recorded with each study.
