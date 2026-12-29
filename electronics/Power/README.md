# C1 · battery station Power

**Engineering schematic · inhibited · HOLD.** Follow the top row from the battery shunt through K402, the two boost phases and K501 to the shared bus. Either end can supply the 12 V converter. Power derives the 10 V gate rail locally. The [Control board](../Control/README.md) returns logic power and commands the switches.

**[Power schematic](../drawings/Power-Schematic.pdf)** · [Gate supply on sheet 10](GateBias.kicad_sch) · [Feedback and enable margins](Limits.md#local-gate-supply) · [Current layout](../../physical/Power/Power.kicad_pcb)

**[Electrical block diagram and component index](Blocks.pdf)** · [Editable Inkscape drawing](Overview.svg) · [Control board](../Control/README.md)

[![Power board battery and bus paths, supplies, drive commands, trips and measurements](Overview.svg)](Blocks.pdf)

Start with the battery at the upper left. Follow the brown arrows through both relays to the 48 V bus. Tap any colored block in the PDF to see its connections. The tabs lead to A for supply taps and returns, B for relays and precharge, C for conversion and storage, D for commands and trips, E for measurements and the battery test, and **F for the 10 V regulator and power-good path**. Red dashes mark inhibits. A dot marks a junction. Grouped signals use separate conductors.

**Do not mix revisions.** J583 receives the early MR_OK request from Control J683. R91701 stays open. D8201 feeds U8201, a TPS7A25 linear regulator set to 9.993 V. Pin 3 returns 3.3 V power-good status through J570 to Control J670. The internal LM5170 cutoff handles severe undervoltage. Neither circuit detects excess VCC. Check [brownout behavior](Limits.md#what-replaces-the-voltage-window) before enabling the supply. The earlier connection used that same wire for gate voltage in the opposite direction.

The nine-page [drawing](Overview.svg) follows the [KiCad source at 2f58982](https://github.com/streydog-agent/modular-ups/tree/2f58982/electronics/Power). The last two pages assign every [active reference](Population.csv) to one of 59 blocks. There are 228 board parts, four chassis resistors, 50 lands including probes and mounts, and eight open links. The [historical comparison](Netlist.csv) also lists 57 retired references excluded from this map. The page numbers beside block names identify the [schematic sheets](../drawings/Power-Schematic.pdf). Check the [706 pin assignments](Pins.csv), [39 terminals](Endpoints.csv) and [31 Control connections](../../docs/relay-pairs.csv) against any future revision.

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
| 10 GateBias | U8201 feeds U501 and the loss clamp. Its PG pin reports startup and low output to Control via J570. |

**Keep eight physical openings.** R91701 inhibits gate bias. JP401 interrupts the converter feed after both input branches. R97700 inhibits remote ON. R97702 blocks the battery load pulse. R97701 and R90188 interrupt the two winding requests. R90190 and R90198 interrupt the two resistor-switch commands. Both field sources can still energize BRICK_IN and sense circuits. All existing Control inhibits remain in force. No link population, fabrication, powered test or firmware release.

## Schematics and evidence

* [Interface ownership](Boundary.md), [direct and field endpoints](Endpoints.csv), [pin-level export](Pins.csv), [component accounting](Population.csv) and [candidate BOM](BOM.csv).
* [Physical candidates](Packages.md), [pad checks](Pads.csv), [old-board comparison](Netlist.csv) and [reported layout discrepancies](LayoutGap.csv). The PCB beside these sheets is a retired comparison fixture. Use [physical/Power](../../physical/Power/README.md) for routing, placement and occupied STEP.
* [Engineering screens and open risks](Limits.md) cover the [load pulse](Pulse.csv), precharge, fault and bias examples.

Run from this directory with KiCad 9, its footprint libraries and Python 3 available.

```sh
python3 -B draw.py --check
python3 -B check.py --check
```

Edit [Boost](Boost.kicad_sch) natively. Edit [raw.py](raw.py), [force.py](force.py), [measure.py](measure.py) and [ports.py](ports.py) for generated circuits. Use `python3 -B draw.py` and then `python3 -B check.py --write` to regenerate and audit exports. The optional `--power-only` on the second command skips live Control integration. The default check runs ERC, reads a fresh KiCad XML and fitted BOM, compares every pin, tests critical mutations, audits pad numbers and tracks historical PCB mismatch. None of these checks measure current, temperature or actual interruption.
