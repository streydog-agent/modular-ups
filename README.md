# Modular UPS · Field-replaceable fuses

Each DP2 station has two front-panel fuseholders under a hinged cover. **F501** is on the left at the source end. **F1101** is on the right at the bus tee. A slotted carrier brings each 10 A cartridge out through the front while both boards and the cooler stay in place.

**Engineering HOLD · 0 units, 0 J.** Keep JP602, R535, R546, R8405 and R8408 open. No purchasing, fabrication, assembly, programming, battery connection or power. [Requirements and release status](docs/requirements.md)

## Inspect the fuse bay

| Closed · [Source.FCStd](mechanical/Source.FCStd) | F501 withdrawn · [Service.FCStd](mechanical/Service.FCStd) |
| --- | --- |
| ![Front of the station with the captive cover below J101](mechanical/views/Front.png) | ![Open cover, left carrier and ceramic cartridge withdrawn, right carrier seated](mechanical/views/Service.png) |

Open [Disconnect.kicad_pro](electronics/interfaces/Disconnect/Disconnect.kicad_pro) in KiCad 9 and select **Fuses** in the sheet tree. The [schematic PDF](electronics/drawings/Fuse-Schematic.pdf) follows the same left-to-right path through J104.1. See the [terminal map](electronics/interfaces/README.md#station-fuses), [access checks](mechanical/reports/FuseAccess.csv) and [selection, cost and fault study](verification/fuses/README.md).

**Cold service only.** The captive screw holds the cover shut. There is no cover interlock. A stopped station can still receive power from the bus, and ZERO_A and ZERO_B miss both outer fuse nodes. [Independent proof of isolation](docs/requirements.md#fuse-service) remains unresolved. Never remove a live fuse.

## Open the hardware

Three independent battery stations share a nominal 48 V bus. Each station uses the same Power and Control boards. The head and coded tail are shared. Open the projects in KiCad 9 and the assemblies in FreeCAD 1.0.

| Board | Copies | Open in KiCad | Purpose |
| --- | ---: | --- | --- |
| Power | 3 | [Power.kicad_pro](electronics/Power/Power.kicad_pro) | [Two-phase boost stage](electronics/drawings/Power-Schematic.pdf) |
| Control | 3 | [Control.kicad_pro](electronics/Control/Control.kicad_pro) | [Battery sensing and protection](electronics/drawings/Control-Schematic.pdf) |
| Supervisor | 1 | [Supervisor.kicad_pro](electronics/Supervisor/Supervisor.kicad_pro) | System supervision |
| ClockHead | 1 | [ClockHead.kicad_pro](electronics/ClockHead/ClockHead.kicad_pro) | Master timing reference |
| Carrier | 1 | [Carrier.kicad_pro](electronics/Carrier/Carrier.kicad_pro) | Auxiliary supply carrier |
| Tail | 1 | [Tail.kicad_pro](electronics/Tail/Tail.kicad_pro) | End termination |

[Packed kit](mechanical/Packed.FCStd) · [Deployed kit](mechanical/Deployed.FCStd) · [Station STEP](mechanical/Source.step) · [Assembly guide](mechanical/README.md) · [Housing models](mechanical/parts/)

## Review and change the design

* **Design review** · [Findings and open risks](docs/design.md) · [Cooling](verification/thermal/) · [Mounting drawing](electronics/drawings/Power-Mounting.pdf) · [Insertion gauge](verification/review/Gauge.FCStd)
* **Electronics** · [Board guide](electronics/README.md) · [Board parts](electronics/Parts.csv) · [Interface parts](electronics/interfaces/Parts.csv) · [Pad map](electronics/Pins.csv) · [Interface schematics](electronics/interfaces/) · [Magnetics pricing](verification/magnetics/)
* **Controls** · [Firmware guide](firmware/README.md) · [Phase timing](firmware/sync/Timing.svg) · [Board connections](firmware/sync/Pairs.csv)
* **Offline checks** · Run `make check` from the repository root. See [tool setup and verification](docs/workflow.md#offline-checks) for the full suite.

This study is on `design/field-fuses`, based on `main` at `8a58681`. [Branch workflow and earlier designs](docs/workflow.md) · [GitHub issues](https://github.com/streydog-agent/modular-ups/issues)
