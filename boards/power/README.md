# Source power cards · L3.2 at 10 A

**Unpowered layout review only. Do not fabricate, populate or energize.** These three KiCad 9 projects implement a subset of [M05 and M11](../../l32/electrical/intended_nets.csv) for one source. The fast trip, driver, isolation proof and protection circuits required for operation remain external. A T-shaped bridge card clears the original dock termination keepouts. The lower-resistance disconnect and 70 µm copper trial fit a first loss estimate with little margin. Gate timing, heat, protection and assembled clearances remain open.

| Project | Circuit and board | Footprints | Tracks / vias / fills |
| --- | --- | ---: | ---: |
| [InputCutoff](InputCutoff.kicad_pro) | [Common-source disconnect and 5 mΩ shunt](InputCutoff.kicad_sch) · [20 × 82 mm, four layers](InputCutoff.kicad_pcb) | 15 | 18 / 50 / 12 |
| [BoostLeg](BoostLeg.kicad_pro) | [Half bridge, guard and OR diodes](BoostLeg.kicad_sch) · [68 × 32 mm T, four layers](BoostLeg.kicad_pcb) | 24 | 38 / 20 / 8 |
| [BulkBank](BulkBank.kicad_pro) | [Local reservoir](BulkBank.kicad_sch) · [28 × 14 mm, two layers](BulkBank.kicad_pcb) | 4 | 4 / 0 / 4 |

These cards preserve the **10 A total average per battery** ceiling. The [dispatch model](../../l32/checks/README.md) separately limits commanded boost current to 9 A, allows for auxiliary loads and uses tighter voltage-dependent schedules. The **6 A RMS, 8 A repetitive peak, 240 W mean** constraints apply together at the branch output. None is a measured rating of this layout.

## Follow the energy path

1. J560 receives BOOST_IN after upstream conditioning, with J561 as return. C551 adds 2.2 µF local ceramic bypass on the input side of Q561. The 470 µF C501 remains external across J560 and J561. Q561 and Q562 replace the functional Q501 with two opposed N-channel MOSFETs. Their sources meet at ISO_SRC. R561 provides a 10 kΩ static gate discharge path. This resistor cannot guarantee fast turn-off.
2. LV_FAST feeds the 5 mΩ Kelvin shunt R501. D501 provides the negative flywheel path. J562 leads to the **external** 68 µH L501 pin 1. L501 pin 2 goes to BoostLeg J551 at SW1. J563 returns through J552. Keep added capacitance off LV_FAST until the interruption analysis includes it.
3. Q502 is the low switch, Q503 the synchronous device. D502 clamps negative excursions at SW1. D503 feeds HV_LOCAL and D504 blocks reverse feed from OUT_AN. C504–C509 are on the commutation card to shorten the high-frequency path. The 13.2 µF nominal ceramic bank still needs evidence for 4.7 µF effective at working bias, hot and aged.
4. C502 and C503 remain on the separate BulkBank termination card. Each is a 470 µF, 100 V UHW2A471MHD candidate. The pair stores 1.30 J nominal at 52.5 V, or 1.55 J at +20% capacitance. The 940 µF local reservoir is separate from the head bank. Neither precharge nor discharge is implemented here.
5. J553 feeds R502 pin 1, upstream of the existing output shunt, isolation contact and branch fuse. J554 is the output return. Keep the source downstream path isolated until independently reviewed.

### Interface schedule

All lands are fixed internal solder connections. Cable size, bend radius, insulation, strain relief, mechanical support and routing through the housing are unresolved. No connection supports live mating.

| Local interface | Destination | Function |
| --- | --- | --- |
| InputCutoff J560 / J561 | Source front end, C501 | BOOST_IN / PGND |
| InputCutoff J562 / J563 | L501.1 / BoostLeg J552 | L_IN / PGND |
| InputCutoff J564 / J565 | External U502 floating drive and return | ISO_GATE / ISO_SRC |
| InputCutoff J566 / J567 | U502 and protected current-sense inputs | CSB1 upstream / CSA1 downstream |
| InputCutoff J568 | Voltage proof and dump monitor | LV_FAST |
| BoostLeg J551 / J552 | L501.2 / InputCutoff J563 | SW1 / PGND |
| BoostLeg J553 / J554 | R502.1 / branch return | OUT_AN / PGND |
| BoostLeg J555.1 / .2 | BulkBank J558 / J559 | HV_LOCAL / PGND |
| BoostLeg J556.1 / .2 | U501 LO1 and local return | LO1 / PGND |
| BoostLeg J557.1 / .2 | U501 HO1 and floating return | HO1 / SW1 |

