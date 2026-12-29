# Modular UPS handoff

**29 December 2026 · `design/distributed-450` · offline review only.** The owner resumed the work after schematic review. The current handoff covers a three-station design, routed boards, installed wiring, complete travel case, drawings, purchasing study and offline package. [Inert fit is pending. Manufacture stays at 0 units and electrical work at 0 J.](Signoff.csv) No purchasing, fabrication, assembly, programming, physical trial, service, connection, power or integration into `main` is authorized.

[**Open the kit**](../README.md) · [**Review findings**](../physical/Review/README.md) · [**User manual**](User-Manual.md) · [**Remaining issues**](roadmap.md) · [**Reproduction**](#reproduction)

## Inspect the delivery

Extract the whole `Modular-UPS-450.zip` and open `Modular-UPS-450/Start.html`. The [package guide](../physical/Package/README.md) covers the printable manual, `Purchasing.xlsx`, `Boards`, `Drawings`, local navigation and checksums. The [viewer](../physical/Case/Viewer/README.md) opens as `Modular-UPS.html`. Choose **Module** for S01 internals or **Split** for the tray and lower shell. Use the [still views](../physical/Case/Views/README.md) without interactive graphics. The native [FreeCAD kit](../physical/Case/Kit.FCStd) uses spreadsheet B2 = 1 for packed and 5 for deployed with case.

Use the [revision and manifest guidance](../physical/Package/README.md#verify-the-delivery) before changing files. The extracted review selection excludes earlier fixtures and development tools. For engineering, use the full Git checkout and compare its actual `HEAD` with the input records below. The review ZIP does not establish approval or a complete order.

| Evidence | Revision and boundary |
|---|---|
| [Schematic sources](../electronics/drawings/README.md) | The owner selected `7abdb79` for offline layout. The four KiCad projects in `electronics/` have 39 sheets. The [station diagrams](../electronics/drawings/Station-Blocks.pdf) trace all [31 inter-board connections](relay-pairs.csv). |
| [Electrical change comparison](../physical/Fabrication/README.md#electrical-change-boundary) | Routed inputs at `32e7c83`. Of 39 sheets, 28 are byte-identical and 11 reviewed. Package corrections, stock clips with a separate inline fuse and direct factory outlets are accounted for. All 2,144 surviving numbered pins retain their nets. The 12 deleted pins belong only to J9301, J9302, W90001 and QF90001. |
| [PCB package](../physical/Fabrication/README.md) | Only [Power](../physical/Power/Power.kicad_pcb), [Control](../physical/Control/Control.kicad_pcb) and [Inverter](../physical/Inverter/Inverter.kicad_pcb) under `physical/` are current. Seven boards, 1,490 fitted sites, 45 intentional opens, 367 wire joints. Count twelve remote chassis resistors separately. Four ERC and three DRC/parity reports have zero findings. Verify the proposed JLCPCB process and assembly details. |
| [Assembled kit](../physical/Review/README.md) | `7fe0af0` corrected the MP-064 nose clearance and fan tool access. The packed and deployed STEP checks cover 17,774 and 17,798 solids. Nominal cross-assembly intersections are clear. The GFCI face, contact and tool clearances, tolerances, heat, wire forming and sheet-metal process still need evidence. |
| [Package inputs](../physical/Package/Inputs.csv) | Board manifest at `c700fa2`, viewer at `aa5ce72`, workbook at `fcca447`. Compare their recorded hashes and the kit's `Revision.txt`. Board regeneration adds fresh KiCad timestamps. |

Keep all [eight Power and seven Control links](../physical/Interface.md#ownership-and-milestones) open at every station. PCBs in `electronics/`, including those beside the current Power and Control schematics, and assemblies in `mechanical/` are historical inputs. The [479 Power discrepancies](../electronics/Power/LayoutGap.csv) compare the retired board with the current schematic. Never send that board for fabrication.

## Decisions and unresolved limits

* **Power.** Three identical, interchangeable two-board stations should supply **450 W total** at 120 V, 60 Hz. At the [optimistic 95% boost trial](../physical/Review/README.md#450-w-sensitivity-at-three-equal-gross-shares) three 12 V posts each supply 16.215 A. This exceeds the K402 carry point and the holder and fuse guidance. Three 24 V posts require 8.023 A each. Both cases omit losses and ripple. No battery, continuous output, runtime, heat or fault rating is established. The lower of measured pack and hardware limits governs.
* **Connections.** [BU-111-2 and BU-111-0](../physical/Case/Clamps.md) replace custom jaws. The first 40.264 mm of red tail before F101 is unfused. Require source protection, joint and insulation proof, and verify return continuity with unintended bonds. The [cold removal note](User-Manual.md#cold-plug-removal) distinguishes lifting the battery plug at guide release from horizontal dock separation. The 13 mm straight plug pull hits two screws. [Fuse isolation and discharge](requirements.md#fuse-service) remain unresolved.
* **AC.** The unmodified NTS-450-148GFCI provides both factory sockets. The kit adds no AC conductor or branch breaker. Preserve the exact [manufacturer instruction](User-Manual.md#before-installation). The installer must resolve overcurrent protection for both sockets. The frame-to-bed bond provides no site earth. A broken remote can permit AC. Confirm the [actual option, ventilation, protection and grounding](../physical/Load/Inspection.md).
* **Case.** [Rigid CAD](../physical/Case/Outside.csv) is 424 × 355 × 126.6 mm or 19.055832 L including the underside doubler. All assigned excursions together reach 427 × 358 × 129.6 mm or **19.8114336 L**. Another 1.23354 mm of height reaches the strict 20 L limit. At 131 mm the case fails. Require loaded, conditioned measurements including all projections and uncertainty.
* **Cost.** [Dated register](../physical/Purchasing/README.md) covers 200 of 261 stock articles. Partial fitted USD 2,721.69 already exceeds USD 2,000. With USD 15.43 cutting allowance and USD 3,053.92 excess stock the listed purchases reach USD 5,791.04. Resolve 53 missing terms, eight shortages and 38 work or delivery scopes including PCB fabrication and assembly. Full cost is unknown.

## Electrical and firmware boundary

Follow the [two-relay decisions](relay-450.md), [station sequence](../electronics/Control/Sequence.md), [chain](../verification/distributed/review/LoadEnable.md) and [command contract](../verification/distributed/review/Master.md). S03 carries the key, clock and bus regulator. S02 is the pilot and S01 measures the near end. The cap connects S11/S12 to C2/C3 only at S03. C1/C4 are spare at the stations. Test with the common P2 broken. Neither communication nor the passive loop proves power-return integrity.

* [U8201](../electronics/Power/Limits.md#local-gate-supply) supplies 10 V on Power. Keep R91701 open. J570 to J670 carries BIAS_OK. Older looms carried gate voltage the other way. Verify D8201 drop and leakage, sustained versus fresh power-good, warm restart and overvoltage. START or PB9 can sustain the auxiliary supply. A failed steering diode can bypass both relays.
* Prove dead-bus pickup, correlated rise, the [R415 characterization pulse](characterization.md), retained charge, recovery and live-bus join under actual loads. Test a failed-on resistor path, missing DC transfer, welded contact and reverse current below fuse pickup. A timeout can deny a grant but cannot prove interruption or contact position.
* The owner accepts a wrong decision with valid progress pulses as a residual risk. One U1859 watchdog per station monitors loss of MCU or FPGA progress. U1880 and U711 gate eight commands. The [host predicate](../firmware/controls/interlock.h) consumes completed epochs. Actual driver timing and output withdrawal remain open. FPGA logic defaults all 16 outputs low. A trial estimate of 1,163 of 1,280 LUT equivalents does not show placement, routing or timing closure.
* The [Arm replay](../firmware/controls/network/README.md#pathspec-comparison) at `8afac24` preserves the original `ed542db` inputs and separately tests current PathSpec code. Three-station preparation increases from **16,912 to 23,731 instructions** and from **2,968 to 3,688 stack bytes**. Both fixtures reproduce. Neither includes the distributed watchdog service loop. No target application, installed MCU peripheral driver, programming image or timing proof exists.

## Reproduction

**Scope of the December replay.** The detached full `make verify` run targets `3ddad37`. Later measurement readers, the [grant check](../verification/distributed/review/Master.md) at `8a4c37a`, documentation and packaged files have separate checks. Record each result against its own revision. The detached run cannot certify a later delivery.

Run from a full Git checkout on Linux with Python assertions enabled. Check [tool versions and Make coverage](workflow.md#offline-checks), including KiCad 9.0.2 with footprint libraries and matching pcbnew, Icarus Verilog, Yosys with MachXO2 support and the [firmware tools](../firmware/README.md). Record the exact tested commit, scope, duration and failures. Use a clean detached checkout for milestone verification.

~~~sh
git status --short --branch
git rev-parse HEAD
git worktree list
make layout
make check
make verify KICAD_PYTHON=/usr/bin/python3
~~~

The broad suite also exercises earlier architectures. Use the following separate checks for the distributed interfaces and historical measurements. The [clock replay](../verification/clock-interface/README.md) at `3ddad37` pairs the old PCB with `69f3b0d` and independently checks the distributed clock endpoints. The [M1](../verification/metrology/README.md) and [K1](../verification/pack-limit/README.md) readers at `e038a5e` retain `d6ce2fb` and add separate live shunt, Kelvin, trip and limit checks. The optional AVR timing replay needs AVR GCC 14.2 and avr-libc 2.2.1.

~~~sh
python3 -B electronics/Power/check.py --check
python3 -B electronics/Control/check.py --check --full
python3 -B electronics/Interconnect/check.py --check
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/control.py
python3 -B verification/distributed/review/power.py
python3 -B verification/distributed/review/characterization.py
python3 -B verification/distributed/review/master.py --history
python3 -B verification/distributed/review/inverter.py
python3 -B tools/schematics.py --check
python3 -B verification/metrology/check.py --check
python3 -B verification/metrology/lands.py --check
python3 -B verification/pack-limit/check.py --check
python3 -B verification/pack-limit/check.py --check --avr
~~~

Run the [physical review](../physical/Review/README.md#reproduce) with ezdxf 1.4.5, FreeCAD 1.0 and NumPy. Use the [fabrication dependencies](../physical/Fabrication/README.md#reproduce-from-the-repository-root) for the separate native board build. The [package checks](../physical/Package/README.md#reproduce-from-the-checkout) cover exact delivery bytes and local links.

~~~sh
python3 -B physical/Review/check.py
python3 -B physical/Review/profiles.py
physical/Harness/run.sh ../Review/tooling.py
physical/Harness/run.sh ../Review/fit.py Packed
physical/Harness/run.sh ../Review/fit.py Deployed
/usr/bin/python3 -B physical/Fabrication/build.py --check
python3 -B physical/Purchasing/register.py
git diff --check
git status --short --branch
~~~

## Next owner

Check the latest user objective, [open contracts](interfaces.csv), revision and live issues first. The next independent system review is [#116](https://github.com/streydog-agent/modular-ups/issues/116). Resolve source capability, installation safety, thermal and fault limits, timing and supplier acceptance before an operating or build decision. Keep [#122](https://github.com/streydog-agent/modular-ups/issues/122) and [#127](https://github.com/streydog-agent/modular-ups/issues/127) open for independent reconciliation. No backlog item automatically starts work or grants permission.
