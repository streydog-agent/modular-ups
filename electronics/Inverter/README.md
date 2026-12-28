# Direct inverter harness

[Open the one-sheet KiCad drawing](Inverter.kicad_sch) or [the project](Inverter.kicad_pro). **[Schematic frozen at 7079565](#schematic-freeze).** The [release record](../../docs/Signoff.csv) remains on hold.

The MEAN WELL NTS-450-148GFCI plugs into the chain at the load end. The keyed battery station controls the factory remote. Five small electronic parts remain at the inverter end, one normally closed PhotoMOS and four resistors. The DC pair and AC assembly stay in field wiring. No inverter processor, firmware, high-current board or added capacitor bank is specified.

## Schematic freeze

The owner accepted the one-sheet circuit at [7079565](https://github.com/streydog-agent/modular-ups/tree/7079565bcc480f53f5778c374be95e0b4432938f/electronics/Inverter) for [C4 · #114](https://github.com/streydog-agent/modular-ups/issues/114). The Git tag `freeze/c4-direct-schematic` identifies that revision. The freeze covers the inverter schematic and its mating contract only. Keep the current [drawing](../drawings/Inverter-Schematic.pdf), [native pin map](Netlist.csv) and [20 mating positions](Endpoints.csv) together. A comparison against the baseline can be run from the repository root.

~~~sh
git diff --exit-code 7079565bcc480f53f5778c374be95e0b4432938f -- electronics/Inverter/{Inverter.kicad_sch,Netlist.csv,Endpoints.csv}
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/inverter.py
~~~

Keep the fused DC pair, factory RC dry contact, S3/S4 enable, S7/S8 single passive loop, end terminations and protected OEM outlet. The appliance input is connected during precharge. No external capacitor bank or programmable load node is assumed. Preserve the empty signal cavities and end geometry in [Seats](../Interconnect/Seats.csv).

Reopen #114 for a circuit or interface change only with evidence identifying the failure, its consequence and the smallest correction. A healthy ramp missing the existing pilot timer goes to Power first. Selecting a compatible fuse and holder and detailing the harness remain installation work. A change to connectivity requires a new reviewed baseline.

| Still open | Owner |
|---|---|
| RC resistance, leakage, release and broken lead that can permit operation | [#138](https://github.com/streydog-agent/modular-ups/issues/138) |
| OEM switch, GFCI, breaker, PE, cooling, accessible output and delivered power | [#139](https://github.com/streydog-agent/modular-ups/issues/139) |
| F2101, holder, cable duty and real first-flow timing | [#140](https://github.com/streydog-agent/modular-ups/issues/140) |
| Input charge, ripple, source withdrawal, energy deficit and stability | [#141](https://github.com/streydog-agent/modular-ups/issues/141) and [#108](https://github.com/streydog-agent/modular-ups/issues/108) |
| Mating, complete installation inventory and fit before the system review | [#144](https://github.com/streydog-agent/modular-ups/issues/144), [#145](https://github.com/streydog-agent/modular-ups/issues/145) and [#116](https://github.com/streydog-agent/modular-ups/issues/116) |

## Source and checks

| Find | Source |
|---|---|
| Every contact and chain mate | [Endpoints](Endpoints.csv), [station mating table](../Interconnect/Seats.csv) |
| All 20 symbols, 18 fitted and two copper lands | [BOM](BOM.csv), [pin nets](Netlist.csv) |
| Connector contacts, actuators and unresolved harness pieces | [Installation](Installation.csv) |
| Changes and rationale | [Simplification](Simplification.md) |
| Command behavior, interlock and wiring hazards | [Safety](Safety.md), [command cases](Command.csv) |
| Input current, startup and delivered power | [Power](Power.md), [input cases](Input.csv), [outlet cases](Outlet.csv) |
| Deliberate miswires rejected by the schematic tests | [Mutations](Mutation.csv) |

## Regenerate and check

From the repository root with KiCad 9, its standard footprint libraries and Python 3, run

~~~sh
python3 -B electronics/Inverter/check.py --check
~~~

Edit [module.py](module.py) and [outlet.py](outlet.py) for the circuit, [draw.py](draw.py) for presentation, or [schedule.py](schedule.py) for the harness. Regenerate with `--write` and rerun `--check`. The check compares the generated files, runs all-severity ERC, exports native XML, checks pins and footprint pad numbers, verifies the exact net contract in [checks.py](checks.py) and exercises open contacts and miswires. It never controls hardware.

[Installation](Installation.csv) expands the two connector aggregates and includes the earth conductor in the cord. Do not sum it with the schematic BOM. The fuse, conductor sizes, mechanical retention, footprints and mounting are still under review. There is no layout or order package here.