R512 and R513 are local 2.2 Ω gate resistors. R514 and R515 are 10 kΩ gate-to-source resistors. The gate interface needs very short paired connections, a verified driver location, bootstrap return, interlock, dead-time and ringing analysis. The drive pairs alone do not implement synchronization or safe switching.

## Pin translation and routing

The parent functional symbols use logical pin numbers. Importing that schematic directly into these layouts would swap physical pins. The separate native schematics use these mappings, checked against the L3.2 CSV by [verify.py](verify.py).

| Physical part | Physical pin assignment |
| --- | --- |
| Q561 / Q562 | Vishay SQJQ112E trial using KiCad LFPAK88. Pad 1 gate, 2–4 source, 5 drain including tab lands. Confirm supplier pinout, lead geometry and stencil before use. |
| R501 | WSK2512 T1.19 candidate, force 1 and 4, sense 2 and 3. Functional pins 3 and 4 exchange positions. |
| Q502 / Q503 | CSD19536KCS, 1 gate, 2 drain and tab, 3 source. Functional D/G order reversed. |
| D501 / D502 | Schottky candidates, 1 cathode and 2 anode. SMC / SMB patterns are reservations pending pulse qualification and part selection. |
| D503 / D504 | STPS30100ST, 1 and 3 tied anodes, 2 cathode and tab. Isolate all four TO-220 tabs from each other and the roof. |
| C502 / C503 | Radial, 5 mm pitch, 1 positive. Check terminal tolerances, vent and actual height against supplier drawings. |

On InputCutoff, F.Cu and In2.Cu carry the power feed, with via banks for current spreading, and In1.Cu plus the right side of B.Cu provide the return. The Kelvin pair exits directly from the small R501 pads. The gate link crosses the shared source on B.Cu. On BoostLeg, follow the 2 mm upper straps and In2.Cu reinforcement from SW1 through LEG_H. B.Cu carries the SW1 pour and OUT_AN escape. In1.Cu provides a local PGND path from the ceramic return fence to Q502. The **switching loop** includes Q502, Q503, D503 and the ceramic array. The TO-220 lead extensions and wire transitions can dominate parasitics. Extract loop inductance, check VDS and VGS peaks and perform a thermal review before accepting the layout. BulkBank splits both faces by polarity, with broad rear lands between cans.

The default class requests 0.30 mm copper clearance. Zones request 0.40 mm and the project requires a 0.45 mm edge gap. All substrates use 1.6 mm nominal thickness. These are geometry screens. Production stack-up, copper weight, via plating, thermal rise, pollution, creepage, corrosion, insulation coordination and fabrication tolerances remain open. Review the large SMD wire lands for paste omission and the solid plane ties for solderability before releasing any manufacturing data.

## Mechanical fit findings

The following mappings use PCB coordinates in mm from the upper-left corner of the outline, looking at F.Cu. Coordinates refer to the F.Cu face in the original [Source1 inventory](../../l32/mechanical/review/Deployed_inventory.csv).

| Board | (X,Y,Z) from (u,v) | Review result |
| --- | --- | --- |
| InputCutoff | (9+u, 124−v, 17.6) | No positive-volume overlap in the inventory using 3.9 mm component clearance above F.Cu. B.Cu is only 0.4 mm above the M01 allocation. Insulation, retention and cable escape are unresolved. |
| BoostLeg | (77−u, 128, 96.9−v) | B.Cu at Y=126.4. A 68 × 10 mm rail spans Z=86.9..96.9. A 28 × 22 mm stem at u=20..48 spans X=29..57 below the rail. Nominal J105A/B clearance is 1 mm sideways and 0.9 mm above the termination keepouts. Confirm cutter radius at the two re-entrant corners. |
| BulkBank | (61, 161.5−u, 89−v) | Replaces the prior termination board at X=61..62.6. Its Z allocation shifts up 0.3 mm. The older C504 allowance is vacated. |

Use the eight straight edges of BoostLeg for interference checks. The old 100 MHz M18 *reserve* overlaps the rail by 68 × 1.6 × 6 mm. The revised ClockTap placement ends at Y=122, with 4.4 mm to B.Cu before wire and lead protrusions. Compare against the assembled [review model](../review/) for the updated placement.

