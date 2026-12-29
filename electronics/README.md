# Electronics · Distributed 450 W

**[Schematic index and page guide](drawings/README.md)** · [Power](drawings/Power-Schematic.pdf) · [Control](drawings/Control-Schematic.pdf) · [Interconnect](drawings/Interconnect-Schematic.pdf) · [Inverter](drawings/Inverter-Schematic.pdf)

Use these four projects for the [39 active schematic sheets](drawings/README.md). The distributed station repeats three times and the inverter adapter appears once. **Open the routed boards in [physical/](../physical/Interface.md)**. All PCB files in `electronics/` belong to earlier designs, including the old Power and Control boards beside the new schematic files.

| Function | Circuit and pin register | Installed design |
|---|---|---|
| C1 · Battery input, boost, local bias and branch | [Power](Power/README.md) | [Power board](../physical/Power/README.md) |
| C2 · Sensing, watchdog, MCU and FPGA | [Control](Control/README.md) | [Control board](../physical/Control/README.md) |
| C3 · Repeated field wiring and passive key | [Interconnect](Interconnect/README.md) | [Loom](../physical/Harness/README.md) and [battery leads](../physical/Case/Clamps.md) |
| C4 · Remote, terminations and factory outputs | [Inverter](Inverter/README.md) | [Carrier](../physical/Inverter/README.md) and [dock](../physical/Load/README.md) |

