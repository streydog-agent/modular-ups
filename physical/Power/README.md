# Distributed station Power PCB

**HOLD for layout review.** Do not order, fit a link, power the board or connect a pack. JP401, the six 0 Ω options and R91701 (4.7 kΩ) remain unpopulated. The isolated switch bodies have functional copper keepouts. The assembly has no certified isolation, thermal limit or available-current rating.

Open [Power.kicad_pcb](Power.kicad_pcb) in KiCad 9. The only electrical source is the [distributed Power project](../../electronics/Power/Power.kicad_sch). The historical board alongside that schematic belongs to another circuit. [Assembly.csv](Assembly.csv) lists every position, rotation and clearance budget. [Terminals.csv](Terminals.csv) locates the hand-soldered lands. Board coordinates are millimetres from the top-left corner as seen from F.Cu. X increases right and Y down. A back-side footprint at zero rotation is mirrored about local X.

## First connected layout

This revision preserves the first clean, filled route for comparison during refinement. It includes hand-routed force copper, current sense, switching, local returns, bypass, bias, precharge and relay loops. The [additional signal paths](Tracks.csv) can be replayed without a new search. No stock library legend is printed at this stage. Placement and routing, board markings and fabrication evidence remain under review.

Run `/usr/bin/python3 -B physical/Power/layout.py --check` with KiCad 9 and its standard library. It stages a copy beside the canonical sheets, runs all native DRC severities with schematic parity and checks every signal pad against an independent XML netlist. The project has no DRC exclusions or muted rule types. A plain invocation rebuilds from source in a temporary tree. Add `--work` with a fresh path outside the checkout to retain the results. The explicit `--solve` exploration starts a new route for low-current signals in scratch. Only the reviewed CSV is replayed by `--write`.

## Mechanical models and attribution

[models.py](models.py) uses CadQuery 2.7 to construct simplified package bodies and contact envelopes. Electrical loss, thermal resistance, creep, mechanical retention and solder integrity cannot be inferred from the STEP solids. Use the assembly ledger for maximum clearance budgets. The six reused STEP files under [Power/Shapes](../../electronics/Power/Shapes) retain the original engineering datums.

[packages.py](packages.py) derives the local land libraries from the distributed Power project and KiCad Community footprints. Every copper, mask and paste pad expression is kept intact. The customized libraries replace only silkscreen primitives and STEP associations. Stock-derived libraries are adapted under [CC BY-SA 4.0 with the KiCad exception](../../electronics/Footprints-COPYRIGHT), © 2025 KiCad Community. Project-specific envelopes and board graphics are separate from those upstream lands.
