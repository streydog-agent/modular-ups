# Electronics · DP1

**HOLD. No fabrication, population, battery connection, clock admission or powered test authority.** Each source module uses one [Power project](Power/Power.kicad_pro) and one [Control project](Control/Control.kicad_pro). Keep JP602, R535, R546, R8405 and R8408 open. The DNP flags alone do not suppress stencil apertures.

## Open a board

Open the project in KiCad 9 with the stock symbol, footprint and 3D libraries. Keep each project directory intact. Local library tables resolve against the directory containing the project. The component models under Shapes and Models are engineering envelopes.

| Position | KiCad project | Instances | Purpose |
|---|---|---:|---|
| Each source | [Power](Power/Power.kicad_pro) | 3 | Two-phase converter, current sensing and reservoir |
| Each source | [Control](Control/Control.kicad_pro) | 3 | Isolation, aggregate current sensing and inhibition |
| Controller | [Supervisor](Supervisor/Supervisor.kicad_pro) | 1 | Monitoring, metering and independent control interfaces |
| Controller | [ClockHead](ClockHead/ClockHead.kicad_pro) | 1 | Front-entry isolated clock distributor |
| Controller | [Carrier](Carrier/Carrier.kicad_pro) | 1 | Auxiliary supply with its enable held open |
| End cap | [Tail](Tail/Tail.kicad_pro) | 1 | Separate CAN and clock terminations and two loop codes |

The [interface register](interfaces/README.md) links 20 functional schematics and accounts for the routed Carrier. A schematic defines logical connections only. The six routed boards make ten installed PCB instances. Additional electronics, access, isolation and wiring remain unresolved.

### Controller and tail

* Use the [Supervisor pins](Supervisor/Pins.csv), [parts](Supervisor/Parts.csv) and [faults](Supervisor/Faults.csv) to identify its 224 positions. Ten links must stay omitted. The project uses simplified package models.
* The nine [front lands](ClockHead/FrontPads.csv) leave clearance for [ClockHead leads](ClockHead/Leads.csv). J3804 receives 3.3 V and reset. J3805 takes the separate floating 5 V feed. Keep their return domains isolated.
* [Carrier pads](Carrier/Pads.csv) and [routes](Carrier/Routes.csv) locate the rear connections. Keep R2504 open. The [installed model](../mechanical/parts/Installed.step) includes bridge and cable exits. Its origin is already in the controller frame.
* [Tail leads](Tail/Leads.csv) and [parts](Tail/parts.csv) cover the passive combined termination board. R1803 and R1301 each terminate one independent bus at 120 Ω. R1302 and R1303 code HEALTH and DOCK at 2.20 kΩ and 3.32 kΩ. Keep the returns separate.

### Offline checks

Run from this directory with assertions enabled and the matching KiCad CLI and Python bindings. The source verifier uses disposable copies of Power and Control. The second command checks the four other boards, the interface sheets and the terminal map against all six boards.

~~~sh
/usr/bin/python3 -B verify.py
/usr/bin/python3 -B check_projects.py
/usr/bin/python3 -B extra_rules.py
~~~

[Delta.csv](Delta.csv) records only the changed references. The source verifier reads the earlier parts table from Git for that comparison. In an archive or shallow checkout without the old object it reports the skipped comparison and still checks the installed design against its own tables. Regeneration with `--write` requires the history.

The [32 Power warnings](Warnings.csv) date from replaying five ignored categories as warnings. Two involve D503 and D504 non-plated holes inside the C502 courtyard. **Keep both holes clear of through-fasteners.** The remaining 30 concern footprint filters. Control has no additional warnings.

## Source board details

| Board | Native schematic plot | Copper in front projection, all six layers | Footprints | Tracks | Vias |
|---|---|---|---:|---:|---:|
| 68 × 56 mm Power | [Power](drawings/Power-Schematic.pdf) | [Power copper](drawings/Power-Copper.pdf) | 168 | 980 | 274 |
| 70 × 106 mm Control | [Control](drawings/Control-Schematic.pdf) | [Control copper](drawings/Control-Copper.pdf) | 374 | 5,666 | 733 |

Retain the [footprint](Footprints-COPYRIGHT) and [symbol](Symbols-COPYRIGHT) notices for KiCad library material. Component models are review envelopes. The two inductors are explicit schematic parts marked off-board. Mechanical support and four separate coil conductors belong to the [assembly](../mechanical/).

## Follow the two current paths

The Control board adopts the Q01 four-wire R501 revision. Control J562 now feeds Power J589. R501 stays ahead of the split. R8210 and R8211 still sample its **force** pads for the independent U8210 trip path. J567/J566 reach J579/J580 and TP579/TP580 only. These are now aggregate Kelvin diagnostics. Keep the pair isolated from phase feedback, protect it from shorting and qualify loading before use.

| Path | Kelvin shunt | To coil pin 1 | Coil | From pin 2 | High / low | Protected sense to U501 |
|---|---|---|---|---|---|---|
| 1 | R591 | J591 | L501 | J551, SW1 | Q503 / Q502 | CSA 36, CSB 35 |
| 2 | R592 | J592 | L502 | J590, SW2 | Q603 / Q602 | CSA 1, CSB 2 |

