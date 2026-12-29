# C2 · Station Control

One 160 × 70 mm, six-layer board per station. The same assembly serves the keyed source, followers and independent dead-bus pilot. The owner resumed physical design from `7abdb79ac80eb8f229a7bb1286c9587209930d1a`. This is an offline layout review for [#118](https://github.com/streydog-agent/modular-ups/issues/118). **HOLD.** Keep every inhibit and deliberate open. No build, ordering, programming or energization authority.

[KiCad board](Control.kicad_pcb) · [Project](Control.kicad_pro) · [Source schematic](../../electronics/Control/Control.kicad_sch) · [Occupied STEP](Control.step) · [Final review](Review/Final.md) · [Electrical review](Review/Engineering.md)

[![Component-side view](Views/Top.png)](Views/Top.png)

## Assembly and service

* Open the [top assembly map](Views/Assembly.svg) at high zoom for all 459 references, body orientation and board holes. The [contact map](Views/Contacts.svg) indexes 71 joints and 116 probe pads. [Assembly.csv](Assembly.csv) contains package courtyards and height budgets. [Terminals.csv](Terminals.csv) gives the joint positions in local millimetres. [Rear print](Views/Rear.png) carries the full [designator set](References.csv) on the bare face.
* Fit 267 parts on F.Cu. Keep all 181 LAND sites bare for probes or hand connections. The seven crosses mark deliberate opens at JP602, R535, R546, R8619, R31319, R91501 and R91601. Check dots at pin 1 and the front +/− legends against the actual packages and [boundary map](../../electronics/Control/Endpoints.csv). See the [mechanical changes](../../electronics/Control/Packages.md) and [library provenance](Libraries.md).
* Face the [Power row](../Power/Pairs.csv) up, numbered 01…31 left to right on both boards. At u = 35 + 2.8 i, v = 2.5 for i = 0…30, every joint aligns. 01 is **BIAS_OK** at J670. 19+ and 20− are the 18 AWG input pair. 22+/23− and 24+/25− are the two polarity-sensitive shunt pairs. Keep the insulated comb, bend and relief outside the package courtyards. Keep force, switching and coil conductors away from the pickups. The [station interface](../Interface.md) governs retention and gauge.
* Reserve fixture access to SWD TP7301…05, FPGA JTAG TP8310…13, program/status TP8317…19, and both sides of the current filters before fitting the overhead hardware or leads. Printed abbreviations identify signals. The plug and boot assignments come from the [control endpoint register](../../electronics/Control/Endpoints.csv). Fixture clearance, safe isolation and calibration remain open.
* Use the upper-left corner of the outline on F.Cu as zero with u right and v down. The drawing offset is (55, 70) mm. The [STEP origin and transform](Libraries.md#occupied-assembly) give station X = 18 + v, Y = 20 + u, Z = 52.8 at the component seating plane. The maximum package allowance is 4.5 mm of the 5 mm installed allocation. The hand joint budgets are 2.7 mm on 19/20 and 2.2 elsewhere. Include insulation, strain relief, bent leads, tolerance, brackets and deflection separately. Four Ø2.7 mm unplated holes take M2.5 hardware at 4 mm corner insets. Keep a Ø7 mm hardware area clear at each hole.

## Copper and review history

View every [copper layer](layers.py) from the component side. [F.Cu](Views/Front.png) carries the parts, buck loops, pickups and clock pairs. [In1](Views/Return1.png) and [In4](Views/Return2.png) carry PGND. [In2](Views/Logic.png) feeds V3V3_LOCAL. [In3](Views/Bias.png) combines V5_LOCAL, the BUCK_12 belt and signal routes. [B.Cu](Views/Back.png) carries longer signals, SPI, clock feedback and protected exports.

[First connected board](Review/First.md) → [clock and bias](Review/Second.md) → [watchdog and SPI](Review/Third.md) → [final escape, returns and fabrication](Review/Final.md). Matched details cover [CLK_FB](Review/Clock-detail.png), [WD_KICK](Review/Watchdog-detail.png), [SPI](Review/SPI-detail.png), [CMD_FRESH](Review/Grant-detail.png) and [EN_PWM](Review/Enable-detail.png).

## Reproduction

Run from the repository root with full Git history, KiCad 9.0.2 CLI, its system Python bindings, Debian KiCad 9.0.2 footprint libraries, Pillow, NumPy and SciPy. Keep assertions enabled. The STEP solid check uses a separate CadQuery 2.7 environment. The scripts stage native hierarchy and DRC in scratch so that the 17 production sheets retain their source paths and UUIDs. Opening the isolated physical project alone does not load the source hierarchy for parity.

```sh
cd physical/Control
/usr/bin/python3 -B check.py --adverse
/usr/bin/python3 -B layout.py
/usr/bin/python3 -B artwork.py
/usr/bin/python3 -B engineering.py
/usr/bin/python3 -B exposure.py
/usr/bin/python3 -B returns.py
/usr/bin/python3 -B planes.py Control.kicad_pcb --sheet
/usr/bin/python3 -B return_drop.py
python3 -B occupied.py --native --solids
```

[check.py](check.py) verifies the committed board independently of reconstruction. [layout.py](layout.py) rebuilds placement, pours, hand routes, the curated [remaining traces](Tracks.csv) and artwork in scratch, then compares bytes and runs native DRC. The [router](../routing) was used for initial exploration. `--solve` starts a new exploration and omits manual edits in Tracks.csv. Use `--write` only for deliberate updates. To render each face, run `kicad-cli pcb render --quality high --side top --width 3400 --height 1700 --zoom 1.95 --background opaque -o /tmp/control-top.png Control.kicad_pcb` and repeat with `bottom` and a new filename. These views and temporary stencil checks carry no fabrication release.
