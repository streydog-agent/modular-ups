# Distributed station Control

**Schematic review only. Hardware, programming, ordering and energized tests remain on hold.** The [two-relay architecture](../../docs/relay-450.md) uses the same [Control schematic](Control.kicad_sch) at each station. S03 holds the clock and inverter key. S02 is the cold pilot. Each station retains a single STM32G474RET6 and LCMXO2-1200HC. The native KiCad 9 index leads to 27 circuit sheets.

The [netlist](Netlist.csv) contains 1,018 symbols, 3,220 pins, 736 fitted positions, 274 lands and eight deliberately open links per station. [LayoutGap.csv](LayoutGap.csv) shows why the previous PCB cannot implement this design. Candidate ordering strings still need supplier, package and footprint review.

[Read the feature-by-feature review](Review.md) alongside the [28-page schematic](../drawings/Control-Schematic.pdf). The review describes the current circuits and suggests changes for owner consideration.

| Review topic | Records |
|---|---|
| Operation, timeouts and pin reset | [Sequence](Sequence.md), [MCU](MCU.csv), [FPGA](FPGA.csv), [Startup](Startup.csv), [Timers](Timers.csv) |
| Board and field interface | [Boundary](Boundary.md), [Endpoints](Endpoints.csv), [Power](../Power/README.md), [prior pad migration](Migration.csv) |
| Analog and rail assumptions | [Budget](Budget.md), [Supply](Supply.csv), [three-station totals](Reconcile.csv), [courtyard boxes](Size.csv) |
| Native projection | [Pinout](Pinout.csv), [BOM](BOM.csv), [local symbols](Control.kicad_sym), [C2 footprints](C2.pretty), [wire lands](WireHands.pretty) |

The [Pulse sheet](Pulse.kicad_sch) adds a bounded battery characterization request. A successful pulse leaves the precharged storage connected. [Sequence](Sequence.md) explains when the pilot and followers can request it and what qualifies a release.

## Reproduction

From the repository root use Python with assertions enabled, KiCad CLI 9 and the project footprint libraries. Regenerate only after intentional source edits. The Power side must be current for the reciprocal check.

```sh
python3 -B electronics/Control/check.py --write
python3 -B electronics/Control/check.py --check
python3 -B electronics/Control/check.py --check --full
```

The last command also uses Icarus Verilog and Yosys with MachXO2 support. Native checks include ERC, pin and footprint numbers, exact cut nets, 79 pin perturbations, eight unauthorized link closures, both directions of all 31 Power pairs, 81 normal and adverse settled-state cases and 112 enrollment cases. The event replay forces analog results and treats field proofs as stimuli. The FPGA replay tests its dry contract separately. Neither models contact physics, sensor accuracy, asynchronous propagation, converter behavior or the assembled control loop. A board-level firmware image, mapped timing and hardware validation remain outstanding.
