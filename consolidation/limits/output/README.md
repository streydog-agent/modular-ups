# Control B output path and pickup audit

Control C retains the branch route and current sensors. It replaces the voltage summation and the fixed thresholds. See the [new schematic](../Control.pdf) and [selection study](../README.md).

**HOLD. No continuous wattage or surge rating is established.** Treat 240 W as a goal. Even a perfectly flat 240 W at 46 V would need 5.217 A at OUT_K. The installed guard ratios predict a power trip below that goal, and the earliest RMS pickup can be lower still. A larger connector would leave both constraints unchanged.

## Where the current flows

[Path.csv](Path.csv) checks pin identity against [current KiCad nets](../../review/Nets.csv) and distinguishes them from the [unrouted functional design](../../../l32/electrical/intended_nets.csv). The two PCBs end before the external output shunt and disconnect.

| Location | Path and remaining work |
|---|---|
| Power | SW1 → Q503 source to drain → LEG_H → D503 → HV_LOCAL → D504 → OUT_AN → J553. Both diode anodes are tied on each package. The tabs are live cathodes on **different nets**. Isolate them from one another and the roof. |
| Reservoir | C502/C503, C504–C509 and VIN bypass C524 span HV_LOCAL and PGND before D504. J554 returns to PGND. A short here can discharge local storage without passing through R502 or F501. |
| External branch | J553 → R502.1, R502.3 = OUT_K → K501 → F501 → BUS_TAP via J104.1 → F1101 → TEE_P. J554 → J104.2 → W1107 → TEE_N. [Formed links](../../mechanical/Links.csv) stop at Y = 100 mm. The [reserved bodies](../../mechanical/Inventory.csv) do not complete this circuit. WSK2512 and the J104 header need supported terminations within the two-board allocation. |
| Control | TP1203 and TP1202 require independent Kelvin wires to R502.2 and .4. TP1201 separately measures R502.3. The routed board senses branch current. It carries no branch force current. No external shunt wiring is proved here. |
| Through bus | W1101/W1103 join J1051.P1 and J1052.P1 at TEE_P. W1102/W1104 join P2 at TEE_N. The paired 25 mm² trunk is an allocation outside the PCB. The previous [64 A, 2,944 W and 200 mV rise checks](../../../l32/checks/) are aggregate planning constraints. Qualify the actual contacts, hot resistance, fault withstand and bus voltage at each station. |

## What actually trips

[Pickups.csv](Pickups.csv) recomputes 512 signed corners per voltage using the routed resistor ratios and the [M12 error assumptions](../../../l32/protection/README.md). These are design estimates contingent on a fitted and calibrated 2 mΩ R502. They are **not measured limits**.

| Guard | Nominal | Earliest to latest magnitude |
|---|---:|---:|
| U530 positive peak | 7.083 A | 6.867–7.309 A |
| U539 reverse, negative polarity | 0.750 A | 0.681–0.823 A |
| U535/U536 true RMS, previous assumptions | 5.263 A | 4.649–5.966 A |
| RMS with separate front-end offset and divider allowances | 5.263 A | **4.631–5.986 A** |
| U531 filtered power estimate, OUT_K 46–50.5 V | 228.66–229.96 W | **220.33–238.46 W** |

U505 ideally outputs 0.25 V + 0.2 V/A. R544 and R545 divide its current component by four. The historical RMS estimate used ±5.5% RMS scale and ±5 mV output offset. The second estimate explicitly reserves the ±3.5 mV front-end offset before division and ±0.05% divider ratio in case those terms were not covered. The ±2.25% gain, ±0.1% reference, ±0.05% ratios and ±7 mV comparator assumptions still require proof. C539 with U535 gives a 10–16 ms RC scale. Qualify settling, bandwidth, crest factor and harmonics. Trim C530 from installed shunt and harness inductance. Recheck leakage, 0.25 V reference performance and operation across temperature.

U531 filters a weighted sum of current and voltage with a 0.980 ms time constant. Its pickup is a quadratic approximation to a power limit. The sweep includes the interior maximum at each corner. A 1.25 W covariance allocation brings the latest estimate to 239.714 W before transient or delay errors. The [fault path](../../phase/) runs through U537 directly and via U534 storage, U634, U1805 and U507 to U612 standby clear. The run latch clears through U617. The unfitted JP602 isolates EN_PWM. BRANCH_TRIP does not drive the independent input FAST_TRIP transistor directly. Even an enabled circuit cannot stop capacitor discharge by suppressing PWM.

## Enforcing a lower command

