# L3.2 | Synchronized 48 V battery chain

Start with the [illustrated review](L32_Review.pdf) and [offline model viewer](mechanical/review/L32_viewer.html). The [integrated analysis](checks/README.md) gives the boundary conditions, numerical results and next tests.

**Engineering hold. No power release.** The artifacts implement the redesign at schematic, envelope, clock RTL and offline model level. Hardware measurements are outstanding. All three KiCad populations keep JP401, JP601 and JP602 absent. The clock profile is invalid on delivery. All dispatch authorizations are zero. Keep the prior safety holds, including the disabled 12 V loads, isolation and independent safety supply requirements. No layout, fabrication files, field firmware, programmed image, approval to order or hot-removal permission is included.

## Open the design

| Deliverable | Starting point |
|---|---|
| KiCad 9, compact | [Project](electrical/kicad/Battery_L32.kicad_pro) and [33-page schematic](electrical/Battery_L32.pdf) |
| Upgrade and instrument variants | [Upgrade](electrical/upgrade/Upgrade_L32.kicad_pro) and [instrument](electrical/instrument/Instrument_L32.kicad_pro) |
| Net and population review | [Audit](electrical/verification/net_audit.md), [population](electrical/population.csv) and [connector schedule](electrical/fixtures/connector_schedule.csv) |
| Packed and deployed | [Packed](mechanical/models/L32_Packed.FCStd) and [three sources](mechanical/models/L32_Deployed.FCStd) |
| Separate 1,500 W AC module | [Three-source fit](mechanical/models/L32_Upgrade.FCStd) and [14-source expansion](mechanical/models/L32_Expansion.FCStd) |
| Exchange files and illustrations | [STEP and native files](mechanical/models), [six rendered views](mechanical/review) and [packing checks](mechanical/packing) |
| Component choices | [Power and storage](thermal/README.md), [protection](protection/README.md), [clock and timing](clock/README.md) |
| Controls and verification | [Dispatch](dispatch/Dispatch.csv), [veto tests](dispatch/Veto.csv), [cross-checks](checks/Audit.txt) and [test priorities](checks/Qualification.csv) |

Keep the KiCad folders together for the project-relative symbol library. A source sheet represents one repeated station, with local node names. In the FreeCAD Review spreadsheet use B2 for layer or seam separation and B3 for the inverter offset where present. The viewer opens in a WebGL 2 browser with decompression support. It embeds the display meshes for offline use. Select Configure, Deployed, Packed, Upper tray, Lower tray, Layers, Inside or Source. Use STEP or FreeCAD for dimensions. Viewer copies of a station do not perform physical checks at every count.

## Revision scope

- M05 and M11 specify the converter path, local capacitor bank, 68 µH magnetic, external reference and trial compensation. The 6 A continuous figure applies to RMS including ripple on the output branch. The 8 A figure applies to its repetitive crest. The branch must also stay within 240 W mean at OUT_K. All three constraints apply together. Reverse energy, short circuit and input current have separate guards.
- M12 adds Kelvin current measurement, fast positive and reverse trips, true RMS and a voltage-dependent approximation for mean power. M13 combines clock, current, source and cooling vetoes. M14 adds a supervised fan, airflow and temperature checks. Several proof and cutoff blocks remain functional interfaces. Actual package mapping, positive contact opening, common-cause analysis, rail sequencing, reset timing and fault coverage remain open.
- S18 and M18 distribute an isolated 100 kHz clock over a separate four-contact seam. The original safety and CAN contacts stay intact. [Clock RTL](clock/phase.v) uses a local 100 MHz oscillator and fixed slots across one to sixteen installed stations. Keep the vacant phase when a battery disappears. Stop all sources and AC. Cold reassignment includes checking the actual station order, physical gate timing and feedback calibration. No automatic live transfer, phase reassignment, or free-running fallback is authorized.
- The fan fits a stepped roof duct with fourteen rear channels. Repositioned tray stops leave 0.5 mm nominal side clearance to the duct. These changes reduce the allocation for M04/M08 and M06/M07 electronics and thin the rear shield. The volume holds only if terminal bends, insulation, cabling, proof circuits, retention and thermal interfaces fit those spaces. The four-contact inserts reserve a compressed envelope and seal. Spring travel, actual connector design, rear harnesses and ingress protection are open.
- The compact case is 314 × 282 × 224 mm or 19.834752 L, including the compact inverter, controller, three sources, three complete clamp pairs, leads, end cap, case and insulating covers. It excludes batteries. The larger inverter and extra bank are separate. The compact inverter's 450 W rating is a hardware provision. The inherited setting table selects at most 300 W below 600 W. The three-pack 24/18/12 V example projects 200 W at 88% net delivery. Check the lower efficiency rows before sizing a mission.

## Reproduction

Run in a writable copy. Generated files are replaced. The supplied results can be read without installing anything.

- `python3 -B checks/audit.py` checks the exported electrical paths, physical clock contacts, model inventories, reload summaries, viewer data, test counts and omitted links. Node.js adds JavaScript syntax checking. No graphical renderer is required for this audit.
- `bash reproduce.sh` recomputes the electrical, control, timing and thermal studies and runs the audit. Use Python 3.11+ with NumPy and SciPy, plus Icarus Verilog 12 with iverilog and vvp on PATH.
- Add `--kicad` for native regeneration and ERC using KiCad CLI 9. Add `--cad` for the four CAD builds, STEP round trips, extra packing tests, viewer and images. The mechanical scripts use the Linux FreeCAD system Python module under /usr/lib/freecad/lib, the Part module, Qt offscreen, Blender and Python with NumPy. FreeCAD can print offscreen GL warnings. Completion requires the SUCCESS marker and updated audit tables.
- Add `--report` to recreate the illustrated review with ReportLab and Matplotlib. The report combines calculated values with engineering commentary. Recheck the commentary after changing assumptions.

The archived reference folder contains the supplied Rev D document and the earlier L3.1 actions and verification register for traceability. Their earlier status remains historical. The integrated L3.2 decisions above govern this study. No supplier binaries or data sheets are needed for the rerun. Supplier references appear with the component studies.
