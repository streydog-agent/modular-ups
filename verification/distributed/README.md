# Distributed study index

**Offline comparison only.** Follow the [handoff](../../docs/handoff.md), [interface register](../../docs/interfaces.csv) and [holds](../../docs/Signoff.csv). The three-station reference is still inhibited. A study revision identifies what was compared. It gives no authority to build, program, power or change a release status. [A4](https://github.com/streydog-agent/modular-ups/issues/102) follows the complete schematic review at [C6](https://github.com/streydog-agent/modular-ups/issues/116).

| Evidence | Revision on design/distributed-450 | First input to review |
|---|---|---|
| [A1 #99](systems/README.md) | [d134ef7](https://github.com/streydog-agent/modular-ups/commit/d134ef70ae074e452ed9f5f272c9cc122d502503), clock pins revised in A3 | [Transfer of every central function](systems/Allocation.csv) and [cold dependencies](systems/Dependencies.csv) |
| [A2 #100](bias/README.md) | [e57e169](https://github.com/streydog-agent/modular-ups/commit/e57e169290d136d93632184eec579ae09a8b96d9) | [Separate raw wake, local bias and interruptions](bias/Stages.csv). Carry revised A3 and B5 loads |
| [A3 #101](timing/README.md) | [5750ccb](https://github.com/streydog-agent/modular-ups/commit/5750ccb7b06ccaa73c3410f0e541d76b81691cb7) | [End contact and cap assignments](timing/Pins.csv). Physical fit, independent withdrawal and foreign-return exclusion remain open |
| [B1 #103](limits/README.md) | [f5f1efe](https://github.com/streydog-agent/modular-ups/commit/f5f1efe95d273db1399d75da7cf996f7176739c0) | [Pending energy](limits/Pending.csv) and [simultaneous winding currents](limits/Phase.csv). Revise losses for B2/B5 before reuse |
| [B2 #104](protection/README.md) | [932d65f](https://github.com/streydog-agent/modular-ups/commit/932d65f50982e0a21905b6f70aefd74ba596f065) with [04778d3 correction](phase/README.md) | [Independent raw and signed vetoes](protection/Circuit.md), [thresholds](protection/Thresholds.csv), [phase stress](phase/Tracking.csv) |
| [B3 #105](storage/README.md) | [0d9e912](https://github.com/streydog-agent/modular-ups/commit/0d9e91274e6e1bb87b1bf6f1c50904fcc905932e) | [Islands](storage/Island.csv), [native retry and independent break](storage/Restart.md), [stored energy](storage/Limits.md) |
| [B4 #106](startup/README.md) | [4463ccc](https://github.com/streydog-agent/modular-ups/commit/4463cccad05ae5a7805a9071f21186dc4c040bd0) | [Endpoint pins](startup/Pins.csv), [precharge](startup/Circuit.md), [guarded outlet](startup/Outlet.md) |
| [B5 #107](network/README.md) | [3b306ef](https://github.com/streydog-agent/modular-ups/commit/3b306ef18797f5f2f704d984c5401e1257024381) | [Pins](network/Pins.csv), [line tests](network/Lines.md), [frames](network/Frames.csv), [phase edges](network/Phases.csv), [apertures](network/Ages.csv), [loss energy](network/Loss.csv) |
| [B6 #108](stability/README.md) | [ae06f8f](https://github.com/streydog-agent/modular-ups/commit/ae06f8fd870e91476bc00e589853de110d008da8) | [Revised handoff](stability/Handoff.csv), [current limits](stability/Power.csv), [survivor exposure](stability/Loss.csv) |
| [B7 #109](fit/README.md) | [60944f2](https://github.com/streydog-agent/modular-ups/commit/60944f2f46b3f429b5e21f65aa07cc6d0dd127b7) | [All poses](fit/Gauges.csv), [paths](fit/Paths.csv), [cold joints](fit/Joints.md), [airflow](fit/Cooling.md) |
| [B8 #110](review/README.md) | A1–B7 together at 60944f2, plus B2 correction at [04778d3](https://github.com/streydog-agent/modular-ups/commit/04778d34456c7e76fd32084f1b3f5d3a0ad82639) | [Phase C input](review/Contracts.md), [physical routes](review/Routes.csv), [board pairs](review/Pairs.csv), [independent replays](review/check.py) |

## Technical B decision

Proceed with inhibited native schematics. [B8](review/README.md) supersedes the preceding numeric assumptions for the combined N3 trial and records which earlier evidence fails. C1/C2 must move the tank to Power and change both command and independent pickup together. C3 must exclude a false P2 return and key out legacy mates. C4 must maintain a dark endpoint before bias, prove actual protected delivery and re-coordinate the collector. C5 must reject the earlier command and appointment versions. C6 reviews all actual nets, roles and omissions before any price work.

**HOLD** the protected 450 W claim, case fit, return proof, post-vote increase, physical isolation, clocks and command authority. The optimistic upper gauge is 30.821 L. At the adverse outlet screen, 450 W OEM gives 441.762 W protected. Neither changes the goals. No discount for losing inventory or a station function.

## Clean technical B review

Detached 60944f2, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, GCC/G++ 14.2.0, Icarus 12, Yosys 0.52, Arm GNU 14.2.1 and KiCad 9.0.2. A1 `systems/check.py`, A2 `bias/check.py --check`, A3 `timing/check.py --rtl`, B1–B6 `check.py --check` in their study folders (B5 with `--full`) replayed in 306 s total. B7 `fit/check.py --check` passed in 26.8 s, `sh verification/distributed/fit/freecad.sh --check` in 13.0 s, and `python3 -B mechanical/fixtures/station/project.py` in 0.33 s. Clean after these checks. The historical station projection fixes the old catalog comparison only. K1 separately still stops at missing U90108. Do not infer a full-suite pass. At 04778d3 `python3 -B verification/distributed/phase/check.py --check` completed in 2.68 s. Run the B8 command separately as shown in [reproduction](review/README.md#reproduction).

## Clean technical A review

Detached 5750ccb used KiCad 9.0.2, Python 3.13.5 for KiCad and 3.12.14 for host work, GCC 14.2.0, Arm GNU 14.2.1, Unicorn 2.1.4, Icarus 12 and Yosys 0.52. The worktree was clean before and after. A first legacy drill export exited 139. The direct electronics retry and clean suite rerun passed that stage without source changes. The rerun of `make verify` stopped after 27 min 29 s at the inherited station catalog. [C6 recorded the remaining failures and owners](https://github.com/streydog-agent/modular-ups/issues/116#issuecomment-8144678010).

* **B7/C3.** The station catalog compares 181 current parts with 169 placement rows, with 25 new and 13 retired references. Materials review repeats that failure. The independent mechanical audit passed.
* **C2/C3.** K1's metrology generator expects missing U90108. Its separate terminal check expects 280 pins over SensePack and SenseProof. The current distribution export contains zero. All 58 host cases independently matched. Keep the failed mapping visible.
* **C5.** `make firmware` stops at three stale preparation counts. The MCU readback comparison passes but four emulation rows differ. Reset stack rose to 2992 bytes. All 36 cases remained at zero peripheral writes and zero watts. The inherited transfer and jitter comparisons match all 324 outputs.
* **Separate passes.** Full engineering 6 min 2 s, full sync 3 min 57 s, A1 and A2 each under 1 s, A3 with RTL 32 s, consolidated controller full 2 min 50 s. These do not clear the failed comparisons or qualify any new wiring.
