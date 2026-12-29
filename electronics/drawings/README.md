# Distributed 450 W schematics

**72 sheets in four searchable KiCad PDFs.** The three multi-page drawings have clickable maps on page 1. Download the file to use the sheet links and component bookmarks if the GitHub preview does not support them.

| Review set | Sheets | Inside | KiCad source |
|---|---:|---|---|
| [C1 · Power](Power-Schematic.pdf) | 24 | Battery input, startup, dual-phase boost, disconnects and bus export | [Power](../Power/Power.kicad_sch) |
| [C2 · Control](Control-Schematic.pdf) | 30 | MCU, FPGA, local supplies, current sensing and shutdown | [Control](../Control/Control.kicad_sch) |
| [C3 · Interconnect](Interconnect-Schematic.pdf) | 17 | Board wiring, battery clamps, fuses, station chain and passive key | [Interconnect](../Interconnect/Interconnect.kicad_sch) |
| [C4 · Inverter](Inverter-Schematic.pdf) · [Frozen](../Inverter/README.md#schematic-freeze) | 1 | Fused DC feed, factory remote, end resistors, interlock and protected cord | [Inverter](../Inverter/Inverter.kicad_sch) |

Power and Control repeat in each of the three stations. Interconnect describes wiring and the end cap. The inverter module serves the chain. The [centralized drawings and previous PCB plots](archive/README.md) are historical references.

## Follow a circuit

| Question | Pages to open in order |
|---|---|
| How does power reach the bus? | [Battery leads · C3 p. 4](Interconnect-Schematic.pdf#page=4) → [disconnects · C1 p. 10](Power-Schematic.pdf#page=10) → [LM5170-Q1 · C1 p. 11](Power-Schematic.pdf#page=11) → [export · C1 p. 14](Power-Schematic.pdf#page=14) → [bus trunk · C3 p. 10](Interconnect-Schematic.pdf#page=10) |
| How does a station start? | [Wake circuit · C1 p. 3](Power-Schematic.pdf#page=3) → [auxiliary input · C1 p. 9](Power-Schematic.pdf#page=9) → [local conversion · C2 p. 5](Control-Schematic.pdf#page=5) → [start sequence · C2 p. 19](Control-Schematic.pdf#page=19) |
| Who generates and distributes the clock? | [MCU · C2 p. 2](Control-Schematic.pdf#page=2) → [FPGA · C2 p. 3](Control-Schematic.pdf#page=3) → [role detection · C2 p. 11](Control-Schematic.pdf#page=11) → [clock wiring · C3 p. 11](Interconnect-Schematic.pdf#page=11) → [passive key · C3 p. 17](Interconnect-Schematic.pdf#page=17) |
| Where are the current limits and fuses? | [Battery sensing · C1 p. 5](Power-Schematic.pdf#page=5) → [current shunts · C2 p. 8](Control-Schematic.pdf#page=8) → [trip circuit · C2 p. 9](Control-Schematic.pdf#page=9) → [external fuses · C3 p. 9](Interconnect-Schematic.pdf#page=9) |
| How does the master allow AC? | [Master criteria](../../verification/distributed/review/Master.md) → [load drive and interlock · C2 p. 14](Control-Schematic.pdf#page=14) → [trunk · C3 p. 10](Interconnect-Schematic.pdf#page=10) → [U9122 and J402 · C4 p. 1](Inverter-Schematic.pdf) |
| Where are the latch and stop contacts? | [JA9105 and JB9105 · C3 p. 10](Interconnect-Schematic.pdf#page=10) → [seat, lock, stop and R9115 · C4 p. 1](Inverter-Schematic.pdf) → [U9012 · C2 p. 14](Control-Schematic.pdf#page=14) |

## Drawing status

**Offline review on `study/inverter-simplification`.** The [contact table](../Interconnect/Seats.csv) supersedes the old RUN and separate dock assignments. [Power](../Power/README.md) retains the existing pilot timer. The [charging cases](../Interconnect/Pilot.csv) show why it needs review with this load. Older layouts, session formats and mating assemblies are incompatible. [Engineering hold](../../docs/Signoff.csv) remains in effect.
