# Compact system handoff

**[Start with the current priority in AGENTS.md](../AGENTS.md#current-priority).** Use `main`. The next engineering assignment is [#6](https://github.com/streydog-agent/modular-ups/issues/6), an offline component-limit table for one hot LM5170 leg. The [first batch](../AGENTS.md#first-batch) defines the three parallel checks. This handoff records state and does not assign a worker.

## What to recover

- [Merge 90d8a96](https://github.com/streydog-agent/modular-ups/commit/90d8a960a001c3503e1e2a86bed97703c5ea5644) incorporates [compact evidence f7a4de0](https://github.com/streydog-agent/modular-ups/commit/f7a4de07226eeb312359a7489935e7971adab9f0) and the schematic publication from the previous main. Use the current `main` tip and record its exact SHA. `design/compact-450` is historical. The [value experiment](https://github.com/streydog-agent/modular-ups/tree/design/value-450) remains separate.
- [#90](https://github.com/streydog-agent/modular-ups/issues/90) records the owner's decisions. Evaluate the built-in peak limiter and local OVPA together with passive energy absorption. Keep D503 for now. D507 and the additional monitor are conditional removal candidates. Assess the shared rails with 5 V lost and gate bias live. Station bleeders are optional. Keep the head bank and service discharge separate. No simplification has been implemented by this merge.
- Use the [drawing index](../electronics/drawings/README.md) and [assembly data](../electronics/distribution/Assembly/README.md). The routed boards, the B1 bridge proposal and the M1 sensing proposal differ. Identify which population each result describes. [#89](https://github.com/streydog-agent/modular-ups/issues/89) tracks review of the whole kit before layout.
- The old overnight run ended. No issue label restarts interrupted jobs. Confirm current assignments on GitHub before taking a task. The previous selector, return and mechanical work stays parked until explicitly assigned. An older workspace contained unfinished, untracked `verification/shared/return/` work for #80. Preserve it if present. It is outside the merged evidence.
- Earlier checks at 7954445 included layout, K1 with AVR, M1, B1, assembly, storage, overvoltage and network checks. The broader run stopped during `make check`. Do not report a full pass from that work. A fresh clone does not recover job IDs, untracked files or local tools.

## How to restart if asked

**Owner decision.** Rev D is retired in full. Apply [the evidence rule](requirements.md#evidence-for-decisions) before using any older issue or result. The prior voltage ceiling, response times, reserve, source windows and service criteria have no standing. Historical calculations remain reproducible. There is no new hardware setting, operating permission or release decision.

1. Follow the [startup checks](../AGENTS.md#start-or-resume). Read the current issue brief and [interface register](interfaces.csv). Use one writer per path. Record the shared input revision and independent reviewer. The [architecture review](architecture-review.md) preserves the earlier engineering findings.
2. Return the first bounded result or limiting data gap to the assigned issue. For a scoped interface decision record both endpoint revisions, units, tolerance, failure state, adverse example and reviewer. A draft is provisional. A conflict still lacks compatible evidence. A changed endpoint reopens the affected decision.
3. The coordinator updates this handoff and issue labels when responsibility or scope changes. Keep the priority in AGENTS.md and the [roadmap](roadmap.md) consistent. Preserve the [engineering hold](Signoff.csv). No purchase, fabrication, programming, assembly or power authorization follows from the merge.
