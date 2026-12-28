# Handoff for the distributed UPS

## Two-relay schematic checkpoint

**Paused for design review on `study/relay-450`.** The owner requested a simpler station, an extra precharge path before connecting a live bus, an architecture record, issue updates and implementation in KiCad. [Start with Power sheet 6](../electronics/drawings/Power-Schematic.pdf#page=6). Use the [51-sheet index](../electronics/drawings/README.md), [decisions](relay-450.md), [30 direct pairs](relay-pairs.csv), [sequence](../electronics/Control/Sequence.md) and [interfaces](interfaces.csv). No layout, purchase, build, programming, physical test, merge or release. Preserve all open links. No continuing assignment.

The branch starts at [b539b03](https://github.com/streydog-agent/modular-ups/tree/b539b03) on the prior inverter study. [Earlier handoff and rollback](https://github.com/streydog-agent/modular-ups/blob/b539b03/docs/handoff.md). The [one-sheet C4 schematic](../electronics/Inverter/README.md#schematic-freeze) stays at its freeze. Keep `design/distributed-450` and the central baseline separate. The earlier P01–P53 review, startup timing, PCB, packaging and firmware evidence cover other hardware.

## What changed

* Power and Control specialists each implemented one board. The coordinator reconciled the native wiring, interfaces, RMS calculation and integrated checks. These are engineering checks by the implementers. An independent full-system review remains open on [#116](https://github.com/streydog-agent/modular-ups/issues/116).
* C1 falls from 677 to 214 fitted positions including three chassis resistors. C2 falls from 878 to 709 with one MCU and one FPGA. The total per station is 923, previously 1,555. C3 has 30 board pairs, previously 55. These are placement counts. Recheck power, cost, cooling, dimensions and service before taking release credit.
* The [pilot](../electronics/Control/Sequence.md) verifies a dead bus before K501. Each follower uses battery precharge, verifies K402, removes PRE and uses JOIN with PWM off. R503 and R504 carry equalization through the output shunt. No clock handover or charger mode. The [RMS kernel](../firmware/controls/ripple/README.md) runs offline and has no ADC acquisition driver.

## First questions on a future authorized resume

1. **Can a follower prove contact match?** Use [charge cases](../electronics/Interconnect/Charge.csv), [pickup errors](../electronics/Interconnect/Pickup.csv) and [Power limits](../electronics/Power/Limits.md) on [#108](https://github.com/streydog-agent/modular-ups/issues/108) and [#140](https://github.com/streydog-agent/modular-ups/issues/140). Include real capacitance, leakage, minimum impedance, ADC error, sensing bandwidth, remote-off inverter load, contact travel and bounce. Prove evidence is observable even when current is near zero. Refuse transfer if uncertainty exceeds the derived margin.
2. **Can a pack be charged accidentally?** Challenge a shorted steering diode with both contacts open, a shorted boost high side, stuck resistor switches, fault clearing and a broken return. Require pack data, BMS limits, fuse DC curves and relay break evidence in [#104](https://github.com/streydog-agent/modular-ups/issues/104). A fuse alone cannot address all reverse feed.
3. **Can the control implementation fit?** The [dry logic](../electronics/Control/Sequence.md) budget is 1,255 of 1,280 LUTs including estimated existing logic. Resolve fit, acquisition timing, actual transfer proofs, load shedding and the inherited network hardware binding under [#115](https://github.com/streydog-agent/modular-ups/issues/115). Recheck regulator stability and battery removal with the installed bank and one real inverter profile.

## Reproduction

From the repository root run the four checks below, then the cross-checks. Python assertions, KiCad CLI 9 with footprint libraries, Icarus Verilog and Yosys with MachXO2 support are needed. The optional ARM check is in the [firmware notes](../firmware/controls/ripple/README.md).

```sh
python3 -B electronics/Power/check.py --check
python3 -B electronics/Control/check.py --check --full
python3 -B electronics/Interconnect/check.py --check
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/power.py
python3 -B verification/distributed/review/inverter.py
sh firmware/controls/test.sh
python3 -B tools/schematics.py --check
make layout
```

The repository-wide `make check` includes older hardware assumptions. Reconcile the network test with the actual CAN device before relying on it. Keep C5 and [signoff](Signoff.csv) open. [Roadmap](roadmap.md) and [engineering rules](../AGENTS.md) govern any new assignment.

The specific `make check` failure is [hardware.py](../firmware/controls/network/hardware.py) at the U707 part comparison. It expects an eight-pin TCAN1042HGVDRQ1 where [Control](../electronics/Control/BOM.csv) uses a sixteen-pin ISO1042DWR. The same disagreement exists at b539b03. Rebuild the pin and timing check against the distributed chain, including isolation, supplies, terminations and propagation. Changing one part string would conceal a different network.
