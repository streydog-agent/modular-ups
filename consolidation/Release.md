# Battery module release review

**Disposition – Engineering hold.** Keep JP602 open. No fabrication, assembly, purchasing, battery connection or energized testing is authorized by these checks. A qualified reviewer must record the applicable [stage decision](../engineering/Signoff.csv). See the [roadmap](../ROADMAP.md).

[Board atlas](review/Boards.pdf) · [Schematic set](review/Schematics.pdf) · [Trace viewer](review/Explore.html) · [Packed](mechanical/Packed.FCStd) · [Deployed](mechanical/Deployed.FCStd)

## Current revision C

The [new design](limits/README.md) removes both the binary voltage foldback and the fixed output-power comparator. Independent hardware thresholds must be selected from measured, hot, installed ratings. Keep R535, R546, R8405, R8408 and JP602 open. The per-pack comparator, host receiver and external wiring drawing are engineering evidence. Verify the entire assembly, shunt placement, takeoffs, readback, disconnect, thermal limits, battery removal and full-kit fit before release. The 240 W target does not authorize any particular setting.

## Earlier revision B and inherited checks

- Three chainable stations on the 86 mm pitch. Each uses one four-layer [Power](power/Power.kicad_pro) and one four-layer [Control B](control/Control.kicad_pro). No auxiliary PCB. The compact inverter, controller, three harnesses, six clamps, tail and case are included. Batteries travel separately.
- [Nominal case](review/Kit.csv) 314 × 282 × 224 mm, 19.834752 L. Both assemblies reloaded without positive intersections in the modeled geometry. The remaining 165 mL is a bounding-box margin. [Adding 0.75 mm to each overall dimension](review/Case.csv) exceeds 20 L. Control actual closed dimensions including finish, seams and protrusions.
- The [current command](aux/) is limited below the earlier 9 A target. Retain the 8.2 kΩ R8223 for the full 10.4–31.5 V study. At 88% assumed net conversion efficiency, three 24 V sources project about **181 W nominal and 168 W adverse** after allowances. The 24/18/12 V example gives 159 W and 147 W. These [AC budgets](aux/Capacity.csv) are estimates. The inverter’s 450 W nameplate does not establish a three-source output rating. Keep the 1,500 W module as a separate expansion study.
- Enforce **10 A total average per battery** including auxiliaries. Retain the 6 A RMS, 8 A repetitive crest and 240 W mean branch limits together. The tighter current, power, temperature and battery limits take precedence. No continuous setting has been validated.

### Battery current control

The [host receiver](../engineering/controls/README.md#battery-draw-per-module) uses the lower of independently characterized battery and system capability per interval. The [command comparison](boost/ProfileCommand.csv) shows which synthetic cases reach Control B's nominal range. No characterized packs, deployable dispatcher or independent post-current monitor have been qualified. The AC figures above remain estimates for the existing hardware.

For the next Control revision, replace the two fixed gain ranges with independent voltage-dependent current and power limiting. Verify total current upstream of all takeoffs, the output branch waveform, calibration drift, recovery voltage after load removal and shutdown on a failed sensor or stuck command. Retain fast fault protection. Changing R8223 alone could allow [277 W at 31.5 V](aux/Capacity.md) with the 180 kΩ option.

## Review findings and next evidence

| Issues | Implemented and checked | Required before release |
| --- | --- | --- |
| #2, #5, #14 | U8103 provides local gate bias. The revised 442 Ω R8204 leaves 12.82 mV static undervoltage margin in the [80 mA, 100 mΩ extra case](aux/Delivery.csv). U8210 has separate force taps on R501. | Provide V5 and V3V3 with measured cold-start and auxiliary budgets. Screen divider drift and load regulation. Prove shorted shunt, open lead, stuck switch and brownout interruption. The 12.71–17.52 A modeled fault pickup cannot enforce the average 10 A limit. |
| #6–9, #18, #21 | [U501](boost/) drives the switches. [Center-fed copper](power/Balance.png) keeps the larger share below 50.04% in the 36 matched trials and below 51.21% in the screened sweep. | Pair capacitors for capacitance, ESR and ESL. Unsorted combinations reach about 60%. Measure ripple spectra, hot resistance, switching transients, gate dead time, magnetic temperature, loop response and battery removal. Protect the 300 mV sense differential even with a broken Kelvin lead. Validate isolation, fuse coordination, bank and discharge independently. |
| #14, #16, #17, #22 | [U1802](phase/) phase logic, watchdog, Schmitt feedback and two-stage latch. Six synthesis profiles and [18 injected incidents](phase/Incidents.csv). All required new arm events. | Complete pin-constrained place and route, static timing, startup qualification and end-to-end fault tests. The stopped-high oscillator case took 27.095 µs to remove modeled PWM drive. Account for U501 free running and energy interruption. A local edge monitor cannot detect all far-end wire faults. Provide independent dead-state proof, enrollment, calibrated telemetry and dispatch. |
| #10–12, #20, #24 | [13 wires](review/Harness.csv), 26 joints and seven retention features. [KiCad models](control/KiCad3D.csv) matched the FreeCAD solids. | Close the 0.05 mm residual harness allowances, insulation, strain relief, flat copper transitions, bulk retention, tooling access and thermal stack. Verify full power and external wiring including the paths beyond the modeled link ends. Review 70 µm copper, mask webs, paste and filled vias with the fabricator. |
| #13, #23 | The [front-entry ClockHead alternative](head/) gives 1.70 mm rear dielectric space. The installed head has only 0.10 mm for rear leads. Three-station receiver crossing span peaks at 4.975 ns installed and 5.0125 ns for the alternative. | The revised floor and sidewall are a separate overlay. Qualify thermal spreading, insulation and contacts before replacing the installed head. Resolve the 14- and 16-station timing failures. Complete the bank, dock, inverter and isolated controller circuits. |
| #19, #25–30 | [Native audit](review/Native.csv) found zero ERC, DRC, unconnected or parity findings on the three consolidated projects. All 422 legacy pin positions are accounted for. | Re-review the complete assemblies independently. Approval must be specific to the proposed stage, configuration, energy limits and fixtures. Do not enable automatic restart or live battery removal. |

## Verification

Run `python3 -B consolidation/check.py --native` from the repository root with KiCad 9.0.2 and the [documented dependencies](README.md#reproduction). It checks the saved KiCad circuits, including both head choices, and cross-checks the stored geometry, logic, power and volume evidence. The shorter run without `--native` reads saved results only. Rebuild the FreeCAD models, repeat synthesis and rerun the independent checks after design changes. Archive the result against the reviewed revision.
