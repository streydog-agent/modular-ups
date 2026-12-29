# System requirements and release status

[Hardware](../README.md) · [Roadmap](roadmap.md) · [Design review](design.md) · [Stage decisions](Signoff.csv) · [Fixture permissions](fixture-permissions.md)

**Engineering HOLD · 0 units, 0 J.** The [stage register](Signoff.csv) has no signed approvals. Inert physical fit is pending. Manufacture is held at zero units and every electrical stage at zero joules. No procurement, fabrication, assembly, programming, battery connection or energized operation is approved. Leave **JP602, R535, R546, R8405 and R8408 open**.

## Evidence for decisions

**The owner retired the entire Rev D specification.** No target, schedule, acceptance band, fault threshold or prescribed circuit from it carries forward. This applies to all disciplines and overrides older issues, review notes, test vectors and generated results. A matching value needs its own current justification.

Classify each decision input before using it.

* **Owner objective or constraint.** State what the user wants and how success is measured. A performance goal does not set an operating cutoff.
* **Implementation or trial.** State the exact population, state and revision. A programmed threshold describes what the circuit does. A simulation describes what happened under its stated assumptions. Older pass/fail labels describe their original experiments only.
* **Supported limit.** Cite the applicable part and data sheet revision, table and conditions, measured data with uncertainty, or validated calculation with traceable inputs. Show the path, node, polarity, temperature, duration, repetition, tolerances and margin relevant to the decision. Separate an operating guarantee, a transient rating and an absolute maximum. State what remains unverified.

For each proposed protection change, show a credible initiating fault, where the energy goes, the resulting stress and consequence, existing coverage, and the simplest alternative. Include an adverse case and the observation that would change the decision. Apply the same test when removing protection. Missing evidence leaves the affected claim open. It cannot establish damage, safety or a need for more circuitry.

For example, **52.5 V is retired**. Compare each local waveform, including post-trip rise and ringing, to the exposed parts on that node for that duration. Repeat separately at the branch, head and inverter. A crossing alone proves no damage. A trace still rising at the end of a simulation gives no upper bound. No replacement ceiling has been adopted.

## Scope of this review

**The compact kit is discharge-only.** The [distributed plan](implementation-plan.md) assigns local auxiliary supplies to identical battery stations, the sole clock and bus regulator to the keyed upstream station, and passive terminations, a fused DC feed and the remote contact to the removable inverter module. Each station has exactly two boards, Power and Control, one MCU and one FPGA. The reference has two 10 µH boost phases and two front-service fuses per station. Revalidate its dimensions and hot limits for the new population.

