# DP1 independent electrical review

**HOLD.** Both boost channels are implemented in the native KiCad projects and registered to their own off-board inductors in FreeCAD. The routing, interruption time, cooling and common returns still need engineering changes or evidence. No power level is qualified. Keep JP602, R535, R546, R8405 and R8408 open. No permission to buy, fabricate, populate, program, connect or energize.

## What changed from the single-channel kit

[KiCad changes](../../electronics/Delta.csv) show the old grounded U501.1/.2/.13/.38/.43 and open HO2/LO2 replaced by a complete second channel. The former single 68 µH winding and its terminal arrangement do not apply to DP1. Control retains its R1 net assignments with the Q01 R501 footprint. The Power card now receives the common feed at J589. Use the DP1 links in place of the old M05, M08 and J551 exit. Historical wiring lists and clock profiles cannot release this variant.

1. J560 → Q561 and Q562 → LV_FAST → R501.1/.4 → J562 → formed J589 → both phase shunts. Q561 and Q562 have common sources and a shared gate. C551 is upstream. D501 provides a proposed PGND-to-LV_FAST decay path. The native designs have no C501 reservoir and no floating fast actuator on J564/J565. R561 alone cannot demonstrate cutoff. Verify Vishay PowerPAK against the trial LFPAK88 footprint before any release.
2. R591.4 → J591 → L501 → J551 → Q502 drain and Q503 sources. R592.4 → J592 → L502 → J590 → Q602 drain and Q603 sources. All four bridge devices match Infineon's PG-TDSON-8 source pins 1–3 and gate 4. The footprint groups the drain lands as pad 5. The upper body diodes can deliver to LEG_H without gate drive. D503 joins this rail to HV_LOCAL. D504 feeds OUT_AN. Both STPS30100ST devices use anodes 1/3 and cathode tab 2. Keep the tabs isolated. The six local ceramics remain behind D503. Connected high drains permit cross-current under fault.
3. The Control force pads feed R8210/R8211 → U8210 → U8211A → J682/J582 → R573 → Q570 → nFAULT. R501 Kelvin pickups go to aggregate diagnostic pads only. Each R59x uses its own pin 2 upstream CSB and pin 3 downstream CSA, its own 1 Ω pair, opposed BAT54s, 100 nF differential capacitor and two 100 pF capacitors. Each bootstrap cathode is on HB and its capacitor returns to the corresponding SW. Both COMP and feedforward networks, four gate resistors, four bleeds and both monitors are present. TP638 observes phase 2 only. Neither the aggregate sensor nor IOUT1 can detect every loss or reversal of phase 2.
4. U501.29 at VCCA_D selects internal 180° separation. Two enables share EN_PWM with hardware pulldowns. Open JP602 blocks the run request. SYNCIN is driven through R1801. SYNCOUT returns at nominally 90° through U1807. R521 disables the controller's startup FET check. The [clock tests](../../firmware/sync/) include coherent false feedback and an inverted broadcast that can pass the logic. Preserve fixed slot pairs, manual reset, independent veto and simultaneous observation of both legs. Clock loss detection cannot meet the [1.151 µs shorted-leg arrest probe](../analysis/README.md). The external disconnector, directional fault sensing, D501, both clamp sites, brake, R580 open-path protection and retained overvoltage channels require separate proof.

[Contacts.csv](Contacts.csv) checks 34 individual terminal solids against the seated [station](../../mechanical/Source.FCStd). All nominal wire-to-terminal and terminal-to-pad distances are zero. This covers 13 signal/bias pairs, two common-feed ends, four phase lands and the two ends of the main return. Each blade also touches its own toe and strip path. The wires and M06 include insulation envelopes. Touching geometry cannot prove metallic contact or joint integrity. The smallest signal inset is 0.20 mm. J551 and J590 retain just 0.35 and 0.43 mm, respectively. Both miss the 0.45 mm trial. [Physical review](../../mechanical/) also rejects trial displacements and baseline high-loss cooling. The separate C02 trial cannot be credited in either kit pose.

## Layout risks

[TI SNVSAQ6D](https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf) Table 6-1 and §§7.1, 8.3, 8.4 and 11.1 were checked against the native design. TI recommends paired gate and return routing, closely paired Kelvin traces, symmetric channels and the single AGND/PGND/EP connection at the PGND pin.

| [Native track totals](Layout.csv) | CH1 mm | CH2 mm | Through vias CH1 / CH2 |
|---|---:|---:|---:|
| CSA including filtered net | 19.209 | 23.481 | 1 / 1 |
| CSB including filtered net | 20.732 | 20.249 | 1 / 1 |
| LO and gate net | 15.504 | 32.630 | 1 / 1 |
| HO and gate net | 9.504 | 20.999 | 1 / 2 |

These sums include branches and exclude pad and barrel travel. Sampling each sense trace centreline at ≤0.05 mm spacing gives points as far as 5.78 mm from the nearest opposite trace on CH1 and 4.46 mm on CH2, including fanouts. The common-mode capacitors on the CSB sides are 7.84 and 7.74 mm from U501 by pad centres. The single passive bond R529.2 is 7.54 mm from U501.18. The exposed pad is PGND. CH2 high-side output uses In3 while its SW sense trace uses the back. The six-layer stack and In1 ground plane help, but these paths depart from TI's preferred symmetry and close pairing. Shorten the ground bond to pin 18, pair and shield both sense paths, and shorten each gate and source return together. Validate common-mode conversion, ground bounce, circulating currents, dynamic sharing and effective dead time on both channels. The 0.3 V differential and PGND-to-AGND absolute limits leave little room for ringing.

