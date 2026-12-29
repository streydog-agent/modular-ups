# Modular UPS engineering rules

Apply to this checkout and all subdirectories. The user's current instructions control scope. This file survives a context reset. Follow it even if earlier chat, temporary scripts and agent sessions have disappeared.

## Current priority

**Distributed 450 W · offline design review on `design/distributed-450`.** The owner resumed the work after the schematic checkpoint. The current deliverable is the [review package](physical/Package/README.md), [whole-kit review](physical/Review/README.md) and [handoff](docs/handoff.md). Preserve `main`, the unmerged branch, all [open links](physical/Interface.md#ownership-and-milestones) and [release holds](docs/Signoff.csv). Inert fit is pending. Manufacture remains at zero units and electrical work at zero joules. No ordering, fabrication, assembly, programming, physical testing, service or power.

**Every decision requires [current evidence](docs/requirements.md#evidence-for-decisions). The owner retired Rev D in full.** Never infer a requirement from an old target, issue, fixture, pass/fail label or as-drawn setting. Separate user goals from physical limits. Cite the source and conditions, quantify margin and uncertainty, and name the missing evidence. Before adding, retaining or removing complexity, trace the credible failure and consequence, check existing coverage and evaluate the simplest alternative. A numerical crossing alone cannot justify a protection circuit.

Use the [implementation plan](docs/implementation-plan.md), [interface register](docs/interfaces.csv) and [roadmap](docs/roadmap.md) for the active design. The previous A1–A3 assignments are historical. Open issues describe remaining evidence. They do not by themselves start a work session, authorize hardware or authorize a merge. Follow the user's latest objective and stop condition.

### Design boundary

* Three interchangeable discharge-only stations, two PCBs per station, one MCU, one FPGA and one external progress watchdog each. The upstream key selects S03 as the only clock and bus controller. S02 starts a dead bus. The removable inverter and dock join S01. No live reconfiguration. The 450 W objective is shared by both factory outlets and requires three suitable batteries. Keep the complete case strictly below 20 L excluding batteries. Verify actual conditions before making a performance claim.
* Keep the owner-selected baseline `7abdb79` and [electrical change record](physical/Fabrication/README.md#electrical-change-boundary). The layout work includes package corrections and two owner-directed changes. Use [stock Mueller clips with inline F101](electronics/Interconnect/README.md#detachable-leads) and the [intact factory GFCI outlets](electronics/Inverter/README.md#schematic-freeze). Preserve the attributed [installation warning](docs/User-Manual.md#before-installation). Do not infer authority for electrical redesign from a mechanical or documentation task.
* Edit [schematics](electronics/drawings/README.md) through the four projects under `electronics/` only when authorized. The only current PCBs are `physical/Power`, `physical/Control` and `physical/Inverter`. Use [the kit assembly](physical/Case/README.md) and [installed wiring](physical/Harness/Handoff.md) for physical integration. Every board under `electronics/` and the earlier assemblies under `mechanical/` are historical comparison inputs. Keep those tests reproducible at their own revisions. Never fix a mismatch by replacing historical evidence with current output.
* The owner accepts the residual risk of a wrong decision with valid heartbeats. Do not duplicate safety logic solely to detect that case. Loss of either processor's progress, physical interruption, safe service, actual thermal limits, supplier acceptance and complete cost still need evidence.

## Start or resume

1. After reading the current priority above, read [the handoff](docs/handoff.md), then the [implementation plan](docs/implementation-plan.md) and the affected rows of [the interface register](docs/interfaces.csv). Check [requirements](docs/requirements.md) and [release decisions](docs/Signoff.csv) before interpreting a result.
2. Run `git status --short --branch`, `git rev-parse HEAD`, `git log -3 --oneline` and `git worktree list`. Compare to the handoff. Inspect changed and untracked paths before writing. Preserve interrupted work. Verify running jobs and current issue state from live evidence. A remembered session ID or open issue is insufficient.
3. Restate the active user objective, scope, stop condition, branch, owner and next observable output. A pause survives compaction. Never restart a paused build campaign from the backlog. Resolve contradictory documents against the actual revision and flag discrepancies.
4. Use `main` as the integration baseline. The unmerged cost experiment is preserved at tag `archive/value-450`. Record the assigned base SHA. Use temporary branches for authorized competing architectures and retire them after a recorded decision and preservation of unique history. Keep one current design per branch. Do not merge alternatives, publish a release or discard work without authority.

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

Time targets guide test design. Never truncate a required check or convert a timeout to a pass. Run one broad job per revision. Do not invalidate unrelated work. Reuse results only when source, dependencies, contracts, tool versions and flags still match. Check the actual Makefile and scripts for coverage. Use the [reproduction list](docs/handoff.md#reproduction) for checks outside `make verify`, including K1, C3/C4, Control timing and the installed kit. K1 requires `python3 -B verification/pack-limit/check.py --check` separately. Hardware and timing claims require the corresponding physical evidence.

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
