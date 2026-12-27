# Shared head converter selection

**Engineering HOLD · 0 units, 0 J.** Keep R2504, R91501, R91601 and R91701 absent along with all earlier inhibits. No purchase, fabrication, programming, connection or powered work. Open [SharedHead](SharedHead.kicad_pro) in KiCad 9 or inspect the [six-page schematic](../../drawings/SharedHead-Schematic.pdf). The [parts register](Parts.csv) covers all five child sheets. Each row is one design position except the two grouped capacitor banks. The Units_per_head column counts four individual cans at C91001 and two at C91003. OPEN entries count a required function, which could take multiple components. DNP positions have zero installed quantity. OPEN denotes a specification or unresolved function. Part numbers are catalog candidates or manufacturer ordering codes. Stock, pricing and suitability remain unverified.

## Four power stages

The 12 V output feeds all three lower rails directly. The switched outputs on page 1 have no additional conversion. The [load study](../../../verification/shared/README.md) keeps fixed nominal currents when comparing trims. Earlier 3.33 and 10.63 V trials are sensitivity points. Use the following divider settings for this design.

| Sheet | Source | Divider upper / lower | Setpoint | Three-station current | Rating or trial target |
|---|---|---|---:|---:|---:|
| [CarrierFeed](CarrierFeed.kicad_sch) | U91001 maps U2501, Cincon CQB100W8-36S12N | Trim open | 12 V from either input | 5.23 A transfer and 6.41 A third fan pickup at the 11.49 V screen | 8.3 A nameplate, hot rating open |
| [Rail5](Rail5.kicad_sch) | U91002, TI TPSM843A26RDGR | 9.00 kΩ / 1.00 kΩ | 5 V | 2.540 A | 8 A |
| [Rail3V3](Rail3V3.kicad_sch) | U91003, TI TPSM843A26RDGR | 5.69 kΩ / 1.00 kΩ | 3.345 V | 4.203 A at nominal 3.3 V | 10 A |
| [Rail10V5](Rail10V5.kicad_sch) | U91004, TI TPS552892RYQR | 9.42 kΩ / 1.20 kΩ | 10.62 V | 0.300 A at nominal 10.5 V | 2 A |

## Input transfer

**Converter.** The [carrier](../../Carrier/Carrier.kicad_pro) mounts the standard eight-pin Cincon with negative remote control, 9–75 V input and 12 V at up to 8.3 A. This replaces the 36 V minimum module. The circuit has one converter for SYS12 and three smaller stages fed from SYS12. U91001 and carrier U2501 identify the same unit. Pins 1 and 3 connect only to VIN_PRI and PRI_RET. Keep pin 3 separate from the 4/5 output return, sensors, mounting metal and all control returns. Bond 7 to 8 locally. Leave 6 open. R2504 is absent between pin 2 and the primary-referenced enable sink at J9005. The default state is off. Require ≤1.2 V at 1 mA when enabled and qualify leakage in shutdown.

**Cold protection.** [ColdSwitch](ColdSwitch.kicad_sch) accepts J9671 only from the first module. A keyed press supplies both floating pins of J91005 from K9671 through the protected [station circuit](../SharedStation/StartTap.kicad_sch). A local 30 s timeout and independent profile lockout must work before the head runs. X9671 handles polarity and pack admission. The LM5069MM-1/NOPB hot-swap controller at U91101 has a 9–80 V operating range and a latched current fault. Reverse input, positive overvoltage transients, sense lead protection and mechanical release all require separate checks.

