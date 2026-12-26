# DP1 · Two-phase source and compact kit

**Engineering review only · HOLD.** Each station uses two [10 µH Coilcraft AGP2923-103KL](../verification/magnetics/) and the two [DP1 KiCad boards](../electronics/). The modeled parts fit at nominal dimensions. The installed switch cooling exceeds the junction limit in the high-loss screen. Tolerance, insulation, service access and complete electrical installation remain open. No procurement, fabrication, assembly, power or field release.

**Start with the assemblies in this directory.** The [component models](parts/README.md) supply housing, controller and dock geometry. The [kit code](kit/) positions the case, clamps and auxiliary hardware. [Assembly tools](tools/) build and inspect the active boards. [Reports](reports/) hold the matching inventories and check results.

![Rear cutaway of the two reactor cradles, insulated links, Control and Power](views/Station.png)

| Assembly | Editable native | STEP | Inventory | Nominal candidates | Readback |
|---|---|---|---|---|---|
| Single source | [Source.FCStd](Source.FCStd) | [Source.step](Source.step) | [724 objects](reports/Source.csv) | [2,106](reports/SourceAudit.csv) | [3,052 solids](reports/SourceReopen.csv) |
| Three stations in transit | [Packed.FCStd](Packed.FCStd) | [Packed.step](Packed.step) | [3,273 objects](reports/Packed.csv) | [10,462](reports/PackedAudit.csv) | [10,278 solids](reports/PackedReopen.csv) |
| Isolated bench | [Deployed.FCStd](Deployed.FCStd) | [Deployed.step](Deployed.step) | [3,273 objects](reports/Deployed.csv) | [7,062](reports/DeployedAudit.csv) | [10,278 solids](reports/DeployedReopen.csv) |
| Separate C02 thermal trial | [C02.FCStd](parts/fixtures/C02.FCStd) | [Replacement only](parts/fixtures/CoolingTrial.step) | [734 features](reports/C02.csv) | [Trial checks](reports/TrialFit.csv) | [17 new solids](reports/TrialReopen.csv) |

The native files and STEP exchanges open independently of this checkout. In Source, expand a deck and use Space to toggle visibility. The enclosure, trunk, dock and external cooling groups start hidden. Change **Review → B2** from 0 mm to 30 mm to spread decks for inspection. Return to 0 mm for measurements. This movement illustrates grouping only. The kit documents group features by unit and deck with ordered keys in **Members**. Packed opens with Lid and Clips hidden. STEP includes hidden geometry at rest. Each source feature is a solid or compound with editable placement. Edit the generator dimensions to revise the shapes. Images hide selected layers and add explanatory legends.

## Station geometry

All dimensions are mm. X points toward the coded tail, Y to the rear and Z upward from the feet. Dock protrusions overlap the adjacent station's bounding box by design. A single occupied envelope spans 99 × 173.75 × 112 at **86 mm pitch**. [K01](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/compact-kit/) supplies the external hardware and [W01](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/source-wiring/) the retained internal wire and bus envelopes.

| Card | KiCad local u,v to station X,Y | Front / rear Z | Fitted bodies |
|---|---|---|---|
| Control · 70 × 106 | 8 + u, 25 + v | 14 / 15.6 | 245 |
| Power · 68 × 56 | 77 − u, 107 + v | 90.5 / 88.9 | 126 |

[Extraction](tools/extract.py) reads both native layouts. The [542 footprints](reports/Components.csv) include the package STEP digests, DNP states and transforms. [1,494 numbered pad faces](reports/Lands.csv) have 0.05 occupancy and the laminates include [20 component holes](reports/Drills.csv). CAD omits routing, vias, mask and fillets except for explicit witnesses. KiCad controls the artwork. The [Q01](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/shunt-selection/) R501 aggregate shunt now sits at X63, Y102.5 on Control. Power carries R591/R592 and Q502/Q503/Q602/Q603. Two S26 interfaces remain at D503/D504. The legacy E55, S27 shoe, old MOSFET pads, single-phase exits and earlier source board population have been removed from all three assemblies. The M04/M08 label in Reserved names a legacy electronics allocation. It is independent of the retired W01 M08 conductor.

