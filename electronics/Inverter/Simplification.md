# Inverter simplification · #138

**Recommendation for the next revision** — make the detachable inverter module a protected DC output, a small local measurement and enable endpoint, and an intact, manually operated inverter. Use an approved branch-protected output arrangement with the factory GFCI. Drop the product promise of an independently switched, metered and remotely proven dead secondary outlet. That promise drives much of this circuit and does little to limit current at a battery post. Keep the 450 W useful-output goal open.

**Study only.** The drawing still shows the guarded architecture. All nine physical holds remain open. No startup, hardware, layout, procurement or firmware approval follows. The measured change is **16 fewer fitted positions**, eight logic packages and their bypass capacitors. The next architecture puts **556 more positions** up for replacement. This is a candidate list, with no credit for implementation or net savings.

## What should cross the boundary

| Connection | Minimum job in the proposed revision |
|---|---|
| J9106 P1 and P2 | Protected DC export and return. Battery characterization and the weakest physical path set each station's current envelope. A load request cannot raise it. Keep local interruption and reverse-current protection against other stations and stored bus energy, including a dark station or missing return. No signaling or PE conductor may carry a failed P2 return. |
| S1–2 | Isolated CAN FD. Keep the existing epoch, freshness, load admission and withdrawal protocol initially. Report timestamped bank voltage and signed SUM, LOAD and AUX samples plus validity and endpoint status to the upstream regulator. Remove outlet waveform and AC relay status as grant conditions only with the protocol change. No second voltage regulator or clock master. |
| S3–6 | Independent RUN loops. Require fresh advancing execution and both valid pulse streams. Loss of either removes physical drive without a final CAN message. |
| S7–10 | Passive dark seating and stop paths and powered readiness. Separate “endpoint awake” from “safe to admit DC load”. A broken path denies operation. Preserve the keyed end, permanent return checks and floating clock cup. S11–12 remain unused here. |

The upstream station still owns source coordination and phase timing. The endpoint consumes permission and measures what actually arrived after trunk drop. No pack depends on that endpoint for its own hard trip. If a battery leaves, shed the load when surviving sources cannot support it. Give up seamless transfer in that case. No survivor may cover the deficit beyond its own limits.

**Keep U2202 for now.** It is one STM32G474, with no inverter FPGA. Its 28-position Processor sheet includes bias, clock and command defaults. Eliminating it alone loses the U2103 SPI reader, return telemetry, local sequencing and execution witnesses. A passive tail needs a revised regulator at the nearest station or separate isolated measurement wiring. An upstream estimate is vulnerable to unknown contact drop. Even the current [pilot correction](Agreement.csv) misses the trial comparison by 3.307 mV in one row. Revisit a passive tail only after proving regulation, bank visibility, removal and dark-return behavior without the local node. Do not move battery shutdown or switch-current limiting into this MCU.

## What buys the largest reduction

### 1. Remove the custom AC branch as a product feature · #139

Use the intact NTS-450-148GFCI at the verified 120 V / 60 Hz setting, its local switch and GFCI, prescribed orientation and clearance, permanent protective earth, and an approved branch-rated overcurrent device for the installed output. Prefer a factory or listed protected cord assembly if accepted for this application. **Direct use of the bare factory outlet remains unproven.** The [manual review](../../verification/distributed/startup/Outlet.md) identifies a branch protection requirement. Confirm that the exact suffix and installation satisfy it, including the regulated DC source, available fault current, clearing, grounding and unused receptacle. GFCI does not establish overcurrent clearance.

Omit external remote control. A broken J402 lead requests operation, so two relays shorting the same cable cannot guarantee an off state. Require the appliance switch OFF at cold connection, deliberate DC start followed by local ON, and manual re-arm after loss. Test switch left ON, internal automatic recovery, backfeed, a welded DC disconnect, power loss and residual AC. DC dropout does not prove immediate AC extinction. Exclude building wiring, parallel sources, regenerative loads and automatic restart. If the required installation or restart behavior cannot be achieved, retain the necessary independent disconnect and challenge it.

Replace the [AC row](../../docs/interfaces.csv) requirement for independent DC **and AC** cuts, continuous field, PE, W, VA and crest proofs with this narrower operating mode after systems review. Preserve actual PE and protection. Verify supported loads, thermal performance, grounding and useful watts using external equipment. Revise STOP, SENSE, COMMAND, the dock and service instructions together. Delete dependencies in COLD_OK, W_PROVED, AC_GUARD, LINE_OK, RETAINED and the S7 conditions by redesigning the state machine. Never strap missing proofs high.

