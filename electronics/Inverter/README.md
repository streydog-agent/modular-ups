# Direct inverter harness

[Open the one-sheet KiCad drawing](Inverter.kicad_sch) or [the project](Inverter.kicad_pro). **Schematic review only.** The [release record](../../docs/Signoff.csv) remains on hold.

The MEAN WELL NTS-450-148GFCI plugs into the chain at the load end. The keyed battery station controls the factory remote. Five small electronic parts remain at the inverter end, one normally closed PhotoMOS and four resistors. The DC pair and AC assembly stay in field wiring. No inverter processor, firmware, high-current board or added capacitor bank is specified.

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
