# Shared head converter selection

**Engineering HOLD · 0 units, 0 J.** Keep R91199, R91299, R2504, R91501, R91601 and R91701 absent along with all earlier inhibits. No purchase, fabrication, programming, connection or powered work. Open [SharedHead](SharedHead.kicad_pro) in KiCad 9 or inspect the [eight-page schematic](../../drawings/archive/SharedHead-Schematic.pdf). The [parts register](Parts.csv) covers all seven child sheets. Each row is one design position except the two grouped capacitor banks. The Units_per_head column counts four individual cans at C91001 and two at C91003. OPEN entries count a required function, which could take multiple components. DNP positions have zero installed quantity. OPEN denotes a specification or unresolved function. Part numbers are catalog candidates or manufacturer ordering codes. Stock, pricing and suitability remain unverified.

## Controller inputs and meter

[HeadIO](HeadIO.kicad_sch) expands U93002 and the load meter. The six X symbols in [HeadPins](HeadPins.csv) represent existing pads, with one occurrence per head and no extra installed device. [Wiring and validation](../../head/README.md) specify the next Supervisor revision, retained independent comparator and host challenge. The existing routed board lacks these connections.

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

![Two-pole force paths and controller references](../../../verification/transfer/Overview.svg)

**Cold protection.** [ColdSwitch](ColdSwitch.kicad_sch) accepts a first-position H key, 24–29.2 V under the specified post and load conditions. The S4 joint is the moving J91005 and stationary J9671 themselves. U91101 is a latched LM5069-1, R91101 a 5.6 mΩ Kelvin pickup, Q91109 a linear-service D²PAK. [Cold limits](../ColdLimits.csv) use 27.4 kΩ / 10 kΩ UV and 124 kΩ / 10 kΩ OV with ±0.3% installed and ±1 µA input bias. The 10.431 V latest UV and 31.858 V earliest OV at the controller leave pack limits to [S4](../../../verification/tap/README.md). C91101 is 22 nF. Allow 9.306–33.558 ms insertion plus actual gate rise and 0.620–1.974 ms from overload to timer threshold plus actual decay. The DC limit is 8.575–11.093 A. The circuit breaker threshold alone can reach 23.45 A. Verify F9671, upstream interruption, SOA, reverse drive and end-to-end current limits.

U91102 supplies only local linear protection bias. Before RUN12 exists, U91370 checks K2501 21–22 and T91390/1 reflected current. U91300/20/40 return both per-pole anodes and the bypass state. Cold dwell starts at conduction. Require an initial drop, convergence, gate return and ≤19 mA total primary shutdown load. Only U91371 and U91372 can then request remote enable and bootstrap the guarded launch. Neither optical sink bridges the two input sources.

**Handoff.** [CarrierFeed](CarrierFeed.kicad_sch) uses separate U91480 supervision and asynchronous cut gates. Pre-arm K2501 and U91011 behind the measured open run pairs only after the clock and sustained 48.2–48.4 V pilot window. Hold U91230 across the commanded break. LOCK_COLD clears cold conduction. COLD_OPEN and N_PROOF must both be live, after previously being observed low. A stopped, unpowered or stuck-low monitor cannot acquire the run path. Protect both polarities against false-high indications.

1. Separate both cold poles. The primary bank sustains conversion through the conditional ≤50 µs gap. The actual 47.6 µs allocation includes unverified loaded delays.
2. Recharge through R91206, 3.3 Ω ±5% installed. LTC4286 U91011 and Q91209 stay in series during bypass. The 9–11 A trial needs measured acquisition and a bounded peak. U91241 and U91240 observe the full primary differential against the head. U91480 requires a matched calibration, low residual and loaded current.
3. Require ≤300 mV **true** loaded differential within 20 ms. U91468 latches R_VALID_INT only after hardware proof. U91469 sends H_HEAD_TRAIN only then. U93002 must still watch the keyed S4 reports through J97350, enforce live timing and verify fresh M1_CLEAR after physical release. Keep LOCK_COLD and the same clock alive. A second press cannot request cold re-entry.

**Stored energy.** C91001 A–D are four 180 µF, 80 V EEU-FS1K181 and C91003 A/B are two 1200 µF, 25 V EEU-FS1E122. The former are 720 µF nominal, 576–864 µF new. Verify ≥470 µF externally and ≤1,000 µF total including C91002, module and parasitics through life. At the output allow 1,440–3,600 µF before all extra loads. Qualify all effective capacitance, ESR, inrush, ripple and reverse isolation. R91002 is now 7.5 kΩ. R91003 remains 3.3 kΩ. Read each stranded pair independently before service.

See the [exact pin order](TransferPins.csv), [T4 calculations and open gates](../../../verification/transfer/README.md), [source receipt](../../../verification/transfer/Data.csv) and [storage audit](../../../verification/storage/README.md). The assembly is deliberately inhibited. U91000, lower-rail launch, host sequencing, protection against residual charge, thermal limits, bus control, interruption and physical validation remain separate gates.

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

IO1 moves U2103.13 and U98611.7 to the 3.000 V REF3 on the replacement harness. U98611 replaces U2121. Keep U2120.7 and U2122.7 at BUS_3V3 for the independent comparators. Recalibrate all ADC slopes against actual VREF and measured offsets. A fixed 3.30 V constant overreads the nominal 3.000 V reference by 10%. No software correction substitutes for independent interruption. **HOLD.**

### HeadOV and controller handoff

The [OV1 veto](HeadOV.kicad_sch) adds two bank-voltage channels, independent trip history, timed DC pickup and a floating shunt clamp. [Physical assignments](OverPins.csv) and [replacement harness](../Assembly/Handoff.csv) distinguish H1 raw ARM from SAFE_ARM. Keep every prior inhibit DNP. Each ACT12 branch uses the unheld SYS12 source. The two brake stores may never hold an actuator. The 48.769 V nominal test and the 73.609 mV signed precharge window both require calibrated hardware and actual independent shutdown. Neither gives AC permission. See [source](../../head/over.py) and [tests](../../head/veto.py).

## Replay

From the repository root run `python3 -B electronics/distribution/SharedHead/windows.py --check`. Use `--write` only to regenerate the register after reviewing changes. See [manufacturer sources](Sources.csv). The native design uses electrical pin types, explicit unused pins and physical DNP markings. A clean KiCad ERC report does not validate converter stability, protection or thermal design.
