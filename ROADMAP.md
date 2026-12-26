# Engineering roadmap

[Unassigned offline work](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Aagent-ready%20no%3Aassignee) · [All issues](https://github.com/streydog-agent/modular-ups/issues) · [Milestones](https://github.com/streydog-agent/modular-ups/milestones) · [Evidence index](TRACEABILITY.md) · [Release findings](consolidation/Release.md)

The current [Power and Control C design](consolidation/README.md) uses one KEMET APL90A821LH080 at C502 and two boards per battery. Keep 86 mm modular chaining, fixed phase slots and a removable inverter. The three-source 450 W class kit must stay below 20 L with controller, inverter, cables, clamps, covers, tail and case, excluding batteries. The existing **19.835 L** is nominal. It omits the final shunt and wiring integration.

**240 W per source is a goal.** Use the lowest verified battery, installed-path and optional user limit. Account for auxiliaries once, check post, boost and branch waveforms separately, and reject missing evidence. The old fixed-current studies and the earlier 181 W estimate are historical. No source, pack or AC setting has been released.

## Assign parallel work

Start from the [live queue](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Aagent-ready%20no%3Aassignee). Assign one issue to each agent in its own branch and checkout. The following groups can run concurrently on the same input revision. For a small first group, prioritize **[#1](https://github.com/streydog-agent/modular-ups/issues/1), [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#46](https://github.com/streydog-agent/modular-ups/issues/46), [#47](https://github.com/streydog-agent/modular-ups/issues/47), [#50](https://github.com/streydog-agent/modular-ups/issues/50) and [#55](https://github.com/streydog-agent/modular-ups/issues/55)**. They cover the requirements, shunt interfaces, local overvoltage, capacitor heating, outer-loop damping and available board space.

| Independent offline work | Assignments | Next consumer |
| --- | --- | --- |
| Requirements and safety | [#1](https://github.com/streydog-agent/modular-ups/issues/1) operating matrix · [#3](https://github.com/streydog-agent/modular-ups/issues/3) fixture rules · [#43](https://github.com/streydog-agent/modular-ups/issues/43) clean rebuild | [#2](https://github.com/streydog-agent/modular-ups/issues/2) current envelope and [#19](https://github.com/streydog-agent/modular-ups/issues/19) review |
| Power path | [#44](https://github.com/streydog-agent/modular-ups/issues/44) shunt contract · [#45](https://github.com/streydog-agent/modular-ups/issues/45) magnetics · [#46](https://github.com/streydog-agent/modular-ups/issues/46) local protection · [#47](https://github.com/streydog-agent/modular-ups/issues/47) nonlinear ripple | [#5](https://github.com/streydog-agent/modular-ups/issues/5)–8 circuit owners and [#56](https://github.com/streydog-agent/modular-ups/issues/56) harness |
| System energy and AC | [#9](https://github.com/streydog-agent/modular-ups/issues/9) reachable banks · [#13](https://github.com/streydog-agent/modular-ups/issues/13) inverter interfaces · [#51](https://github.com/streydog-agent/modular-ups/issues/51) fault timing | [#8](https://github.com/streydog-agent/modular-ups/issues/8), [#14](https://github.com/streydog-agent/modular-ups/issues/14) and [#18](https://github.com/streydog-agent/modular-ups/issues/18) |
| Embedded and safety | [#15](https://github.com/streydog-agent/modular-ups/issues/15) clamp acquisition · [#48](https://github.com/streydog-agent/modular-ups/issues/48) pack supervisor · [#49](https://github.com/streydog-agent/modular-ups/issues/49) safety rails · [#57](https://github.com/streydog-agent/modular-ups/issues/57) cold CAN session | [#7](https://github.com/streydog-agent/modular-ups/issues/7), [#14](https://github.com/streydog-agent/modular-ups/issues/14) and [#17](https://github.com/streydog-agent/modular-ups/issues/17) |
| Control models | [#50](https://github.com/streydog-agent/modular-ups/issues/50) outer voltage regulator · [#52](https://github.com/streydog-agent/modular-ups/issues/52) dispatch | [#17](https://github.com/streydog-agent/modular-ups/issues/17) and [#18](https://github.com/streydog-agent/modular-ups/issues/18) |
| Physical interfaces | [#53](https://github.com/streydog-agent/modular-ups/issues/53) clock head · [#54](https://github.com/streydog-agent/modular-ups/issues/54) capacitor mounting · [#55](https://github.com/streydog-agent/modular-ups/issues/55) missing parts and footprint budget | [#10](https://github.com/streydog-agent/modular-ups/issues/10)–12, [#16](https://github.com/streydog-agent/modular-ups/issues/16) and [#56](https://github.com/streydog-agent/modular-ups/issues/56) |

### Assignment brief

> Work only on the linked issue and its named paths in a separate checkout. Read the current release findings and upstream contracts. Record the input commit, units, assumptions, rejected cases and remaining evidence. Include a repeatable check, one adverse case and the exact result against each acceptance criterion. Submit a focused change and identify the downstream issue that will consume it. Keep physical outputs disabled. If a constraint fails, report the limiting case and a corrective proposal.

Use the work directory in the issue. Keep analysis inputs read-only and generate scratch results in that checkout. Design studies may include proposed schematic fragments, mechanical overlays or host-only logic. Leave edits to shared board generators, the C11 interface, merged evidence tables and system assemblies to their designated integration owners. For [#47](https://github.com/streydog-agent/modular-ups/issues/47) and [#54](https://github.com/streydog-agent/modular-ups/issues/54), compare the independently derived parasitic limits and mounting geometry in [#6](https://github.com/streydog-agent/modular-ups/issues/6). Reconcile [#50](https://github.com/streydog-agent/modular-ups/issues/50) and [#51](https://github.com/streydog-agent/modular-ups/issues/51) with real dispatch in [#18](https://github.com/streydog-agent/modular-ups/issues/18).

**Handoff.** Link the PR to the issue, record test commands and report which criteria passed, failed or remain unmeasured. An accepted analysis can document an infeasible case. That case stays excluded until a corrective issue is verified. For a design or approval issue, a missing required artifact still blocks the dependent work. After merge, the coordinator checks the downstream prerequisites and updates the label only when inputs are accepted. A decision to hold cannot clear a release gate.

## Integration order

The diagram shows the major decisions. Each issue lists its detailed dependencies.

```mermaid
flowchart TD
    A["Parallel offline studies"] --> B["Circuit and control integration"]
    A --> R["Active clean rebuild"]
    R --> C["19 · Independent architecture decision"]
    B --> C
    C --> D["20 · Shared library and interfaces"]
    D --> E["21 · Power"]
    D --> F["22 · Control C"]
    D --> G["23 · Head, bank and inverter"]
    E --> H["24 · Combined CAD and verification"]
    F --> H
    G --> H
    H --> I["58 · Separately approved inert fit"]
    I --> J["25 · Prototype lot decision"]
    J --> K["26–30 · Single-station proof and replication review"]
    K --> L["31–32 · Chain and fault tests"]
    L --> M["33 · Compact"]
    L -.-> N["34 · Optional expansion"]
    L --> P["36 · Transport and service"]
    M --> O["35 · Endurance"]
    N -.-> O
    O --> Q["37–38 · Compliance and production"]
    P --> Q
    Q --> S["39 · Release by configuration"]
```

1. **Resolve design inputs.** [#1](https://github.com/streydog-agent/modular-ups/issues/1) feeds [#2](https://github.com/streydog-agent/modular-ups/issues/2). Combine [#44](https://github.com/streydog-agent/modular-ups/issues/44) and [#55](https://github.com/streydog-agent/modular-ups/issues/55) in [#56](https://github.com/streydog-agent/modular-ups/issues/56). Coordinate [#5](https://github.com/streydog-agent/modular-ups/issues/5)–13 with [#14](https://github.com/streydog-agent/modular-ups/issues/14)–18 using the same source, population and test assumptions. The missing hardware measurements become test requirements with explicit stop criteria.
2. **Review architecture at [#19](https://github.com/streydog-agent/modular-ups/issues/19).** Require an independent layout decision. [#20](https://github.com/streydog-agent/modular-ups/issues/20) freezes the shared library, pin contracts and manufacturing rules. Keep the current two-board layout available as evidence.
3. **Integrate in three branches.** [#21](https://github.com/streydog-agent/modular-ups/issues/21) owns Power and the gate-drive layout. [#22](https://github.com/streydog-agent/modular-ups/issues/22) owns Control C, the external shunt schematic and its generators. [#23](https://github.com/streydog-agent/modular-ups/issues/23) owns head, tail, bank and inverter interfaces. Agree any pin or mechanical change across all affected owners before merging. [#24](https://github.com/streydog-agent/modular-ups/issues/24) alone rebuilds the shared geometry, STEP files, packed and deployed models, layer plots and atlas after all three merge.
4. **Review inert evidence and manufacturing separately.** [#58](https://github.com/streydog-agent/modular-ups/issues/58) requires independent inert authorization. Use nonconductive replicas and an approved procedure. [#25](https://github.com/streydog-agent/modular-ups/issues/25) consumes the results and records a separate lot decision. Do not order or manufacture a prototype on the basis of simulation or issue closure.
5. **Validate only within signed limits.** [#26](https://github.com/streydog-agent/modular-ups/issues/26)–29 progress from inspection to fault containment. [#30](https://github.com/streydog-agent/modular-ups/issues/30) reviews replication, followed by separately approved [#31](https://github.com/streydog-agent/modular-ups/issues/31)–32 chain tests. [#33](https://github.com/streydog-agent/modular-ups/issues/33) is the compact path. [#34](https://github.com/streydog-agent/modular-ups/issues/34) requires its own 1,500 W module and bank evidence. [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#37](https://github.com/streydog-agent/modular-ups/issues/37) and [#39](https://github.com/streydog-agent/modular-ups/issues/39) require [#34](https://github.com/streydog-agent/modular-ups/issues/34) only for an expansion claim. Record explicit exclusions for compact-only release. [#40](https://github.com/streydog-agent/modular-ups/issues/40)–42 stay outside the baseline.

**Engineering hold.** Leave JP602, R535, R546, R8405 and R8408 open. Retain cold service, latched shutdown on loss, no automatic restart and no live slot changes. Keep physical work outside offline assignments. Follow the [independent stage decisions](engineering/Signoff.csv) and [fault and fixture criteria](engineering/GATES.md). The [3.28 ms modeled reserve](consolidation/limits/reservoir/README.md) does not relax the 1 ms source-loss demand-stop budget, the 100 µs load-loss injection-stop budget or the faster local 52.5 V protection requirement.

## Issue index

GitHub records direct blocking relationships. Each issue also lists relevant upstream evidence, including indirect prerequisites. The live labels describe which work can be picked up. The tables below capture the sequence at the [Control C and APL90 baseline](https://github.com/streydog-agent/modular-ups/commit/68cbfee39b45a1fd6aa1fb26ae2f91dbf6bf61af).

[agent-ready](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Aagent-ready) · [needs-input](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Aneeds-input) · [review-gate](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Areview-gate) · [hardware-hold](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Ahardware-hold) · [deferred](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Adeferred)

## [01 · Requirements, safety and reproducibility](https://github.com/streydog-agent/modular-ups/milestone/1)

Define the Control C and APL90 variants, installed-path and battery constraints, and staged evidence. Reproduce the active design from a clean checkout. Keep 240 W per source as a goal.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#1 · Reconcile Rev D with the two-board Control C operating and service requirements](https://github.com/streydog-agent/modular-ups/issues/1) | Systems engineering | Independent offline work |
| [#3 · Define independent fixture permissions, energy limits and safety evidence](https://github.com/streydog-agent/modular-ups/issues/3) | Functional safety | Independent offline work |
| [#4 · Reproduce the original engineering package from a clean checkout](https://github.com/streydog-agent/modular-ups/issues/4) | Verification engineering | Closed for earlier design. See [#43](https://github.com/streydog-agent/modular-ups/issues/43). |
| [#43 · Build a clean-checkout regression for Control C and APL90](https://github.com/streydog-agent/modular-ups/issues/43) | Verification engineering | Independent offline work |
| [#2 · Define evidence-based battery, boost and branch operating envelopes](https://github.com/streydog-agent/modular-ups/issues/2) | Power systems | [#1](https://github.com/streydog-agent/modular-ups/issues/1) |

## [02 · Circuit and mechanical design](https://github.com/streydog-agent/modular-ups/milestone/2)

Deliver offline component choices, fault and thermal bounds, mechanical interfaces and test plans for two PCBs per source. Keep the three-source 450 W kit below 20 L. Physical evidence follows separate approvals.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#9 · Recalculate reachable bank, leakage, brake and discharge limits for APL90](https://github.com/streydog-agent/modular-ups/issues/9) | Power electronics | Independent offline work |
| [#13 · Define interchangeable inverter interfaces, independent isolation and readback](https://github.com/streydog-agent/modular-ups/issues/13) | AC integration | Independent offline work |
| [#44 · Select R8400, R501 and R502 and document every force and sense connection](https://github.com/streydog-agent/modular-ups/issues/44) | Power metrology | Independent offline work |
| [#45 · Bound L501 saturation, loss and U501 pickup near the 240 W goal](https://github.com/streydog-agent/modular-ups/issues/45) | Power magnetics | Independent offline work |
| [#46 · Design independent HV_LOCAL overvoltage protection for load rejection](https://github.com/streydog-agent/modular-ups/issues/46) | Power protection | Independent offline work |
| [#47 · Resolve nonlinear D504 conduction and C502 and ceramic ripple heating](https://github.com/streydog-agent/modular-ups/issues/47) | Power integrity | Independent offline work |
| [#53 · Compare installed and front-entry ClockHead terminations](https://github.com/streydog-agent/modular-ups/issues/53) | Connector and clock engineering | Independent offline work |
| [#54 · Define the APL90 lead form, support tolerances and vent clearances](https://github.com/streydog-agent/modular-ups/issues/54) | Mechanical and manufacturing engineering | Independent offline work |
| [#55 · Fit the remaining functional blocks into the two-board source envelope](https://github.com/streydog-agent/modular-ups/issues/55) | Electromechanical integration | Independent offline work |
| [#5 · Design the battery disconnect, precharge and independent input interruption](https://github.com/streydog-agent/modular-ups/issues/5) | Power electronics | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#49](https://github.com/streydog-agent/modular-ups/issues/49) |
| [#6 · Resolve LM5170-Q1, switching, magnetic and APL90 protection margins](https://github.com/streydog-agent/modular-ups/issues/6) | Power electronics | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#45](https://github.com/streydog-agent/modular-ups/issues/45), [#46](https://github.com/streydog-agent/modular-ups/issues/46), [#47](https://github.com/streydog-agent/modular-ups/issues/47), [#54](https://github.com/streydog-agent/modular-ups/issues/54) |
| [#7 · Bound Control C post, boost, pack and branch trips with calibration error](https://github.com/streydog-agent/modular-ups/issues/7) | Analog engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#48](https://github.com/streydog-agent/modular-ups/issues/48) |
| [#8 · Coordinate two-ended DC faults, reverse protection and contact proof](https://github.com/streydog-agent/modular-ups/issues/8) | Protection engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#9](https://github.com/streydog-agent/modular-ups/issues/9), [#44](https://github.com/streydog-agent/modular-ups/issues/44) |
| [#10 · Specify the chain dock, clock seam and coded-tail tolerance stack](https://github.com/streydog-agent/modular-ups/issues/10) | Connector engineering | [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#53](https://github.com/streydog-agent/modular-ups/issues/53) |
| [#11 · Budget clamp, lead and travel-case tolerances for the complete compact kit](https://github.com/streydog-agent/modular-ups/issues/11) | Mechanical engineering | [#54](https://github.com/streydog-agent/modular-ups/issues/54), [#55](https://github.com/streydog-agent/modular-ups/issues/55), [#56](https://github.com/streydog-agent/modular-ups/issues/56) |
| [#12 · Model installed airflow, hot joints and fail-safe thermal protection](https://github.com/streydog-agent/modular-ups/issues/12) | Thermal engineering | [#45](https://github.com/streydog-agent/modular-ups/issues/45), [#47](https://github.com/streydog-agent/modular-ups/issues/47), [#49](https://github.com/streydog-agent/modular-ups/issues/49) |
| [#56 · Fit both external shunts and complete the source loom in a FreeCAD study](https://github.com/streydog-agent/modular-ups/issues/56) | Mechanical and harness engineering | [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#55](https://github.com/streydog-agent/modular-ups/issues/55) |

## [03 · Controls and fault verification](https://github.com/streydog-agent/modular-ups/milestone/3)

Verify pack supervision, cold startup, phase timing, dispatch, stability and shutdown offline. Independent architecture review gates integration. Keep all power outputs inhibited.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#15 · Bind dual clamp acquisition and calibration to an inhibited target model](https://github.com/streydog-agent/modular-ups/issues/15) | Embedded engineering | Independent offline work |
| [#48 · Specify and simulate independent U531 programming and readback](https://github.com/streydog-agent/modular-ups/issues/48) | Safety controls | Independent offline work |
| [#49 · Design the retained safety rails and verify cold-start and brownout behavior](https://github.com/streydog-agent/modular-ups/issues/49) | Power supply design | Independent offline work |
| [#50 · Design the outer bus regulator and quantify multi-converter stability](https://github.com/streydog-agent/modular-ups/issues/50) | Converter controls | Independent offline work |
| [#51 · Model battery removal and load rejection end to end](https://github.com/streydog-agent/modular-ups/issues/51) | Transient protection | Independent offline work |
| [#52 · Replace the fixed-current dispatch study with a Control C simulation](https://github.com/streydog-agent/modular-ups/issues/52) | System power controls | Independent offline work |
| [#57 · Implement a host-only cold enrollment and CAN timing simulator](https://github.com/streydog-agent/modular-ups/issues/57) | Embedded networking | Independent offline work |
| [#14 · Complete the independent shutdown chain and retained safety power design](https://github.com/streydog-agent/modular-ups/issues/14) | Safety electronics | [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#5](https://github.com/streydog-agent/modular-ups/issues/5), [#8](https://github.com/streydog-agent/modular-ups/issues/8), [#10](https://github.com/streydog-agent/modular-ups/issues/10), [#46](https://github.com/streydog-agent/modular-ups/issues/46), [#48](https://github.com/streydog-agent/modular-ups/issues/48), [#49](https://github.com/streydog-agent/modular-ups/issues/49), [#51](https://github.com/streydog-agent/modular-ups/issues/51) |
| [#16 · Verify MachXO2 timing, clock distribution and missing-feedback shutdown](https://github.com/streydog-agent/modular-ups/issues/16) | Digital design | [#53](https://github.com/streydog-agent/modular-ups/issues/53) |
| [#17 · Integrate cold enrollment, current dispatch and fail-closed CAN supervision](https://github.com/streydog-agent/modular-ups/issues/17) | Controls engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#14](https://github.com/streydog-agent/modular-ups/issues/14), [#15](https://github.com/streydog-agent/modular-ups/issues/15), [#16](https://github.com/streydog-agent/modular-ups/issues/16), [#48](https://github.com/streydog-agent/modular-ups/issues/48), [#52](https://github.com/streydog-agent/modular-ups/issues/52), [#57](https://github.com/streydog-agent/modular-ups/issues/57) |
| [#18 · Verify closed-loop stability and removal across mixed-source chains](https://github.com/streydog-agent/modular-ups/issues/18) | Controls and power electronics | [#6](https://github.com/streydog-agent/modular-ups/issues/6), [#7](https://github.com/streydog-agent/modular-ups/issues/7), [#9](https://github.com/streydog-agent/modular-ups/issues/9), [#13](https://github.com/streydog-agent/modular-ups/issues/13), [#16](https://github.com/streydog-agent/modular-ups/issues/16), [#17](https://github.com/streydog-agent/modular-ups/issues/17), [#50](https://github.com/streydog-agent/modular-ups/issues/50), [#51](https://github.com/streydog-agent/modular-ups/issues/51) |
| [#19 · Review the two-board architecture, controls and safety case independently](https://github.com/streydog-agent/modular-ups/issues/19) | Design review chair | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#5](https://github.com/streydog-agent/modular-ups/issues/5), [#6](https://github.com/streydog-agent/modular-ups/issues/6), [#7](https://github.com/streydog-agent/modular-ups/issues/7), [#8](https://github.com/streydog-agent/modular-ups/issues/8), [#9](https://github.com/streydog-agent/modular-ups/issues/9), [#10](https://github.com/streydog-agent/modular-ups/issues/10), [#11](https://github.com/streydog-agent/modular-ups/issues/11), [#12](https://github.com/streydog-agent/modular-ups/issues/12), [#13](https://github.com/streydog-agent/modular-ups/issues/13), [#14](https://github.com/streydog-agent/modular-ups/issues/14), [#15](https://github.com/streydog-agent/modular-ups/issues/15), [#16](https://github.com/streydog-agent/modular-ups/issues/16), [#17](https://github.com/streydog-agent/modular-ups/issues/17), [#18](https://github.com/streydog-agent/modular-ups/issues/18), [#43](https://github.com/streydog-agent/modular-ups/issues/43) + independent review |

## [04 · PCB integration and prototype decision](https://github.com/streydog-agent/modular-ups/milestone/4)

Integrate Power, Control C, head, tail and harnesses in KiCad and FreeCAD. Check manufacturability, tolerance and the separately gated inert evidence before an independent prototype decision.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#20 · Approve the component library, stack and design rules for two-board integration](https://github.com/streydog-agent/modular-ups/issues/20) | PCB engineering | [#19](https://github.com/streydog-agent/modular-ups/issues/19), [#54](https://github.com/streydog-agent/modular-ups/issues/54) |
| [#21 · Integrate the remaining Power board circuitry, high-current paths and exits](https://github.com/streydog-agent/modular-ups/issues/21) | PCB power layout | [#20](https://github.com/streydog-agent/modular-ups/issues/20) |
| [#22 · Complete Control C metrology, safety, MCU and CAN integration](https://github.com/streydog-agent/modular-ups/issues/22) | PCB mixed-signal layout | [#20](https://github.com/streydog-agent/modular-ups/issues/20) |
| [#23 · Integrate the controller, clock head, bank, tail and removable inverter interfaces](https://github.com/streydog-agent/modular-ups/issues/23) | PCB and harness engineering | [#20](https://github.com/streydog-agent/modular-ups/issues/20) |
| [#24 · Integrate all active KiCad boards, wiring and both FreeCAD kit configurations](https://github.com/streydog-agent/modular-ups/issues/24) | Mechanical and PCB integration | [#21](https://github.com/streydog-agent/modular-ups/issues/21), [#22](https://github.com/streydog-agent/modular-ups/issues/22), [#23](https://github.com/streydog-agent/modular-ups/issues/23) |
| [#25 · Decide whether to authorize a serialized prototype lot](https://github.com/streydog-agent/modular-ups/issues/25) | Manufacturing and safety review | [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#58](https://github.com/streydog-agent/modular-ups/issues/58) + independent review |
| [#58 · Record independently approved inert dock, clamp and case evidence](https://github.com/streydog-agent/modular-ups/issues/58) | Mechanical verification | [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#10](https://github.com/streydog-agent/modular-ups/issues/10), [#11](https://github.com/streydog-agent/modular-ups/issues/11), [#24](https://github.com/streydog-agent/modular-ups/issues/24) + signed stage approval |

## [05 · Isolated prototype validation](https://github.com/streydog-agent/modular-ups/milestone/5)

Prove instrumentation, interlocks, power conversion and fault containment on one station. Require a documented decision before replication.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#26 · Inspect the serialized build and verify the isolated instrument population](https://github.com/streydog-agent/modular-ups/issues/26) | Test engineering | [#25](https://github.com/streydog-agent/modular-ups/issues/25) + signed stage approval |
| [#27 · Prove interlocks, independent interruption, precharge and dead-state sensing](https://github.com/streydog-agent/modular-ups/issues/27) | Functional safety | [#26](https://github.com/streydog-agent/modular-ups/issues/26) + signed stage approval |
| [#28 · Measure one source’s usable input, boost, output and ripple envelope](https://github.com/streydog-agent/modular-ups/issues/28) | Power validation | [#27](https://github.com/streydog-agent/modular-ups/issues/27) + signed stage approval |
| [#29 · Verify fault containment, stored-energy isolation and trip latency](https://github.com/streydog-agent/modular-ups/issues/29) | Protection laboratory | [#27](https://github.com/streydog-agent/modular-ups/issues/27), [#28](https://github.com/streydog-agent/modular-ups/issues/28) + signed stage approval |
| [#30 · Review single-station evidence before any replication](https://github.com/streydog-agent/modular-ups/issues/30) | Independent review | [#26](https://github.com/streydog-agent/modular-ups/issues/26), [#27](https://github.com/streydog-agent/modular-ups/issues/27), [#28](https://github.com/streydog-agent/modular-ups/issues/28), [#29](https://github.com/streydog-agent/modular-ups/issues/29) + independent review |

## [06 · Chain and inverter qualification](https://github.com/streydog-agent/modular-ups/milestone/6)

Verify mixed-source timing, loss shutdown, measured thermal limits and compact AC operation. Qualify the separate 1,500 W option only for an included expansion release.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#31 · Validate physical chains, mixed-source sharing, clock and CAN timing](https://github.com/streydog-agent/modular-ups/issues/31) | System integration | [#30](https://github.com/streydog-agent/modular-ups/issues/30) + signed stage approval |
| [#32 · Measure battery loss, clock loss and load rejection at every admitted slot](https://github.com/streydog-agent/modular-ups/issues/32) | Transient validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31) + signed stage approval |
| [#33 · Qualify compact inverter settings against measured source and AC limits](https://github.com/streydog-agent/modular-ups/issues/33) | AC validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + signed stage approval |
| [#34 · Qualify the separately transported 1,500 W module and expansion bank](https://github.com/streydog-agent/modular-ups/issues/34) | AC and bank validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + signed stage approval |
| [#35 · Establish measured thermal, endurance and derating limits by variant](https://github.com/streydog-agent/modular-ups/issues/35) | Thermal validation | [#33](https://github.com/streydog-agent/modular-ups/issues/33) + [#34](https://github.com/streydog-agent/modular-ups/issues/34) for expansion + signed stage approval |

## [07 · Product validation and release](https://github.com/streydog-agent/modular-ups/milestone/7)

Close packaging, service, environmental and compliance evidence. Validate manufacturing tests, independent signoff and the controlled release package.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#36 · Qualify transport, ingress, mating wear and cold service](https://github.com/streydog-agent/modular-ups/issues/36) | Reliability engineering | [#30](https://github.com/streydog-agent/modular-ups/issues/30), [#31](https://github.com/streydog-agent/modular-ups/issues/31), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + signed stage approval |
| [#37 · Complete safety, EMC and market applicability review by configuration](https://github.com/streydog-agent/modular-ups/issues/37) | Compliance engineering | [#32](https://github.com/streydog-agent/modular-ups/issues/32), [#33](https://github.com/streydog-agent/modular-ups/issues/33), [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#36](https://github.com/streydog-agent/modular-ups/issues/36) + [#34](https://github.com/streydog-agent/modular-ups/issues/34) for expansion + signed stage approval |
| [#38 · Validate manufacturing controls, calibration and end-of-line coverage](https://github.com/streydog-agent/modular-ups/issues/38) | Manufacturing engineering | [#30](https://github.com/streydog-agent/modular-ups/issues/30), [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#36](https://github.com/streydog-agent/modular-ups/issues/36) + signed stage approval |
| [#39 · Record the configuration-specific release decision and service package](https://github.com/streydog-agent/modular-ups/issues/39) | Release review chair | [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#36](https://github.com/streydog-agent/modular-ups/issues/36), [#37](https://github.com/streydog-agent/modular-ups/issues/37), [#38](https://github.com/streydog-agent/modular-ups/issues/38) + [#34](https://github.com/streydog-agent/modular-ups/issues/34) for expansion + independent review |

## [08 · Deferred options and derivatives](https://github.com/streydog-agent/modular-ups/milestone/8)

Separate scope decisions only. Retain all existing lockouts. A future feature needs its own requirements, safety review and qualification before implementation.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#40 · Decide separately on auxiliary outlets and field starting](https://github.com/streydog-agent/modular-ups/issues/40) | Future scope review | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#3](https://github.com/streydog-agent/modular-ups/issues/3) + separate scope decision |
| [#41 · Assess future ride-through and battery exchange as separate decisions](https://github.com/streydog-agent/modular-ups/issues/41) | Future safety review | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + separate scope decision |
| [#42 · Assess a separate 3 kW architecture under Rev D §44](https://github.com/streydog-agent/modular-ups/issues/42) | Future architecture review | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#2](https://github.com/streydog-agent/modular-ups/issues/2) + separate scope decision |
