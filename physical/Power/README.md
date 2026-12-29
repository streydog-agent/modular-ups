# Distributed station Power PCB

**Engineering HOLD.** No build, programming, connection to a pack or energization. JP401, R90188, R90190, R90198, R91701, R97700, R97701 and R97702 stay open. The as-drawn station cannot supply the inverter.

Open [Power.kicad_pcb](Power.kicad_pcb) with its adjacent KiCad 9 project and library table. [Power.kicad_sch](../../electronics/Power/Power.kicad_sch) is the sole electrical source. The old PCB alongside those sheets belongs to a different circuit.

- [15-page A2 review](Review/Power-review.pdf) includes both reference maps, all six copper layers, comparison views, switch and feedback routing, four film current studies and barrel loading. [Front](Review/Power-top.png), [underside](Review/Power-bottom.png) and [assembly](Review/Power-assembly.png) are native KiCad renders.
- [Assembly.csv](Assembly.csv) records all 292 positions, angles, face, fit state and clearance budgets. [Terminals.csv](Terminals.csv) gives wire coordinates. [Pairs.csv](Pairs.csv) ties marks 01–31 to Control. [Polarity.csv](Polarity.csv) checks eight capacitors and [Mechanical.csv](Evidence/Mechanical.csv) names each mechanical delta.
- [Review.md](Review.md) records geometry, fabrication conditions, thermal and routing evidence, adverse results and open work for #117. [Power.step](Power.step) contains 228 mounted envelopes. The case and wire hardware must use the clearance budgets too.

## Recheck from this folder

Use KiCad 9.0.2 with its standard footprint library and system Python with pcbnew, NumPy, SciPy and pycairo. Keep temporary outputs outside the checkout. Use a Python with CadQuery 2.7 for the independent solid check.

```sh
work=$(mktemp -d)
/usr/bin/python3 -B layout.py --check --work "$work/verify"
/usr/bin/python3 -B fabrication.py "$work/cam"
python3 -B variance.py
python3 -B demand.py
python3 -B transfer.py
/usr/bin/python3 -B validation.py
/usr/bin/python3 -B paths.py
python3 -B occupied.py --native
python3 -B occupied.py
```

The checker stages the canonical schematic beside the PCB, checks all DRC severities, schematic parity, native XML, fitted packages and recovered service marks. The CAM check compares temporary X2 mask and paste plots to all pad shapes. A default layout run rebuilds in scratch. The explicit `--solve` option explores low-current routing, while `--write` replays the reviewed [Tracks.csv](Tracks.csv). Use the exact Git history for the frozen-source check and before/after figure.

### Reproduce the sheet study and review atlas

```sh
/usr/bin/python3 -B evaluate.py --scale 16 --out "$work/fine" --fields E12_S03 T12_S03 T24_S03 ILLEGAL_leg1 --failure
/usr/bin/python3 -B evaluate.py --scale 8 --out "$work/coarse" --fields T12_S03
/usr/bin/python3 -B evaluate.py --scale 8 --out "$work/nominal" --temperature 20 --outer .035 --inner .0175 --wall .018
/usr/bin/python3 -B evaluate.py --scale 8 --out "$work/rear" --temperature 100 --contact-face 5 --contact .50 --wall .012
/usr/bin/python3 -B summarize.py "$work"
/usr/bin/python3 -B atlas.py "$work/fine" --output "$work/review.pdf"
```

Allow several minutes and multiple GB of RAM for sparse factorizations. Summary comparisons use the locally serialized precision. Compare residuals and engineering values separately if sparse-library versions differ. The `render.py` command refreshes the three high-quality PNGs. Rendering time and antialiasing depend on the host.

## Mechanical models and attribution

[models.py](models.py) uses CadQuery 2.7 to construct simplified package bodies and contact envelopes. Electrical loss, thermal resistance, creep, mechanical retention and solder integrity cannot be inferred from the STEP solids. Use the assembly ledger for maximum clearance budgets. The six reused STEP files under [Power/Shapes](../../electronics/Power/Shapes) retain the original engineering datums.

[packages.py](packages.py) derives the local land libraries from the distributed Power project and KiCad Community footprints. Every copper, mask and paste pad expression is kept intact. The customized libraries replace only silkscreen primitives and STEP associations. Stock-derived libraries are adapted under [CC BY-SA 4.0 with the KiCad exception](../../electronics/Footprints-COPYRIGHT), © 2025 KiCad Community. Project-specific envelopes and board graphics are separate from those upstream lands.
