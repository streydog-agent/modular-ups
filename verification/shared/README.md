# Shared auxiliary supply sizing

**Study scope.** Apply the [current evidence rule](../../docs/requirements.md#evidence-for-decisions). Historical thresholds, recommendations and pass/fail columns below reproduce the stated trials only. Re-establish limits for the actual parts and operating conditions before making a design decision.

**Engineering HOLD · 0 units · 0 J.** Three installed stations, one head and one tail. This is a four-source design study. The existing board and interface registers describe the previous hardware. The proposed six power ways require **a new, incompatible key**. P4 changes from a return to positive 5 V. Keep every old inhibit open. No adaptation, wiring or operation is authorized.

**Which settings apply.** The [head schematics](../../electronics/distribution/SharedHead/README.md) use **3.345 V and 10.62 V** for the nominal 3.3 V and 10.5 V rails. The [selected window calculation](../../electronics/distribution/SharedHead/Windows.csv) uses the revised R8203–R8205 ladder. The 3.33 V and 10.63 V cases below are preliminary trim trials. They retain the earlier voltage monitors. For local copper drop and the effect on Supervisor trip points, see the [board variant](../../electronics/distribution/Assembly/README.md) and [thresholds](../../electronics/distribution/Assembly/Limits.csv).

## Source and load accounting

[Migration](Migration.csv) traces each replaced supply by reference against [I1](../../electronics/interfaces/Parts.csv), [Control](../../electronics/Parts.csv) and [Supervisor](../../electronics/Supervisor/Parts.csv). Compact quantities include 23 SCWN/UWS modules, the carrier, 13 TPS54302 bucks, three fan stages, six AP63200 bucks, three LM2733 boosts, five linear regulators, seven isolated measurement supplies and three power-transferring tee drivers. Of **64 identified devices**, only the position U2501 remains and now carries a Cincon CQB100W8-36S12N. Three new head stages make four. The separate unresolved U90071 supply function also moves to the common 12 V feed. Its part count is unknown.

This scope excludes the main 48 V power stages, appliance internals, precision references, current sources, internal gate charge pumps, bootstrap circuits and external service equipment. Count neither the carrier twice nor clock, sensor and gate loads again at their upstream converters. Isolation changes require replacement circuits, including the AC sensing boundary, jaw sensing and floating gate drive. Never connect AC_RET, ISO_SRC, TAPSS or jaw returns to P2. Rework the panel sequencer U90028 and direct 3.3 V meter interface, including references, thresholds and startup.

[Demand](Demand.csv) gives trial watts per head (H) or per station (S). Each group preserves the nominal load allowance in [Loads](../thermal/Loads.csv) to 1 mW except the obsolete TEE12 budget. Its replacement uses the prior 0.2496 W driver input allowance. Exclude superseded preloads and conversion losses. Retain 5 W total for Control including the LM5170 gate drive, 2.16 W for safety and measurement, and 1.25 W for the head-fed clock and isolated sidecar. Keep the fan in the electrical budget even though the housing owns B1401. Remove its old battery-side conversion burden. Do not deduct other battery-side loads such as the separate 75 mA trial. Changes to the post, thermal and AC budgets still need reconciliation.

The splits between voltages are assumptions. Add 5 mA per fan branch, 200 mA per station for additional contact loads, 200 mA at the head for K90002/K90004 combined, another 200 mA for other head actuators and 50 mA for head overhead, all at 12 V. These reserves require measurements. No actuator load is assigned to the removed return contact. U404 commands K401/K402. K501 requires its own drive proof. Neither the cooling branch nor any release coil may draw from retained monitoring stores.

| Source | New way | Direct load W | Source A at nominal V | First segment A | Trial hot capacity A |
|---|---|---:|---:|---:|---:|
| SYS12 | P3 | 33.809 | 5.913 including all child inputs | 2.177 | 8.3 nameplate |
| SYS5 | P4 | 12.700 | 2.540 | 1.560 | 8 |
| SYS3V3 | P5 | 13.870 | 4.203 | 3.773 | 10 |
| SYS10V5 | P6 | 3.150 | 0.300 | 0.300 | 2 |

[Feeders](Feeders.csv) totals 63.529 W direct. Each lower rail draws independently from SYS12 at 80% assumed efficiency. SYS12 supplies 70.959 W before omitted losses. The pickup sensitivity triples each motor and doubles the 200 mA coil allowance, reaching 94.719 W. The resulting 1.095 A cooling demand exceeds the inherited 0.95 A minimum current limit. The other cases concentrate each split budget entirely on one of its assigned rails to test sizing uncertainty. These mutually exclusive extremes cannot be summed. Retain separate protected taps, a full installed load reservation with a vacant pack, and actual hardware authorization for each load. No vacant-position load credit.

[Transfer](Transfer.csv) is a static sensitivity using delivered power and a 0.20 V path loss allowance. At 11.5 V, 6.17 A run and 8.24 A simultaneous pickup exclude the extra 2 W allowance. Simultaneous pickup already exceeds the 8.3 A nameplate at 10.8 V. The 10.8 V point is below the 10.893 V rising threshold. The former output OR is retired. See the [timed study](../start/README.md) for total staged limits, input selection, bus support, dropout sensitivity and invalid cases. Derate at the actual converter case and input conditions.

[Carrier](Carrier.csv) screens both [3 mm B.Cu loops](../../electronics/Carrier/Routes.csv) at 70 µm with 17.2 nΩ·m copper at 20 °C and 0.393%/K rise. Exclude sense and enable stubs. At 85 °C each loop adds 4.27 mΩ. The 11 A primary case drops 47 mV and dissipates 0.52 W. The 8.3 A secondary case drops 35 mV and dissipates 0.29 W. These exclude harnesses, pads, joints and switches. The [Control route study](../../electronics/distribution/Assembly/Copper.csv) includes only the two revised positive runs. Existing test points and 0.2 mm signal traces provide no feeder rating.

## Common return and voltage windows

[Segments](Segments.csv) uses fixed nominal currents on three equal segments at 0.2 and 1 mΩ per pole, including the intended copper and contacts. Each segment carries the sum of all downstream taps. Positive P1 exports to the head. Positive P2 returns to the head and equals the P3 through P6 current sum minus P1. Each load voltage subtracts its cumulative positive-wire drop and signed P2 offset. Power loss sums I²R across all six ways. The −1 A per station reverse case tests sign only. No reverse dispatch is allowed.

At zero export P2 carries 7.810 A towards the head. At 5 A per station it carries 7.190 A away. **At 2.603 A export per station the net P2 current can vanish.** The open-P2 column reports the pre-break imbalance only. A broken return leaves downstream potentials indeterminate, even at cancellation. Require independent continuity proof and passive shutdown on loss, latched stop and no alternate path via clock, CAN, shields, sensors or service equipment. Test each segment, failed switches, faults and asymmetric loading. No single current threshold can prove continuity.

### Preliminary sensitivity with the earlier monitors

[Thresholds](Thresholds.csv) screens cold rising thresholds. It uses the original [Control](../../electronics/Parts.csv) R760–767 and R8203–8205 at 0.1%, 396–404 mV reference and 25/15 nA trial input errors, conservatively allowing 25 nA at both U8200 ladder taps. Compare the tighter of U704 and both OVP windows for 5 V, and the inherited [cooling and retained windows](../domains/Windows.csv) for 12 V. SYS12 uses an 11.58–12.42 V source trial with 0.5 V maximum OR drop. The other rails use a trial ±0.5% at the distribution origin. For the proposed parts, the [updated analysis](../../electronics/distribution/SharedHead/README.md#pickup-and-fault-limits) uses ±1% reference limits and adds divider, leakage and path errors.

[Margins](Margins.csv) reports the smallest remaining error budget across taps and cases. Negative means outside the trial window. Setpoint sensitivities keep nominal branch currents fixed. At 1 mΩ per pole and ±0.5% regulation, 3.30 V leaves 14.78 mV of undervoltage margin, while 10.50 V misses startup by as much as 103.18 mV. Trim trials on the same two rails give the following remaining allowances.

| Setpoint | UV / OV reserve mV | With 20 mV additional error | With 2 mΩ per pole and 20 mV error |
|---|---:|---:|---:|
| 3.33 V | 44.63 / 66.90 | 24.63 / 46.90 | −12.78 / 30.39 |
| 10.63 V | 26.17 / 28.70 | 6.17 / 8.70 | −20.01 / −7.33 |

The 10.63 V trial also fails at ±1% source regulation. Bound the entire remaining switch, fuse, local wiring, ripple, transient and drift error at every load. Check the lowest far-end voltage at startup and maximum rise during export. Require actual local windows, passive gate-off and latching on common supply failure. Separate protected branches on one regulator cannot establish independent OVP A/B supplies. One failed-high SYS5 can impair both channels, and lost SYS3V3 can disable both monitors. Challenge these faults without MCU or software credit.

Run `python3 -B verification/shared/check.py --check` from the repository root. Use `--write` to deliberately regenerate the eight tables after reviewing input changes.
