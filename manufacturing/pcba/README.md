# PCBA-01 · Routed electronics for the compact kit

**Review hold. No order, fabrication, stencil cutting, assembly, hardware connection, programming or power.** The six routed designs give ten PCB instances in the compact study. They leave the I1 off-board electronics and their physical hosts unresolved. The 450 W appliance is an external assembly. Nothing here qualifies an operating point, an instrument build or an extra station.

Open the [offline atlas](../../compact-atlas/index.html) from an extracted checkout. Find a component or net, select a numbered pad, then choose a copper layer. For a bench print use the drawing below. Its first page shows the profile and drill map, the next two pages show front and reflected rear assembly, and the remaining pages show each copper layer in front projection. The [open-link and thermal land detail](Stencil.pdf) is common to all six projects.

| Native project | Design | Compact boards | Fitted per card | Open sites | Prints | Assembly data | X2 and NC |
|---|---|---:|---:|---:|---|---|---|
| [Power](../../consolidation/source-integration/Power/Power.kicad_pro) | R1 | 3 | 102 | 0 | [Drawing](HOLD/Power/Drawing.pdf) · [Schematic](HOLD/Power/Schematic.pdf) | [BOM](HOLD/Power/Assembly.csv) · [Pads](HOLD/Power/Pads.csv) | [Files](HOLD/Power/cam/) |
| [Control](../../consolidation/source-integration/Control/Control.kicad_pro) | R1 | 3 | 245 | 5 | [Drawing](HOLD/Control/Drawing.pdf) · [Schematic](HOLD/Control/Schematic.pdf) | [BOM](HOLD/Control/Assembly.csv) · [Pads](HOLD/Control/Pads.csv) | [Files](HOLD/Control/cam/) |
| [Supervisor](../../consolidation/controller/Supervisor.kicad_pro) | R0 | 1 | 191 | 10 | [Drawing](HOLD/Supervisor/Drawing.pdf) · [Schematic](HOLD/Supervisor/Schematic.pdf) | [BOM](HOLD/Supervisor/Assembly.csv) · [Pads](HOLD/Supervisor/Pads.csv) | [Files](HOLD/Supervisor/cam/) |
| [ClockHead](../../consolidation/head/ClockHead.kicad_pro) | S18 front ECO | 1 | 12 | 0 | [Drawing](HOLD/ClockHead/Drawing.pdf) · [Schematic](HOLD/ClockHead/Schematic.pdf) | [BOM](HOLD/ClockHead/Assembly.csv) · [Pads](HOLD/ClockHead/Pads.csv) | [Files](HOLD/ClockHead/cam/) |
| [Carrier](../../consolidation/interfaces/Carrier/Carrier.kicad_pro) | I1 | 1 | 1 | 1 | [Drawing](HOLD/Carrier/Drawing.pdf) · [Schematic](HOLD/Carrier/Schematic.pdf) | [BOM](HOLD/Carrier/Assembly.csv) · [Pads](HOLD/Carrier/Pads.csv) | [Files](HOLD/Carrier/cam/) |
| [Tail](../../consolidation/tail/Tail.kicad_pro) | L3.2 combined | 1 | 4 | 0 | [Drawing](HOLD/Tail/Drawing.pdf) · [Schematic](HOLD/Tail/Schematic.pdf) | [BOM](HOLD/Tail/Assembly.csv) · [Pads](HOLD/Tail/Pads.csv) | [Files](HOLD/Tail/cam/) |

The selected pair is R1 in source-integration, one Power plus one Control at each of S01, S02 and S03. Replace historical source pairs wholesale. Exclude rear ClockHead, separate ClockTail/Service, Field and unplaced I1 partitions from routed-board counts. Review [interface ownership](../../consolidation/interfaces/README.md) for the remaining electrical obligations. [Process and inspection](Process.md) describes the manufacturing blockers and proposed evidence. [Traveler](Traveler.csv) is a blank per-board record.

## Procurement handoff · #71

[Procurement.csv](Procurement.csv) is one row per design, revision and reference. Add station identity when exploding the two R1 designs. A reference alone is ambiguous. Each FIT is a hypothetical placement. DNP and LAND add zero. A LAND can represent copper, probe access, wiring or a hole. Cable contacts, tools, mounting and restraint hardware belong in their own inventories. A candidate string is unapproved. Blank means unresolved or no fitted device. There are no approved alternatives.

| Exclusive view | Routed scope | Fitted quantity | Candidate string present | Unspecified |
|---|---|---:|---:|---:|
| instrument_review | Inhibited R0 board alone, per its instrument schedule | 191 | 191 | 0 |
| single_review | One R1 pair alone | 347 | 74 | 273 |
| compact_review | Three pairs plus one of each other board | 1,249 | 416 | 833 |
| expansion_active | No active expansion population | 0 | 0 | 0 |

[Unresolved.csv](Unresolved.csv) groups the 833 unspecified compact pieces into 287 distinct board sites and 132 exact value/footprint pairs. Thirty groups covering 197 pieces have research leads from existing designs. These are starting points for engineering review only. In particular, L8200 has a study code in the [bias analysis](../../consolidation/aux/README.md) but no candidate in R1 Population. The [older thermal study](../../l32/thermal/Parts.csv) motivates one ceramic bypass lead. It grants no permission to reuse the obsolete bulk bank. Check operating stress separately at each site, even within a single group.

