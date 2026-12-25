# Fault containment and release decision

**Phase 4 disposition — HOLD.** Continue computer design work. No lot, procurement, populated card, powered fixture, field image or energy release is approved. Reviewers must be independent of the design authors. An automated test, issue closure or simulation cannot serve as a signature. Use [Signoff.csv](Signoff.csv) per configuration and lot. Record revision, fixture ID, calibration IDs, limits, waveforms, discrepancies, approving person and date.

## Required shutdown evidence

| Rev D scope | Containment and separate proof required | Injection and pass condition | Review lead |
|---|---|---|---|
| F1, §39 | Inhibit PWM directly, independently cut stored LV feed via Q_ISO, interrupt the branch and prove actual pole state. | Short each FET, interrupt bias, open one return, fail one clamp. Capture signed CSA/B, SW and both directions of bank current. No absolute maximum exceeded, isolation measured at both ends. | Power electronics + safety |
| F2, §§23, 38 | Independent AC limiter, verified step, hardwired two-channel DC/load stop and retained safety power. | Stale command, wrong limiter, overload, absent head, source-first and load-first loss. Suppress drive within 100 µs of load loss. Remove load within 1 ms of source loss including actual cutoff. No reclose. | Inverter + controls |
| F3, §§8, 22 | Two floating jaw paths with independent proof timers and post/raw agreement. | Disconnect K, J, TH, TL separately, short leads, stall both ADCs, hold DRDY high or low. No renewal on invalid data. Both hardware timers expire in 50–60 ms. Independent hard faults act without waiting for software. | Metrology |
| F4, §31 | Raw and post windows, reverse blocking, independent contact and input proof ahead of boost. | Fail U401 bias or ground, reverse polarity, weld bypass, apply recovery outside window. No inadvertent precharge or start. Require independent voltage and current proof before access. | Front end + functional safety |
| F5 | Disable and physically omit both accessory channels. | Continuity and population audit including potential backfeed. No phantom feed or enable. Reopen the design review to add accessories. | Electrical safety |
| §§31, 43 | Separate trip outputs and power domains. Guard common points include R502, U505, reference, PGND and supply rails. | Inject open/short each Kelvin lead, shared reference drift, loss of supply, failed comparator, clock loss, stop shorts, stuck reset and dead proof stimulus. A shared failure defeating both channels blocks release. | Independent design review |
| §§51, 55 | Prove both poles, keyed code, pilots, housing support and local discharge on every isolated segment. | Open P1 through P4 singly and in pairs, defeat one latch, simulate false cap, broken seal and partial insertion. No return current through data, shields or safety loops. Keep contacts covered and access locked until measured safe. | Mechanical + safety |

The [hold-up study](../l32/checks/Bus.csv) has a limiting 1.250 ms in the tightened cases. The [brake study](../l32/checks/Rejection.csv) assumes at most 100 µs of continuing injection. Allocate 1 ms provisionally as 100 µs detection, 100 µs isolated signaling, 600 µs physical load interruption and 200 µs uncertainty. A relay with an unproven opening time cannot claim this budget. For load-first loss, budget 30 µs for missing-clock detection where applicable, 20 µs for trip propagation, 30 µs to stop injection and 20 µs uncertainty. Measure end-to-end including recovery energy. These allocations do not relax faster local device trip requirements.

## Stop and service model

| Observation | Required hardware behavior |
|---|---|
| P1 power break, P2 return open, station removal or either health loop interrupted | Drop both run carriers and block injection locally. Test backfeed from each neighbor. Keep all station positions until cold recommission. |
| P3 feed or P4 return loss, stuck run, dead watchdog or interrupted supply transfer | Default gates off. Prevent CAN, clock shields and USB acting as returns. Retain trip and discharge monitoring independently. |
| Starter welded or bypassed, loss of final source | Keep the starter absent. Test loss of supply and trapped-energy proof separately. A dark display cannot establish discharge. |
| Manual reset held, missing stimuli, contact feedback inconsistent or bus charged | Trip dominates reset. Require a released button and fresh edge after faults clear, open contact proof and safe voltage. Reset alone cannot close the power path. |
| All proofs valid | Admit only a new stopped commissioning request. No sustained permission is implemented. |

[Reference model](controls/interlocks.py) enumerates 2,047 unhealthy combinations of 11 Boolean inputs. [Card truth tables](../boards/guard/) cover M12 and M13. Both assume correct inputs. They cannot expose a shared cause that makes multiple proofs lie. U612 storage and U617 inhibition are critical because repeated PWM requests can clear local clock history.

## Staged evidence

Each energized stage has **0 J permitted now**. Size prospective energy from all capacitances at maximum voltage, inductors at peak current, both feed directions and the integral of every supply through worst-case cutoff including welds. The reachable bank proxy alone stores up to 222.88 J at 50 V. With an unbounded supply or unknown battery fault current the total is unknown. The normal 10 A limit cannot establish an interruption rating.

1. **Inert geometry.** Use nonconductive replicas, disconnected leads, independent supports and simulated post extremes. Gauge force, travel, misalignment, one latch, both sidecar states, restraint, bend radius and clearances. Reject support through contacts. Check [Envelope.csv](../l32/mechanical/packing/Envelope.csv) and [Fit.csv](../l32/mechanical/packing/Fit.csv). At 0.8 mm simultaneous growth, the case exceeds 20 L.
2. **Manufacturing.** Freeze pin map, insulation, stack, drill limits, copper, thermal data, coupons, controlled BOM, serial range and rework. Review every waiver. Inspect laminate, netlist, four-wire paths, polarity, clearances, omitted drive links and identities unpowered. Quarantine discrepancies. No fabrication files issued here.
3. **Instrument-only.** Require independent isolated simulators, hardware voltage and current limits, M05 physically absent, safe differential probes and traceable calibration. Characterize stimulus errors, island failures, leakage and timers. Abort on unexpected current, response outside budget or loss of isolation.
4. **Limited PWM.** Require a contained emulator, quantified energy, guarded discharge, hard local disconnect, remote stop and isolated simultaneous gate/rail/current recording. No batteries. Abort on comparator disagreement, overshoot, saturation, missing clock, loss of flow or failed cutoff.
5. **Emulated chain.** Require lab-rated containment, remote operation, independent trip channels and isolated multiport instrumentation. Prove contact states and discharge for every trapped zone. Stop at first unexplained return, exceeded threshold or invalid trace.
6. **Battery and appliance.** Require separate source qualification, approved site, isolation and bonding, guarded interfaces, independent breaker review, emergency plan and trained operators. No live exchange or automatic restart. Approvals do not transfer across variants.

The full [Rev D §31](../references/Battery_Module_Design_RevD.md#31-build-decisions-and-release-blockers) and [qualification register](../l32/checks/Qualification.csv) apply.
