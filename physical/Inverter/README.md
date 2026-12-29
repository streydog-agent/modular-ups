# Direct inverter signal carrier

[Native KiCad board](Inverter.kicad_pcb) · [Project](Inverter.kicad_pro) · [Occupied STEP](Inverter.step) · [Schematic](../../electronics/Inverter/Inverter.kicad_sch) · [HOLD](../../docs/Signoff.csv)

![Contact side of the populated carrier](Carrier.png)

One 73 × 28 mm carrier places U9122 and four resistors behind the load-end panel. The main positive goes directly through F2101 to the intact NTS-450-148GFCI. The main negative stays on a continuous cable. Only the small P2 target spur touches the board. Mains, breaker and protective earth stay in the separate protected cord assembly. The [C4 safety review](../../electronics/Inverter/Safety.md) applies. A broken RC conductor can **permit** AC with the factory switch on. Loss of S3 cannot prove a dead outlet.

## Package correction and layout checks

The [Panasonic GE DIP4 1 Form B catalog](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8522/semi_eng_ge1b_aqy41_e.pdf), ASCTB128E 202601, printed p.5, shows the **top** land pattern. Rotate that drawing so pin 1 is at upper left. The generic 9.53 mm row spacing puts each pad centre 0.615 mm too far out. The released manufacturer drawing specifies centres 8.30 mm apart across the package, 2.54 along each side, 1.90 × 1.50 lands and ±0.1 pattern tolerance. The [corrected footprint](../../electronics/Inverter/C4.pretty/AQY412EHAX.kicad_mod) retains 1 LOAD_EN, 2 LOAD_RET, 3 RC2, 4 RC1. Check pin 1 against the dot at the LED side before assembly. The printed model and population are unchanged.

[check.py](check.py) verifies the bytes of the original schematic, BOM and pin table at 7abdb79 after reversing that one footprint-name substitution. The end mating register must remain identical. It exports fresh KiCad XML and reconstructs each node from carrier pads and [field connections](Harness.csv). All 67 schematic pins are represented, including ten no-connects. Seven fault injections cover an improper P1 connection at each of five locations, a lost RC pair and a lost protective bond. For each routing pass the checker puts a copy of the live schematic next to the board in a disposable checkout, then runs KiCad DRC with native schematic parity, all severities and all track errors. No DRC exclusions apply.

| [Replayed iteration](Iterations.csv) | Planar tracks | Vias | CAN pair, each | Clock pair, each | RC pair, each | DRC / open / parity |
|---|---:|---:|---:|---:|---:|---:|
| Complete fanout | 146.792 mm | 2 | 9.399 | 9.606 | 6.799 | 0 / 0 / 0 |
| Move terminations and contact closer to wire entry | 129.292 mm | 2 | 7.899 | 8.106 | 6.799 | 0 / 0 / 0 |
| Move RC lands inward, radius corners and label groups | 126.292 mm | 2 | 7.899 | 8.106 | 5.299 | 0 / 0 / 0 |

The only vias connect the two rear targets. No plane crosses the contact barrier. Copper is separated by 6.40 nominal between LED-side and RC-side pad edges, before etch, mask and solder variation. That gap and the device isolation rating alone cannot qualify the installed insulation. Recheck body tolerances, air paths, contaminants, loom slack, plate and hardware. Matching trace lengths does not qualify assembled transmission lines. Test CAN, clock and contact intermittency at the actual cable lengths.

## Installation handoff

[Assembly.csv](Assembly.csv) lists front-view courtyard extents and clearance heights. [Terminals.csv](Terminals.csv) gives pad centres and sizes in that same frame. For a STEP point (x,y,z), install at (−z−0.04, 169−y, 84−x) relative to S01 A in [Interface](../Interface.md). The 0.04 term makes the rear target copper flush. J9191 faces Y172 Z66 and J9192 faces Y172 Z78. Both face dielectric blanks on S01. Mask the plate, capture the perimeter and recess the four M2.5 seats. Keep all screws off the contact plane. The fourth-hole pattern is asymmetric to clear J9192. Verify no reversal, tool access and latch removal before accepting the panel.

* W1…W11 exit the low-v edge through an insulated comb. The pins read C4 C3 C2 C1, P2, S1 S2, ST S8, S4 S3 in the KiCad front view. ST is S9150.12. W12 and W13 exit toward +u into a separate RC retainer and terminate at J402.1/.2. The 2.0 × 3.6 single-wire lands are hand-soldered, no paste. Trial 2.5 ±0.3 strip, no exposed strands beyond the land, independent strain relief before soldering, ≥6 jacket diameters at each static bend. Check pull, vibration and absence of motion at every fillet. **No 24 AWG run is a power return.** W5 terminates on a separate insulated tap. Never add a second lead to a single-contact crimp.
* [Harness.csv](Harness.csv) gives board terminals, chassis connections, mating contacts and preliminary stock allowances. W1–W13 are physical lands excluded from procurement and placement. W90001 is the single continuous cord earth. The PE rows partition that conductor and its bond, without an interrupting device. Keep the other factory outlet blanked, GFCI test and reset accessible and PE independent of P2, C4 and neutral. Confirm all boots, clamps, cable lengths and bend gauges against both final poses. Do not treat these allowances as cut tickets.
* At 85 °C, using the [copper model](../../verification/distributed/fit/Joints.md#failures-retained-for-review) of 0.017241 Ω mm²/m at 20 °C and 0.00393/K, the 650 mm total 10 AWG main feed at 5.26 mm² gives 2.675 mΩ and 0.820 W at 17.511 A RMS. The 1 m total active cord copper at 3.31 mm² adds 6.54 mΩ and 0.092 W at 3.75 A. These sensitivities exclude all crimps, devices and socket losses. For a 24 mm total board LED path at 0.40 × 0.035, the [10.48 mA trial](../../electronics/Inverter/Power.md) gives 0.39 mV in copper. A ground fault on the P2 probe lead would bypass these assumptions. Keep it guarded and assess short duty and interruption before access.
* F2101, holder and interrupt capability remain unselected on the [installation register](../../electronics/Inverter/Installation.csv). The specific breaker, terminal clearances, enclosure bonds, OEM grounding and protected-cord approval remain open. This board does not clear those holds.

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
