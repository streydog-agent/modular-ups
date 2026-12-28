# Station Control and local bias

**C2 · schematic review only · [engineering HOLD](../../docs/Signoff.csv).** This is the same station design at S01, S02 and S03. A key at S03 selects the only physical clock and inverter command source. S02 is the fixed cold pilot. A different order, a fourth station, unknown calibration or an unavailable proof grants zero. No board build, programming, electrical test, purchase or release follows from these files.

Open [Control.kicad_sch](Control.kicad_sch) in KiCad 9. The index leads to 29 circuit sheets. [Control.kicad_sym](Control.kicad_sym), [C2.pretty](C2.pretty) and [WireHands.pretty](WireHands.pretty) accompany the project. The former PCB and [placement inventory](../Parts.csv) have deliberately not changed. [LayoutGap.csv](LayoutGap.csv) records 1,555 differences. That board cannot implement this circuit.

| Review | Evidence |
|---|---|
| Station operation and C5 contract | [Sequence](Sequence.md) · [MCU](MCU.csv) · [FPGA](FPGA.csv) · [Startup](Startup.csv) · [Timers](Timers.csv) |
| Harness and contact proof | [Boundary](Boundary.md) · [Endpoints](Endpoints.csv) · [C1](../Power/Boundary.md) · [Migration](Migration.csv) |
| Current, fault energy and physical allowance | [Budget](Budget.md) · [Supply](Supply.csv) · [C6 changes](Reconcile.csv) · [Package boxes](Size.csv) |
| Native projection | [Pinout](Pinout.csv) · [Netlist](Netlist.csv) · [BOM](BOM.csv) · [B8 basis](../../verification/distributed/review/Contracts.md) |

The native export contains **1,206 symbols, 3,818 pins, 878 fitted positions, 320 lands and eight physical inhibits** per station. Of the lands, 176 use TP references. They include every high-consequence timing and enable observation. Four Kelvin departures with TP numbers instead use wire lands. Every BOM row has the same population at all three stations. Reference numbers are local to the board. A candidate ordering string is a package and electrical proposal. Confirm availability, grade, dielectric, temperature, isolation, orientation and the exact manufacturer land drawing before reliance.

## Load and command changes

[Load](Load.kicad_sch) replaces four sheets and removes 126 fitted positions per station relative to 9cc5985. The powered end shunt, secondary interlock, two series launch channels, 15 V rail and electronic S7 stops are gone. [C3](../Interconnect/README.md) carries both pairs past each station. Never mix previous wiring with this pinout.

* S3 and S4 carry one maintained, keyed command to the [inverter](../Inverter/README.md). K2601 and K2602 select both poles. U1883 also requires local permission, export proof and the passive interlock. A low command allows station startup and regulation.
* S7 and S8 carry the passive latch, stop and end resistor loop. K90070 and K90071 select the master only. U9012 senses on local 5 V and feeds the direct veto and U1802.12 through a 3V3 open-drain output. U704 supervises 5 V independently. The key must see a low while unexcited and a valid code before line acceptance. See [line margins](Budget.md) and [unintended return paths](Boundary.md).
* Each station must receive new validated CAN commands. [U1802 logic](history.v) checks the serial handoff from U701, ordinal and local timeout. [C5](Sequence.md) still owes the actual CAN stack, complete firmware, regulator, timing proof and integrated image. A follower trip no longer opens a distributed hardware stop loop. The other stations rely on fresh votes or expiry.

## Physical state

* [C3](../Interconnect/README.md) adds two isolated jaw domains, current and return tests, the 11 direct evidence wires and loaded contact logic on this same board. R31319 is absent. R31320 holds PROBE_OK low. The [C3 state replay](../Interconnect/Stroke.csv) treats this bridge hypothetically, never as fitted.

* R91501 and R91601 are missing. Each logic buck EN has only a 100 kΩ pull to PGND. R91701 leaves the gate regulator disabled by R91702. B5_PG can only sequence the second buck across the absent R91601.
* R535 and R546 are absent. The branch threshold lower arms R536/R547 remain grounded. The positive branch bias drives the peak cut in the hypothetical powered state. R8405 and R8408 have **no lands or substitute drives**. Do not confuse their numbers with TP8405 and TP8408.
* R8619 is absent, retaining FIRST_OK low independently of the provisional winding test. JP602 is absent and R8309 keeps the receiving side low. Its only other connections are the gate inputs, the C1 wire and the test pad. Neither processor can drive that net. C1 retains its own cuts and defaults.
* There is no central supply, positional starter tap, common logic return, permanent raw post divider or force path through Control. The battery raw side, isolated brick, both main poles, output switches, high-current tank, actual precharge timers and final clamps belong to [Power](../Power/README.md). Local PGND, the communications reference C4, and the J677 AGND departure remain separate on Control. A working P2 challenge still belongs to C3.

## Why external logic remains

U1802 handles complementary role checks, ordered progress, retained evidence and local command expiry in a [dry submodule](history.v). Additional timing, telemetry and internal validation logic remain to be integrated. The default build folds all four enabling outputs to zero.

