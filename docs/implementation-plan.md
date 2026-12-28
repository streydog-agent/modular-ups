# Distributed 450 W kit implementation plan

**Design direction, pending engineering review.** Start from the [inhibited Power and Control revision](https://github.com/streydog-agent/modular-ups/tree/69b63e56a6d6212de240b9b2148ab60a67953a89). Its drawings still show a central head, shared auxiliary rails and a first-position starter. This plan changes the intended architecture. No board, image, setting or release permission changes with it. Follow the [evidence rule](requirements.md#evidence-for-decisions), [work order](roadmap.md) and [release register](Signoff.csv).

## What travels in the case

Three interchangeable battery stations, one removable 450 W inverter module with the load-side electronics, a keyed end cap, all interconnects, six leads and clamps, covers, restraints and case. Target 450 W continuous standalone AC at 120 V, 60 Hz from three qualified batteries. Pack everything except batteries below 20 L at maximum dimensions. Aim for USD 1,500–2,000 for one complete kit including PCB fabrication. Prioritize size over weight. Two PCBs per station, one MCU and one FPGA. Add identical stations cold for runtime at the same output. Leave a higher-power inverter for separate qualification.

~~~text
  keyed end       upstream station       station            station        inverter module
  role + term  ── Power + Control ───── Power + Control ── Power + Control ── bank / DC dock / AC
                   ↑ battery A            ↑ battery B        ↑ battery C       ↑ BUS48 local bias
                   ↑ local bias           ↑ local bias       ↑ local bias
                  FPGA reference ───────────────► through clock pair ─────────► termination
                  MCU dispatch ◄──────────────── CAN FD ─────────────────────► DC telemetry
                  protected export ═══════════ BUS48 + rated P2 return ══════► load
~~~

**Upstream** means the physical end farthest from the inverter. Move the role key to the new far end when extending an unpowered chain. Prove roster and continuity before enabling any export. Require a fresh start after a change. No automatic master switchover, increased survivor commands, energized insertion or uninterrupted-transfer claim.

## Reassign every head function

| Function in the baseline | Intended owner | Evidence before retiring hardware |
|---|---|---|
| Startup contact, selector, carrier and shared rails | Each station derives protected local bias from its own battery. The inverter end boots from BUS48. | Cold start and shutdown with either end dark. Include reverse connection, quiescent draw, a disabled pack and a welded switch. No feed through signal returns or around a disconnect. |
| ClockHead and phase index | Keyed station FPGA sources a single differential reference. Every station qualifies reception including the source. | Prove one driver electrically including resets, conflicting keys, interrupted links and stuck drive. Confirm line bias, isolation, terminations, feedback and timing at both ends. |
| Supervisor, enrollment and sharing | The same station's MCU runs the sole outer bus regulator and coordinates atomic current commands. Each local controller enforces its own battery and hardware limits. | Prove unique authority before the inverter can respond. Expire stale or partial rounds, handle reset and reject split rosters. Check MCU and FPGA resources and timing. |
| Load measurement, stored energy, user controls and AC protection | The removable inverter module keeps DC sensing, precharge, discharge, temperature, hardware interruption and U2202. Its manual NTS-450-148GFCI feeds a protected cord assembly. | Prove DC withdrawal on bias, MCU and communications loss. Qualify the GFCI, unswitched PE, breaker, fault clearing and restart behavior. Use external AC measurements. |
| Common wiring and service | Keep the rated P2 return and protected positive trunk. Reassign or eliminate the former P3–P6 rail positions only after review. Key out old connectors. | Trace each live and dark segment including shields. Preserve external cold access to both fuses and isolation of both battery poles. Do not connect raw pack negatives through control wiring. |

Reconcile the [head inventory](../electronics/head/results/HeadUses.csv), [assembly](../electronics/distribution/Assembly/README.md) and [Control endpoints](../electronics/Control/Endpoints.csv) line by line. Record retain, move or remove, new connector and power state, fitted quantity and the failure test for each. Defer prices to A4. A smaller enclosure or cheaper BOM requires actual deletions.

The [A1 allocation and dependency graph](../verification/distributed/systems/README.md) map the inhibited reference to provisional endpoints. Each proposed change remains conditional on review at both ends.

## First proof from a dead bus

1. **Off and wake.** Show which hardware can start with zero BUS48 and unprogrammed logic. Prove bounded draw through a protected takeoff ahead of the main path, real off isolation and a hardware shutdown path even if the local supply fails. Count bias exactly once at the pack. Compare isolation and return options with actual current paths. Check 12 V, 5 V, 3.3 V and gate-bias needs against measured windows and power-up order.
2. **Validate the chain.** Steady local rails allow role detection, clock driver selection, termination, cold enumeration, pack identification and phase assignment. Prove how the unpowered inverter end is identified passively. Avoid requiring an inverter frame, active return from a dark endpoint or the obsolete TAP_PARK sequence here. Ineligible or ambiguous chains stay inhibited.
3. **Establish timing.** Trial X1801 at 100 MHz divided by 1,000 for 100 kHz at 40% high. Check U1801 driver pins currently strapped for receive, isolated driver bias and loopback. Trial three offsets of 0°, 120°, 240° with each second leg 180° later. Measure actual LM5170 switching edges, quantization and skew. Separate pre-arm CLK_RX from post-enable CLK_OK and keep the independent pulse veto. Bound missing first lock.
4. **Start one qualified pilot.** S02 is the three-station study pilot. Limit precharge, use local bus sensing for initial regulation and keep the inverter load disconnected. The [six 10 mF capacitors](../electronics/Inverter/Power.md) store 69.12 J nominal at 48 V. Derive inrush, timeout and retry behavior from actual capacitance, resistance, switch limits and bias demand. Handle a shorted bus and a failed endpoint.
5. **Acquire remote feedback.** Prove local bias starts and stays up during precharge. Verify timestamped bank voltage and signed current samples. Transfer regulation to fresh load-end feedback without a current jump. Keep one clock throughout. Bring in synchronized followers at bounded slew. The [master startup study](../verification/distributed/review/Master.md) requires a steady charged bank, a fresh permit and local arm before U2670 enables the DC path. The inverter switch must remain OFF at entry and precharge. Manual ON follows DC_READY. A faulty mechanical follower can miss an early start. Test that case with a load already attached.
6. **Run and stop.** Validate CAN FD scheduling, delay, loss, clock drift and watchdogs against plant stability and available energy. Test leader, follower, battery and phase loss, stale measurements, removal at maximum load and simultaneous load rejection. Require local autonomous inhibition, energy containment through extinction, latched stop and deliberate rearm. Measure residual energy and prove interlocks even with the MCU stalled. Do not depend on a final message from a failed leader.

## Decide viability before routing

- **Power and protection.** Preserve the dual-phase LM5170 investigation. Bound the actual hot phase, input, output, connector, fuse, storage and thermal limits by time. Trace R9670 ahead of the split, R401, both phase shunts, R502 and U531 through shutdown. Enforce the lowest applicable hardware or characterized battery limit, including local loads. 240 W per station is a goal. Check native OVPA silent retry, D501 stress, tank backfeed, open C502 and missing sensing. Station bleeders are optional. The load-end bank still needs a service strategy. Never reuse the old ISETD firmware with the [new gain](../electronics/Power/README.md#digital-current-command).
- **Controls.** Start with a discrete-time simulation and a logic test bench using the actual command encoding. Evaluate source impedance and loop gain, constant-power inverter behavior, unequal packs, cable drop, phase loss, ripple and energy absorption. A common clock sets switching timing. It cannot establish voltage-loop stability. Derive the update rate and timeout from the results. Defer independent droop loops and live re-election.
- **Power, volume and price.** Recalculate pickup, run and shutdown at component temperatures. Use the [shared feeder loads](../verification/shared/Feeders.csv) as initial estimates only. At a trial 80% efficiency for the lower rails, the 12 V output carries 8.71 + (2.60 + 4.15 + 1.05) / 0.8 ≈ 18.46 W running. Pickup replaces 8.71 with 16.63 W for 26.38 W. Add leader overhead and input conversion losses separately. Check the real rail windows at minimum pack voltage and hot ambient. Repack early. The old [case study](../mechanical/reports/Case.csv) exceeds 20 L at its upper tolerance.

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
