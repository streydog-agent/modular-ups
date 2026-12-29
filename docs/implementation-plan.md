# Distributed 450 W kit implementation plan

**Current study.** Read the [two-relay decisions](relay-450.md), [handoff](handoff.md), [work order](roadmap.md) and [release register](Signoff.csv). The new drawings are inhibited. Earlier analysis covers different circuits. Use the [evidence rule](requirements.md#evidence-for-decisions).

## What travels in the case

Three interchangeable battery stations, one removable 450 W inverter module with the load-side electronics, a keyed end cap, all interconnects, six leads and clamps, covers, restraints and case. Target 450 W continuous standalone AC at 120 V, 60 Hz from three qualified batteries. Pack everything except batteries below 20 L at maximum dimensions. Aim for USD 1,500–2,000 for one complete kit including PCB fabrication. Prioritize size over weight. Two PCBs per station, one MCU and one FPGA. Add identical stations cold for runtime at the same output. Leave a higher-power inverter for separate qualification.

From the key toward the load, S03 sets timing, S02 starts a dead bus and S01 measures the near end of the trunk. The directly connected inverter terminates the chain. [See wiring](../electronics/Interconnect/README.md).

**Upstream** means the physical end farthest from the inverter. Move the role key to the new far end when extending an unpowered chain. Prove roster and continuity before enabling any export. Require a fresh start after a change. No automatic master switchover, increased survivor commands, energized insertion or uninterrupted-transfer claim.

## Reassign every head function

| Function in the baseline | Intended owner | Evidence before retiring hardware |
|---|---|---|
| Startup contact, selector, carrier and shared rails | Each station derives protected local bias from a fused battery or P1 feed. No separate inverter controller starts. | Cold start and shutdown with either end dark. Include reverse connection, quiescent draw, a disabled pack and a welded switch. No feed through signal returns or around a disconnect. |
| ClockHead and phase index | Keyed station FPGA sources a single differential reference. Every station qualifies reception including the source. | Prove one driver electrically including resets, conflicting keys, interrupted links and stuck drive. Confirm line bias, isolation, terminations, feedback and timing at both ends. |
| Supervisor, enrollment and sharing | The same station's MCU runs the sole outer bus regulator and coordinates atomic current commands. Each local controller enforces its own battery and hardware limits. | Prove unique authority before the inverter can respond. Expire stale or partial rounds, handle reset and reject split rosters. Check MCU and FPGA resources and timing. |
| Load control, storage and AC | S01 reports PA2 and each station reports branch current. The master drives the load-end PhotoMOS. Keep the factory GFCI, permanent PE and protected cord. No added bank in this study. | Verify actual off-state input, transient energy, DC duty, open remote lead, breaker and unexpected restart. Use external AC measurements. |
| Common wiring and service | Keep the rated P2 return and protected positive trunk. Reassign or eliminate the former P3–P6 rail positions only after review. Key out old connectors. | Trace each live and dark segment including shields. Preserve external cold access to both fuses and use a rated permanent common return. Check floating pack eligibility and exclude unintended returns. |

Reconcile the [head inventory](../electronics/head/results/HeadUses.csv), [assembly](../electronics/distribution/Assembly/README.md) and [Control endpoints](../electronics/Control/Endpoints.csv) line by line. Record retain, move or remove, new connector and power state, fitted quantity and the failure test for each. Defer prices to A4. A smaller enclosure or cheaper BOM requires actual deletions.

The [A1 allocation and dependency graph](../verification/distributed/systems/README.md) map the inhibited reference to provisional endpoints. Each proposed change remains conditional on review at both ends.

## First proof from a dead bus

1. **Off and wake.** Show which hardware can start with zero BUS48 and unprogrammed logic. Prove bounded draw through a protected takeoff ahead of the main path, real off isolation and a hardware shutdown path even if the local supply fails. Count bias exactly once at the pack. Compare isolation and return options with actual current paths. Check 12 V, 5 V, 3.3 V and gate-bias needs against measured windows and power-up order.
2. **Validate the chain.** Steady local rails allow role detection, clock driver selection, termination, cold enumeration, pack identification and phase assignment. Prove how the unpowered inverter end is identified passively. Avoid requiring an inverter frame, active return from a dark endpoint or the obsolete TAP_PARK sequence here. Ineligible or ambiguous chains stay inhibited.
3. **Establish timing.** Trial X1801 at 100 MHz divided by 1,000 for 100 kHz at 40% high. Check the installed U1801 mode, isolated driver bias and loopback. Trial three offsets of 0°, 120°, 240° with each second leg 180° later. Measure actual LM5170 switching edges, quantization and skew. Separate pre-arm CLK_RX from post-enable CLK_OK and check local authority expiration. Bound missing first lock.
4. **Start and join.** Hold S3 low. The S02 pilot requests K501 only on a verified dead bus with empty local storage. Precharge through R414 and check P1 rise before picking up K402. During new enrollment, test the pilot with its cold K501 held. Followers use R414 locally, complete [characterization](characterization.md) with K501 open, then use JOIN_REQ through R503/R504 with switching off. Follow [Control steps](../electronics/Control/Sequence.md), [charge cases](../electronics/Interconnect/Charge.csv) and [contact sensitivity](../electronics/Interconnect/Pickup.csv). Require evidence throughout pickup. Establish safe energy and time limits from the hardware.
5. **Verify readiness.** The keyed master checks fresh station reports, pilot transfer, roster, available current and a steady commanded bus. Release RC using S3/S4 only after export. Recheck the regulator with no load-end ADC. Keep the same clock throughout.
6. **Run and stop.** Validate CAN FD scheduling, delay, loss, clock drift and watchdogs against plant stability and available energy. Test leader, follower, battery and phase loss, stale measurements, removal at maximum load and simultaneous load rejection. Require local autonomous inhibition, energy containment through extinction, latched stop and deliberate rearm. Measure residual energy and prove interlocks even with the MCU stalled. Do not depend on a final message from a failed leader.

## Decide viability before routing

- **Power and protection.** Keep the synchronized dual-phase LM5170. Recheck [force paths and battery risks](../electronics/Power/Limits.md) from R9670 through both phases and R502 including auxiliary draw, native OVPA, reverse current and switch failures. The lower of characterized battery and physical hardware limits applies. 240 W per station is a goal. Bleeders are optional. Recheck the [command mapping](../electronics/Power/Command.csv) before firmware use.
- **Controls.** Start with a discrete-time simulation and a logic test bench using the actual command encoding. Evaluate source impedance and loop gain, constant-power inverter behavior, unequal packs, cable drop, phase loss, ripple and energy absorption. A common clock sets switching timing. It cannot establish voltage-loop stability. Derive the update rate and timeout from the results. Defer independent droop loops and live re-election.
- **Power, volume and price.** Reconcile [local rails](../electronics/Control/Budget.md), [Power loads](../electronics/Power/PowerLoads.csv), actual conversion losses and appliance consumption over temperature. Repack including all four chassis resistor positions, fuses, cooling, case, harnesses and clamps. The [old case](../mechanical/reports/Case.csv) is historical.

### Cost decision after schematic validation

The owner moved all cost review to [A4 · #102](https://github.com/streydog-agent/modular-ups/issues/102) after full schematic validation in [C6 · #116](https://github.com/streydog-agent/modular-ups/issues/116), including a hold or revise decision. Include the A2 supply cost table and an independent assembly reprice previously assigned to B8. Maintain the installed inventory and mark unknown quantities in earlier phases. The following historical estimates remain for provenance.

The earlier self-build estimate at 69b63e5 was USD 5,829 optimistic and 14,784 planning, including PCB allowances, inverter and delivery, excluding batteries, tax, paid labor, tooling and testing. The optimistic starting point included USD 1,871 for the head with inverter, 969 for Power, Control and taps across three stations, 1,304 for other station electronics and protection, 915 for cables and packaging, 561 for PCB fabrication and 209 for self-build extras. These are allowance-heavy scenarios. The [older catalog study](../verification/cost/README.md) is partial. A first sensitivity calculation on the optimistic case is shown below.

| Change for the complete kit | USD estimate |
|---|---:|
| Remove selector/startup, shared conversion, clock hardware and obsolete tap parts, subject to reconciliation | −382 −281 −11 −98 |
| Three local supply sets, inverter bias and master changes | +225–300 +60–100 +40–100 |
| Result before repricing retained protection, packaging, endpoint, wiring and board changes | **5,382–5,557** |

Even the optimistic case misses the target by roughly USD 3,400 or more. Price exact supplier quantities, PCB lots, assembly, case and harnesses at A4. Compare the archived value experiment on equal scope. Show remaining uncertainty and take a cost decision before committing to layout. Do not apply the same savings twice or present a sensitivity calculation as a quote.

## Delivery sequence

1. Publish the function and interface map. In parallel when authorized, challenge cold power, return paths, timing and authority. Reconcile disagreements on one revision.
2. Demonstrate startup, control stability, protection and mechanical feasibility offline. Record adverse cases, limiting evidence gaps and the simplest technically viable architecture. Change only the affected contracts if a trial fails.
3. Simplify and finalize every retained schematic and its endpoints, firmware contracts, inhibit states and generated drawings. Review the complete kit independently before layout. Retire replaced generators and variants together with their consumers. Perform A4 on the reviewed revision, preserving unresolved gaps.
4. Route the two station PCBs and required inverter electronics. Finish the harness, end cap, enclosure, cooling, fuse access and packed and deployed FreeCAD assemblies from the same board revision.
5. Publish a reproducible review package with supplier BOM, fabrication and assembly outputs, housing drawings, harness tables, firmware and calibration instructions, inspection records and staged tests. Rebuild it from a clean checkout and reconcile costs and dimensions.
6. Obtain separate documented decisions for any build and each physical test. Progress from inert checks through one current-limited station to a mixed three-source chain, 450 W thermal operation, removal and runtime extension. Release only supported configurations with serial-specific evidence. Preserve failed results and rollback instructions.

Track the [first assignments](../AGENTS.md#first-batch), [architecture decision](https://github.com/streydog-agent/modular-ups/issues/110), [schematic freeze](https://github.com/streydog-agent/modular-ups/issues/116) and [complete package audit](https://github.com/streydog-agent/modular-ups/issues/127) in GitHub.

Keep [the source revision](https://github.com/streydog-agent/modular-ups/commit/69b63e56a6d6212de240b9b2148ab60a67953a89) reproducible. If a replacement fails its test, leave the affected function inhibited, reopen its contract and retain the last traceable evidence. The old hardware is also unqualified.
