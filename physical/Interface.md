# Distributed kit · physical interfaces

[Whole-kit review](Review/README.md) · [Assembly and travel](Case/README.md) · [PCB fabrication review](Fabrication/README.md) · [Purchasing](Purchasing/README.md) · [Release decisions](../docs/Signoff.csv)

**Engineering HOLD · 0 units and 0 J.** The design target is one three-station kit below 20 L, excluding batteries, with a removable 450 W inverter. The measured capabilities of the batteries, contacts, conversion stages and cooling remain unknown. No purchasing, fabrication, assembly, programming, physical trial or service is authorized.

## Ownership and milestones

The [39 schematic sheets](../electronics/drawings/README.md) derive from `7abdb79`. The [freeze comparison](Fabrication/README.md#electrical-change-boundary) accounts for package corrections and the two owner-directed changes. C3 now uses stock clips with an inline positive fuse. C4 ends at the unmodified factory GFCI. All 2,144 surviving numbered pins retain their original connections. The twelve removed pins belong to J9301, J9302, W90001 and QF90001. No new kit AC conductor, branch box or outlet is present.

| Responsibility | Controlling evidence |
|---|---|
| [System review #116](https://github.com/streydog-agent/modular-ups/issues/116) | [Electrical contracts](../docs/interfaces.csv), native exports and [release holds](../docs/requirements.md). Independent review remains open. |
| [Power #117](https://github.com/streydog-agent/modular-ups/issues/117), [Control #118](https://github.com/streydog-agent/modular-ups/issues/118), [Inverter #119](https://github.com/streydog-agent/modular-ups/issues/119) | Active layouts are [Power](Power/Power.kicad_pcb), [Control](Control/Control.kicad_pcb) and [Inverter](Inverter/Inverter.kicad_pcb) here. Use `electronics/` for the schematics only. Its PCB files are retired replay inputs. |
| [Integration #121](https://github.com/streydog-agent/modular-ups/issues/121) | [Station](Station/Routing.md) owns seam rails, guards, end key, boot, thermal seats and controls. [Harness](Harness/Handoff.md) owns station wiring. [Load](Load/Pack.md) owns the dock, appliance, sliding bed and bond. [Case](Case/Travel.md) owns the travel supports and three lead pairs. |
| [PCB #124](https://github.com/streydog-agent/modular-ups/issues/124), [fabrication #125](https://github.com/streydog-agent/modular-ups/issues/125) | Confirm the [JLCPCB process](Fabrication/README.md#process-and-release-checks), [station](Station/Manufacture.md), [load](Load/Manufacture.md) and [case](Case/Case.pdf) dimensions, bends, tolerances, assembly sequence and terminations. |
| [Package #127](https://github.com/streydog-agent/modular-ups/issues/127) | Independently reconcile design revision, full material count, supplier commitments, maximum loaded spans, electrical limits, safety and test authority. |

Keep Power **JP401, R90188, R90190, R90198, R91701, R97700, R97701 and R97702** open. Keep Control **JP602, R31319, R535, R546, R8619, R91501 and R91601** open. The [Power](../electronics/Power/Netlist.csv) and [Control](../electronics/Control/Netlist.csv) populations distinguish these inhibits from lands and chassis parts.

## Board and enclosure datums

All coordinates are in mm. In [Interface.csv](Interface.csv), u points right and v down in KiCad top view. The origin is the upper-left outline corner at F.Cu. Local w points out of F.Cu. The nominal 1.6 board extends toward negative w. Use the [assembly poses](Case/Exchange/Poses.csv) for imported STEP geometry. The exported solids have different origins.

X increases from the inverter to the key, Y from front to rear and Z upward. Each station uses the same 126 × 204 × 87 allocation. Set A at local X0 and B at X126. Add 0, 126 and 252 to X for S01, S02 and S03. The inverter mates to S01 at X0. Add 42 to Z once in the [original contact register](../electronics/Interconnect/Seats.csv). The [station anchors](Station/Anchors.csv) already include the 42. The cap STEP starts at its B mating plane, X378 in the complete row. Cap anchors already include the first 126.

* **Power and Control.** F.Cu is at Z9.2 and Z52.8. The 160 × 100 Power board spans X18…118, the 160 × 70 Control board X18…88. Both span Y20…180. For their STEP files use X = 18 − STEP.Y, Y = 20 + STEP.X, Z = F.Cu height + STEP.Z − 1.585, then add the station offset. Use the [stack and carrier checks](Station/README.md#card-stack-and-channel) and the full [Power](Power/Assembly.csv) and [Control](Control/Assembly.csv) height envelopes. The general face budgets in Interface.csv have local exceptions.
* **C502.** The 61.4 mm front allowance at u80, v85.5 lies beyond the Control edge. Keep the 25.35 × 9.35 courtyard clear at Z70.60…80.60 for the vent. The lower clamp and upper sensor serve separate purposes. Verify [restraint, insulation and gas clearance](Station/Supports.md#c502-body-and-pressure-vent) on the actual part.
* **Inverter carrier.** Mount inside the dock at Y169…197, Z11…84, F.Cu toward −X. The [carrier STEP](Inverter/README.md) maps to (−z−0.04, 169−y, 84−x). J9191 and J9192 face S01 dielectric blanks at Y172, Z66 and Z78. J9191 alone takes a P2 spur. Keep J9192 and clock C4 separate from P2. Check the [bezel and via mask](Load/README.md#fixed-joint) at both openings. Load current and the frame bond bypass this board.

## Mates, lead routing and service

* **Board links.** [Pairs 01–31](Power/Pairs.csv) run from u35 to u119 at 2.8 pitch, v2.5, on both top faces. Pair 01 is BIAS_OK on J570/J670. Never fit a prior gate-supply loom. Pairs 22–25 carry the two Kelvin pairs, 26 is JOIN_REQ and 31 is TEST_REQ. The split comb supports the vertical leads at X4.30. Use [actual cuts](Harness/Cuts.csv), [strip and bend forms](Harness/Forms.csv) and the [assembly sequence](Harness/Handoff.md#board-sequence) in place of schematic length allowances.
* **Battery.** JBAT2 runs to J7840/1. Each [lead pair](Case/Clamps.md#c3-electrical-interfaces) uses Mueller BU-111-2 (red) and BU-111-0 (black), separate insulated temperature circuits and a guarded plug. The red lead has a Littelfuse 01500603Z holder, 0314020.MXP F101 and sealed 14-to-10 AWG SP101 transition. The 40.264 mm factory lead between clip and holder is unfused. Use [cuts](Case/Cuts.csv) and [holder tails](Case/TailCuts.csv) once per set. Verify source fault protection, temperature and contact resistance.
* **Trunk.** J7842 → F501 → J104.1 → F1101 → J7843 reaches P1 on Power. J7844 joins the P1 tee. Local bias taps P1 through F9673. J554 and J104.2 join permanent P2. Prove common-negative eligibility, continuity and fault current with an open return. [Physical contacts](Station/README.md#contact-joint) and [electrical mates](../electronics/Interconnect/Mates.csv) need matching orientation, blind cavities and full seating. S02 holds the pilot. Only the far-end S03 cap folds S11/S12 onto clock C2/C3.
* **Cooling.** R414 and R415 use the front plate. R503 and R504 sit at the rear near the fan. Keep all nine thermal contacts and verify their [seats](Station/Supports.md). The [cooling model](Station/Cooling.md) cannot bound a stalled fan or blocked vent.
* **Access.** The [battery lead plug](../docs/User-Manual.md#cold-plug-removal) lifts as soon as its guides clear. A continuous 13 mm pull hits screw heads. The [dock](Load/Pack.md#guard-transfer) separates along X with both bridges removed. Both front fuse carriers have a 102 mm withdrawal check behind a hinged captive-screw cover. A closed cover or a dark display cannot establish isolation. [Electrical proof before access](../docs/requirements.md#fuse-service) remains open.

## Packed allocation for the housing review

The [complete assembly](Case/Kit.FCStd) includes the mated row with first A guard and far-end key, separately guarded dock and inverter, six covered clips and their leads, five service tools, restraints, slings, hardware, tray and shell. Use [packed and deployed occurrences](Case/Exchange/Poses.csv) to count shared guards only once. The six deployed dummy posts are gauges. In deployment the bed translates 196 mm. Check the moving DC and remote pair, rocker, rear bond and ventilation against [receiving requirements](Load/Inspection.md). The frame-to-bed bond alone cannot establish site earth. [AC branch protection](../docs/User-Manual.md#before-installation) for both sockets remains an installation obligation.

| [Outside gauge](Case/Outside.csv) | X × Y × Z, mm | Product, L |
|---|---|---:|
| Rigid CAD including the underside doubler | 424 × 355 × 126.6 | 19.055832 |
| All assigned excursions together | 427 × 358 × 129.6 | **19.8114336** |
| Rejected taller case | 427 × 358 × 131 | 20.025446 |

Only 1.23354 mm of additional height remains at the assigned maximum width and depth. Include every projection, wear, environmental excursion and measurement uncertainty once. The 20 L objective is strict. The [readback](Case/Exchange/Readback.csv) establishes model dimensions. Validate the loaded, conditioned case and confirm strain, retention, wear, ventilation and service motion before any hardware claim.
