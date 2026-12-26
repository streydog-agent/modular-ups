# Shared head converter selection

**Engineering HOLD · 0 units, 0 J.** Keep R2504, R91501, R91601 and R91701 absent along with all earlier inhibits. No purchase, fabrication, programming, connection or powered work. Open [SharedHead](SharedHead.kicad_pro) in KiCad 9 or inspect the [five-page schematic](../../drawings/SharedHead-Schematic.pdf). The [parts register](Parts.csv) covers the four source sheets. Each line represents one design position. DNP positions have zero installed quantity. OPEN denotes a specification or unresolved function. Part numbers are catalog candidates or manufacturer ordering codes. Stock, pricing and suitability remain unverified.

## Four power stages

The 12 V output feeds all three lower rails directly. The switched outputs on page 1 have no additional conversion. The [load study](../../../verification/shared/README.md) keeps fixed nominal currents when comparing trims. Earlier 3.33 and 10.63 V trials are sensitivity points. Use the following divider settings for this design.

| Sheet | Source | Divider upper / lower | Setpoint | Three-station current | Hot target |
|---|---|---|---:|---:|---:|
| [CarrierFeed](CarrierFeed.kicad_sch) | U91001 maps U2501, TDK-Lambda iQE48017A120V-001-R | Trim open | 12 V before transfer | 6.17 A run, 8.24 A pickup at 11.5 V after transfer | 12 A |
| [Rail5](Rail5.kicad_sch) | U91002, TI TPSM843A26RDGR | 9.00 kΩ / 1.00 kΩ | 5 V | 2.540 A | 8 A |
| [Rail3V3](Rail3V3.kicad_sch) | U91003, TI TPSM843A26RDGR | 5.69 kΩ / 1.00 kΩ | 3.345 V | 4.203 A at nominal 3.3 V | 10 A |
| [Rail10V5](Rail10V5.kicad_sch) | U91004, TI TPS552892RYQR | 9.42 kΩ / 1.20 kΩ | 10.62 V | 0.300 A at nominal 10.5 V | 2 A |

**Carrier.** P1 reaches F2101 and R2101 before BUS48_HEAD. F2501, K2501 and R2501 precede RUN_IN. Keep independent protected Kelvin pickoffs on both shunts. U91011 must establish feed authority with the guarded bus available before requiring RUN12 proof. A separately authorized isolated cold source at J91005 must sustain startup until transfer and cold disconnection are verified. No battery starter is selected. Connect sense pins 5 and 7 locally to terminals 4 and 8 respectively. Pin 6 stays open. Pin 2 remains inhibited. Pin 3 and the output return share the head star, so the module barrier provides no system isolation. Requalify both power paths, turn-on surge and the 3 mF direct load limit. The 17 A nominal rating does not qualify the old board.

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
