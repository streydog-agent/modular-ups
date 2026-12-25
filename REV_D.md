# 48 V modular battery system · Rev D.01

**Latest revision — [L3.1 engineering package](l31/README.md).** Start with the [illustrated report](l31/L31_Review.pdf), [standalone viewer](l31/mechanical/review/L31_viewer.html) and [updated action register](l31/review/Actions.csv). The rerouted cables clear in the 19.835 L model. Physical fit, safety and output qualification remain open. Use the L3.1 KiCad and FreeCAD files for the new review.

**Earlier L3 decision — HOLD architecture freeze.** The [technical design review](tdr/L3_TDR.pdf), [original action register](tdr/L3_register.xlsx) and [evidence index](tdr/README.md) describe the prior iteration. The original L3 packed model has a cable self-intersection and is retained for comparison.

**First engineering review · milestones 1–3.** Begin with the [11-page illustrated review](documentation/Design_review.pdf). It brings the principal electrical limits, dimensioned assembly, mating sequence and harness drawings together. Keep the [Rev D design basis](references/Battery_Module_Design_RevD.md) alongside it.

This design study is held for independent review. Keep all sources, switching and appliance power disconnected. No ordering, PCB transfer, fabrication, environmental rating, 1,500 W claim or energized checkout is authorized. All 38 physical qualifications remain open.

## L3 expandable compact system

Open the [L3 mechanical study](chain/README.md) for the compact chain with interchangeable inverter modules, a coded cap, an [interactive 1–16 source viewer](chain/review/L3_viewer.html) and [illustrated review](chain/review/L3_Design.pdf). The three-source, 450 W case occupies 19.83 L in CAD. The larger 1,500 W inverter needs separate transport. L3 retains the Rev D source topology with a new mechanical concept. Accessory outlets remain locked out and assembly power limits await qualification.

## Compact three-source study

The [C3 FreeCAD variant](compact/README.md) explores the [battery-free carry target](documentation/Portability_target.md). The model uses a fixed three-slot controller and a smaller inverter. The [illustrated review](compact/review/C3_Design.pdf) shows how the case closes at 18.71 L. The original D.01 projects below remain the baseline.

## Open the projects

Extract the whole folder. The KiCad projects use sibling folders for their shared project-local symbol library. Open each project through its root schematic or project file.

| Design item | Editable source | Review copy |
|---|---|---|
| KiCad 9.0.2 · design hierarchy | [Battery_D.kicad_pro](electrical/kicad/Battery_D.kicad_pro) | [Design schematic](documentation/Battery_D.pdf) |
| KiCad 9.0.2 · fixture population | [Instrument_D.kicad_pro](electrical/instrument/Instrument_D.kicad_pro) | [Instrument schematic](documentation/Instrument_D.pdf) |
| FreeCAD 1.0 · change the blue spreadsheet cells | [DockStudy.FCStd](mechanical/freecad/DockStudy.FCStd) | [STEP assembly](mechanical/step/DockStudy.step) · [dimensioned study](mechanical/DockReview.pdf) |
| Harnesses and coded cap | [Connector table](electrical/fixtures/connector_schedule.csv) · [mating matrix](electrical/fixtures/dock_mating.csv) | [Wiring guide](electrical/fixtures/Harness_review.pdf) · [service ports](electrical/fixtures/fixture_ports.csv) |

### Read the hierarchy

M01 depicts one converter in context between one head and one coded cap. It connects the child sheets using explicit ports and local wire labels. M02P and M02N instantiate the same circuit with distinct isolated nets. The FreeCAD assembly includes **two** converters for a fit study. Ordered-chain calculations independently cover 1, 3, 14 and 16 positions.

| Pages | What is captured | Where implementation stops |
|---|---|---|
| 2–3 · H01, M08 | Jaw taps, all sense and force paths, guard, starter and feedback interfaces | Contact block internals, release mechanism and source-specific limits |
| 4–6 · M02P/N, M03 | ADC and isolator pins, passive filtering, thermistor paths, post amplifiers, rail dividers, shunt monitor | Low-leakage protection, comparators, references and buffers require device selection |
| 7–10 · M04, M06, M07, FX01 | Breaker pin connections, precharge topology, inhibit logic, MCU allocation, simulator interfaces, open links and straps | Gate and coil drivers, qualified monitors, timer circuits and fixture isolation remain functional requirements |
| 11–14 · M05, H02–04 | Boost fault barriers, trunk conductors, thermal monitoring, latches and end networks | U501 is a functional interface. No pad map or switching release. Dock contacts remain aliases |
| 15–20 · S01–06 | Supervisor, power boundaries, outlets, isolated auxiliary and hardwired permission interfaces | Internal design, AC equipment qualification, firmware and dynamic validation remain open |

The two projects derive from one definition. Symbols crossed out by KiCad are marked do-not-populate. See the [population comparison](electrical/population.csv) and separate KiCad review BOMs under electrical. **Review** identifies an item in the proposed variant, never an approved purchase. All components are excluded from board transfer. Provisional blocks use logical terminals. See [pin assignments and supplier holds](references/pins.md) before reusing any symbol. Board footprints and PCB layout are deferred.

## Review priorities

1. **Lockout.** JP401, JP601 and JP602 are absent in both projects. The instrument variant also grounds EN_FRONT and EN_PWM and omits the normal power stage. The missing Q_ISO_OK cannot be replaced by the PATH and OUT test inputs. See [issue 03](verification/issues.csv) and [the control sequence](electrical/operating_contract.md).
2. **Precharge.** At the nominal 200 mF corner, five time constants still leave 216 mV. A 3 mA constant drain already pushes the indicated threshold and hold beyond 32 s. Independently select and verify energy, signed residual, discharge, leakage and timeout margins.
3. **Dock.** Treat 156 mm pitch and 576 mm total span as adjustable concepts. The catalog cannot establish panel cutouts, contact travel, seal force, bend radius or hot resistance. Obtain controlled drawings and real samples before release. See [mechanical assumptions](mechanical/README.md).
4. **Independent review.** Trace [F1–F5](verification/protections.csv) and [V01–V38](verification/traceability.csv). Review [numerical screens](analysis/README.md), [netlist checks](verification/net_audit.md), [U701 allocation](electrical/firmware_map.csv) and [CAN v4 wire fields](electrical/can_v4.csv). ERC does not check the behavior of functional blocks.

## Reproduce the checks

Use an independent working copy. The generation commands replace the corresponding generated CAD and reports. Preserve hand edits before rebuilding. Native CAD can be edited directly, but the generators do not import subsequent manual changes.

Run from the extracted project root in this Linux environment with Python 3.11+, ReportLab, Pillow, PyMuPDF, Open Sans, DejaVu Sans Mono and KiCad 9. A writable HOME is required for KiCad. These commands need no supplier network access.

```sh
python3 -B tools/check_nets.py
python3 -B analysis/test_model.py -v
python3 -B verification/inhibit.py
```

To regenerate the electrical and numerical reports on a clean copy, run the following. For the mechanical rebuild, follow the [FreeCAD and Blender instructions](mechanical/README.md) before rebuilding the combined review.

```sh
bash tools/export.sh
python3 -B analysis/export.py
python3 -B verification/registers.py
python3 -B verification/inhibit.py
python3 -B tools/review.py
```

The [source manifest](references/sources.csv) records the reviewed manufacturer PDF revisions and hashes. Generated XML and ERC files retain environment paths or timestamps. The review document contains D.01 annotations and numerical summaries that must be updated when a design assumption changes.

