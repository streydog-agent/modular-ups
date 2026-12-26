# Control C and APL90 output path

**HOLD.** A 240 W delivery goal at 46 V needs 5.217 A DC. The [KiCad protection sheet](../Control.pdf) reserves threshold sites until measured hot path and worst-case delay data exist. This report describes requirements and conditional stresses only.

## Where the current flows

[Path.csv](Path.csv) checks pin identity against [current KiCad nets](../../review/Nets.csv) and distinguishes them from the [unrouted functional design](../../../l32/electrical/intended_nets.csv). The two PCBs end before the external output shunt and disconnect.

| Location | Path and remaining work |
|---|---|
| Power | SW1 → Q503 source to drain → LEG_H → D503 → HV_LOCAL → D504 → OUT_AN → J553. Both diode anodes are tied on each package. The tabs are live cathodes on **different nets**. Isolate them from one another and the roof. |
| Reservoir | C502, C504–C509 and VIN bypass C524 span HV_LOCAL and PGND before D504. J554 returns to PGND. A short here can discharge local storage without passing through R502 or F501. |
| External branch | J553 → R502.1, R502.3 = OUT_K → K501 → F501 → BUS_TAP via J104.1 → F1101 → TEE_P. J554 → J104.2 → W1107 → TEE_N. [Formed links](../../mechanical/Links.csv) stop at Y = 100 mm. The [reserved bodies](../../mechanical/Inventory.csv) do not complete this circuit. WSK2512 and the J104 header need supported terminations within the two-board allocation. |
| Control | TP1203 and TP1202 require independent Kelvin wires to R502.2 and .4. TP1201 and the voltage summing path are retired. The routed board senses branch current. It carries no branch force current. No external shunt wiring is proved here. |
| Through bus | W1101/W1103 join J1051.P1 and J1052.P1 at TEE_P. W1102/W1104 join P2 at TEE_N. The paired 25 mm² trunk is an allocation outside the PCB. The previous [64 A, 2,944 W and 200 mV rise checks](../../../l32/checks/) are aggregate planning constraints. Qualify the actual contacts, hot resistance, fault withstand and bus voltage at each station. |

## What the guards measure

[Pickups.csv](Pickups.csv) enumerates all 64 signed corners of the retained U539 reverse comparator. Its negative-current pickup magnitude spans 0.681–0.823 A around 0.750 A nominal, conditional on the installed R502, ±2.25% gain, ±3.5 mV offset, ±0.1% reference, ±0.05% divider ratios and ±7 mV comparator assumptions. U530 crest and U535/U536 RMS await R535 and R546. U531 now compares the battery current against a programmed setting. Validate hot current, thermal and interruption limits before using the [threshold solver](../settings.py).

U505 ideally outputs 0.25 V + 0.2 V/A. R544 and R545 divide its current component by four. C539 with U535 gives a 10–16 ms RC scale. Qualify settling, bandwidth, crest factor and harmonics. Trim C530 from installed shunt and harness inductance. Verify leakage, the 0.25 V reference and operation across temperature. The trip path goes through U537 and U534 storage, U634, U1805 and U507 to U612 standby clear. The run latch clears through U617. A separate independent disconnect is required. The unfitted JP602 isolates EN_PWM. Even an enabled circuit cannot stop capacitor discharge by suppressing PWM.

* [Envelope.csv](Envelope.csv) calculates output mean and RMS requirements with an extra sinusoidal ripple probe. Irregular PWM crests require the real waveform.
* [Command.csv](Command.csv) compares the boost current needed at 88% efficiency, nominal command reach and U501 early peak sensitivity. Negative margins are unresolved. Positive margins omit other error and path limits.
* [AC.csv](AC.csv) extracts every three-source 240 W goal stress and loss case from the [harmonic analysis](../reservoir/README.md). These are physical output branch currents before shunt compensation. For the 100 kHz reference with all three synchronized, the largest RMS and positive crest estimates are 5.047 A and 6.442 A. Rows without positive D504 conduction proof need nonlinear analysis. Compare actual measured crest, heating and reverse flow during a source loss and clock disturbance with independent pickup and arrest tests.

## Physical limits and failure modes

[Candidate data](../../../l32/thermal/Parts.csv), [manufacturer references](../../../l32/thermal/Sources.csv) and [protection sources](../../../l32/protection/Sources.csv) document the original selections. None establishes installed ampacity.

* **D503 and D504** use STPS30100ST, 100 V, 30 A under the specified 125 °C case and 0.5 duty condition. At 4.5 A flat export D504 forward loss screens at 2.26 W plus reverse leakage stress. Use actual rectifying pulses for D503. Measure case temperatures, reverse spikes, leakage and tab isolation.
* **C502** is one 820 µF ±20%, 80 V APL90 with 15.9 A ripple rating at 100 kHz and 105 °C in natural convection. At 52.5 V the initial +20% corner stores 1.356 J before bypass capacitance. A further 15% upward sensitivity raises this to 1.559 J. Test the capacitor and six ceramic candidates under bias, temperature and aging. See [component evidence](../reservoir/README.md) for voltage and thermal holds.
* **Copper and contacts.** D504.2 reaches a 2 mm rear trace and 6.4 mm pour. Five 0.4 mm drilled vias feed the 5 × 8 mm front land. J554 uses a matching five-via bank. [Losses.csv](Losses.csv) estimates 2.95 mΩ including two formed links, nominal 70 µm strips at 100 °C and ideal sharing with assumed 25 µm plating. This omits the return plane, spreading, legs, joints and external harness. At 4.5 A RMS that portion loses 60 mW. Compare 42 mW in R502 at 2.05 mΩ, 0.93 W across two assumed 23 mΩ fuses, and 0.20–2.03 W across a 10–100 mΩ relay. The 1 W at 70 °C shunt, 12 A nominal J104 pair and 15 A resistive K501 catalog values require hot installed testing.
* **Interruption.** K501 has no mirror contact and its 30 ms release excludes bounce. Require monitored isolation and a separately qualified rapid cutoff. Each PV-10A10F is a 10 A gPV candidate with 13 A minimum interruption. The 7/70 A²s pre-arcing/clearing comparison at 1,000 V cannot prove 48 V capacitive clearing. The historical [1.128 mF, 70 mΩ, 0.1 µH example](../../../l32/protection/Faults.csv) reaches 708 A in 5.90 µs. Re-evaluate using measured APL90 capacitance, ESR, lead configuration and actual fault geometry. F501 and F1101 protect opposite feeds into a tapped fault. Assess faults upstream of each fuse, welded poles, failed diodes, both-source backfeed and stored-energy containment. U636 contact proof and U1101 tee monitoring remain external. Require isolation and decay proof before clearing a latch.

Refresh the review geometry, Goal.csv and reservoir study before running `python3 -B evaluate.py` here with the standard library. It refreshes only local CSVs. The numerical screens depend on the supplied component and waveform assumptions. Bench evidence must close each safety claim before power release.
