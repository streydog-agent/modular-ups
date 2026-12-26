# DP1 synchronization and command review

**HOLD · 0 W authorized.** Each source still has one Control board, one Power board and one fixed slot on the isolated clock line. U501 now uses both channels. Keep JP602, R535, R546, R8405 and R8408 open. The default logic outputs are constant low. The C comparison has no pin, timer, bus, flash or actuator interface. No configuration image or power test is provided.

![The three sources and their nominal phase and clock-return positions](Timing.svg)

## Fixed positions through a vacancy

[TI SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) §§7.5 and 8.4.1, Table 8-1 permit three 120° external clocks and three internal 180° partners. U501.29 connects to U501.31 VCCA_D. In boost, LO2 trails LO1 by 175–185°. The **SYNCOUT clock is nominally 90°**, a separate signal. Keep the [front-entry master](../../consolidation/head/ClockHead.kicad_pro) broadcasting 100 kHz through shutdown until current has ceased. Never cascade SYNCOUT to another source. Preserve the floating A/B pair and CLK_R_ISO, end termination and through-poles, including at a vacant battery.

| Physical source | SYNCIN / CH1 | CH2 modulo cycle | SYNCOUT nominal | What happens with source 2 isolated cold |
|---|---:|---:|---:|---|
| 1, nearest head | 0 | 500 | 250 | Keeps both slots |
| 2 | 333 | 833 | 583 | Both slots vacant |
| 3 | 667 | 167 | 917 | Keeps both slots |

The table uses 10 ns ticks after common launch latency. CH2 of source 3 occurs at tick 1,167 relative to the same head edge. The figure folds it into the next cycle. No FPGA line drives CH2 separately. In [Vacancies.csv](Vacancies.csv) the two slots disappear together. Each retained position needs a known physical identity and verified through path. The receiver models a cold vacancy as an isolated station with explicit zero policy, a valid roster and zero current. A missing board, a broken link, a live loss or a partial leg failure requires a latched stop. No automatic restarts, survivor load pickup or live phase reassignment.

[Phases.csv](Phases.csv) compares all 136 hypothetical station positions with actual RTL launches. For N installed positions use the [existing slot labels](../../l32/clock/Profiles.csv), including step five modulo 14. For odd N, round 1,000 × slot / N. For even N, round **500 × slot / N**. The former full-turn rule would place each even-chain CH2 on another CH1. Add 500 ticks modulo 1,000 for the partner. The 14- and 16-position studies now have 28 and 32 distinct nominal edges. Only one and three installed positions have test profiles at the station top. All counts are inhibited by default.

### Timing limits for a future inverter

[Spacing.csv](Spacing.csv) starts at 10,000 / (2N) ns and subtracts the [existing relative budget](../../studies/clock-validation/Budget.csv) including rounding. Add 10,000 × 5/360 ns error per adjacent CH2. At three sources the legs alternate. At even counts, two adjacent CH2 edges can shift in opposite directions. The line model uses the prior front-entry geometry and assumed receiver, capture, PLL and gate spread. Re-measure actual line lengths, propagation, skew, switching jitter, supply, loading, connector and temperature effects. Values are nominal-frequency sensitivity estimates. Negative spacing means edge order could reverse.

| Positions | Nominal gap ns | Prior relative ns | Additional interleave ns | Remaining ns |
|---|---:|---:|---:|---:|
| 3 | 1,666.67 | 247.01 | 138.89 | 1,280.77 |
| 14 | 357.14 | 271.89 | 277.78 | −192.52 |
| 16 | 312.50 | 276.39 | 277.78 | −241.67 |

These are rising-edge intervals. Conduction normally overlaps. The figures cannot set bridge dead time or guarantee ripple cancellation. The [long-chain line screen](../../studies/clock-validation/) already excludes both expansions. Any larger inverter needs new line, phase, auxiliary supply, thermal, current, bus stability, load rejection and interruption qualifications. Keep one voltage-regulating head. No inverter switching phase or power entitlement is inferred.

