# Handoff for the distributed UPS

## Control schematic review

**Paused for owner review of [the electrical block diagram](../electronics/Control/Blocks.pdf) and [C01–C93 decisions](../electronics/Control/Review.md) on [#143](https://github.com/streydog-agent/modular-ups/issues/143).** This is a schematic checkpoint on `design/distributed-450` from [78e63e4](https://github.com/streydog-agent/modular-ups/tree/78e63e4442185d608aebd06f2fd721e76d1c9de4). That revision preserves the merged study branches and original recommendations. Power is accepted for this round. Inverter remains frozen. No new assignment. Preserve all eight Control inhibits, Power inhibits and [release holds](Signoff.csv). No layout, fabrication, programming, energized test or merge to main.

The owner clarified the diagram scope after [b515b72](https://github.com/streydog-agent/modular-ups/commit/b515b72172cbe351c45905f55dd369842fc9882f). The coordinator updated the [editable drawing](../electronics/Control/Overview.svg) and its PDF only, with navigation from the overview to five detail sheets and two reference indexes. Self-review checked 42 functional groups against a fresh KiCad export, all 581 references exactly once, 1,578 pin assignments including 61 no-connects, 71 external terminals and the 31 Power pair mappings. No circuitry or release status changed.

The owner approved Control simplification, removal of airflow and speed sensing and retention of the thermal contacts. One specialist implemented FPGA sequencing and external interlocks and another updated station wiring. A separate reviewer challenged timing, gate bias, thermal coverage and return faults. The coordinator implemented the remaining analog, clamp, communications and supply changes, checked both ends and updated the [39-page drawing package](../electronics/drawings/README.md). A full independent [system review](https://github.com/streydog-agent/modular-ups/issues/116) remains open.

* Each station retains one STM32, one MachXO2, U530, the bounded [battery test](characterization.md) and [31 connections](relay-pairs.csv) to Power. Control drops from 736 to 374 fitted positions. With 224 on Power this gives 598 per station. See [kit wiring](../electronics/Interconnect/Kit.csv) for the separate harness. Actual cost, size and thermal performance remain open.
* F1401 feeds the fan whenever 12 V is present. Insulate unused leads separately. Keep the nine switches and two insulated clamp thermistors. The whole-path pulse cannot distinguish a single weak tooth. A [detached sensor](../electronics/Interconnect/Temperature.csv) can report ambient while the joint overheats. Verify attachment, insulation, thermal lag, blocked airflow, fan stall and temperatures after shutdown.
* The [static reference check](../electronics/Interconnect/Reference.csv) sees an open C4 in isolation. Two unintended P2 bonds can mask the opening. A broken P2 can divert current through C4 with those bonds. Check continuity, isolation, fixed terminations and all alternate returns before considering R31319. Leave it open.
* The [gate supply](../electronics/Control/Budget.md) has 284 and 298 mV of calculated DC margin to its monitor at the two corners. Check sequencing, transients, thermal drift and backfeed. Bias can stay live after drive stops. The [FPGA trial](../electronics/Control/Sequence.md) estimates 1,161 of 1,280 logic resources. Its production-disabled setting forces outputs low. Actual place and route, timing and target firmware remain open.

If authorized, the next owner should first review the lost fault coverage above. The controls owner should then reproduce [#143](https://github.com/streydog-agent/modular-ups/issues/143) and [#115](https://github.com/streydog-agent/modular-ups/issues/115) on the integrated design. Equal voltage alone cannot establish pickup. Verify current, recovery, relay travel, loss of permission and CAN timing. Resolve pack reverse-feed and clearing evidence on [#104](https://github.com/streydog-agent/modular-ups/issues/104) and bus pickup on [#108](https://github.com/streydog-agent/modular-ups/issues/108) and [#140](https://github.com/streydog-agent/modular-ups/issues/140).

## Reproduction

Run from a full Git checkout with Python assertions, KiCad CLI 9 and footprint libraries, Icarus Verilog and Yosys with MachXO2 support. The [network tests](../firmware/controls/network/README.md) check 57 distributed terminals separately from the original TCAN fixture. The [central assembly](../electronics/distribution/Assembly/README.md) replays its historical schematic from Git.

```sh
python3 -B electronics/Power/check.py --check
python3 -B electronics/Control/check.py --check --full
python3 -B electronics/Interconnect/check.py --check
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/power.py
python3 -B verification/distributed/review/control.py
python3 -B verification/distributed/review/characterization.py
python3 -B verification/distributed/review/inverter.py
sh firmware/controls/test.sh
python3 -B tools/schematics.py --check
make layout
make check
```

KiCad 9.0.2 and the dry checks above passed for this checkpoint. Control rejected 222 bad pin assignments and eight forced closures. The timing trial rejected simultaneous assertions of pickup and voltage match. The harness rejected 89 wiring changes. No old copper, firmware timing, cooling or packaging evidence qualifies this revision. See the [roadmap](roadmap.md) and [engineering rules](../AGENTS.md) for the remaining dependencies.
