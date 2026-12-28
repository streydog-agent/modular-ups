# Inverter module · C4 / #114

**HOLD. Offline native schematic only.** This single load-end replaces the central head in the [distributed trial](../../verification/distributed/review/Contracts.md). Keep every physical inhibit. An occupied station, energized BUS48, valid RUN pulses and a valid telemetry stream still cannot start the outlet. The nine real open positions also prevent ordinary bias start. No physical work, automatic restart, layout, selection for procurement, pricing or operating authority follows.

[Open Inverter.kicad_pro](Inverter.kicad_pro) in KiCad 9. The [root](Inverter.kicad_sch) indexes 43 functional sheets. [Safety](Safety.md) follows the controls and adverse cases. [Power](Power.md) follows energy, accuracy, timing, heat and dependencies. All three must be read together. B4's smaller bank and auxiliary estimate are superseded here.

[Inverter simplification study · #138](Simplification.md) lists every page, the implemented changes and the proposed smaller endpoint. The schematic still contains the guarded branch. [BankOptions](BankOptions.csv) compares periodic operation with fewer cans. No reduced bank or outlet change is approved.

## Review and regeneration

From the project root, with KiCad CLI 9 and its footprint collection, Python 3 with the repository's scientific dependencies, GCC, G++ and Git history through 26fc20b available, run

```sh
python3 -B electronics/Inverter/check.py --check
```

Use `--write` only to refresh this hierarchy and its own tables after reviewing inputs. The checker exports a real KiCad XML netlist and all-severity ERC in a temporary directory. It compares the native fields, net names, pin functions, numbers, population and exact available footprint pad sets. It also checks physical cut paths separately, mutates 25 points and exhausts 44 input combinations on the changed gates, replays the native logic, recalculates measurements and repeats B6 source and load trials. The [mutation register](Mutation.csv) includes unauthorized return ties, an AC bypass, wrong COM and scrambled acquisition. Identical generator and drawing errors, nominal sensor truth, forced zero-delay logic or a library pad set can still miss a wrong part, orientation, timing race or unsafe assembly.

| Read or edit | Scope |
|---|---|
| [module.py](module.py) with [circuit.py](circuit.py), [front.py](front.py), [meter.py](meter.py), [safety.py](safety.py), [dock.py](dock.py) and [outlet.py](outlet.py) | Physical devices, power domains, terminal identity, functions, omissions and defaults |
| [draw.py](draw.py) and [lands.py](lands.py) | Native hierarchy, symbol cache, library tables and local land candidates. C1 and C2 package libraries are also required. |
| [native.py](native.py), [checks.py](checks.py), [schedule.py](schedule.py) | Independent KiCad extraction, selected explicit endpoint checks, complete BOM and terminal schedules |
| [behavior.py](behavior.py), [screens.py](screens.py), [kit.py](kit.py), [transient.py](transient.py) | Conditional logic, measurement, timing, static balance and time-domain replay |
| [migration.py](migration.py) | Baseline functional coverage and generator consumers for C6. Does not run a pricing model. |

## Installation and simplification

The [installed register](Installation.csv) is the sole C4 **quantity** input to C6 and later A4. Sum `Kit` per candidate and class except `Mechanical gap`, which identifies required unselected work separately. The register expands the two multi-contact interface symbols and adds housings, crimp terminals, control operators, lugs and mounting items. It records 1,520 units before unselected mechanical gaps for one module. Some entries are material specifications or sets and still require exact terminations and lengths. [BOM](BOM.csv) is an overlapping symbol inventory. Never add it again. [Netlist](Netlist.csv) includes the 5,498 terminal assignments, fields and named bypass targets.

| Native population | Count | Included |
|---|---:|---|
| Active | 354 | U, Q, D and X board parts including modules and discrete protection |
| Passive | 1,074 | Resistors, capacitors, inductors, ferrite and thermistors |
| Relays and links | 28 | Board-mounted K and F |
| Wired | 24 | External equipment, relay, connectors and field contacts represented by native symbols |
| Fitted total | 1,480 | One load-end only |
| Land only | 264 | 200 cold test pads, 61 wire terminations, two C3 challenge targets and one net tie |
| DNP | 9 | Physical commissioning holds, zero kit quantity |

The 43,714.2 mm² sum of [library rectangles](Size.csv) includes cold probes and omissions, with pad extents where courtyard data are missing. This is an occupancy warning, not a fit result. No routing, live spacing, thermal gaps, vent clearance, joinery, service reach, harness bends, switch travel or enclosure depth has been certified. Keep [B7's unresolved fit](../../verification/distributed/fit/README.md), add the actual field parts and segregate clean electronics, DC force conductors, appliance and mains compartments.

The earlier working draft had 1,443 fitted symbols and depended on 19 assumed challenge responses. Replacing those assumptions increased the physical count. There is no external challenge connector or invisible safety input. The remaining uncertainties are named in [Safety](Safety.md). Reuse U2202 for control, dual output ADC and serial measurement, remove the old shared converters, head clock, display, expanders, duplicate isolated ADC bus and active brake. Replace eight low-current driver chains with U2450 and U2451, keeping the higher-current dedicated interrupt driver. One velocity probe plus tach tests blocked flow and rotation. The meter, hard thresholds and physical contacts have distinct jobs. Potential reductions need the open-lead, stuck-on and missing-rail regressions before credit.

## Integration handoff

* **C3** owns the station A endpoints, harness and passive cap. [Endpoints](Endpoints.csv) gives 20 indexed positions on the inverter, including two empty cavities and two added isolated return challenges. [WireEnds](WireEnds.csv) identifies all board-to-field departures. Field-to-field joins including fixed PE are on Appliance. The clock cup C4 reference remains floating. P2 and the secondary join once at NT91001. Never join either to PE or a grounded instrument.
* **C5** uses [MCU](MCU.csv), [Aperture](Aperture.csv), [Timers](Timers.csv), [Sequence](Sequence.csv) and the limits in [Power](Power.md). No previous firmware pin map or trust in unchanged consent codes. Positive grants remain inhibited.
* **C6** reviews [Migration](Migration.csv) covering all 917 H rows by old project and reference group, [ProjectMap](ProjectMap.csv) covering 1,579 hosted references and 580 head-interface reference groups, plus all 224 Supervisor, seven Carrier and 15 ClockHead references. Supervisor detail rows explain the 40 additional positions. These inventories overlap and contain aliases. Repeated labels are scoped to their original project. H entries use the A1 assignment, T4 covers CarrierFeed and ColdSwitch, OV1 covers HeadOV and IO1 covers HeadIO. Review deletions, including the former brake, against actual B8/C drawings.
* [Consumers](Consumers.csv) is a literal-name search of baseline build and checking scripts. Trace their indirect callers, generated paths, documentation and Makefile targets before retiring old projects. Freeze historical consumers on the historical source only. Register the active Power, Control, Interconnect and Inverter native checks and the new C5 bindings together. No old board should be counted in the current kit. This slice deletes no shared files and changes no common contract.
