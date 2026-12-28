# Distributed 450 W schematics

**118 sheets in four searchable KiCad PDFs.** Open page 1 of each PDF for its clickable sheet map. Download the file to use the sheet links and component bookmarks if the GitHub preview does not support them.

| Review set | Sheets | Inside | KiCad source |
|---|---:|---|---|
| [C1 · Power](Power-Schematic.pdf) | 24 | Battery input, startup, dual-phase boost, disconnects and bus export | [Power](../Power/Power.kicad_sch) |
| [C2 · Control](Control-Schematic.pdf) | 33 | MCU, FPGA, local supplies, current sensing and shutdown | [Control](../Control/Control.kicad_sch) |
| [C3 · Interconnect](Interconnect-Schematic.pdf) | 17 | Board wiring, battery clamps, fuses, station chain and passive key | [Interconnect](../Interconnect/Interconnect.kicad_sch) |
| [C4 · Inverter](Inverter-Schematic.pdf) | 44 | DC storage, precharge, load-end controller, inverter and protected AC outlet | [Inverter](../Inverter/Inverter.kicad_sch) |

Power and Control repeat in each of the three stations. Interconnect describes wiring and the end cap. The inverter module serves the chain. The [centralized drawings and previous PCB plots](archive/README.md) are historical references.

## Follow a circuit

| Question | Pages to open in order |
|---|---|
| How does power reach the bus? | [Battery leads · C3 p. 4](Interconnect-Schematic.pdf#page=4) → [disconnects · C1 p. 10](Power-Schematic.pdf#page=10) → [LM5170-Q1 · C1 p. 11](Power-Schematic.pdf#page=11) → [export · C1 p. 14](Power-Schematic.pdf#page=14) → [bus trunk · C3 p. 10](Interconnect-Schematic.pdf#page=10) |
| How does a station start? | [Wake circuit · C1 p. 3](Power-Schematic.pdf#page=3) → [auxiliary input · C1 p. 9](Power-Schematic.pdf#page=9) → [local conversion · C2 p. 5](Control-Schematic.pdf#page=5) → [start sequence · C2 p. 19](Control-Schematic.pdf#page=19) |
| Who generates and distributes the clock? | [MCU · C2 p. 2](Control-Schematic.pdf#page=2) → [FPGA · C2 p. 3](Control-Schematic.pdf#page=3) → [role detection · C2 p. 11](Control-Schematic.pdf#page=11) → [clock wiring · C3 p. 11](Interconnect-Schematic.pdf#page=11) → [passive key · C3 p. 17](Interconnect-Schematic.pdf#page=17) |
| Where are the current limits and fuses? | [Battery sensing · C1 p. 5](Power-Schematic.pdf#page=5) → [current shunts · C2 p. 8](Control-Schematic.pdf#page=8) → [trip circuit · C2 p. 9](Control-Schematic.pdf#page=9) → [external fuses · C3 p. 9](Interconnect-Schematic.pdf#page=9) |
| Where does the inverter connect? | [Capacitor bank · C4 p. 3](Inverter-Schematic.pdf#page=3) → [DC dock · p. 19](Inverter-Schematic.pdf#page=19) → [precharge · p. 27](Inverter-Schematic.pdf#page=27) → [inverter and breaker · p. 29](Inverter-Schematic.pdf#page=29) → [outlet · p. 42](Inverter-Schematic.pdf#page=42) |

## Drawing status

These are **review drafts** on `study/inverter-simplification`. The [inverter study](../Inverter/Simplification.md) changes pages 15, 17, 26, 30, 36 and 37. The guarded AC branch and six capacitors remain in the drawing. The other three PDFs match the [paused checkpoint](../../docs/handoff.md) on `design/distributed-450` at `4054632`. Earlier PCB layouts do not match these schematics. [Engineering hold](../../docs/Signoff.csv) remains in effect.

## Reproduce the PDFs

From the repository root with KiCad CLI 9.0.2 and PyMuPDF 1.26.6, run the [exporter](../../tools/schematics.py) on the four registered projects. It plots disposable copies and preserves KiCad navigation. The check compares page identities, text, geometry, rendered wiring, links and bookmarks with fresh plots. Historical PDFs stay in the archive.

~~~sh
python3 -B tools/schematics.py --write
python3 -B tools/schematics.py --check
make layout
~~~
