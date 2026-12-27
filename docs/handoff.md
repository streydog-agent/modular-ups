# Compact system handoff

**Paused after the architecture review.** The user stopped implementation and requested a review and persistent orchestration rules. Do not resume the overnight campaign from an old prompt or issue label. [Read the rules](../AGENTS.md) and [review](architecture-review.md). [Signoff](Signoff.csv) remains HOLD. No manufacturing or power authority.

## What to recover

- Follow-up scope was repository organization and schematic publication only. [Drawing index](../electronics/drawings/README.md) and [branch tags](workflow.md#active-branches-and-archived-designs) are the entry points. All six merged branch tips were retained. The next #46 review should address the [52.50 V ceiling and shorted dump](architecture-review.md#follow-up-for-46-and-19--challenge-the-5250-v-ceiling) before adding hardware. No change to circuit limits or implementation status.

- Working branch `design/compact-450`. Last reviewed hardware snapshot `7954445482cbd800814aea29120d05c0d4443a6f`. This documentation follows it. Compare the actual HEAD with that snapshot. `main` at review was `d988180`, 42 commits behind the hardware snapshot. No merge was requested. The [value branch](https://github.com/streydog-agent/modular-ups/tree/6f0c2ebd88c6947d0bd6a9d29da71801b4533ffe/verification/cost/value) is an alternative with different parts and costs.
- No active implementation owners. The prior selector, joint and return workers were interrupted. At review the local untracked directory `verification/shared/return/` contained unfinished #80 work. Preserve and inspect it separately. It is absent from the reviewed commit and from new clones. Never silently stage it or use it to qualify a return path. Check for other dirty work before editing.
- Prior broad checks at `252fd3a` passed. At `7954445` the scoped layout, K1 including AVR, M1, B1, assembly, storage, overvoltage and network checks completed. A later full rerun on that snapshot was **stopped during make check**. No full-suite pass is claimed for this revision. Historical job IDs and scratch helpers are not restart instructions.
- During review, `make layout` and `python3 -B verification/pack-limit/check.py --check` passed on the working baseline. K1 needs NumPy and a C11 compiler. Its 280 terminals and 560 rejected substitutions test the proposal. They do not prove the missing actuator path. Read `Makefile` and the relevant checker before claiming coverage.
- Issues #10, #64, #79, #80 and #82 may still have in-progress labels from the interrupted work. Confirm ownership from the current task and live status. This review does not close or reassign issues.

## How to restart if asked

Use [the register](interfaces.csv) to assign one owner per shared boundary. Each row is a review finding. **draft** means a proposed boundary that still needs both endpoint checks. **conflict** means known missing evidence, incompatible assumptions or a failed screen. There are no frozen entries yet. To freeze a row for a scoped experiment, record the producer and consumer revisions, compatible units, tolerance and safe state, test fixture and rejected example, reviewer and open qualifications in the linked issue. Change the state only for that stated scope. Any affected endpoint change reopens the row.

| First work | Owner and allowed scope | Return to integration |
|---|---|---|
| A, START / TRUNK / BUS | System analyst, read-only across the existing studies first | Compare the same H pack and load assumptions from cold through 20 ms and S01 readmission. Return one trace or the first violated bound. |
| B, GUARD / BOOST | Control owner, read-only actual netlist and placement audit | Redline X98304 to both WITNESS paths, U701.6, R401 and U307. Power owner independently checks signed current and arrest. |
| C, FIT / COST / AC | Head allocation owner, read-only parts, offers and occupied geometry | Present one scoped populated head with missing volume and cost. Procurement and mechanical reviewers check against the same parts. |

The coordinator owns the interface register, handoff and shared baselines. Assign exclusive write paths before any implementation. Do not start full routing, mass regeneration or branch merges because an offline calculation passed. The next decision is whether the fixed split start, revised head and station placement warrant a separate design branch.
