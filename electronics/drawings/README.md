# Distributed 450 W schematics

**[Start with one station](Station-Blocks.pdf)** · [Control map](../Control/Blocks.pdf) · [Power map](../Power/Blocks.pdf)

The first four portrait pages show battery current, local supplies, the watchdog and chain signaling. Pages 5 and 6 trace all [31 board pairs](../../docs/relay-pairs.csv). Tap either terminal to jump to that board's detail. The Control and Power maps follow with searchable component indexes. Use the Station / Home link above a map to return. Each board has its own block numbers. References to schematic pages use the original KiCad numbering below.

**39 searchable sheets in four KiCad PDFs.** Open the PDFs in a viewer with bookmarks to move between sheets. The page 1 indexes have links. Each of the three stations repeats Power and Control. Interconnect is the harness and mechanical contact drawing. Only the inverter schematic is frozen.

| Drawing | Pages | Inspect first | Native source |
|---|---:|---|---|
| [Power](Power-Schematic.pdf) | 10 | [Gate bias](Power-Schematic.pdf#page=10) · [Live-bus precharge and K501](Power-Schematic.pdf#page=6) | [KiCad](../Power/Power.kicad_sch) |
| [Control](Control-Schematic.pdf) | 17 | [Watchdog](Control-Schematic.pdf#page=12) · [Current sensors](Control-Schematic.pdf#page=7) | [KiCad](../Control/Control.kicad_sch) |
| [Interconnect](Interconnect-Schematic.pdf) | 11 | [START and pilot](Interconnect-Schematic.pdf#page=6) | [KiCad](../Interconnect/Interconnect.kicad_sch) |
| [Inverter](Inverter-Schematic.pdf) | 1 | [Direct fused feed and remote](../Inverter/README.md#schematic-freeze) | [KiCad](../Inverter/Inverter.kicad_sch) |

## Follow a circuit

| Function | Drawing and page |
|---|---|
| F101, battery current and local power | Interconnect 4–6, Power 2, Control 2 and 7. Check PB9 hold and the two independently fused taps. |
| [Automatic characterization](../../docs/characterization.md) | [Power 3](Power-Schematic.pdf#page=3), [Control 15](Control-Schematic.pdf#page=15) and Interconnect 3 and 6. R415 and Q415 load the battery. TS415 opens the thermal loop. |
| Battery-side precharge | Power 3 and 7–8, Control 13–16. Q90007/8 and R414 span K402. |
| Dual-phase conversion and storage | Power 4–5, Control 3–9 and 16. |
| Joining a live bus | Power 6–9, Control 7–9 and 13–16, Interconnect 2–3 and 8. Trace R502 through the contact and resistor paths. |
| Master and load end | Control 10–15, Interconnect 7 and 9–11, Inverter 1. |
| Fan, temperature and manual stop | Control 5, 12–13 and 17, Interconnect 5–7. |

## Drawing status

The maps follow [the 10 V LDO schematics](https://github.com/streydog-agent/modular-ups/tree/2f58982/electronics). See [Power F on page 7](../Power/Blocks.pdf#page=7) for the regulator and [Control A on page 2](../Control/Blocks.pdf#page=2) for the receiver. U8201 sends power good as BIAS_OK from J570 to J670. Do not connect an older board to either end. The pre-change [Control](https://github.com/streydog-agent/modular-ups/blob/469d96c/electronics/Control/Blocks.pdf) and [Power](https://github.com/streydog-agent/modular-ups/blob/469d96c/electronics/Power/Blocks.pdf) maps remain in Git history.

Read the [sequence](../Control/Sequence.md), [limits](../Power/Limits.md), [wire map](../Interconnect/README.md) and [release holds](../../docs/Signoff.csv). These sheets supersede the station portion of the [former 72-page set](https://github.com/streydog-agent/modular-ups/tree/b539b03/electronics/drawings). The physical boards and [centralized archive](archive/README.md) cannot build this station. Keep all physical inhibits open.

Use `python3 -B tools/schematics.py --check` from the repository root to compare exported text, bookmarks, rendered pages, links and sheet identity against the native sources.
