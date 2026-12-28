# Schematic library

**Control and Power review · Engineering hold** · [Review order](../../AGENTS.md#current-priority)

44 schematic sheets in 28 native projects. Five review volumes and one archived expansion study. All sheets appear once. Cover pages are extra. Read [Power on page 2](Boards-Schematic.pdf#page=2) with the [branch selection](../Power/README.md). Compare [Control on page 3](Boards-Schematic.pdf#page=3) with [its endpoint register](../Control/Endpoints.csv). Prior Bridge and Sense variants remain in Git at d6ce2fb. The Station interface still has unimplemented permissions. The existing routed files still lack new protection and measurement circuits. See the [architecture review](../../docs/architecture-review.md) and [head allocation](../head/Allocation.md).

## Start with the shared circuits

| PDF | Purpose | Source |
|---|---|---|
| [Battery station](SharedStation-Schematic.pdf) · 4 sheets | Shared supply connections and first-position startup. Read alongside Power and Control. | [SharedStation](../distribution/SharedStation/SharedStation.kicad_pro) |
| [Controller](SharedHead-Schematic.pdf) · 9 sheets | Head supply selection, converter and regulator circuitry. Read alongside the controller boards. | [SharedHead](../distribution/SharedHead/SharedHead.kicad_pro) |

These two hierarchies change connections and parts across existing hosts. They do not each add a board. For a physical design use the [assembly handoff](../distribution/Assembly/README.md), [population changes](../distribution/Assembly/Population.csv) and [terminal map](../distribution/Pins.csv). Count Carrier U2501 and head U91001 once. Older harnesses put a return on P4 where the new connector has +5 V. Never mate them.

## Six routed PCB designs

The [board volume](Boards-Schematic.pdf) contains six **schematics**. Power and Control have advanced beyond the routed PCB. The three-station baseline repeats two designs three times and uses four singletons, for **ten board instances**. This is a starting inventory. Unplaced controller, protection and interface electronics still need assignment. It is not a complete fabrication count.

| PDF page | KiCad | Location | Copies |
|---|---|---|---:|
| [2](Boards-Schematic.pdf#page=2) | [Power](../Power/Power.kicad_pro) | Dual-phase boost and energy storage | 3 |
| [3](Boards-Schematic.pdf#page=3) | [Control](../Control/Control.kicad_pro) | Battery isolation, monitoring and control | 3 |
| [4](Boards-Schematic.pdf#page=4) | [Supervisor](../Supervisor/Supervisor.kicad_pro) | Head processor and control | 1 |
| [5](Boards-Schematic.pdf#page=5) | [ClockHead](../ClockHead/ClockHead.kicad_pro) | Head synchronization | 1 |
| [6](Boards-Schematic.pdf#page=6) | [Carrier](../Carrier/Carrier.kicad_pro) | Head auxiliary power module | 1 |
| [7](Boards-Schematic.pdf#page=7) | [Tail](../Tail/Tail.kicad_pro) | Far-end terminations and identification | 1 |

**Consolidation priority.** Maintain two boards in each identical station. Before creating new controller cards, try placing ClockHead on Supervisor while preserving isolated drive, timing, termination and launch geometry. Evaluate the Carrier on the head power substrate against heat, insulation and current paths. The Tail terminates the far end and stays there. These are layout decisions still to prove. No copper was changed by publishing these books.

## Interface references

The [interface projects](../interfaces/README.md) separate functional responsibilities such as a relay, a cable or an analog monitor. They have no board files. Individual sheet identity, pins and hierarchy stay with their parent project. Download the PDF for bookmarks and clickable contents when the web preview cannot jump to a page.

| Volume | Pages in PDF order |
|---|---|
| [Station and clamps](StationInterfaces-Schematic.pdf) | 2 Front · 3 Raw · 4 Station · 5 Disconnect · [6 Fuses](StationInterfaces-Schematic.pdf#page=6) · 7 Auxiliary · 8 Tee · 9 Cooling · 10 FanBias · 11 Cutoff · 12 SourceZero · 13 JawP · 14 JawN |
| [Head and inverter](HeadInterfaces-Schematic.pdf) | 2 Collector · 3 HeadBias · 4 BusBias · 5 Bank · 6 Brake · 7 Loops · 8 Panel · 9 Guardian · 10 Inverter · 11 Meter · 12 HeadZero |

## Archive and reproduction

The [archive](archive/README.md) identifies the unused Pod and superseded supply drawings. The three other plots in this folder show [Power copper](Power-Copper.pdf), [Control copper](Control-Copper.pdf) and [mounting](Power-Mounting.pdf).

Use KiCad CLI 9.0.2 and Python with PyMuPDF 1.26.6, from the repository root. The [exporter](../../tools/schematics.py) works on disposable copies. It checks every project, title-block filename and child sheet. A fresh comparison checks ordered text, page geometry, rendered content, links and bookmarks, ignoring timestamps. Inspect new project assignments before updating the volume list.

~~~sh
python3 -B tools/schematics.py --write
python3 -B tools/schematics.py --check
make layout
~~~

The exports describe exactly this checkout. They establish drawing coverage only. No fabrication, programming or power permission follows.