## Native hardware and clock logic

[boards.py](boards.py) checks both native [DP1](../kicad/) captures and layouts, counting repeated pad numbers once per footprint. It compares 1,037 Control and 393 Power pin identities, the inherited 20 A/B tracks, the seven [LPF](../../consolidation/phase/station.lpf) user pins, all U1802 sites, selected ClockHead pins and the five DNP barriers. [Pairs.csv](Pairs.csv) lists the relevant matching pad names. Net agreement cannot verify the physical harness.

* U1801 is receive-only between J1801 and J1802. U1802.5 samples CLK_RX on local X1801 at pin 4. Pin 12 drives R1801, J675 → J575 → U501.40. U1803 watches the local end only. U501.41 returns on J581 → J681 → U1807 → U1802.11. Pin 13 CK_PHASE_OK combines with watchdog and reset through U617. U1802.14 observes UVLO_D, pin 20 takes reset.
* [dp1.v](dp1.v) adapts the [M18 core](../../l32/clock/phase.v) and [station](../../consolidation/phase/station.v). Require an independently verified cold order, calibration, safe rails, power isolation and all retained hardware proofs. U612 requires a fresh AUX_ARM edge for standby. Hold U501.39 and .43 together low on EN_PWM. R521 at 10 kΩ disables TI's startup FET check. Require independent failure detection. The 131,072-tick dwell allows 1.311 ms before acquisition. Verify actual standby and disabled drivers under §8.3.2.
* Check 995–1,005 ticks between rising edges and 480–520 high ticks on the reference. Launch after synchronization, six common cycles and the slot offset. Simulated reference capture in the profile sweep adds 24 ns. Emit 25 high ticks, targeting 250 ns within the 100–500 ns input requirement. At U501 verify high above 2 V and low below 1 V. Discard 64 launches and their returns, then require 16 consecutive valid returns before proof at launch 81. Keep both enables low through any clock change. TI §8.3.14 describes about 500 µs settling with possible transient frequency reduction of 25%.
* Calibrate FB as the entire launch-to-synchronized-return interval on each station. The test uses 253 ticks, with a nominal 250-tick clock delay and three capture ticks. A trial guard of 251–262 ticks limits the allowed cold center. This is an engineering assumption. Reject unknown calibration and the former 333-tick setting. The rising-edge test accepts FB ±6 ticks and width 20–42 ticks. Verify actual U501.41 width against TI's 240–370 ns separately. The logical window allows capture uncertainty. Confirm bias, open-wire behavior, thresholds, startup signature and synchronized timing at U1807.
* Preserve separate RUN_ARM and PWM_REQ edges after all proofs. JP602 remains open between PWM_DRV and EN_PWM. R8309 and R607 pull down the enable. A request drop alone can leave stored permission. Require an independent retained veto on EXT_OK at J7613 and on inverter demand. A fault, reset or power loss must withdraw all permissions, with a new session only after verified isolation, discharge, manual clearance and a new roster.

[Incidents.csv](Incidents.csv) replays the 18 original interlock incidents with the discrete model generated from actual DP1 pads. Loss after a complete feedback pulse dropped **simulated PWM_DRV** in 9.789 µs. XO stall high took 27.095 µs under an assumed 27.1 µs watchdog. A zero in the table means an ideal gate response. These omit real gate delays, actuator action and current decay. Compare the [1.151 µs shorted-leg arrest screen](../analysis/README.md). Clock supervision cannot provide fast fault interruption.

### Distinguish actual conversion from plausible feedback

[timing_tb.sv](timing_tb.sv) demonstrates two dangerous acceptances. A coherent injected return qualifies with the converter absent. Reversing A/B before acquisition can qualify 5 µs late. A broken SYNCIN wire can also leave the local watchdog satisfied. The FPGA has no independent access to winding behavior.

