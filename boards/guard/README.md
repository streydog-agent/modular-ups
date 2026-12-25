# Branch protection and clock interlock

**Two unpowered engineering layouts. Hold fabrication, procurement, assembly and energization.** Both share the L3.2 battery-module reference designators and **10 A average battery input** limit. Neither carries the battery or branch power current. The branch design ceilings remain 6 A RMS, 8 A peak and 240 W mean simultaneously, subject to the tighter operating profiles.

| Review project | Scope | Board | Devices + pads | Routed nets | Segments / vias |
|---|---|---|---:|---:|---:|
| [guard](guard.kicad_pro) · [schematic](guard.kicad_sch) · [board](guard.kicad_pcb) | All M12 parts and nets, U505 through trip storage | 29 × 70 mm | 47 + 23 | 35 | 294 / 86 |
| [Interlock](Interlock.kicad_pro) · [schematic](Interlock.kicad_sch) · [board](Interlock.kicad_pcb) | M13 U631–U634, bypasses and pulls | 18 × 40 mm | 11 + 17 | 19 | 147 / 45 |

KiCad 9.0.2 reported **zero ERC messages, DRC violations, unconnected items and schematic parity differences** on both projects. [Checks](checks.json) cover pin identity, local library linkage through KiCad, populated copper zones, ideal thresholds and logic. The useful finding from the paired test is that **a new PWM request while the clock is bad can erase the clock-loss indication**. M06 must latch the original event and prevent a new request. The direct inhibit path remains essential.

## Electrical source and variants

[Integrated pins](../../l32/electrical/intended_nets.csv) and [population](../../l32/electrical/population.csv) are the source. The independent export check compares values, pin numbers, functions and nets for 163 M12 and 61 M13 pins. All added references are fixture or observation pads. [M12 design](../../l32/protection/guard.py), [integrated capture](../../l32/electrical/source/capture.py) and [M13 design](../../l32/electrical/source/trip.py) explain the original circuits. The integrated U534 pin 3 receives BR_CLEAR from U630. Raw RESET_REQ_M cannot drive it. The 10 A policy still depends on the separate input-current loop.

The battery and upgrade study populations use these circuits. The instrument version omits them. The original HOLD and non-orderable status remain. The local schematics expose the intended review population to KiCad for routing checks. A local schematic BOM conveys no assembly permission.

| Elements | Package and design assumptions |
|---|---|
| U505 | TI INA241A4, DDF0008A. The capture alias INA241A4DDFR omits the I in **INA241A4IDDFR** in the TI package addendum. The stock Texas DDF footprint uses 1.05 × 0.45 mm lands on 0.65 mm pitch, 2.60 mm across rows. Pin 4 goes to PGND per TI SBOSA30D table 5-1. |
| U532, U533, U535 | REF5025EID SOIC-8, OPA333AIDBVR SOT-23-5 and LTC1968IMS8 MSOP-8. Confirm the exact order variants and rated temperature at part release. |
| U530, U531, U536, U539 | TLV3201DBVR SOT-23-5, 3.3 V rail. |
| U534, U537, U538 | SN74HCS74, SN74HCS32 and SN74HCS02 respectively, PW TSSOP-14. |
| U631, U632, U633, U634 | SN74HCS74PW, SN74HCS08PW, SN74LVC1G04DBVR candidate for the U633 family symbol, and SN74HCS32PW. U633 pin order is NC, A, GND, Y, VCC. |
| Resistors and capacitors | See [guard placement](placement.csv) and [interlock placement](Interlock_placement.csv) for every value, function and footprint. Larger footprints allow for the split HV tap and effective capacitance. Unselected grades, voltage ratings, DC bias, temperature drift and sourcing remain open. |