* R91101 is 5.6 mΩ ±1% total. Dividing 48.5–61.5 mV by the opposite shunt corners gives 8.575–11.093 A at the DC limit. The circuit breaker can trip as high as 23.45 A and the data sheet gives typical delays. F9671 at 12 A is a design position with fault rating, time-current curve and coordination open. The raw shunt R9670 sees the larger, combined pack current. Its limit must reflect the pack profile and path capability.
* [Cold limits](../ColdLimits.csv) use TI SNVS452G Table 7.5 and the separate UV and OV divider method. R91103/R91104 use 27.4 kΩ/10 kΩ, R91107/R91108 use 124 kΩ/10 kΩ. The ±0.1% total trial includes a ±1 µA input bias sensitivity. Thresholds are 2.45–2.55 V UV and 2.4–2.6 V OV. The 10.401 V maximum rising UV and 31.977 V minimum rising OV are input screens at the controller. They leave X9671 responsible for the pack limits.
* R91102 at 27.4 kΩ gives a nominal power limit near 44 W at 31.5 V using TI equation 9. With C91101 at 10 nF ±10%, the 3–8 µA insertion source and 3.76–4.16 V thresholds give 4.23–15.25 ms before timer discharge and gate charge. The 51–120 µA fault source gives 0.282–0.897 ms to the timer threshold, excluding turn-off. Validate Q91109 linear operation and latch recovery at temperature.
* X91100 interrogates the passive isolated RUN_OPEN witness with no dependence on the clock or bus. Confirm HOT_PG and closure of both cold pairs. Start the ≥100 ms charge dwell only after actual admission. Limit primary off-state current to the trial 17 mA including 12 mA maximum for U91001, the R91002 bleed, X91012 and leakage. Measure <300 mV across R91106, prove Q91106 fully on and only then allow COLD_READY. HOT_PG alone cannot authorize the bypass.

