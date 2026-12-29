# Distributed 450 W schematics

**52 searchable sheets in four KiCad PDFs.** Open the PDFs in a viewer with bookmarks to move between sheets. The page 1 indexes have links. Each of the three stations repeats Power and Control. Interconnect is the harness and mechanical contact drawing. Only the inverter schematic is frozen.

| Drawing | Pages | Inspect first | Native source |
|---|---:|---|---|
| [Power](Power-Schematic.pdf) | 9 | [Live-bus precharge and K501](Power-Schematic.pdf#page=6) | [KiCad](../Power/Power.kicad_sch) |
| [Control](Control-Schematic.pdf) | 28 | [Signed shunt amplifiers](Control-Schematic.pdf#page=8) | [KiCad](../Control/Control.kicad_sch) |
| [Interconnect](Interconnect-Schematic.pdf) | 14 | [START and pilot](Interconnect-Schematic.pdf#page=6) | [KiCad](../Interconnect/Interconnect.kicad_sch) |
| [Inverter](Inverter-Schematic.pdf) | 1 | [Direct fused feed and remote](../Inverter/README.md#schematic-freeze) | [KiCad](../Inverter/Inverter.kicad_sch) |

## Follow a circuit

| Function | Drawing and page |
|---|---|
| F101, battery current and local power | Interconnect 4–6, Power 2, Control 2 and 8. Check PB9 hold and the two independently fused taps. |
| [Automatic characterization](../../docs/characterization.md) | [Power 3](Power-Schematic.pdf#page=3), [Control 20](Control-Schematic.pdf#page=20) and Interconnect 3 and 6. R415 and Q415 load the battery. TS415 opens the thermal loop. |
| Battery-side precharge | Power 3 and 7–8, Control 17–22. Q90007/8 and R414 span K402. |
| Dual-phase conversion and storage | Power 4–5, Control 3, 6–10 and 28. |
| Joining a live bus | Power 6–9, Control 8–10 and 17–22, Interconnect 2–3 and 8. Trace R502 through the contact and resistor paths. |
| Master and load end | Control 11–16 and 23–28, Interconnect 7 and 9–14, Inverter 1. |

## Drawing status

Read the [sequence](../Control/Sequence.md), [limits](../Power/Limits.md), [wire map](../Interconnect/README.md) and [release holds](../../docs/Signoff.csv). These sheets supersede the station portion of the [former 72-page set](https://github.com/streydog-agent/modular-ups/tree/b539b03/electronics/drawings). The physical boards and [centralized archive](archive/README.md) cannot build this station. Keep all physical inhibits open.

Use `python3 -B tools/schematics.py --check` from the repository root to compare exported text, bookmarks, rendered pages, links and sheet identity against the native sources.
