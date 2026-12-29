# What one Control board does

Each battery module has a Power board that delivers energy and a Control board that decides when to connect and how much to draw. One station starts the empty bus. A separate key selects the station that sends the shared clock and inverter command. All three modules use identical electronics.

[![Control board block diagram](Overview.svg)](Overview.svg)

[Open the schematic](../drawings/Control-Schematic.pdf) · [What changed in C01–C93](Review.md) · [KiCad project](Control.kicad_pro)

The 17 circuit sheets contain **374 fitted parts**, 199 lands and 8 intentionally open links. [LayoutGap.csv](LayoutGap.csv) records discrepancies with the previous PCB. Engineering hold applies to buying, layout, programming and energized work.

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

The last command also needs Icarus Verilog and Yosys with MachXO2 support. Run the [system checks](../../docs/handoff.md#reproduction) after either board or the wiring changes. Default logic and the development links keep the outputs disabled. Wire-level simulation and synthesis leave thermal performance, firmware integration and physical timing open.
