# Handoff for the distributed UPS

## Automatic load schematic checkpoint

**Paused for design review on `study/relay-450`.** The owner requested automatic battery characterization in KiCad, keeping U530, reusing stored charge and deferring FPGA capacity work to Control simplification. See [#146](https://github.com/streydog-agent/modular-ups/issues/146), [operation and limits](characterization.md), the [52-sheet index](../electronics/drawings/README.md), [31 direct pairs](relay-pairs.csv), [sequence](../electronics/Control/Sequence.md) and [interfaces](interfaces.csv). No layout, purchase, build, programming, physical test, merge or release. Preserve all open links. No continuing assignment.

[6936055](https://github.com/streydog-agent/modular-ups/tree/6936055) is the pre-load checkpoint, including the [earlier handoff](https://github.com/streydog-agent/modular-ups/blob/6936055/docs/handoff.md) and rollback references. The [C4 schematic](../electronics/Inverter/README.md#schematic-freeze) remains frozen. The distributed parent and main are unchanged. Earlier PCB, harness, packaging and firmware evidence cannot qualify the new station.

## What changed

* Power and Control specialists each implemented one board. The coordinator reconciled the native wiring, interfaces, pulse measurement examples and integrated checks. These are engineering checks by the implementers. An independent full-system review remains open on [#116](https://github.com/streydog-agent/modular-ups/issues/116).
* Compared with 6936055, C1 increases from 214 to 224 fitted positions including four chassis resistors. C2 increases from 709 to 736 with one MCU and one FPGA. The station total is 960, previously 923. C3 has 31 board pairs, previously 30. Reconcile actual installed mass, heat, space and cost separately under [#145](https://github.com/streydog-agent/modular-ups/issues/145).
* [Power p. 3](../electronics/drawings/Power-Schematic.pdf#page=3) adds a switched 5.6 Ω test load. [Control p. 20](../electronics/drawings/Control-Schematic.pdf#page=20) limits the pulse. [Wiring p. 6](../electronics/drawings/Interconnect-Schematic.pdf#page=6) places TS415 on R415. Test with K402 held, PRE, JOIN, PWM and inverter off. Only the pilot holds K501 from verified dead-bus closure. After current recovery no new bleeder or restart is required. No charger mode.

## First questions on a future authorized resume

1. **Can a follower prove contact match?** Use [charge cases](../electronics/Interconnect/Charge.csv), [pickup errors](../electronics/Interconnect/Pickup.csv) and [Power limits](../electronics/Power/Limits.md) on [#108](https://github.com/streydog-agent/modular-ups/issues/108) and [#140](https://github.com/streydog-agent/modular-ups/issues/140). Include real capacitance, leakage, minimum impedance, ADC error, sensing bandwidth, remote-off inverter load, contact travel and bounce. Prove evidence is observable even when current is near zero. Refuse transfer if uncertainty exceeds the derived margin.
2. **Can a pack be charged accidentally?** Challenge a shorted steering diode with both contacts open, a shorted boost high side, stuck resistor switches, fault clearing and a broken return. Require pack data, BMS limits, fuse DC curves and relay break evidence in [#104](https://github.com/streydog-agent/modular-ups/issues/104). A fuse alone cannot address all reverse feed.
3. **Can the actual pulse be qualified?** Confirm synchronized ADC resolution and recovery, measured pack limits and hot resistor shutdown. Resolve the inherited CAN hardware binding under [#115](https://github.com/streydog-agent/modular-ups/issues/115). The owner explicitly deferred capacity work to the [Control review](https://github.com/streydog-agent/modular-ups/issues/143). Use the latest [dry logic evidence](../electronics/Control/Sequence.md) only as an estimate. Verify the complete fit and timing later.

## Reproduction

From the repository root run the four checks below, then the cross-checks. Python assertions, KiCad CLI 9 with footprint libraries, Icarus Verilog and Yosys with MachXO2 support are needed. The optional ARM check is in the [firmware notes](../firmware/controls/ripple/README.md).

```sh
python3 -B electronics/Power/check.py --check
python3 -B electronics/Control/check.py --check --full
python3 -B electronics/Interconnect/check.py --check
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/power.py
python3 -B verification/distributed/review/characterization.py
python3 -B verification/distributed/review/inverter.py
sh firmware/controls/test.sh
python3 -B tools/schematics.py --check
make layout
```

The repository-wide `make check` includes older hardware assumptions. Reconcile the network test with the actual CAN device before relying on it. Keep C5 and [signoff](Signoff.csv) open. [Roadmap](roadmap.md) and [engineering rules](../AGENTS.md) govern any new assignment.

The specific `make check` failure is [hardware.py](../firmware/controls/network/hardware.py) at the U707 part comparison. It expects an eight-pin TCAN1042HGVDRQ1 where [Control](../electronics/Control/BOM.csv) uses a sixteen-pin ISO1042DWR. The same disagreement exists at b539b03. Rebuild the pin and timing check against the distributed chain, including isolation, supplies, terminations and propagation. Changing one part string would conceal a different network.