The leg's four pad-row centres are at u=59.5, 43.5, 27.5 and 11.5, all at v=4.05. They align to the Q502, Q503, D503 and D504 roof lanes respectively at X=17.5, 33.5, 49.5 and 65.5, Z=92.85. This requires about 11 mm of unsupported lead from Y=128 to the current body allocation at Y=139. Check lead length, vibration support, insulated clamping and common-source inductance. H551 and H552 reserve insulated M2.5 retention only. The roof gap above the board edge is just 0.1 mm nominal. Preserve the true Ø13 × 42 mm can allowance, 4 mm terminal stand-off and 5 mm vent reserve. Stock 3D models do not encode the special mounting heights. The M14 combined fan-pan/roof bounding box intersects both cards. Its low pan is at the front, so this box alone cannot prove interference. Evaluate the actual solids, tolerances, solder protrusions and harnesses.

## Quantitative holds for #5 and #6

The [thermal model](../../l32/thermal/thermal.py) allocates 20 mΩ to the input path. A trial with 9.6 mΩ SiR696DP devices would use 24.2 mΩ with R501 before copper. The routed revision uses [SQJQ112E](https://www.vishay.com/docs/79384/sqjq112e.pdf) candidates. The KiCad 9 symbol metadata lists 100 V and 2.53 mΩ per switch. Confirm these values at the actual gate drive, temperature and production corner. The 5 mΩ shunt is included below. These are DC sensitivities, with no allowance for ripple, joints, lead loss, control power, shunt drift or switching transients.

| Switch resistance multiplier | Pair + shunt | 35 µm Cu at 10 A | 70 µm Cu at 10 A |
| --- | ---: | ---: | ---: |
| 1× | 10.06 mΩ | 1.73 W | 1.42 W |
| 1.5× | 12.59 mΩ | 1.98 W | 1.67 W |
| 2× | 15.12 mΩ | 2.23 W | 1.92 W |

The InputCutoff trial stack uses 70 µm on all four copper layers. The 100 °C strip approximation in [verify.py](verify.py) uses 48 mm of 7 mm feed split across two layers, a 5 × 4 mm common-source bridge, another 4 × 2 mm of constrictions, and 67 mm of return with 16 + 7 mm effective parallel widths. It adds four-via banks with 0.4 mm holes and assumed 25 µm plating for two full-current and six half-current transitions. At 2× switch resistance this leaves **only about 77 mW** before the 2 W allocation. Require a supplier quote for the trial stack, a real current-density solution, laminate and joint temperature checks, and a hot Kelvin resistance measurement. Verify the LFPAK88 pattern against the Vishay drawing, including solder paste windows. Do not credit this estimate as a guaranteed margin.

* **Single-fault path.** A drain-source short across Q561 permits forward feed through the Q562 body diode with the shared gate off. A Q562 short permits reverse feed through Q561. A stuck-on gate energizes both. Isolation therefore needs independent proof and upstream interruption. Verify both polarities under failed-short conditions.
* **Interruption time is a requirement.** Repeating the [Qiso model](../../l32/protection/Qiso.csv) at 32 V, 54.4 µH and 20 A pickup, the current rise is 0.588 A/µs. Adding 1 µF downstream energy gives 23.35 A and 14.83 mJ at 5 µs total latency. At 10 µs this rises to 26.24 A and 18.73 mJ, close to the 27 A hot saturation target. Prove polarity, driver sink current, VGS limits, single-FET shorts, output backfeed, nonlinear inductance, SOA and flywheel pulse survival. Neither a split MOSFET symbol nor R561 supplies a hard trip.
* **Remaining boundaries.** L501 and its terminal routing, C501, U502–U504, LM5170-Q1 and its remaining M11 circuitry, current and fault sensing, R502, K501, F501, the opposite feed fuse and bus entry are absent from these projects. There is no safe energization path, validated hot-swap behavior or prototype release. Review the [protection study](../../l32/protection/README.md) separately. Retain #5, #6, #20, #21 and #25 as open.

## Reproducibility

Use KiCad 9.0.2 with its matching stock symbols and footprints, and system Python with pcbnew. The two project library tables reference the standard KiCad 9 directories. Run from this folder.

```sh
/usr/bin/python3 verify.py
```

Checks run native ERC, DRC with all track errors and schematic parity, then compare independent XML netlist exports to the L3.2 logical-to-physical pin mapping and the inter-board interface schedule. The checked designs produced zero ERC or DRC violations, zero open pads and zero parity differences. All 79 electrical pin assignments matched. No exclusions were introduced. This exercise cannot prove cross-board wire installation, semiconductor orientation on the assembled unit, thermal margins or electrical isolation.

To rebuild all three generated projects from source, run `/usr/bin/python3 generate.py` and then rerun the verification. Rebuilding overwrites native edits. The script uses `/usr/share/kicad` by default, overridable with `KICAD_DATA`. KiCad can serialize equivalent filled geometry in different order.
