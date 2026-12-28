# One hot boost leg · #6 and #7

> Historical evidence where the circuit or pin allocation changed. Use the [Control consolidation](../../../electronics/Control/README.md) for this branch. No former capture or image qualifies the new design.

**HOLD · 0 units, 0 J.** No supported hot pulse ceiling or guaranteed current arrest time. Keep D503, D504 and the independently routed D507 function. A drawing without M1 remains inhibited. Neither native IPK nor the unqualified M1 proposal establishes signed, aggregate and sustained protection.

Power and Analog, self-review at main `537e14d2f69b433c8862e9e335ab8efb31d26cdd`. This slice uses the [base](../../../electronics/Parts.csv) and [Population → BridgeDelta → SenseDelta](../../../electronics/distribution/Assembly/README.md) on that revision. [BridgePins](../../../electronics/distribution/SharedStation/BridgePins.csv) defines proposed wiring. The [sensing audit](Sensing.md) separates B1/M1 from the direct LO drive on the simplified drawing. No new hardware, settings or budget credit. BAT, GUARD and BOOST remain open.

## What limits one leg

| Condition | Restriction or missing evidence |
|---|---|
| 24 V trial, both active at 100 kHz | [Repeated command](../../magnetics/Envelope.csv) 11.485 A plus 0.100 A tracking. 9–11 µH gives 13.332 A crest, 7.352 A RMS maxima. At 8.1–11 µH the crest is 14.053 A with 16/192 early hits. [Forcing one survivor](../../magnetics/Bias.csv) gives 18.127 A at 10 µH and 19.662 A at 8.1 µH. Stop both. |
| L501/502, rise and decay | First gap in the current calculation. AGP2923-103KL has 10/20/30% loss at 30/34/37 A DC at 25 °C. Require installed hot differential L versus signed current, coupling and 100 kHz loss through extinction. [#45](../../magnetics/Station.md) also fails the 60 °C floor at 64.90 °C in the 35 °C inlet hot trial. |
| R591/592 and Control R501 | [Bourns CSS4J-4026K-5L00F 01/26](../../magnetics/Sources.csv) pp. 1, 3–4. Terminal 70/100/130 °C gives 4/2.8/1.6 W by linear derating, or 27.90/23.35/17.65 A RMS at 5.1375 mΩ. Pulse plots cover 1 and 2 mΩ only. Obtain 5 mΩ hot pulse and aging curves. |
| Q502/503 and Q602/603 | [BSC035N10NS5 rev 2.5](../../magnetics/Sources.csv) tables 2, 5–7. 100 V, ±20 V gate, 150 °C junction. 98 A DC needs 100 °C case and 10 V gate. 620 A pulse is at 25 °C case. 244 nC recovery maximum at 50 V, 50 A and 100 A/µs does not cover this edge. Need simultaneous hot switching SOA, reverse recovery, gate trajectory and package thermal impedance for the actual duty. |
| Feed and commutation | Q561/562 → LV_FAST → R501 → L_IN → R591/592. Require pulse, loss and temperature bounds at J589, M06, copper, slot barrels and joints, plus the actual opening delay, D501 return and source isolation under a welded switch. No rated D501 is identified by the base placeholder. #5, #12, #45. |

**Repeated limiting fails even at zero delay.** With 31.5 V into a stiff 46 V receiver, 11 µH and a 10 µs period, a periodic triangle has 9.027 A excursion. Its mean is peak less half the excursion and its mean square adds excursion²/12 to mean². Shunt heating alone allows 32.295/27.713/21.967 A crest at the three terminal temperatures above. These arithmetic values grant no other component margin. Repeating 25.220 A crest gives 20.870 A RMS and **2.118 W** per phase even at 4.8625 mΩ. Both phases give 41.413 A mean regardless of staggering, hence **at least 8.339 W in R501**. This imposed fault assumes continuing feed and no independent trip. It establishes a need for cessation, without predicting the time to damage.

## Pickup and delay

[TI SNVSAQ6D](../../outer-loop/Sources.csv) §§7.5, 8.3.4, 8.3.7, 9.2.1.2.6. The boost ratio is CS differential per volt **at IPK**, 38.5/48/62.25 mV/V with 40 kΩ, DIR <1 V, 100 kHz, 10 V bias and 48/12 V ports. Min/max cover −40 to 125 °C junction, typical 25 °C. Equation 13 uses 1.1 µA, equivalent to 44 mV/V at 25 µA. The worked 40.2 kΩ, 1 mΩ example confirms that convention. The table implies 1.2 µA typical. TI gives no reconciliation or transfer limits at 76.8 kΩ.

* [Peak.csv](../../outer-loop/Peak.csv) reproduces 16.896 versus 18.432 A nominal. Using R518 ±0.1%, 4.8625–5.1375 mΩ and nominal source gives 14.374–24.605 A. Applying 24.375–25.625 µA once to form pin voltage gives 14.015–25.220 A. The latter stacks independent extremes as a sensitivity. TI does not specify joint corners or tester normalization. Do not apply an additional amplifier gain error. Even the file's 40 kΩ rows vary the resistor. Exact 40 kΩ and nominal 5 mΩ give 7.508–12.761 A with source corners.
* CSB minus CSA on U501.35/36 and .2/1 uses shunt pads 2 minus 3. The 1 Ω arms and 100 nF give 200 ns, cancelling nominal 1 nH at 5 mΩ. [Sense](../../magnetics/Sense.csv) shows up to 180 ns lag at 0.1 nH. Do not blindly add the RC constant. TI §8.3.4 shares the amplifier across regulation, IPK and zero detection. One bad Kelvin pair can defeat all three.
* No specified maximum from IPK through blanking, overdrive and LO. COMP's 50 ns and LO's 4 ns fall at 1 nF are typical for other measurements. Pins 20/17 drive U99210/20 in B1. R517 programs 172.8 ns nominal dead time, implying 96.272% maximum duty at 100 kHz by equations 15–16. Verify non-overlap with the added drivers. The [220.55 ns external trial](../../overvoltage/Gate.csv) exceeds 180 ns. With 14.2 A pickup it reaches 14.972 A at 9 µH and **15.058 A at 8.1 µH**.

[Pulse.csv](Pulse.csv) starts at physical pickup, then imposes delay to first decline. No blanking or sensor guarantee. Integrate differential L with [#45](../../magnetics/winding.py). Add 31.5 V × delay to flux, then divide peak flux by receiver voltage minus 31.5 V for decay time. Receiver energy equals stored energy times that voltage ratio including continued source feed. The two receivers are alternatives. I²t spans pickup to zero at 46 V.

| Injected 25.220 A pickup, 750 ns to decline | Peak A | Decay into 46 V, µs | Delivered mJ per leg | 87.1 V clamp mJ per leg |
|---|---:|---:|---:|---:|
| Fixed 8.1 µH | 28.136 | 15.718 | 10.171 | 5.023 |
| Fixed 11 µH | 27.367 | 20.761 | 13.068 | 6.453 |
| 9 µH with bias points shifted to 80% | 28.466 | 16.448 | 10.439 | 5.155 |

#46/#47 should challenge coincident peaks as an injected fault. Double current and energy for two identical legs into one receiver. Keep the same L per row. The shifted curve ends at 29.6 A, only **0.984 µs** after pickup for stuck LO or a shorted low switch. This is the end of the model. Require a downstream veto, physical feed cutoff and latched restart inhibition including dead rails, residual COMP/SS, repeated attempts and loss of bias. No credit from a 2 µs typical nFAULT filter. Keep lower pack limits and independent reverse checks. Two +9 A legs exceed the 17 A sum trial and opposite signs can hide in R501.

## Passive paths

* **Keep D503** from LEG_H into HV_LOCAL, ahead of every local bank, and **D504** from HV_LOCAL to OUT_AN to isolate the trunk. [STPS30100ST DS5095 rev 2](https://www.st.com/resource/en/datasheet/stps30100st.pdf) table 1 gives 100 V, 30 A average at 125 °C case and half duty, 300 A nonrepetitive 10 ms sine. Require actual hot loss and surge proof. Removing D503 or shorting D507 exposes stored energy to an upper short. [#6](https://github.com/streydog-agent/modular-ups/issues/6) floating-input test, Q561/562 on, battery isolated, gates low, 53/24 V, 938/114.2 µF, 10 µH, zero initial current. At 50/100/200 mΩ the first reverse peaks are 82.1/73.7/60.8 A and LV maxima 70.0/65.4/58.8 V. Fixed L is unreliable here. A conducting low switch bypasses the winding. A connected battery needs separate reverse-charge proof.
* **Retain the D507 path** from the upper drains by independent copper to the bank. An open D503 or its private copper must leave that path intact even with no drive. A shared open loses both. [STTH8R04 table 2](../../overvoltage/Sources.csv) gives 165 A at 10 µs, 1 kHz, 25 °C. Table 5 gives 150 ns maximum forward recovery at 8 A, 100 A/µs, 25 °C. Neither covers the coincident hot pulse.
* **Reject relying on D502/602 alone.** [SMCJ54A](../../overvoltage/Sources.csv) specifies 87.1 V at 17.2 A on a 10/1000 µs nonrepetitive test at 25 °C. At 27.367 A an assumed 87.1 V permits only 2.89 nH extra to 95 V for a linear 10 ns edge. Verify hot dynamic clamp, failure mode, SW to PGND (95 V, 100 V for 20 ns), HB to SW (−0.3 to 14 V), HO and bias. If rectification opens, U501.6 senses downstream HV_LOCAL and OVPA may see no rise. Even holding 2.25 A total at 24 V into two ideal 87.1 V clamps gives 5.964 A crest per leg at 11 µH, 2.733 µs rise and 1.040 µs decay. At 100 kHz **27 W per clamp** exceeds 6.5 W even on the specified infinite heatsink at 50 °C. A single pulse calculation cannot clear continued switching or a failed-short TVS.

## Replay

Run at checkout root. Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, GCC 14.2.0. The first two checks exited 0 in 0.06 and 5.91 s respectively. The last checked the stored pulses and the adverse cases above in 0.87 s, exit 0. Independent review remains open.

~~~sh
python3 -B verification/magnetics/check.py --check
python3 -B verification/magnetics/limits.py --check
python3 -B verification/analysis/boost/check.py --check
~~~
