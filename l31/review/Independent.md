# L3.1 independent review of energy paths

> **Historical input to the second pass.** This records the intermediate 642-reference design. The [final response](../electrical/README.md) and [updated net audit](../electrical/verification/net_audit.md) describe the 692-reference revision and remaining gates.

**Hold precharge, any powered fixture, both AC outputs and service release.** The largest new constraint comes from the voltage dividers on every installed station. The second is the lack of a way for the head to verify the pod's internal state. These findings keep [TDR actions](../../tdr/decisions/Actions.csv) A06–A10 and A15 open. This review grants no signoff.

I traced the three KiCad 9.0.2 [XML exports](../electrical/verification/) after removing components marked DNP, then compared the remaining nets with [bank.py](../mechanical/source/bank.py), the [mating report](../mechanical/review/AC_mating.csv) and [analysis](../analysis/dynamics.py). Counts below are for the single-station hierarchy. Repeated loading includes every through-connected housing, even with an empty battery port.

| Population | Present references | S09 + S11 cans | J406 and admission |
|---|---:|---:|---|
| Battery | 533 | 6 + 0 | Head pair and K3501 present. Require keyed blank, compact code and matching J404 ID. Prove both poles open and keep them open. |
| Upgrade | 582 | 6 + 14 | Head feed via F3501 and K3501, pod via F3601. Require locked pod, upgrade code and matching J404 ID. Cold connection only. |
| Instrument | 284 | 0 + 0 | Head and pod omitted. R8924–26 present. JP401, JP601, JP602 and JP3401 absent across all three populations. |

## A08 and A09 · precharge already exceeds the drain allocation

H02 F1101 ties BUS_TAP to TEE_P even with K501 open. W1107 and NT301 provide the measurement return. M03 R321–323 and R324–326 each total 200 kΩ. The selected station adds R315–317 at LV_IN and R318–320 at HV_LOCAL. For the prospective connected circuit, assume ideal conducting diodes, 32 V, 22.22 Ω series, nominal dividers and all bleeds open. Omit all capacitor leakage, auxiliary loads and other bias. With N housings, shunt conductance is (2N + 2) / 200,000 S. The eventual series drop is 32 × 22.22G / (1 + 22.22G) V.

| N | Divider current at equilibrium | Residual | Consequence |
|---:|---:|---:|---|
| 3 | 1.279 mA | 28.42 mV | Exceeds the proposed 1 mA allocation even before can leakage. |
| 14 | 4.784 mA | 106.30 mV | Exceeds even the 98.01 mV limit before measurement allowances. |
| 16 | 5.420 mA | 120.42 mV | The tail cannot converge at this corner, regardless of capacitance. |

With three housings and two additional 22 kΩ R3303 paths left closed, the same calculation gives 92.81 mV, above the study's conservative 78.01 mV true limit. U3303 reports BLEED_VALID only to local U407 and U615. An inactive station's open-bleed proof has no explicit path to HEALTH. [Precharge.csv](../analysis/Precharge.csv) assumes a total drain. Its 25.50 s case at 180 mF and 1 mA cannot qualify the installed rack.

**Next check** — Rebudget sensing with full error, loading and response limits. Preserve independent branch and tee protection. Carry phase-specific proof from every installed station before charging. Sweep actual diode curves, tolerances, all NC states, leakage versus time and temperature, and worst credible auxiliary loading. Require the entire 100 ms tail inside 32 s and retain separate HV convergence proof.

## A06, A08 and A09 · lost proof across the pod boundary

- S09 U2103 receives six CAP_OK signals and K2102 feedback. S11 connects outside its sheet only through POD_DOCK_P/N and MON_PLUS/RET. POD_INHIBIT and POD_HOT end at U3601/U3602. No signal conveys pod dump state, branch proofs or thermal trip to BANK_VALID or DUMP_PROOF. U3602 has no explicit independent control supply while POD_BANK is dead. J405 also powers the AC monitor. Loss of this rail can affect both functions.
- U3501 sees the dock side of F3601. An open F3601 can hide the entire charged pod. An open F3611 can hide C3601 from TP3601 even when the bus and pod read zero. One nominal can at 51 V holds 8.84 J. The other 19 still total 129.2 mF, inside the upgrade window. U2108 receives POD_DEAD from the head-side meter. It has no individual can inputs. KEY_TOKEN ends at indicator Y3301. S09 shows no physical release actuator or key-return input to the run gate.
- [Residual.csv](../analysis/Residual.csv) correctly gives 20.36 V and 37.31 J after 60 s at 180 mF and 363 Ω for a connected bank. A separated pod has its own R3601 with no value, and the individual bleed resistances remain unspecified. The §16 permanent backup bleed also needs an explicit allocation and leakage allowance. No common waiting time establishes a safe state.
- U3502 has no explicit head-dead, seat or monitor-ready input. SEAT_OK and MON_PGOOD reach U2404 and U2606 downstream. A valid inverter ID alone cannot prove both sides of K3501 are cold. S05 U2501 also lacks an explicit run-feed inhibit and open proof during the §11 test. With starter parts omitted, START_PROOF has just one populated endpoint, U8109.12. Leave it unproved.

**Next check** — Allocate independent, supervised pod proof and trip paths with power available before DC. Reconcile any new contacts with the connector schedule and FreeCAD. Require both sides dead before joining, positive feedback on both poles, and a mechanically retained lock through power loss. Provide direct protected verification on every isolated section, including behind branch fuses. Prove loss of J405, wrong or conflicting keys, shorted blank sensor, welded poles, fuse opens, rebound and missing diagnostic power all deny release or restart. Keep startup disabled until normal-feed isolation and starter absence can be independently established.

## A05, A07, A09 and A15 · limits of the present evidence

- The head and pod arrays agree with the electrical counts. Maximum 31.5 mm sleeves at 32 and 33 mm pitch leave 0.5 and 1.5 mm nominal gaps before placement error. J406 meets at X = −80 mm, Y = 240 mm, Z = 48 mm only on the upgrade. The common shutter alone does not demonstrate S3501 blank coding, full insertion or locking. Resolve the cable route through the vent enclosure and verify vent clearance. The modeled 2.4 mm pin openings are clearance volumes. The Nichicon LLS drawing specifies 2.0 ± 0.1 mm PCB holes. Release a separate controlled footprint.
- At ±20% initial tolerance, six elements span 32.64–48.96 mF and twenty span 108.8–163.2 mF. The upgrade can miss both 120–160 mF bounds before aging. The catalogue leakage limit of 2.21 mA per can applies after five minutes at rated voltage and 20 °C. It gives no 32 s guarantee. Qualify the connected bank and complete reachable capacitance separately.
- [Ripple](../analysis/Ripple.csv) reaches 48.918 V at 1,500 W and 48.48 V mean, crossing the 48.9 V brake pickup. The [3 ms step](../analysis/Steps.csv) reaches 45.576 V at 120 mF. At 300 W and 32 mF the minimum is 46.081 V, leaving only 81 mV before additional errors. The solver stops each phase at first stored-energy return. Require sustained recovery, all tee voltages, contact losses, rejection and brake thermal evidence before assigning any load step.
- Separate stop lanes reach K2101 and K2401, both RUN transmitters and both AC permissions. The Boolean screen assumes working downstream devices. Both AC mirror signals pass through U3203, and both lanes share reset and bias. Challenge false mirror feedback, reset held high, partial bias and single welded devices with STOP_N permissive. In the fixture ALT_P, ALT_N and PHASE_BAD terminate only at U603 after DNP filtering. Establish defined fail-low inputs and verify hard straps independently under A15. Retain all omissions.