![Power with both shunts, both half bridges and retained diodes, upper thermal hardware removed](views/Power.png)

All 13 board-to-board harness endpoints retain their positions, faces and nets. SYNCIN runs J675 to J575 and SYNCOUT J581 to J681. J579/J580 reach J567/J566 for the aggregate diagnostic. The phase shunts stay local to Power. [Audit](tools/audit.py) checks all 26 contacts against K01 and the names against the installed harness. Clock authority, timing, immunity, sensing error and interleaving require [electrical validation](../verification/analysis/).

## Two supported reactors

![Exploded pair showing pedestals, dielectric beds, side keeps, holes, terminal slots and curved straps](views/Exploded.png)

The blades face upward, keeping the drops short. L501 and L502 center at X57.885 and 18.85, both at Y148.5. The [supplier pattern](../verification/magnetics/Terminals.csv) maps to X = Xc + s·y_down, Y = 148.5 − s·x_right with s = +1 and −1 respectively. [Registration](reports/Registration.csv) records all 12 leads. Filled body envelopes are 16.97 maximum × 26.92 ±0.51 × 23.24 ±0.51. A hollow 6061 pedestal carries each body through a 0.8 dielectric bed and a 0.2 floor bond. PEEK side stays connect the pedestal to a 1.5 yoke at Z63.74. Their bonded laps need mechanical qualification. The retention load belongs on the cradle, clear of the leads.

Each 0.76 × 3.81 blade crosses a 1.54 × 4.83 slot in the yoke and formed copper. Four Ø1.22 support pins per body have separate Ø2.24 holes and no electrical connection. Minimum modeled lead extension past the copper is 0.85, leaving 0.35 above the joint witness. The smallest nominal copper edge to support pin is 0.865. Verify voltage spacing, edge coverage, conductive debris and joint spread before accepting that value. [Delta](reports/Delta.csv) counts installed changes per source and per kit. The six reactor bodies are already priced at $57.30 in [magnetics](../verification/magnetics/). Tooling, formed links, fixtures, supports, thermal parts and assembly remain unquoted. C02 and temporary guides are separate evaluations.

| Route | [Developed length](reports/Formed.csv) | Function |
|---|---:|---|
| J591 → L501.1 | 62.587 | L1_IN after R591 |
| J551 → L501.2 | 36.000 | SW1 |
| J592 → L502.1 | 47.069 | L2_IN after R592 |
| J590 → L502.2 | 52.553 | SW2 |
| J589 → J562 | 144.205 | Common L_IN to Control |

The blanks use 3.2 × 0.30 copper with 1.30 centerline radius, 0.15 face and 0.20 edge insulation. The phase pairs sit on 4.08 and 4.03 pitch before spreading to 5.23 through the Y133.1 drop. [Terminations](reports/Terminations.csv) locates the webs. Each insulated toe has a cured saddle tied to its yoke. Two additional anchors secure the common feed to the floor and the L502 stay. J551 and J590 offset +0.55 and +0.47 in X within the rear pads. The revised [M06 PGND envelope](reports/Return.csv) follows X10.46, Z87.15 under Power. Its 1.10 minimum bend radius and close approach to the collector require a fresh forming and insulation review.

Lengths run from contact edge to blade center or opposite contact edge. The hot copper columns include the angled entry panel only. The [electrical link calculation](../verification/analysis/Strap.csv) adds the vertical web correction, giving 2.373 and 2.437 mΩ at 100 °C. These estimates exclude joint resistance, local crowding, the blade slot neck and AC excess. At each slotted toe the combined edge ligaments total 1.66 across the slot. Open-pair partials of 37.70 and 36.27 nH describe the coil leads. Commutation-loop inductance and displacement current into adjacent electronics require separate checks.

## Nominal contact and limits

The three [source](reports/SourceClashes.csv), [transit](reports/PackedClashes.csv) and [bench](reports/DeployedClashes.csv) occurrence screens have zero common volumes above 0.00001 mm³ after a positive bounding-box filter. The kit counts include 6,318 internal station pairs per pose reused after checking rigid placement. [Contact checks](reports/Contacts.csv) show zero gap at 66 modeled interfaces. These include idealized zero-thickness bonds. Positive contact pressure, usable solder area, retention strength, dielectric performance and continuous assembly motion are unproven.

