# Compact 450 W architecture and complexity review

**[Current work order](../AGENTS.md#current-priority) · [Handoff](handoff.md) · [Interface register](interfaces.csv) · [Release authority](Signoff.csv)**

This review describes [7954445](https://github.com/streydog-agent/modular-ups/tree/7954445482cbd800814aea29120d05c0d4443a6f) before the compact design merged into `main`. The owner subsequently reviewed [Power in #90](https://github.com/streydog-agent/modular-ups/issues/90). Start with [#6](https://github.com/streydog-agent/modular-ups/issues/6) to establish the physical current envelope. The numbered sections below organize findings by subject.

**Resolve the converter, startup and controller allocation before layout.** The fastest way to learn is to answer three questions on the *same* configuration. Can it start within the battery limits? Can it deliver 450 W on the actual auxiliary and inverter loads? Can its complete controller and three stations fit the money and space left? The existing studies answer pieces of those questions under different assumptions.

No circuitry changed in this review. It grants no build, procurement, programming or power permission. The separate value study is a cost comparison. Uncommitted return-path experiments are excluded. Values below are calculations or model results unless identified as requirements. The controller is called the head, and S01, S02 and S03 are positions in the chain.

## Decision summary

| Question | Finding and action |
|---|---|
| Is 450 W feasible? | Plausible for three suitable packs. One conditional model clears the existing reserve by only **1.36 W**. A higher monitoring load loses **1.57 W**. No demonstrated operating point. Measure or bound the dominant losses before adding circuitry. |
| Can it bootstrap? | The single-pack overlap command disagrees with the startup demand. Evaluate **S01 as the sole starter, S02 as the sole first boost**, no automatic reassignment. Keep a single phase reference. |
| Can it expand? | Retain the chain, cold enrollment and common interfaces. Validate three positions first. A fourth loaded station projects beyond the existing auxiliary rating during pickup. Adding capacity in Wh remains useful. |
| Is it under 20 L? | A conditional envelope reaches 19.9487 L. Four internal head regions fail before all routing and protection are included. Repack or eliminate functions before claiming fit. |
| Can it reach about $2,000? | The primary head plus inverter alone starts at an estimated $1,871 fitted. Even the separate low-cost concept needs $789.40 of reductions for the low self-build before tax. Change topology and construction or revisit the target. |
| Is the project ready for layout? | A placement feasibility exercise and a pin-level review are valuable now. Freeze production routing only after the current path, limits, timing and fitted population agree under #19 and #20. |

## Scope and proposed operating modes

Keep [the product goals](requirements.md). Discharge only, three interchangeable two-board 86 mm stations, one removable 120 V 60 Hz inverter, one 48 V trunk and a keyed tail. Include controller, wiring, six leads and clamps, cooling, restraint and case in cost and external volume. Exclude batteries. Preserve two externally serviceable fuses per station and service only after verified isolation and discharge. Treat 240 W per station as a design point. A 10 A marking, a key or nominal voltage cannot establish a safe current.

For the first integrated study use three individually qualified 24 V-class sources in the H trial range. Their impedance, state of charge and available current can differ. No pack is currently admitted. This reduces the number of ways to start without giving up individual programmed limits. Reintroduce the L run-only case, mixed chemistries and longer chains after each passes its own envelope. A missing or weak pack denies the affected load. Removal or loss of proof can interrupt service and require a deliberate cold restart. No live swapping, charging, automatic survivor increase, seamless transfer claim or extra 1,500 W hardware in this kit. Keep the detachable inverter boundary for a future separately qualified branch.

**Decisions reserved to the product owner.** The proposed first operating mode needs a suitable second pack to start. It would give up single-pack boot and vacant-S02 boot in this configuration. A fixed-output protected factory inverter could simplify the AC controls only if the required output monitoring, interruption and dead proof remain available or the product requirements explicitly change. These are proposals for review, not changes to the specification.

## Proposed power and control boundaries

~~~text
Every station, identical hardware
  protected pack / two fused leads / polarity and total-post protection
        |---- keyed starter branch, physically reachable at S01 only ----+
        |                                                               |
        +---- two-pole isolation, precharge, local current guard          |
                -> LM5170, two 10 µH phases -> local HV protection       |
                -> export isolation -> P1 BUS48 ----------------------+  |
  P2 high-current common return stays connected at each station        |  |
  raw battery negative stays behind its own switching boundary         |  |
                                                                      v  v
Head    BUS48 -> bank, brake and controlled DC dock        two-pole selector
                  -> removable protected inverter             -> 12 V brick
                  -> protected standalone outlet              -> 5 / 3.3 / 10.5 V
Head    single master clock + CAN commands -> every station -> coded tail
Local   hardware vetoes override commands even when communications stop
~~~

This diagram separates responsibilities. Use [actual terminal names](../electronics/distribution/README.md) and the [population overlay](../electronics/distribution/Assembly/README.md) for connectivity. The shared KiCad projects contain proposed circuits. The routed historical projects and review generator do not yet implement every overlay.

## 1. Resolve startup before expanding the selector

The [older split example](startup.md) uses an 11 V starter. [S4](../verification/tap/README.md) and [T4](../verification/transfer/README.md) instead study a keyed H starter at 24.0–29.2 V. Treat earlier examples as regression cases. H is an illustrative battery profile, not approval of a battery chemistry or brand.

| Path considered | Consequence | Disposition |
|---|---|---|
| S01 powers the head and raises BUS48 concurrently | [K1](../verification/pack-limit/README.md) limits overlap to 1.9231 A main command. The [pilot study](../verification/outer-loop/README.md) starts at 2.25 A and forecasts up to 5.50 A. Even at 29.2 V, 1.9231 A supplies at most **56.15 W** before losses against 81.231 W sustained support. | Reject combining these settings. A lower startup burden, changed sequencing or independently requalified guard could reopen it. Never override the trip. |
| S01 powers the head, any station may raise the bus | More states for proof of ownership, stale role, fallback, timing and current accounting. | Keep as a future flexibility study. |
| S01 powers the head, S02 alone raises the bus | Separates the two demands, retains one clock and identical modules. Requires cold slot identity and positive proof that the remote has no starter connected. | **First choice for a joint replay.** No automatic replacement of S02. |
| Leave the head permanently supplied from S01 | Removes the transfer event but makes runtime and control power depend on that pack, including loss and depletion. Changes the requested 48 V handoff. | Reject for this product. |
| Tie raw negatives together or diode-OR the two positives alone | Can bypass a disconnect, P2 or a current shunt through the return. A branch fuse need never clear. | Reject. One shared output per rail does not require bonding both inputs of the selector. |

**Why the split is worth testing.** The [cold calculation](../verification/outer-loop/Cold.csv) at 24 V and 80% bias efficiency estimates upper currents of 4.162 A on S01 and 6.375 A on the pilot under the 5.50 A case. The [24 S02 appointment vectors](../verification/outer-loop/Sustained.csv) give a minimum 47.471 V bus, at least 86.286 W delivered to the bus over 2–20 ms and last sustained support by 1.825 ms. The maximum simulated series-resistor pulse is 0.5261 J. Those are averaged traces. [Network timing](../firmware/controls/network/README.md) pushes a related case to 0.53519 J. Neither establishes hot pulse capability.

**Where the studies disagree.** T4 requires at most 62.25005 W secondary load in its trial. The [outer-loop transfer stage](../verification/outer-loop/Stages.csv) already budgets 62.89445 W, **0.6444 W higher**, before the later changes. T4's 85 W support assumption also misses an adverse preview case. A 110 W forecast command is a proposed transient request, distinct from delivered sustained power. The T4 recharge sensitivity reaches 11.721 A against the 11 A study ceiling. A simulated 50 µs break is not a part guarantee. The 70 mΩ hot RUN path used at transfer needs a consistent definition against the 80 mΩ stress case used during operation. Rebuild these as one trace with the actual stages, sense errors, temperature, delays and storage. A smaller actual recharge current is acceptable only if all transfer and recovery conditions are re-established.

### One proposed sequence for the first trial

| State | Conditions and responsibilities | Failure behavior |
|---|---|---|
| Cold | All mains and AC inhibited. Check polarity, pack key, residual energy, physical slot, return, tail and parked contacts. The raw starter guard must function before system rails. | Missing power or feedback cannot be a positive proof. |
| Head alive | Only keyed S01 supplies the protected starter. Keep both S01 main paths open. Establish rails, head clock, roster and P2 before switching. | Abort on timeout, wrong role, return loss or low bias. |
| Remote pilot | S02 independently proves absent starter, valid local threshold, precharge, phase readiness and first-cycle protection. Only S02 boosts. Keep S03 and AC off. | No valid remote proof means no start. Refuse a clock echo with no real switching. |
| Transfer | Qualify 48.2–48.4 V for 100 ms with error accounted for. Preview the load. Prove both cold poles open before RUN make. Maintain the same clock through break and recharge. | Detect backfeed, weld, excessive gap, bypass error or support loss. Preserve local freewheel, energy absorption and a latched stop. |
| Release | Prove physical withdrawal, both gaps, signed zero current, settled charge and no restroke. Revalidate S01's run threshold before it contributes. Stage other fans and loads. | A second press, false zero or missing proof denies S01. No early load permission. |
| Run | Enable only within the admitted three-pack envelope after all local and head checks. | Faults withdraw demand, isolate replenishment and check stored energy. No hot reassignment. |

The K1 recheck spans 72 frames of 45 PWM periods at 100 kHz, about **32.4 ms**. Do not count on S01 to fill a 2 ms support deadline. A fixed pilot may remove selector *policy* complexity. It does not prove electrical separation. Specifically challenge an opposed negative FET short with the slider still engaged, P2 open, attempted restroke and controller power absent. A remaining body diode can become an unintended return. Require independent path interruption before accepting any component deletion. The frozen design lacks a demonstrated remote parked witness and hard interlock for this sequence.

## 2. Keep the useful converter and simplify protection by function

**Owner direction after this review.** Test the native peak limiter and local OVPA against the same hot current and timing cases. Compare the circuit without the M1 fast monitor, dual active dumps and dedicated hold-up branches. Retain normal phase sensing, independent battery limits, shared-rail default-off behavior and D503. D507 removal requires evidence with D503 open. [#46](https://github.com/streydog-agent/modular-ups/issues/46) records the combined sensitivities. The old 15 A, 180 ns, 1 µs and 52.50 V values remain regression inputs until the component evidence justifies a supported envelope. No new limit is approved.

[Station bleeders are optional](https://github.com/streydog-agent/modular-ups/issues/5) if they cannot meet leakage or design constraints. Verify residual charge and service discharge even if they are omitted. The central bank is a separate decision.

Retain two synchronized LM5170 phases and direct-mounted AGP2923-103KL inductors. In the [winding study](../verification/magnetics/Station.md) one surviving phase can peak at 18.13 A versus the 15 A trial bound. The 240.9 W hot example reaches a 64.9 °C floor against 60 °C even before additional core loss. At 24 V and 85% conversion, 240 W requires 11.76 A before other draws. These results justify thermal and phase evidence rather than an arbitrary lower voltage-dependent setting. Do not infer 450 W AC by multiplying three peak station powers.

### Count the right things

Apply [Population](../electronics/distribution/Assembly/Population.csv), [BridgeDelta](../electronics/distribution/Assembly/BridgeDelta.csv) and [SenseDelta](../electronics/distribution/Assembly/SenseDelta.csv) once in order by host and reference. Respect replacements, handoffs and omitted parts. An alias, port, retained shunt or RFQ placeholder is not an additional purchased device.

| Overlay per station | Added positions | Displaced | Net |
|---|---:|---:|---:|
| B1 bridge, stop, monitoring, storage and guards | 219 | 5 | 214 |
| M1 phase, aggregate monitoring and stop | 102 | 0 | 102 |
| K1 pack threshold and proof | 65 | 2 | 63 |
| Total change relative to the shared population | 386 | 7 | **379** |

That is **1,137 net accounting positions** for three stations. The earlier shorthand describing the full B1 increase as overvoltage alone was too broad. B1 adds 58 + 66 guard positions, 60 storage, 22 stop and 13 core. M1 adds 84 peak and 18 stop. K1 adds 23 pack and 42 proof. Start simplification at the duplicated proof and energy functions. A controller swap addresses little of this population.

### A measurement earns its place by the fault it can see

| Current point | What must remain observable | Decision |
|---|---|---|
| R9670 and R9672 | Total post before split, plus starter-only return. Include bias ahead of the sensor. | Keep total and starter-zero evidence. Never add starter current to a total already containing it. Check sign and alternate return. |
| R8400 and R401 | Filtered main control and a separate signed main pickup after the front switches. Neither sees starter current. | First pair to challenge for duplication. Compare one shunt with separate front ends against two independent pickups. A shared open lead, wrong shunt or saturation must not defeat the required cut. Keep both until demonstrated. |
| R501 | Combined winding feed after input storage. Can miss circulation and upstream capacitor current. | Retain corrected Control Kelvin taps. Reassess whether simultaneous bounded winding currents can replace a separate fast sum only after proving aggregate copper, input and fault limits. |
| R591 and R592 | Individual winding current including opposing or reverse currents. | Retain both. Boost polarity is CSB minus CSA. The earlier Power polarity was correct. Do not swap these pads. |
| R502 | Branch export after local storage and absorption. | Keep export evidence for backfeed, dispatch and fault isolation. Do not infer it from pack power. |

The [M1 inventory](../verification/metrology/README.md) covers seven positions. K1 introduces R401 into this analysis, making eight. For the [illustrative H program](../verification/pack-limit/Programs.csv), 11.452 A command + 0.033 A monitoring + 0.100 A tracking + 0.600 A excursion + 0.075 A other = 12.260 A. Apply the lowest applicable battery, BMS, physical path, sag, temperature and programmed bounds at each duration. A lower user setting must still be enforceable. A zero setting requires isolation. Keep a hardware ceiling independent of commanded duty. During initial bench analysis use a single known profile to reduce test combinations. Preserve lower per-pack programming in the product.

### Which complexity to remove first

Use three classes. **Containment** prevents excessive battery current, charging a discharge-only source, fire or shock and must work through the applicable failures. **Equipment protection** can trade a repairable failure or latched shutdown against cost when that cannot initiate a hazard. **Availability and diagnostics** can be limited to cold checks, manual restart or fixture observations when losing the function cannot defeat containment. Classify by the consequence of removing a function. Two identical-looking blocks can protect different energy paths.

| Priority | Proposed simplification | Evidence required before removal |
|---|---|---|
| 1 | Eliminate automatic fallback, live roster changes, dormant higher-power profiles and simultaneous fan pickup from this build. | Key the compact hardware, exercise refused states and show the actual cold-start and run schedule stays inside the rails. Preserve future mechanical modularity. |
| 2 | Consolidate slow diagnostic scans **within** each existing channel. For example evaluate U90165 into U90140 and U90169 into U90141 per the [scan study](../verification/cost/redesign/Trials.md). | All independent inputs, test, validity and dark-state behavior survive. No shared vote across channels. Use recovered space before adding new diagnostic hardware. |
| 3 | Group profile changes into a stopped, deliberate enrollment procedure. Move optional logging, manufacturing trim and rich diagnosis to the fixture. | Keep runtime stale-command detection, actual threshold readback, independent trip, default off and pack-specific down-limits. Test stuck command, held ADC and reference failure. |
| 4 | Compare a single guarded appliance configuration with variable output settings and duplicate monitoring at the dock. | Exact inverter, fault behavior, certified boundaries and site protection must cover the delegated functions. Retain independent physical disconnect and downstream dead proof until demonstrated. |
| 5 | Evaluate fewer precharge switches and a simpler local energy network only after the energy and interruption path is fixed. | Show reverse blocking, welded bypass behavior, differential, timeout, pulse energy, leakage, terminal overshoot and clearing. No savings booked. |

### Why some superficially redundant functions must stay

* [Local containment](../verification/overvoltage/README.md) rejects two simpler networks. A blind R501 event reaches 53.054 V and a changed capacitor layout reaches 52.829 V against 52.50 V. Resolve freewheel and parasitic energy at the local terminals. A remote head brake cannot guarantee the isolated station's voltage.
* A welded 2.97 Ω dump can draw **10.61 A and 334 W at 31.5 V** with up to 1.825 J of stored energy in the cited case. See [Weld](../verification/overvoltage/Weld.csv). A fuse may carry that current. Require interruption of every replenishing source and survival through clearing. A second dump cannot remove the feed.
* The earlier fast phase budget was 180 ns through actual current arrest. A [gate sensitivity](../verification/overvoltage/Gate.csv) reaches 220.55 ns. The distinct local overvoltage target was 1 µs from the specified crossing to falling current. A [pack comparator](../verification/pack-limit/Latency.csv) example takes 11.63 µs including assumed cut, and software can take milliseconds. Treat them as different hazards. Never substitute a CAN message for local arrest.
* [Reverse flow after unloading](../verification/loss-timing/README.md) requires a separate mechanism. The study calls for blocking by 8 µs, or 6 µs with the shorter lead case, from the first decline in winding demand. The 11.63 µs pack overcurrent example begins at a different trigger and cannot establish this. A grant loss must initiate power-independent blocking and safe commutation together.
* K1's X98304 has **no demonstrated hard interruption of both B1 WITNESS paths**. U701.6 PF1 is still NC on the Control archive. Trace the [pin migration](../verification/pack-limit/Connections.csv) through the actual latch, both drivers and physical isolation. Two channels sharing a reference, supply, return or final actuator can fail together. Test loss of 5 V while drive or local energy remains.
* Keep the external fuse cover without adding an interlock as a default. The [service review](requirements.md#fuse-service) identifies unobserved OUT_F and TEE_F nodes and a split BUS_TAP possibility. A removable carrier may expose a live side from a different pack or charged store. Preserve guarded access, an independently verifiable dead state at both sides of both cartridges and a blocked service procedure until these are demonstrated.

### Follow-up for #46 and #19 · challenge the 52.50 V ceiling

Before adding dump protection, trace the origin of the **52.50 V** limit. Separate permitted continuous, transient and absolute limits at HV_LOCAL, C502, the branch and the inverter. Identify the weakest actual device at each node. Check capacitor voltage and ripple, gate and switch stress, diode recovery, brake and isolation ratings, tolerances, layout overshoot, load rejection and the disconnected terminal case. The [failed passive alternatives](../verification/overvoltage/README.md) reached 53.054 and 52.829 V in specific cases. Those values do not bound all faults. Compare a higher-rated local network, different capacitance or passive clamp against the active dumps for containment, leakage, cost and space. Retain the existing ceiling until independently justified.

The [weld calculation](../verification/overvoltage/gates.py) assumes a shorted Q7801 or Q7802 and a maintained voltage across RD7801 or RD7802. **334 W** is a stress calculation at 31.5 V and 2.97 Ω. It gives neither a probability nor a sustained temperature prediction. At 24 V the same idealized path is 194 W. Separate the initial local capacitor pulse from continued battery feed through the boost rectifiers. Check D504 reverse blocking and actual battery interruption with PWM off. The external branch fuses are downstream. Compare using the existing cut paths or a qualified fail-open element before adding supervision. Require isolation, bounded energy and no hazardous secondary damage even if a component is lost.

## 3. Reconcile the power budget at one boundary

Use the post-to-branch **lower** efficiency for available power and **upper** bounds for export protection. Count each takeoff once. Compare at BUS48 after the same dynamic reserve, inverter efficiency, auxiliary conversion, cable loss and extra loads. Include an inverter's idle loss separately only when the selected efficiency model excludes it.

[The earlier stack](../verification/outer-loop/Stack.csv) includes 20 W extra plus the 10% recovery reserve at these loads. Do not quietly spend either to make a deficit disappear. Trace the 20 W allowance to real loads and replace the recovery allowance with verified transient needs when possible. [The later K1 stack](../verification/pack-limit/Reserve.csv) adds monitoring and provisional I/O changes. The following are alternative complete rows. The last column is margin **after** reserve, expressed on the bus side.

| 450 W AC case | SYS12 load | Bus need | Margin |
|---|---:|---:|---:|
| Earlier stronger U405 | 78.209 W | 620.776 W | +4.635 W |
| K1 stronger U405, incremental M1 case | 79.420 W | 622.227 W | +1.365 W |
| Same with gross K1 burden | 79.527 W | 622.355 W | +1.236 W |
| K1 stronger U405, higher M1 burden | 81.866 W | 625.160 W | −1.569 W |
| K1 baseline named unity, incremental M1 | 77.445 W | 621.247 W | −5.011 W |

The stronger case assumes 85% boost, 84% auxiliary and 89.5% inversion floors. The baseline labeled unity still assumes conversion losses. At 89.5%, the inverter alone needs **502.79 W**. At 88%, it needs **511.36 W**, an extra **8.57 W** before added wire loss. An equal share of the 622.227 W bus demand is 207.41 W per station before restoring reserve, far above 150 W. The 1.365 W result is about 0.22% of demand. It does not cover the pending return circuit, selector revision or all uncertainties.

**First power decisions.** Obtain a credible hot efficiency envelope for the exact inverter and load. Split the [auxiliary allocations](../verification/shared/Demand.csv) into continuous, startup, intermittent and placeholder values. Identify overlap between the 20 W allowance, fan and coil reserves, proof loads and the actual fitted parts. Audit low-hold-power actuators, switched sensing and staged pickup before changing current limits. Only count a saving if the installed design and failed state support it. Re-run steady, removal, rejection and recovery with unequal packs and actual reserve. Preserve the weak-inverter case.

## 4. Keep a common clock and a short, cold-configured chain

**Power.** Preserve permanent P2 and the four shared supplies. P1 is BUS48, P3 is 12 V, P4 is 5 V, P5 is nominal 3.3 V and P6 is nominal 10.5 V. The latter two head trims are 3.345 V and 10.62 V. Mechanically exclude legacy P4 returns. The 2 mΩ per pole [adverse windows](../electronics/distribution/SharedHead/Windows.csv) miss the 3.3 V lower bound by 11.79 mV and both 10.5 V bounds by 5.65 and 1.77 mV. Resolve connector and hot copper resistance including return shift before changing references.

**Return integrity.** [Net P2 current can cancel](../verification/shared/README.md) at about 2.603 A export per station. A small current cannot prove an intact joint. With P2 open, check each signal return, shield, jaw, case, fixture and starter pole as a parallel circuit. Demonstrate passive interruption on loss of control power. Keep one rated station return landing and a separately observable continuity path. Reject bare ties to raw negative and any supervisory wire carrying the missing power current. Establish contact pressure, hot drop and installation order for T19/T21 before consuming that volume elsewhere.

**Control.** Keep one master 100 kHz source, two interleaved phases per station, fixed slot assignments for the cold roster, measured phase feedback and a local clock-loss veto. [P40](../verification/clock-interface/README.md) uses a 40% high reference to discriminate a crossed pair. The clock can be established before drive. Continued operation needs evidence from both legs. Retain the closed-loop and impedance checks for heterogeneous sources. Phase staggering reduces coherent ripple under some loads but does not establish stability. Check the measured input and output impedances, load-step saturation, loss of one source and actual propagation delay against the [outer-loop](../verification/outer-loop/README.md) and [loss](../verification/loss-timing/README.md) studies.

**CAN.** The [1 ms timeline](../firmware/controls/network/Timeline.csv) leaves 9 µs before freeze with a retry. Packet 0x040 alone repeats its counter in 65.536 s. A longer run needs demonstrated freshness. Compare a versioned single message with a wider monotonic issue field against the separate 0x041 witness. Rebudget bits, retry, stale replay, clock drift, DMA and application time. Reject rollover without proof. Keep a single head voltage controller and local autonomous current protection. Never assign sub-microsecond trips to this network.

**Expansion.** A fourth connector is not sufficient evidence of more runtime. A first-order extra station based on [Feeders](../verification/shared/Feeders.csv) and the [S4 burden](../verification/outer-loop/README.md) adds 8.7096 + (2.6 + 4.15 + 1.05 + 0.055 × 5) / 0.8 = **18.80335 W** at SYS12. Applying that increment to the previous 76.95445 W last-fan stage gives 95.7578 W / 11.49 V = **8.334 A**, over the 8.3 A nameplate even before additional hot derating. This is an extrapolation, not a measured limit. Qualify lower auxiliary demand or resize the single shared source before claiming a fourth active station. Check far-end rail drop, P2, clock skew, network loading and thermal coupling again. Larger qualified Wh or a cold battery change can improve duration without a new live roster. Maintain the chain architecture for #87.

## 5. The head is the first cost and volume decision

The primary [fitted head estimate](../electronics/head/Allocation.md) includes the inverter and bank. Low is **$1,871.07**, planning **$3,424.38**, of which $2,384.04 is allowances. It excludes stations, case, main wiring and board fabrication among other expenses. The low case would leave just **$128.93** for everything else. The top low-case functions are startup excluding the brick ($381.86), central sensing and veto ($371.55), and four supplies including the brick ($280.76). Together **$1,034.17**. Review these as a system. A firmware change to pilot selection alone has zero booked savings.

**AC boundary.** [The older requirements](requirements.md) name NTS-450-148US. [The later dock study](../electronics/dock/README.md) prices NTS-450-148GFCI. Pin the exact ordering suffix, 120 V setting, factory protection, neutral and earth behavior, allowed remote state, fitted dock and backfeed behavior before using either curve or price. Keep mains confined to the guarded appliance. The 450 W nameplate cannot guarantee simultaneous real power, VA, surge and protection tolerance. At 116.4 V a 3.75 A limit yields only 436.5 W at unity power factor. Treat absent LIMIT_OK or DEAD_OUTPUT evidence as an inhibit. A manual switch or GFCI alone cannot perform those functions.

### Reprice the smaller alternative honestly

The [value trial at 6f0c2eb](https://github.com/streydog-agent/modular-ups/blob/6f0c2ebd88c6947d0bd6a9d29da71801b4533ffe/verification/cost/value/Bench.md) uses different circuits, hosts and purchasing assumptions. Never add its totals to the primary. Its listed $2,195.57 plus **$174 for eight bare boards** and $229.83 low unquoted allowances equals $2,599.40. Supplies $48 plus freight $142 give **$2,789.40** before taxes, duties, personal labor and later revisions. The fabrication basis is a pooled four-layer 1 oz schedule. Stackup, current density, thermal vias, finish and process have not been accepted.

The previous illustrative budget understated the controller and available money for shipping. Here is a harder **design challenge**, using the [same grouping](https://github.com/streydog-agent/modular-ups/blob/6f0c2ebd88c6947d0bd6a9d29da71801b4533ffe/verification/cost/value/BenchGroups.csv). Hold $593.83 of the above charges fixed. Only $1,406.17 remains for listed goods. These are targets for testing feasibility, with no vendor discounts or part deletions assumed.

| Listed group | Trial cash | Challenge allocation | Required reduction |
|---|---:|---:|---:|
| Three Power and Control populations | $979.48 | $630.00 | $349.48 |
| Controller and bank populations | $539.06 | $310.00 | $229.06 |
| AC dock including inverter | $165.54 | $166.00 | −$0.46 |
| Jaw harnesses, station hardware, tail, common interfaces and case | $511.49 | $300.17 | $211.32 |
| Listed total | **$2,195.57** | **$1,406.17** | **$789.40** |

Even making the listed controller and bank free leaves $2,250.34. Removing all $35.75 of microcontrollers would barely move the result. Requote the station analog and protection groups, consolidate harness assembly and enclosure fabrication, and cost one controller layout with every contact and store. If the proposed construction does not support these reductions, report the lowest defensible complete cash target or open a separate architecture investigation. Keep unknowns, assembly and delivery visible. Do not recover money by dropping fault protection or pricing a different kit as the selected one.

### Fit must close inside and outside

* The [tolerance study](../mechanical/materials/reports/Envelope.csv) shows 19.5804 L at CAD pitch and 19.9487 L at one adverse corner, leaving only 0.574 mm in height. A further 0.30 mm on all three axes gives **20.0157 L**. The earlier 20.0690 L failure and stowage failures remain relevant.
* [Four head regions](../electronics/head/results/Bays.csv) are short by 26.37, 13.98, 12.02 and 9.55 cm³ for brake, discharge, distribution and primary switching. Together roughly 61.9 cm³ of **local** deficit. The 51.3 cm³ external allowance cannot be exchanged directly for that space. K2403, K2101 and K2401 fail their assigned regions in every orientation. Try repartitioning bank, disconnect and discharge together with the actual busbars and service space.
* [Power placement pressure](../verification/metrology/Pressure.csv) gives zero admissible seats for the B1 and M1 additions under the strict obstacle interpretation. The [Control estimate](../verification/pack-limit/Area.csv) leaves only 405.6 mm² under its tighter assumptions. Area alone cannot prove routing. Reserve actual switch loops, Kelvin pairs, thermal spreading, fastener access, fuse extraction, wire bends, maintenance tools and airflow. Require native and STEP occupied solids at both poses. Keep the two-board station constraint.

## 6. Change the order of work

At the original review the working baseline differed from the then-current main by 42 commits and 958 paths including 608 CSVs, 23 schematics and only one directly changed PCB, ClockHead. Generated variants are additional evidence. Counts cannot measure labor. They show that the path from a proposed schematic to a physically integrated station needs an explicit owner. The earlier broad run took about 41 minutes while a scoped integration run took about three. They covered different revisions and workloads. Never infer coverage from duration.

See [AGENTS.md](../AGENTS.md#first-batch) for the current assignments. The following evidence is needed later. It is grouped by dependency and carries no current assignment.

<a id="proposed-next-slices-in-dependency-order"></a>

### Follow-on engineering evidence

| Slice and issue references | One deliverable | Acceptance or useful rejection |
|---|---|---|
| A. Startup and power budget, #48 #49 #79 #80 #83 | One concise state trace for S01 starter and S02 pilot on a common set of installed loads. Use the reviewed current and load envelope. | Match transfer load, ramp, current permission, timing and energy in the same case. Reject single-slot conflict, absent remote proof, loss of P2, false zero and a welded return. Name the first failing bound if infeasible. |
| B. Control endpoint audit, #5 #7 #14 #22 | One pin-to-actuator redline against actual Control and Power nets. Trace the selected protection variant. | Account for X98304, both WITNESS gates, PF1, R401 polarity and both U307 reference changes. Show a current path that really stops, or list exact missing connections. |
| C. Head economics and fit, #59 #63 #71 | One matched head population, occupied bay section and quote-backed cash comparison. Identify provisional allowances. | All four local failures addressed, protected AC boundary named and complete one-kit gap reported. If infeasible, take the economic decision before another hardware revision. |
| D. Station feasibility, #6 #12 #55 #19 | A placement study with two board outlines, real magnetics, storage, current loops and thermal path using the reconciled parts. | Account for every displaced and added site. Reject overlap, excessive neck inductance, missing cut or inaccessible fuse. Review before production layout. |
| E. Representative hardware, #20–25 and later measured gates | Start with the smallest reviewable converter and local protection layout. Then integrate one station, three DC stations, head and protected appliance. | Separate KiCad checks, manufacturing review, permitted fixture stage, measured limits and complete assembly. The early fixture needs independent limits and safe energy disposal. Never bypass the release gates. |

**Decision boundary.** [#89](https://github.com/streydog-agent/modular-ups/issues/89) records the reviewed schematics. [#19](https://github.com/streydog-agent/modular-ups/issues/19) independently checks one complete configuration before layout. Preserve rejected alternatives and failed cases in Git. This review grants no permission to build or energize.
