# Direct inverter signal carrier

[Native KiCad board](Inverter.kicad_pcb) · [Project](Inverter.kicad_pro) · [Occupied STEP](Inverter.step) · [Schematic](../../electronics/Inverter/Inverter.kicad_sch) · [HOLD](../../docs/Signoff.csv)

![Contact side of the populated carrier](Carrier.png)

One 73 × 28 mm carrier places U9122 and four resistors behind the load-end panel. The main positive goes directly through F2101 to the intact NTS-450-148GFCI. The main negative stays on a continuous cable. Only the small P2 target spur touches the board. Both factory GFCI sockets are accessible. No AC conductor enters the kit harness. The fixed frame bond stays on the bed. A broken RC conductor can **permit** AC with the rear rocker on. Loss of S3 cannot prove a dead outlet. See the [C4 safety review](../../electronics/Inverter/Safety.md) and [installer obligations](../../docs/User-Manual.md#before-installation).

## Package correction and layout checks

The [Panasonic GE DIP4 1 Form B catalog](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8522/semi_eng_ge1b_aqy41_e.pdf), ASCTB128E 202601, printed p.5, shows the **top** land pattern. Rotate that drawing so pin 1 is at upper left. The generic 9.53 mm row spacing puts each pad centre 0.615 mm too far out. The released manufacturer drawing specifies centres 8.30 mm apart across the package, 2.54 along each side, 1.90 × 1.50 lands and ±0.1 pattern tolerance. The [corrected footprint](../../electronics/Inverter/C4.pretty/AQY412EHAX.kicad_mod) retains 1 LOAD_EN, 2 LOAD_RET, 3 RC2, 4 RC1. Check pin 1 against the dot at the LED side before assembly. The printed model and population are unchanged.

[check.py](check.py) compares every surviving schematic reference and pin with `7abdb79`. The allowed changes are the U9122 land correction, the [factory output revision](../../electronics/Inverter/README.md#schematic-freeze) and the bed ring specification. The mating register matches the freeze. The carrier matches the routed board at `87eea9f` byte for byte after enlarging 22 printed labels and five visible designators to 1.0 mm high with 0.16 mm strokes and widening eight resistor outlines from 0.12 to 0.15 mm. Copper, contacts, drills, placement, text anchors and the occupied STEP remain unchanged. The checker exports fresh KiCad XML and reconstructs the nodes from carrier pads and [field connections](Harness.csv). All 55 schematic pins are represented, including ten unused positions and two named factory outputs with no wire.

Sixteen adverse cases cover unwanted P1 connections at five locations, loss of the RC pair or either mating path, missing, duplicate or misrouted earth connections, wrong bond gauge or length and an added AC plug. For each routing pass the checker puts a copy of the active schematic next to the board in a disposable directory and runs KiCad DRC with native schematic parity, all severities and all track errors. The project enables all 57 KiCad 9.0.2 DRC categories including five normally ignored checks. Saving a board must preserve the rule file. No DRC exclusions apply. The [JLCPCB legend rules](https://jlcpcb.com/capabilities/pcb-capabilities) specify 1.0 mm type, 0.15 mm strokes and 0.15 mm from pads. The earlier board produced 27 text-height findings at 0.84–0.94 mm with these limits. A separate Gerber aperture check found eight decorative strokes below the minimum, outside the text check. The table below uses the final legends on every pass.

[Resistor_SMD.pretty](Resistor_SMD.pretty) contains two local copies of the [KiCad library](https://gitlab.com/kicad/libraries/kicad-footprints), Debian kicad-footprints 9.0.2-1, copyright 2025 KiCad Community, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the [KiCad exception](https://www.kicad.org/libraries/license/). Only the two front legend lines per footprint change. The checker compares the complete library files to stock.

| [Replayed iteration](Iterations.csv) | Planar tracks | Vias | CAN pair, each | Clock pair, each | RC pair, each | DRC / open / parity |
|---|---:|---:|---:|---:|---:|---:|
| Complete fanout | 146.792 mm | 2 | 9.399 | 9.606 | 6.799 | 0 / 0 / 0 |
| Move terminations and contact closer to wire entry | 129.292 mm | 2 | 7.899 | 8.106 | 6.799 | 0 / 0 / 0 |
| Move RC lands inward, radius corners and label groups | 126.292 mm | 2 | 7.899 | 8.106 | 5.299 | 0 / 0 / 0 |

The only vias connect the two rear targets. No plane crosses the contact barrier. Copper is separated by 6.40 nominal between LED-side and RC-side pad edges, before etch, mask and solder variation. That gap and the device isolation rating alone cannot qualify the installed insulation. Recheck body tolerances, air paths, contaminants, loom slack, plate and hardware. Matching trace lengths does not qualify assembled transmission lines. Test CAN, clock and contact intermittency at the actual cable lengths.

## Installation handoff

[Assembly.csv](Assembly.csv) lists front-view courtyard extents and clearance heights. [Terminals.csv](Terminals.csv) gives pad centres and sizes in that same frame. For a STEP point (x,y,z), install at (−z−0.04, 169−y, 84−x) relative to S01 A in [Interface](../Interface.md). The 0.04 term makes the rear target copper flush. J9191 faces Y172 Z66 and J9192 faces Y172 Z78. Both face dielectric blanks on S01. Mask the plate, capture the perimeter and recess the four M2.5 seats. Keep all screws off the contact plane. The fourth-hole pattern is asymmetric to clear J9192. Verify no reversal, tool access and latch removal before accepting the panel.

W1…W11 exit the low-v edge through an insulated comb. The pins read C4 C3 C2 C1, P2, S1 S2, ST S8, S4 S3 in the KiCad front view. ST is S9150.12. W12 and W13 exit toward +u into a separate RC retainer and terminate at J402.1/.2. W1–W13 are physical lands excluded from procurement and placement. The 2.0 × 3.6 single-wire lands take no paste. Use the [individual strip dimensions](../Load/ControlStock.csv) and [forming trials](../Load/Wiring.md#end-preparation). Check strand capture, independent strain relief, pull, vibration and absence of motion at every fillet. Keep ≥6 jacket diameters at each static bend.

**W8 exception.** J9106.S7 through S90007, S90008 and S9150 to W8 uses four 20 AWG wires. S8 and the other board wires remain 24 AWG. The common `Wire_24AWG` footprint name describes the original estimate. Qualify the larger formed toe on the unchanged W8 land before accepting this fit. W5 uses an insulated window tap on continuous DCN. Never add a second lead to a single-contact crimp or route power through the P2 target.

### Fitted wire lengths

[Harness.csv](Harness.csv) reconciles the 19 [DC and control wires](../Load/ControlStock.csv) and one [frame bond](../Load/Bond.csv) with the electrical pin map. The three zero-length rows represent the J402 pair mating to the appliance and the factory PE-to-FG continuity assumption. Verify both factory earth contacts to FG. One fixed green/yellow wire joins FG directly to the TE 130191 ring at PE90001 on bed seat LD-135. No neutral, P2 or clock return bond is added.

| Wire group | Pieces | Fitted total, mm | Trial blanks, mm |
|---|---:|---:|---:|
| 10 AWG DC loop | 3 | 962.3439 | 1,000 |
| 20 AWG switch chain | 4 | 678.3207 | 729 |
| 24 AWG board leads | 12 | 2,213.7352 | 2,364 |
| 12 AWG frame bond | 1 | 150.0937 | 163 |

Use AWG, Fitted_mm and TrialBlank_mm for fit review. FrozenAWG and Allowance_mm retain the earlier estimates. Fourteen of the 19 original lengths fall short of the fitted route and 18 fall short of the trial blank. The four rolling conductors use one piece each across both poses. Trim surplus belongs in the fixture. Check bend gauges, terminals, strain relief and travel before confirming any cut.

At the [nominal 20 °C wire resistance](../Load/Wiring.md#wire-only-loss-screen) of 3.6309 mΩ and [copper coefficient](../../verification/distributed/fit/Joints.md#failures-retained-for-review) of 0.00393/K, the DC loop gives 4.558 mΩ at 85 °C. This is 0.947 W at 14.41 A RMS and 1.398 W at the earlier [17.511 A stress point](../../verification/distributed/fit/Paths.csv). These are conditional wire losses before joints, contacts and devices. At 85 °C, a 24 mm total board LED path at 0.40 × 0.035 mm gives 0.39 mV in copper for the [10.48 mA trial](../../electronics/Inverter/Power.md#command-and-loop-currents). A ground fault on the P2 probe lead would bypass these assumptions. Guard that spur and assess short duty and interruption before access.

F2101 and its holder remain [fit gauges pending electrical selection](../../electronics/Inverter/Power.md#dc-current-and-fuse). Terminal clearances, installation protection, grounding and OEM acceptance remain open. This board clears none of those holds.

## DFM and reproduction

Two-layer, nominal 1.6 mm finished FR-4, 35 µm outer copper target, green mask, white legend and flat ENIG target finish. Four Ø2.70 non-plated holes, two tented Ø0.35 plated vias with Ø0.80 lands, R1.5 corners. Request board outline ±0.2, hole position ±0.1 and finished NPTH ±0.1 for fit review. Require the actual supplier stack and tolerances before accepting the screw and target stack. The wire faces and both Ø2.30 rear lands must be paste-free. The scratch CAM check compares placement side, rotation and centres for the five fitted parts, all 27 IPC-D-356 pad nets, both drill sets and 12 paste flashes. The common package owns final Gerbers, independent viewer checks and panelization.

Run from the repository root with KiCad 9.0.2 and Debian FreeCAD 1.0. The checks never drive hardware.

~~~sh
python3 -B electronics/Inverter/check.py --check
python3 -B verification/distributed/review/inverter.py
/usr/bin/python3 -B physical/Inverter/check.py --check
/usr/bin/python3 -B physical/Inverter/shapes.py
~~~

Use `check.py --write` in this directory to refresh board and schedules after an intentional placement edit. The package models in [Shapes](Shapes) are nominal geometry with simplified terminal bends. Rebuild them with `shapes.py --write`. Re-export the assembled STEP and review render from the repository root.

~~~sh
p=physical/Inverter/Inverter.kicad_pcb
kicad-cli pcb export step --force --no-dnp --drill-origin --include-pads --include-tracks -o physical/Inverter/Inverter.step "$p"
kicad-cli pcb render --width 1600 --height 690 --zoom 1.88 --background transparent --quality high --side top -o physical/Inverter/Carrier.png "$p"
~~~
