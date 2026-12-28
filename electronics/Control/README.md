# Station Control and local bias

**C2 · schematic review only · [engineering HOLD](../../docs/Signoff.csv).** This is the same station design at S01, S02 and S03. A key at S03 selects the only physical clock and RUN source. S02 is the fixed cold pilot. A different order, a fourth station, unknown calibration or an unavailable proof grants zero. No board build, programming, electrical test, purchase or release follows from these files.

Open [Control.kicad_sch](Control.kicad_sch) in KiCad 9. The index leads to 32 circuit sheets. [Control.kicad_sym](Control.kicad_sym), [C2.pretty](C2.pretty) and [WireHands.pretty](WireHands.pretty) accompany the project. The former PCB and [placement inventory](../Parts.csv) have deliberately not changed. [LayoutGap.csv](LayoutGap.csv) records 1,693 differences. That board cannot implement this circuit.

| Review | Evidence |
|---|---|
| Station operation and C5 contract | [Sequence](Sequence.md) · [MCU](MCU.csv) · [FPGA](FPGA.csv) · [Startup](Startup.csv) · [Timers](Timers.csv) |
| Harness and contact proof | [Boundary](Boundary.md) · [Endpoints](Endpoints.csv) · [C1](../Power/Boundary.md) · [Migration](Migration.csv) |
| Current, fault energy and physical allowance | [Budget](Budget.md) · [Supply](Supply.csv) · [C6 changes](Reconcile.csv) · [Package boxes](Size.csv) |
| Native projection | [Pinout](Pinout.csv) · [Netlist](Netlist.csv) · [BOM](BOM.csv) · [B8 basis](../../verification/distributed/review/Contracts.md) |

The native export contains **1,347 symbols, 4,237 pins, 1,004 fitted positions, 335 lands and eight physical inhibits** per station. Of the lands, 183 use TP references. They include every high-consequence timing and enable observation. Four Kelvin departures with TP numbers instead use wire lands. Every BOM row has the same population at all three stations. Reference numbers are local to the board. A candidate ordering string is a package and electrical proposal. Confirm availability, grade, dielectric, temperature, isolation, orientation and the exact manufacturer land drawing before reliance.

## Physical state

* [C3](../Interconnect/README.md) adds two isolated jaw domains, current and return tests, the 11 direct evidence wires and loaded contact logic on this same board. R31319 is absent. R31320 holds PROBE_OK low. The [C3 state replay](../Interconnect/Stroke.csv) treats this bridge hypothetically, never as fitted.

* R91501 and R91601 are missing. Each logic buck EN has only a 100 kΩ pull to PGND. R91701 leaves the gate regulator disabled by R91702. B5_PG can only sequence the second buck across the absent R91601.
* R535 and R546 are absent. The branch threshold lower arms R536/R547 remain grounded. The positive branch bias drives the peak cut in the hypothetical powered state. R8405 and R8408 have **no lands or substitute drives**. Do not confuse their numbers with TP8405 and TP8408.
* R8619 is absent, retaining FIRST_OK low independently of the provisional winding test. JP602 is absent and R8309 keeps the receiving side low. Its only other connections are the gate inputs, the C1 wire and the test pad. Neither processor can drive that net. C1 retains its own cuts and defaults.
* There is no central supply, positional starter tap, common logic return, permanent raw post divider or force path through Control. The battery raw side, isolated brick, both main poles, output switches, high-current tank, actual precharge timers and final clamps belong to [Power](../Power/README.md). Local PGND, the communications reference C4, the floating RUN supply, and the J677 AGND departure remain separate on Control. A working P2 challenge still belongs to C3.

## Why external logic remains

U1802 takes the complementary role checks, ordered progress, history of sixteen proofs, command and phase supervision, epoch work and serial decisions. The [dry submodule](history.v) exercises the new history subset. It does not implement or authorize an image. Qualifying compatible open-drain faults directly on RAILS_OK and BIAS_OK and moving stage history into U1802 reduced an internal 55-package interlock draft to 43 multiple-gate or dual-storage packages. Those 43 are 18 triple AND, four eight-input NAND, five quad AND, five quad OR, four hex inverters and seven dual flip-flops. They account for 1,821.05 mm² of package courtyard boxes before routing. The six small single ANDs on the separated launch paths, buffers, level conversion, pulse timers and single U1851 storage element are additional.

