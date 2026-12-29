# What one Control board does

Each battery module has a Power board that delivers energy and a Control board that decides when to connect and how much to draw. One station starts the empty bus. A separate key selects the station that sends the shared clock and inverter command. All three modules use identical electronics.

**[Current Control schematic](../drawings/Control-Schematic.pdf)** · [Changes from the review drawing](Review.md) · [KiCad schematic project](Control.kicad_pro) · [Current layout](../../physical/Control/Control.kicad_pcb)

The PCB in this schematic folder belongs to the retired central design. Use [physical/Control](../../physical/Control/README.md) for routing, placement and occupied STEP.

Control uses 267 fitted parts, 181 lands and 7 intentionally open links. The 17 pages include an index. Start with the [watchdog on page 12](../drawings/Control-Schematic.pdf#page=12), [common cutoff on page 13](../drawings/Control-Schematic.pdf#page=13) and [eight outputs on page 14](../drawings/Control-Schematic.pdf#page=14). [LayoutGap.csv](LayoutGap.csv) records discrepancies with the previous PCB. Purchasing, fabrication, programming and powered work remain on hold.

**[Electrical block diagram and component index](Blocks.pdf)** · [Editable Inkscape drawing](Overview.svg) · [Station and wiring guide](../drawings/Station-Blocks.pdf)

[![Power distribution, analog measurements, MCU and FPGA control, watchdog and eight outputs](Overview.svg)](Blocks.pdf)

Follow A for supplies, B for sensing, C for the processors and chain, D for the watchdog and boost, and E for relays and test. Tap a block on the first page to reach its detail. The last two pages index all 455 [references](Netlist.csv) in 37 groups. The [terminal list](Endpoints.csv) covers all 71 board connections. **J670 receives 3.3 V power-good status from U8201 on Power. Never mate it to the earlier gate supply.** The [earlier map](https://github.com/streydog-agent/modular-ups/blob/469d96c/electronics/Control/Blocks.pdf) uses different block numbers.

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
