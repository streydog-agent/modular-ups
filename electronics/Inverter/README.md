# Direct inverter harness

[One-sheet KiCad drawing](Inverter.kicad_sch) · [Project](Inverter.kicad_pro) · [PDF](../drawings/Inverter-Schematic.pdf) · [Change boundary](#schematic-freeze) · **[Engineering HOLD](../../docs/Signoff.csv)**

The load end uses one unmodified MEAN WELL NTS-450-148GFCI. The keyed station controls its factory remote through one normally closed PhotoMOS. Four resistors complete the [signal carrier](../../physical/Inverter/README.md). The fused DC feed bypasses this board. No local processor, firmware or added capacitor bank is specified.

**Both factory GFCI receptacles share one 450 W goal.** The kit ends at that face. No added AC wiring or overcurrent device is supplied. The installer must resolve protection for both sockets before use. See the [manufacturer's instruction in the user manual](../../docs/User-Manual.md#before-installation) and the [evidence still needed](../../physical/Load/Inspection.md#manufacturer-obligations). No physical or electrical trial is authorized.

## Schematic freeze

The tag `freeze/c4-direct-schematic` identifies the original [C4 · #114](https://github.com/streydog-agent/modular-ups/issues/114) decision at [7079565](https://github.com/streydog-agent/modular-ups/tree/7079565bcc480f53f5778c374be95e0b4432938f/electronics/Inverter). The physical design uses the station baseline `7abdb79` with the [U9122 land correction](../../physical/Inverter/README.md#package-correction-and-layout-checks) and the following owner change of 29 December 2026.

* Remove J9301, J9302, QF90001 and W90001, including the external cord, enclosure, fittings and socket guards. INV90001.L and .N remain named OEM_L and OEM_N. Each is a single external output pin. The end marks on the sheet mean **no kit conductor**. Treat both sockets as potentially live.
* Keep PE and FG on PE_HEAD. Confirm factory continuity at both earth contacts. One unswitched [12 AWG green/yellow bond](../../physical/Load/Bond.csv) joins FG to the bed at PE90001, a TE 130191 ring. This local bond provides no site earth. Keep neutral, P2 and the isolated clock return separate.
* Keep every other [pin assignment](Netlist.csv), the [20 mating positions](Endpoints.csv), all five installed PCB parts and the routed copper. S3/S4 enable and the S7/S8 passive loop stay separate. Preserve the six empty signal cavities in [Seats](../Interconnect/Seats.csv).

The appliance input is present during precharge. A healthy ramp rejected by the pilot requires review of the station timing first. Any further change to connectivity requires a reviewed baseline. Record the failure, its consequence and the smallest correction.

| Still open | Owner |
|---|---|
| RC resistance, leakage, release and broken lead that can permit operation | [#138](https://github.com/streydog-agent/modular-ups/issues/138) |
| OEM switches, GFCI, installation protection, earth, cooling and delivered power | [#139](https://github.com/streydog-agent/modular-ups/issues/139) |
| F2101, holder, cable duty and real first-flow timing | [#140](https://github.com/streydog-agent/modular-ups/issues/140) |
| Input charge, ripple, source withdrawal, energy deficit and stability | [#141](https://github.com/streydog-agent/modular-ups/issues/141) and [#108](https://github.com/streydog-agent/modular-ups/issues/108) |
| Mating, complete installation inventory and fit before the system review | [#144](https://github.com/streydog-agent/modular-ups/issues/144), [#145](https://github.com/streydog-agent/modular-ups/issues/145) and [#116](https://github.com/streydog-agent/modular-ups/issues/116) |

## Source and checks

| Find | Source |
|---|---|
| Every contact and chain mate | [Endpoints](Endpoints.csv), [station mating table](../Interconnect/Seats.csv) |
| All 16 symbols, 14 fitted and two copper lands | [BOM](BOM.csv), [55 pin assignments](Netlist.csv) |
| Connector contacts, actuators and 20 wire pieces | [Installation](Installation.csv), [harness](../../physical/Inverter/Harness.csv), [wire preparation](../../physical/Load/Wiring.md) |
| Changes and rationale | [Simplification](Simplification.md) |
| Command behavior, interlock and wiring hazards | [Safety](Safety.md), [command cases](Command.csv) |
| Input current, startup and delivered power | [Power](Power.md), [input cases](Input.csv), [outlet cases](Outlet.csv) |
| Deliberate miswires rejected by the schematic tests | [Mutations](Mutation.csv) |

## Regenerate and check

Run from the Git checkout root with the baseline commit available, KiCad 9, its footprint libraries, Python 3 and the matching system pcbnew bindings.

~~~sh
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/inverter.py
/usr/bin/python3 -B physical/Inverter/check.py --check
~~~

After an authorized change to [module.py](module.py), [outlet.py](outlet.py), [draw.py](draw.py) or [schedule.py](schedule.py), regenerate the electrical records with `--write` and rerun the checks. They compare generated files, run all-severity ERC, export native XML, check pins and footprint pads, verify the [net contract](checks.py) and exercise open contacts and miswires. The separate review compares the active pins with `7abdb79`. The carrier check verifies field wiring and PCB parity. These are offline tests.

[Installation](Installation.csv) expands the two connector aggregates and links the fitted assemblies. These records overlap the schematic BOM and the [mechanical inventory](../../physical/Load/BOM.csv). Count each item once. F2101 and its holder remain unqualified. No order is authorized.
