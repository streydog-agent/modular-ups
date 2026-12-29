# Modular UPS · Three-battery 450 W kit

## Distributed design · Control watchdog study

**[Station block diagrams](electronics/drawings/Station-Blocks.pdf)** · [What changed](electronics/Control/Review.md) · [Control drawing](electronics/drawings/Control-Schematic.pdf) · [Power drawing](electronics/drawings/Power-Schematic.pdf) · [Open questions on #143](https://github.com/streydog-agent/modular-ups/issues/143)

This branch studies the next simplification after [the block diagram review](https://github.com/streydog-agent/modular-ups/tree/469d96c). Each station uses one MCU, one FPGA and one hardware watchdog. Control has 267 fitted positions. Power has 252 including the gate supply. Do not mix versions at J570/J670. The [Control](electronics/Control/Blocks.pdf) and [Power](electronics/Power/Blocks.pdf) maps include the shared watchdog and the gate supply on Power. The schematics remain on engineering hold.

**[Automatic battery characterization](docs/characterization.md)** · **[Two-relay architecture](docs/relay-450.md)** · **[Signed current and ripple](firmware/controls/ripple/README.md)**. Each station has a switched load for one short step during enrollment. A successful step preserves capacitor charge. Actual board layout, ADC integration and the thermal and battery limits remain open. Pause at schematic review.

**[Inverter simplification](electronics/Inverter/Simplification.md) · [Schematics](electronics/drawings/README.md) · [Review #137](https://github.com/streydog-agent/modular-ups/issues/137) · [Roadmap](docs/roadmap.md) · [Handoff](docs/handoff.md) · [Engineering rules](AGENTS.md#current-priority)**

**[Inverter schematic frozen](electronics/Inverter/README.md#schematic-freeze) at `7079565`.** [Power feature review](electronics/Power/Review.md) is superseded by the relay study on [#142](https://github.com/streydog-agent/modular-ups/issues/142). System validation and PCB layout remain open.

The [direct inverter](electronics/Inverter/README.md) takes fused DC from the chain. The farthest station drives the factory remote over S3/S4. S7/S8 carry one passive loop through every latch, the inverter seat, lock and stop. [Trace the circuit](verification/distributed/review/LoadEnable.md) or [review startup](electronics/Control/Sequence.md). The [firmware](https://github.com/streydog-agent/modular-ups/issues/115), pilot timing, contact behavior, fuse selection and load response need verification. [Cost review](https://github.com/streydog-agent/modular-ups/issues/102) follows [full schematic validation](https://github.com/streydog-agent/modular-ups/issues/116).

Three identical stations each contain Power and Control, one MCU and one FPGA. Each station makes its own auxiliary power. A keyed cap selects the clock source and coordinator. The load end provides passive CAN and clock terminations. Add stations only while shut down and with a qualified roster.

| Goal | What still needs proof |
|---|---|
| 450 W continuous AC from three suitable batteries | Pilot startup from a dead bus, one stable regulator, synchronized phases, pack protection and removal under load |
| Below 20 L packed, excluding batteries | Fit the inverter, clamps, cables and case at maximum tolerances |
| USD 1,500–2,000 for one kit | Reprice the complete order including PCB fabrication. The preliminary estimate remains well above target. |

**Engineering hold.** No order, fabrication, programming, assembly or energized operation is approved. [Requirements](docs/requirements.md) · [Proposed interfaces](docs/interfaces.csv) · [Stage decisions](docs/Signoff.csv)

## Distributed schematics

[**Browse all 39 sheets**](electronics/drawings/README.md) · [Power](electronics/drawings/Power-Schematic.pdf) · [Control](electronics/drawings/Control-Schematic.pdf) · [Interconnect](electronics/drawings/Interconnect-Schematic.pdf) · [Inverter](electronics/drawings/Inverter-Schematic.pdf)

Start on [Power page 3](electronics/drawings/Power-Schematic.pdf#page=3), follow [Control page 15](electronics/drawings/Control-Schematic.pdf#page=15) and [the thermal chain on page 6](electronics/drawings/Interconnect-Schematic.pdf#page=6). The [one-sheet inverter](electronics/drawings/Inverter-Schematic.pdf) stays frozen. Earlier harnesses, layouts and firmware are incompatible. Preserve the physical inhibits.

<details>
<summary>Earlier centralized power, startup and board references</summary>

[Archived drawing index](electronics/drawings/archive/README.md) · [Battery station](electronics/drawings/archive/SharedStation-Schematic.pdf) · [Central head](electronics/drawings/archive/SharedHead-Schematic.pdf) · [Board schematics](electronics/drawings/archive/Boards-Schematic.pdf) · [Assembly changes](electronics/distribution/Assembly/README.md)

The six-way shared-rail interface must never mate with the older harness. P4 carries +5 V in place of a return.

### Central startup reference

The first battery powers the controller through the head-only keyed contact. The supervisor establishes the 100 kHz clock and selects a qualified boost stage. The same [Cincon 9–75 V converter](electronics/Carrier/Carrier.kicad_pro) then transfers to the regulated 48 V bus. A second pack can supply the first boost while the first pack remains the sole startup source.

[Sequence and limits](docs/startup.md) · [Handoff plot](verification/start/Transfer.svg) · [Source and fault checks](verification/start/README.md) · [Routed carrier schematic, p. 6](electronics/drawings/archive/Boards-Schematic.pdf#page=6) · [FreeCAD dock](mechanical/Startup.FCStd) · [STEP](mechanical/Startup.step)

[![Controller, carrier and repeatable battery contact](mechanical/views/Startup.png)](mechanical/Startup.md)

### Central power domains

[![Four shared auxiliary rails on a six-way trunk with one common high-current bus return](docs/PowerDomains.svg)](docs/PowerDomains.svg)

[Electrical handoff](electronics/distribution/README.md) · [Design review](docs/design.md#auxiliary-power) · [Sizing and fault limits](verification/shared/README.md) · [Loss cases](electronics/distribution/Failure.csv) · [FreeCAD package review](mechanical/Shared.md)

| Reference design | Open in KiCad 9 | Inspect |
| --- | --- | --- |
| One head | [SharedHead](electronics/distribution/SharedHead/SharedHead.kicad_pro) | [Schematic](electronics/drawings/archive/SharedHead-Schematic.pdf) · [Rail selection and limits](electronics/distribution/SharedHead/README.md) |
| Repeat at each station | [SharedStation](electronics/distribution/SharedStation/SharedStation.kicad_pro) | [Schematic](electronics/drawings/archive/SharedStation-Schematic.pdf) · [Terminal map](electronics/distribution/Pins.csv) |
| Board and interface changes | [Generate the review variant](electronics/distribution/Assembly/) | [Population changes](electronics/distribution/Assembly/Population.csv) · [Supply disposition](verification/shared/Migration.csv) |

The four stages share a failure path. A sustained loss of the head’s 12 V feed can disable every rail, including both protection channels and their monitors. Startup, interruption without control power, isolation, voltage margins, cooling and installation remain open. The new distribution has no routed host.

### Inspect the fuse bay

Each DP2 station has two front-panel fuseholders under a hinged cover. **F501** is on the left at the source end. **F1101** is on the right at the bus tee. A slotted carrier brings each 10 A cartridge out through the front while both boards and the cooler stay in place.

| Closed · [Source.FCStd](mechanical/Source.FCStd) | F501 withdrawn · [Service.FCStd](mechanical/Service.FCStd) |
| --- | --- |
| ![Front of the station with the captive cover below J101](mechanical/views/Front.png) | ![Open cover, left carrier and ceramic cartridge withdrawn, right carrier seated](mechanical/views/Service.png) |

Open [Disconnect.kicad_pro](electronics/interfaces/Disconnect/Disconnect.kicad_pro) in KiCad 9 and select **Fuses** in the sheet tree. The [schematic PDF, p. 6](electronics/drawings/archive/StationInterfaces-Schematic.pdf#page=6) follows the same left-to-right path through J104.1. See the [terminal map](electronics/interfaces/README.md#station-fuses), [access checks](mechanical/reports/FuseAccess.csv) and [selection, cost and fault study](verification/fuses/README.md).

**Cold service only.** The captive screw holds the cover shut. There is no cover interlock. A stopped station can still receive power from the bus, and ZERO_A and ZERO_B miss both outer fuse nodes. [Independent proof of isolation](docs/requirements.md#fuse-service) remains unresolved. Never remove a live fuse.

### Base hardware and mechanical references

Carrier includes the routed wide-input replacement and its separate enable. The other five routed projects remain **inputs** to the review variant. Their original population and the old interface pinouts are superseded for shared power. The base FreeCAD 1.0 assemblies retain earlier cables, K90011 space and regulator allowances. The [shared-rail envelope study](mechanical/Shared.md) derives separate head package and lead gauges from the packed assembly. The return route, connectors and complete harness still need space.

| Board | Copies | Open in KiCad | Purpose |
| --- | ---: | --- | --- |
| Power | 3 | [Power.kicad_pro](electronics/Power/Power.kicad_pro) | [Two-phase boost stage, p. 2](electronics/drawings/archive/Boards-Schematic.pdf#page=2) |
| Control | 3 | [Control.kicad_pro](electronics/Control/Control.kicad_pro) | [Battery sensing and protection, p. 3](electronics/drawings/archive/Boards-Schematic.pdf#page=3) |
| Supervisor | 1 | [Supervisor.kicad_pro](electronics/Supervisor/Supervisor.kicad_pro) | System supervision |
| ClockHead | 1 | [ClockHead.kicad_pro](electronics/ClockHead/ClockHead.kicad_pro) | Master timing reference |
| Carrier | 1 | [Carrier.kicad_pro](electronics/Carrier/Carrier.kicad_pro) | Auxiliary supply carrier |
| Tail | 1 | [Tail.kicad_pro](electronics/Tail/Tail.kicad_pro) | End termination |

[Build the updated poses](mechanical/Startup.md) · [Packed base](mechanical/Packed.FCStd) · [Deployed base](mechanical/Deployed.FCStd) · [Station STEP](mechanical/Source.step) · [Assembly guide](mechanical/README.md) · [Housing models](mechanical/parts/)

</details>

## Review and change the design

* **Design review** · [Findings and open risks](docs/design.md) · [Cooling](verification/thermal/) · [Mounting drawing](electronics/drawings/archive/Power-Mounting.pdf) · [Insertion gauge](verification/review/Gauge.FCStd)
* **Electronics** · [Board guide](electronics/README.md) · [Base board parts](electronics/Parts.csv) · [Base interface parts](electronics/interfaces/Parts.csv) · [Pad map](electronics/Pins.csv) · [Interface schematics](electronics/interfaces/) · [Magnetics pricing](verification/magnetics/)
* **Controls** · [Firmware guide](firmware/README.md) · [Phase timing](firmware/sync/Timing.svg) · [Board connections](firmware/sync/Pairs.csv)
* **Offline checks** · Run `make check` from the repository root. See [tool setup and verification](docs/workflow.md#offline-checks) for the full suite.

Use `main` for integration. The distributed design remains in planning. [Branch workflow and earlier designs](docs/workflow.md) · [GitHub issues](https://github.com/streydog-agent/modular-ups/issues)
