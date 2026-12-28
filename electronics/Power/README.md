# Power · Simplified dual-phase schematic

**U501 now handles local overvoltage.** The [switched study](../../verification/overvoltage/Native.md) found no component that needed an earlier trip in the modeled single-capacitor losses. The separate detector is removed. **A native trip can still restart without a new arm.** The existing fault latch only covers signals that reach it. See [restart behavior](#restart-behavior) and the [evidence rule](../../docs/requirements.md#evidence-for-decisions).

**Schematic review only. JP602 stays open.** This branch implements the [Power decisions](https://github.com/streydog-agent/modular-ups/issues/90) as an inhibited [#98](https://github.com/streydog-agent/modular-ups/issues/98) candidate against main `537e14d`. Open the [native sheet](Power.kicad_sch) in KiCad 9 or [page 2 of the board volume](../drawings/Boards-Schematic.pdf#page=2). Read panels 01, 12 and 13 for the power path, 03 and 09 for controls, 08 for OVPA and 18–20 for loss of logic power. The two-board station, common negative, startup from position 1 and phase clock remain unchanged.

**Do not update the PCB from this sheet or build the old layout.** The [102 parity findings](LayoutGap.csv) include 54 extra footprints, 11 missing, 14 net conflicts, 21 symbol differences and two footprint filter mismatches. Two new hybrids are off-board electrical components on proposed carrier contacts and also require physical integration. Placement, copper, fit, cooling, cost and 450 W operation are unverified. The [schematic BOM](BOM.csv) contains 105 fitted positions per station, including those two hybrids. Nineteen part numbers remain open. An MPN is a candidate, not purchasing approval.

## What changed

The [live pin map](Netlist.csv) compares 125 references with the 166 on DP2. It includes 97 unchanged references, 15 changed, 54 removed and 13 added. A reference includes copper and mounting features. The comparable fitted count fell from 128 to 105. M1 and most B1 parts were only proposed and are excluded from this reduction.

| Decision | Native circuit and consequence |
|---|---|
| Phase control and #90 item 15 | Keep U501, R591/592, L501/502, direct gate resistors, Q570, FAST_TRIP, SYNCIN/OUT, CMD_A and both enables. Use 196 Ω, 330 nF and 1 nF compensation on each leg. Native drive omits the extra M1 peak monitor, its floating supply, isolated logic, B1 low-side veto drivers and command reset. Equivalent protection is unproven. [Sensing audit](../../verification/analysis/boost/Sensing.md) identifies every lost observation and consumer. |
| 19 and 21 | Keep D503 ahead of storage and D504 at export. Add D507 in parallel with D503 on independent future launches. D502/602 become SMCJ54A. A D503 open can leave OVPA blind without the second rectifier. A shared copper break can defeat both. Confirm hot pulse, reverse, short and interruption limits in [the leg study](../../verification/analysis/boost/README.md). |
| 25 and 26 | Use native OVPA at U501.9. Keep TPS3808 and both local clamps for loss of shared 5 V. No second HV detector, retained OVP rail or private converter. |
| 28 and 29 | Omit both timed dumps and drive monitors. Keep six direct ceramics plus C524, two 56 µF hybrids C554/555 and C502 via two separate 10 mΩ links R580/581. Preserve separate copper and returns through to the posts. Use the [forced edge trials](../../verification/overvoltage/Passive.md) to investigate switching stress separately. |
| 30 and 31 | No automatic station discharge or midpoint harness in the candidate. Keep operational precharge voltage checks and central bank discharge. Treat every disconnected bank as charged. See the service requirements below. |

R518 remains 76.8 kΩ for comparison. The 14.01–25.22 A **per-leg pickup extrapolation** is neither a guaranteed peak nor a continuous rating. At 31.5 V, 11 µH, 750 ns of assumed delay raises the high case to 27.37 A. Repeated operation can exceed R501's 4 W rating. Keep lower programmable pack limits and the independent pack cut. No new power limit or operating permission follows.

## Native overvoltage shutdown

Compared with [173caf6](https://github.com/streydog-agent/modular-ups/commit/173caf6ef2cdda0e37f24725698e86c03b77c464), remove U7801, U7802, R7801–03, R7808, R7811, C7801–03 and C7806. That takes the schematic from 116 to 105 fitted parts per station, **33 fewer placements per three-module kit**. No new signal, connector, supply or PCB. The 339 kΩ divider drew about 0.142 mA at 48 V and the 3 V reference branch about 0.2 mA at 5 V. The two IC loads and exact procurement savings need a new ledger. No mechanical or routing savings are credited. The old comparator trial remains available in Git.

[TI LM5170-Q1 SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) §§7.5, 8.3.10, 8.3.16 and 8.3.17 describe the following behavior.

* U501.6 senses HV_LOCAL before D504. The internal pullup from VINX works with [R519](https://www.newark.com/yageo/rt0603brd0768k1l/res-68k1-0-1-0-1w-thin-film-0603/dp/46AK5766) and [C525](https://www.newark.com/kemet/c0603c220j5gactu/cap-mlcc-smd-22pf-50v-c0g-np0/dp/64K2846) to AGND. Pickup is approximately 1.185 × (1 + 3000/68.1) = **53.39 V**. Hysteresis of 100 mV at the pin gives **48.88 V** nominal release. The [51.76–55.02 V screen](Guard.csv) uses 1.15–1.22 V and ±0.1% R519. VINX tracking, 3 MΩ pullup, filter and hysteresis are assumptions or typical values. The 22 pF ±5% RC trial excludes stray capacitance and the typical 5 µs glitch filter. No latest pickup or guaranteed peak follows.
* When OVPA trips, the chip disables both high and low drivers and discharges C514. Winding current can continue through the rectifiers. With export open at 31.5 V input the [ideal switched replay](../../verification/overvoltage/Native.csv) reached 55.12 V intact and 55.92 V without C502 at the command proxy. The extrapolated 25.22 A/leg case without C502 reached 59.42 V. The remaining hybrids are rated 80 V. If one common connection removes **all** large capacitors, the extreme compounded case demands 97.31 V unclamped versus 95 V continuous absolute maximum at VIN. Rule out that layout fault and check hot peak, clamp, ringing and repeated stress under #6, #7, #46 and #47. No common-open or shorted-switch protection is claimed.

## Restart behavior

[The pin and sequence checks](../../verification/analysis/boost/sensing.py) compare both Control drawings with this Power sheet. JP602 is open. The following operating cases assume a future fitted link, healthy logic, settled edges and valid clocks unless stated. They test logic, without assigning delay, hardware coverage or firmware credit.

| Event | What the existing circuit does | Consequence |
|---|---|---|
| Native OVPA alone, command high | SS_D only connects U501.12 and C514. OVPA has no specified nFAULT indication. Once the alarm clears and SS is below 0.23 V, soft start can repeat. | An open export path can cycle. Even the first retry can pass unseen. A high alarm that persists holds both phases off. |
| nFAULT actually received low | Q570 on FAST_TRIP or Q7804 on BLOCK pulls U501.27 low. J574 → J674 → U1807.3/.4 → U617.5/.6 drives RUN_OK low and clears U612.13 asynchronously. | While Control stays valid, PWM_PERMIT remains clear until a new RUN_ARM rising edge. A held high arm cannot restore it. U501's separate external fault latch can reset with UVLO below 1.25 V or VCC below 8 V. |
| Request withdrawn after **observed** loss of export | U701.54 PWM_REQ low disables U617.8. U701.55 ENROLLED low drives U507.8 PRE_OK low, clearing U612A, UVLO_D and then U612B through U617. | The existing gates can hold off a restart. PWM_REQ alone can return high. U631 can retain CLK_HELD, so rearming U612 into a stale high request can immediately enable drive. |
| Short SYS5 dip or broken return | An uncaptured dip may leave both permits intact. A V10 interruption can erase U501 state. | Prove the actual clear and reset order. Do not assume that power restoration always requires a new arm. |

**Why no SS wire.** EN1 low already holds SS low. Feeding SS directly to nFAULT or supervisor MR can prevent the first start. An edge detector can miss a pre-existing alarm with SS already low and can react to a normal stop. An enable-derived delay also has a blind interval at startup. These options add loading to the 25 µA soft-start circuit without proving coverage.

**Time available.** The [drain sensitivity](Guard.csv) uses ΔQ = C × 4.505 V. For 68.72 µF with C502 open this gives about 310 µC, or 3.10 ms at 100 mA total net drain. With 626.32 µF intact the same trial gives 28.22 ms. The drain includes VINX loads and any recovered export. A reconnected load may collapse this interval. After release, 22 nF × (1 − 0.23) V / 25 µA gives about **678 µs** to the nominal PWM threshold. None of these intervals is a guaranteed minimum.

**Control work for #14, #92 and #96.** Evaluate R502 after D504 → TP1203/TP1202 → R530/R531 → U505 → R723/R724/C723 → U701.22 BR_ADC. This existing measurement could detect lost export during proven sustained delivery. Its final filter is nominally 11 µs. Establish minimum observable current, startup, filtering, sampling and worst-case response. Zero output is also valid at startup and light load. Raw U312 is a proposed receiver. There is no Power HV_LOCAL sense lead to it in [Endpoints.csv](Endpoints.csv). Neither signal proves a captured OVPA event.

On detected failure, request zero CMD_PWM and PWM_REQ, withdraw ENROLLED and keep both arm lines low. After deliberate revalidation require a fresh AUX_ARM, valid standby, nFAULT and clock, a fresh RUN_ARM and finally a new PWM_REQ edge with CK_READY valid. Test stale messages, CPU halt, open J574, undervoltage, rapid reconnection and a precharged output at arm. The sequence is a proposed Control interface, with no deployed firmware. A physical battery cut is still needed if energy persists with drive disabled.

## Loss of logic power

* U7803 MR, SENSE, VDD and the R7804 pullup now use SYS5. [TPS3808G50 SBVS050N](https://www.ti.com/lit/ds/symlink/tps3808.pdf) §§6.5–6.6 and 7.3.4 call for at least 10 kΩ on RESET. [R7804](https://www.newark.com/yageo/rc0603fr-0711kl/res-11k-0-1w-75v-thick-film-0603/dp/51AM7177) is now 11 kΩ ±1% (10.89 kΩ minimum initially). R7805 holds PERMIT low without SYS5. U7803 releases automatically after 12–28 ms with CT open.
* With only C7807 (100 nF) and R7810 (1 kΩ), a severed supply takes about 7.26 µs to reach 4.65 V from 5 V. R7810 costs 25 mW at 5 V and provides a defined drain. SENSE propagation is 20 µs typical at TI's test conditions. A 4.4 V, 10 µs dip can escape. Test falling and rising SYS5 through the low-voltage region with V10_AUX live. The 0.8 V POR row tests only 15 µA, versus about 55 µA from the pullup at 0.2 V RESET in that trial.
* When PERMIT falls, Q7803 releases BLOCK and R7806 raises it from V10_AUX. Q7805 clamps both enables downstream of R7807. Q7804 requests nFAULT. These share a node. Qualify Q7803 sinking about 5 mA at the [4.09 V gate trial](Guard.csv), its residual conduction with RESET low, R7806 hot loss, actual EN levels, ground offsets and backfeed. The BSS138W on-resistance at 10 V does not establish 4 V performance. Both EN and nFAULT filters are typically 2 µs.
* Keep JP602, R535, R546, R8405 and R8408 open. U619.6 sees the upstream enable. A stuck-high J673 can leave the command selected while Power inhibits U501. Verify command decay independently.

## Mating changes for #96 and #92

[Endpoints.csv](Endpoints.csv) lists every remaining Power connection. It supersedes older Power rows in the harness files. This document specifies the receiving changes. Control, Tee and Disconnect remain separate reviews. Do not combine their existing drawings into a physical harness.

* J573 is EN_REQ_IN downstream of Control JP602 and upstream of Power R7807. J574, J575, J581 and J582 retain their functions. Remove B0009–11. R8224 and TP8201 move from Control to Power for local IOUT1 only. Retire Control J678, J566 and J567 departures and omit R98050/54. Keep R8210 from R501.2 to U8210.8 and R8211 from R501.3 to U8210.1 as in the corrected Control variant. The routed base still uses force taps. U8210 clips reverse current. Opposite phase currents can cancel at R501. Retain signed export, reverse interruption, SensePack, SenseProof, R9670 and battery-specific limits.
* J7801's local SYS5 name means the protected V5 splice at X9604.3 after F9601. Never wire raw P4 to the board. Pair J7802 with the station return. A broken J554 or J552 could divert power current through J7802, J571 or J577. Resolve #80 and #14 before assigning wire gauges. Confirm the branch load and re-evaluate the common return.
* Supersede all Power rows of BridgeDelta and SenseDelta with this native sheet. Omit BridgeHalt, BridgeGuardA/B, SensePeak and SenseHalt additions. Retire X9602/3, F90010/11, OVP5_A/B, RD7801/2, J7803/4, J7811–14, J7821–28 and J7833/34 from the station proposal. Remove old clear and dump paths on both ends. Keep the three old pull-ups R90161/68/84 absent. Preserve shared loads on other feeds. Do not jumper missing guard indications healthy. Reconcile external fault, precharge and head logic before restart.
* Retain Control C551–553 and C8223 = 100 nF for the analysis. Omit the station K994xx drain networks, Tee K90007/R90169 and Disconnect K90012/R90203. The optional discharge cuts do not retire separate operational sensing or isolation proof. No shorting link substitutes for a drain.

**Service remains blocked.** Nominal HV_LOCAL plus linked C502 stores about 1.35 J at nominal OVPA pickup. R7810 on SYS5 cannot discharge a detached C502. Require insulated access to both terminals of C502, each direct hybrid, the ceramic bus, Control input bank and any isolated cable or head bank. Isolate all sources and verify absence of backfeed. Use a rated, current-limited service discharge fixture and a proven independent meter at each island. Check again after removing the fixture for rebound and prove the meter afterwards. Do not reconnect unequal banks. #5 and #29 must define fixture ratings, thresholds, dwell and access before service. Keep central discharge.

## Replay

From the repository root with KiCad 9.0.2, Python, NumPy and SciPy, run the following checks.

~~~sh
python3 -B electronics/Power/check.py --check
python3 -B verification/analysis/boost/check.py --check
python3 -B verification/analysis/boost/sensing.py
python3 -B verification/overvoltage/native.py --check
python3 -B verification/overvoltage/passive.py --check
python3 -B tools/schematics.py --check
~~~

The first check exports fresh XML and BOM, runs all-severity ERC, checks every pin against the DP2 baseline plus explicit changes, rejects sixteen corruptions and counts live PCB parity errors. The PDF check needs PyMuPDF. `make electronics` also checks the frozen routed pair in a temporary directory using Git history at `537e14d`. [Native.csv](../Native.csv) and [Pairs.csv](../../firmware/sync/Pairs.csv) describe that legacy pair. The generated Power review project has no PCB. Restore the original pair from the base commit for rollback.
