# Engineering roadmap

[Current design](README.md) · [Live milestones](https://github.com/streydog-agent/modular-ups/milestones) · [Evidence index](TRACEABILITY.md)

The [current PCB revision](consolidation/README.md) combines the routed source circuits on two boards per battery and the cap circuits on one. The [phase 1–4 evidence index](engineering/README.md) now includes [nine routed KiCad cards](boards/README.md), a FreeCAD fit check, host-only controls and an [automated review](engineering/Review.md). Product layout approval, manufacture and all energized work remain on hold. The [input feasibility decision](studies/L33_Feasibility/Decision.md) retains 10 A total average per battery. The 15 A proposal is deferred. Preserve the 6 A RMS, 8 A peak and 240 W mean branch constraints. GitHub holds the current status. The phase numbers below describe work packages and are independent of the test phases in the original verification matrix.

## Current priorities

The latest [review and open gates](consolidation/Release.md) cover Control B, the [phase logic](consolidation/phase/), [bias and current ceiling](consolidation/aux/), [reservoir copper](consolidation/power/) and the [interboard harness](consolidation/mechanical/). Preserve two PCBs per battery and the nominal 19.835 L case. Retain the universal 8.2 kΩ foldback population, the 10 A total input limit and an open JP602.

1. **#2, #5–9, #14.** Close the upstream rail budget including the new loads. Validate switch proof, independent current limits, interruption latency, energy containment, discharge and restart under loss of bias or a broken measurement path.
2. **#16–18, #22.** Place and time the phase logic for the actual device. Complete external arm authority and calibrated command generation. Reconcile [available AC power](consolidation/aux/Capacity.md) with dispatch before assigning settings. Check the response to battery removal without automatic restart.
3. **#10–13, #20–24.** Review package and land tolerances, retention, capacitor pairing, installation and heat. Decide the [front-entry clock head](consolidation/head/) after thermal, insulation and contact checks. Complete the bank, controller, dock and inverter circuitry. The three-source line model is within 15 ns. Longer configurations still exceed it.
4. **#19, #25–30.** Repeat schematic, layout, mechanical and independent safety review on the complete configuration. Require a separate [recorded release](engineering/Signoff.csv) before each physical stage.

## Work sequence

1. [#1 · Set the operating and service limits](https://github.com/streydog-agent/modular-ups/issues/1). Reconcile the Rev D brief and L3.2 configuration before promising an output rating.
2. Run [#2 · input current and power budget](https://github.com/streydog-agent/modular-ups/issues/2), [#3 · safety and fixture gates](https://github.com/streydog-agent/modular-ups/issues/3) and [#4 · reproducible checks](https://github.com/streydog-agent/modular-ups/issues/4) in parallel.
3. Split component, interface, thermal and enclosure work once the relevant limits are known. Begin the digital work as its inputs become available. Bring the evidence together at [#19 · the independent design review](https://github.com/streydog-agent/modular-ups/issues/19).

For a board walkthrough, follow [#20 · the verified library](https://github.com/streydog-agent/modular-ups/issues/20), [#21 · power routing](https://github.com/streydog-agent/modular-ups/issues/21), [#22 · mixed-signal routing](https://github.com/streydog-agent/modular-ups/issues/22), [#23 · controller and bank routing](https://github.com/streydog-agent/modular-ups/issues/23) and [#24 · the component atlas](https://github.com/streydog-agent/modular-ups/issues/24). The exploratory cards are available now. The complete product requires the remaining circuit, harness and review work.

## Release path

```mermaid
flowchart TD
    A["01 · Requirements and safety"] --> B["02 · Circuits and fit"]
    A --> C["03 · Controls and fault models"]
    B --> R["Independent architecture review"]
    C --> R
    R --> D["04 · Board layout and prototype decision"]
    D --> E["05 · One-station qualification"]
    E --> F["06 · Chain and inverter tests"]
    F --> G["07 · Product and manufacturing review"]
    A -.-> H["08 · Optional decisions outside the baseline"]
```

Dependencies identify evidence needed to close an issue. Parallel design and analysis can start earlier. Any powered test, replication, production build or field release needs its own applicable [safety decision](references/Battery_Module_Design_RevD.md#31-build-decisions-and-release-blockers). Closing a GitHub issue does not authorize hardware operation.

For each decision, attach the design revision, method, data and reviewer. A failed gate returns the affected design to its owner. Explicitly record excluded configurations when a variant is deferred. Leave unverified ratings disabled.

## [01 · 10 A requirements and safety](https://github.com/streydog-agent/modular-ups/milestone/1)

Agree on operating limits, service policy and qualifying sources. Exit with reviewed requirements, a hazard register and staged test permissions.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#1 · Reconcile Rev D with the L3.2 operating and service limits](https://github.com/streydog-agent/modular-ups/issues/1) | Systems engineering | Start here |
| [#2 · Define the 10 A power budget and eligible batteries](https://github.com/streydog-agent/modular-ups/issues/2) | Power systems | [#1](https://github.com/streydog-agent/modular-ups/issues/1) |
| [#3 · Define independent safety reviews and staged test permissions](https://github.com/streydog-agent/modular-ups/issues/3) | Functional safety | [#1](https://github.com/streydog-agent/modular-ups/issues/1) |
| [#4 · Make the design checks reproducible from a clean checkout](https://github.com/streydog-agent/modular-ups/issues/4) | Verification engineering | [#1](https://github.com/streydog-agent/modular-ups/issues/1) |

## [02 · Circuit and mechanical design](https://github.com/streydog-agent/modular-ups/milestone/2)

Resolve the power, sensing, protection, cooling, dock and packaging designs. Exit with reviewed schematics, controlled parts and mechanical evidence for layout.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#5 · Validate the 10 A input disconnect and fault coordination](https://github.com/streydog-agent/modular-ups/issues/5) | Power electronics | [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#6 · Qualify the boost stage and magnetic design against switching faults](https://github.com/streydog-agent/modular-ups/issues/6) | Power electronics | [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#7 · Reduce current and power measurement uncertainty without weakening trips](https://github.com/streydog-agent/modular-ups/issues/7) | Analog engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#8 · Coordinate branch fuses, reverse blocking and welded-contact detection](https://github.com/streydog-agent/modular-ups/issues/8) | Protection engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#9 · Close the bank, leakage, discharge and brake energy budgets](https://github.com/streydog-agent/modular-ups/issues/9) | Power electronics | [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#10 · Prove the dock geometry with a dead two-station coupon and coded cap](https://github.com/streydog-agent/modular-ups/issues/10) | Connector engineering | [#1](https://github.com/streydog-agent/modular-ups/issues/1) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#11 · Validate clamp reach, hinge travel, restraint and the loaded case](https://github.com/streydog-agent/modular-ups/issues/11) | Mechanical engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#12 · Measure the duct, fan and hot-joint protection margins](https://github.com/streydog-agent/modular-ups/issues/12) | Thermal engineering | [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#13 · Complete the inverter dock and independent AC isolation design](https://github.com/streydog-agent/modular-ups/issues/13) | AC integration | [#1](https://github.com/streydog-agent/modular-ups/issues/1) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |

## [03 · Controls and fault verification](https://github.com/streydog-agent/modular-ups/milestone/3)

Implement the clock, protective state machines and dispatch software. Demonstrate safe behavior in simulation and on independently approved isolated fixtures.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#14 · Implement the hard shutdown chain and always-available safety supply](https://github.com/streydog-agent/modular-ups/issues/14) | Safety electronics | [#3](https://github.com/streydog-agent/modular-ups/issues/3) [#5](https://github.com/streydog-agent/modular-ups/issues/5) [#8](https://github.com/streydog-agent/modular-ups/issues/8) [#10](https://github.com/streydog-agent/modular-ups/issues/10) |
| [#15 · Implement the acquisition, calibration and diagnostic firmware](https://github.com/streydog-agent/modular-ups/issues/15) | Embedded engineering | [#3](https://github.com/streydog-agent/modular-ups/issues/3) [#5](https://github.com/streydog-agent/modular-ups/issues/5) [#7](https://github.com/streydog-agent/modular-ups/issues/7) |
| [#16 · Implement and validate isolated phase generation and lock supervision](https://github.com/streydog-agent/modular-ups/issues/16) | Digital design | [#3](https://github.com/streydog-agent/modular-ups/issues/3) [#6](https://github.com/streydog-agent/modular-ups/issues/6) [#10](https://github.com/streydog-agent/modular-ups/issues/10) |
| [#17 · Implement cold enrollment, CAN supervision and source-aware dispatch](https://github.com/streydog-agent/modular-ups/issues/17) | Controls engineering | [#1](https://github.com/streydog-agent/modular-ups/issues/1) [#2](https://github.com/streydog-agent/modular-ups/issues/2) [#14](https://github.com/streydog-agent/modular-ups/issues/14) [#15](https://github.com/streydog-agent/modular-ups/issues/15) [#16](https://github.com/streydog-agent/modular-ups/issues/16) |
| [#18 · Recheck coupled-loop stability and battery-loss transients at 10 A](https://github.com/streydog-agent/modular-ups/issues/18) | Controls and power electronics | [#6](https://github.com/streydog-agent/modular-ups/issues/6) [#7](https://github.com/streydog-agent/modular-ups/issues/7) [#9](https://github.com/streydog-agent/modular-ups/issues/9) [#16](https://github.com/streydog-agent/modular-ups/issues/16) [#17](https://github.com/streydog-agent/modular-ups/issues/17) |
| [#19 · Hold the independent 10 A schematic and architecture review](https://github.com/streydog-agent/modular-ups/issues/19) | Design review chair | [#4](https://github.com/streydog-agent/modular-ups/issues/4) [#5](https://github.com/streydog-agent/modular-ups/issues/5) [#6](https://github.com/streydog-agent/modular-ups/issues/6) [#7](https://github.com/streydog-agent/modular-ups/issues/7) [#8](https://github.com/streydog-agent/modular-ups/issues/8) [#9](https://github.com/streydog-agent/modular-ups/issues/9) [#10](https://github.com/streydog-agent/modular-ups/issues/10) [#11](https://github.com/streydog-agent/modular-ups/issues/11) [#12](https://github.com/streydog-agent/modular-ups/issues/12) [#13](https://github.com/streydog-agent/modular-ups/issues/13) [#14](https://github.com/streydog-agent/modular-ups/issues/14) [#15](https://github.com/streydog-agent/modular-ups/issues/15) [#16](https://github.com/streydog-agent/modular-ups/issues/16) [#17](https://github.com/streydog-agent/modular-ups/issues/17) [#18](https://github.com/streydog-agent/modular-ups/issues/18) |

## [04 · PCB layout and prototype release](https://github.com/streydog-agent/modular-ups/milestone/4)

Establish controlled footprints, route the boards, review current paths and clearances, fit the real assemblies and gate the prototype fabrication package.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#20 · Release verified symbols, footprints and electrical design rules for layout](https://github.com/streydog-agent/modular-ups/issues/20) | PCB engineering | [#10](https://github.com/streydog-agent/modular-ups/issues/10) [#19](https://github.com/streydog-agent/modular-ups/issues/19) |
| [#21 · Place and route the source input and boost power board in KiCad](https://github.com/streydog-agent/modular-ups/issues/21) | PCB power layout | [#20](https://github.com/streydog-agent/modular-ups/issues/20) |
| [#22 · Route the sensing, guard, controller and phase electronics](https://github.com/streydog-agent/modular-ups/issues/22) | PCB mixed-signal layout | [#20](https://github.com/streydog-agent/modular-ups/issues/20) [#21](https://github.com/streydog-agent/modular-ups/issues/21) |
| [#23 · Route head, bank, dock and inverter interface assemblies](https://github.com/streydog-agent/modular-ups/issues/23) | PCB and harness engineering | [#20](https://github.com/streydog-agent/modular-ups/issues/20) |
| [#24 · Integrate routed assemblies in FreeCAD and publish a component atlas](https://github.com/streydog-agent/modular-ups/issues/24) | Mechanical and PCB integration | [#21](https://github.com/streydog-agent/modular-ups/issues/21) [#22](https://github.com/streydog-agent/modular-ups/issues/22) [#23](https://github.com/streydog-agent/modular-ups/issues/23) |
| [#25 · Review PCB safety, manufacturability and prototype test readiness](https://github.com/streydog-agent/modular-ups/issues/25) | Manufacturing and safety review | [#24](https://github.com/streydog-agent/modular-ups/issues/24) |

## [05 · Isolated prototype validation](https://github.com/streydog-agent/modular-ups/milestone/5)

Prove instrumentation, interlocks, power conversion and fault containment on one station. Require a documented decision before replication.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#26 · Inspect the first build and prove the isolated instrument variant](https://github.com/streydog-agent/modular-ups/issues/26) | Test engineering | [#25](https://github.com/streydog-agent/modular-ups/issues/25) |
| [#27 · Verify hard stops, precharge, isolated contact proof and discharge](https://github.com/streydog-agent/modular-ups/issues/27) | Functional safety | [#26](https://github.com/streydog-agent/modular-ups/issues/26) |
| [#28 · Characterize one synchronized boost stage across the source range](https://github.com/streydog-agent/modular-ups/issues/28) | Power validation | [#27](https://github.com/streydog-agent/modular-ups/issues/27) |
| [#29 · Demonstrate DC fault containment and protective timing](https://github.com/streydog-agent/modular-ups/issues/29) | Protection laboratory | [#27](https://github.com/streydog-agent/modular-ups/issues/27) [#28](https://github.com/streydog-agent/modular-ups/issues/28) |
| [#30 · Gate replication on one-station evidence](https://github.com/streydog-agent/modular-ups/issues/30) | Independent review | [#26](https://github.com/streydog-agent/modular-ups/issues/26) [#27](https://github.com/streydog-agent/modular-ups/issues/27) [#28](https://github.com/streydog-agent/modular-ups/issues/28) [#29](https://github.com/streydog-agent/modular-ups/issues/29) |

## [06 · Chain and inverter qualification](https://github.com/streydog-agent/modular-ups/milestone/6)

Verify mixed sources, full-length timing, battery-loss shutdown, thermal performance and both inverter variants. Publish only measured operating limits.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#31 · Validate enrollment, clock distribution and current sharing on real chains](https://github.com/streydog-agent/modular-ups/issues/31) | System integration | [#30](https://github.com/streydog-agent/modular-ups/issues/30) |
| [#32 · Validate battery loss, clock loss and load rejection at every slot](https://github.com/streydog-agent/modular-ups/issues/32) | Transient validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31) |
| [#33 · Qualify the compact inverter and publish permitted AC settings](https://github.com/streydog-agent/modular-ups/issues/33) | AC validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31) [#32](https://github.com/streydog-agent/modular-ups/issues/32) |
| [#34 · Qualify the separate 1,500 W inverter and expansion bank](https://github.com/streydog-agent/modular-ups/issues/34) | AC and bank validation | [#31](https://github.com/streydog-agent/modular-ups/issues/31) [#32](https://github.com/streydog-agent/modular-ups/issues/32) |
| [#35 · Establish continuous thermal and endurance ratings](https://github.com/streydog-agent/modular-ups/issues/35) | Thermal validation | [#33](https://github.com/streydog-agent/modular-ups/issues/33) [#34](https://github.com/streydog-agent/modular-ups/issues/34) |

## [07 · Product validation and release](https://github.com/streydog-agent/modular-ups/milestone/7)

Close packaging, service, environmental and compliance evidence. Validate manufacturing tests, independent signoff and the controlled release package.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#36 · Verify transport, ingress, contact wear and safe service](https://github.com/streydog-agent/modular-ups/issues/36) | Reliability engineering | [#30](https://github.com/streydog-agent/modular-ups/issues/30) [#31](https://github.com/streydog-agent/modular-ups/issues/31) [#32](https://github.com/streydog-agent/modular-ups/issues/32) |
| [#37 · Complete electrical safety, EMC and applicability review](https://github.com/streydog-agent/modular-ups/issues/37) | Compliance engineering | [#32](https://github.com/streydog-agent/modular-ups/issues/32) [#33](https://github.com/streydog-agent/modular-ups/issues/33) [#34](https://github.com/streydog-agent/modular-ups/issues/34) [#35](https://github.com/streydog-agent/modular-ups/issues/35) [#36](https://github.com/streydog-agent/modular-ups/issues/36) |
| [#38 · Validate manufacturing, factory calibration and end-of-line tests](https://github.com/streydog-agent/modular-ups/issues/38) | Manufacturing engineering | [#30](https://github.com/streydog-agent/modular-ups/issues/30) [#35](https://github.com/streydog-agent/modular-ups/issues/35) [#36](https://github.com/streydog-agent/modular-ups/issues/36) |
| [#39 · Make a configuration-specific release decision and publish service documentation](https://github.com/streydog-agent/modular-ups/issues/39) | Release review chair | [#35](https://github.com/streydog-agent/modular-ups/issues/35) [#36](https://github.com/streydog-agent/modular-ups/issues/36) [#37](https://github.com/streydog-agent/modular-ups/issues/37) [#38](https://github.com/streydog-agent/modular-ups/issues/38) |

## [08 · Deferred options and derivatives](https://github.com/streydog-agent/modular-ups/milestone/8)

Separate scope decisions only. Retain all existing lockouts. A future feature needs its own requirements, safety review and qualification before implementation.

| Deliverable | Lead discipline | Depends on |
| --- | --- | --- |
| [#40 · Decide whether to restore the optional 12 V outlets and field start](https://github.com/streydog-agent/modular-ups/issues/40) | Future scope review | [#1](https://github.com/streydog-agent/modular-ups/issues/1) [#3](https://github.com/streydog-agent/modular-ups/issues/3) |
| [#41 · Assess a future uninterrupted-transfer or battery-exchange design](https://github.com/streydog-agent/modular-ups/issues/41) | Future safety review | [#1](https://github.com/streydog-agent/modular-ups/issues/1) [#3](https://github.com/streydog-agent/modular-ups/issues/3) [#32](https://github.com/streydog-agent/modular-ups/issues/32) |
| [#42 · Assess the separate 3 kW derivative described in Rev D §44](https://github.com/streydog-agent/modular-ups/issues/42) | Future architecture review | [#1](https://github.com/streydog-agent/modular-ups/issues/1) [#2](https://github.com/streydog-agent/modular-ups/issues/2) |
