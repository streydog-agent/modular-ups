# Modular UPS · DP2 · Direct-mounted inductors

DP2 mounts both inductors on the underside of the Power board. The modeled parts fit at nominal dimensions. At a 35 °C inlet, the floor under the windings exceeds the 60 °C limit in the shared 450 W AC trial.

**Engineering HOLD · 0 units, 0 J.** Keep JP602, R535, R546, R8405 and R8408 open. No purchasing, fabrication, assembly, programming, battery connection or power. [Requirements and release status](docs/requirements.md)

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

[One station](mechanical/Source.FCStd) · [Packed kit](mechanical/Packed.FCStd) · [Deployed kit](mechanical/Deployed.FCStd) · [Station STEP](mechanical/Source.step) · [Assembly guide](mechanical/README.md) · [Housing models](mechanical/parts/)

![Cutaway of one DP2 station showing the two boards and winding supports](mechanical/views/Station.png)

## Review and change the design

* **Design review** · [Findings and open risks](docs/design.md) · [Cooling](verification/thermal/) · [Mounting drawing](electronics/drawings/Power-Mounting.pdf) · [Insertion gauge](verification/review/Gauge.FCStd)
* **Electronics** · [Board guide](electronics/README.md) · [Station parts](electronics/Parts.csv) · [Pad map](electronics/Pins.csv) · [Interface schematics](electronics/interfaces/) · [Component pricing](verification/magnetics/)
* **Controls** · [Firmware guide](firmware/README.md) · [Phase timing](firmware/sync/Timing.svg) · [Board connections](firmware/sync/Pairs.csv)
* **Offline checks** · Run `make check` from the repository root. See [tool setup and verification](docs/workflow.md#offline-checks) for the full suite.

[DP1 baseline](https://github.com/streydog-agent/modular-ups/tree/design/dp1) · [Compare DP1 → DP2](https://github.com/streydog-agent/modular-ups/compare/design%2Fdp1...design%2Fdp2) · [Git workflow and earlier records](docs/workflow.md) · [GitHub issues](https://github.com/streydog-agent/modular-ups/issues)
