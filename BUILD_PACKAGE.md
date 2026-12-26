# Compact kit build package

**Status — design in progress.** The [current board and housing models](consolidation/README.md) are engineering inputs. The central controller is incomplete and the [physical release decisions](engineering/Signoff.csv) remain pending or on hold. No order, assembly or powered test is authorized.

[Package issues](https://github.com/streydog-agent/modular-ups/issues?q=is%3Aissue%20label%3Akit-package) · [Deliverables checklist](verification/kit-deliverables.csv) · [Engineering sequence](ROADMAP.md) · [Current risks](consolidation/Release.md)

## What the builder should receive

One versioned download should let a second builder identify the right configuration, obtain the complete parts list, reproduce the assembly, program the correct devices and find the applicable tests without asking the designer for missing files. Include native CAD for changes, neutral exports for suppliers and readable drawings for the bench.

The compact configuration covers **three chainable battery sources, one central controller, a removable 450 W class inverter and the coded tail**. It includes the bank, docks, six clamps, cables, covers, restraints and case. Batteries are supplied separately. Use two PCBs per source at 86 mm pitch. Verify the complete case below 20 L with tolerances. The current 19.835 L result is nominal. The current eight-board count covers only the routed subset.

The inverter nameplate and 240 W source goal do not establish operating settings. Attach measured limits for the admitted battery, board revision and environment. Publish separate populations for the isolated instrument, the single-source prototype, the full compact kit and the optional 1,500 W expansion. Exclude the optional bank, inverter and omitted circuits from compact orders.

## Who supplies each part

| Work product | Design | Manufacturing evidence |
| --- | --- | --- |
| Central controller | [#59](https://github.com/streydog-agent/modular-ups/issues/59) architecture and parts, [#60](https://github.com/streydog-agent/modular-ups/issues/60) KiCad schematic, [#61](https://github.com/streydog-agent/modular-ups/issues/61) placement and routing | [#23](https://github.com/streydog-agent/modular-ups/issues/23) system connections, [#69](https://github.com/streydog-agent/modular-ups/issues/69) PCB supplier package, [#72](https://github.com/streydog-agent/modular-ups/issues/72) firmware |
| Battery power module | [#21](https://github.com/streydog-agent/modular-ups/issues/21) Power and [#22](https://github.com/streydog-agent/modular-ups/issues/22) Control C, [#62](https://github.com/streydog-agent/modular-ups/issues/62) housing | [#66](https://github.com/streydog-agent/modular-ups/issues/66) drawings and illustrated assembly, [#76](https://github.com/streydog-agent/modular-ups/issues/76) magnetics and cooling |
| Central enclosure | [#63](https://github.com/streydog-agent/modular-ups/issues/63) housing, user controls, bank and removable inverter dock | [#67](https://github.com/streydog-agent/modular-ups/issues/67) fabrication prints and assembly procedure |
| Shared mechanical interfaces | [#64](https://github.com/streydog-agent/modular-ups/issues/64) common datums and retention, [#10](https://github.com/streydog-agent/modular-ups/issues/10) connector qualification plan, [#65](https://github.com/streydog-agent/modular-ups/issues/65) material and process selection | [#68](https://github.com/streydog-agent/modular-ups/issues/68) hardware and tolerance reconciliation, [#58](https://github.com/streydog-agent/modular-ups/issues/58) inert evidence |
| Remaining kit hardware | [#11](https://github.com/streydog-agent/modular-ups/issues/11) packing, [#13](https://github.com/streydog-agent/modular-ups/issues/13) inverter, [#24](https://github.com/streydog-agent/modular-ups/issues/24) assembly models | [#75](https://github.com/streydog-agent/modular-ups/issues/75) tail, covers, tray, dock hardware and case, [#70](https://github.com/streydog-agent/modular-ups/issues/70) wiring and clamps |
| Complete kit | [#24](https://github.com/streydog-agent/modular-ups/issues/24) packed and deployed CAD, [#43](https://github.com/streydog-agent/modular-ups/issues/43) reproducibility | [#71](https://github.com/streydog-agent/modular-ups/issues/71) order sheets, [#73](https://github.com/streydog-agent/modular-ups/issues/73) build and test manual, [#74](https://github.com/streydog-agent/modular-ups/issues/74) candidate archive, [#77](https://github.com/streydog-agent/modular-ups/issues/77) corrected as-built package |

## Contents of the download

The following folders describe the planned export. The [checklist](verification/kit-deliverables.csv) assigns an owner to each deliverable. Each item needs a matching revision, scope and evidence before its applicable release.

| Location in the archive | Required contents |
| --- | --- |
| `START-HERE.pdf` and `manifest.csv` | Kit ID and revision, approved populations and stage limits, change history, assembly order and stop points. List every payload file by relative path, part or document ID, revision, variant, owner, status and checksum. Include a separate checksum list for the manifest and payloads. |
| `01-order/` | Costed master BOM, supplier-specific order sheets, custom quote requests, actual prototype quantities and complete-kit totals. Separate test tools, consumables, spares, freight and taxes. Flag long leads, shortages, substitutions and unapproved items. |
| `02-electronics/` | KiCad projects and libraries, schematics, netlists, board drawings, stack, fabrication plots and drills, assembly BOMs, placement, polarity, paste, hand operations and inspection reports. Include every controller, auxiliary and tail board. |
| `03-mechanical/` | Editable FreeCAD parts and assemblies, STEP, process-specific exports, dimensioned drawings and inspection sheets for both housings and every custom part. Include material, finish, seal, fastener, torque, insulation and thermal-interface specifications. |
| `04-wiring/` | Cable and busbar drawings, clamp and shunt terminations, connector mating views, cut and crimp tables, routing, wire labels, tooling and acceptance measurements. |
| `05-programming/` | Target sources, tool versions, reproducible build commands, per-device image and configuration IDs, approved files for the authorized stage, programming adapters, readback, calibration and recovery. |
| `06-assembly/` | Illustrated module and system instructions, tools, fixtures, sequence, fastener and process limits, checks before concealment, serial records, packout and service procedure. |
| `07-test/` | Stage-specific approvals, fixture drawings, calibration requirements, test IDs, points, stimuli, expected readings and waveforms, tolerances, aborts, fault response, discharge proof, troubleshooting and blank records. |
| `08-evidence/` | Independent review reports, exception register, signed decisions and revision history. Include actual configuration, raw data, calibration, substitutions and retest results when available. |

## How to verify completeness

1. **Reconstruct the order.** Expand one source assembly three times and add the common assemblies once. Reconcile every installed item to a supplier MPN or an approved drawing. Count each bought assembly once. For example, expect exactly three fitted KEMET APL90A821LH080 capacitors across the three sources, no C503 and no duplicate purchase if an assembler supplies C502. List spares separately.
2. **Rehearse the build from the archive alone.** An independent reviewer opens the exports, checks every item ID, locates supplies and tools, traces all connector endpoints and confirms access to each fastener and test point at the specified step. Document questions and fix missing information in the source before regeneration.
3. **Check the safeguards.** Reject a missing file, a stale board export, a drawing from the wrong revision, a duplicate purchase, an incompatible firmware image or an unapproved population. The current review build keeps JP602, R535, R546, R8405 and R8408 open. A new population needs its own reviewed decision.
4. **Prove the result.** Keep the build record from receiving through integrated acceptance. Match each run to serial numbers, calibration, wiring, firmware, operating constraints and raw traces. Resolve differences between the instructions and the hardware and rerun affected checks.

## When the package can be used

| Point in the plan | Decision |
| --- | --- |
| [#74](https://github.com/streydog-agent/modular-ups/issues/74) candidate | Complete desk review and mock order from one archive. No purchase permission. Obtain separately approved inert evidence through [#58](https://github.com/streydog-agent/modular-ups/issues/58). |
| [#25](https://github.com/streydog-agent/modular-ups/issues/25) prototype | Independent manufacturing review identifies the exact permitted lot, files, population and quantities. A full-kit BOM is planning information until expressly covered. |
| [#26](https://github.com/streydog-agent/modular-ups/issues/26) through [#30](https://github.com/streydog-agent/modular-ups/issues/30) | Inspect the authorized build. Isolated instrumentation, interlocks, limited single-stage testing and containment have distinct entry conditions. Require a separate replication decision. |
| [#31](https://github.com/streydog-agent/modular-ups/issues/31) through [#35](https://github.com/streydog-agent/modular-ups/issues/35) | An independent builder uses the approved replicated configuration. Record chain, loss, compact inverter and endurance evidence. [#34](https://github.com/streydog-agent/modular-ups/issues/34) applies only to expansion. Separate site, battery and appliance permissions remain necessary. |
| [#77](https://github.com/streydog-agent/modular-ups/issues/77) as built | Reissue the corrected package with the tested revision, actual supported settings, serial records, inspection and retest evidence. |
| [#36](https://github.com/streydog-agent/modular-ups/issues/36) through [#39](https://github.com/streydog-agent/modular-ups/issues/39) | Resolve transport, compliance and manufacturing evidence. The final decision identifies what can be ordered, assembled and operated, for which configurations and under which conditions. |

If a required approval, quantity, supplier file, operating limit or measurement is missing, record the affected scope as **HOLD**. Keep the rest of the package reviewable. The [stage register](engineering/Signoff.csv) and [release review](consolidation/Release.md) identify the current restrictions.