Both AGP2923-103KL inductors are 10 µH. All three CSS4J-4026K-5L00F sites use 5 mΩ. Confirm the factory option, pin map, rating, pad pattern and impedance under pulse current. On R591/R592, the input is pin 1, pin 4 feeds the coil, pin 2 senses CSB and pin 3 senses CSA. Each pair has its own 1 Ω resistors, antiparallel clamps and differential plus common-mode filtering. Both sense inputs have one via each per phase, with the via before the filter in phase 1 and after the series resistors in phase 2. The packages and routing are asymmetric. Check inductive error, common-mode conversion, the 300 mV differential limit and current sharing on both channels.

The four BSC035N10NS5ATMA1 switches use pins 1–3 as source and pin 4 as gate. The library groups all drain contacts under pad 5. Each leg has separate high and low 2.2 Ω gate resistors, 10 kΩ source returns and a 3.3 Ω / DFLS1100Q-7 / 470 nF bootstrap. D503 feeds HV_LOCAL from both high-side drains. There is **no intentional LEG_H capacitor**. Keep C504–C509 and C524 on HV_LOCAL. D504, the brake and both overvoltage channels remain common.

## Command, timing and veto

* J675 → J575 → U501.40 retains the assigned slot. OPT at VCCA_D sets 180° interleaving. U501.41 → J581 → J681 → U1807 now returns nominally 90° after the reference. Requalify propagation delay and the phase monitor. The return itself cannot prove both switches are active. Keep R521 at 10 kΩ and retain external disconnect proof.
* EN1 and EN2 share EN_PWM from J573. Open JP602 isolates the request. R607 on Power and R8309 on Control pull it low. U501.42 and .44 remain at AGND. The trip path via Q570 remains independent of the command. Require hardware lock proof, fault injection, startup ordering and phase-loss tests. Loss of one phase cannot be covered by aggregate monitoring alone.
* J576 receives CMD_A via R609 on Control. R611 adds 9.53 kΩ before the local R610 10 kΩ / C601 220 pF network. With nominal 170 kΩ input impedance, 100 Ω plus assumed 9 Ω source impedance and a 2.95 V source, the nominal two-channel request is 8 × 2.95 × 9444 / (9444 + 9530 + 109) ≈ 11.68 A. Validate actual leakage, transfer gain, turn-off, and open-divider faults. J578 reports **phase 1 only**. TP638 reports phase 2.
* R518 is 76.8 kΩ. Both ramps use 95.3 kΩ and 1 nF. Compensation uses 61.9 Ω in series with 10 µF and a parallel 22 nF per channel. Require ≥5 µF effective at C516 and C616. Verify loop gain, timing, peak limit and unequal drive delays under real operating conditions.

## Copper review and release blockers

Power uses 70 µm nominal copper on six layers in 1.60 mm. In1 is PGND. In2 carries two distinct switch pours. In3 carries the common LEG_H pour. In4 carries the analog reference and retained guard and reservoir rails. R529 bonds AGND to PGND. The two switch paths have five 0.38 mm finished bore targets at each end. Each coil feed has five 0.38 mm vias. The aggregate J589 input crosses to F.Cu through five 0.32 mm vias. Each upper drain uses ten 0.38 mm vias to In3. Check actual plating, sharing, local necks, temperatures, high dV/dt coupling and loop inductance with the paired links. The longer phase 2 gate routes and D503 commutation path particularly need review.

Power DRC uses 0.20 mm minimum track and clearance. Confirm this etch, pitch, annuli, dielectric stack, mask registration, current and isolation with the fabricator. [PowerVias.csv](PowerVias.csv) screens nominal through drills against mask-bearing pad geometry on either face. The smallest ordinary bore-to-land gap is 0.195 mm. The old J7822 intrusion is moved to (5.85, 23.75) with 0.678 mm nominal separation. The 16 exposed-pad vias at U501 require filling, planarization and copper capping. The geometry screen excludes drill tolerance, mask swell and process yield. Control retains its own Q01 via technology and qualification requirements.

**R580 remains a single unqualified 10 mΩ path to C502.** An open resistor or joint can remove bulk absorption while leaving the capacitor charged. A second parallel resistor alone would change the one-fault damping and pulse burden. Require independent proof of continuity, effective capacitance, containment, discharge and tolerable open-path behavior. D502 and D602 are placeholder clamp lands. Check both-leg fault backfeed via LEG_H, surge voltage and energy, stop delay, thermal paths, shunt transfer and trip thresholds. No current or power rating follows from the routing checks.

## Reproduce review evidence

Run `/usr/bin/python3 -B verify.py` here using KiCad CLI and the matching pcbnew module (tested with 9.0.2 on Linux). It copies each project to a temporary home, runs ERC, DRC including parity, compares XML nets to every numbered physical pad, checks key pin contracts, then refills a disposable copy and checks DRC and parity again. Results use project severities including inherited ignored categories, with no per-item DRC exclusions. Add `--write` only to replace the following review tables.

* [Native](Native.csv) records counts and check results. [Parts](Parts.csv) is a one-module reference BOM including hand lands, holes and coils. [Pins](Pins.csv) expands repeated physical pads. Coordinates are in mm from the upper left in front projection, subtracting (100, 50) from Control CAD coordinates. Face denotes component side.
* [Delta](Delta.csv) compares with the frozen [earlier parts table](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/consolidation/source-integration/Index.csv). Pin maps collapse repeated contacts on a common pin. Changes in tracks or zone shape alone do not appear there.
* [Copper](Copper.csv) reports track lengths and minimum track widths, via counts on their start layers, and summed filled-zone areas. Trace statistics include control taps on power nets. Area cannot establish minimum cross-section.

`python3 -B drawings.py` redraws the four PDFs using PyMuPDF and KiCad. The native projects stand alone.