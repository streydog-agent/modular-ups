# Modular UPS · Three-battery 450 W kit

[**Kit review**](physical/Review/README.md) · [**Assembly viewer**](physical/Case/Viewer/README.md) · [**Drawings**](electronics/drawings/README.md) · [**User manual**](docs/User-Manual.md)

Three interchangeable battery stations feed one removable MEAN WELL inverter. The design aims to supply **450 W total at 120 V, 60 Hz** from three suitable batteries. Each station has a Power board, a Control board and a fused positive lead. Only batteries travel separately.

**[Engineering HOLD](docs/Signoff.csv) · 0 units and 0 J.** The design is for offline review. No purchase, fabrication, assembly, programming, service or energized operation is authorized. Keep all [inhibit links](physical/Interface.md#ownership-and-milestones) open. They cannot establish electrical isolation.

[![CAD view with the three stations, inverter and dock at left and the removable tray of six covered Mueller clips at right](physical/Case/Views/Split.png)](physical/Case/Views/README.md)

[Deployed](physical/Case/Views/Deployed.png) · [Inside a station](physical/Station/Views/Inside.jpg) · [Tray seated](physical/Case/Views/Packed.png) · [Closed case](physical/Case/Views/Closed.png)

## Open the offline review

Extract the entire `Modular-UPS-450.zip` and open `Modular-UPS-450/Start.html`. The [package guide](physical/Package/README.md) covers the printable manual, checksums, `Boards` and `Drawings`.

For the interactive model, open `Modular-UPS.html` in a browser. Select **Module** to see inside S01, or **Split** for the two levels of the case. Drag to rotate and pinch to zoom. The [still views](physical/Case/Views/README.md) work without 3D graphics.

* [**Complete CAD**](physical/Case/Kit.FCStd) in FreeCAD 1.0. In the first spreadsheet, set B2 to 1 for packed or 5 for deployed with case. [All six settings](physical/Case/README.md#inspect-the-model) · [Packed STEP](physical/Case/Exchange/Packed.step.gz) · [Deployed STEP](physical/Case/Exchange/Deployed.step.gz). Decompress STEP files first.
* **Assembly drawings** · [Station](physical/Station/Assembly.pdf) · [Wiring](physical/Harness/Workshop.pdf) · [Dock and inverter](physical/Load/Assembly.pdf) · [Case](physical/Case/Case.pdf)
* **Fabrication review** · [JLCPCB files and checks](physical/Fabrication/README.md) · [Station sheet metal](physical/Station/Fabrication.pdf) · [Load sheet metal](physical/Load/Fabrication.pdf) · [Case profiles](physical/Case/Flats.csv)
* [**Purchasing**](physical/Purchasing/README.md) · [Material register](physical/Purchasing/Register.csv) · [Missing prices and stock](physical/Purchasing/Gaps.csv) · [Unpriced work](physical/Purchasing/Scopes.csv). The offline package includes `Purchasing.xlsx`.

## What the design shows

**Packed size.** The closed CAD measures 424 × 355 × 126.6 mm. With all [assigned dimensional allowances](physical/Case/Outside.csv) it reaches **19.8114 L** at 427 × 358 × 129.6 mm. At 131 mm high it exceeds 20 L. The loaded, conditioned case still needs measurement.

**Power.** Even the optimistic [three 12 V post example](physical/Review/README.md#450-w-sensitivity-at-three-equal-gross-shares) needs 16.215 A per source. That exceeds the K402 carry point and the inline holder guidance. Three 24 V posts give 8.023 A each under the same assumptions. Neither case qualifies a battery or demonstrates continuous output. The two factory GFCI sockets share the goal. [Installation protection](docs/User-Manual.md#before-installation) remains unresolved.

**Cost.** The 29 December 2026 [partial estimate](physical/Purchasing/README.md#what-the-listed-purchases-cover) covers 200 of 261 articles. Fitted material alone is **USD 2,721.69**, already above the USD 2,000 goal. Buying those articles in the recorded quantities costs USD 5,791.04, largely due to wire reels. Missing prices, short stock and 38 open work or delivery lots, including PCB fabrication and assembly, prevent a complete price.

## Find the current engineering files

**[39 schematic sheets](electronics/drawings/README.md)** · [Station overview](electronics/drawings/Station-Blocks.pdf) · [Power](electronics/drawings/Power-Schematic.pdf) · [Control](electronics/drawings/Control-Schematic.pdf) · [Interconnect](electronics/drawings/Interconnect-Schematic.pdf) · [Inverter](electronics/drawings/Inverter-Schematic.pdf)

Use KiCad 9. The four editable schematic projects are in `electronics/`. The only current routed boards are [Power](physical/Power/Power.kicad_pcb), [Control](physical/Control/Control.kicad_pcb) and [Inverter](physical/Inverter/Inverter.kicad_pcb) in `physical/`. The earlier PCBs in `electronics/` and the assemblies in `mechanical/` are historical test inputs. Never mix them with this design.

[Physical interfaces and open links](physical/Interface.md) · [Electrical contracts](docs/interfaces.csv) · [Controls and startup](electronics/Control/Sequence.md) · [Requirements](docs/requirements.md) · [Handoff and checks](docs/handoff.md) · [Roadmap](docs/roadmap.md) · [Engineering rules](AGENTS.md)
