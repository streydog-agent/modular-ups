# Handoff for the distributed UPS

## Control review on the merged distributed branch

**Paused for owner decisions on [Control features](../electronics/Control/Review.md) under [#143](https://github.com/streydog-agent/modular-ups/issues/143).** Power is acceptable to the owner for this review round. The next step, if authorized, is to scope changes by the agreed feature IDs. Preserve one MCU and one FPGA per station, U530 and the bounded characterization pulse. No circuit changes have been made from these recommendations.

The coordinator merged `study/inverter-simplification` at `b539b03` and `study/relay-450` at `00b4397` into `design/distributed-450`, in that order. The merge commits are [c873d25](https://github.com/streydog-agent/modular-ups/commit/c873d25210f873af75eeafd0f43d4d55747ff48d) and [07faf1f](https://github.com/streydog-agent/modular-ups/commit/07faf1f47461faa56acb3853ffb6bb9ecaae3f88). The relay tip already contained the inverter history. The merged tree matched the relay tip exactly.

The specialist reconciled C01–C93 against 736 fitted positions per station. First decision for the owner is whether C40–C42 can yield to fixed terminations and assembled-link checks. C49–C72 are the next sequencing review. The coordinator checked the merges and modeled a candidate [gate repack](../verification/distributed/review/control.py) in memory only. The four native checks (Power 11 s, Control 48 s, Interconnect 9 s and frozen Inverter), the three system cross-checks and all 52 plotted pages (29 s) passed with KiCad 9.0.2 on `07faf1f`. The repack retained 161 modeled gate expressions and 28 flip-flop connections, passed 81 sequence and 112 enrollment cases and detected three wiring errors. Common failures and timing are open. The full `make check` still stops on U707 as described below. No hardware or FPGA fit credit.

## Automatic load schematic checkpoint

**Included in the merged schematic.** The owner requested automatic battery characterization in KiCad, keeping U530, reusing stored charge and deferring FPGA capacity work to Control simplification. See [#146](https://github.com/streydog-agent/modular-ups/issues/146), [operation and limits](characterization.md), the [52-sheet index](../electronics/drawings/README.md), [31 direct pairs](relay-pairs.csv), [sequence](../electronics/Control/Sequence.md) and [interfaces](interfaces.csv). No layout, purchase, build, programming, physical test, merge or release. Preserve all open links. No continuing assignment.

[6936055](https://github.com/streydog-agent/modular-ups/tree/6936055) is the pre-load checkpoint, including the [earlier handoff](https://github.com/streydog-agent/modular-ups/blob/6936055/docs/handoff.md) and rollback references. The [C4 schematic](../electronics/Inverter/README.md#schematic-freeze) remains frozen. The studies remain available and `main` is unchanged. Earlier PCB, harness, packaging and firmware evidence cannot qualify the new station.

## What changed

* Power and Control specialists each implemented one board. The coordinator reconciled the native wiring, interfaces, pulse measurement examples and integrated checks. These are engineering checks by the implementers. An independent full-system review remains open on [#116](https://github.com/streydog-agent/modular-ups/issues/116).
* Compared with 6936055, C1 increases from 214 to 224 fitted positions including four chassis resistors. C2 increases from 709 to 736 with one MCU and one FPGA. The station total is 960, previously 923. C3 has 31 board pairs, previously 30. Reconcile actual installed mass, heat, space and cost separately under [#145](https://github.com/streydog-agent/modular-ups/issues/145).
* [Power p. 3](../electronics/drawings/Power-Schematic.pdf#page=3) adds a switched 5.6 Ω test load. [Control p. 20](../electronics/drawings/Control-Schematic.pdf#page=20) limits the pulse. [Wiring p. 6](../electronics/drawings/Interconnect-Schematic.pdf#page=6) places TS415 on R415. Test with K402 held, PRE, JOIN, PWM and inverter off. Only the pilot holds K501 from verified dead-bus closure. After current recovery no new bleeder or restart is required. No charger mode.

## First questions on a future authorized resume

1. **Can a follower prove contact match?** Use [charge cases](../electronics/Interconnect/Charge.csv), [pickup errors](../electronics/Interconnect/Pickup.csv) and [Power limits](../electronics/Power/Limits.md) on [#108](https://github.com/streydog-agent/modular-ups/issues/108) and [#140](https://github.com/streydog-agent/modular-ups/issues/140). Include real capacitance, leakage, minimum impedance, ADC error, sensing bandwidth, remote-off inverter load, contact travel and bounce. Prove evidence is observable even when current is near zero. Refuse transfer if uncertainty exceeds the derived margin.
2. **Can a pack be charged accidentally?** Challenge a shorted steering diode with both contacts open, a shorted boost high side, stuck resistor switches, fault clearing and a broken return. Require pack data, BMS limits, fuse DC curves and relay break evidence in [#104](https://github.com/streydog-agent/modular-ups/issues/104). A fuse alone cannot address all reverse feed.
3. **Can the actual pulse be qualified?** Confirm synchronized ADC resolution and recovery, measured pack limits and hot resistor shutdown. Resolve the inherited CAN hardware binding under [#115](https://github.com/streydog-agent/modular-ups/issues/115). The owner explicitly deferred capacity work to the [Control review](https://github.com/streydog-agent/modular-ups/issues/143). Use the latest [dry logic evidence](../electronics/Control/Sequence.md) only as an estimate. Verify the complete fit and timing later.

## Reproduction

From the repository root run the four checks below, then the cross-checks and the optional Control repack experiment. Python assertions, KiCad CLI 9 with footprint libraries, Icarus Verilog and Yosys with MachXO2 support are needed. The optional ARM check is in the [firmware notes](../firmware/controls/ripple/README.md).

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
```

The repository-wide `make check` includes older hardware assumptions. Reconcile the network test with the actual CAN device before relying on it. Keep C5 and [signoff](Signoff.csv) open. [Roadmap](roadmap.md) and [engineering rules](../AGENTS.md) govern any new assignment.

The specific `make check` failure is [hardware.py](../firmware/controls/network/hardware.py) at the U707 part comparison. It expects an eight-pin TCAN1042HGVDRQ1 where [Control](../electronics/Control/BOM.csv) uses a sixteen-pin ISO1042DWR. The same disagreement exists at the pre-merge distributed tip `4054632` and at `b539b03`. Rebuild the pin and timing check against the distributed chain, including isolation, supplies, terminations and propagation. Changing one part string would conceal a different network.
