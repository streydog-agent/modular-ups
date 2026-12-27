# System requirements and release status

[Hardware](../README.md) · [Roadmap](roadmap.md) · [Design review](design.md) · [Stage decisions](Signoff.csv) · [Original Rev D specification](specification.md)

**Engineering HOLD · 0 units, 0 J.** The [stage register](Signoff.csv) has no signed approvals. Inert physical fit is pending. Manufacture is held at zero units and every electrical stage at zero joules. No procurement, fabrication, assembly, programming, battery connection or energized operation is approved. Leave **JP602, R535, R546, R8405 and R8408 open**.

## Scope of this review

The original 56-section specification records the broader concept. Its proposed ratings, live exchange, accessories and expansion options do not apply to this three-station study.

| Area | Review boundary and missing evidence |
| --- | --- |
| Energy | One battery per source, two independent two-pole disconnects and one current request per battery. The nominal 48 V bus and downstream return are common. The 240 W DC per source and 450 W AC system targets have no released setting. Battery profiles, harness limits, calibrated trips and an independent load stop remain open. |
| Faults | A coherent clock return can pass with a missing conversion. Verify both gate pairs and signed currents independently. A break at R580 can leave C502 charged and remove absorption. Prove interruption, isolation and discharge for each segment. |
| Service | Cold service only. A missing through-path, live loss or phase failure requires a latched stop. No automatic restart, hot exchange or live reassignment. A verified cold vacancy leaves both phase slots vacant. |
| Transport | Three 86 mm stations, one head, one tail and six clamp leads. The [case study](../mechanical/reports/Case.csv) gives 19.835 L nominal and 20.069 L at independent upper tolerances. Complete installed fit below 20 L remains unproven. |