Use early pickup to avoid nuisance trips and late pickup plus measured latency for containment. With the extra RMS allowances, an illustrative 0.20 A operating reserve and 1.0 A AC RMS ripple, the 46 V limit on the product of means is **198.55 W**. At 1.5 A AC RMS it falls to **191.77 W**. These are conditional examples. Neither is a release recommendation.

* [Envelope.csv](Envelope.csv) computes the lesser of voltage times `sqrt((early_RMS − reserve)² − AC_RMS²)` and local early U531 pickup less 1.25 W. Separately bound crest, reverse current, ripple covariance, thermal stress and energy transients. The use of RMS as a physical limit requires validated sensor bandwidth and compensation.
* [Command.csv](Command.csv) reads the current [command sweep](../../aux/Command.csv). Before any efficiency credit, the original 214.515 W unfolded input example could imply 4.663 A DC at 46 V, above early RMS pickup even without ripple. The 201.585 W folded example permits only 1.496 A AC RMS with zero reserve. Re-run after changes to the clamp. Reduce physical command gain and apply a lower voltage-dependent duty ceiling using bounded loaded source voltage, auxiliary draw, gain, ripple and tracking error. Enforce RMS and peak independently. If any required bound is missing, inhibit.
* [AC.csv](AC.csv) rechecks historical [waveforms](../../../l32/protection/Waves.csv) and [bench estimates](../../../l32/protection/Bench.csv). At 46 V, 90 kHz, 33 mΩ per can and 70 mΩ branch, trimmed single-source sensed RMS at 208, 216 and 240 W is 4.521, 4.691 and 5.211 A. The last two exceed early pickup. At 95 mΩ per can and 100 mΩ branch, the fourteen-source free-phase study loses positive conduction in 13 of 15 envelopes. The remaining estimates reach 4.924 A sensed RMS and 6.991 A sensed peak. Excluded rows require nonlinear OR-diode analysis. Verify removal and clock faults without increasing survivor commands.

## Physical limits and failure modes

[Candidate data](../../../l32/thermal/Parts.csv), [manufacturer references](../../../l32/thermal/Sources.csv) and [protection sources](../../../l32/protection/Sources.csv) document the original selections. None establishes installed ampacity.

* **D503 and D504** use STPS30100ST, 100 V, 30 A under the specified 125 °C case and 0.5 duty condition. At 4.5 A flat export D504 forward loss screens at 2.26 W plus reverse leakage stress. Use actual rectifying pulses for D503. Measure case temperatures, reverse spikes, leakage and tab isolation.
* **C502/C503** are 470 µF ±20%, 100 V, 2.86 A RMS each at 105 °C and 100 kHz. At 52.5 V the pair can hold 1.555 J before bypass capacitance. Worst [unsorted sharing](../../power/Pairing.csv) near 60% limits total pair ripple to 4.77 A at 100 kHz or 4.48 A with the illustrative 0.94 coefficient. Neither is branch current. Test both cans and the six 2.2 µF ceramic candidates under DC bias, temperature and aging.
* **Copper and contacts.** D504.2 reaches a 2 mm rear trace and 6.4 mm pour. Five 0.4 mm drilled vias feed the 5 × 8 mm front land. J554 uses a matching five-via bank. [Losses.csv](Losses.csv) estimates 2.95 mΩ including two formed links, nominal 70 µm strips at 100 °C and ideal sharing with assumed 25 µm plating. This omits the return plane, spreading, legs, joints and external harness. At 4.5 A RMS that portion loses 60 mW. Compare 42 mW in R502 at 2.05 mΩ, 0.93 W across two assumed 23 mΩ fuses, and 0.20–2.03 W across a 10–100 mΩ relay. The 1 W at 70 °C shunt, 12 A nominal J104 pair and 15 A resistive K501 catalog values require hot installed testing.
* **Interruption.** K501 has no mirror contact and its 30 ms release excludes bounce. Require monitored isolation and a separately qualified rapid cutoff. Each PV-10A10F is a 10 A gPV candidate with 13 A minimum interruption. The 7/70 A²s pre-arcing/clearing comparison at 1,000 V cannot prove 48 V capacitive clearing. The [1.128 mF, 70 mΩ, 0.1 µH example](../../../l32/protection/Faults.csv) reaches 708 A in 5.90 µs. F501 and F1101 protect opposite feeds into a tapped fault. Assess faults upstream of each fuse, welded poles, failed diodes, both-source backfeed and stored-energy containment. U636 contact proof and U1101 tee monitoring remain external. Require isolation and decay proof before clearing a latch.

Run `python3 -B evaluate.py` here with the standard library. It refreshes only local CSVs. The numerical screens depend on the supplied component and waveform assumptions. Bench evidence must close each safety claim before power release.