| Physical group | Why a function remains outside U1802 | Failure a simpler connection would admit |
|---|---|---|
| U1850/51/52/53/54/59, U1860–65 | Acceptance of one fresh raw edge, asynchronous PB8, late clock and raw-hold withdrawal across reset. One early AUX_EN also requests the MR translator. | A configuration reset clearing internal history, a 3.3 V drive into a 5 V CMOS input, or a late wake reusing an expired stroke. |
| U1880–83, U1886–90 | The working veto is independent of servicing firmware. Retain the cold key, positive rails, covers, airflow, returns, reset and command history. Hardware also qualifies the load driver. | An FPGA pin stuck high surviving loss of P2 or a physical pressure contact. A role change could leave the former driver active. |
| U1873/74, U1840/41, U1900–03 | Gate termination tests and clock drive with the physical key. | Unkeyed transmission or an active probe joining two traffic pairs. |
| U9012, U1910/11, U1914/16, U1932/33/35, U1803 | Sense the passive loop, enforce one-way acquisition and require actual SYNCOUT edges. | A frozen command or SPI response concealing loss of the clock or a mechanical stop. |
| U1920–26/28/29 | Independently gate the precharge paths, latch each make only on a matched gap and require actual positive proofs before following switches. Some gates also serve clock checks. | Stale logic on .27 or .32 activating a bypass, or a match appearing late after an invalid close request. |
| U1940/41, U617, U1854 | Reject pre-existing PA8, keep Q and the direct clear in series, and gate the actual output after the physical open. | A pending high PWM or autonomous peripheral could reach ISETD across a software stop. |
| U711/12, U708, U1807/08, U1855–57 | Isolate monitor pins from debug outputs, multiplex the reply, receive higher-voltage status, and form a wired asynchronous veto. | Debug drives on PB3/4 or PA15 asserting a proof, an overvoltage on a 3.3 V pin, or tying push-pull outputs together. |

Six formerly assigned FPGA pins are now disconnected. The retained field packages also implement the C3 release tests. No independent electrical isolation, stale output detection or retained physical stop is credited to logic area. Further consolidation must repeat reset, held-output and absent-rail challenges.

## Replay

From the repository root, with KiCad 9 and Python 3 available, run

```sh
python3 -B electronics/Control/check.py --check
python3 -B electronics/Control/check.py --check --full
```

The full command adds Icarus 12, vvp and Yosys 0.52 with ABC. `--write` instead of `--check` regenerates this one native design and derived tables. [station.py](station.py) composes the sheets. [draw.py](draw.py) renders the projects, local symbols, small custom footprint set and direct wires. The main checker reads **fresh KiCad XML** from both C1 and C2, runs all-severity ERC on C2, checks pin names, electrical types, numbers, bypasses, population and independent contacts, and verifies every physical package against the installed or local pad library. Replacing the source and its projection cannot silently bypass the independent [pin assertions](checks.py).

[Behavior](behavior.py) uses the exported gate pin numbers, flip-flop polarities and timer dividers. The dry counterfactual supplies good observations and permits an ideal wire across JP602 only in memory to expose downstream faults. A separate case keeps JP602 open. Tests include a dead 5 V feed with live gate bias, FPGA reset, stuck PA8, missing P2, overlapping commands, bad residuals, stuck progress, lost actual clock, invalid interlock, follower load requests and restored signals. Input levels stand in for analog, cable and contact behavior. A timer model or static cut cannot establish pulse aperture, propagation order, electrical interruption or fault coverage of a forged witness.

Keep the [frozen projections](../../verification/fixtures/central/Control/README.md) only for dated replays. C5 and C6 must retarget current firmware, assembly and end-to-end checks. The old central image, harness, current scale and pin plan are ineligible. [Issue 112](https://github.com/streydog-agent/modular-ups/issues/112) stays open through independent review.

### C5 and C6 integration boundary

Keep the phase-specific assertions in `firmware/sync/boards.py`, `firmware/consolidated` and `firmware/controls/network` as historical checks where they exercised the old central wiring. Add current assertions on the 64/100 pins, keyed load and passive interlock, RC on actual feedback, active PB8 low, distinct PA8 and CMD_DIG, raw I²C, post-aperture age, handoff timing and hard withdrawal. Preserve the adverse central vectors and ensure no image can select either obsolete pin plan. C5 owns the integrated logic fit, final enable history and actual host protocol.

C6 must reconcile `verification/distributed/systems`, `timing`, `network`, `limits`, `protection`, `storage`, `stability`, `verification/cold-tap`, `control-removals`, `pack-limit` and the consolidated station population. Use the full qualified sheet path until uniqueness of each local signal is proven. Deduplicate former carriers, ClockHead, SharedStation, Front, Tee, Jaw and interface electronics against the new field choices. Re-open the measured P2, ADC-error, phase, timing, load and physical release gates in [B8](../../verification/distributed/review/README.md). Keep historical tables explicitly dated wherever they feed old adverse cases. C2 has no authority over those callers.
