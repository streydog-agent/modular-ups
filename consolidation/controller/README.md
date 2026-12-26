# Supervisor R0

**Offline electrical and packaging candidate. HOLD.** No order, fabrication, assembly, target connection, programming or energy release. The arrangement is a concurrent investigation for #59–61 under [the stage decisions](../../engineering/Signoff.csv). It does not displace the installed design or supply signatures for the independent #19 and #20 gates.

[Architecture](../../studies/controller-architecture/README.md) · [KiCad project](Supervisor.kicad_pro) · [Searchable schematic](Supervisor.pdf) · [Two-page assembly locator](Locator.pdf) · [Board STEP](Supervisor.step) · [External contact schematic](boundaries/Field.pdf) · [Review and tests](Review.md)

## What to inspect

| Artifact | Scope |
|---|---|
| [Supervisor.kicad_sch](Supervisor.kicad_sch), [Supervisor.kicad_pcb](Supervisor.kicad_pcb), [Supervisor.xml](Supervisor.xml) | One head supervisor. All six copper layers, signal vias, split supplies, actual logic and local package libraries. See [pin register](Pins.csv), [routing inventory](Lengths.csv) and [check results](Checks.csv). |
| [Parts.csv](Parts.csv) and [population files](variants/) | 224 locations including 191 fitted components, 10 omitted links, 19 terminal footprints and four holes. Estimated fitted components USD 80.15 before PCB, ClockHead, assembly, external devices, fixtures, freight or tax. No inventory or quote check. |
| [Field.kicad_pro](boundaries/Field.kicad_pro), [Components.csv](boundaries/Components.csv) and [Nodes.csv](boundaries/Nodes.csv) | Separate 154-symbol, 500-pin contact and component study. Every symbol excluded from automatic PCB transfer. `UNSELECTED` includes devices awaiting qualified fault or installation data. Temporary port definitions for incomplete assemblies are not order lines. |
| [ClockHead front ECO](../head/README.md) | Separate timing distributor. The standalone installed ClockHead is not part of this option. Keep the nine front joints, carrier, wall passages and separate floating supply. The ECO leaves the original source PCB count unchanged. |
| [Housing](../../housings/controller/README.md) and [interference results](Fit.csv) | Replaces the supervisor proxy with the reopened STEP and checks the same assembly. [Access.csv](Access.csv) records individual wire departures, test probes and tools. |

One compact set requires one Supervisor and one front-entry ClockHead. It also contains six other source PCBs across three stations and a separate coded-tail timing termination. In the routed subset this changes eight boards to nine, counting the ECO in place of the old ClockHead. The six-can carrier, retained bias, brake implementation, guardian channels, user panel and isolated inverter codec still need packaging and board or bought-module decisions. Field is a schematic only and does not count as another routed PCB.

Instrument, compact and expansion share the inhibited Supervisor population for comparison. [Instrument](variants/Instrument.csv) includes no bank, power stage, chain, inverter or field harness. [Compact](variants/Compact.csv) uses the six-can study and insulating cold link blank. [Expansion](variants/Expansion.csv) additionally requires separately guarded 14-can hardware and the different appliance. The per-variant node tables retain pads on absent parts for inspection. DNP means neither purchased nor installed. Never add the three population tables together. An `OMIT` in the field schedule wins over a shared footprint. No S03, battery starter or 450 W dispatch setting.

## Connections

Use the [terminal map](../../studies/controller-architecture/Ports.csv) for front solder joints or pogo positions. Pins are numbered from the rectangular pad. Normalize all signal names by assembly. A `J` here denotes integral lands rather than a purchased connector. [Mating.csv](../../studies/controller-architecture/Mating.csv) defines the external contact roles. The full cable drawing, conductor protection, isolation, shielding, release sequence and restraint belong to #23 and #70.

| Terminal | Connection contract |
|---|---|
| J2201 | Six 1.0 mm pogo pads at 1.8 mm pitch. Target 3.3 V sense, SWDIO, HEAD_RET, SWCLK, NRST, HEAD_RET. No VBUS. A future isolated fixture needs short detection, contact verification, inhibited outputs and readback. |
| J2204 and J2205 | Retained external isolated HEAD_5V and return enter at J2204. TPS7A2033 makes HEAD_3V3. J2205 maps 1:1 to J3804, with HEAD_3V3 renamed CLK3_H, HEAD_RET unchanged and active-high reset from U2207. Power J3805 only through the independent S18 floating branch. |
| J2208 and J2601 | I²C display, three series-limited status LEDs and selector keys. Two dry NO functions at J2601.1–2 and 3–4 are manual reset and start. The second selector needs a distinct contact for START, or an independently reviewed front-panel change. Pins 6–9 require positive head temperature, lock, key-return and seating proof. |
| J2607 and J2608 | Each four-way group has a separate 5 V input, negative pair conductor, positive conductor and its own isolated return. Connect only pins 2 and 3 to the matching J106 signal contacts. Preserve polarity at the first module. |
| J2209 | CAN_HEAD, CANH, CANL, AUX_R. Only H/L reach J106 S1/S2. The 120 Ω R1201 and tail termination give 60 Ω nominal when assembled. P4-loss protection is an external requirement. |
| J3101 and J3102 | Separate test feed and NC E-stop return, HEAD_RET, FIELD permissive, EDM open proof, floating loop result, local contact feed and BANK_OK or PROFILE_OK. The LM334 loops terminate at Field.J5101 and J5121. Route optocoupler outputs here. Never tie either floating return to HEAD_RET. |
| J3111 and J3112 | Each 3.3 V interface carries a return, DC cut request, AC permit request, returned carrier proof, two application outputs and independent readiness. J3111 uses dump release, run-feed enable and FEED_OK. J3112 uses precharge, main and INV_OK. Isolated secondary drivers, mirrored contacts, interlocking and fast interruption remain external. |
| J2401 | Encoded limit command, independent measured echo, isolated inverter proof and local return. No raw J404, J403 or power waveform may reach this header. The translation codec and qualified line monitor remain open. |
| J2101 and J2104 | Isolated 5 V and BUS_RET power the U2110 meter LDO. Two separately fused voltage taps enter J2104. The divided pads and INA inputs require guarded wiring rated for full fault voltage. |
| J2120, J2121, J2122 | Negative then positive Kelvin taps from R2101, R2102 and R2501. No force conductor on Supervisor. Confirm IN− on INA pin 1, IN+ on pin 8 and the actual source and load signs with inhibited isolated stimuli. |
| J2105 | BUS_OK, SUM_OK and BUS_RET. External high-impedance monitoring only. Local brake triggering must remain independent of this output and the MCU. |

