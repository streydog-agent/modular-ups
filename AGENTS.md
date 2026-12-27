# Modular UPS engineering rules

Apply to this checkout and all subdirectories. The user's current instructions control scope. This file survives a context reset. Follow it even if earlier chat, temporary scripts and agent sessions have disappeared.

## Current priority

**Every decision requires [current evidence](docs/requirements.md#evidence-for-decisions). The owner retired Rev D in full.** Never infer a requirement from an old target, issue, fixture, pass/fail label or as-drawn setting. Separate user goals from physical limits. Cite the source and conditions, quantify margin and uncertainty, and name the missing evidence. Before adding, retaining or removing complexity, trace the credible failure and consequence, check existing coverage and evaluate the simplest alternative. A numerical crossing alone cannot justify a protection circuit.

**Start from `main`. If asked to continue engineering, take [#6](https://github.com/streydog-agent/modular-ups/issues/6) first.** Determine the allowable peak current versus pulse duration for **one hot LM5170 boost leg**. Report the first limiting component or the exact missing rating. This offline task can start now from the existing design. The prerequisites for closing #6 apply to integration, not to this first calculation.

This section sets the work order. Use [#90](https://github.com/streydog-agent/modular-ups/issues/90) for the owner's Power decisions, the assigned issue for acceptance criteria and [#89](https://github.com/streydog-agent/modular-ups/issues/89) for the schematic freeze. The [handoff](docs/handoff.md) records state. Historical study order, issue numbers and the sort order of GitHub results do not assign work. A specific user request or pause takes precedence.

### First batch

A single agent starts with #6. With authorized parallel work, launch #6 first and assign the other three independent checks against the **same main SHA**. These are the four `agent-ready` issues. Start with the evidence already in Git. Record assumptions explicitly where another result is pending.

| Issue and owner | First offline output | Where it goes |
|---|---|---|
| [#6](https://github.com/streydog-agent/modular-ups/issues/6) · Power | Trace [U501](electronics/Power/Power.kicad_sch) and the [station changes](electronics/distribution/Assembly/README.md). Bound each leg's permissible current vs time over temperature using the [winding study](verification/magnetics/Station.md), switches, shunt, diode, clamp and copper. | Send provisional limits, temperatures and unknowns to #7 and #46 immediately. Then integrate the other results. |
| [#44](https://github.com/streydog-agent/modular-ups/issues/44) · Metrology | Map shunts, sense polarity and fault coverage with and without M1, the proposed extra peak monitor. Identify blind or cancelling current paths. | Give #7 and #92 the measurement map and a failing example. |
| [#7](https://github.com/streydog-agent/modular-ups/issues/7) · Analog | Audit the [IPK calculation](verification/outer-loop/Peak.csv) against TI conditions. Bound detection, gate delay and current rise. State where extrapolation prevents a guarantee. | Compare actual peak to #6 after #44. Give #46 the credible waveform and timing range. |
| [#46](https://github.com/streydog-agent/modular-ups/issues/46) · Protection | Trace voltage limits by node and duration. Replay load rejection without active dumps using the issue's provisional cases, including loss of C502. | Rerun with #6 and #7 results and pass the cases to #47 for ripple and storage checks. |

**First decision.** Compare permissible and actual stress on one population. Derive current and timing limits for each path from its components and actual fault waveforms. Replay old cases for comparison only. Preserve independent lower battery limits, signed reverse protection and fault containment. Station discharge bleeders are optional under [#5](https://github.com/streydog-agent/modular-ups/issues/5).

**Handoff.** Report a reproducible table, sources and SHA, one adverse case, uncertainty and next owner. A failed bound or named data gap is useful. Return it before expanding scope. After the first batch reconcile #47 and the dependent checks in [the roadmap](docs/roadmap.md). Keep changes to circuitry, layout, manufacturing and powered work outside this opening batch. The previous broad campaign remains stopped.

## Start or resume

1. After reading the current priority above, read [the handoff](docs/handoff.md), then the relevant decision in [the architecture review](docs/architecture-review.md) and the affected rows of [the interface register](docs/interfaces.csv). Check [requirements](docs/requirements.md) and [release decisions](docs/Signoff.csv) before interpreting a result.
2. Run `git status --short --branch`, `git rev-parse HEAD`, `git log -3 --oneline` and `git worktree list`. Compare to the handoff. Inspect changed and untracked paths before writing. Preserve interrupted work. Verify running jobs and current issue state from live evidence. A remembered session ID or open issue is insufficient.
3. Restate the active user objective, scope, stop condition, branch, owner and next observable output. A pause survives compaction. Never restart a paused build campaign from the backlog. Resolve contradictory documents against the actual revision and flag discrepancies.
4. Use `main` as the integration baseline. Keep `design/value-450` separate. Record the assigned base SHA. Put competing architectures on separate branches. Keep one current design per branch. Do not merge alternatives, publish a release or discard work without authority.

## Work in small slices

- One slice answers one question or delivers one inspectable physical change. Identify the smallest go/no-go result before starting. Prefer an actual pin map, occupied placement, routed current loop or failing transition over a new general model. A review can conclude that a proposal fails.
- Record the task in the issue or handoff using the template below. A coordinator owns integration, shared budgets, interface decisions and sequencing. A contributor owns the implementation and local tests. An independent reviewer checks the most consequential assumption with a counterexample. Use these roles even when working alone and state when review is self-review.
- Delegate only when authorized. Use a single writer per path, including generators, generated children, common libraries, schematics, assembly registers and figures. Give agents explicit write scopes and read-only dependencies. Use separate worktrees for overlapping experiments. A blocked writer reports the conflict and returns useful read-only findings. Do not give several agents the same shared file.
- Freeze only the interfaces consumed by the slice. For a draft interface use a fixture with an explicit assumption. Only the integration owner changes shared contracts after checking both endpoints. Report the old and proposed values, units, tolerances, affected loads, pins, states, consumers, invalidated evidence and rollback. Preserve the old failure as a regression. Do not present a proposed interface or issue note as accepted.
- At the first material obstacle, send the reproducer and a bounded alternative. For a long slice, checkpoint after about 30 minutes or at a natural handoff. After two failed attempts from the same premise, re-evaluate that premise before growing the design or test suite. These are planning defaults, never automatic stop or permission gates.

## Resist scope growth

- Each new block needs a named fault or requirement, the actual energy path or performance deficit, why existing protection fails, the cheapest simpler alternative, and a way to falsify the fix. Consider removing the operating mode first. Manual restart and refusal of an unsupported load are legitimate outcomes. Keep battery, fire, electrical and stored-energy hazards explicit.
- Charge the change once against installed quantity, one-kit cash, power by state, available board area, packed volume, harness and timing. State what was removed. Mark unknowns. Use measured hardware and battery limits when available. No blanket current or wattage cap from a goal or fuse label.
- Keep one source of truth. Edit generator inputs and review generated changes together. Use targeted diffs and compact summaries. Add durable data only when needed to reproduce a decision. Never replace an adverse case with an easier one just to pass.
- An unresolved qualification blocks claims that depend on it. Continue appropriate offline work in the authorized scope. Preserve open inhibits and existing release gates. A simulation, issue close, merge or zero ERC count grants no authority to buy, fabricate, program or energize.

## Check and integrate

| When | Default check | Evidence |
|---|---|---|
| Local edit | `git diff --check`, `make layout` and the smallest changed assertion, aim under 10 s | File/link integrity and specific regression. Layout here checks repository structure, not PCB routing. |
| Slice handoff | Relevant direct checker and one adverse vector, aim under 60 s | Real endpoint or generated artifact versus requirement, elapsed time and exit status |
| Integration | Changed producer plus all affected consumers and `make check`, aim under 5 min | Combined clean revision and unresolved differences |
| Milestone or shared foundation change | Clean detached `make verify` plus missing issue-specific replays and independent review | Exact SHA, tool versions, command results and clean-tree check |

Time targets guide test design. Never truncate a required check or convert a timeout to a pass. Run one broad job per revision. Do not invalidate unrelated work. Reuse results only when source, dependencies, contracts, tool versions and flags still match. Check the actual Makefile and scripts for coverage. For example K1 requires `python3 -B verification/pack-limit/check.py --check` separately on the reviewed baseline. Hardware and timing claims require the corresponding physical evidence.

Stage only owned files. Check staged paths, whitespace and unexpected regeneration. Record the tested SHA and distinguish local, committed, published, independently reviewed and released. With issue-update authority, update the relevant issue at handoff with evidence, residual blockers, owner and next check. Close only demonstrated acceptance criteria. Leave physical tasks open.

## Task and handoff template

Use one short record per active slice. Keep [the handoff](docs/handoff.md) current at a change of owner, pause, material decision or before a reset. Replace superseded status, let Git retain history. If told to stop, stop work immediately. Preserve any unfinished state and report it without restarting jobs.

~~~text
Objective / issue / stop condition
Base branch + SHA / contract rows / assumptions
Writer / allowed paths including generated outputs / reviewer
Deliverable / pass criterion / one failure that must be rejected
Budget changes / remaining uncertainty
Tests, tools, duration and exit status / last verified SHA
Dirty paths / active jobs / published evidence / issue status
Decision / next owner and first action if authorized
~~~

Track progress by resolved interfaces, complete placed functions, routed critical paths, measured margins and remaining cost or fit gaps. Commit count, generated rows and agent-hours are activity measures.