[Change comparison](../physical/Fabrication/README.md#electrical-change-boundary) · [Installed review](../physical/Review/README.md) · [Reproduction](../docs/handoff.md#reproduction) · **[Engineering HOLD · 0 units and 0 J](../docs/Signoff.csv)**

## Historical DP2 reference

The sections below describe the previous centralized architecture. Its [archived drawings](drawings/archive/README.md), routed boards, copper plots and interface registers are comparison inputs only. The current Power and Control schematics supersede the earlier plots.

**Engineering HOLD.** No procurement, fabrication, assembly, battery connection, clock admission or powered testing. Keep JP602, R535, R546, R8405 and R8408 open. KiCad DNP flags alone do not remove paste apertures.

## Shared auxiliary rails

Start with the [electrical handoff](distribution/README.md), [SharedHead](distribution/SharedHead/SharedHead.kicad_pro), [SharedStation](distribution/SharedStation/SharedStation.kicad_pro) and [compact population changes](distribution/Assembly/Population.csv). The common return replaces K90011. P4 is now +5 V. The proposed six-way connector must physically exclude the old harness. All four stages serve the whole kit.

## Base board inputs

The following routed boards, plots, clock interfaces and original part tables describe the inputs to the review variant. Their old auxiliary populations, return assignments and cable maps are superseded. Use the [variant generator](distribution/Assembly/build.py) for the modified projects. The new feeders, pins, barriers and component placement still require design and qualification.

Open the project in KiCad 9 with the stock symbol, footprint and 3D libraries. Keep each project directory intact. Local library tables resolve against the directory containing the project. The component models under Shapes and Models are engineering envelopes.

| Position | KiCad project | Instances | Purpose |
|---|---|---:|---|
| Each source | [Power](Power/Power.kicad_pro) | 3 | Two-phase converter, current sensing and reservoir |
| Each source | [Control](Control/Control.kicad_pro) | 3 | Isolation, aggregate current sensing and inhibition |
| Controller | [Supervisor](Supervisor/Supervisor.kicad_pro) | 1 | Monitoring, metering and independent control interfaces |
| Controller | [ClockHead](ClockHead/ClockHead.kicad_pro) | 1 | [P40 distributor, p. 5](drawings/archive/Boards-Schematic.pdf#page=5) with isolated station receivers |
| Controller | [Carrier](Carrier/Carrier.kicad_pro) | 1 | Auxiliary supply with its enable held open |
| End cap | [Tail](Tail/Tail.kicad_pro) | 1 | Separate CAN and clock terminations and two loop codes |

The [interface register](interfaces/README.md) links 20 schematic projects and accounts for the routed Carrier. The six routed boards make ten installed PCB instances. Additional electronics, access, isolation and wiring remain unresolved.

## Auxiliary power

The [prior interface study](interfaces/Auxiliary.md) documents the retired local supplies. The [migration table](../verification/shared/Migration.csv) traces their replacements. Each station keeps its two PCB positions.

### Station fuses

Open [Disconnect](interfaces/Disconnect/Disconnect.kicad_pro) and select **Fuses** in the hierarchy. The [A4 drawing, p. 6](drawings/archive/StationInterfaces-Schematic.pdf#page=6) shows F501 at the source end and F1101 at the tee end of J104. Each panel holder takes a slotted cap and a 10 A ceramic link. All six items per station belong to the [interface BOM](interfaces/Parts.csv) and stay off the routed PCBs. See the [terminal map and service limits](interfaces/README.md#station-fuses) before reviewing the front panel. **Cold service only.** The cover has no interlock and the bus can backfeed a stopped station.

### Controller and tail

* Use the [Supervisor pins](Supervisor/Pins.csv), [parts](Supervisor/Parts.csv) and [faults](Supervisor/Faults.csv) to identify its 224 positions. Ten links must stay omitted. The project uses simplified package models.
* The nine [front lands](ClockHead/FrontPads.csv) leave clearance for [ClockHead leads](ClockHead/Leads.csv). J3804 receives 3.3 V and reset. J3805 takes guarded 5 V with a dedicated return bonded to P2 at the head only per [Handoff](distribution/Assembly/Handoff.csv). Keep station logic off that return. The [P40 wiring](../verification/clock-interface/README.md) requires matching receivers and rejects the old 50% clock.
* [Carrier pads](Carrier/Pads.csv) and [routes](Carrier/Routes.csv) locate five rear connections. The [updated carrier, p. 6](drawings/archive/Boards-Schematic.pdf#page=6) uses the 9–75 V Cincon, with guarded negative enable and both force paths widened to 3 mm. Keep R2504 open. Refer to the [new FreeCAD study](../mechanical/Startup.md) for fit. The old Installed.step shows the earlier brick and bridge.
* [Tail leads](Tail/Leads.csv) and [parts](Tail/parts.csv) cover the passive combined termination board. R1803 and R1301 each terminate one independent bus at 120 Ω. R1302 and R1303 code HEALTH and DOCK at 2.20 kΩ and 3.32 kΩ. Keep the returns separate.

### Offline checks

Run `make electronics` at the repository root to include the shared projects and variant build. For the base inputs alone, run from this directory with assertions enabled and the matching KiCad CLI and Python bindings. The routed verifier uses disposable copies of Power and Control and needs Git history through 537e14d for the DP2 schematic. Run `python3 -B Power/check.py --check` here for the live Power drawing. The second command checks the four other boards, the interface sheets, the terminal map against all six boards and the installed fuse assignments against the mechanical reports.

~~~sh
/usr/bin/python3 -B verify.py
/usr/bin/python3 -B check_projects.py
~~~

[Delta.csv](Delta.csv) records only the changed references. The source verifier reads the earlier parts table from Git for that comparison. In an archive or shallow checkout without the old object it reports the skipped comparison and still checks the installed design against its own tables. Regeneration with `--write` requires the history.

## Source board details

Keep the local libraries, STEP shapes and [symbol](Symbols-COPYRIGHT) and [footprint](Footprints-COPYRIGHT) notices beside the projects. The unchanged DP1 Control card and the new Power card form one source. The [mounting drawing](drawings/archive/Power-Mounting.pdf) shows the rear components in **front projection**.

| Project | Native schematic plot | All six copper layers | Footprints |
|---|---|---|---:|
| [Power candidate](Power/Power.kicad_pro) | [Power, p. 2](drawings/archive/Boards-Schematic.pdf#page=2) | [Power](drawings/archive/Power-Copper.pdf) | 166 legacy |
| [Control DP1](Control/Control.kicad_pro) | [Control, p. 3](drawings/archive/Boards-Schematic.pdf#page=3) | [Control](drawings/archive/Control-Copper.pdf) | 374 |

## What moved on the earlier DP2 board

The original 68 × 56 mm Power card now has two 17 × 29 mm forward extensions. The inside corners have 0.8 mm radii. The bounding rectangle is **68 × 85 mm**. Nominal laminate area rises from 3,808 to 4,794.27 mm², about 25.9%. Use the unshifted board datum, with u from 0 to 68 and v from −29 to 56. The notch shoulder is at v = 0. Station coordinates are X = 77 − u and Y = 107 + v. Z is 90.5 at F.Cu and 88.9 at B.Cu. The Control coordinates in the tables subtract (100, 50) from native CAD positions.

The independent OVP A and B circuits now occupy the right and left extensions in front projection. Their hand connections move with them. The 13 Control signal lands stay in place. J589 moves to (20, 13.75). The bridge row moves 5 mm toward the front of the station to clear the switch-side slots and thermal contacts. D503 and D504 use bonded tabs, with both obsolete board bores removed.

C502 retains the 820 µF, 80 V KEMET APL90A821LH080 and the R580 damping path. Its body sits perpendicular to B.Cu with straight type A leads. **The installed station inverts C502, with leads up and vent down.** [KEMET A4121_APL90, page 5](https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf#page=5) describes upright through horizontal mounting. Obtain written manufacturer acceptance for the inverted position or redesign the installation. Support the body independently of the leads and keep the vent clear.

Panel 13 of the Power schematic places both 10 µH Coilcraft AGP2923-103KL windings on the board. J551, J590, J591 and J592, their solder lands and the four phase links are gone. The [one-source reference BOM](Parts.csv) includes the mechanical and hand connections. [Delta](Delta.csv) compares against the frozen [earlier parts table](https://github.com/streydog-agent/modular-ups/blob/998960286ecdc7aae940325cd10ee413f7c4364e/dual-phase/kicad/Parts.csv). Every retained reference keeps its electrical pin map, value and DNP state. [Pins](Pins.csv) lists each physical numbered pad, including repeated MOSFET contacts. [Phase paths](PhasePaths.csv) groups the connections from the native netlists.

| Phase | Force path from Power J589 | High / low switch | U501 outputs | U501 CSA / CSB |
|---|---|---|---|---|
| 1 | R591.1 → R591.4 → L501.1 → L501.2 → SW1 | Q503 / Q502 | 22 / 20 | 36 / 35 |
| 2 | R592.1 → R592.4 → L502.1 → L502.2 → SW2 | Q603 / Q602 | 15 / 17 | 1 / 2 |

Control R501 remains ahead of J562. Its independent U8210 trip path uses force taps. J579/J580 are diagnostic only. Each local shunt sends pin 3 through a protected pair to CSA and pin 2 to CSB. SYNCIN enters U501.40 from J575, OPT stays high for 180° and the nominal 90° return leaves pin 41 via J581. Both enables use J573. The 9.53 kΩ R611 series divider remains ahead of ISETA. Confirm lock, veto timing, phase loss and signed current sharing independently. SYNCOUT cannot prove both legs are active.

## Mechanical and process checks

[Mounts](Mounts.csv) combines native pad, mask and filled-zone readback with separate Excellon drill and route checks. [Coilcraft 932-2](https://www.mouser.com/datasheet/2/597/agp2923-253102.pdf), revised 2024-09-30, gives the component-side pattern. The two local rear footprints are rotated +90°. Pin numbers are project assignments. Confirm lead polarity, handedness and controlled tolerances with physical samples.

* Each power blade uses a 1.54 × 4.83 mm **finished plated slot** and 2.74 × 6.03 mm mask-exposed land on each face. The 0.60 mm nominal annulus surrounds a round-ended route with 3.29 mm cutter travel. This is a proposed interpretation of the supplier's rectangular opening. A centered 0.76 × 3.81 blade clears the rounded ends by 0.310 mm at the corners. Qualify the corner shape, plating and insertion tolerance before accepting it. The nearest slot mask edge is 2.98 mm from the outline.
* The four Ø1.22 supports per coil have independent Ø2.24 **unplated holes**, no net and 0.45 mm local copper clearance. The centered radial gap is 0.51 mm. Nearest filled copper lies 0.4505 mm from the bore edge. Keep the supports isolated and free of solder. Validate retention, dielectric barriers and shock loading on the structure. The two nominal 37 g bodies require load support independently of their leads.
* The STEP envelopes model a 0.15 mm seat allowance. With 3.30 ±0.50 lead projection and nominal 1.60 laminate, projection above the front board plane is 1.55 nominal and 1.05 minimum before copper, mask and assembly tolerances. C502 has a 4 mm stand-off, 10 mm pitch and two Ø1.40 plated bores, with a 0.20 radial allowance on nominal Ø1.00 leads. Check actual pitch, strain, polarity, vent, joint access and height. Qualify fillets and barrel fill on representative thermal-mass coupons, including the direct zone connections. These drawings and local models are engineering envelopes.
* [Via review](PowerVias.csv) measures nominal bore-to-nearest-mask-land distance over both faces. Ordinary minimum is 0.195 mm. Require filled, planarized and copper-capped U501 exposed-pad vias (16 × Ø0.30). The low-side heat paths require **copper-filled**, capped and planarized Q502/Q602 drain vias (12 × Ø0.35 each), masked at the rear. The 20 LEG_H vias under the upper thermal contacts need void-free filling, capping, flush finish and intact mask. Via type, mask, thermal interfaces, adhesion and post-process flatness require supplier sign-off. Verify both annulus and registration, especially at the smallest 0.52/0.30 signal vias. These process requirements cannot be inferred from standard through-via drill output alone.

## Copper and electrical review

Power uses nominal 70 µm copper on six layers. In1 is PGND. In2 carries local phase feeds and switch areas. In3 carries the aggregate feed and common LEG_H under the upper switches. In4 carries AGND, auxiliary rails and reservoir copper. Each shunt force output has six Ø0.38 vias. J589 transfers through seven Ø0.38 vias to the inner distribution and eight Ø0.34 vias to the front distribution. The BRKG escape runs beside BRKS on In2 to leave In3 continuous below the input fanout. [Copper](Copper.csv) gives track summaries and sums of filled zone areas. Overlapping same-net areas can count more than once. Use the [thermal and resistance review](../verification/thermal/) for current distribution and [station model](../mechanical/) for installation.

The gate paths remain asymmetric. HO1/LO1 have one via each, HO2/LO2 have two. Check switching edge rates, source bounce, dead time, Kelvin error, compensation pickup, the relocated R529 bond and both OVP pickup paths. Require review of the adjacent switch pours, field coupling into the controller, R580 continuity and fault absorption. D502 and D602 remain placeholder clamp lands. D503 still separates both high drains from HV_LOCAL, with no intentional LEG_H capacitor. A routing pass establishes connectivity only. It does not release electrical spacing, EMI, thermal ratings, safe operating limits or performance.

## Replay

Run from this directory on Linux with KiCad CLI and matching pcbnew 9.0.2, Python assertions enabled. The verifier reads projects in disposable directories. It runs ERC and DRC with parity, compares every numbered pad to XML nets and checks the retained pin contracts, grid geometry, mask, slot routes and support drills. It refills zone copies and repeats DRC. Power enables all five previously ignored rule categories and uses local symbol filters for the exact pad families. Control is checked again on a copy with its five inherited ignores enabled as warnings. Neither project uses item-specific DRC exclusions. [Native](Native.csv) gives the results.

```sh
/usr/bin/python3 -B verify.py
```

Use `--write` only to regenerate the tables. `python3 -B drawings.py` and `python3 -B mounting.py` replay the copper and mounting plots using PyMuPDF. Use the [schematic exporter](drawings/README.md) for the full set. Power copper plotting translates a disposable copy so all negative-v geometry is printable. The native board retains the datum. [models.py](models.py) recreates the two new STEP envelopes with Debian FreeCAD 1.0. Regeneration changes STEP metadata and requires a fresh assembly extraction. Retain the original exports when replaying the supplied checks.