* **Reject the 0.45 displacement trial.** [Exact clearances](reports/Clearances.csv) give 0.479957 and 0.427054 jacket gaps. The W01 sensitivity combines 0.15 each for forming, placement and movement. Translating J592 by −0.45 in X into J590 gives [0.1322044 mm³ interference](reports/GuideTrial.csv). [Other translations](reports/Adverse.csv) also intersect M06 with J590 and the collector. Check J589 to R621 at 0.4134 and M06 to U611 at 0.35. The enlarged R501 witness keeps 0.953 to W03.
* [Guides.FCStd](parts/fixtures/Guides.FCStd) and [Guides.step](parts/fixtures/Guides.step) propose two removable gauges for the loose Power card. U-shaped 3.76 slots at Y128.35–130.55 allow ±0.08 per jacket. Combining 0.16 relative play with a provisional 0.14 total for guide error, springback and motion gives 0.30. That leaves 0.127 at the phase 2 pair. Reject any sample that exceeds the allocated closing motion. Demonstrate full-length control after removal, thermal cycling and shock. These gauges cannot correct other stacks.
* [Bond insets](reports/Pads.csv) at J551 and J590 are 0.35 and 0.43. Both fail the 0.45 trial. [Stacks](reports/Stacks.csv) also show a 0.39 blade half-clearance, only 0.015 at each maximum-width body flank, and 0.20 bed compression room against 0.51 height variation. Match or redesign the cradle, bed, yoke and thermal pad stacks. Validate blade orientation, adhesive thickness, compressive loads, fatigue and clearances with measured parts.
* [Access](reports/Access.csv) checks Ø1.4 straight probes at the four loose blade ends and six bare pads on populated cards. All ten paths are clear loose and obstructed closed. Eight existing driver gauges clear the DP1 changes. Require an independently verified off-chassis fixture, joint sequence, tool envelope and insertion path before assembly review. No closed service access is assumed.

## Switch cooling and the C02 alternative

**Prioritize C02 for qualification.** [Source](Source.FCStd) and both kit poses retain the baseline. [C02.FCStd](parts/fixtures/C02.FCStd) shows the replacement installed in a separate full source. Power and Cooling start visible. [CoolingTrial.FCStd](parts/fixtures/CoolingTrial.FCStd) isolates just the 17 additions, including four copper and mask witnesses. [C02.csv](reports/C02.csv) identifies all seven removed features. The two configurations are mutually exclusive.

![C02 stepped copper bridge above its four top pads and two isolated AlN interfaces on Power](views/C02.png)

The [24 V, 240 W DC clean high-loss demand](../verification/analysis/Thermal.csv) assigns 4.896 W per low-side switch including the full switching penalty and 0.458 W per high side. The 125 °C target allows 13.275 K/W at a fixed 60 °C reference. [Conduction](reports/Conduction.csv) separates individual paths. [Bridge](reports/Bridge.csv) couples four junctions, two low-side drains and two shared collector nodes. The fixed boundary is the **roof temperature**, requiring its own sink and airflow margin.

| Collector configuration | Roof °C | Q502 °C | Q602 °C | Margin to 125 °C |
|---|---:|---:|---:|---:|
| Installed 6061 cap | 60 | 167.59 | 160.06 | −42.59 |
| C02 idealized interfaces | 60 | 117.35 | 115.09 | +7.65 |
| C02 with 3 K/W additional contact loss per modeled path | 60 | 122.95 | 120.50 | +2.05 |
| C02 warm roof | 70 | 127.35 | 125.09 | −2.35 |
| C02 adverse contact, spreading and roof | 70 | 151.34 | 148.97 | −26.34 |