At 116.4 V the [existing AC calculation](../../verification/distributed/startup/Outlet.md) predicts 441.76 W after both stages, 448.34 W with the breaker alone and 450 W at the appliance terminals. The last number omits external installation losses. A protected 450 W load may require a higher continuous OEM rating. Do not count overload, the 91% typical DC efficiency or removal of protection as guaranteed output.

### 2. Move duplicate decoding into the existing controller

U2202 already receives active-low RUN A/B on PA0/PA1. Verify timer capture, ordered widths, overlap rejection and execution-dependent watchdog renewal under worst-case interrupt and DMA traffic. If proven, remove the width and order windows and their local logic. Retain external progress U2600/U2610 and RUN expiry U2601/U2611. Reconnect both independent expiries to the physical clears. Test malformed but recurring edges, stale valid streams, lost timing, MCU reset and frozen outputs. A timer retriggered by a stuck peripheral cannot prove advancing software.

Keep passive stop, actual withdrawal, a consumed manual-start latch and hardware that defaults off on missing bias. Evaluate a single restart latch with a separately proven withdrawal path in place of per-step history. A reset cannot restore a lost permit. Proposed changes affect [MCU pins](MCU.csv), [timing](Timers.csv) and the C5 state machine.

| Additional candidate set | Fitted positions currently present |
|---|---:|
| Sheets 30–43, the custom AC controls, supplies, sensors, logic and pilot | 507 |
| Sheet 29, J402, J90001, J90002 and K90002/4/5/6. Carry the OEM unit, breaker and two PE entries forward for accounting | 7 |
| Sheet 15, U2602–07 and U2612–17 with associated parts, excluding already retired U2605/U2615 | 24 |
| Sheet 16, U2620–25 and associated parts | 18 |
| **Gross replacement scope** | **556** |

Subtracting those rows from 1,480 leaves **924 existing positions** before replacements, changes to shared logic, the DC redesign and any bank changes. This arithmetic is neither a BOM forecast nor permission to depopulate a board. A complete replacement needs real branch hardware, revised termination and logic, new inhibit tests and revised mechanical and thermal allowances.

### 3. Replace the multi-stage DC dock · #140

Study a cold-mated, keyed two-pole service connection, coordinated DC feed protection, one normally open DC-rated interrupt and an independently inhibitable reverse-blocking current-limited path. Retain local default-off control. Challenge the need for K2101/2 plus K2401, both opposed switch banks, K2402/3, two match chains, contact-injection stages and per-event latches on sheets 19–28. Keep at least one bounded inrush path with a hardware time or energy limit and actual terminal-voltage check. A single soft-start device cannot earn the job until its shorted, linear and reverse-energy cases are bounded. A fuse cannot be assumed to clear a sustained resistive fault below its opening current.

Trace a hard short from every battery and from the charged bank, an open return, a failed-closed switch and a second start into a charged appliance. Check worst available current, hot path resistance, DC breaking duty, let-through energy, switch safe operating area, lead temperature, stored voltage and failed starts. At 52.5 V, 42 Ω, 10 mF and 1.5 mA the present [dock comparison](Dock.csv) already misses its early timeout by 164 ms. The [20 A collector comparison](Power.md) gives 13.5 A hot against a 15.003 A independent bound. These are unresolved counterexamples. Removing extra contacts does not solve either by itself.

### 4. Size the bank from measured dynamics · #141

[BankOptions.csv](BankOptions.csv) reuses the periodic [solver](../../verification/distributed/storage/bank.py) and [C4 budget](Delivery.csv). It sweeps one to six 10 mF cans, 35 or 70 mΩ, 90 or 91% efficiency, matched effective 6.4 mF with loss tangent 0.40 and one 14.4 mF low-impedance outlier at 0.05. The load is 450 W at the appliance, 47.6 V mean bus, full 120 Hz modulation and unchanged 30.297 W endpoint. The outlier is a sensitivity, not a guaranteed part limit.

| Cans at 70 mΩ, 91% | Matched bus ripple p-p | Minimum appliance V | Worst matched / mixed A RMS per can | Remaining DC W |
|---:|---:|---:|---:|---:|
| 6 | 0.840 V | 45.819 | 1.265 / 2.479 | +5.077 |
| 5 | 1.007 V | 45.751 | 1.518 / 2.867 | +5.087 |
| 4 | 1.258 V | 45.646 | 1.897 / 3.397 | +4.986 |
| 3 | 1.676 V | 45.460 | 2.530 / 4.166 | +4.660 |
| 2 | 2.513 V | 45.065 | 3.797 / 5.383 | +3.772 |
| 1 | 5.031 V | 43.792 | 7.607 / — | +0.606 |

