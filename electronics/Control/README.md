# What one Control board does

Each battery module has a Power board that delivers energy and a Control board that decides when to connect and how much to draw. One station starts the empty bus. A separate key selects the station that sends the shared clock and inverter command. All three modules use identical electronics.

**[Current Control schematic](../drawings/Control-Schematic.pdf)** · [Changes from the review drawing](Review.md) · [KiCad project](Control.kicad_pro)

This study uses 267 fitted parts, 181 lands and 7 intentionally open links. The 17 pages include an index. Start with the [watchdog on page 12](../drawings/Control-Schematic.pdf#page=12), [common cutoff on page 13](../drawings/Control-Schematic.pdf#page=13) and [eight outputs on page 14](../drawings/Control-Schematic.pdf#page=14). [LayoutGap.csv](LayoutGap.csv) records discrepancies with the previous PCB. Buying, layout, programming and energized work remain on hold.

The [original electrical map](Blocks.pdf) and its [Inkscape source](Overview.svg) are frozen at the [review baseline](https://github.com/streydog-agent/modular-ups/tree/469d96c). Use their labels to discuss that drawing. The [native reference list](Netlist.csv) and [board terminals](Endpoints.csv) govern this study. **J670 is now a 3.3 V input. Never mate it to the earlier gate supply.**

| Review topic | Records |
|---|---|
| Operation, timeouts and pin reset | [Sequence](Sequence.md), [MCU](MCU.csv), [FPGA](FPGA.csv), [Startup](Startup.csv), [Timers](Timers.csv) |
| Board and field interface | [Boundary](Boundary.md), [Endpoints](Endpoints.csv), [Power](../Power/README.md), [prior pad migration](Migration.csv) |
| Analog and rail assumptions | [Budget](Budget.md), [Supply](Supply.csv), [three-station totals](Reconcile.csv), [courtyard boxes](Size.csv) |
| Native projection | [Pinout](Pinout.csv), [BOM](BOM.csv), [local symbols](Control.kicad_sym), [C2 footprints](C2.pretty), [wire lands](WireHands.pretty) |

The [Pulse sheet](Pulse.kicad_sch) adds an FPGA-timed battery characterization request. A successful pulse leaves the precharged storage connected. [Sequence](Sequence.md) explains when the pilot and followers can request it and what qualifies a release.

## Reproduction

From the repository root use Python with assertions enabled, KiCad CLI 9 and the project footprint libraries. Regenerate only after intentional source edits. The Power side must be current for the reciprocal check.

```sh
python3 -B electronics/Control/check.py --write
python3 -B electronics/Control/check.py --check
python3 -B electronics/Control/check.py --check --full
```

The last command also needs Icarus Verilog and Yosys with MachXO2 support. Run the [system checks](../../docs/handoff.md#reproduction) after either board or the wiring changes. Default logic and the development links keep the outputs disabled. Wire-level simulation and synthesis leave thermal performance, firmware integration and physical timing open.