| Physical group | Why a function remains outside U1802 | Failure a simpler connection would admit |
|---|---|---|
| U1850/51/52/53/54/59, U1860–65 | Acceptance of one fresh raw edge, asynchronous PB8, late clock and raw-hold withdrawal across reset. One early AUX_EN also requests the MR translator. | A configuration reset clearing internal history, a 3.3 V drive into a 5 V CMOS input, or a late wake reusing an expired stroke. |
| U1880–83, U1886–90 | The working veto is independent of servicing firmware. Retain the cold key, positive rails, covers, airflow, returns, reset and pair history. Both stop switches must lose permission. | An FPGA pin stuck high surviving loss of P2 or a physical pressure contact. A role change could leave the former driver active. |
| U1873/74, U1840/41, U2601/2701, U1900–03 | Separate hardware gates on the two series launches, incompatible termination probes and the key. A missing key must leave clock and both launches dark even when command pads drive. | A stuck request could inject DC during traffic or start an unkeyed launcher. A common probe drive could join two pairs. |
| U1905–11, U1914/16, U1932/33/35, U1803 | One-way transfer out of the dark S7 code, hardware expiry of missing pulses and UVLO qualification before actual lock. | A frozen clock or SPI report concealing loss, or a dead endpoint reverting from active to a plausible passive resistance. |
| U1920–26/28/29 | Independently gate the precharge paths, latch each make only on a matched gap and require actual positive proofs before following switches. Some gates also serve clock or S7 challenges. | Stale logic on .27 or .32 activating a bypass, or a match appearing late after an invalid close request. |
| U1940/41, U617, U1854 | Reject pre-existing PA8, keep Q and the direct clear in series, and gate the actual output after the physical open. | A pending high PWM or autonomous peripheral could reach ISETD across a software stop. |
| U711/12, U708, U1807/08, U1855–57 | Isolate monitor pins from debug outputs, multiplex the reply, receive higher-voltage status, and form a wired asynchronous veto. | Debug drives on PB3/4 or PA15 asserting a proof, an overvoltage on a 3.3 V pin, or tying push-pull outputs together. |

All 71 nonreserved, bonded payload pads have assignments. Moving a direct test inside would require giving up an existing observation, serializing an asynchronous cut, or changing package. The dry fit still leaves room for ordinary scheduling only subject to C5 synthesis. No independent electrical isolation, stale output detection or retained physical stop is credited to logic area. Further consolidation must repeat reset, held-output and absent-rail challenges.

## Replay

From the repository root, with KiCad 9 and Python 3 available, run

```sh
python3 -B electronics/Control/check.py --check
python3 -B electronics/Control/check.py --check --full
```

The full command adds Icarus 12, vvp and Yosys 0.52 with ABC. `--write` instead of `--check` regenerates this one native design and derived tables. [station.py](station.py) composes the sheets. [draw.py](draw.py) renders the projects, local symbols, small custom footprint set and direct wires. The main checker reads **fresh KiCad XML** from both C1 and C2, runs all-severity ERC on C2, checks pin names, electrical types, numbers, bypasses, population and independent contacts, and verifies every physical package against the installed or local pad library. Replacing the source and its projection cannot silently bypass the independent [pin assertions](checks.py).

[Behavior](behavior.py) uses the exported gate pin numbers, flip-flop polarities and timer dividers. The dry counterfactual supplies good observations and permits an ideal wire across JP602 only in memory to expose downstream faults. A separate case keeps JP602 open. Tests include a dead 5 V feed with live gate bias, FPGA reset, stuck PA8, missing P2, overlapping commands, bad residuals, stuck progress, lost actual clock, timed-out handover and restored signals. Input levels stand in for analog, cable and contact behavior. A timer model or static cut cannot establish pulse aperture, propagation order, electrical interruption or fault coverage of a forged witness.

Keep the [frozen projections](../../verification/fixtures/central/Control/README.md) only for dated replays. C5 and C6 must retarget current firmware, assembly and end-to-end checks. The old central image, harness, current scale and pin plan are ineligible. [Issue 112](https://github.com/streydog-agent/modular-ups/issues/112) stays open through independent review.

### C5 and C6 integration boundary

Keep the phase-specific assertions in `firmware/sync/boards.py`, `firmware/consolidated` and `firmware/controls/network` as historical checks where they exercised the old central wiring. Add current assertions on the 64/100 pins, new role and shared RUN electronics, RC on actual feedback, active PB8 low, distinct PA8 and CMD_DIG, raw I²C, post-aperture age, launch timing and hard withdrawal. Preserve the adverse central vectors and ensure no image can select either obsolete pin plan. C5 owns the integrated logic fit, final enable history and actual host protocol.

C6 must reconcile `verification/distributed/systems`, `timing`, `network`, `limits`, `protection`, `storage`, `stability`, `verification/cold-tap`, `control-removals`, `pack-limit` and the consolidated station population. Use the full qualified sheet path until uniqueness of each local signal is proven. Deduplicate former carriers, ClockHead, SharedStation, Front, Tee, Jaw and interface electronics against the new field choices. Re-open the measured P2, ADC-error, phase, timing, load and physical release gates in [B8](../../verification/distributed/review/README.md). Keep historical tables explicitly dated wherever they feed old adverse cases. C2 has no authority over those callers.
