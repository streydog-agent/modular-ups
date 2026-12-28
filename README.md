# Modular UPS · Compact three-module system

**Control consolidation branch.** Review [Control on page 3](electronics/drawings/Boards-Schematic.pdf#page=3) with [Power on page 2](electronics/drawings/Boards-Schematic.pdf#page=2), the [58 circuit decisions](electronics/Control/README.md), [starter](electronics/distribution/SharedStation/README.md) and [assembly changes](electronics/distribution/Assembly/README.md). Each battery module has one STM32G474 and one MachXO2. Both PCB layouts and old firmware are incompatible. Return permission, automatic transfer and actual battery interruption remain unproven. Keep all commissioning links open. The following overview describes the main baseline.

**[Start here — AGENTS.md](AGENTS.md#current-priority)** · Use `main` for the compact design. Begin with [#6, bound one hot converter leg's peak current versus pulse duration](https://github.com/streydog-agent/modular-ups/issues/6). [Parallel assignments](AGENTS.md#first-batch) · [Handoff](docs/handoff.md) · [Power decisions](https://github.com/streydog-agent/modular-ups/issues/90)

**Schematics** · [Schematic index and board map](electronics/drawings/README.md) · [Battery station](electronics/drawings/SharedStation-Schematic.pdf) · [Controller](electronics/drawings/SharedHead-Schematic.pdf) · [Six PCB designs](electronics/drawings/Boards-Schematic.pdf)

[Current objectives and evidence](docs/requirements.md#evidence-for-decisions) · [Roadmap](docs/roadmap.md) · [Schematic freeze](https://github.com/streydog-agent/modular-ups/issues/89) · [Architecture review](docs/architecture-review.md) · [Interfaces](docs/interfaces.csv) · [Release decisions](docs/Signoff.csv)

The head has **one converter each for 12 V, 5 V, 3.3 V and 10.5 V** for the entire three-station kit. All three stations keep their battery-specific 48 V boost stage and two boards. There are no separate safety supplies. The new P2 bus negative is permanent. **K90011 is removed.** Both battery contactors still switch both poles.

**Engineering HOLD · 0 units, 0 J.** No procurement, fabrication, assembly, programming, battery connection or power. Keep every inhibit open. The proposed six-way power interface must **never mate with the old harness**. P4 now carries +5 V where the old interface had a return. [Requirements and release status](docs/requirements.md)

## Review the startup design

The first battery powers the controller through the head-only keyed contact. The supervisor establishes the 100 kHz clock and selects a qualified boost stage. The same [Cincon 9–75 V converter](electronics/Carrier/Carrier.kicad_pro) then transfers to the regulated 48 V bus. A second pack can supply the first boost while the first pack remains the sole startup source.

[Sequence and limits](docs/startup.md) · [Handoff plot](verification/start/Transfer.svg) · [Source and fault checks](verification/start/README.md) · [Routed carrier schematic, p. 6](electronics/drawings/Boards-Schematic.pdf#page=6) · [FreeCAD dock](mechanical/Startup.FCStd) · [STEP](mechanical/Startup.step)

[![Controller, carrier and repeatable battery contact](mechanical/views/Startup.png)](mechanical/Startup.md)

## Trace the power domains

[![Four shared auxiliary rails on a six-way trunk with one common high-current bus return](docs/PowerDomains.svg)](docs/PowerDomains.svg)

[Electrical handoff](electronics/distribution/README.md) · [Design review](docs/design.md#auxiliary-power) · [Sizing and fault limits](verification/shared/README.md) · [Loss cases](electronics/distribution/Failure.csv) · [FreeCAD package review](mechanical/Shared.md)

| Current proposal | Open in KiCad 9 | Inspect |
| --- | --- | --- |
| One head | [SharedHead](electronics/distribution/SharedHead/SharedHead.kicad_pro) | [Schematic](electronics/drawings/SharedHead-Schematic.pdf) · [Rail selection and limits](electronics/distribution/SharedHead/README.md) |
| Repeat at each station | [SharedStation](electronics/distribution/SharedStation/SharedStation.kicad_pro) | [Schematic](electronics/drawings/SharedStation-Schematic.pdf) · [Terminal map](electronics/distribution/Pins.csv) |
| Board and interface changes | [Generate the review variant](electronics/distribution/Assembly/) | [Population changes](electronics/distribution/Assembly/Population.csv) · [Supply disposition](verification/shared/Migration.csv) |

The four stages share a failure path. A sustained loss of the head’s 12 V feed can disable every rail, including both protection channels and their monitors. Startup, interruption without control power, isolation, voltage margins, cooling and installation remain open. The new distribution has no routed host.

## Inspect the fuse bay

Each DP2 station has two front-panel fuseholders under a hinged cover. **F501** is on the left at the source end. **F1101** is on the right at the bus tee. A slotted carrier brings each 10 A cartridge out through the front while both boards and the cooler stay in place.

| Closed · [Source.FCStd](mechanical/Source.FCStd) | F501 withdrawn · [Service.FCStd](mechanical/Service.FCStd) |
| --- | --- |
| ![Front of the station with the captive cover below J101](mechanical/views/Front.png) | ![Open cover, left carrier and ceramic cartridge withdrawn, right carrier seated](mechanical/views/Service.png) |

Open [Disconnect.kicad_pro](electronics/interfaces/Disconnect/Disconnect.kicad_pro) in KiCad 9 and select **Fuses** in the sheet tree. The [schematic PDF, p. 6](electronics/drawings/StationInterfaces-Schematic.pdf#page=6) follows the same left-to-right path through J104.1. See the [terminal map](electronics/interfaces/README.md#station-fuses), [access checks](mechanical/reports/FuseAccess.csv) and [selection, cost and fault study](verification/fuses/README.md).

**Cold service only.** The captive screw holds the cover shut. There is no cover interlock. A stopped station can still receive power from the bus, and ZERO_A and ZERO_B miss both outer fuse nodes. [Independent proof of isolation](docs/requirements.md#fuse-service) remains unresolved. Never remove a live fuse.

## Base hardware and mechanical references

Carrier includes the routed wide-input replacement and its separate enable. The other five routed projects remain **inputs** to the review variant. Their original population and the old interface pinouts are superseded for shared power. The base FreeCAD 1.0 assemblies retain earlier cables, K90011 space and regulator allowances. The [shared-rail envelope study](mechanical/Shared.md) derives separate head package and lead gauges from the packed assembly. The return route, connectors and complete harness still need space.

| Board | Copies | Open in KiCad | Purpose |
| --- | ---: | --- | --- |
| Power | 3 | [Power.kicad_pro](electronics/Power/Power.kicad_pro) | [Two-phase boost stage, p. 2](electronics/drawings/Boards-Schematic.pdf#page=2) |
| Control | 3 | [Control.kicad_pro](electronics/Control/Control.kicad_pro) | [Battery sensing and protection, p. 3](electronics/drawings/Boards-Schematic.pdf#page=3) |
| Supervisor | 1 | [Supervisor.kicad_pro](electronics/Supervisor/Supervisor.kicad_pro) | System supervision |
| ClockHead | 1 | [ClockHead.kicad_pro](electronics/ClockHead/ClockHead.kicad_pro) | Master timing reference |
| Carrier | 1 | [Carrier.kicad_pro](electronics/Carrier/Carrier.kicad_pro) | Auxiliary supply carrier |
| Tail | 1 | [Tail.kicad_pro](electronics/Tail/Tail.kicad_pro) | End termination |

[Build the updated poses](mechanical/Startup.md) · [Packed base](mechanical/Packed.FCStd) · [Deployed base](mechanical/Deployed.FCStd) · [Station STEP](mechanical/Source.step) · [Assembly guide](mechanical/README.md) · [Housing models](mechanical/parts/)

## Review and change the design

* **Design review** · [Findings and open risks](docs/design.md) · [Cooling](verification/thermal/) · [Mounting drawing](electronics/drawings/Power-Mounting.pdf) · [Insertion gauge](verification/review/Gauge.FCStd)
* **Electronics** · [Board guide](electronics/README.md) · [Base board parts](electronics/Parts.csv) · [Base interface parts](electronics/interfaces/Parts.csv) · [Pad map](electronics/Pins.csv) · [Interface schematics](electronics/interfaces/) · [Magnetics pricing](verification/magnetics/)
* **Controls** · [Firmware guide](firmware/README.md) · [Phase timing](firmware/sync/Timing.svg) · [Board connections](firmware/sync/Pairs.csv)
* **Offline checks** · Run `make check` from the repository root. See [tool setup and verification](docs/workflow.md#offline-checks) for the full suite.

The merged design on `main` is the engineering baseline. The Power simplifications are still under review. [Branch workflow and earlier designs](docs/workflow.md) · [GitHub issues](https://github.com/streydog-agent/modular-ups/issues)