## The original 4 mΩ per leg is optimistic

[Sheets.csv](Sheets.csv) is a DC resistance matrix in mΩ for each selected Power net. Each column injects 1 A from a listed port to the common terminal. The diagonal gives the driving-point resistance. Off-diagonals retain shared copper loss. The model uses saved KiCad zone polygons, pads, tracks and through barrels at 100 °C. It assumes six 70 µm sheets, 25 µm barrel plating, equipotential terminal groups and ideal via annuli. A four-neighbour grid at 0.125 and 0.100 mm checks sensitivity. A preliminary 0.25 mm grid lost PGND connections and was rejected. Fine-grid connectivity agrees with KiCad. The two fine grids still differ by 0.318 mΩ on the J571 return. Current density, plating variation, AC redistribution, inductance, contacts and joint heating require measurement.

| Partial path at 0.100 mm grid | CH1 mΩ | CH2 mΩ |
|---|---:|---:|
| [Formed input and SW pair](../analysis/Strap.csv) including web skew | 2.373 | 2.437 |
| Shunt force output to launch pad | 0.411 | 0.653 |
| SW landing to low drain | 1.918 | 0.972 |
| **Subtotal during charge** | **4.703** | **4.062** |
| J589 to each shunt input, common transfer 0.880 mΩ | 1.649 | 2.155 |
| Upper drain to D503 during delivery | 0.293 | 0.979 |

[Balance.csv](Balance.csv) replaces the 4 mΩ allocation in the [high-loss balance](../analysis/FormedLoss.csv) with the first three items above, switching appropriately between the low drain and upper sources. It includes J589 distribution, both upper drain paths, Power PGND and the main L552 + M06 return. The revised M06 centreline measures 216.590 mm by filleted vertices and envelope volume. With the retained 17.706 mm L552 extension and 0.96 mm² copper, return resistance is 5.530 mΩ. The common J589 strip remains charged once. The contact probe adds either zero or 100 µΩ per termination, two common and four per phase, on top of retained common-path allowances.

For each linear pulse interval, two-point Gaussian quadrature integrates the port products **iᵀRi**. Take steady D504 current, J554 export return, equal division of AC return among six ceramics, and all net input return through J552. Iterate the added loss referred to aggregate RMS current until the power residual is below 10 nW. The original Control, auxiliary, post, capacitor, HV export and transistor loss assumptions remain in place. The model does not solve the actual AC capacitor sharing, battery impedance, converter dynamics or temperature. The [shared-bus analysis](../analysis/Shared.csv) separately retains its R1 feeder proxy. The extra HV_LOCAL, CAP_P and OUT_AN matrices are available for further review and are excluded from this incremental loss.

| 240 W DC request, 100 µΩ joints | Initial boost A | Revised boost A | Total post A | Nominal command room A |
|---|---:|---:|---:|---:|
| 24 V clean | 11.463 | 11.518 | 11.865 | +0.162 |
| 24 V worn | 11.826 | 11.886 | 12.238 | −0.206 |
| 28 V clean | 9.713 | 9.747 | 10.054 | +1.932 |

At 24 V clean the additional path loss is 1.207 W, including 0.738 W on L552 + M06. The 0.125 mm solution gives 1.211 W. At the 251.634 W reserve demand, even clean 24 V requires 12.071 A against 11.680 A nominal command. This reinforces the protection and thermal limits. None of the current figures are setpoints.

**Bias-return hazard.** The J571/J671 wire directly parallels the main PGND return. In a separate DC trial take the retained 116.262 mm AWG30 cut at 0.0509 mm², 51.759 mΩ hot, with the two Control PGND pads equipotential. Let Z be the PGND matrix, b the bias port, and i the mean net injection vector with zero bias load. The diverted current is [(Zi)ᵦ + Rmain × Itotal] / [Zᵦᵦ + Rmain + Rwire]. The clean 24 V example diverts **1.130 A** before any bias demand. The main-return balance above takes no loss credit for this parallel path. An open main strap could put far more current through the signal harness. Rework return separation or provide protected, rated and monitored paths. Test return opens, current division versus frequency, bias loss and logic-reference movement. Preserve the single analog bond.

## Evidence and replay

Run `bash verification/review/check.sh` from the repository root on Linux with KiCad 9, FreeCAD 1.0, system Python, NumPy and SciPy. The check reads the native boards, saved station and companion tables. It compares 410 matrix coefficients, 64 power sensitivities, contact and layout records. [pins.py](pins.py) detects 21 in-memory connection defects and five unauthorized DNP changes. It checks all repeated drain contacts and the selected population, excluding the retained Q7801 dump switch from the four-device bridge subtotal.

The [supplier records](../magnetics/) and [native population](../../electronics/Parts.csv) agree on six AGP2923-103KL, twelve bridge MOSFETs and nine CSS4J shunts per kit. Pricing ten shunts gives a three-line subtotal of $98.90. During review the cached pages for the three AGP2923 values, bridge MOSFET and shunt and the Coilcraft and Infineon sheets matched the recorded SHA-256 values. Raw supplier pages are outside the repository. Prices, stock, shunt rating, package fit and production approval need confirmation.

Separate reruns of [KiCad verification](../../electronics/verify.py), [electrical analysis](../analysis/check.py), [magnetics](../magnetics/check.py) and [synchronization](../../firmware/sync/check.py) passed. KiCad reported zero ERC, DRC, unconnected and parity findings at project severities, including DRC after refill. The inherited ignored categories include missing courtyards and footprint type/filter mismatches. Pin checks, geometry and the inhibited logic simulation cannot prove hardware performance or allow commissioning.
