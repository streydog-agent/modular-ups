# Clock distribution and coded operating cap

**Review only. Keep unpowered. No fabrication, ordering or assembly release.** These four KiCad 9 projects implement portions of [S18 and M18](../../l32/clock/README.md) and [H04](../../l32/electrical/source/interfaces.py) for the retained 10 A average battery input baseline. No battery or inverter current passes through these boards. Issues [#16](https://github.com/streydog-agent/modular-ups/issues/16), [#20](https://github.com/streydog-agent/modular-ups/issues/20) and [#23](https://github.com/streydog-agent/modular-ups/issues/23) remain open.

| Project | Placement and size | Routed scope | External work |
|---|---|---|---|
| [ClockHead](ClockHead.kicad_pro) | One in head, 77 × 40 mm | X3801 10 MHz CMOS oscillator, U3805 decade divider, U3801 isolated transmitter, near clock termination, reset pull-up and bypass | F3801, D3801, U3802, U3803, R3802, TP3801, U3804, protected supplies and sequencing |
| [ClockTap](ClockTap.kicad_pro) | One per source, 68 × 16 mm | J1801 to J1802 direct through path, U1801 isolated receiver, local clock output | Phase engine, 100 MHz oscillator, enrollment, watchdog, return signature, permit and trip circuits |
| [ClockTail](ClockTail.kicad_pro) | One in operating end cap, 15 × 19 mm | R1803 floating far-end clock load | Two contacts in clock sidecar J1803 |
| [Service](Service.kicad_pro) | Same operating end cap, 54 × 36 mm | H04 CAN termination, inline TP1301, isolated HEALTH and DOCK resistance codes | Insulated J107 insert, independent loop sources and monitors, head-end CAN termination |

A three-source chain uses six boards from these four designs. Both tail cards move together to the last source when extending the chain. Blank storage covers omit both. Chain changes require isolation, verified discharge, cold enrollment and a fresh position check. Battery loss during operation never changes the programmed offsets.

## Hardware boundaries

All entries below are local pad numbers on **wire lands**. Transceiver and counter packages have physical pin numbers. The seam aliases refer to off-board contacts. The first pad of each wire group is square. Confirm keying, polarity, insulation, harness twists, strain relief and fit against approved connector drawings before release.

| Pads in numerical order | Interface |
|---|---|
| J3804.1–3 | Regulated CLK3_H 3.3 V, HEAD_RET, active-high CLK_RST from external POR. R3803 pulls high on an open reset wire. |
| J3805.1–2 | Already isolated, current-limited CLK5_ISO 5 V and CLK_R_ISO return. No raw battery connection. |
| J3801 / J1801 / J1802.1–4 | Floating 5 V, CLK_A, CLK_B, floating return. J3801 to first J1801, then J1802 to next J1801. Keep CLK_R_ISO separate from chassis, CAN, HEAD_RET, AUX_R, PGND and instrumentation grounds. |
| J1805.1–3 | Local V3V3, CLK_RX output and PGND for this station only. This output cannot enable a converter. |
| J1806.1–2 | Map to J1803.2 A and J1803.3 B. Contacts 1 and 4 stay physically vacant. |
| J1301.1–2 | J107 S1 CANH and S2 CANL. R1301 terminates the far end. H03 R1201 terminates the head. TP1301 is for isolated cold continuity review only. |
| J1302.1–2 | J107 S7 HEALTH_F_B and S8 HEALTH_R. |
| J1303.1–2 | J107 S9 DOCK_F_B and S10 DOCK_R. No common return with HEALTH. |

J107 P1–P4, S3–S6 and S11–S12 have **no copper** on Service. No RUN loopback, clock connection, bus takeoff or earth bond. Wire lands target 0.15 mm² pigtails with nominal 0.5 mm conductor, 0.7 mm finished holes and 4 mm pitch. Check actual strand bundle, plating and solder access.

## Pin and routing review

* [pins.csv](pins.csv) compares exported schematic nodes with [intended_nets.csv](../../l32/electrical/intended_nets.csv). U3805 is remapped by function from the logical L3.2 block. Physical CP0A.1 → Q0A.3 → CP1A.4 → Q3A.7 → CP1B.12 → Q3B.9 → CP0B.15 → Q0B.13 gives divisors 2, 5, 5, 2. Pins 2 and 14 reset together. Pins 16 and 8 are supply and ground. Verify falling-edge timing, reset recovery and 3.3 V speed across temperature against the selected [74HC390D](https://assets.nexperia.com/documents/data-sheet/74HC_HCT390.pdf). The ideal count check produces 100 kHz with 5 µs half-periods. Select and qualify an ASE-family 3.3 V CMOS 10 MHz variant meeting the full ±50 ppm allowance.
* [TI ISO1450DW](https://www.ti.com/lit/ds/symlink/iso1450.pdf) SLLSF22I Fig. 5-2 maps A/B to 12/13 and the returns to 2, 8 and 9, 15. Pins 4 and 5 are high on the head and low on every tap. Only the head drives. The 100 nF capacitors run directly to VCC1/GND1 and VCC2/GND2 on the front. C3806 adds 10 µF nominal TX bulk per §9.3. Verify MLCC voltage rating, effective capacitance, temperature and inrush. Select 120 Ω, 1%, 0.5 W end loads in 2010 with thermal derating. Even 5.5 V continuous across 118.8 Ω dissipates 255 mW. A wiring fault can greatly exceed this.
* Head and Tap have four layers per §9.4. Front signals, split return, split supply and rear reset occupy a provisional 1.6 mm stack with 35 µm copper, 0.22 mm outer dielectrics and 1.02 mm core. All timing traces stay on the front. The clock pair is 0.25 mm wide and 0.50 mm apart in parallel sections. A coupled-microstrip estimate at relative permittivity 4.2 gives about 120 Ω differential, varying from 114 to 124 Ω for 0.20–0.24 mm dielectric. The estimate omits mask, etch, pads and transitions. Require a field solution, fabricator stack and measured impedance.
* Each isolator has a 7 mm copper keepout on all four layers. Measured minimum pad-to-pad horizontal separation across domains is 7.25 mm and plane edges are 8 mm apart. These dimensions alone confer no insulation classification. The Tap branch measures 9.131 mm from incoming land center to IC pad center, within the 10 mm PCB target. Verify the complete path including terminations and harness.
* Both passive cards use two layers and only front tracks. Review [parts.csv](parts.csv) for placements, [routes.csv](routes.csv) for individual track segments and [verification.txt](verification.txt) for count and clearance checks. Power-output types on incoming supply lands model the external source for ERC. They confer no validation of that source.

## Offline loading and fault screens

[screen.py](screen.py) reports assumptions separately from KiCad checks. All results are conditional.

| Chain | Estimated 5 V load | Nominal capacitance | Last tap at low supply | Largest terminated crossing span |
|---|---:|---:|---:|---:|
| Three | 175.5 mA | 14.4 µF | 4.745 V | 6.10 ns |
| Sixteen | 234.0 mA | 28.7 µF | 4.629 V | 42.48 ns |

[rails.csv](rails.csv) extends the [L3.2 timing assumptions](../../l32/clock/timing.py) with a provisional 0.17 Ω/m per conductor and 50 mΩ per seam per pole. Values above assume 288 mm per segment and 4.75 V at the head. The 162 mA transmitter is local. Each receiver adds 4.5 mA. A hypothetical 300 mA limit leaves 66 mA at sixteen stations, giving roughly 2.17 ms to charge 28.7 µF to 5 V if the full load is already drawn. No credit for startup, thermal margin or short clearing.

[edges.csv](edges.csv) contains 216 differential transmission-line cases. Equal 108, 180 or 288 mm segments at 180 mm/ns connect one transmitter, 3 or 16 taps and a tail. Each lossless section uses 108, 120 or 132 Ω. A ±5 V Thevenin source has a 4.7 ns 10–90% edge and 19 or 74 Ω source resistance, chosen as sensitivity points near the typical and lower 54 Ω loaded swing in TI §§6.9 and 6.13. The head has 8 pF plus 120 Ω. Each receiver has a 96 kΩ approximation and 4, 12 or 24 pF lumped loading. The tail has 3 pF and either 120 Ω or an open. The solver propagates incident waves, integrates the local shunt RC at 25 ps steps and reflects the remaining voltage. Three cross-checks at 12.5 ps changed spans by under 0.1 ns.

The span runs from the earliest −200 mV crossing to the last +200 mV crossing across receivers on one rising edge. This conservative comparison band differs from the actual receiver thresholds. **At sixteen stations, 48 of 54 terminated cases exceeded the preliminary 15 ns line allocation and six exceeded even the combined 35 ns line and signal-integrity allowance.** No terminated three-station case exceeded 15 ns. Five open-tail cases crossed back below −200 mV after reaching +200 mV. Keep expansion on hold. Measure actual cable delay, receiver capacitance, far-end waveform, termination continuity, loss response and gate phase before relying on cancellation. The model lacks device clamps, line loss, PCB discontinuities, common-mode effects and measured drivers. Its overshoots flag sensitivity and cannot set component ratings.

[codes.csv](codes.csv) checks the H04 provisional windows with ±2% current, ±1% code resistors, ±1% measurement gain, ±20 mV offset and 0–5 Ω loop resistance. HEALTH at 2 mA into 2.20 kΩ yields 4.206–4.609 V against 4.1–4.7 V. DOCK at 1 mA into 3.32 kΩ yields 3.169–3.480 V against 3.1–3.55 V. Nominal resistor losses are 8.8 mW for HEALTH and 3.32 mW for DOCK. Shorts, swapped resistors and two identical parallel codes fall outside these windows under the assumptions. Verify source compliance, opens, rail saturation, EMC, leakage, cross-shorts and comparator tolerances. Codes alone cannot prove lock, continuity under load or roster.

## Packaging and next steps

In millimetres, let u and v run right and down from each KiCad top-left corner at (100, 70). Front copper is t = 0 with the substrate extending to −1.6.

| Board | L3.2 module-local coordinates X, Y, Z |
|---|---|
| ClockHead | −51 + v, 46 + u, 10.7 + t |
| ClockTap | 9 + u, 122 − v, 89.6 + t |
| ClockTail | 7.7 + t, 17 + u, 50 − v |
| Service | 7.6 + t, 60 + u, 72 − v |

The Tap occupies 16 mm of the original 24 mm depth to leave room beside the boost power board. The left area preserves routing space. The proposed TQ100 phase engine still requires a placement and package decision. The head's 4.6 mm nominal envelope leaves only about 0.3 mm after laminate and a 2.7 mm body. Solder tails, mounting, harness exit and clearances remain unresolved. Do not assume the isolated supply fits this volume.

Use KiCad 9 with its stock footprints, Python bindings and the local symbol table. From this directory, run the commands below. The first regenerates the projects and replaces manual edits. For checks alone, use the last two. Board object UUIDs can change on regeneration.

```sh
/usr/bin/python3 -B board.py
/usr/bin/python3 -B verify.py
/usr/bin/python3 -B screen.py
```

No ERC or DRC exclusions are required. Review the exact ordering codes, all package drawings, contact ratings, production rules, ESD protection, assembly geometry, live-fault performance and independent shutdown before any release.
