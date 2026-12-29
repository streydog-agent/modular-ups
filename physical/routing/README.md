# Signal routing helper

KiCad 9's Python module, a C++17 compiler and the standard footprint library are needed. Run `/usr/bin/python3 -B physical/routing/smoke.py` to try a crossing and a supply rail on a temporary board. An enclosing obstacle must reject the final case. The fixture checks KiCad connectivity and clearances, and via stand-off from the pad opening.

Use this module with a *placed* PCB. Route switch loops, high currents, sense pairs, impedance-controlled signals and local decoupling explicitly. Reserve all corridors, mounting areas and nonrectangular outlines. The algorithm handles the remaining low-current nets. It does not infer sensitive nets, power capacity or planes from the schematic.

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path('physical/routing').resolve()))
from router import Routing, rect, pcb

board = pcb.LoadBoard('placed.kicad_pcb')
route = Routing(board, 160, 70, origin=(0, 0),
                layers=('F.Cu', 'B.Cu', 'In2.Cu', 'In3.Cu'),
                pitch=.10, width=.20, clearance=.20,
                via=(.60, .30), via_mask=.20, edge=.50)
route.plane('PGND', rect(.6, .6, 159.4, 69.4))
route.plane('V3V3', rect(30, 2, 120, 60))
route.plane('V3V3', rect(65, 13, 72, 16), cut=True)
route.rule('V3V3', width=.25, priority=5)
route.block(rect(0, 0, 9, 9))
route.block(rect(20, 30, 60, 40), layers=('F.Cu',), vias=True, net='V12')
route.connect('/Sense/FB', ['R2.2', 'U1.4', (24, 12, 'F.Cu')], ordered=True)
route.remaining(exclude={'V12', 'SW1'})
rows = route.run('/tmp/private-routing-work', rounds=75, polish=2)
```

- All coordinates are millimetres as viewed from the component side, relative to the upper-left corner (`origin` in KiCad board coordinates), x right and y down. A pin is `Reference.PadNumber` in the native KiCad numbering. B.Cu uses the same board coordinates. The station’s 31 Power-to-Control wire assignments follow [the pairing table](../../docs/relay-pairs.csv) in file order on both boards, with local pad centres at **x = 35 + 2.8 i**, **y = 2.5**, i = 0…30. Do not reverse the order on the underside.
- On a four-layer board with two solid planes, pass `layers=('F.Cu','B.Cu')`. For other stackups, include only layers available for signal routing. Through vias span *every* layer. Fixed copper pads, tracks and vias present at export are obstacles. Create the actual KiCad zones separately. `plane` declares legal via targets. Its polygons are shrunk by one via radius by default. Later `cut=True` polygons exclude holes. `block` protects fixed zone shapes and keepouts. Forbid all vias under a shape with `layers=()`. Only right-angle rotations of footprints and straight tracks are supported. Explicitly block special or enlarged mask apertures.
- Use exact native net names. Clearance between nets is the larger applicable value. Per-net `layers`, `priority`, `width`, `clearance`, `turn_cost` and `via_cost` are available through `rule`. Higher priorities go first. Costs for turns and vias are measured in equivalent mm of routed length. Grid nodes are snapped to the nearest pitch, so refine from .10 to .05 mm for tight escapes. Every width/clearance combination adds a raster on each routing layer. Prefer a small set of deliberate widths.
- A `connect` group routes only the pins listed for the net and excludes that net from `remaining`. Repeated calls create independent groups. If `to_plane` is true (default for declared planes), each pin finds a via in the plane polygon or joins a nearby connection within its group. Otherwise, each group is a tree. Use `ordered=True` to specify its root and branch sequence. A through-hole on several layers allows a change of layer on that pin. The solver uses negotiated congestion, then reroutes under hard constraints and tries lower-bend straight/45° splices. This is a heuristic. Review the artwork before accepting any result.
- Work directories contain a private executable, route.in, route.nets (integer to native name map), route.log and route.out. Solver exit 1 means unresolved congestion and 2 means a blocked endpoint or path. A failed solve does not alter the board. Never import partial files from a failed run. Refill KiCad zones on a saved and reloaded board with the project rules in place. Run KiCad DRC with all track errors, inspect zone necks, check solder openings against drills, and compare every pad and component to a fresh native netlist before treating a route as connected.
