# Working on the design

[Hardware](../README.md) · [Roadmap](roadmap.md) · [Requirements](requirements.md) · [GitHub issues](https://github.com/streydog-agent/modular-ups/issues) · [Milestones](https://github.com/streydog-agent/modular-ups/milestones)

Read the [current priority](../AGENTS.md#current-priority), [handoff](handoff.md) and [plan](implementation-plan.md). Start with [A1 · #99](https://github.com/streydog-agent/modular-ups/issues/99) when assigned. Use [the roadmap](roadmap.md) for prerequisites, [B8 · #110](https://github.com/streydog-agent/modular-ups/issues/110) for the architecture decision and [C6 · #116](https://github.com/streydog-agent/modular-ups/issues/116) for schematic freeze.

## Active branches and archived designs

Use `design/distributed-450` for the offline A–C work and final cost review. Its base is `main` at `26fc20b35c18c2f14d08493c9752dbcb4cdce60b`. Record the tested SHA with every assignment. The electrical reference is [69b63e5](https://github.com/streydog-agent/modular-ups/commit/69b63e56a6d6212de240b9b2148ab60a67953a89). Keep the [drawing index](../electronics/drawings/README.md) and KiCad source on the same revision. Follow the [workflow below](#one-checkout-one-design) for future major investigations.

| Preserved tip | Relation to main |
|---|---|
| [archive/compact-450](https://github.com/streydog-agent/modular-ups/tree/archive/compact-450) | Integrated compact design and drawing publication |
| [archive/power-simplification](https://github.com/streydog-agent/modular-ups/tree/archive/power-simplification) | Integrated Power and OVPA review |
| [archive/control-consolidation](https://github.com/streydog-agent/modular-ups/tree/archive/control-consolidation) | Integrated one MCU and one FPGA per station |
| [archive/value-450](https://github.com/streydog-agent/modular-ups/tree/archive/value-450) | Separate cost experiment with three unique commits. Compare on equal scope before reusing any result. |

Earlier references remain at `archive/dp1`, `archive/dp2`, `archive/field-fuses`, `archive/aux-power`, `archive/shared-rails` and `archive/module-one-start`. Fetch with `git fetch origin --tags --prune`. Inspect a tag with `git show archive/value-450` or a detached worktree. Before retiring an investigation, verify ancestry, open reviews, uncommitted work and the exact published tag. Never silently merge a competing architecture.

## Review the first-module start

`archive/module-one-start` builds on `archive/shared-rails` at `755f37c`. Inspect [the sequence](startup.md), [the routed carrier](../electronics/Carrier/Carrier.kicad_pro), [the head and station schematic studies](../electronics/distribution/README.md), and [the FreeCAD assembly](../mechanical/Startup.FCStd). Use `git diff --stat 755f37c 1f12386` to review this change alone. Run `make check` for the host checks, including the startup replay, or `make verify` for the CAD and firmware suite.

## Review the shared rails

`archive/shared-rails` starts at `b4948e2` on `archive/aux-power`. Review its [new projects, terminal map and assembly changes](../electronics/distribution/README.md) first. The original board and interface projects remain inputs to the variant generator. The base mechanical assemblies and firmware cover the earlier geometry and controls. See the [packed envelope study](../mechanical/Shared.md) for the separate FreeCAD replay. An extracted checkout needs no Git history.

~~~sh
git diff --stat b4948e2 755f37c
make check
make electronics
make engineering
~~~

The [shared-rail checks](../electronics/distribution/check.py) compare registered inputs and pins, mutate the wiring and trace supply loss. The electronics target reruns ERC and netlist extraction and creates disposable KiCad review variants. The [load and voltage study](../verification/shared/README.md) includes the signed common return and distant tap limits. A passing replay leaves all physical work on hold.

## Review the auxiliary power branch

This earlier study is retained for comparison. The shared-rail design supersedes its diagram and supply population.

`archive/aux-power` starts at `f4137c8` on `archive/field-fuses`. Use the earlier commit to review the intermediate design in isolation.

~~~sh
git worktree add --detach ../ups-aux b4948e2
cd ../ups-aux
git diff --stat f4137c8 HEAD
python3 -B verification/domains/check.py --check
python3 -B verification/domains/challenges.py
~~~

1. In the earlier worktree follow `docs/PowerDomains.svg` through [the four auxiliary sheets](../electronics/interfaces/Auxiliary.md). Check the positive rail **and** its return against [Signals](../electronics/interfaces/Signals.csv) and [Pins](../electronics/interfaces/Pins.csv).
2. Open [Auxiliary](../mechanical/Auxiliary.FCStd), [Source](../mechanical/Source.FCStd) and [Deployed](../mechanical/Deployed.FCStd) in FreeCAD 1.0. Compare the package gauges with the [physical allowances](../electronics/interfaces/Envelopes.csv). They account for the same parts.
3. Compare [hold times](../verification/domains/Stores.csv) and [fault sensitivities](../verification/domains/README.md) with the [release criteria](requirements.md#auxiliary-power). Keep the inhibits open. The [offline checks](#offline-checks) include verification of the unchanged phase schedule.

## Review the field-fuse branch

`archive/field-fuses` starts at `8a58681`, the DP2 merge on `main`. To inspect that change alone, use a separate worktree. An extracted archive already contains the project files and needs no Git commands.

~~~sh
git worktree add --detach ../ups-fuses f4137c8
cd ../ups-fuses
git diff --stat 8a58681 HEAD
~~~

1. In FreeCAD 1.0 compare [Source](../mechanical/Source.FCStd) with [Service](../mechanical/Service.FCStd). Review the [access trials](../mechanical/reports/FuseAccess.csv) for both cartridges and the [fit margins](../mechanical/reports/FuseFit.csv).
2. In KiCad 9 open [Disconnect](../electronics/interfaces/Disconnect/Disconnect.kicad_pro) and choose **Fuses** in the schematic hierarchy. Match the [sheet, p. 6](../electronics/drawings/archive/StationInterfaces-Schematic.pdf#page=6) to [T14 through T17](../mechanical/reports/FuseRuns.csv) and the [interface parts](../electronics/interfaces/Parts.csv).
3. Run `python3 -B verification/fuses/check.py --check` from the repository root for the [cost, heat and energy checks](../verification/fuses/README.md). Review the [service hold](requirements.md#fuse-service) alongside the results.

## One checkout, one design

`main` follows the accepted design. Use `archive/dp1` for the baseline with formed copper links and `archive/dp2` for the direct-mount change merged into `main`. Both use the same paths. Close the editors and commit local work before switching. To open the baseline and then return to `main`, run the following from a clone.

~~~sh
git fetch origin --tags
git switch --detach archive/dp1
git switch main
~~~

Compare the designs without changing your working tree. To inspect both at once, add a separate worktree outside this repository with `git worktree add --detach ../ups-baseline archive/dp1`.

~~~sh
git diff --stat archive/dp1 archive/dp2 -- electronics/Power mechanical
git log --oneline --follow -- electronics/Power/Power.kicad_pcb
~~~

Start a branch for a major investigation that could be accepted or abandoned. Keep routine edits and intermediate revisions in commits on the relevant branch. Choose a descriptive name in place of the example.

~~~sh
git switch main
git pull --ff-only
git switch -c design/cooling-study
~~~

Edit the existing files in place. Commit changes and their evidence together. Keep backups, generated ZIPs and alternate copies of projects outside the tracked tree. Keep an investigation on its temporary branch during active evaluation. After a decision, preserve any unique work with a published tag before retiring the branch. For an accepted design, review differences and verification results, then integrate from a clean, up-to-date `main`.

~~~sh
git switch main
git pull --ff-only
git diff --stat main...design/cooling-study
git merge --no-ff design/cooling-study
make verify
~~~

## Offline checks

Run `make check` from the repository root on Linux with GNU Make, Bash, Python 3.11+, GCC with UBSan and `diff`. It checks the links, project structure, local models, host firmware tests and a subset of the engineering evidence.

Run `make verify` for the full suite or choose one area below. Leave Python assertions enabled. Regenerate records and save CAD files in a separate worktree to protect the evidence being checked.

| Command | Scope and tools |
| --- | --- |
| `make electronics` | [Two shared-rail projects and generated variants, plus six base routed boards and 20 input interface projects](../electronics/README.md) with KiCad CLI 9.0.2, matching pcbnew and stock libraries |
| `make mechanical` | [Assembly and service pose checks](../mechanical/README.md) with FreeCAD 1.0 and its Python Part module |
| `make firmware` | [Inhibited controls](../firmware/README.md) with KiCad 9.0.2, pcbnew, GCC, UBSan, ARM GNU, Icarus Verilog 12, Yosys 0.52 with ABC and Unicorn 2.1.4 |
| `make engineering` | [Engineering evidence](../verification/) with Python 3.11+, NumPy, SciPy and native CAD tools |

A passing run checks the recorded digital evidence. Independent engineering review and separate [stage decisions](Signoff.csv) still apply.

## Earlier records

Open the [last full tree](https://github.com/streydog-agent/modular-ups/tree/7fcb192cdc7b5420c7b140d3299a71171a463d19/) for paths cited in older issues and reports. For the current review use the [system requirements](requirements.md), [technical findings](design.md) and [engineering evidence](../verification/).

| Find | Original Git record |
| --- | --- |
| Historical tasks, decisions and qualification cases | [Issue index](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/ROADMAP.md#issue-index) · [Evidence index](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/TRACEABILITY.md) · [Retired decision log](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/verification/issues.csv) |
| Design history before the two-phase source | [Withdrawn specification, history only](https://github.com/streydog-agent/modular-ups/blob/537e14d2f69b433c8862e9e335ab8efb31d26cdd/docs/specification.md) · [Historical drawing set](https://github.com/streydog-agent/modular-ups/tree/40883c36e9ea2e3ff3032b6cf02ade2d8a68cdf7/) · [L3.2](https://github.com/streydog-agent/modular-ups/tree/61c923b27df8a1be64fabf5c685ceb56c52dfce6/) · [Nine boards](https://github.com/streydog-agent/modular-ups/tree/16d4b7130cdd66937595f58b5cc85fb809981b61/boards/) · [Control C and APL90](https://github.com/streydog-agent/modular-ups/tree/68cbfee39b45a1fd6aa1fb26ae2f91dbf6bf61af/consolidation/) |
| Single-phase compact kit and cost studies | [Kit overview](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/README.md) · [Planning package](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/BUILD_PACKAGE.md) · [Design-to-cost study](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/design-to-cost/) |
| Housing and transport records | [#66](https://github.com/streydog-agent/modular-ups/issues/66) [Source traveler](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/source/Traveler.csv) · [#67](https://github.com/streydog-agent/modular-ups/issues/67) [Controller traveler](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/controller/Traveler.csv) · [#75](https://github.com/streydog-agent/modular-ups/issues/75) [Case and tail drawings](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/kit-hardware/Drawings.pdf) |
| Earlier production planning | [#69](https://github.com/streydog-agent/modular-ups/issues/69) [PCB records](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/pcba/) · [#70](https://github.com/streydog-agent/modular-ups/issues/70) [Harnesses](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/harnesses/) · [#71](https://github.com/streydog-agent/modular-ups/issues/71) [Earlier bill of materials](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/purchasing/Order.csv) · [#74](https://github.com/streydog-agent/modular-ups/issues/74) [Package audit](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/package/) |
| Original two-phase handoffs | [DP1 · `9989602`](https://github.com/streydog-agent/modular-ups/tree/998960286ecdc7aae940325cd10ee413f7c4364e/dual-phase/) · [DP2 · `7fcb192`](https://github.com/streydog-agent/modular-ups/tree/7fcb192cdc7b5420c7b140d3299a71171a463d19/direct-mount/) |

These links are for comparison only. The earlier purchasing, fabrication, assembly and commissioning records do not apply to this branch.

For offline retrieval use `git show 1b243a9:ROADMAP.md` or `git worktree add --detach ../ups-history 7fcb192`. To regenerate the original DP2 PDF from history, use the handoff's [tool requirements](https://github.com/streydog-agent/modular-ups/blob/7fcb192cdc7b5420c7b140d3299a71171a463d19/direct-mount/README.md) and this command sequence from a full clone. The generated PDF cites paths in that historical checkout.

~~~sh
git worktree add --detach ../ups-review 7fcb192
out="$(mktemp -d)"
(cd ../ups-review && python3 -B direct-mount/package/brief.py "$out")
~~~
