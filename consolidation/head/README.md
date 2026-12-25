# S18 front-entry alternative

**Separate controller ECO. HOLD for mechanical and electrical review.** The packed and deployed assemblies still use the [installed head](../../boards/clock/ClockHead.kicad_pro). Its nine rear leads fail the [original clearance trial](../../engineering/Review.md). This alternative replaces the existing controller board one for one. It adds no source PCB and leaves the packed envelope unchanged. It requires a revised thermal floor, side wall and harness. Do not mix the two assemblies.

Open the [KiCad project](ClockHead.kicad_pro) and the [FreeCAD overlay](Head.FCStd). In FreeCAD the board, support, wire and insert groups are initially visible. Show the hidden floor and wall under Support and the Controller group to inspect retained obstructions. Coordinates use the controller frame in millimetres.

## Electrical changes

* The 77 × 40 mm four-layer [board](ClockHead.kicad_pcb) keeps the transmitter, reference, divider, 120 Ω termination and split planes. All 63 numbered pin nets and all 14 A/B trace segments match the baseline. Only the J3805 supply lands shift by +1.3 mm in board u for capacitor clearance.
* The [schematic](ClockHead.kicad_sch) uses local [front wire lands](HeadWire.pretty) at J3801, J3804 and J3805. Each has 4 mm pitch and 1.6 × 3.0 mm exposed front copper with no paste opening. Pin 1 is rectangular. Seven breakouts move power, return and reset to vias clear of the lands. The nine wire holes and their rear solder requirements disappear. [Checks.txt](Checks.txt) records KiCad ERC, DRC and schematic parity.
* J3804 requires an external 3.3 V feed and active-high reset. J3805 requires separately protected floating 5 V. J3801 carries floating 5 V, A, B and return to the first sidecar in that order. Keep the two return domains isolated.

## Mechanical fit trial

The transformation is (−51 + v, 46 + u, 10.7 + t), with front copper at t = 0. The [front coordinates](FrontPads.csv) drive [fit.py](fit.py). Component reservations use the full footprint boxes from the unchanged components. All 126 retained controller features come from the deployed L3.2 solids after replacing the old S18 envelope, thermal floor and downstream wall. The [audit](Fit.csv) checks 50 new features against one another and those retained volumes. Of 7525 pairs, 85 required narrow-phase checks. There were [zero positive-volume intersections](Interference.csv) above 0.00001 mm³. The saved model reopens with all 176 shape features valid. This comparison excludes pre-existing clashes between retained features.

| Interface | Nominal result |
|---|---|
| Floor pocket | 42 × 79 mm at x = −52, y = 45. A 1.6 mm recess leaves 2.4 mm of floor. |
| Insulating carrier | 41.2 × 78.2 × 1.7 mm including bond allowance. Laminate underside z = 9.1. The [nearest floor edge](Pocket.csv) is 1.005 mm from laminate. |
| Nine front joints | 1.7 × 3.2 × 1.35 mm solder envelopes above 0.06 mm lands. Minimum vertical fillet-to-floor gap 3.36 mm. |
| Sidecar conductors | 1.5 mm jacket envelopes. Nested bends of 4.5, 7.5, 10.5 and 13.5 mm radius return along the clear edge. Each rises with a 4.5 mm bend below the dock relief. |
| Proposed contact insert | 0.95 mm square insulated path allowances meet the cassette rear face. Four 1.8 mm square passages through the side wall leave 0.425 mm nominal clearance per side. |
| Closest obstructions | Jacket to S06 reserve 0.864 mm. Insert to J106 wiring relief 0.575 mm. U3801 to distribution reserve 0.600 mm. |

The [lead schedule](Leads.csv), [retained obstacles](Clearance.csv) and [minimum gaps](Margins.csv) distinguish intentional cassette contacts from free space. The wire-to-land envelope gap at the jacket transition is 0.172 mm. The 1.6 mm clamp grooves leave only 0.05 mm radially around the assumed jacket. A 0.10 mm diameter increase consumes that gap. Two adjacent insert paths can consume their 0.30 mm gap with 0.15 mm opposing positional errors each. These are sensitivity examples. No tolerance, pull, vibration or dielectric margin has been certified.

The inserts are space reservations for bent, insulated stamped contacts. Their sharp orthogonal transitions need actual forming radii, section, retention, seal, contact tails and tooling. The carrier and grooved restraints assume bonded supports. Specify the dielectric, adhesive, conductor strain transfer, strip length, fillet limits and bond thickness. Prove floor stiffness and heat spreading after machining, corner radii, insulation, moisture sealing, service access, mold draft, wire creep and the assembly sequence. J3804 and J3805 terminate at explicit supply boundaries. Their upstream supplies and wiring are still outstanding.

## Timing impact

The [alternative paths](TimingPaths.csv) keep the original 19.13079 mm PCB traces. From land center to the cassette face they estimate 162.181 mm on A and 173.605 mm on B, including a 4 mm straight cassette allowance. This adds 60.416 and 69.478 mm over the respective direct-line assumptions. The 11.424 mm within-pair difference would add about 63 ps at 180 mm/ns. The nested turns, spread and insert transitions do not establish controlled impedance.

The separate [line-model sweep](Sweep.csv) substitutes the new first-segment lengths in the installed analysis. It uses the longer leg at each segment. Of 72 cases per chain size the three-source peak was 5.0125 ns with zero above 15 ns. At 14 sources the peak was 29.8875 ns with 52 above budget. At 16 it was 34.3875 ns with 60 above budget. Check reflections, pair imbalance, common-mode conversion, actual sidecar lengths and receiver skew with a field solution and measurements. Expansion remains on hold. The installed [timing calculation](../timing.py) is unchanged.

## Rebuild

Run `bash run.sh` with the repository's KiCad 9 and FreeCAD Python bindings installed. [build.py](build.py) reuses the clock source, generates only this project and compares its numbered pad nets and A/B traces to the original. [fit.py](fit.py) rebuilds and reopens the overlay. [margins.py](margins.py) measures the saved solids. [timing.py](timing.py) uses the current [upstream lengths](../review/ClockLengths.csv). Preserve that export when comparing timing revisions.