[Witness.csv](Witness.csv) records 44 synthetic checks. [witness.py](witness.py) extends the [independent fixture](../../studies/clock-validation/) to both legs. Use unwrapped records, a separate isolated common timebase and calibrated channels. The proposed observation compares head, RX, SYNCIN and SYNCOUT, both low gates **after** R512/R612 at Q502.4/Q602.4, opposite high gates relative to SW1/SW2 at Q503.4/Q603.4, both switch nodes and positive winding slopes at R591/R592. Cross-check signed current independently. R501 sees only the total. A pulse or an IOUT reading cannot establish correct conduction.

The trial assumes ±5 ns per timestamp and 10 ns interval allowance, nominal CH1 gate delay 110 ns, CH2 separation 5,000 ns and 257 ns maximum CH1 pairwise budget. Missing edges, timing errors or uncertain skipped pulses veto the synthetic case. Quiet standby and forged standby remain indistinguishable. Fabricating every observation coherently also passes. Physical observers, independent latches, first-cycle containment, dead-time evidence, autonomous missing-event timeout and a proven chain-wide veto remain open. The trace checker consumes completed records and cannot stop a plant.

## One current request per battery

[review.c](review.c) adds a cold binding and dual-leg checks around the existing [C receiver](../../engineering/controls/receive.c). It compares serial, calibration, logic identity, position, count and FB. Loss of either independent leg proof, balance, a through-pole, the global proof, issue freshness or the original battery, pickup and branch checks latches the entire comparison off. Keep the larger prior reservation until measured decay. The test assumes independent evidence for conversions already observed. No real source supplies these proofs or a trusted issue timestamp. The V4 frame lacks that timestamp. Retain the [watchdog and freshness holds](../../studies/controls-integration/).

U701.42 / PA8 CMD_PWM controls the 2.5 V U8220/U8221 chopper. R8221 and C8223 filter the duty. U618 gives 1 + 1.8/10 gain. U619 selects ground with EN_PWM low. For the **hypothetical** high selection, use R609 + 9 Ω assumed switch + R611 = 9,639 Ω into R610 ∥ 170 kΩ typical. At U501.45 this gives 1.45996 V full scale. With both 5 mΩ shunts, 4 A/V per winding means **11.67970 A aggregate** nominal. DIR and ISETD are grounded. The 3.92 kΩ × 470 nF first pole alone takes about 8.77 ms for a full downward step to reach 100 mA residual. Real current and shutdown have separate dynamics.

[Comparison.csv](Comparison.csv) uses a hypothetical 1,000-step command scale, independent of the FPGA clock. Round down or reject a nonzero request outside the representable range. A 4,630 mA comparison gives word 396, 578.145 mV and 2,312.58 mA per winding ideally. No temperature, tracking or imbalance guarantee follows. Characterize command limits and discharge, both individual RMS and peak currents, pickup transfer, opposing currents and the common shunt. Demand requires independently measured limits. See [Command.csv](../analysis/Command.csv) for sensitivity.

## Reproduction

From the repository root run `python3 -B dual-phase/sync/check.py --check`. Omit `--check` only to regenerate these tables and the SVG. The run needs Python 3.10+, KiCad CLI and pcbnew 9, GCC and UBSan, Cortex-M4 GNU C, Icarus 12 and Yosys 0.52 with ABC. [Tool setup](../../firmware/kit/README.md) describes KICAD_PYTHON, IVL_PATH and the local environment. The verifier uses temporary files, compares all 65,536 whole-mA inputs with independent rational arithmetic, runs seven occupied masks and 210 individual proof losses, and compiles a temporary freestanding ARM object only.

[Sizing.csv](Sizing.csv) shows 89 flip-flops and up to 268 LUT equivalents in hypothetical valid profiles. Yosys confirms both outputs constant low in the separate [HOLD top](../../firmware/kit/phase_hold.v), default DP1, legacy FB, invalid position and sampled excluded lengths. The LPF was checked for mapping only. Vendor fit, placement, route, CDC, metastability, reset recovery, clock uncertainty, I/O timing, hardware validation and serial authorization remain outstanding.