These are independent views of the **same inhibited copper and placements**. No source instrument variant is defined. The one-source column excludes head and tail. Do not sum views. For a compact mock order, 1,248 fitted pieces have owner PCBA. The remaining piece, U2501, and its bare board PCB2501 are already in [I1 Parts](../../consolidation/interfaces/Parts.csv). Count those only there. Include the other nine bare board instances separately. Deduct consigned or assembler-supplied children from distributor quantities. The compact total includes exactly three APL90A821LH080 at C502 and no C503. R502 and R8400 reside on two external SH-LF-02 units per station. No second order for their shunts.

## Coordinate contract

Use millimetres, full-board coordinates. The upper-left profile corner in KiCad is (0,0) on Power, (100,50) on Control, Supervisor and Carrier, and (100,70) on ClockHead and Tail. The local drawing axes are u right, v down from that corner, as seen from the front. With corner (x0,y0), position and drill exports have X = x0 + u and Y = -(y0 + v). This applies to **both** sides. Do not shift to an auxiliary origin or negate bottom X. The paper rear view mirrors horizontally only for inspection, at displayed x = width - u. Installed enclosure axes differ.

* Each board folder has top.csv and bottom.csv in KiCad CSV position format. A header-only side has no fitted parts. Use footprint anchors, signed KiCad board angles in degrees, positive counterclockwise in front projection. The zero orientation is each footprint's library orientation. Map the supplier's lower-side convention, part center and feeder zero with a witnessed dry overlay against pad 1. The files include hand parts. Filter Assembly.csv by operation SMT before machine setup. C502 in particular is anchored on its positive lead.
* Pads.csv has all numbered copper lands, including repeated lands and drilled mechanical locations. PosX/PosY use the export axes. Multiple physical lands can share one schematic pin. Circuit.xml is the KiCad XML netlist. Prefix local net labels by board and station. A slash denotes the schematic scope. Do not tie repeated ground names across islands.
* Plots.csv indexes all 4.6 metric X2 plots and separate decimal Excellon files. Use Edge.Cuts centerlines, no internal profile cuts, and the distinct non-plated file even where empty. Drill.csv lists spans and hit totals. The 0.05 mm edge drawing stroke can inflate exporter bounding dimensions by 0.05 mm. Use the centerline dimensions. [Sidecar.csv](Sidecar.csv) documents twelve misnumbered inner layers in KiCad 9.0.2 job metadata. Those sidecars are excluded. The X2 file functions correctly enumerate L1 to the final foil. Never infer blind spans from the discarded metadata.

## Evidence and regeneration · #24 and #74

[Inputs.csv](Inputs.csv) pins native projects, project symbols, local libraries and models, the used stock footprints, stock project symbol libraries and input tables. [Payload.csv](Payload.csv) hashes both output trees except itself. Include that manifest under the outer archive checksum. Preserve the repository paths. The [KiCad library subset](KiCad/) contains unmodified Debian KiCad Community data under CC BY-SA 4.0 with the KiCad exception. See the included [footprint](KiCad/footprints/COPYRIGHT) and [symbol](KiCad/symbols/COPYRIGHT) notices. Set KICAD9_FOOTPRINT_DIR and KICAD9_SYMBOL_DIR to the corresponding KiCad subdirectories in a dedicated profile if the matching stock libraries are unavailable. Native projects are the originals linked above. ClockHead and Tail also reference optional stock 3D models. Install the matching KiCad 9 model collection to resolve those visual models. Nominal placement proxies cannot establish fit or solderability.

Run from the repository root with Python assertions enabled. The first check uses the Python standard library. The second uses KiCad CLI 9.0.2 and Debian pcbnew bindings, matching Debian stock footprints and symbols. It replots to temporary storage, compares Gerber and NC commands except timestamps, checks XML except date, and repeats the source, orientation and pin audits.

```sh
python3 -B manufacturing/pcba/verify.py
/usr/bin/python3 -B manufacturing/pcba/verify.py --native
```

Use a disposable checkout for regeneration. Install Debian ReportLab and DejaVu fonts as well. Run `/usr/bin/python3 -B manufacturing/pcba/rebuild.py` and review every change before accepting updated hashes. KiCad creation dates, PDF metadata and resulting checksums can vary. A successful rerun grants no release.

[Inventory.csv](Inventory.csv) records zero ERC, DRC, unconnected or parity findings under the project settings. Independent parsers reopened 66 Gerbers and 14 NC files for the six unique designs. Comparisons cover all 765 locations, 2,265 numbered pins, exterior copper pad references, nets and centers, mask centers, paste dimensions and centers, profile segments and 1,737 drill hits. NC coordinates allow ±0.0005 mm rounding. The atlas includes 24 copper maps. The parsers cover the generated KiCad dialect. They do not prove manufactured isolation, full Boolean copper equivalence or vendor CAM interpretation. A separate human and supplier review remains mandatory.

The portable audit challenges five temporary corruptions before checking hashes. It removes an inner foil, flips a rear position, populates a forbidden link, moves a paste flash to JP602 without changing the flash total and drops a blind file. All five must be rejected. No authority follows from these checks. Follow the [release register](../../engineering/Signoff.csv).
