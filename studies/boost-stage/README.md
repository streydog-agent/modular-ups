# #6 · Switching and protection margin review

**HOLD · offline proposal** · [Reproduction, inputs and test gates](../coupled-validation/README.md) · [Model](boost.py)

**No safe switching configuration established.** Use [Power pin review](../../consolidation/boost/PinReview.csv), [actual pin identities](../../consolidation/review/Index.csv) and [Control C thresholds](../trip-accuracy/). [Integrated screens](Integration.csv) pair the 100 kHz 54.4 µH goal cases with independent 87-row mounting stresses and the failed-dump cutoff bound. Each row combines separate worst-case tests. See the [joint envelope](../coupled-validation/#joint-envelope-for-the-next-design-review) for simultaneous probes.

```text
LV_FAST → R501 → L501 → SW1 ─┬─ Q502 D-S → PGND
                             ├─ Q503 S-D → LEG_H → D503 → HV_LOCAL → D504 → OUT_AN
                             └─ D502 cathode, anode to PGND
PGND → D501 → LV_FAST                   HV_LOCAL → ceramics and dump directly
                                        HV_LOCAL → R_DAMP → C502 → PGND
```

Q_ISO sits ahead of LV_FAST, with C501 and C551 on its supply side. D501 supplies decay current when Q_ISO opens. In the high interval current can reach D503 through Q503's body diode. A shorted Q502 instead circulates current through the winding and D501 while the input remains independently cut. At 81.6 µH, 27 A, a hypothetical 0.5 V minimum freewheel drop alone gives 4.41 ms to zero and 29.74 mJ winding energy. Prove the entire loop thermally. A 100 V SMC label is insufficient. Evaluate a separately mounted [STPS30100ST](../../l32/thermal/Sources.csv) D501 alternative, anodes 1 and 3, cathode tab 2, with new footprint and insulated mounting. The D503 and D504 tabs must remain electrically isolated.

## U501 and switching

Use [TI SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) Table 6-1, §§7.1, 8.3 and 9.1, and [bias analysis](../../consolidation/boost/README.md). Pin 44 DIR and 42 ISETD low select analog boost at .45. Only channel 1 is used. Confirm idle .38 EN2 and .46 IOUT2 low, disabled LO2/HO2, unused channel boot and sense bias with TI. R521/R522/R524 disable the internal breaker and MOSFET short test. Require external preflight and independent isolation. Pins .20/.22 drive the low/high gates through 2.2 Ω R512/513 with bleeds. D511 cathode at HB1, R511 charge path, C512 HB1 to SW1. [Drive probes](Drive.csv) reproduce 576 prior bootstrap rows. At ≤2 mA diode leakage, 220 nF effective gives 8.21 V minimum first charge and 7.97 V steady against 7.3 V UV. At 470 nF, 10/96 first-charge cases miss. At 120 nF, steady can fail. Verify effective C over bias/age and cold skipped pulses before selecting. Nominal 172.8 ns dead time leaves only 12.26 ns in the retained [gate discharge sensitivity](../../consolidation/boost/Deadtime.csv). Check both VGS and current overlap. At 110 kHz, two 153 nC gates take 33.66 mA before bias and leakage. Loss of VCC must force both gates low and remove the independent input path even if U501 retries.

[Ideal cycle](Commutation.csv) gives winding, nominal Kelvin differential and D503 current only. Resolve dead time, recovery, startup, ringing and missed clock separately. Keep 100 kHz fixed slots. TI lock-range sensitivity 87.65–107.36 kHz excludes blind use of 110 kHz. Include the 67.5 kHz dip in [pickup](../winding/) and [run-on](../loss-timing/) screens.

## Failures and test points

| Condition | Required protection and remaining gap |
|---|---|
| R501 sense open, swapped, shunt short | .35 CSB1 on upstream pad 2, .36 CSA1 on downstream pad 3 via [Kelvin network](../shunt-interfaces/). 1 Ω filters, C521 100 nF and opposed BAT54HT1G cannot guarantee ±300 mV or −5 to 65 V common mode under an open lead. A 32 V mismatch across 2 Ω could try to drive ≈16 A. Require external lead integrity proof, rated fault-current limiting and a verified differential limiter or isolated sense redesign. No clamp credit |
| Q502 short or both gates high | [Short.csv](Short.csv) combines Vt/L with trapped charge. Latest U8211 18.119 A plus 5 µs and 1 µF gives 21.50 A at 54.4 µH. A downstream 470 µF violates 27 A decisively. Force isolation independent of nFAULT, detect low VDS only with active proof |
| Q503 short | D503 must block HV_LOCAL driving SW1. With D503 short as well, local capacitors discharge into the winding. Isolate branch and input, require passive containment. Never pulse Q502 until independent switch and guard proof |
| D503 open | Select dedicated SW1 pulse clamp with standoff above normal peaks and measured hot clamp below 95 V SW1 including wiring. Negative SW1 ≥−5 V and HB−SW within −0.3 to 14 V. No credit for narrow transient exceptions. D502 “100 V clamp” is not an adequate selection. Include battery work to cutoff and pulse SOA |
| D504 blocked or shorted | [Independent local dump and 2 µs cutoff](../local-ovp/) for blocked branch, separate [two-ended interruption](../branch-interruption/) for backfeed. R519 normal backup can reach 55.02 V. No credit against the 52.5 V ceiling |

Require #28/#29 to capture VCC, each gate referenced to its source, HB−SW, COMP1, ISETA, both Kelvin pads and U501 pins, SW1, LEG_H, each side of D503/D504, Q_ISO and signed current through recovery. Abort on any limit, unexplained asymmetry, lost proof, thermal excursion or early clamp firing. At 20 nH and 12 mΩ extra path, the screening nuisance margin is **−174 mV** including sense error. #54 lead validation, #21 redesign and independent fault review are required before layout credit.