Both configurations use a 0.70 lower copper plate, 0.45 isolating pads and a narrow upstand around the board edge. The installed upper path has 0.45 pads and a 4.50 aluminum bridge to the roof with a PEEK guard. C02 uses 0.30 pads, a stepped 4.65 copper cap, 0.20 roof interface and a separate 5.20 × 1.95 × 0.50 AlN tile at each masked switch zone. Each tile has 0.10 dielectric bonds on both faces. The [zone screen](reports/FootZone.csv) found all 4,200 samples per foot on actual front fills at 0.05 spacing. Keep the mask intact. Copper and mask are positional witnesses only. Confirm finished heights, vias, isolation, ceramic overhang, pressure limits, stray capacitance and clearance to the gate network.

The [network](tools/bridge.py) assumes 20 K/W junction-to-top, 0.8 to drain, and five effective Ø0.38 barrels with 0.025 plating per low side. It optimistically assumes continuous backside collection. The C02 screen uses 6 W/(m·K) interfaces, 0.025 mask and a 1.825 lateral run through 4.5 × 0.07 copper. The adverse case uses three barrels, 3 W/(m·K), 0.035 mask, 3.50 run and added contact loss. No installed conductivity or spreading has been measured. The individual coil cradle path adds 2.20 K/W before winding, contact and floor spreading losses. D503/D504 retain S26 interfaces. Confirm all channels together, including shunts, airflow obstruction, failed fan, hot ambient, voltage isolation and thermal cycling. Neither cooling configuration qualifies operation.

## Kit and expansion

![Deployed head and 450 W dry carrier, three stations, coded tail and all six clamps](views/Deployed.png)

The bench row starts at X0, 86 and 172. The head starts at −80 and the tail at 258. Packed origins shift by (24, 6, 6). Both assemblies include ten designed board copies across six projects, six clamps and [six Ø6.5 leads](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/harnesses/Coils.csv) with nominal stored lengths 470.643 positive and 487.564 negative. The 25.6787 stored radius misses a provisional 4D limit by 0.3213. The [hybrid cable section](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/manufacturing/harnesses/) lacks tolerance margin. Verify cable construction, stowage, terminal strain and connectors. The [1,500 W class study](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/studies/kit-tolerances/Expansion.step) replaces the entire compact appliance carrier at the unchanged head interface. Its separate 520 × 282 × 109 envelope and additional bank stay outside the compact order.

![Open transit case with the top tray and one lead set exposed](views/Packed.png)

**[Nominal occupied case](reports/Case.csv) · 314 × 282 × 224 · 19.834752 L.** Covers and restraints are included. Batteries and spares are separate. Independent high-side limits reach 20.068977 L. A proposed conditioned gauge including instrument uncertainty yields 19.957550 L, rising to 20.041457 L under the +20 K expansion sensitivity. The [I1 study](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/kit-tolerances/) still has 1,964 loose installation envelopes outside these represented assemblies. Bank protection, receivers, terminations, external routing, reserved blocks and [station floorplan](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/source-floorplan/) omissions remain open. This model cannot establish a complete under-20 L electrical installation.

## Repeat checks

Run from this directory with Debian FreeCAD 1.0, KiCad 9 Python bindings, NumPy and Blender 4.3 for views. The [rebuild wrapper](rebuild.sh) isolates preferences and temporary meshes. Full rebuilds regenerate files here and can take tens of minutes.

The default `bash rebuild.sh` runs `verify`. It compares fresh FCStd and STEP readbacks with the saved `*Reopen.csv` reports for Source, Packed and Deployed. A missing or changed report fails verification. Only `geometry` and `all` replace these reports. Run regeneration in a separate worktree and review the differences.

```sh
bash rebuild.sh audit      # Live KiCad extraction, stored fit, pose and inventory checks
bash rebuild.sh verify     # Also reopen all three main native and STEP assemblies
bash rebuild.sh geometry   # Rebuild geometry, trial files and evidence, then verify
bash rebuild.sh views      # Recreate the six illustrations and C02 context
bash rebuild.sh all        # Full rebuild, readback and rendering
```

The readback compares every native member's bounds, volume, deck and solids against its inventory. It tests the source spreadsheet at 30 and 0 mm, validates STEP shapes and compares aggregate counts, volumes and bounds. The fast regression verifies all three station copies in both poses against Source and the remaining kit hardware against K01. The individual risk trials are intentionally retained even when they fail.
