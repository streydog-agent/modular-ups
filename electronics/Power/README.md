# C1 · battery station Power

**Engineering schematic · inhibited · HOLD.** Follow the top row from the battery shunt through K402, the two boost phases and K501 to the shared bus. Either end can supply the 12 V converter. Power derives the 10.62 V gate rail locally. The [Control board](../Control/README.md) returns logic power and commands the switches.

**[Power schematic](../drawings/Power-Schematic.pdf)** · [Gate supply on sheet 10](GateBias.kicad_sch) · [Feedback and enable margins](Limits.md#local-gate-supply)

**Earlier diagram at `469d96c`** · [Electrical block diagram and component index](Blocks.pdf) · [Editable Inkscape drawing](Overview.svg). These files still show gate power arriving on J570. The current [pair contract](../../docs/relay-pairs.csv) uses that land for low-voltage BIAS_OK in the opposite direction. Do not mix revisions.

[![Power board battery and bus paths, supplies, drive commands, trips and measurements](Overview.svg)](Blocks.pdf)

Select a colored block in the PDF to open its detail sheet. A covers supplies and returns, B relays and precharge, C conversion and storage, D commands and trips, and E measurements and the battery test. The last two pages link each reference group to its diagram. Page numbers beside block names refer to the [KiCad sheets](../drawings/Power-Schematic.pdf). Red dashes mark vetoes. Dots mark junctions. Signals grouped on an arrow have separate conductors.

The eight-page [source](Overview.svg) indexed 280 references across 53 blocks at `58b26a2`. The [current schematic](Population.csv) has 312 references including 248 board parts, four chassis resistors, 52 lands including probes and mounts, and eight open links. The [comparison](Netlist.csv) also lists 57 removed references. Keep those out of the index. When updating the map, check the [pin nets](Pins.csv), [39 terminals](Endpoints.csv) and [31 Control connections](../../docs/relay-pairs.csv).

## Schematic sheets

See the [relay architecture](../../docs/relay-450.md) and open [Power.kicad_sch](Power.kicad_sch) as the root in KiCad 9. [Review.md](Review.md) describes the retired baseline.

| Sheet | Function |
|---|---|
| 2 Auxiliary | R9670 measures battery current including local bias. Independently fused battery and P1 diodes supply U9652. START and AUX_HOLD sink the active-low remote input. |
| 3 Input | K402 connects the battery. An opposed MOSFET pair and R414 limit initial charge with K402 open. After transfer, R415 and Q415 provide one measured battery load pulse. |
| 4 Boost | Two synchronized LM5170 phases, local storage, native overvoltage response and power-loss veto. Both high-side drains connect to HV_LOCAL. |
| 5 Legs | Independent signed winding windows pull down nFAULT on either excursion. |
| 6 Export | K501 joins local storage to the bus. A separate opposed pair and R503/R504 equalize across its contacts first. R502 measures signed current in both paths. |
| 7 IsolatedDrive | Two independent floating gate drives for the resistor paths only. |
| 8 Coils | Default-off low-side drivers and coil returns for K402 and K501. |
| 9 Voltage | Four matched-ratio channels to Control for battery, input, storage and P1. |
| 10 GateBias | U8201 feeds U501 and the loss clamp. U8200 returns voltage status to Control via J570. |

**Keep eight physical openings.** R91701 inhibits gate bias. JP401 interrupts the converter feed after both input branches. R97700 inhibits remote ON. R97702 blocks the battery load pulse. R97701 and R90188 interrupt the two winding requests. R90190 and R90198 interrupt the two resistor-switch commands. Both field sources can still energize BRICK_IN and sense circuits. All existing Control inhibits remain in force. No link population, fabrication, powered test or firmware release.

## Schematics and evidence

* [Interface ownership](Boundary.md), [direct and field endpoints](Endpoints.csv), [pin-level export](Pins.csv), [component accounting](Population.csv) and [candidate BOM](BOM.csv).
* [Physical candidates](Packages.md), [pad checks](Pads.csv), [old-board comparison](Netlist.csv) and [reported layout discrepancies](LayoutGap.csv). The PCB is a historical reference. Its tracks do not implement these sheets.
* [Engineering screens and open risks](Limits.md) cover the [load pulse](Pulse.csv), precharge, fault and bias examples.

Run from this directory with KiCad 9, its footprint libraries and Python 3 available.

```sh
python3 -B draw.py --check
python3 -B check.py --check
```

Edit [Boost](Boost.kicad_sch) natively. Edit [raw.py](raw.py), [force.py](force.py), [measure.py](measure.py) and [ports.py](ports.py) for generated circuits. Use `python3 -B draw.py` and then `python3 -B check.py --write` to regenerate and audit exports. The optional `--power-only` on the second command skips live Control integration. The default check runs ERC, reads a fresh KiCad XML and fitted BOM, compares every pin, tests critical mutations, audits pad numbers and tracks historical PCB mismatch. None of these checks measure current, temperature or actual interruption.