See the original [protection tests](specification.md#30-release-tests-for-the-core-protections), [open findings](specification.md#43-review-closure-and-added-tests), [broken conductors](specification.md#51-broken-conductors-and-fault-containment) and [dock qualification](specification.md#55-dock-and-enclosure-qualification). Reconcile those requirements against the [current design evidence](design.md) before proposing a decision.

## Auxiliary power

On this branch [SharedHead and SharedStation](../electronics/distribution/README.md) and the [variant changes](../electronics/distribution/Assembly/Population.csv) supersede Rev D and the earlier interface register for auxiliary supply, connector, isolation and return arrangements. The [power diagram](PowerDomains.svg) shows the proposed topology. Superseding a circuit does not discharge its safety obligations. Keep all original omissions and the new converter enables open, including R2504, R91501, R91601, R91701, JP401, R90188, R90190, R90198 and R90346.

* **Return and isolation.** Only P2 may carry the common bus and auxiliary return. K90011 is removed. Require a rated permanent W9601 bond at each station, NT91001 at the head and fail-safe continuity proof on every segment even at zero current. Require a new keyed six-way interface that cannot mate with the old harness. P4 is now +5 V. Verify independent isolation of both poles on K8101 and K90008. Never parallel raw battery negatives. Challenge every barrier with all sensors, shields, service sources, signal leads and metalwork present.
* **Startup and power loss.** Only the head may actuate the protected J9671 on the immediately adjacent station. Both poles go to J91005. Block an empty first position, wrong polarity, absent profile or insufficient authorized current. No raw starter conductor continues through the chain. Require a fresh manual start and proof of all open paths. One central clock and one voltage loop run from before the first boost through transfer. Verify monitored break-before-make on both poles, limited recharge, mechanical release, discharge, continued clock integrity and tap voltages. AC requires a proved transfer. Latch on failure without automatic return. See the [handoff conditions](startup.md) and [verification limits](../verification/start/README.md).
* **Faults.** Require independent proof of both overvoltage cuts, passive input and tee gate turn-off, fan stall response and hard isolation after regulator failure. A common fault can remove or overdrive both channels and their monitors. Challenge every limit with control power and firmware absent. Require latched shutdown on invalid supply, return, contact or proof. Verify every separated store for residual energy and rebound before access.

See the [review findings](design.md#auxiliary-power) and [shared-rail limits](../verification/shared/README.md).

## Fuse service

**No service release.** Both [panel holders](../electronics/interfaces/README.md#station-fuses) are accessible through a hinged cover with a captive screw. There is no mechanical interlock on this cover. Battery and dock locks remain in force. Neither a dark display, a REMOVE indication, an open contactor nor a blown fuse establishes safe access.

The earlier [signal map](../electronics/interfaces/Signals.csv) shows that ZERO_A and ZERO_B sense BUS_TAP and TEE_P but miss OUT_F and TEE_F. U90139.4 sees OUT_F alone. A broken T15 or T16 can split BUS_TAP. J104.2 now stays bonded to P2. It provides no isolation. Requalify all zero-voltage proofs on the new return. A broken R580 can leave C502 charged. **Access stays blocked** until [independent checks](../verification/fuses/README.md#missing-proof-with-the-cover-closed) cover all separated segments with the cover closed. Do not probe inside the bay.

A future qualified procedure must meet the [cold isolation requirements](specification.md#cold-service-sequence) and the following conditions.

1. Latch shutdown and block restart. Lock out every battery, starter, auxiliary, test supply, external feed and shared bus source. Discharge all stores.
2. With a proved instrument at protected points, establish zero current and safe voltage at all four tabs, the head and all isolated stores including CAP_P. Check OUT_F, both sides of BUS_TAP and TEE_F against each applicable return and the case. Verify local levels below 0.5 V with no rebound. Any missing proof stops service.
3. Only after verified isolation, diagnose the fault and inspect both positions. The [service pose](../mechanical/Service.FCStd) shows the captive screw released, the cover lowered and one slotted carrier withdrawn from outside. A flat blade releases the screw and the selected carrier. Never bridge, uprate or remove a live fuse. Allow only the specified 0314010.MXP link after qualification.
4. Verify seating, continuity, insulation, seals and cover closure. Reject damage, contamination or uncertain contact pressure. Any restart needs separate authorization.

Resolve [hot-bay losses, DC interruption and fault energy](../verification/fuses/README.md), cartridge retention, touch protection in all carrier positions and sealing after cycling before any service release.

## Manufacturing and independent review

Apply the [shared-rail changes](../electronics/distribution/README.md) to the previous [Power and Control parts](../electronics/Parts.csv), [panel parts](../electronics/interfaces/Parts.csv), [pin assignments](../electronics/Pins.csv), [via review](../electronics/PowerVias.csv) and [station hardware changes](../mechanical/reports/Hardware.csv). These cover part of the design. Neither a complete purchase list nor a fabrication package has been released. Earlier CAM, harness routes and component totals belong to different hardware.

For a future review identify the exact Git commit, scope, lot, serials, population, software, fixture, instrument calibration, energy bounds and abort criteria. Keep signed decisions and raw records with the applicable configuration. Each stage requires independent approval. A merged change, closed issue or passing offline check cannot grant permission for physical work.

| Decision | Issue | Earlier evidence to reconcile |
| --- | --- | --- |
| Requirements and independent safety | [#1](https://github.com/streydog-agent/modular-ups/issues/1), [#3](https://github.com/streydog-agent/modular-ups/issues/3), [#19](https://github.com/streydog-agent/modular-ups/issues/19) | [Requirements matrix](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/studies/requirements/Matrix.csv) · [Fixture and evidence contract](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/stage-permissions/) |
| Inert fit and limited lot | [#58](https://github.com/streydog-agent/modular-ups/issues/58), [#25](https://github.com/streydog-agent/modular-ups/issues/25) | [Fixture proposals](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/inert-evidence/) · [Prototype corrections](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/reviews/prototype/Corrections.md) |
| Build records and independent repeat | [#73](https://github.com/streydog-agent/modular-ups/issues/73), [#77](https://github.com/streydog-agent/modular-ups/issues/77) | [Blank traveler](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/build-test/forms/Traveler.csv) · [Test register](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/build-test/Tests.csv) |

[Find the original drawings, review packages and issue index](workflow.md#earlier-records).
