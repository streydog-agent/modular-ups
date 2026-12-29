# Fixture permissions and evidence

[Stage register](Signoff.csv) · [Requirements](requirements.md) · [Station sequence](../electronics/Control/Sequence.md) · [Installed kit](../physical/Review/README.md) · [Roadmap](roadmap.md)

**No authorization for physical work.** The inert decision is pending. Manufacture is at **zero serialized units** and **every electrical ceiling is 0 J**. No order, replica, assembly, physical exercise, device programming, metering, connection, power or service is authorized. The only present scope is offline design and analysis. The original [#3](https://github.com/streydog-agent/modular-ups/issues/3) framework remains a record of required evidence. No complete fixture drawing, positive energy limit or signed decision exists.

**Distributed review.** The stage boundaries, isolation, energy accounting and [custody conditions](#residuals-rebound-and-custody) still apply. The numbered fixture examples, specific circuits, omissions and historical owners below refer to the earlier centralized design. They cannot be used as a fixture or build procedure for the distributed kit. See the [successor issues](roadmap.md#where-the-earlier-issues-moved).

Require a new assessment of each [open link and interface](../physical/Interface.md#ownership-and-milestones), permanent P2, both auxiliary legs, each precharge path, the load pulse, charge retained at C502, all [fuse positions](requirements.md#fuse-service), the exposed tail ahead of F101 and the [factory AC outlet pair](User-Manual.md#before-installation). The remote can permit operation on a broken wire. A future fixture must provide independent containment and isolation with all logic dark.

## Which decision applies

Each row uses the owner and independent reviewer in [Signoff.csv](Signoff.csv). Where the register groups activities, record the exact allowed subset and exclusions in the signed decision. For example, a replica build cannot authorize motion tests, and an instrument approval cannot authorize conversion. Both the responsible owner and an independent qualified reviewer must identify themselves, sign the exact scope and identify the witness with stop authority. Neither the design author nor the operator can independently approve their own work. A missing or expired decision means hold.

| Register stage and scope | Owner / independent reviewer | Present maximum | Required boundary and witness |
| --- | --- | --- | --- |
| Inert physical fit · replica construction #58 | Mechanical / Safety | No article, 0 J electrical | Approve only identified inert replicas, dummy masses, tolerances and load restraints. No cells, functional circuitry, charged stores or live terminals. Inspect before motion. |
| Inert physical fit · exercise #58 | Mechanical / Safety | No exercise, 0 J electrical | Separate decision on the exact rig, supports, controlled forces, stops and travel. Stop on unexpected contact, binding, shift, damage or loss of restraint. No continuity meter. |
| Manufacture · limited lot #25 | Manufacturing / Electrical safety | 0 units, 0 J | Independently reconcile #24, #58 and #74 by digest. State whether purchase, fabrication, population or unpowered receipt inspection is in scope, for which serials and omissions. Hold deviations, substitutions, rework, powered inspection and replication. |
| Instruments · isolated acquisition #26 | Metrology / Electrical safety | 0 J | Omitted-drive population below. Require physical lockout, independently powered kill, isolated simulators, known output energy and no backfeed. Stop on unexpected drive, leakage, broken isolation, stale measurement or lost observer. |
| Instruments · interlock proof #27 | Metrology / Electrical safety | 0 J | Separate post-#26 fixture for passive path, welded contacts, two-pole isolation, precharge and residual witnesses. Conversion physically disabled. Changed population requires its own approval. |
| Limited PWM · single station #28 #85 | Power electronics / Lab safety | 0 J | After #27, individually bounded emulator and passive or independently bounded load, one approved drive-capable revision. Prove damping and fast shutdown first. #85 separately covers actual cold start and transfer after #28, with AC physically absent. |
| Limited PWM · fault containment #29 | Power electronics / Lab safety | 0 J | Separate guarded surrogate and energy decision after #28. Simulate destructive faults first. No deliberate live short, reversed battery or loose energized joint. Stop at the first unmet guard or exceeded exposure. |
| Emulator chain · ordered roster #31 #32 | Systems / Functional safety | 0 J | Require #30 replication decision on #26–29 and #85, then approved lot and fixture. Independent cuts at every source and possible sink. Authorize individual orders, split-source and loss cases separately. No real batteries or appliance. |
| Battery and appliance · eligible battery | Product safety / Independent lab | 0 J | Require #31–32 evidence and an exact pack, BMS, source fuse, site, gas, terminal, thermal, fault and emergency plan. No deliberate pack fault, BMS trip search, inverter or outlet authority. |
| Battery and appliance · inverter and AC #33 #35 | Product safety / Independent lab | 0 J | Separate site, protected load, wiring, isolation, bonding, shock protection, arc/fire and appliance decision. Name source, test load, limiter setting, endurance and exclusions. No service or product approval. |

Even a continuity meter, insulation tester, debug probe or programmer injects energy. Include it in the authorized instrument boundary or leave it disconnected. A programming scope must name the target, image digest, supply, isolation, readback and recovery method. No present image has that scope. Set non-electrical force, travel, stored spring energy, falling mass and restraint limits numerically before any inert exercise. The electrical zero does not bound mechanical injury.

## Fixture diagrams and stop paths

These are **functional boundaries**. Before any positive decision supply a pin-level fixture schematic, physical layout and source inventory for the exact row. Mark guards, independent stops and feedback, lead and shield returns, barriers, fusing, ratings, polarity, disconnects, all stores, protective earth, monitoring points, remote controls and access keys. Include disconnected and unpowered states. Validate the stop on a bounded substitute before relying on it. Authorize that validation separately if it injects energy.

~~~text
Inert     fixed support + catch → force/travel stop → replica ← independent restraint
          observer sees all latch, tool and pinch zones, with a mechanical abort

Meter     isolated source per domain → local V/I and time bound → independent cut → coupon
          separate floating jaw simulators → limited isolated channels → sensing only
          independent recorder ← isolated pickups on every feed, return and final output
          manual stop + independent watchdog → remove every stimulus and source

Power     bounded source i → source-side protection + independent interruption → station i
          independently isolated measurements on both poles and both starter conductors
          P1/P2 and bank → protected load cut → bounded emulator load or approved AC boundary
          each split island → its own rated discharge / absorber + direct dead-state witness
          external stop / fault latch → all source kills + hard drive veto + load isolation
~~~

For PWM there is one source. For the chain repeat the source boundary per port and include the head, all four auxiliary rails, six trunk ways, tail, CAN and clock. For a battery use its full prospective energy and independently rated protection near the source. For AC include the inverter DC link, two monitored normally open AC disconnects, a separately isolated real-output monitor, appropriate ground-fault protection and continuous protective earth. No mains connection to the chain. The inverter remote lead can fail open to run. Do not rely on it to isolate.

Require a physical, latching stop independent of the device, firmware, shared rails, communication, test computer and ordinary operating sensors. Provide a separately powered or fail-off backup cut for each replenishing path. A weld or single lost supply must leave a verified way to interrupt. Bound propagation, contact motion, arc, flyback, brake duty and current decay, including the case where the load opens first. Preserve passive gate discharge, freewheel, fault absorption and independent observation after the stop. A dead observer must cause a safe abort and retain access locks. No automatic reclosure, pack fallback, surviving-source increase or retries. Establish barriers, remote operation, qualified staff, site-specific PPE, containment, fire response and emergency isolation before assigning a nonzero ceiling.

## Omitted-drive instrument population

A separately keyed sensing coupon or omitted-drive assembly needs an inspected drawing, netlist, per-reference fit and absence list, stencil, harness and photo record. **M05 must be physically absent**, including its distributed parts on both boards. Exclude the boost bridges and drives, power isolation FETs, magnetics, conversion paths, reservoir and other bulk stores. Exclude real battery and starter feeds, head bank, through-power connection, inverter, relay power and any force path that could conduct. Approve only the required sensing, current-limited simulator and observation components. No source mask is qualified. The [review variant](../electronics/distribution/Assembly/README.md) alone is insufficient.

* Keep **all** [open population sites](../electronics/distribution/Assembly/Population.csv) empty, including JP401, JP602, R535, R546, R8405, R8408, R2504, R90188, R90190, R90198, R90346, the Supervisor links and [R91501, R91601 and R91701](../electronics/distribution/SharedHead/Parts.csv). Check copper, paste, fit and actual physical breaks independently. No jumper, substitute, fixture pull-up or software override. Omitting M05 removes Q_ISO_OK. Simulated PATH_OK or K_OUT cannot restore it.
* Physically inhibit EN_FRONT, both PWM channels, K_PRE, K_MAIN, K_OUT, START and all arm paths. Prove each remaining output at the final driver boundary relative to its own source. Test power sequencing, dead CPU, halted clock, floating input, stuck-high command, reset, misconnection and one failed barrier. An omitted device needs absence and pin-isolation evidence.
* Use independent isolated stimuli for the two jaws. Bound accessible voltage, current, pulse width, charge and energy at each device pin even with the coupon off. Check each probe, programmer, USB shield, protective earth, ADC input, pull-up, CAN, clock, Kelvin and thermistor path alone and together for phantom powering or cross-grounding. Observe feed and return currents and all unpowered rails. Set quantitative leakage, injection and off-voltage limits from actual component data. Any unbounded injection, force continuity or energization vetoes #27.
* Witness calibration identity, external zero, both polarities, thermal substitutes, raw cutoffs, challenge and expiry for each channel. Preserve independent trip capability with the CPU halted. Authorizing this coupon cannot permit populating a drive stage or lifting an inhibit.

## What can stay live

The first diagram follows the **a4c3c45 baseline** [shared pins](../electronics/distribution/Pins.csv), [terminal changes](../electronics/distribution/Assembly/Handoff.csv), [power pads](../electronics/Pins.csv) and retained [interface contacts](../electronics/interfaces/Pins.csv). Reference numbers describe the proposed topology. They do not certify installed coverage. For every open below include both sides, their returns, intervening nodes and both directions of feed.

~~~text
Each battery + → guarded harness and source fuse → J101.1 → R9670 → POST_P
Each battery − → J101.2 → PORT_N

POST_P, PORT_N → X9630 → K8101 +/− → K90008 +/− → RAW_IN, station return
POST_P → F9671 → K9671 + → Q9671/2 → J9671.1
PORT_N →         K9671 −           → J9671.2
Position 1 only → J91005 +/− → cold limiter and Q91101–04 → VIN_PRI, PRI_RET
BUS48_HEAD → F2501 → K2501 → R2501 → run pair Q91201/2 → VIN_PRI
HEAD_RET_SHARED → run pair Q91203/4 → PRI_RET
Selected primary → one isolated U91001/U2501 → RUN12 → four shared rails

Local output → R502 → Q90007/8 → K501 → T14 → FH501.1 OUT_F
FH501.1  ↔ F501  ↔ FH501.2 → T15 → J104.1 BUS_TAP
J104.1 → T16 → FH1101.1 ↔ F1101 ↔ FH1101.2 TEE_F → T17 → Q90009/10 → P1
J104.2 → W9601 → P2 → NT91001 → HEAD_RET_SHARED
~~~

**Proposed #78 change, unvalidated.** Reconcile this alternative with the actual released-for-review drawing before using any fixture record. The common cutoff would precede both branches. The positive key contact would move downstream of the cold-only switches. Keep the high-side shunt and the raw negative isolated from P2.

~~~text
J101.1 PORT_P → Q9673 → R9670.1/.3 → Q9674 → POST_P → X9630.1
                                              POST_P → F9671 → Q9671/2 → K9671 + → J9671.1
J101.2 PORT_N → X9630.2
       PORT_N → R9672 → K9671 − → J9671.2
~~~

With both keys open, include the Q9673 body diode, Q9674, the now upstream Q9671/2, all switched monitor feeds and their capacitors, shunt sense paths and every isolated store. Challenge each shunt or sense lead open, a bypass around either shunt, a failed gate, welded key and loss of monitor power. Account separately for bias or jaw current that can miss R9670. R9672 would cover the cold return only. A **zero** user setting requires actual disconnection from the pack, including every sensing and bias path. No gate command can prove zero. A changed topology needs its own coverage and energy bounds.

| Hazard to challenge | Independent observations and refusal conditions |
| --- | --- |
| Battery and cold tap | R8400 is downstream of both main cuts. The starter bypasses them. Include R9670 Kelvin leakage and jaw or protection loads ahead of it. Check every K8101, K90008 and K9671 pole for welds with mirror and direct electrical evidence. Verify isolation even with START held, the key misplaced, a sense line open, profile or cutoff failed, CPU dead or a downstream station substituted. Never clear attached posts as dead. |
| Selector and bias | Include R91101, Q91109, cold limiter, R91106 and Q91106, R91206 and Q91206, both floating primary conductors and every [selector state](../electronics/distribution/Selector.csv). Challenge drain shorts, reverse conduction, welded K2501, bypass weld, stuck button and stale releases. Prove both cold poles off and zero cold flow before admitting either run pole. Require fresh X9672 and slot-bound M1_CLEAR after release. An unpowered X91100 cannot grant clearance. |
| Shared fault | Challenge loss, short and failed-high states of each rail, head SYS12 loss, lost P2 even at current cancellation, false proof and unexpected case or signal return. Both OVP lanes can lose SYS5 and both monitors can lose SYS3V3. [Feed dependencies](../electronics/distribution/Failure.csv) require a separate physical cut with no CPU or monitor credit. Test loss of each through conductor and individual common-cause faults. |
| Boost and local stores | Trace precharge and bypass, LV_IN, BOOST_IN, LV_FAST, both phases, LEG_H, D503, HV_LOCAL, D504, OUT_AN and OUT_K. Opening R580 separates **CAP_P** from HV_LOCAL. Require direct C502.1 to C502.2 proof and independent protected access to both ends. Challenge the K90007 bleed, missing sense pickup, false low, broken PGND and a failed local absorber. Never count the head brake across a break. |
| Positive branch | With the cover **shut**, independently observe FH501.1, FH501.2, J104.1, FH1101.1 and FH1101.2, both ends of T14–T17, local/tee switches and both sides of K501. A broken T15 or T16 splits BUS_TAP. Either outer stub can receive unfused energy from its own end. Check missing links, stuck cut, sub-clearing fault and simultaneous feed from both ends. ZERO_A/B miss OUT_F and TEE_F. The [protected test interface](../verification/fuses/README.md#missing-proof-with-the-cover-closed) is absent. **Keep access blocked.** |
| Return and head | J104.2 is permanently bonded. Verify PGND, J104.2, each W9601, P2 segment and NT91001 end separately. No K90011. Check each isolated P1 segment, F2101, R2101, each bank fuse and can, brake, all retained rails and auxiliary banks, load cuts, DC link and each side of each AC contact. Include backfeed from probes, emulators, external loads, tools, shields, CAN, clock and metalwork. |

## Maximum energy and timing

For each actual switch state, isolated segment, fault and credible replenishing combination, require numerical upper bounds including uncertainty. Define a maximum voltage, current, power, time, repetitions, duty, available joules and allowed joules per source **and** per exposed island. Include fault resistance, cable inductance, stored output capacitance even on a current-limited supply, reverse supply or sink behavior, fault current versus time, probes, retained bias, mechanical actuation, BMS reclose and backup cut latency. Only the inert stages may omit electrical analysis by having no electrical stimulus or stored electrical energy.

~~~text
E_available ≤ Σ(Cmax × Vmax² / 2) + Σ(Lmax × Imax² / 2)
              + Σ integral of max(0, v(t) × i_into_island(t)) through final extinction
              + other independently bounded energy
~~~

Use a validated magnetic energy curve for nonlinear or coupled stores. Use an upper bound on each integral, including sustained exposure through the backup stop, arc and re-energization. Count each physical store once per case, avoid cancellation between feeds and compare each hazard with the lowest verified personnel, fixture and component limit. A welded path without bounded replenishment or an unknown term blocks approval. Check interrupting capacity at actual DC time constant, total clearing I²t, arc containment, semiconductor safe operating area, pulse repetition, touch energy, temperatures and creepage separately. Use **minimum** reachable capacitance for absorption and rejection, **maximum** for stored energy and discharge time.

Two checks illustrate why the ceiling remains zero.

* At an illustrative 52.5 V the [nominal head bank](../verification/fuses/Storage.csv) alone holds 56.23 J and each 820 µF C502 holds 1.13 J. The 5 mΩ head trial gives 10.5 kA initial ideal RC current. Neither an available-fault upper bound nor selectivity follows from a 10 A marking.
* With only [R91002 at 33 kΩ and C91001 at 864 µF](../electronics/distribution/SharedHead/Parts.csv) after isolation, ideal decay from 52.5 V gives 6.40 V after 60 s and reaches 0.5 V after 132.69 s by t = RC ln(Vinitial / Vfinal). Both endpoints are examples only. Check actual parallel drains, open bleed, converter capacitance and rebound in #9. Elapsed time gives no clearance.

For #85 record total post and both selector currents, precharge differential, individual switches, primary voltage, all remote rails, BUS48, actual phase currents, gate voltages, reset, reference, returns and AC inhibit simultaneously. Verify the [transfer proposal](../verification/start/README.md) against converter input, actual hold-up, source current, contact and energy limits. Check release and discharge separately. #31 owns the split-source trial. For #29 and #32 measure **physical onset to actual extinction**. Derive interruption deadlines from exposed parts and losses during the transition.

## Residuals, rebound and custody

1. Require hard stop, locked physical isolation and independent custody of all sources including the starter, instrumentation, auxiliary, inverter and possible backfeeds. Use qualified guarded pickup points with barriers still closed. A disconnected battery can remain live on its source side. A dark panel, open switch, fuse indication, mirror contact or timeout cannot clear access.
2. For each pole and separated segment prove independent calibrated isolated instruments before and after the observations. Validate pickup continuity, polarity, both sense paths, isolation, common mode, input impedance, loading and uncertainty. Measure both polarities, across stores and contacts, between split nodes, against each applicable return and to case. Match direct readings to independent witnesses. A [5 V high-impedance island can indicate only 0.453 V](../verification/fuses/README.md#missing-proof-with-the-cover-closed). Use an approved method that bounds loading or keep custody.
3. Prove absence of current on every path before separation and again afterward, including every takeoff. Establish per-segment current, voltage, energy and observation criteria from the exposure, accessible contacts, interruption ratings, recovery behavior and instrument uncertainty. Include all four fuse tabs, all isolated DC stores and AC. No criterion or load-breaking permission is approved. Keep custody until the evidence is complete.
4. Remove any test stimulus or temporary loading. Keep passive protection intact. Observe the worst rebound after the last discharge or loading change, including loss of active bleed, dielectric recovery, possible relay or BMS recovery and reverse feeds. Establish a per-island observation time from measured worst-case recovery versus temperature, age and fault state plus timing uncertainty, then recheck before access. Continue independent monitoring until custody transfers. No approved observation interval exists today. Any rise beyond uncertainty, missing channel, contradictory result or interrupted record keeps access locked.
5. Preserve synchronized pre-trigger through extinction, peak, discharge and rebound traces. Identify the fixture, calibration dates, bandwidth, anti-aliasing, timebase and alignment errors, loading corrections and limits. Reject clipping, uncertain polarity and lost data. Record the first deviation and actual stop, quarantine the affected article and require independent diagnosis and retest before any restart.

## Handoff

* [#19](https://github.com/streydog-agent/modular-ups/issues/19) must resolve omitted populations, actual component choices, alternate returns, every uncovered island and the physical stop with the common rails dead. Verify protected observation points and fit in the same assembly. #19 can permit layout review only.
* [#58](https://github.com/streydog-agent/modular-ups/issues/58) must separately witness inert construction and exercise, exchanged positions, head-only key, reversed and legacy mate exclusion, partial seating and one latch, both fuse pulls and reseal, clamp handling and cold access. Record dimensions, instrument uncertainty, travel, force, restraints, photos and failures. The full conditioned outside product with uncertainty must be **below 20 L**. The [earlier upper stack](../mechanical/reports/Case.csv) fails. The [distributed allocation](../physical/Case/Outside.csv) still requires measurement. Leave energized continuity to an authorized instrument scope.
* [#25](https://github.com/streydog-agent/modular-ups/issues/25) must reconcile the exact integrated model, conditioned fit, package digest, supplier availability, substitutions, wiring, serial bounds, stencil, population, calibration and corrective owners. State the allowed actions individually and keep replication with #30. No earlier package supplies an approved instrument population.

Use the existing register and attach the scoped evidence to its exact revision. Record owner and independent signatures, witness, site, date, validity, article and serials, drawings, software and calibration identities, bounds, per-stimulus aborts, measured maxima with uncertainty, raw records, residual and custody decision, deviations and retest outcome. Reopen only the affected decisions when scope or evidence changes. A model, issue closure, successful check or merged design cannot advance a physical stage.