**Break before make.** X91012 stays on the charged primary. It must hold the enable sink through the bounded change of source. U91011 on the opposite side receives power from RUN12 after cold pickup. The [startup sequence](../README.md#cold-start-and-common-faults) permits clocks and the first boost before any transfer request. The initial controller start does not require BUS48, RUN_VALID, M1_CLEAR or XFER_OK.

1. Admit the guarded bus after 48.3 ±0.1 V holds for at least 100 ms. P1 reaches F2101 and R2101, then F2501, K2501 and R2501. Prove K2501 before starting the break. The electronic run pairs must remain open until both cold poles have independently opened.
2. Assert LOCK_COLD. X91100 must remove the bypass and both cold switches, actively discharge their gates, verify physical isolation and latch against return. X91012 times the gap. Require COLD_OPEN before either run pair closes. Do not rely on a gate command or a measured zero current alone. The gap budget is 50 µs plus a modeled 5 µs current rise. All guards require isolated signaling and floating gate references. No direct connection through the monitor pins is allowed.
3. Admit a 9–11 A controlled bus pulse through Q91201/Q91202, the return pair and R91206. The 3.3 Ω ±5% resistor bypasses only when the difference between U91011 pins 5–6 and 12–13 reaches 10–12 V. Use the complete bus-to-primary voltage differential. The current limit must remain in series when Q91206 turns on. Reject a stuck bypass or failure to converge. Require a loaded residual ≤300 mV within 20 ms. Include current feedback and a separate fault timeout suitable for switch and resistor SOA.
4. Assert RUN_VALID only with both poles and the bypass established. Release the mechanical starter and prove both poles open before enabling AC. Keep the master clock powered through every state. A failed handoff latches off without returning to the cold feed.

**Proof after release.** X91100 draws power from START_P and START_N. Require a live, challenged COLD_OPEN signal while closing and proving the run path. Releasing K9671 removes that supply. Require a fresh, independently powered X9672 report for both open poles, zero current and discharge via the station and U93002 before accepting M1_CLEAR. Neither static state of the unpowered COLD_OPEN pin is evidence. Maintain LOCK_COLD from the run side through release and any new press until a full safe reset. Test blocked re-entry, lost reports and both stuck levels. The hardware interlock and timing remain open.

**Stored energy and test boundary.** C91001A–D are four 180 µF, 80 V Panasonic EEU-FS1K181 parts. Their 720 µF nominal exceeds Cincon's 470 µF input recommendation. The ±20% capacitance interval is 576–864 µF, with an additional 884 µF trial including 20 µF of module and parasitic capacitance. Verify the low end against the source gap and the high end against bus sag during recharge. Check wiring resonance, internal input capacitance, inrush and filter stability. C91003A–B are two 1200 µF, 25 V EEU-FS1E122 parts. Their 2880 µF upper tolerance leaves 5420 µF for all other directly connected loads before the 8300 µF limit. Isolate and sequence additional stores. Catalog impedance at 100 kHz is 54 mΩ per input can and 20 mΩ per output can. Confirm the modeled ≤20 mΩ bank ESR under the actual waveform over temperature and life. The bleeds are slow. Verify discharge before service.

The [dynamic study](../../../verification/start/README.md) includes handoff, the 12 V interruption screen and the load sequence. Simultaneous pickup exceeds the nameplate in the low-output trial. The model assumes fault-free voltage regulation through transfer. The [selector state table](../Selector.csv) also shows when the switches would join sources. X91012, X91013, X91100, U91011 and U91000 specify functions. Driver, isolation, active limit, lockout and state feedback implementation remain open. None of these checks qualifies the FETs, pulse resistors, current responses or hardware timing.

## Lower rails

**Bucks.** The same 4–18 V module serves each output with an integrated 600 nH inductor. Use 11.8 kΩ to select 1 MHz and 18.2 kΩ for 8 ms soft start, 4 pF ramp and high limit. This internal limit is above the protected branch rating. The 68.1 kΩ upper enable positions remain DNP. Each 10 kΩ pull-down defaults off. BP5 is internally bypassed. Leave BOOT and SW open. Use local differential sense with GOSNS at the output bank and one AGND to PGND join. Place 100 nF at each VIN and 1 µF at both edges with the 22 and 10 µF capacitors. The 66.5 µF nameplate input bank requires bias and ripple verification.

The eight 47 µF output capacitors per buck target at least 170 µF effective. The TI initial transient estimate at 100 kHz crossover gives 159 µF for a 2 A step and 20 mV excursion. This already uses most of the 3.345 V residual budget. Require measured gain, phase, startup and load-step tests with actual contact, harness, input and downstream capacitance. Ramp the taps and test upstream foldback and prebias separately. Verify thermal performance at the hot targets before assigning current ratings.

**Driver bias.** The 10.8 V input trial leaves only 180 mV over the 10.62 V setpoint. The four-switch stage supports operation on both sides of that setpoint. MODE uses local VCC for forced PWM. EXTVCC floats for internal bias. Use 49.9 kΩ for 400 kHz, separate 100 nF bootstrap capacitors and an XAL7070-472ME between SW1 and SW2. Verify effective L above 1.2 / fSW in SI units, or 3 µH at nominal frequency, over current and temperature. Require at least 20 µF effective at VIN, 40 µF at VOUT and more than 4.7 µF at VCC. Tying ISP and ISN to VOUT disables the optional output current loop. No cable compensation is used.

For the initial compensation screen use 2 A, 40 µF effective, 5.5 mΩ ESR, 5% boost duty sensitivity and the TI equivalent 55 mΩ sense resistance. Equations 24–26 with 190 µA/V transconductance give about 14.8 kHz crossover for 10 kΩ, 10.62 nF series capacitance and 22 pF across the network. C91702 starts at 10 nF. Check both modes, the transition and actual phase and gain margins. The nominal 3.6 ms start and the buck starts can overlap. Require passive gate inhibition through partial supply and decay.

**Protected outputs.** U91590, U91690 and U91790 specify nonconverting feed protection. Independent voltage sensing, DC-rated fusing, current limiting, reverse blocking, latched shutdown and actual output proof remain open design work. Qualify the high input levels of PG, including the 5.45 V VCC maximum. PG cannot detect every excessive voltage. Neither a recovering converter nor a powered logic branch may restore a permit. Power and sense routing, branch fault clearing, common-return continuity and dead-state proof remain unresolved.

## Pickup and fault limits

[Windows.csv](Windows.csv) uses the full electrical table limits, 495–505 mV for the bucks and 1.188–1.212 V for the buck-boost. The buck headline says ±0.5%, but those limits give ±1%. Use VOUT = VREF × (1 + Rtop / Rbottom) and opposite resistor extremes, then add or subtract the maximum top-arm resistance times a current allowance. The buck trial uses 100 nA per FB input because the 1 nA typical value is a disabled, non-switching test. Prove actual active bias. The buck-boost trial allows 100 nA leakage plus 300 nA CDC sensitivity. Require validation over actual line and load conditions.

Use 0.05% **total** error on each precision feedback resistor. PLT0603 Z/L parts are candidate 0.01%, 5 ppm/K grades with configurable values. At 60 K deviation, initial tolerance and temperature alone consume 0.04%. Only 0.01% remains for aging, mounting and all other errors. PLT lists 0.04% change after 10,000 hours at 70 °C. Qualification, tighter matched ratios or a defined life limit are necessary. The aged case tests 0.10% total on the feedback and outer monitor arms.

For the Control derivative, replace the 249 kΩ / 442 Ω / 9.53 kΩ U8200 ladder with the following E96 network.

| Ref | Candidate and nominal value | Design error incl. drift |
|---|---|---:|
| R8203 | PLT0603Z1622LST1 · 16.2 kΩ | ±0.05% |
| R8204 | TNPW060333R2BEEA · 33.2 Ω, 0.1%, 25 ppm/K | ±0.40% |
| R8205 | PLT0603Z6190LST1 · 619 Ω | ±0.05% |

Use the TPS3700 specified positive threshold range 396–404 mV and the 387 mV minimum negative threshold, which includes hysteresis. Bound both input currents by 25 nA. The minimum UV falling trip is 9.987566 V and maximum OV rising trip is 11.010339 V. Those leave only 12.57 and 14.66 mV before the 9.975–11.025 V driver envelope. Allow no overshoot or delay credit. Test passive gate disable, actual trip latency and slew rate. Clear any OV latch only after full discharge and manual re-arm. A recovered in-range voltage alone may not clear the comparator hysteresis.

The worst rising pickup interval is 10.451602–10.769786 V. The old ladder fails the same source corners. The following selected cases sweep every [three-station segment](../../../verification/shared/Segments.csv) at 1 mΩ per pole. Add the specified **trial** series resistances after converter feedback for the low-side estimate, with zero extra drop for the high-side estimate. Multiply the head resistance by full source current and local resistance by one third of trunk current. These are demanding design targets including contacts outside the modeled segments, switches, fuses and traces. No installed path has been demonstrated.

| Rail | Head / local additional resistance | Remaining UV / OV margin |
|---|---:|---:|
| SYS5 | 1 / 3 mΩ | 44.01 / 64.49 mV |
| SYS3V3 | 1 / 3 mΩ | 25.62 / 31.65 mV |
| SYS10V5 | 4 / 12 mΩ | 17.51 / 14.26 mV |

Doubling just those additional resistances leaves 11.80 mV UV margin at SYS3V3 and 6.08 mV at SYS10V5. The separate 2 mΩ per pole test fails both rails. The aged divider case fails SYS10V5. Remaining margins must cover all ripple, transient, feedback, sense and other unmodeled errors. Recheck all actual loads, head-only consumers, startup, missing returns and branch short circuits before any hardware decision.

### Supervisor reference impact

The proposed direct 3.345 V feed replaces U2110. Existing R2153–55 and R2160–61 would set the bus threshold to VREF × 20.06 × 100 / 129.4. It rises from 51.158 V to 51.855 V nominal. With U2120 gain 50, a 0.2 mΩ shunt and half-rail bias, the sum comparator reaches VREF × (100 / 148.7 − 0.5) / 0.01 amperes. This moves from 56.92 to 57.70 A. The inherited thresholds have no operating approval.

The [generated Supervisor](../Assembly/) therefore changes R2160 to 33.2 kΩ and R2162 to 50.5 kΩ, both 0.1%. R2161 and R2163 remain 100 kΩ. R2153–55 retain 95.3 kΩ, 95.3 kΩ and 10.0 kΩ at a tighter 0.01%, 5 ppm/K grade. U2104 now compares V_CMP against V_CEIL and I_SRC against I_CEIL at nominal **50.376 V and 55.009 A**. The old 3.3 V nominal values were 51.158 V and 56.923 A.

[Corner results](../Assembly/Limits.csv) apply independent worst signs to the sense and threshold divider tolerances including a 100 K drift sensitivity. With the selected 3.308166–3.381894 V supply range, crossings span 49.677–51.078 V and 53.886–56.143 A. **Low supply can trip before 50 V.** Neither the 46–50 V transient envelope nor a larger roster is established. At the aged high-source corner only 36 mV remains below the old nominal voltage trip. Confirm exact part availability, leakage, reference drop, ratio aging, shunt and amplifier errors, comparator offset, ripple and trip timing. Verify admission and nuisance trips before any release.

U2103.13 and U2120–U2122 pin 7 follow BUS_3V3. Recalibrate all ADC slopes against actual VREF and measured offsets. A fixed 3.30 V constant reads about 1.35% low at 3.345 V. No software correction substitutes for independent interruption. **HOLD.**

## Replay

From the repository root run `python3 -B electronics/distribution/SharedHead/windows.py --check`. Use `--write` only to regenerate the register after reviewing changes. See [manufacturer sources](Sources.csv). The native design uses electrical pin types, explicit unused pins and physical DNP markings. A clean KiCad ERC report does not validate converter stability, protection or thermal design.