The existing CAD still shows shared rails and a dedicated head. [Earlier contracts](https://github.com/streydog-agent/modular-ups/blob/69b63e56a6d6212de240b9b2148ab60a67953a89/docs/interfaces.csv) preserve that configuration. The [proposed interfaces](interfaces.csv) are unverified until the architecture review in [B8 · #110](https://github.com/streydog-agent/modular-ups/issues/110) and schematic review in [C6 · #116](https://github.com/streydog-agent/modular-ups/issues/116).

| Design objective | Evidence required before a claim |
| --- | --- |
| **450 W continuous AC from three suitable batteries** | One dry, ventilated 120 V, 60 Hz standalone outlet. Require a measured source, inverter, load, protection, site and thermal envelope for the exact roster. No approved batteries, power settings, runtime, surge or uninterrupted transfer today. |
| **240 W DC per station** | Output design point at the station branch. Use measured hot limits even if they differ from 240 W. A fuse marking gives no continuous operating limit. |
| **Below 20 L packed, batteries excluded** | Include the three stations including clock and control, end key, inverter with local electronics, dock and guards, six complete clamp leads and six clamps, all cables, caps, restraints, hinges, latches, fasteners and case. Multiply the largest simultaneous outside spans including projections, tolerances, conditioning and measurement uncertainty. The [base case](../mechanical/reports/Case.csv) is 19.834752 L nominal and **20.068977 L** at its independent upper limits. That stack fails. |
| **USD 1,500–2,000 for one kit** | Same complete inventory. Compare fitted cost and cash needed to build one kit, including pack rounding, with dated parts, quantities, currencies, assembly, delivery and tax basis. Identify tooling, engineering and lab costs separately. Report missing quotes and custom items. No purchase authority or cost guarantee. |

### Battery priority and runtime

Include a [switched characterization load](characterization.md) in every station. In an eligible new enrollment, measure effective source resistance before enabling conversion, keep stored charge after success, and retain U530. The proposed resistance, duration, sensor window and timeouts need validation. The load test does not identify an unknown battery.

Admit only standalone packs whose identity, chemistry, series count, cell protection, sustained and pulse limits, approved terminal attachment and common-negative compatibility are known. Reject series taps, shared BMS or external returns, grounded chargers, vehicle-connected sources, direct pack paralleling, regenerative loads and charging. Require working cell-level protection for LFP. Maintain guards, source fusing, ventilation, gas and ignition separation, insulation, independent temperature trips and containment. Determine the operating environment from the intersection of the characterized battery and installed equipment ranges. No wet, field, grid connection or premises wiring claim.

* At each operating point the lowest applicable **hardware, battery, BMS or protection, sag, thermal, harness and optional lower user limit** wins. Apply the limits to the actual time windows and temperatures, from start through extinction. Count all takeoffs, including any ahead of a shunt. Require calibrated signed mean, true RMS, crest, reverse, timing, uncertainty and independent trip margins at total post, boost input, each phase, branch, every trunk segment and load. No current or power credit for unknown, stale or unproved data. A zero user setting requires physical isolation of all battery paths, including startup.
* Use recovered voltage and **upper** conversion and tracking bounds to protect against excessive export. Use loaded voltage and **lower** delivery bounds for available AC power. Include actual auxiliary draw, hot transport losses, every installed tap and power to recover from admitted steps. Count each loss once. Reserve cannot fund steady load. Prove safety of pending commands through measured decay. [Host limits](../firmware/controls/README.md) and [transfer calculations](../verification/start/README.md) are separate analyses.
* Increase runtime at fixed output by increasing **qualified usable Wh**. Recheck each pack and its prospective fault current, BMS action, clamp attachment, temperature, age and discharge endpoint. For fixed shares stop at the first limiting source. Qualify any planned redistribution while all proofs remain valid. Cold replacement starts a new session with interrupted service. Additional stations are a future runtime option through the same modular joints. Every longer chain needs its own order, through-current, auxiliary, timing, thermal, storage and protection review. No live extension or higher output by counting stations.
* A verified cold vacancy keeps both phase slots empty, the body and all through paths installed and the port guarded. Prove the keyed leader is powered, the roster is unambiguous and a pilot is eligible before starting. First-position battery startup belongs to the centralized reference. Unexpected battery, phase, clock, proof or through-path loss requires an independent latched system stop. No survivor increase, reassignment, automatic restart, raw fallback, live exchange or ride-through.

### AC interface and power budget

This branch uses the intact **MEAN WELL NTS-450-148GFCI** as the candidate. [Manufacturer evidence](../verification/distributed/startup/Outlet.md) covers the factory GFCI, ventilation, manual switch, remote behavior and installation protection. Verify the exact unit, 120 V / 60 Hz selection, 48 V regulated supply compatibility and breaker coordination. The 450 W nameplate applies at the appliance. The 91% typical efficiency was measured with a linear 450 W load at 50 V DC. The [outlet model](../electronics/Inverter/Outlet.csv) deducts breaker and wiring losses.

The [direct adapter](../electronics/Inverter/Simplification.md) has a captive plug, branch breaker, uninterrupted protective earth and one cord receptacle. U9122 closes J402 to request OFF. Open remote pins permit normal operation, including a broken remote wire with the factory switch on. Switch position can never prove a dead outlet. Independent automatic AC interruption, built-in outlet metering and remote dead verification are retired for this study. Require external verification of isolation, fault clearing, GFCI operation, grounding, neutral behavior and residual voltage before accepting this mode. Assess unexpected re-energization after thermal recovery or GFCI reset while DC remains on. Never switch earth or route mains through the stations.

Derive the admitted load from measured conversion, thermal and source capability. [C4 · #114](https://github.com/streydog-agent/modular-ups/issues/114) and [F4 · #131](https://github.com/streydog-agent/modular-ups/issues/131) must demonstrate local battery limits, DC withdrawal and supported loads with external AC measurements. No W, VA or crest measurement is available to firmware.

For a given load, sum AC watts divided by inverter efficiency, actual auxiliary input and distribution losses at the same boundary. Account for each loss once. Compare this demand with the lower bound on available DC power. Derive additional headroom from the energy deficit during a supported transition, the permitted recovery time and control dynamics. Unknown recovery data leave that transition unqualified. There is no fixed wattage or percentage reserve.

For illustration on the old shared rails only, [72.9588 W of run bias](../verification/start/Stages.csv) at an assumed 80% efficiency and 450 W AC at an assumed 80% efficiency consume 653.70 W together before distribution losses or recovery. Replace both trial efficiencies and the load map with evidence for the chosen configuration.

## Open engineering decisions

See the [interface register](interfaces.csv) for provisional contracts and the [roadmap](roadmap.md) for the complete sequence. Each item below needs evidence for the proposed hardware.

| Decision | Tests that matter | Owners |
|---|---|---|
| Battery and boost limits | Hot peak and RMS, both signs, bypass currents, sag, dead logic, independent interruption, reverse polarity and switch shorts | [B1 · #103](https://github.com/streydog-agent/modular-ups/issues/103), [B2 · #104](https://github.com/streydog-agent/modular-ups/issues/104) |
| Local auxiliary supplies and trunk | Wake from zero, every takeoff, true off, P2 open at cancellation, legacy exclusion, powered-off links and continuity | [A2 · #100](https://github.com/streydog-agent/modular-ups/issues/100), [C3 · #113](https://github.com/streydog-agent/modular-ups/issues/113) |
| Clock and dispatch | One driver, ambiguous key, loss of clock, phase and leader, frozen roster, failed command rounds and no restart | [A3 · #101](https://github.com/streydog-agent/modular-ups/issues/101), [B5 · #107](https://github.com/streydog-agent/modular-ups/issues/107) |
| Energy, startup and stability | Ripple, silent OVPA recovery, open C502, passive inrush, precharge, remote sensing transfer, weak packs and maximum-load rejection | [B3 · #105](https://github.com/streydog-agent/modular-ups/issues/105), [B4 · #106](https://github.com/streydog-agent/modular-ups/issues/106), [B6 · #108](https://github.com/streydog-agent/modular-ups/issues/108) |
| AC and service | Wrong appliance, partial dock, switch mismatch, weld, leakage, residual charge, cold fuse access and externally verified isolation | [C4 · #114](https://github.com/streydog-agent/modular-ups/issues/114), [F2 · #129](https://github.com/streydog-agent/modular-ups/issues/129), [F4 · #131](https://github.com/streydog-agent/modular-ups/issues/131) |
| Mechanical and manufacturing | Two boards per station, cold expansion, all fittings, hot joints, ventilation, actual dimensions, case and full one-kit cost | [A4 · #102](https://github.com/streydog-agent/modular-ups/issues/102), [B7 · #109](https://github.com/streydog-agent/modular-ups/issues/109), [D6 · #122](https://github.com/streydog-agent/modular-ups/issues/122), [E5 · #127](https://github.com/streydog-agent/modular-ups/issues/127) |

Qualify runtime extension separately in [F5 · #132](https://github.com/streydog-agent/modular-ups/issues/132). The 1,500 W option in [G1 · #134](https://github.com/streydog-agent/modular-ups/issues/134) remains deferred.

## Auxiliary power

**Distributed plan.** Prove protected local bias at every station, including leader overhead. The inverter module must start from BUS48 while its load stays off. Demonstrate independent interruption, energy containment and no alternate battery return during missing or failed supplies. Keep P2 as the rated common negative. Reassess every connector before removing central feeds. No hot extension or live clock replacement.

**Earlier hardware only.** The following three checks describe the centralized configuration. They preserve its inhibits and failure evidence. They do not require a starter or shared rails on the replacement.

[SharedHead and SharedStation](../electronics/distribution/README.md) and the [variant changes](../electronics/distribution/Assembly/Population.csv) define the candidate for auxiliary supply, connector, isolation and return arrangements. The [power diagram](PowerDomains.svg) shows the proposed topology. Superseding a circuit does not discharge its safety obligations. The head uses one 12 V Cincon (U91001 = U2501), one 5 V, one nominal 3.3 V (3.345 V trial) and one nominal 10.5 V (10.62 V trial) converter. Keep all original omissions and the new converter enables open, including R2504, R91501, R91601, R91701, JP401, R90188, R90190, R90198 and R90346.

* **Return and isolation.** Only P2 may carry the common bus and auxiliary return. K90011 is removed. Require a rated permanent W9601 bond at each station, NT91001 at the head and fail-safe continuity proof on every segment even at zero current. Require a new keyed six-way interface that cannot mate with the old harness. P4 is now +5 V. Verify independent isolation of both poles on K8101 and K90008. Never parallel raw battery negatives. Challenge every barrier with all sensors, shields, service sources, signal leads and metalwork present.
* **Startup and power loss.** Only the head may actuate the protected J9671 on the immediately adjacent station. Both poles go to J91005. Block an empty first position, wrong polarity, absent profile or insufficient authorized current. No raw starter conductor continues through the chain. Require a fresh manual start and proof of all open paths. One central clock and one voltage loop run from before the first boost through transfer. Verify monitored break-before-make on both poles, limited recharge, mechanical release, discharge, continued clock integrity and tap voltages. AC requires a proved transfer. Latch on failure without automatic return. See the [handoff conditions](startup.md) and [verification limits](../verification/start/README.md).
* **Faults.** Trace the energy delivered after regulator failure, fan stall or lost drive. Verify input and tee turn-off. Identify any fault the remaining barriers cannot contain before specifying another cut. A common fault can remove or overdrive both channels and their monitors. Challenge every limit with control power and firmware absent. Require latched shutdown on invalid supply, return, contact or proof. Verify every separated store for residual energy and rebound before access.

See the [review findings](design.md#auxiliary-power) and [shared-rail limits](../verification/shared/README.md).

## Fuse service

**No service release.** Both [panel holders](../electronics/interfaces/README.md#station-fuses) are accessible through a hinged cover with a captive screw. There is no mechanical interlock on this cover. Battery and dock locks remain in force. Neither a dark display, a REMOVE indication, an open contactor nor a blown fuse establishes safe access.

The earlier [signal map](../electronics/interfaces/Signals.csv) shows that ZERO_A and ZERO_B sense BUS_TAP and TEE_P but miss OUT_F and TEE_F. U90139.4 sees OUT_F alone. A broken T15 or T16 can split BUS_TAP. J104.2 now stays bonded to P2. It provides no isolation. Requalify all zero-voltage proofs on the new return. A broken R580 can leave C502 charged. **Access stays blocked** until [independent checks](../verification/fuses/README.md#missing-proof-with-the-cover-closed) cover all separated segments with the cover closed. Do not probe inside the bay.

A future qualified procedure must satisfy the [isolation and custody review](fixture-permissions.md#residuals-rebound-and-custody) and the following conditions.

1. Latch shutdown and block restart. Lock out every battery, starter, auxiliary, test supply, external feed and shared bus source. Discharge all stores.
2. With a proved instrument at protected points, establish zero current and safe voltage at all four tabs, the head and all isolated stores including CAP_P. Check OUT_F, both sides of BUS_TAP and TEE_F against each applicable return and the case. Verify justified per-island voltage, current and energy limits including uncertainty with [independent rebound observation](fixture-permissions.md#residuals-rebound-and-custody). Any missing proof stops service.
3. Only after verified isolation, diagnose the fault and inspect both positions. The [service pose](../mechanical/Service.FCStd) shows the captive screw released, the cover lowered and one slotted carrier withdrawn from outside. A flat blade releases the screw and the selected carrier. Never bridge, uprate or remove a live fuse. Allow only the specified 0314010.MXP link after qualification.
4. Verify seating, continuity, insulation, seals and cover closure. Reject damage, contamination or uncertain contact pressure. Any restart needs separate authorization.

Resolve [hot-bay losses, DC interruption and fault energy](../verification/fuses/README.md), cartridge retention, touch protection in all carrier positions and sealing after cycling before any service release.

## Manufacturing and independent review

To reconstruct the historical population, apply the [shared-rail changes](../electronics/distribution/README.md) to the previous [Power and Control parts](../electronics/Parts.csv), [panel parts](../electronics/interfaces/Parts.csv), [pin assignments](../electronics/Pins.csv), [via review](../electronics/PowerVias.csv) and [station hardware changes](../mechanical/reports/Hardware.csv). These cover part of the design. Neither a complete purchase list nor a fabrication package has been released. Earlier CAM, harness routes and component totals belong to different hardware.

For a future review identify the exact Git commit, scope, lot, serials, population, software, fixture, instrument calibration, energy bounds and abort criteria. Keep signed decisions and raw records with the applicable configuration. Each stage requires independent approval. A merged change, closed issue or passing offline check cannot grant permission for physical work.

| Decision | Issue | Earlier evidence to reconcile |
| --- | --- | --- |
| Requirements and independent safety | [B8 · #110](https://github.com/streydog-agent/modular-ups/issues/110), [E4 · #126](https://github.com/streydog-agent/modular-ups/issues/126) | [Current evidence](#evidence-for-decisions) · [Fixture scope](fixture-permissions.md) |
| Inert fit and limited lot | [E5 · #127](https://github.com/streydog-agent/modular-ups/issues/127), [F1 · #128](https://github.com/streydog-agent/modular-ups/issues/128) | [Fixture proposals](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/inert-evidence/) · [Prototype corrections](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/reviews/prototype/Corrections.md) |
| Build records and independent repeat | [E5 · #127](https://github.com/streydog-agent/modular-ups/issues/127), [F6 · #133](https://github.com/streydog-agent/modular-ups/issues/133) | [Blank traveler](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/build-test/forms/Traveler.csv) · [Test register](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/build-test/Tests.csv) |

[Find the original drawings, review packages and issue index](workflow.md#earlier-records).
