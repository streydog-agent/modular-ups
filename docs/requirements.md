# System requirements and release status

[Kit overview](../README.md) · [Handoff](handoff.md) · [Installed design](../physical/Interface.md) · [Roadmap](roadmap.md) · [Stage decisions](Signoff.csv) · [Fixture permissions](fixture-permissions.md)

**Engineering HOLD · 0 units, 0 J.** The [stage register](Signoff.csv) has no signed approvals. Inert fit is pending. No procurement, fabrication, assembly, programming, physical trial, battery connection, operation or service is approved. Keep [eight Power and seven Control links](../physical/Interface.md#ownership-and-milestones) open at **every** station. These omissions inhibit functions but cannot prove discharge or isolation.

## Evidence for decisions

**The owner retired the entire Rev D specification.** No target, schedule, acceptance band, fault threshold or prescribed circuit from it carries forward. This applies to all disciplines and overrides older issues, review notes, test vectors and generated results. A matching value needs its own current justification.

Classify each decision input before using it.

* **Owner objective or constraint.** State what the user wants and how success is measured. A performance goal does not set an operating cutoff.
* **Implementation or trial.** State the exact population, state and revision. A programmed threshold describes what the circuit does. A simulation describes what happened under its stated assumptions. Older pass/fail labels describe their original experiments only.
* **Supported limit.** Cite the applicable part and data sheet revision, table and conditions, measured data with uncertainty, or validated calculation with traceable inputs. Show the path, node, polarity, temperature, duration, repetition, tolerances and margin relevant to the decision. Separate an operating guarantee, a transient rating and an absolute maximum. State what remains unverified.

For each proposed protection change, show a credible initiating fault, where the energy goes, the resulting stress and consequence, existing coverage, and the simplest alternative. Include an adverse case and the observation that would change the decision. Apply the same test when removing protection. Missing evidence leaves the affected claim open. It cannot establish damage, safety or a need for more circuitry.

For example, **52.5 V is retired**. Compare each local waveform, including post-trip rise and ringing, to the exposed parts on that node for that duration. Repeat separately at the branch, trunk and inverter. A crossing alone proves no damage. A trace still rising at the end of a simulation gives no upper bound. No replacement ceiling has been adopted.

## Scope of this review

**The compact kit is discharge-only.** Three identical two-board stations share a DC bus. Each has two 10 µH phases, one MCU, one FPGA, one external watchdog and local bias. Positions set the roles. The far-end key makes S03 the clock source and bus controller. S02 is the first power source on a dead bus. S01 is next to the removable inverter and reports its end of the trunk. The [implementation plan](implementation-plan.md) describes these dependencies.

The owner froze the schematic design at `7abdb79` for the offline layout and fit work. The [comparison](../physical/Fabrication/README.md#electrical-change-boundary) accounts for package assignments and two owner changes. The clip pair now uses a separate inline fuse. The load ends at the unmodified appliance. The [interface register](interfaces.csv) describes unresolved contracts. Independent [system review #116](https://github.com/streydog-agent/modular-ups/issues/116) remains open. Earlier [shared-rail contracts](https://github.com/streydog-agent/modular-ups/blob/69b63e56a6d6212de240b9b2148ab60a67953a89/docs/interfaces.csv) apply to retired hardware.

| Design objective | Evidence required before a claim |
| --- | --- |
| **450 W continuous AC from three suitable batteries** | Both factory sockets share the 120 V, 60 Hz goal. Verify the exact roster, inverter setting, load, protection, dry site and thermal envelope. No approved batteries, operating levels, runtime, surge or uninterrupted transfer today. |
| **240 W DC per station** | A branch output design point. Apply each demonstrated battery and hardware limit at the actual temperature. No continuous rating follows from a fuse marking. |
| **Below 20 L packed, batteries excluded** | Include three stations, end key, inverter, dock, guards, six covered clips with leads, restraints, tools, hardware and case. The [rigid CAD](../physical/Case/Outside.csv) is 19.055832 L. All assigned excursions together give 427 × 358 × 129.6 mm or **19.8114336 L**. Height 131 mm at those spans fails at 20.025446 L. Measure every projection together under load and after conditioning, including uncertainty. |
| **USD 1,500–2,000 for one kit** | Compare fitted quantities with cash to obtain the same complete kit, including fabrication, assembly, lots, waste, delivery and tax. Show tooling, engineering and testing separately. The [partial purchasing review](../physical/Purchasing/README.md) already exceeds the goal on fitted materials alone. |

### Battery priority and runtime

Each station has a [5.6 Ω switched characterization load](characterization.md). Before conversion on an eligible new enrollment, measure effective source resistance, keep stored charge after success and retain U530. Require a valid baseline, signed current response, actual recovery and fresh permission. Verify the pulse energy, sensor window, thermal shutdown and a failed-on switch. A single pulse cannot identify an unknown battery.

Each pair uses [Mueller BU-111-2 and BU-111-0 clips](../electronics/Interconnect/README.md#detachable-leads). The black return connects to P2 while plugged in. Check both jaw terminals when clamped, insulation, temperature sensor retention, reverse connection, crimp and splice, DC clearing and hot RMS current. The red clip and **40.264 mm of unfused 14 AWG** before F101 require independent source protection or demonstrated exclusion of a short. Neither a station trip nor the downstream fuse can clear a fault on that segment.

Admit only standalone packs whose identity, chemistry, series count, cell protection, sustained and pulse limits, approved terminal attachment and common-negative compatibility are known. Reject series taps, shared BMS or external returns, grounded chargers, vehicle-connected sources, direct pack paralleling, regenerative loads and charging. Require working cell-level protection for LFP. Maintain guards, source fusing, ventilation, gas and ignition separation, insulation, independent temperature trips and containment. Determine the operating environment from the intersection of the characterized battery and installed equipment ranges. No wet, field, grid connection or premises wiring claim.

* At each operating point the lowest applicable **hardware, battery, BMS or protection, sag, thermal, harness and optional lower user limit** wins. Apply the limits to the actual time windows and temperatures, from start through extinction. Count all takeoffs, including any ahead of a shunt. Require calibrated signed mean, true RMS, crest, reverse, timing, uncertainty and independent trip margins at total post, boost input, each phase, branch, every trunk segment and load. No current or power credit for unknown, stale or unproved data. A zero user setting requires physical isolation of all battery paths, including startup.
* Use recovered voltage and **upper** conversion and tracking bounds to protect against excessive export. Use loaded voltage and **lower** delivery bounds for available AC power. Include actual auxiliary draw, hot transport losses, every installed tap and power to recover from admitted steps. Count each loss once. Reserve cannot fund steady load. Prove safety of pending commands through measured decay. Compare the [host limits](../firmware/controls/README.md) with the [installed gross and net power examples](../physical/Review/README.md#450-w-sensitivity-at-three-equal-gross-shares). Earlier shared-supply transfer trials require new validation.
* Increase runtime at fixed output by increasing **qualified usable Wh**. Recheck each pack and its prospective fault current, BMS action, clamp attachment, temperature, age and discharge endpoint. For fixed shares stop at the first limiting source. Qualify any planned redistribution while all proofs remain valid. Cold replacement starts a new session with interrupted service. Additional stations are a future runtime option through the same modular joints. Every longer chain needs its own order, through-current, auxiliary, timing, thermal, storage and protection review. No live extension or higher output by counting stations.
* The three-source case needs three eligible members and a unique key and pilot. A future cold vacancy would require independent proof with both phase slots empty, all through paths installed, the port guarded and authority unambiguous. Unexpected battery, phase, clock, proof or through-path loss requires an independent latched system stop. No survivor increase, reassignment, automatic restart, raw fallback, live exchange or ride-through.

### AC interface and power budget

The candidate is the intact **MEAN WELL NTS-450-148GFCI**. Confirm the exact suffix, 120 V / 60 Hz setting, regulated DC source and manufacturer acceptance. The documented default is 110 V. The [combined load examples](../electronics/Inverter/Outlet.csv) show 225 W per socket at 0.8 power factor demanding 562.5 VA in total. The kit adds no AC conductor, breaker, meter or independent automatic AC disconnect. Firmware cannot measure outlet W, VA or crest. Require external measurements.

* **Installation.** Follow the [manufacturer's instruction](User-Manual.md#before-installation). A qualified installer must provide branch overcurrent protection covering both sockets. Verify clearing, GFCI operation, earth continuity, neutral behavior, leakage, isolation and residual voltage. The frame-to-bed bond provides no site earth. A ground-fault trip and DC fuse cannot establish AC branch protection.
* **Remote control.** [U9122](../electronics/Inverter/Safety.md) normally closes J402 to request OFF. An open circuit can permit operation with the factory rocker on. Check a broken lead, thermal recovery and GFCI reset while DC remains present. Do not infer a dead outlet from controller state, S3 or a switch.
* **Cooling and clearance.** Resolve [the suffix drawing and 150 mm ventilation question](../physical/Load/Inspection.md). Clear straight 151 mm projections leave nearby guard edges and wiring inside a 150 mm radial exclusion. Verify approved installation, load plug and control access, air flow, fan failure and temperature rise.

Derive available AC power from measured minimum delivery at the actual battery posts. Sum AC watts divided by inverter efficiency, auxiliary input and distribution losses at the same boundary. Count each loss once. Derive any additional reserve from the energy deficit, permitted recovery and dynamics of each supported transition. Unknown data leave that transition unqualified. There is no fixed wattage or percentage reserve.

**[Three equal gross shares](../physical/Review/README.md#450-w-sensitivity-at-three-equal-gross-shares).** A linear 450 W load, the inverter's 91% typical efficiency at 50 V and 41.8875 W of auxiliary outputs at an assumed 80% from P1 give 182.2883 W gross per station. With 95% boost, 6.731259 mΩ of hot leads and nominal cold F101 at 3.55 mΩ, each 12 V post supplies **16.215 A**. This already exceeds K402's 16 A carry point and the 25 °C holder and cartridge guidance of 12 A and 15 A. At 24 V the same example gives **8.023 A**. Both omit hot fuse rise, contact losses, ripple, unequal shares and output distribution drops. Neither qualifies a pack or establishes output capability. Require the [appliance](https://github.com/streydog-agent/modular-ups/issues/139) and [complete system](https://github.com/streydog-agent/modular-ups/issues/131) evidence.

## Open engineering decisions

See the [interface register](interfaces.csv) for provisional contracts and the [roadmap](roadmap.md) for the complete sequence. The issue links include earlier decisions. Apply each check to the current design.

| Decision | Tests that matter | Owners |
|---|---|---|
| Battery and boost limits | Hot peak and RMS, both signs, bypass currents, sag, dead logic, independent interruption, reverse polarity and switch shorts | [B1 · #103](https://github.com/streydog-agent/modular-ups/issues/103), [B2 · #104](https://github.com/streydog-agent/modular-ups/issues/104) |
| Local auxiliary supplies and trunk | Wake from zero, every takeoff, true off, P2 open at cancellation, legacy exclusion, powered-off links and continuity | [A2 · #100](https://github.com/streydog-agent/modular-ups/issues/100), [C3 · #113](https://github.com/streydog-agent/modular-ups/issues/113) |
| Clock and dispatch | One driver, ambiguous key, loss of clock, phase and leader, frozen roster, failed command rounds and no restart | [A3 · #101](https://github.com/streydog-agent/modular-ups/issues/101), [B5 · #107](https://github.com/streydog-agent/modular-ups/issues/107) |
| Energy, startup and stability | Ripple, silent OVPA recovery, open C502, passive inrush, precharge, remote sensing transfer, weak packs and maximum-load rejection | [B3 · #105](https://github.com/streydog-agent/modular-ups/issues/105), [B4 · #106](https://github.com/streydog-agent/modular-ups/issues/106), [B6 · #108](https://github.com/streydog-agent/modular-ups/issues/108) |
| AC and service | Wrong appliance, partial dock, switch mismatch, weld, leakage, residual charge, cold fuse access and externally verified isolation | [C4 · #139](https://github.com/streydog-agent/modular-ups/issues/139), [F2 · #129](https://github.com/streydog-agent/modular-ups/issues/129), [F4 · #131](https://github.com/streydog-agent/modular-ups/issues/131) |
| Mechanical and manufacturing | Two boards per station, cold expansion, all fittings, hot joints, ventilation, actual dimensions, case and full one-kit cost | [A4 · #102](https://github.com/streydog-agent/modular-ups/issues/102), [B7 · #109](https://github.com/streydog-agent/modular-ups/issues/109), [D6 · #122](https://github.com/streydog-agent/modular-ups/issues/122), [E5 · #127](https://github.com/streydog-agent/modular-ups/issues/127) |

Qualify runtime extension separately in [F5 · #132](https://github.com/streydog-agent/modular-ups/issues/132). The 1,500 W option in [G1 · #134](https://github.com/streydog-agent/modular-ups/issues/134) remains deferred.

## Auxiliary power

Each station has a [12 V converter with two feeds](relay-450.md). Battery takeoff follows R9670 and F9671. P1 uses F9673 even with K501 open. Each has one steering diode. START or PB9 via Q9650 can keep the local supply up. Control generates local 5 V and 3.3 V. Power uses [U8201](../electronics/Power/Limits.md#local-gate-supply) for its 10 V gate supply. J570 to J670 carries **BIAS_OK**. Exclude older looms that carried gate voltage the other way. The dock adds no controller or local auxiliary converter.

* **Off, wake and restart.** Prove standby draw, surge, input limits, startup from a dead bus, transfer and shutdown in every role. Count leader overhead and P1 draw outside the battery shunt. The [sequence](../electronics/Control/Sequence.md) checks sustained BIAS_OK. Verify a charged rail, failed power-good signal and warm restart separately. The one progress watchdog can withdraw commands after lost MCU or FPGA progress. A bad decision with valid pulses can survive it.
* **Hidden energy paths.** With both relays open a failed battery steering diode can still charge a lower pack through the P1 leg. Verify current below fuse pickup, DC interruption, backfeed from inactive supplies and signal-pin injection. Check the last pulse and heat soak after power loss. Prove safe operation with unpowered logic or leave that mode disabled.
* **Return continuity.** P2 is the permanent shared power return for eligible floating sources. No station actively verifies its continuity at runtime. A second S4 or S8 bond can divert current around an open P2. Test [every seam and local tap](../electronics/Interconnect/README.md#which-faults-remain-invisible), including zero current, faulty contacts, unintended earths and service leads. A passing communication test cannot prove the power return.

## Fuse service

**No service release.** A dark unit, switch position, open relay, blown fuse or withdrawn command cannot show a safe state. No live separation or probing inside the fuse bay. The [station cover and 102 mm withdrawal check](../physical/Station/README.md#stop-head-and-service-access) are mechanical studies. Neither the captive screw nor S9406 provides an electrical interlock.

| Location | Evidence required before any future procedure |
|---|---|
| Inline F101 on the positive battery lead | Verify source isolation at the clip, both ends of FH101, splice integrity, fault energy and the upstream unfused tail. The proposed 0314020.MXP and 01500603Z holder have no qualified continuous duty here. Never use the holder as a switch. |
| Station F501 and F1101 | Follow the [branch drawing](../electronics/drawings/Interconnect-Schematic.pdf#page=8). The proposed 0314010.MXP links sit in series from J7842 through J104.1 to J7843. A broken lead can split BUS_TAP. J104.2 remains on P2. Demonstrate independent proof at all four holder tabs and separated wiring with the cover closed. |
| Load F2101 | The [dock trial](../physical/Load/README.md#fixed-joint) uses a 0314020.MXP sample. Verify both sides, including appliance storage, first-flow current, holder heat and actual DC interruption. Final selection remains open. |

A future qualified procedure requires the [isolation and custody review](fixture-permissions.md#residuals-rebound-and-custody). Block restart, isolate every source including batteries, bus, auxiliary and test feeds, then prove discharge without opening a cover. Verify each island against every applicable return and the case using protected points and a proved instrument. Include OUT_F, each side of BUS_TAP, TEE_F, P1, HV_LOCAL and CAP_P. Loss of both R580 and R581 paths can separate C502 from the PA1 reading. Establish independent limits on residual current, voltage, energy, uncertainty and rebound. These proofs are missing.

Keep access blocked until cartridge retention, carrier touch protection, sealing, safe tool motion, fault diagnosis and correct reseating are independently demonstrated. Never bridge or uprate a fuse. A restart requires separate authorization.

## Manufacturing and independent review

Use the [current PCB review](../physical/Fabrication/README.md), [station and harness](../physical/Harness/Handoff.md), [load](../physical/Load/Manufacture.md), [case](../physical/Case/README.md) and [one-kit counting rules](../physical/Review/README.md#one-kit-material-boundary). Three each of Power and Control plus one Inverter give 1,490 fitted board positions. Count twelve chassis resistors through Station and keep 45 board positions unpopulated. Review the JLCPCB process, heat paths, forming trials, soldering, termination approvals, lead restraints, locks, dielectric margins and actual supplied parts.

On 29 December 2026 the [retail register](../physical/Purchasing/README.md#what-the-listed-purchases-cover) covered 200 of 261 articles. These account for USD 2,721.69 fitted, USD 15.43 cutting allowance and USD 3,053.92 excess stock, or USD 5,791.04 if bought as listed. Close 53 missing terms and eight stock shortages plus 38 work or delivery scopes, including board fabrication and assembly. Reconcile alternate wire procurement once. Full cost remains unknown.

For a future review identify the exact Git commit, scope, lot, serials, population, software, fixture, instrument calibration, energy bounds and abort criteria. Keep signed decisions and raw records with the applicable configuration. Each stage requires independent approval. A merged change, closed issue or passing offline check cannot grant permission for physical work.

| Decision | Issue | Earlier evidence to reconcile |
| --- | --- | --- |
| Requirements and independent safety | [B8 · #110](https://github.com/streydog-agent/modular-ups/issues/110), [E4 · #126](https://github.com/streydog-agent/modular-ups/issues/126) | [Current evidence](#evidence-for-decisions) · [Fixture scope](fixture-permissions.md) |
| Inert fit and limited lot | [E5 · #127](https://github.com/streydog-agent/modular-ups/issues/127), [F1 · #128](https://github.com/streydog-agent/modular-ups/issues/128) | [Fixture proposals](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/inert-evidence/) · [Prototype corrections](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/reviews/prototype/Corrections.md) |
| Build records and independent repeat | [E5 · #127](https://github.com/streydog-agent/modular-ups/issues/127), [F6 · #133](https://github.com/streydog-agent/modular-ups/issues/133) | [Blank traveler](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/build-test/forms/Traveler.csv) · [Test register](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/build-test/Tests.csv) |

[Find the original drawings, review packages and issue index](workflow.md#earlier-records).