## Firmware contract

Use [MCU.csv](../../studies/controller-architecture/MCU.csv). U2202 is STM32G474RET6, LQFP64, with PG10 retained as NRST, external 8 MHz CMOS HSE in bypass mode and a low BOOT0. Verify all option bytes before any future programming decision. U2206 monitors the rail. Keep watchdog and carrier functions separate.

- PA11/PA12, AF9, FDCAN1 RX/TX. Honor the [v4 field schedule](../../l32/electrical/can_v4.csv), 16-entry command, cold identity and independent stale-data checks. Never infer physical order from bus discovery.
- PA4 controls ADC CS_N. PA5, PA6, PA7 use AF5 SPI1 SCK, MISO, MOSI. Mode 0, 500 kbit/s study, 12 bits, sequential CH0 through CH3 for V_BUS, I_SRC, I_LOAD and I_AUX. Use the measured reference. The nominal conversion is `code × Vref / 4096`. Multiply CH0 volts by 20.06. Subtract half the actual INA rail from the other channels and divide by 0.010 V/A for CH1 and CH2 or 0.250 V/A for CH3. Reject stale, clipped, incoherent or uncalibrated samples.
- Target 2 kHz readback and 1 kHz dispatch. Validate anti-aliasing, 120 Hz filtering and 1–2 ms total delay envelope against [the outer-loop study](../../studies/outer-loop/). No valid gain table or slew limit is issued.
- PA0 TIM2_CH1 AF1 and PA1 TIM5_CH2 AF2 propose separate 2 kHz and 3 kHz pulses. PC0/PC1 strobe the missing-edge detectors independently. Disable permission at boot or failure. Do not allow autonomous PWM hardware to substitute for proof of task progress.
- PB6 and PB7 AF4 provide I²C1. PA13/PA14 are reserved for SWD. Preserve the service reset path. Record readback, option bytes, serial, software hash and calibration identity before any future controlled image is accepted.

## Stack, placement and access

The board is 60 × 112 mm. All placed devices are on F.Cu. Coordinates `KiCad_u,KiCad_v` in the parts table subtract (100,50) mm from KiCad positions. Installed `X_mm,Y_mm` use (60−u,v) relative to cabinet corner (−70,45). The STEP user origin is 100x50mm. Rotate the exported solid 180° about Z, then translate by (−10,45,88) mm. This preserves pin-1 handedness. The maximum modeled package Z is 92.315 mm. The nominal local cable departure sweep reaches 93.765 mm under the lid at Z = 99 mm. Worst-case cable routing, service bends, terminations and fastener stack tolerances remain unproven.

| Layer | Use | Copper | Dielectric below |
|---|---|---|---|
| F.Cu | Components and escape routing | 35 µm | 0.140 mm |
| In1.Cu | Five return islands | 18 µm | 0.190 mm |
| In2.Cu | Signals | 18 µm | 0.798 mm |
| In3.Cu | Signals | 18 µm | 0.190 mm |
| In4.Cu | Five supply islands | 18 µm | 0.140 mm |
| B.Cu | Signals | 35 µm | — |

Nominal 1.60 mm FR4, relative permittivity 4.2, loss tangent 0.02. A process stack, reference-plane continuity, return stitching, impedance, mask registration and coupons need supplier review. The 0.125 mm tracks and spacing, 0.45/0.20 mm through-vias and 0.5 mm edge rule apply to this exploration. The two 5 mm transverse keepouts and two 2 mm longitudinal separators repeat on all copper layers. No insulation rating follows. The high-side input sense spacing must be independently checked for the actual rated voltage, environment and material. Via-in-pad is avoided by the router. No thermal relief for high-current straps is implied because all force paths are external.

## Reproduction

Use KiCad CLI and Python bindings 9.0.2, matching KiCad footprints and STM32G4 symbol library, GNU C++17, Python 3.13, ReportLab, DejaVu Sans and FreeCAD Python under `/usr/lib/freecad/lib`. From this directory run `bash rebuild.sh`. It regenerates both native projects, symbols, local models, reports and the STEP fit against the existing M01 housing. Rerun the separate enclosure generator after changing placements or component labels. KiCad UUIDs, neutral export internals and timestamps can change. Compare topology, values, layers, counts and checks. For a shorter audit, run `/usr/bin/python3 -B verify.py` and `/usr/bin/python3 -B ../../studies/controller-architecture/audit.py`.

The [package library](Supervisor.pretty/) adapts KiCad Community 2025 footprints by attaching local clearance models. Stock footprints retain [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/). The custom wire lands, holes, [STEP envelopes](Models/) and study symbols are generated locally. Every 3D body is a placement proxy. Neither lead geometry nor manufacturer tolerance is certified.
