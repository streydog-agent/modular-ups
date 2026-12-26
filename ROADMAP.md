# Engineering roadmap

[Complete kit package](BUILD_PACKAGE.md) · [Deliverables checklist](verification/kit-deliverables.csv) · [kit-package](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Akit-package)

[Unassigned offline work](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Aagent-ready%20no%3Aassignee) · [All issues](https://github.com/streydog-agent/modular-ups/issues) · [Milestones](https://github.com/streydog-agent/modular-ups/milestones) · [Evidence index](TRACEABILITY.md) · [Release findings](consolidation/Release.md)

## PK01 review status

Use [the compact kit review](README.md) and [builder's package](BUILD_PACKAGE.md) for the integrated planning population. The original dependency map and issue titles below preserve the Control C reference. A routed file or offline report does not complete a physical milestone.

1. **Resolve the design review.** [Requirements](studies/requirements/), [fixture boundaries](studies/stage-permissions/) and [the 18 findings](reviews/architecture/Concerns.csv) govern #19. R1 has a split reservoir path, missing input bulk and unresolved shunt accuracy. [R2](studies/power-remedy/) fails the aged crest calculation and input clearance. The [L01 transfer review](studies/library-transfer/README.md) adds two manufacturing stops. The Power return via crosses the J7822 mask opening and a Supervisor refill changes two inner layers.
2. **Reconcile complete installation.** The three 86 mm stations use Power and Control R1. The [K01 poses](compact-kit/) include ten routed board copies. The 19.835 L nominal case reaches 20.069 L before completion. [I1](consolidation/interfaces/), [W01](studies/source-wiring/) and the [FM01 comparison](studies/fit-remedy/) still leave protected functions, wiring, retained power and physical barriers unresolved. [#58 fixture plans](studies/inert-evidence/) have no physical results.
3. **Audit one candidate.** [PK01](manufacturing/package/) ties P01, PCBA-01, K01, C01, firmware and BT01 to a single snapshot. Review [#43 comparison exceptions](studies/active-checks/) and all [hold records](engineering/Signoff.csv). The [#25 desk review](reviews/prototype/README.md) supplies corrections and blank records. A signed lot decision is still missing. #30 separately controls replication.

**240 W per source is a goal.** Use the lowest verified battery, installed-path and optional user limit. Account for auxiliaries once, check post, boost and branch waveforms separately, and reject missing evidence. The old fixed-current studies and the earlier 181 W estimate are historical. No source, pack or AC setting has been released.

## Build objective

Prepare one revision that a second builder can use to price, order, assemble and test the complete compact kit. [#74](https://github.com/streydog-agent/modular-ups/issues/74) owns the candidate download for independent prototype review. [#77](https://github.com/streydog-agent/modular-ups/issues/77) reconciles it with the actual compact build. [#39](https://github.com/streydog-agent/modular-ups/issues/39) controls final release. The [build package specification](BUILD_PACKAGE.md) lists what must be in the archive and how it is checked.

## Assign parallel work

Check the [live queue](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20is%3Aopen%20label%3Aagent-ready%20no%3Aassignee) and [current evidence](TRACEABILITY.md) for remaining work. The original parallel groups below show dependencies. Keep separate writers for alternative designs and do not overwrite frozen evidence.

| Independent offline work | Assignments | Next consumer |
| --- | --- | --- |
| Requirements and safety | [#1](https://github.com/streydog-agent/modular-ups/issues/1) operating matrix · [#3](https://github.com/streydog-agent/modular-ups/issues/3) fixture rules · [#43](https://github.com/streydog-agent/modular-ups/issues/43) clean rebuild | [#2](https://github.com/streydog-agent/modular-ups/issues/2) current envelope and [#19](https://github.com/streydog-agent/modular-ups/issues/19) review |
| Power path | [#44](https://github.com/streydog-agent/modular-ups/issues/44) shunt contract · [#45](https://github.com/streydog-agent/modular-ups/issues/45) magnetics · [#46](https://github.com/streydog-agent/modular-ups/issues/46) local protection · [#47](https://github.com/streydog-agent/modular-ups/issues/47) nonlinear ripple | [#5](https://github.com/streydog-agent/modular-ups/issues/5)–8 circuit owners and [#56](https://github.com/streydog-agent/modular-ups/issues/56) harness |
| System energy and AC | [#9](https://github.com/streydog-agent/modular-ups/issues/9) reachable banks · [#13](https://github.com/streydog-agent/modular-ups/issues/13) inverter interfaces · [#51](https://github.com/streydog-agent/modular-ups/issues/51) fault timing | [#8](https://github.com/streydog-agent/modular-ups/issues/8), [#14](https://github.com/streydog-agent/modular-ups/issues/14) and [#18](https://github.com/streydog-agent/modular-ups/issues/18) |
| Embedded and safety | [#15](https://github.com/streydog-agent/modular-ups/issues/15) clamp acquisition · [#48](https://github.com/streydog-agent/modular-ups/issues/48) pack supervisor · [#49](https://github.com/streydog-agent/modular-ups/issues/49) safety rails · [#57](https://github.com/streydog-agent/modular-ups/issues/57) cold CAN session | [#7](https://github.com/streydog-agent/modular-ups/issues/7), [#14](https://github.com/streydog-agent/modular-ups/issues/14) and [#17](https://github.com/streydog-agent/modular-ups/issues/17) |
| Control models | [#50](https://github.com/streydog-agent/modular-ups/issues/50) outer voltage regulator · [#52](https://github.com/streydog-agent/modular-ups/issues/52) dispatch | [#17](https://github.com/streydog-agent/modular-ups/issues/17) and [#18](https://github.com/streydog-agent/modular-ups/issues/18) |
| Physical interfaces | [#53](https://github.com/streydog-agent/modular-ups/issues/53) clock head · [#54](https://github.com/streydog-agent/modular-ups/issues/54) capacitor mounting · [#55](https://github.com/streydog-agent/modular-ups/issues/55) missing parts and footprint budget | [#10](https://github.com/streydog-agent/modular-ups/issues/10)–12, [#16](https://github.com/streydog-agent/modular-ups/issues/16) and [#56](https://github.com/streydog-agent/modular-ups/issues/56) |
| Central controller and housings | [#59](https://github.com/streydog-agent/modular-ups/issues/59) architecture and components · [#64](https://github.com/streydog-agent/modular-ups/issues/64) common dock geometry · [#65](https://github.com/streydog-agent/modular-ups/issues/65) materials and process | [#60](https://github.com/streydog-agent/modular-ups/issues/60) controller schematic, [#62](https://github.com/streydog-agent/modular-ups/issues/62) source enclosure and [#63](https://github.com/streydog-agent/modular-ups/issues/63) head enclosure |

### Assignment brief

> Work only on the linked issue and its named paths in a separate checkout. Read the current release findings and upstream contracts. Record the input commit, units, assumptions, rejected cases and remaining evidence. Include a repeatable check, one adverse case and the exact result against each acceptance criterion. Submit a focused change and identify the downstream issue that will consume it. Keep physical outputs disabled. If a constraint fails, report the limiting case and a corrective proposal.

Use the work directory in the issue. Keep analysis inputs read-only and generate scratch results in that checkout. Design studies may include proposed schematic fragments, mechanical overlays or host-only logic. Leave edits to shared board generators, the C11 interface, merged evidence tables and system assemblies to their designated integration owners. For [#47](https://github.com/streydog-agent/modular-ups/issues/47) and [#54](https://github.com/streydog-agent/modular-ups/issues/54), compare the independently derived parasitic limits and mounting geometry in [#6](https://github.com/streydog-agent/modular-ups/issues/6). Reconcile [#50](https://github.com/streydog-agent/modular-ups/issues/50) and [#51](https://github.com/streydog-agent/modular-ups/issues/51) with real dispatch in [#18](https://github.com/streydog-agent/modular-ups/issues/18).

**Handoff.** Link the PR to the issue, record test commands and report which criteria passed, failed or remain unmeasured. An accepted analysis can document an infeasible case. That case stays excluded until a corrective issue is verified. For a design or approval issue, a missing required artifact still blocks the dependent work. After merge, the coordinator checks the downstream prerequisites and updates the label only when inputs are accepted. A decision to hold cannot clear a release gate.

## Integration order

The diagram shows the major decisions. Each issue lists its detailed dependencies.

```mermaid
flowchart TD
    A["Parallel offline work"] --> B["59 · Controller architecture"]
    A --> C["64–65 · Shared dock and materials"]
    B --> SCH["60 · Controller schematic"]
    B --> D["62–63 · Source and head housings"]
    C --> D
    A --> E["Power, firmware models and safety"]
    D --> F["19 · Architecture review"]
    E --> SCH
    SCH --> F
    E --> F
    F --> G["20 · Library and interface freeze"]
    G --> H["21–22 · Power and Control C"]
    G --> I["61 · Central controller PCB"]
    I --> J["23 · Head, bank, tail and inverter"]
    J --> K["24 · Integrated CAD"]
    H --> K
    K --> L["66–68, 75–76 · Mechanical and custom parts"]
    K --> M["69–70 · PCB and cable files"]
    L --> N["71 · Costed order sheets"]
    M --> N
    L --> R["58 · Approved inert checks"]
    H --> O["72 · Device and calibration files"]
    J --> O
    N --> P["73 · Assembly and test manual"]
    O --> P
    P --> Q["74 · Complete candidate archive"]
    Q --> S["25 · Prototype lot decision"]
    R --> S
    S --> T["26–30 · One source and replication decision"]
    T --> U["31–32 · Authorized chain and loss tests"]
    U --> V["33 · Compact inverter"]
    U -.-> W["34 · Separate expansion option"]
    V --> X["35 · Endurance"]
    W -.-> X
    X --> Y["77 · Corrected as-built package"]
    U --> Z["36 · Transport and service"]
    Z --> AA["37 · Compliance"]
    X --> AA
    Y --> PILOT["38 · Pilot"]
    Z --> PILOT
    AA --> AB["39 · Release by configuration"]
    PILOT --> AB
```

1. **Design in parallel.** [#59](https://github.com/streydog-agent/modular-ups/issues/59), [#64](https://github.com/streydog-agent/modular-ups/issues/64) and [#65](https://github.com/streydog-agent/modular-ups/issues/65) can start now. Use common coordinates and pin names for the [#60](https://github.com/streydog-agent/modular-ups/issues/60) controller schematic and [#62](https://github.com/streydog-agent/modular-ups/issues/62) and [#63](https://github.com/streydog-agent/modular-ups/issues/63) housings. Reconcile [#44](https://github.com/streydog-agent/modular-ups/issues/44) and [#55](https://github.com/streydog-agent/modular-ups/issues/55) in [#56](https://github.com/streydog-agent/modular-ups/issues/56). Feed the same [#5](https://github.com/streydog-agent/modular-ups/issues/5)–18 assumptions and component choices into [#19](https://github.com/streydog-agent/modular-ups/issues/19). Preserve the physical data still needed at each test stage.
2. **Assign one writer per assembly.** After the [#19](https://github.com/streydog-agent/modular-ups/issues/19) decision and [#20](https://github.com/streydog-agent/modular-ups/issues/20) library freeze, [#21](https://github.com/streydog-agent/modular-ups/issues/21) owns Power, [#22](https://github.com/streydog-agent/modular-ups/issues/22) owns Control C and [#61](https://github.com/streydog-agent/modular-ups/issues/61) takes over the native controller project from [#60](https://github.com/streydog-agent/modular-ups/issues/60). [#23](https://github.com/streydog-agent/modular-ups/issues/23) integrates system interfaces around that project. The housing owners maintain their own source files. [#24](https://github.com/streydog-agent/modular-ups/issues/24) alone regenerates shared CAD, STEP, both kit poses and the atlas.
3. **Prepare the full candidate.** [#66](https://github.com/streydog-agent/modular-ups/issues/66)–68 and [#75](https://github.com/streydog-agent/modular-ups/issues/75)–76 cover mechanical prints, counted hardware, the travel kit and custom components. [#69](https://github.com/streydog-agent/modular-ups/issues/69) and [#70](https://github.com/streydog-agent/modular-ups/issues/70) supply PCB and harness data. [#71](https://github.com/streydog-agent/modular-ups/issues/71) reconciles the order. Combine [#72](https://github.com/streydog-agent/modular-ups/issues/72) device records with [#73](https://github.com/streydog-agent/modular-ups/issues/73) assembly and test instructions. [#74](https://github.com/streydog-agent/modular-ups/issues/74) checks the entire download with an independent dry run.
4. **Gate physical work.** [#58](https://github.com/streydog-agent/modular-ups/issues/58) requires separate inert approval. [#25](https://github.com/streydog-agent/modular-ups/issues/25) reviews its evidence and the exact [#74](https://github.com/streydog-agent/modular-ups/issues/74) candidate for a limited lot. The complete kit BOM does not authorize procurement. [#26](https://github.com/streydog-agent/modular-ups/issues/26)–29 establish single-station evidence before [#30](https://github.com/streydog-agent/modular-ups/issues/30) considers replication.
5. **Verify the compact kit.** Record the independent build during [#31](https://github.com/streydog-agent/modular-ups/issues/31) and retain raw evidence from [#32](https://github.com/streydog-agent/modular-ups/issues/32), [#33](https://github.com/streydog-agent/modular-ups/issues/33) and [#35](https://github.com/streydog-agent/modular-ups/issues/35). [#77](https://github.com/streydog-agent/modular-ups/issues/77) corrects the package against those results. [#36](https://github.com/streydog-agent/modular-ups/issues/36)–39 cover transport, compliance, pilot and release. Require [#34](https://github.com/streydog-agent/modular-ups/issues/34) only for an expansion claim. [#40](https://github.com/streydog-agent/modular-ups/issues/40)–42 remain outside the baseline.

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

Capture the central controller schematic and both editable enclosures. Reconcile shared docking, materials, two source PCBs, protection, thermal and control interfaces at 86 mm pitch. Model the complete compact kit below 20 L.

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
| [#59 · Define the central controller architecture and select orderable components](https://github.com/streydog-agent/modular-ups/issues/59) | System electronics | Independent offline work |
| [#64 · Design the common mechanical dock, retention and sealing interface](https://github.com/streydog-agent/modular-ups/issues/64) | Mechanical interfaces | Independent offline work |
| [#65 · Select housing materials, finishes and manufacturing processes](https://github.com/streydog-agent/modular-ups/issues/65) | Materials and manufacturing | Independent offline work |
| [#5 · Design the battery disconnect, precharge and independent input interruption](https://github.com/streydog-agent/modular-ups/issues/5) | Power electronics | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#49](https://github.com/streydog-agent/modular-ups/issues/49) |
| [#6 · Resolve LM5170-Q1, switching, magnetic and APL90 protection margins](https://github.com/streydog-agent/modular-ups/issues/6) | Power electronics | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#45](https://github.com/streydog-agent/modular-ups/issues/45), [#46](https://github.com/streydog-agent/modular-ups/issues/46), [#47](https://github.com/streydog-agent/modular-ups/issues/47), [#54](https://github.com/streydog-agent/modular-ups/issues/54) |
| [#7 · Bound Control C post, boost, pack and branch trips with calibration error](https://github.com/streydog-agent/modular-ups/issues/7) | Analog engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#48](https://github.com/streydog-agent/modular-ups/issues/48) |
| [#8 · Coordinate two-ended DC faults, reverse protection and contact proof](https://github.com/streydog-agent/modular-ups/issues/8) | Protection engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#9](https://github.com/streydog-agent/modular-ups/issues/9), [#44](https://github.com/streydog-agent/modular-ups/issues/44) |
| [#10 · Specify the chain dock, clock seam and coded-tail tolerance stack](https://github.com/streydog-agent/modular-ups/issues/10) | Connector engineering | [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#53](https://github.com/streydog-agent/modular-ups/issues/53), [#64](https://github.com/streydog-agent/modular-ups/issues/64) |
| [#11 · Budget clamp, lead and travel-case tolerances for the complete compact kit](https://github.com/streydog-agent/modular-ups/issues/11) | Mechanical engineering | [#54](https://github.com/streydog-agent/modular-ups/issues/54), [#55](https://github.com/streydog-agent/modular-ups/issues/55), [#56](https://github.com/streydog-agent/modular-ups/issues/56), [#62](https://github.com/streydog-agent/modular-ups/issues/62), [#63](https://github.com/streydog-agent/modular-ups/issues/63) |
| [#12 · Model installed airflow, hot joints and fail-safe thermal protection](https://github.com/streydog-agent/modular-ups/issues/12) | Thermal engineering | [#45](https://github.com/streydog-agent/modular-ups/issues/45), [#47](https://github.com/streydog-agent/modular-ups/issues/47), [#49](https://github.com/streydog-agent/modular-ups/issues/49) |
| [#56 · Fit both external shunts and complete the source loom in a FreeCAD study](https://github.com/streydog-agent/modular-ups/issues/56) | Mechanical and harness engineering | [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#55](https://github.com/streydog-agent/modular-ups/issues/55) |
| [#60 · Capture the complete central controller in a native KiCad schematic](https://github.com/streydog-agent/modular-ups/issues/60) | Controller electronics | [#59](https://github.com/streydog-agent/modular-ups/issues/59), [#9](https://github.com/streydog-agent/modular-ups/issues/9), [#13](https://github.com/streydog-agent/modular-ups/issues/13), [#14](https://github.com/streydog-agent/modular-ups/issues/14), [#16](https://github.com/streydog-agent/modular-ups/issues/16), [#17](https://github.com/streydog-agent/modular-ups/issues/17), [#53](https://github.com/streydog-agent/modular-ups/issues/53) |
| [#62 · Model a manufacturable battery power module housing in parametric FreeCAD](https://github.com/streydog-agent/modular-ups/issues/62) | Mechanical design | [#10](https://github.com/streydog-agent/modular-ups/issues/10), [#12](https://github.com/streydog-agent/modular-ups/issues/12), [#54](https://github.com/streydog-agent/modular-ups/issues/54), [#55](https://github.com/streydog-agent/modular-ups/issues/55), [#56](https://github.com/streydog-agent/modular-ups/issues/56), [#64](https://github.com/streydog-agent/modular-ups/issues/64), [#65](https://github.com/streydog-agent/modular-ups/issues/65) |
| [#63 · Model the central controller housing and removable inverter dock in FreeCAD](https://github.com/streydog-agent/modular-ups/issues/63) | Mechanical design | [#9](https://github.com/streydog-agent/modular-ups/issues/9), [#10](https://github.com/streydog-agent/modular-ups/issues/10), [#12](https://github.com/streydog-agent/modular-ups/issues/12), [#13](https://github.com/streydog-agent/modular-ups/issues/13), [#53](https://github.com/streydog-agent/modular-ups/issues/53), [#59](https://github.com/streydog-agent/modular-ups/issues/59), [#64](https://github.com/streydog-agent/modular-ups/issues/64), [#65](https://github.com/streydog-agent/modular-ups/issues/65) |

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
| [#19 · Review the two-board architecture, controls and safety case independently](https://github.com/streydog-agent/modular-ups/issues/19) | Design review chair | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#2](https://github.com/streydog-agent/modular-ups/issues/2), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#5](https://github.com/streydog-agent/modular-ups/issues/5), [#6](https://github.com/streydog-agent/modular-ups/issues/6), [#7](https://github.com/streydog-agent/modular-ups/issues/7), [#8](https://github.com/streydog-agent/modular-ups/issues/8), [#9](https://github.com/streydog-agent/modular-ups/issues/9), [#10](https://github.com/streydog-agent/modular-ups/issues/10), [#11](https://github.com/streydog-agent/modular-ups/issues/11), [#12](https://github.com/streydog-agent/modular-ups/issues/12), [#13](https://github.com/streydog-agent/modular-ups/issues/13), [#14](https://github.com/streydog-agent/modular-ups/issues/14), [#15](https://github.com/streydog-agent/modular-ups/issues/15), [#16](https://github.com/streydog-agent/modular-ups/issues/16), [#17](https://github.com/streydog-agent/modular-ups/issues/17), [#18](https://github.com/streydog-agent/modular-ups/issues/18), [#43](https://github.com/streydog-agent/modular-ups/issues/43), [#59](https://github.com/streydog-agent/modular-ups/issues/59), [#60](https://github.com/streydog-agent/modular-ups/issues/60), [#62](https://github.com/streydog-agent/modular-ups/issues/62), [#63](https://github.com/streydog-agent/modular-ups/issues/63), [#64](https://github.com/streydog-agent/modular-ups/issues/64), [#65](https://github.com/streydog-agent/modular-ups/issues/65) + independent review |

## [04 · PCB integration, build package and prototype decision](https://github.com/streydog-agent/modular-ups/milestone/4)

Route Power, Control C and the central controller. Integrate both housings, cabling, cap, case and inverter. Deliver one checked purchasing, manufacturing, firmware, assembly and test package for independent lot review. No build permission is implied.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#20 · Approve the component library, stack and design rules for two-board integration](https://github.com/streydog-agent/modular-ups/issues/20) | PCB engineering | [#19](https://github.com/streydog-agent/modular-ups/issues/19), [#54](https://github.com/streydog-agent/modular-ups/issues/54) |
| [#21 · Integrate the remaining Power board circuitry, high-current paths and exits](https://github.com/streydog-agent/modular-ups/issues/21) | PCB power layout | [#20](https://github.com/streydog-agent/modular-ups/issues/20) |
| [#22 · Complete Control C metrology, safety, MCU and CAN integration](https://github.com/streydog-agent/modular-ups/issues/22) | PCB mixed-signal layout | [#20](https://github.com/streydog-agent/modular-ups/issues/20) |
| [#23 · Integrate the routed controller, bank, clock, tail and inverter interfaces](https://github.com/streydog-agent/modular-ups/issues/23) | PCB and harness engineering | [#20](https://github.com/streydog-agent/modular-ups/issues/20), [#61](https://github.com/streydog-agent/modular-ups/issues/61) |
| [#24 · Integrate all active KiCad boards, wiring and both FreeCAD kit configurations](https://github.com/streydog-agent/modular-ups/issues/24) | Mechanical and PCB integration | [#21](https://github.com/streydog-agent/modular-ups/issues/21), [#22](https://github.com/streydog-agent/modular-ups/issues/22), [#23](https://github.com/streydog-agent/modular-ups/issues/23), [#61](https://github.com/streydog-agent/modular-ups/issues/61), [#62](https://github.com/streydog-agent/modular-ups/issues/62), [#63](https://github.com/streydog-agent/modular-ups/issues/63), [#64](https://github.com/streydog-agent/modular-ups/issues/64) |
| [#25 · Decide whether to authorize a serialized prototype lot](https://github.com/streydog-agent/modular-ups/issues/25) | Manufacturing and safety review | [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#58](https://github.com/streydog-agent/modular-ups/issues/58), [#74](https://github.com/streydog-agent/modular-ups/issues/74) + independent review |
| [#58 · Record independently approved inert dock, clamp and case evidence](https://github.com/streydog-agent/modular-ups/issues/58) | Mechanical verification | [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#10](https://github.com/streydog-agent/modular-ups/issues/10), [#11](https://github.com/streydog-agent/modular-ups/issues/11), [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#66](https://github.com/streydog-agent/modular-ups/issues/66), [#67](https://github.com/streydog-agent/modular-ups/issues/67), [#68](https://github.com/streydog-agent/modular-ups/issues/68), [#75](https://github.com/streydog-agent/modular-ups/issues/75) + signed stage approval |
| [#61 · Place and route the central controller PCB in KiCad](https://github.com/streydog-agent/modular-ups/issues/61) | Controller PCB layout | [#20](https://github.com/streydog-agent/modular-ups/issues/20), [#60](https://github.com/streydog-agent/modular-ups/issues/60), [#63](https://github.com/streydog-agent/modular-ups/issues/63) |
| [#66 · Issue battery housing fabrication drawings and assembly instructions for review](https://github.com/streydog-agent/modular-ups/issues/66) | Source manufacturing | [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#62](https://github.com/streydog-agent/modular-ups/issues/62), [#65](https://github.com/streydog-agent/modular-ups/issues/65) |
| [#67 · Issue central housing fabrication drawings and assembly instructions for review](https://github.com/streydog-agent/modular-ups/issues/67) | Controller manufacturing | [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#63](https://github.com/streydog-agent/modular-ups/issues/63), [#65](https://github.com/streydog-agent/modular-ups/issues/65) |
| [#68 · Reconcile the mechanical BOM, fasteners, seals and tolerance stacks for the kit](https://github.com/streydog-agent/modular-ups/issues/68) | Mechanical integration | [#66](https://github.com/streydog-agent/modular-ups/issues/66), [#67](https://github.com/streydog-agent/modular-ups/issues/67), [#75](https://github.com/streydog-agent/modular-ups/issues/75), [#76](https://github.com/streydog-agent/modular-ups/issues/76) |
| [#69 · Generate and independently check PCB fabrication and assembly files](https://github.com/streydog-agent/modular-ups/issues/69) | Electronics manufacturing | [#24](https://github.com/streydog-agent/modular-ups/issues/24) |
| [#70 · Release drawings and build records for all cable, clamp, busbar and loom assemblies](https://github.com/streydog-agent/modular-ups/issues/70) | Harness engineering | [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#44](https://github.com/streydog-agent/modular-ups/issues/44), [#56](https://github.com/streydog-agent/modular-ups/issues/56) |
| [#71 · Produce a costed, orderable BOM and supplier packs for one complete compact kit](https://github.com/streydog-agent/modular-ups/issues/71) | Procurement engineering | [#68](https://github.com/streydog-agent/modular-ups/issues/68), [#69](https://github.com/streydog-agent/modular-ups/issues/69), [#70](https://github.com/streydog-agent/modular-ups/issues/70) |
| [#72 · Deliver reproducible controller, source and phase firmware with programming and calibration records](https://github.com/streydog-agent/modular-ups/issues/72) | Embedded integration | [#17](https://github.com/streydog-agent/modular-ups/issues/17), [#22](https://github.com/streydog-agent/modular-ups/issues/22), [#23](https://github.com/streydog-agent/modular-ups/issues/23), [#61](https://github.com/streydog-agent/modular-ups/issues/61) |
| [#73 · Write a complete illustrated assembly, commissioning and acceptance manual](https://github.com/streydog-agent/modular-ups/issues/73) | System assembly and test | [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#71](https://github.com/streydog-agent/modular-ups/issues/71), [#72](https://github.com/streydog-agent/modular-ups/issues/72) |
| [#74 · Assemble and audit one versioned order, build and test package for the compact kit](https://github.com/streydog-agent/modular-ups/issues/74) | Release engineering | [#43](https://github.com/streydog-agent/modular-ups/issues/43), [#68](https://github.com/streydog-agent/modular-ups/issues/68), [#69](https://github.com/streydog-agent/modular-ups/issues/69), [#70](https://github.com/streydog-agent/modular-ups/issues/70), [#71](https://github.com/streydog-agent/modular-ups/issues/71), [#72](https://github.com/streydog-agent/modular-ups/issues/72), [#73](https://github.com/streydog-agent/modular-ups/issues/73), [#75](https://github.com/streydog-agent/modular-ups/issues/75), [#76](https://github.com/streydog-agent/modular-ups/issues/76) |
| [#75 · Complete the transport case, coded tail, protective covers and inverter dock fabrication set](https://github.com/streydog-agent/modular-ups/issues/75) | Mechanical manufacturing | [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#64](https://github.com/streydog-agent/modular-ups/issues/64), [#65](https://github.com/streydog-agent/modular-ups/issues/65) |
| [#76 · Specify custom magnetics, cooling assemblies and other parts that have no catalog substitute](https://github.com/streydog-agent/modular-ups/issues/76) | Component engineering | [#24](https://github.com/streydog-agent/modular-ups/issues/24), [#45](https://github.com/streydog-agent/modular-ups/issues/45), [#12](https://github.com/streydog-agent/modular-ups/issues/12) |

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

Qualify heterogeneous chains, removal, thermal limits and AC settings. Verify the complete compact kit against the build package. Require separate evidence for the 1,500 W expansion option.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#31 · Validate physical chains, mixed-source sharing, clock and CAN timing](https://github.com/streydog-agent/modular-ups/issues/31) | System integration | [#30](https://github.com/streydog-agent/modular-ups/issues/30) + signed stage approval |
| [#32 · Measure battery loss, clock loss and load rejection at every admitted slot](https://github.com/streydog-agent/modular-ups/issues/32) | Transient validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31) + signed stage approval |
| [#33 · Qualify compact inverter settings against measured source and AC limits](https://github.com/streydog-agent/modular-ups/issues/33) | AC validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + signed stage approval |
| [#34 · Qualify the separately transported 1,500 W module and expansion bank](https://github.com/streydog-agent/modular-ups/issues/34) | AC and bank validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + signed stage approval |
| [#35 · Establish measured thermal, endurance and derating limits by variant](https://github.com/streydog-agent/modular-ups/issues/35) | Thermal validation | [#33](https://github.com/streydog-agent/modular-ups/issues/33) + [#34](https://github.com/streydog-agent/modular-ups/issues/34) for expansion + signed stage approval |
| [#77 · Verify an independent compact-kit build and publish the corrected as-built package](https://github.com/streydog-agent/modular-ups/issues/77) | System verification | [#30](https://github.com/streydog-agent/modular-ups/issues/30), [#31](https://github.com/streydog-agent/modular-ups/issues/31), [#32](https://github.com/streydog-agent/modular-ups/issues/32), [#33](https://github.com/streydog-agent/modular-ups/issues/33), [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#74](https://github.com/streydog-agent/modular-ups/issues/74) + signed stage approval |

## [07 · Product validation and release](https://github.com/streydog-agent/modular-ups/milestone/7)

Resolve transport, compliance, service and pilot evidence. Release the exact revision of the reproducible order, assembly and test package only for independently approved configurations.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#36 · Qualify transport, ingress, mating wear and cold service](https://github.com/streydog-agent/modular-ups/issues/36) | Reliability engineering | [#30](https://github.com/streydog-agent/modular-ups/issues/30), [#31](https://github.com/streydog-agent/modular-ups/issues/31), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + signed stage approval |
| [#37 · Complete safety, EMC and market applicability review by configuration](https://github.com/streydog-agent/modular-ups/issues/37) | Compliance engineering | [#32](https://github.com/streydog-agent/modular-ups/issues/32), [#33](https://github.com/streydog-agent/modular-ups/issues/33), [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#36](https://github.com/streydog-agent/modular-ups/issues/36) + [#34](https://github.com/streydog-agent/modular-ups/issues/34) for expansion + signed stage approval |
| [#38 · Validate manufacturing controls, calibration and end-of-line coverage](https://github.com/streydog-agent/modular-ups/issues/38) | Manufacturing engineering | [#30](https://github.com/streydog-agent/modular-ups/issues/30), [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#36](https://github.com/streydog-agent/modular-ups/issues/36), [#77](https://github.com/streydog-agent/modular-ups/issues/77) + signed stage approval |
| [#39 · Record the configuration-specific release decision and service package](https://github.com/streydog-agent/modular-ups/issues/39) | Release review chair | [#35](https://github.com/streydog-agent/modular-ups/issues/35), [#36](https://github.com/streydog-agent/modular-ups/issues/36), [#37](https://github.com/streydog-agent/modular-ups/issues/37), [#38](https://github.com/streydog-agent/modular-ups/issues/38), [#77](https://github.com/streydog-agent/modular-ups/issues/77) + [#34](https://github.com/streydog-agent/modular-ups/issues/34) for expansion + independent review |

## [08 · Deferred options and derivatives](https://github.com/streydog-agent/modular-ups/milestone/8)

Separate scope decisions only. Retain all existing lockouts. A future feature needs its own requirements, safety review and qualification before implementation.

| Deliverable | Lead | Required inputs |
| --- | --- | --- |
| [#40 · Decide separately on auxiliary outlets and field starting](https://github.com/streydog-agent/modular-ups/issues/40) | Future scope review | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#3](https://github.com/streydog-agent/modular-ups/issues/3) + separate scope decision |
| [#41 · Assess future ride-through and battery exchange as separate decisions](https://github.com/streydog-agent/modular-ups/issues/41) | Future safety review | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#32](https://github.com/streydog-agent/modular-ups/issues/32) + separate scope decision |
| [#42 · Assess a separate 3 kW architecture under Rev D §44](https://github.com/streydog-agent/modular-ups/issues/42) | Future architecture review | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#2](https://github.com/streydog-agent/modular-ups/issues/2) + separate scope decision |