One can falls below the 45 V upper alarm threshold even at 35 mΩ. Two barely clear it at 70 mΩ. Compare three and four next, including a lost can and startup from S02. With three matched cans the room becomes **−1.189 W** at 90% and 70 mΩ. The six-can upper case stores 188.2 J at 66 V. Halving capacitance halves that energy and doubles the voltage response to a given small charge step. Neither figure decides the count. Confirm bus-loop stability, OEM impedance and startup capacitance, abrupt full-load rejection, pending export, battery removal, voltage at the actual pins, uneven ripple, thermal life, clearing and cold restart. Keep existing individual links, residual checks and probes while the present bank remains. No whole-bank deletion is supported by this periodic test.

## Implemented in this study

* **Bypass.** U2640.4 already produces NO_INV. U2822.6 reuses it for MATCHED AND BLEED_LIT AND NOT INV_REQ. Remove U2823. Both uses share the same command and V3V3. A stuck-high output can now lie at entry and dwell. No independence credit for those two checks. Confirm the increased fan-out and require actual appliance and contact evidence.
* **Witness and Hall.** U3074 uses one [NOR](https://www.ti.com/lit/ds/symlink/sn74lvc1g02.pdf) to require both LIMIT inputs low. U3131 uses four sections of one [quad NAND](https://www.ti.com/lit/ds/symlink/sn74lvc00a.pdf) for both reverse quadrants, active-high BACKFEED at TP3130 and its complement POLARITY_OK. Retire U3075, U3132 and U3133. Confirm comparator slew, output transitions, narrow glitches and common-package faults before giving the detector any credit.
* **Watch and Mirrors.** Use a [dual Schmitt inverter](https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf) per function per channel at U2602, U2612, U2802 and U2812. Retire U2605, U2615, U2804 and U2814. Never share an A/B package. Sections within one lane now share a failure mechanism. Confirm pinout against controlled vendor drawings, timing, cold thresholds and common faults before layout.
* **Checks.** KiCad 9.0.2 ERC, native pin and pad comparison, 25 rejected [rewires](Mutation.csv), 44 static input combinations in [folded_logic](behavior.py) and all 84 original [adverse cases](Adverse.csv). No reduction in switching reserve or claimed electrical margin. The old CLEAR → Q_ARM → SENSE → MATCHED → IN_TIME → DC_SAFE → DOCK_OK → CLEAR feedback remains. Zero-delay convergence does not prove safe behavior during asynchronous loss or recovery. Check skew, hazards and retained-state races before release.

## Page ledger

One intact OEM appliance appears at **INV90001 on page 29**. The balance is the custom interface around it, plus the index and termination sheet. Counts are fitted symbol positions from [BOM.csv](BOM.csv) at 4054632 and this study. Logic and timer counts are subsets of the revised fitted column, respectively SN74 and LTC6993. Proposed dispositions are conditional on the changes above. No page has been removed.

| Page | Sheet | Before | Now | Logic | Timers | Next disposition |
|---:|---|---:|---:|---:|---:|---|
| 1 | Inverter | 0 | 0 | 0 | 0 | No fitted item. Keep a shorter index. |
| 2 | Front | 33 | 33 | 1 | 0 | Keep chain, keyed ends, isolated RUN and dark loops. Retire obsolete AC-key duties after remap. |
| 3 | Storage | 24 | 24 | 0 | 0 | Keep collector and branch interruption. Re-size the six stores from measured steps. |
| 4 | Stores | 38 | 38 | 1 | 0 | Test whether one bank health measurement plus a cold branch check can replace continuous per-can tracking. |
| 5 | Input | 23 | 23 | 0 | 0 | Keep local input protection and one bus-powered bias path. Recalculate inrush with the chosen bank. |
| 6 | Rails | 33 | 33 | 0 | 0 | Keep endpoint logic and floating CAN supplies. Recalculate bias after deleting AC loads. |
| 7 | Processor | 28 | 28 | 0 | 0 | Keep one local U2202. Retire AC indications and requests. Use existing pulse inputs for capture. |
| 8 | Telemetry | 28 | 28 | 0 | 0 | Keep isolated CAN and coherent DC samples. Revisit U2103 only with a replacement aperture/error budget. |
| 9 | Kelvin | 9 | 9 | 0 | 0 | Keep Kelvin routes and sense-lead fault protection. |
| 10 | Acquisition | 38 | 38 | 0 | 0 | Keep bus and source sensing plus independent veto. Challenge separate LOAD/AUX telemetry after regulator replay. |
| 11 | Filters | 44 | 44 | 0 | 0 | Re-size anti-alias and gain stages with the final ADC, including group delay. |
| 12 | Supervision | 48 | 48 | 4 | 0 | Keep reset and missing-rail withdrawal. Remove supervision of deleted rails. |
| 13 | Cooling | 34 | 34 | 2 | 1 | Use passive cooling if loss and duct measurements allow. Otherwise keep a fan with effective overtemperature shutdown. |
| 14 | Temperature | 42 | 42 | 0 | 0 | Concentrate sensing at proven hot spots. Remove AC contact and breaker probes with those devices. |
| 15 | Watch | 48 | 44 | 6 | 8 | Move width checking to U2202. Keep external RUN expiry and progress checks. |
| 16 | Appointment | 50 | 50 | 8 | 2 | Move pulse order to U2202. Retain cold controls. Replace a fixed appliance tag with physical keying if proven. |
| 17 | Consent | 20 | 20 | 8 | 0 | Remove AC prerequisites only in the new state machine. Preserve default-off permission and real inhibits. |
| 18 | Receipts | 28 | 28 | 14 | 0 | Replace duplicated entry history with one consumed manual-start latch and independent hard withdrawal if fault tests permit. |
| 19 | Dock | 21 | 21 | 2 | 0 | Keep DC interruption, precharge and safe residual handling. Test which poles are necessary. |
| 20 | Opposed | 44 | 44 | 0 | 0 | Compare one reverse-blocking, current-limited disconnect with both electronic barriers and their drivers. |
| 21 | Actuators | 51 | 51 | 1 | 0 | Remove unused coils and clamps. Keep off-state, clearance and kick control for retained actuators. |
| 22 | MatchA | 48 | 48 | 2 | 1 | Retain one direct voltage-difference measurement for a contact bypass. |
| 23 | MatchB | 47 | 47 | 2 | 1 | Delete second match chain only with an independent bound on shorted bypass or false match. |
| 24 | ContactTests | 57 | 57 | 10 | 1 | Retire unused pole challenges. Demonstrate no alternate return and no dangerous restart after a weld. |
| 25 | Pickups | 56 | 56 | 2 | 0 | Preserve actual DC terminal voltage. Remove taps on eliminated contacts. |
| 26 | Bypass | 36 | 34 | 7 | 1 | Retire bypass-specific proof if no bypass remains. Otherwise measure current and voltage through transfer. |
| 27 | Transfer | 24 | 24 | 12 | 0 | Keep controlled inrush and bounded timeout. Put ordinary sequencing in the MCU. |
| 28 | Retention | 16 | 16 | 8 | 0 | Replace per-stage retention with one manual restart inhibit plus a checked sequencer. |
| 29 | Appliance | 11 | 11 | 0 | 0 | Keep intact OEM unit and PE. Replace custom AC harness with an approved protected output arrangement. |
| 30 | Mirrors | 33 | 29 | 3 | 0 | Retire mirror supplies, optos and contact logic with K90002/4/5/6. |
| 31 | GuardA | 14 | 14 | 2 | 0 | Retire A remote and AC driver with local OEM operation. |
| 32 | GuardB | 14 | 14 | 2 | 0 | Retire B driver on the same condition. |
| 33 | Source | 54 | 54 | 0 | 0 | Retire internal AC source metering. Verify characteristics externally during qualification. |
| 34 | Output | 54 | 54 | 0 | 0 | Retire downstream metering with the secondary outlet. |
| 35 | Earth | 46 | 46 | 0 | 0 | Retire custom L–PE and N–PE probes. Preserve grounding and applicable verification. |
| 36 | Witness | 41 | 39 | 4 | 0 | Retire outlet guard, dead detectors and burden challenge together with their consumers. |
| 37 | Hall | 51 | 47 | 3 | 0 | Retire AC current and reverse-power monitor for supported standalone loads only. |
| 38 | PowerRead | 24 | 24 | 1 | 0 | Retire signed outlet ADC paths. U3142 also feeds a veto, so migrate that interface first. |
| 39 | BurdenA | 43 | 43 | 2 | 3 | Retire first RMS, VA and rate channel with the monitored-outlet claim. |
| 40 | BurdenB | 43 | 43 | 2 | 3 | Retire second channel on the same condition. |
| 41 | Field | 34 | 34 | 11 | 0 | Retire remote release and AC measurement logic. Retain DC authorization separately. |
| 42 | Outlet | 39 | 39 | 13 | 2 | Retire relay staging and outlet consent. Define deliberate local switch operation after DC startup. |
| 43 | Bond | 27 | 27 | 0 | 0 | Retire pilot only if the applicable assembly permits. Keep actual protective bonding and test points. |
| 44 | WireEnds | 0 | 0 | 0 | 0 | Remap remaining wire terminations and remove orphan leads. |
| | **Total** | **1,496** | **1,480** | **133** | **23** | Before this study there were 141 logic packages and 23 timers. |