The [source register](../../l32/protection/Sources.csv) identifies the M12 data sheets. For M13 also check TI [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) and [SN74LVC1G04](https://www.ti.com/lit/ds/symlink/sn74lvc1g04.pdf). Device ordering codes, passive grades and lands still need independent review against controlled drawings.

## Layout and fit

Both layouts use 1.6 mm substrates with signal routing on F.Cu and B.Cu, a PGND plane on In1.Cu and supplies on In2.Cu. M12 separates V5 in the upper analog section and right-edge feed from V3V3 below. M13 has a single V3V3 supply plane. Supply pins route directly to their bypass pads with a plane via from each capacitor. Relatively slow fault and reference signals also use the back layer. Check return paths at transitions and across the M12 power-plane split before accepting this strategy.

The engineering constraints use 0.16 mm traces, 0.15 mm copper clearance, 0.60/0.30 mm through vias, 0.20 mm plane clearance and 0.50 mm minimum edge clearance. These are **geometric routing rules**. The 0.20 mm copper gap between adjacent U505 lands, including input and ground, needs a specific insulation, pollution, transient and manufacturing assessment. No safety isolation is implemented. The exposed tap and Kelvin pads can be at bus potential. Keep them disconnected.

The [M12 copper report](copper.csv) sums 6.2485 and 6.3314 mm of positive and negative Kelvin leg segments, respectively, from fixture pads through R530/R531 and C530 toward U505. Both legs, BR_I and BR_FAST_IN have zero vias and stay on F.Cu. Segment sums exclude pad interiors beyond track endpoints, components and the entire external shunt connection. The [M13 report](Interlock_copper.csv) shows a front-only FAST_PLUS exit. Neither report models signal integrity.

Coordinates in the placement lists are millimetres from the upper left viewing F.Cu, increasing right and down. Subtract (100, 50) from KiCad board coordinates. Width and depth include footprint geometry after rotation. Allow 2 mm above F.Cu provisionally per fitted part. Test pads have no fitted header. The following placements are fit studies against [the source allocation](../../l32/mechanical/source/syncfit.py).

* M12 maps its front plane to Source1 (72.6, 133 + u, 87 − v) mm, with components facing +X. The bare board occupies x = 71–72.6 mm in the M12 allocation. The shunt remains on the power path. Its location and external Kelvin pair, retaining hardware and harness bends require separate proof.
* M13 is a separate logic fixture. A candidate position in the left strip of the shared M06/M07 reserve is x = 9.5–27.5, y = 65–105 and z = 88–91.6 mm including component allowance, with components facing +Z. This **consumes** shared logic space. The rest of M06/M07, connector access, mounting and the wiring volume have no fit proof. No additional stack space is credited.

## Fixture map

The rows below are listed from left to right on the front face. Each through pad is 1.5 mm diameter with a 0.7 mm hole on a 2.54 mm row pitch. Observation pads are 1 mm exposed circles. The metal is bare fixture access with no fitted pin headers, physical interlock, ESD barrier or isolation. Fixture supplies and digital sources carry explicit driver types in the schematic for ERC.

| Project and row | Pads in order | Front marks | Nets in order |
|---|---|---|---|
| guard upper | TP1201–1203 | V − + | OUT_K, OUT_KN, OUT_KP |
| guard lower | TP1204–1210 | T C G K 3 G 5 | BRANCH_TRIP, BR_CLEAR, PGND, POWER_OK, V3V3, PGND, V5 |
| guard analog probes | TP1211–1215 | I REF BIAS G RMS | BR_I, BR_REF, BR_BIAS, PGND, BR_RMS |
| guard trip probes | TP1216–1219 | W H P R | BR_POWER, BR_HOT, BR_PEAK, BR_REVERSE |
| guard latch probes | TP1220–1223 | SET PRE Q G | BR_SET, BR_PRE_N, BR_LATCH, PGND |
| Interlock upper | TP1301–1306 | R C P H K 3 | PWM_REQ, BR_CLEAR, POWER_OK, HARD_OK, CLK_OK, V3V3 |
| Interlock lower | TP1307–1312 | G B F T I + | PGND, CLK_BAD, FAST_TRIP, BRANCH_TRIP, INPUT_LOSS, FAST_PLUS |
| Interlock probes | TP1313–1317 | Q L D N G | CLK_HELD, CK_LOST, CK_READY, HELD_CLR_N, PGND |

* TP1201, TP1202 and TP1203 map to M05 R502 pins **3, 4 and 2** respectively. Preserve a separate sense pair. OUT_K feeds only the voltage divider.
* TP1204 supplies the logic state for TP1310. TP1205 and TP1302 share a single externally qualified clear source. TP1207 and TP1303 share supervised POWER_OK. Both boards use common V3V3 and PGND, with additional V5 on guard. The two fixture schematics describe standalone boundary drivers.
* M07 supplies PWM_REQ and M06 supplies HARD_OK. M18 provides CLK_OK and CLK_BAD. M05/M11 supply the FAST_TRIP path and M14 supplies INPUT_LOSS. TP1312 maps to M06 U612.4 and U617.6. TP1313 maps to U617.12. TP630 is a system probe grouping, omitted here. FAULT_N needs an external probe.

## Circuit findings and remaining gates

### M12

The nominal recomputation uses the native XML-exported resistor and capacitor values, an external 2 mΩ shunt, gain of 100 and a 2.50 V reference. It assumes ideal linear transfer and valid supplies. The [existing limit study](../../l32/protection/README.md) carries the tolerance, ripple and fault assumptions.

| Function | Ideal result | Verification needed |
|---|---|---|
| Shunt readout | 0.25 V + 0.20 V/A. R530 + R531 with C530 gives 1 µs | Measure actual shunt L/R, trim C530, match the feed pair and test over common mode, bias and temperature. |
| Immediate comparators | +7.083 A and −0.750 A | Include dynamic delay and saturation. A fast surge can exceed 8 A before shutdown. |
| Effective RMS | 5.263 A | Confirm DC and harmonic response, crest factor, output settling and the U535 temperature limit. |
| Mean power | About 229.86 W at OUT_K = 47.9 V. Nominal RC 0.980 ms | Validate the full 46–50.5 V window, covariance, filter delay and residual energy after trip. This does not increase dispatch. |

A specific offset concern remains. TI SBOSA30D §6.5 allows 0–VS reference inputs, but the published reference rejection test spans 0.5–4.5 V. The 0.25 V bias here falls outside that test span. Validate rejection, reverse pickup near 100 mV output and the total error allocation. Check comparator clamp injection during V5-only and rail-off states, effective divider-ratio error over environment, and reference start-up with the chosen output ESR. All four comparators share U505, R502 and the reference. Pre-arm diagnostics and independent fault limits remain necessary.

### M13 and paired logic

[128 guard truth cases](logic.csv) and [1,024 interlock truth cases](Interlock_logic.csv) evaluate the gate pin connections in the exported native netlists. Direct combinational paths are evaluated with old state and then with settled new state. The model covers both values of each fault and request edge, including contradictory clock-indicator states. It assumes valid 3.3 V logic. POWER_OK low represents a supervisor signal with logic still functional.

* M12 presets Q on any comparator fault or low POWER_OK. A qualified rising BR_CLEAR edge can clear Q while healthy. BRANCH_TRIP combines comparator faults directly with Q.
* M13 clears CLK_HELD on BR_CLEAR or loss of POWER_OK. Each rising PWM_REQ samples CLK_OK AND HARD_OK. CK_LOST requires CLK_BAD AND CLK_HELD. FAST_PLUS combines FAST_TRIP, BRANCH_TRIP, CK_LOST and INPUT_LOSS.
* [Six paired sequences](sequences.csv) exercise 40 ordered logic steps. The RMS event and rail indication remain stored by M12. Clock loss persists through a falling request but can disappear on relock or on a **second request while CLK_OK is low**. INPUT_LOSS can also disappear when its source recovers. A stuck clear with a new fault leaves the guard tripped. The deliberately adverse second request is a counterexample to assuming a permanent clock-loss latch on M13.

Keep external U612 fault storage and U617 hardware inhibition mandatory. Check actual setup, hold, async release, pulse widths, rearm exclusion, oscillating supervisors, missing supplies, fault races and gate removal timing. U630 reset qualification, U635 relay driver and U636 isolation proof remain unresolved and offboard. K501, fuse coordination, M14 loss detection, M18 clock qualification and independent shutdown are outside this pair. The truth tables cannot qualify analog operation, clock timing, fault energy, powered startup or removal.

## Reproduction

Open each project in its own KiCad window with the local library tables and standard KiCad 9 footprints. On Debian with KiCad 9 CLI, Python pcbnew bindings, standard footprint and project template packages and a C++17 compiler, run from this directory.

```sh
/usr/bin/python3 verify.py
```

The verification command runs ERC, DRC with all-track and schematic parity checks, exports temporary netlists and refreshes the CSV and JSON evidence. To regenerate both native projects from the integrated source, the following commands overwrite their generated files. Preserve any hand edits first.

```sh
/usr/bin/python3 build.py
/usr/bin/python3 build.py --interlock
/usr/bin/python3 verify.py
```

[build.py](build.py) places standard footprints and fills zones. [schematic.py](schematic.py) emits matching local symbols and schematics. [route.cpp](route.cpp) is a fixed-grid routing helper restricted to these placements and planes. [verify.py](verify.py) reads the actual exported netlists and saved copper independently of the generator. All checks retain the native rule severities and use no DRC exclusions.
