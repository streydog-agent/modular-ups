# Historical electrical drawings

**For the distributed design, open the [current schematic index](../README.md).** These snapshots document the earlier central controller and shared supplies. The current Power and Control projects have changed since these plots. Do not use the older connector assignments or PCB layouts with the distributed station.

| Earlier drawing | Contents |
|---|---|
| [Station supply](SharedStation-Schematic.pdf) and [head supply](SharedHead-Schematic.pdf) | Shared rails and first-position startup |
| [Boards](Boards-Schematic.pdf) | Power p. 2, Control p. 3, Supervisor p. 4, ClockHead p. 5, Carrier p. 6 and Tail p. 7 |
| [Station interfaces](StationInterfaces-Schematic.pdf) | Legacy station, clamps, [fuses](StationInterfaces-Schematic.pdf#page=6) and [auxiliary circuits](StationInterfaces-Schematic.pdf#page=7) |
| [Head interfaces](HeadInterfaces-Schematic.pdf) | Collector, [bus bias](HeadInterfaces-Schematic.pdf#page=4), storage, brake, panel, inverter and metering |
| [Power copper](Power-Copper.pdf), [Control copper](Control-Copper.pdf) and [Power mounting](Power-Mounting.pdf) | Prior PCB and mechanical references |
| [Expansion pod](Pod-Schematic.pdf) | [Pod project](../../interfaces/Pod/Pod.kicad_pro) with zero compact population in the [assembly register](../../interfaces/Assemblies.csv) |

The [centralized snapshot](https://github.com/streydog-agent/modular-ups/tree/26fc20b35c18c2f14d08493c9752dbcb4cdce60b/electronics/drawings) retains the original index and exporter revision. Earlier design investigations remain available via [archive tags](../../../docs/workflow.md#active-branches-and-archived-designs). See the [migration record](../../../verification/shared/Migration.csv) for the earlier supply assignments.
