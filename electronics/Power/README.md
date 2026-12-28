# Power · Simplified dual-phase schematic

**Use the new command scale.** [Control C21–23](#digital-current-command) replaces the analog input chain. Old timer counts can more than double demand. PA8 now supplies 3.3 V digital PWM to U501.42. The clock on J575 remains a separate signal.

**U501 handles local overvoltage.** The [switched study](../../verification/overvoltage/Native.md) found no component that needed an earlier trip in the modeled single-capacitor losses. The separate detector is removed. **A native trip can still restart without a new arm.** The existing fault latch only covers signals that reach it. See [restart behavior](#restart-behavior) and the [evidence rule](../../docs/requirements.md#evidence-for-decisions).

**Schematic review only. JP602 stays open.** The [Control consolidation](https://github.com/streydog-agent/modular-ups/issues/92) extends the [#98 Power candidate](https://github.com/streydog-agent/modular-ups/issues/98) at `d6ce2fb`. Open the [native sheet](Power.kicad_sch) in KiCad 9 or [page 2 of the board volume](../drawings/Boards-Schematic.pdf#page=2). Read panels 01, 12 and 13 for the power path, 03, 09 and 16 for controls, 08 for OVPA and 18–20 for loss of logic power. The two-board station, common negative, startup from position 1 and phase clock remain unchanged.

**Do not update the PCB from this sheet or build the old layout.** The [113 parity findings](LayoutGap.csv) include 54 extra footprints, 13 missing, 19 net conflicts, 25 symbol differences and two footprint filter mismatches. Two new hybrids are off-board electrical components on proposed carrier contacts and also require physical integration. Placement, copper, fit, cooling, cost and 450 W operation are unverified. The [schematic BOM](BOM.csv) contains 105 fitted positions per station, including those two hybrids. Eighteen part numbers remain open. An MPN is a candidate, not purchasing approval.

## What changed

The [live pin map](Netlist.csv) compares 127 references with the 166 on DP2. It includes 92 unchanged references, 20 changed, 54 removed and 15 added. A reference includes copper and mounting features. The comparable fitted count fell from 128 to 105. M1 and most B1 parts were only proposed and are excluded from this reduction.

| Decision | Native circuit and consequence |
|---|---|
| Phase control and #90 item 15 | Keep U501, R591/592, L501/502, direct gate resistors, Q570, FAST_TRIP, SYNCIN/OUT, CMD_DIG and both enables. Use 196 Ω, 330 nF and 1 nF compensation on each leg. Native drive omits the extra M1 peak monitor, its floating supply, isolated logic, B1 low-side veto drivers and command reset. Equivalent protection is unproven. [Sensing audit](../../verification/analysis/boost/Sensing.md) identifies every lost observation and consumer. |
| 19 and 21 | Keep D503 ahead of storage and D504 at export. Add D507 in parallel with D503 on independent future launches. D502/602 become SMCJ54A. A D503 open can leave OVPA blind without the second rectifier. A shared copper break can defeat both. Confirm hot pulse, reverse, short and interruption limits in [the leg study](../../verification/analysis/boost/README.md). |
| 25 and 26 | Use native OVPA at U501.9. Keep TPS3808 and both local clamps for loss of shared 5 V. No second HV detector, retained OVP rail or private converter. |
| 28 and 29 | Omit both timed dumps and drive monitors. Keep six direct ceramics plus C524, two 56 µF hybrids C554/555 and C502 via two separate 10 mΩ links R580/581. Preserve separate copper and returns through to the posts. Use the [forced edge trials](../../verification/overvoltage/Passive.md) to investigate switching stress separately. |
| 30 and 31 | No automatic station discharge or midpoint harness in the candidate. Keep operational precharge voltage checks and central bank discharge. Treat every disconnected bank as charged. See the service requirements below. |

R518 remains 76.8 kΩ for comparison. The 14.01–25.22 A **per-leg pickup extrapolation** is neither a guaranteed peak nor a continuous rating. At 31.5 V, 11 µH, 750 ns of assumed delay raises the high case to 27.37 A. Recheck hot R591/592, both legs and the shared J589 feed under repeated limiting. There is no R501-based shutdown credit. Keep lower programmable pack limits and the independent pack cut. No new power limit or operating permission follows.

## Digital current command

[TI LM5170-Q1 SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) §§7.3, 7.5, 8.3.5.3 and 9.2.1.2.5, equations 1–4, 8–10 and 51. See [the calculation](command.py) and [assumptions for the replay](Command.csv). All results below are calculations for review. No operating or test authorization.

| Node | Wiring and check |
|---|---|
| PA8 → CMD_DIG | U701.42 drives R8223 (33 Ω) and R8220 (10 kΩ to local PGND). B0007 joins J676 to J576 with J677/J577 as reference at TP8202. At 100 kHz, a 10 ns duty error shifts the nominal command by 25 mA. Check actual edge widths, leakage, cable ringing, offset and propagation at U501.42. |
| ISETD | R611 (100 Ω) feeds U501.42 and TP601. R610 (10 kΩ) now pulls this digital input to AGND when the harness opens. The internal pull-down is typically 100 kΩ. PA8 at 3.0 V gives 2.957 V high at U501.42 and 0.4 V gives 0.394 V low before errors. TI requires ≥2 V and ≤1 V. Check unpowered injection. High-state DC draw is about 0.688 mA at 3.3 V including R8220. |
| ISETA | Only C601 (1.8 nF C0G to AGND) and TP602 attach to U501.45. The former analog divider would load the internal decoder. Verify the candidate capacitor, its leads, tolerance and high-impedance probe loading. The instrument must never drive this pin. |
| EN1 and EN2 | J573 → R7807 → U501.39/.43. R607 pulls both low with JP602 open. Q7805 also pulls them low on BLOCK. Issue zero duty and drop both enables to stop. TI explicitly recommends withdrawing EN1 for zero current. Drive inhibition does not isolate the battery, disable a shorted switch or discharge the input bank. |

**Current scaling.** U501 regulates both windings to a nominal combined 2 × 0.0625 × duty / 5 mΩ = **25 × duty A**. Keep the lower of the verified hardware and chosen battery envelopes including bias, timing, tolerances, phase imbalance and any programmed reduction. At 160 MHz and ARR 1599 the step is 15.625 mA. For an arithmetic example of 11.452 A, rounding down gives CCR 732 → 11.4375 A. The retired 11.6797 A full-scale conversion gives CCR 1568 → **24.5 A** on this circuit. Reject legacy settings and stale frames, including on battery exchange. Command values are separate from IPK and actual delivered current.

**Filter.** The 1.8 nF trial gives τ = 180 µs at TI's typical 100 kΩ internal decoder resistance. With only ±5% initial C spread, the four-τ interval is 684–756 µs and the fundamental is attenuated 40.62–41.49 dB at 100 kHz. With 220 pF the pole would be 7.23 kHz, missing TI's 40 dB design example. The computed peak-to-peak swing on ISETA over all 1,601 timer counts is largest at 50% duty (41–46 mV). Winding and capacitor ripple currents need a separate plant calculation. Check actual transfer across temperature, loop response, stability with mixed sources, duty extremes and sampled phase beats. The data sheet gives no decoder resistance corners. GISETD gain limits are specified at 10 kHz, 100% duty and GISETA at 50 mV differential. The full-scale sensitivity spans 23.49–26.62 A using those gains and 4.8625–5.1375 mΩ [shunt trials](../../verification/analysis/boost/README.md). These conditions cannot guarantee tracking here.

**Adverse input.** If CMD_DIG shorts high from a 10 A mean, the decoder alone approaches 16.16–16.64 A equivalent after 100 µs and tends to 25 A nominal. That model assumes operation continues. It excludes conversion, shutdown and battery response. U1802.67 can detect an excessive pulse at the transmitter subject to timing and configuration. A fault after R611 can escape that check. Verify the actual duty ceiling from the supported per-leg envelope, a hardware veto, independent pack cutoff, rise before cessation and protection with one or both rails absent. A held command can charge C601 even with gates stopped. Require a fresh start and prove actual discharge at U501.45 before relying on a new low request. No firmware or hardware current limit is certified.

### STM32 handoff

[The 64-pad U701 map](../Control/MCU.csv) replaces the station half of the archived firmware table. The pin check compares pad names, nets and the passive defaults of the four changed interfaces with a fresh KiCad export. The older firmware still describes the routed board. No image is authorized. Use [ST DS12288 Rev 6](https://www.st.com/resource/en/datasheet/stm32g474re.pdf), table 12 notes 5–6, the PA8 alternate functions and table 74. Verify register sequencing against RM0440 before implementation.

* At reset, keep PA8 in the reset configuration with R8220 local pull-down, PA4 DAC off with R8403 pull-down and PA9/PA10 low through R772/R775. Release the PA15/PB3/PB4 JTAG functions for readback while retaining SWD. Before driving either PA9 heartbeat or PA10 command renewal, set and verify `PWR_CR3.UCPD1_DBDIS=1`. Their USB-C dead-battery control functions can otherwise apply 5.1 kΩ pull-downs to PB6 MON_PERMIT and PB4 MON_PROOF_OK respectively. Confirm this again on reset. A timer toggling without new valid commands cannot prove freshness.
* Use PA4 DAC1_OUT1 buffered for the pack threshold. R8403 (22 kΩ) and R541 (10 kΩ) give an initial 6.87 kΩ minimum load for a positive step into discharged C537, assuming ±0.1% on both resistors. This exceeds ST's 5 kΩ minimum to VSSA. Keep direct pin capacitance within 50 pF. Measure the downward step from charged C537 and the disabled decay separately. Through both resistors alone 100 nF has a 3.2 ms time constant with the pin high impedance. Check leakage, source and sink drive, reset and rail loss. Program and verify the actual threshold at PA3 before arming. The buffered range begins at 0.2 V, equivalent to a nominal 2 A at 100 mV/A. Refuse a profile requiring a threshold outside the demonstrated range. Never round an unsafe value up to the lowest available setting.
* Before selecting PA8 AF6, preload zero duty and a disabled timer output. Require a fresh request, valid inhibition paths and verified reset state before the first pulse. Retire PA9 TIM1_CH2 for this build. Exercise held-high lines, partial reset, command exchange and aborted arming. Preserve the independent physical battery cutoff even when the MCU and FPGA disagree.

Reverting this interface requires reverting both board ends, Control logic and current scaling together to the corresponding revision. Leave all commissioning inhibits intact.

## Native overvoltage shutdown

Compared with [173caf6](https://github.com/streydog-agent/modular-ups/commit/173caf6ef2cdda0e37f24725698e86c03b77c464), remove U7801, U7802, R7801–03, R7808, R7811, C7801–03 and C7806. That takes the schematic from 116 to 105 fitted parts per station, **33 fewer placements per three-module kit**. B0007 now carries PWM on the same connector. The 339 kΩ divider drew about 0.142 mA at 48 V and the 3 V reference branch about 0.2 mA at 5 V. The two IC loads and exact procurement savings need a new ledger. No mechanical or routing savings are credited. The old comparator trial remains available in Git.

[TI LM5170-Q1 SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) §§7.5, 8.3.10, 8.3.16 and 8.3.17 describe the following behavior.

* U501.6 senses HV_LOCAL before D504. The internal pullup from VINX works with [R519](https://www.newark.com/yageo/rt0603brd0768k1l/res-68k1-0-1-0-1w-thin-film-0603/dp/46AK5766) and [C525](https://www.newark.com/kemet/c0603c220j5gactu/cap-mlcc-smd-22pf-50v-c0g-np0/dp/64K2846) to AGND. Pickup is approximately 1.185 × (1 + 3000/68.1) = **53.39 V**. Hysteresis of 100 mV at the pin gives **48.88 V** nominal release. The [51.76–55.02 V screen](Guard.csv) uses 1.15–1.22 V and ±0.1% R519. VINX tracking, 3 MΩ pullup, filter and hysteresis are assumptions or typical values. The 22 pF ±5% RC trial excludes stray capacitance and the typical 5 µs glitch filter. No latest pickup or guaranteed peak follows.
* When OVPA trips, the chip disables both high and low drivers and discharges C514. Winding current can continue through the rectifiers. With export open at 31.5 V input the [ideal switched replay](../../verification/overvoltage/Native.csv) reached 55.12 V intact and 55.92 V without C502 at the earlier 11.6797 A command proxy. Re-evaluate the actual duty, ripple and a stuck command before using those voltages. The extrapolated 25.22 A/leg case without C502 reached 59.42 V. The remaining hybrids are rated 80 V. If one common connection removes **all** large capacitors, the extreme compounded case demands 97.31 V unclamped versus 95 V continuous absolute maximum at VIN. Rule out that layout fault and check hot peak, clamp, ringing and repeated stress under #6, #7, #46 and #47. No common-open or shorted-switch protection is claimed.

## Restart behavior

[The live endpoint check](check.py) compares both native drawings. JP602 is open. The [FPGA logic](../../firmware/consolidated/control.v) is under review. The following operating cases assume a future fitted link, healthy logic, settled edges and valid clocks unless stated. They test logic, without assigning delay, hardware coverage or firmware credit.

| Event | What the existing circuit does | Consequence |
|---|---|---|
| Native OVPA alone, command high | SS_D only connects U501.12 and C514. OVPA has no specified nFAULT indication. Once the alarm clears and SS is below 0.23 V, soft start can repeat. | An open export path can cycle. Even the first retry can pass unseen. A high alarm that persists holds both phases off. |
| nFAULT actually received low | Q570 on FAST_TRIP or Q7804 on BLOCK pulls U501.27 low. J574 → J674 → U1807 → DRIVE_OK informs Control. | Require withdrawal of both enables and a fresh, deliberate arm. U501's external fault latch can reset with UVLO below 1.25 V or VCC below 8 V. Verify the latch, timing and short pulses at the real pins. |
| Request withdrawn after **observed** loss of export | Withdraw PWM_REQ, enrollment and CMD_PWM. Require EN_PWM and UVLO_D to fall. | A held-high request during re-arm must leave both enables low. Verify the actual sequence on both boards, including a frozen FPGA clock. |
| Short SYS5 dip or broken return | An uncaptured dip may leave both permits intact. A V10 interruption can erase U501 state. | Prove the actual clear and reset order. Do not assume that power restoration always requires a new arm. |

**Why no SS wire.** EN1 low already holds SS low. Feeding SS directly to nFAULT or supervisor MR can prevent the first start. An edge detector can miss a pre-existing alarm with SS already low and can react to a normal stop. An enable-derived delay also has a blind interval at startup. These options add loading to the 25 µA soft-start circuit without proving coverage.

**Time available.** The [drain sensitivity](Guard.csv) uses ΔQ = C × 4.505 V. For 68.72 µF with C502 open this gives about 310 µC, or 3.10 ms at 100 mA total net drain. With 626.32 µF intact the same trial gives 28.22 ms. The drain includes VINX loads and any recovered export. A reconnected load may collapse this interval. After release, 22 nF × (1 − 0.23) V / 25 µA gives about **678 µs** to the nominal PWM threshold. None of these intervals is a guaranteed minimum.

**Control work for #14, #92 and #96.** Evaluate R502 after D504 → TP1203/TP1202 → R530/R531 → U505 → R723/R724/C723 → U701.22 BR_ADC. This existing measurement could detect lost export during proven sustained delivery. Its final filter is nominally 11 µs. Establish minimum observable current, startup, filtering, sampling and worst-case response. Zero output is also valid at startup and light load. Raw U312 is a proposed receiver. There is no Power HV_LOCAL sense lead to it in [Endpoints.csv](Endpoints.csv). Neither signal proves a captured OVPA event.

On detected failure, request zero CMD_PWM and PWM_REQ, withdraw ENROLLED and keep both arm lines low. After deliberate revalidation require a fresh AUX_ARM, valid standby, nFAULT and clock, a fresh RUN_ARM and finally a new PWM_REQ edge with CK_READY valid. Test stale messages, CPU halt, open J574, undervoltage, rapid reconnection and a precharged output at arm. The sequence is a proposed Control interface, with no deployed firmware. A physical battery cut is still needed if energy persists with drive disabled.

## Loss of logic power

* U7803 MR, SENSE, VDD and the R7804 pullup now use SYS5. [TPS3808G50 SBVS050N](https://www.ti.com/lit/ds/symlink/tps3808.pdf) §§6.5–6.6 and 7.3.4 call for at least 10 kΩ on RESET. [R7804](https://www.newark.com/yageo/rc0603fr-0711kl/res-11k-0-1w-75v-thick-film-0603/dp/51AM7177) is now 11 kΩ ±1% (10.89 kΩ minimum initially). R7805 holds PERMIT low without SYS5. U7803 releases automatically after 12–28 ms with CT open.
* With only C7807 (100 nF) and R7810 (1 kΩ), a severed supply takes about 7.26 µs to reach 4.65 V from 5 V. R7810 costs 25 mW at 5 V and provides a defined drain. SENSE propagation is 20 µs typical at TI's test conditions. A 4.4 V, 10 µs dip can escape. Test falling and rising SYS5 through the low-voltage region with V10_AUX live. The 0.8 V POR row tests only 15 µA, versus about 55 µA from the pullup at 0.2 V RESET in that trial.
* When PERMIT falls, Q7803 releases BLOCK and R7806 raises it from V10_AUX. Q7805 clamps both enables downstream of R7807. Q7804 requests nFAULT. These share a node. Qualify Q7803 sinking about 5 mA at the [4.09 V gate trial](Guard.csv), its residual conduction with RESET low, R7806 hot loss, actual EN levels, ground offsets and backfeed. The BSS138W on-resistance at 10 V does not establish 4 V performance. Both EN and nFAULT filters are typically 2 µs.
* Keep Control JP602 and other commissioning links open. A stuck-high J673 can leave the upstream enable request high while Power inhibits U501. Check the separate ISETD command before releasing BLOCK.

## Mating changes for #96 and #92

[Endpoints.csv](Endpoints.csv) lists every remaining Power connection. It supersedes older Power rows in the harness files. This document specifies the receiving changes. Control, Tee and Disconnect remain separate reviews. Do not combine their existing drawings into a physical harness.

* J573 is EN_REQ_IN downstream of Control JP602 and upstream of Power R7807. J574, J575 and J581 retain their functions. B0007 now drives ISETD. J582 still requests a stop via Q570, now from a battery comparator. Do not rely on it for individual winding peak protection. Remove B0009–11. R8224 and TP8201 stay local to Power. Do not restore older aggregate sense wiring or the second microcontroller proposal.
* J7801's local SYS5 name means the protected V5 splice at X9604.3 after F9601. Never wire raw P4 to the board. Pair J7802 with the station return. A broken J554 or J552 could divert power current through J7802, J571 or J577. Resolve #80 and #14 before assigning wire gauges. Confirm the branch load and re-evaluate the common return.
* Supersede all Power rows of BridgeDelta and SenseDelta with this native sheet. Omit BridgeHalt, BridgeGuardA/B, SensePeak and SenseHalt additions. Retire X9602/3, F90010/11, OVP5_A/B, RD7801/2, J7803/4, J7811–14, J7821–28 and J7833/34 from the station proposal. Remove old clear and dump paths on both ends. Keep the three old pull-ups R90161/68/84 absent. Preserve shared loads on other feeds. Do not jumper missing guard indications healthy. Reconcile external fault, precharge and head logic before restart.
* Retain Control C551–553 for the analysis. Omit the station K994xx drain networks, Tee K90007/R90169 and Disconnect K90012/R90203. The optional discharge cuts do not retire separate operational sensing or isolation proof. No shorting link substitutes for a drain.

**Service remains blocked.** Nominal HV_LOCAL plus linked C502 stores about 1.35 J at nominal OVPA pickup. R7810 on SYS5 cannot discharge a detached C502. Require insulated access to both terminals of C502, each direct hybrid, the ceramic bus, Control input bank and any isolated cable or head bank. Isolate all sources and verify absence of backfeed. Use a rated, current-limited service discharge fixture and a proven independent meter at each island. Check again after removing the fixture for rebound and prove the meter afterwards. Do not reconnect unequal banks. #5 and #29 must define fixture ratings, thresholds, dwell and access before service. Keep central discharge.

## Replay

From the repository root with KiCad 9.0.2, Python, NumPy and SciPy, run the following checks.

~~~sh
python3 -B electronics/Power/check.py --check
python3 -B electronics/Power/command.py
python3 -B verification/overvoltage/native.py --check
python3 -B verification/overvoltage/passive.py --check
python3 -B tools/schematics.py --check
~~~

The first check exports fresh XML and BOM, runs all-severity ERC, checks every pin against the DP2 baseline plus explicit changes, rejects 23 corruptions, checks the live Control ends and counts PCB parity errors. Use `--write` to regenerate Power tables after design review. The overvoltage replays retain historical current stimuli for comparison. The PDF check needs PyMuPDF. `make electronics` also checks the frozen routed pair in a temporary directory using Git history at `537e14d`. [Native.csv](../Native.csv) and [Pairs.csv](../../firmware/sync/Pairs.csv) describe that legacy pair. The routed pair remains obsolete.
