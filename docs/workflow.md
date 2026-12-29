# Working on the design

[Hardware](../README.md) · [Roadmap](roadmap.md) · [Requirements](requirements.md) · [GitHub issues](https://github.com/streydog-agent/modular-ups/issues) · [Milestones](https://github.com/streydog-agent/modular-ups/milestones)

Read the [current priority](../AGENTS.md#current-priority), [handoff](handoff.md) and [plan](implementation-plan.md). Check the actual branch, `HEAD`, uncommitted files and worktrees before changing anything. Use the [roadmap](roadmap.md) for issue dependencies and [requirements](requirements.md#evidence-for-decisions) for evidence standards. For local use of the extracted review files follow the [package guide](../physical/Package/README.md).

## Active branches and archived designs

The active design is `design/distributed-450`, branched from `main` at `26fc20b35c18c2f14d08493c9752dbcb4cdce60b`. Record the tested commit. [Four schematic projects](../electronics/drawings/README.md) in `electronics/` and [three routed layouts](../physical/Fabrication/README.md) in `physical/` describe the distributed kit. The [freeze review](../physical/Fabrication/README.md#electrical-change-boundary) compares `7abdb79` with routed inputs at `32e7c83`. The [complete model](../physical/Case/Kit.FCStd) includes the travel and deployment positions.

The studies in the next four sections are historical. Their centralized electronics, earlier assemblies under `mechanical/`, starter, shared rails and service fixtures use different wiring and populations. Reproduce them on the indicated revisions. Use the [current checks](#offline-checks) and [installation guidance](User-Manual.md#before-installation) for this kit.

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

Keep the active checkout on its assigned branch. For a historical comparison, inspect a commit with `git show` or create a detached worktree outside the checkout. For example, these commands compare the earlier DP1 and DP2 revisions without changing current files.

~~~sh
git diff --stat archive/dp1 archive/dp2 -- electronics/Power mechanical
git log --oneline --follow -- electronics/Power/Power.kicad_pcb
git worktree add --detach ../ups-baseline archive/dp1
~~~

Keep routine edits and intermediate revisions on the relevant branch. Use separate authorized branches for competing designs. Give each source and its generated files a single writer. Stage only the intended files. Keep backups, generated ZIPs and alternate project copies outside the tracked tree. Record the scoped tests and exact revision at handoff.

`main` is the integration baseline. Review changes and verify a clean combined revision before an authorized integration. Preserve any unique investigation history before retiring it. No merge, order or hardware release is part of the present review.

## Offline checks

Use Linux, Bash, GNU Make, Python 3.11+ with assertions enabled, GCC with UBSan, `diff` and a full Git checkout. Run from the repository root. Protect the files being compared by regenerating only in a separate worktree. Record versions, flags, exit status and the final working-tree status.

| Command | Scope and additional tools |
| --- | --- |
| `make layout` | Project structure, libraries, local models and links. This does no PCB routing or physical fit verification. |
| `make check` | Layout checks, host firmware, station arithmetic and a subset of the historical regressions. |
| `make electronics` | Power and Control schematic checks plus historical board, interface, shared-rail and assembly fixtures. KiCad CLI 9.0.2, matching pcbnew and stock libraries. |
| `make mechanical` | [Earlier centralized assemblies](../mechanical/README.md) in FreeCAD 1.0 with Python Part. Use the [current model checks](../physical/Review/README.md#reproduce) separately. |
| `make firmware` | [Inhibited code and timing trials](../firmware/README.md) with KiCad, pcbnew, Arm GNU, Icarus Verilog 12, Yosys 0.52 with ABC and Unicorn 2.1.4. |
| `make engineering` | [Engineering evidence](../verification/README.md) including current connection checks alongside historical timing, thermal and mechanical cases. Uses system Python, NumPy, SciPy and native CAD tools. |
| `make verify` | Layout, electronics, mechanical, firmware and engineering targets from the [Makefile](../Makefile). |

Also run the [distributed checks](handoff.md#reproduction), including the full Control tests, Interconnect, Inverter, drawings, separate K1 and M1 replays, and the [physical review](../physical/Review/README.md#reproduce). Check the [board package](../physical/Fabrication/README.md#reproduce-from-the-repository-root), [cost register](../physical/Purchasing/README.md#reproduce-and-check) and [delivery](../physical/Package/README.md#verify-the-delivery) against the exact input manifests. No one Make target covers the complete kit.

Keep archived Power and Control boards for their specific historical checks. The [Power comparison](../electronics/Power/LayoutGap.csv) reports 479 differences when the old PCB is compared with the live schematic. Use only the [current parity results](../physical/Fabrication/README.md#electrical-change-boundary) for the distributed boards. A successful replay validates those records within scope. Independent review and [stage decisions](Signoff.csv) still apply.

## Earlier records

Open the [last full tree](https://github.com/streydog-agent/modular-ups/tree/7fcb192cdc7b5420c7b140d3299a71171a463d19/) for paths cited in older issues and reports. For the current review use the [system requirements](requirements.md), [installed findings](../physical/Review/README.md) and [engineering evidence](../verification/README.md).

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
