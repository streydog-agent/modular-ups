# DP1 | Dual-phase LM5170-Q1 source

**Select two Coilcraft AGP2923-103KL, 10 µH each, per source.** Each battery keeps one current request, one fixed clock position and one removable pair of Power and Control boards. Three sources give six windings and six interleaved phases. The 450 W AC target remains unqualified.

**HOLD for engineering review.** Keep JP602, R535, R546, R8405 and R8408 open. No ordering, fabrication, assembly, programming, battery connection or energized operation. No operating limits have been released. Earlier revisions and their wiring, cost, clock and qualification records do not authorize DP1.

![FreeCAD cutaway of the two boards and independently supported coils](mechanical/views/Station.png)

## Open the redesign

In the combined archive, start with the illustrated DP1-Review.pdf at archive root. Open the following native documents directly after extracting the complete directory. Use KiCad 9 with its stock libraries and FreeCAD 1.0. The small KiCad and FreeCAD archives are viewing and editing subsets. The combined archive includes the offline calculations, comparison fixtures and selected project inputs for replay.

| Task | Starting file | What to inspect |
|---|---|---|
| Power conversion | [Power.kicad_pro](kicad/Power/Power.kicad_pro) · [schematic](kicad/drawings/Power-Schematic.pdf) · [six copper layers](kicad/drawings/Power-Copper.pdf) | U501, both Kelvin shunts, SW1/SW2, gate pairs, D503, protection and C502 |
| Isolation and controls | [Control.kicad_pro](kicad/Control/Control.kicad_pro) · [schematic](kicad/drawings/Control-Schematic.pdf) · [six copper layers](kicad/drawings/Control-Copper.pdf) | Q561/Q562, Q01 aggregate R501, independent trip, clock receiver and open permits |
| Station details | [Source.FCStd](mechanical/Source.FCStd) · [STEP](mechanical/Source.step) | Expand the Power, Control, Conductors, L501 and L502 groups. The enclosure starts hidden. Change Review.B2 from 0 to 30 mm for an inspection view. Return to 0 mm before measuring. |
| Three-source integration | [Packed.FCStd](mechanical/Packed.FCStd) · [Deployed.FCStd](mechanical/Deployed.FCStd) | Lid and Clips start hidden in Packed. Use Space to toggle groups. Both kit poses retain the installed baseline cooling. |
| Alternate cooling | [C02.FCStd](mechanical/C02.FCStd) · [replacement STEP](mechanical/CoolingTrial.step) | The full-source prototype replaces seven baseline features. The separate STEP contains only 17 additions. |
| Fixed clock slots | [Timing.svg](sync/Timing.svg) · [RTL](sync/dp1.v) · [receiver comparison](sync/review.c) | Nominal interleaving and inhibited review logic. No deployable image. |

[KiCad board guide](kicad/README.md) · [Mechanical coordinates and readback](mechanical/README.md) · [Independent review](review/README.md) · [Phase contract](sync/README.md)

## Why 10 µH

Mouser US prices via ECIA TrustedParts, 26 December 2026 UTC. Six parts at the one-piece tier. [Offers](magnetics/Offers.csv) lists prices, stock, packaging, sources and response digests. [Coilcraft 932](https://www.mouser.com/datasheet/2/597/agp2923-253102.pdf) supplies the 25 °C current at 10% loss of inductance. The model compares equal winding currents at 24 V stage input, 49.75 V switching span, 240 W demand and 88% assumed efficiency, 100 kHz per leg. Trial inductance is 0.90 × 0.90 × nominal for tolerance and bias.

| Part | Nominal | Each | Six | Trial L | Peak / winding | Sum ripple pp | 10% drop |
|---|---:|---:|---:|---:|---:|---:|---:|
| [AGP2923-472KL](https://www.trustedparts.com/en/search/AGP2923-472KL) | 4.7 µH | $8.39 | $50.34 | 3.807 µH | 19.256 A | 13.574 A | 63 A |
| [AGP2923-103KL](https://www.trustedparts.com/en/search/AGP2923-103KL) | **10 µH** | **$9.55** | **$57.30** | **8.100 µH** | **13.201 A** | **2.511 A** | **30 A** |
| [AGP2923-153KL](https://www.trustedparts.com/en/search/AGP2923-153KL) | 15 µH | $8.39 | $50.34 | 12.150 µH | 10.794 A | 0.695 A | 20.5 A |

The $6.96 premium buys an 81.5% modeled input ripple reduction versus 4.7 µH and lower bridge peak current. The 15 µH part has lower ripple but loses 30% of L at 24.5 A, below the 27 A transient comparison. The 10 µH part has a feasible candidate current-limit resistor range in the specific corner study. A 10% downward shift in its 30 A point would consume all the room-temperature margin. Verify actual differential inductance under heat, bias and transient stress. There is no guaranteed 8.1 µH floor.

**$98.90 covers three priced lines only.** Six coils cost $57.30, twelve BSC035N10NS5ATMA1 bridge MOSFETs cost $25.56 and ten CSS4J-4026K-5L00F shunts cost $16.04. The tenth shunt is spare. The price break saves $5.65 versus pricing nine. Confirm the factory shunt option and rating. Board costs, other parts, structural and thermal hardware, formed strips, assembly, screening, shipping and taxes remain outside the subtotal.

[Price evidence and alternate families](magnetics/README.md) · [Line extensions](magnetics/Cost.csv) · [Electrical assumptions](analysis/README.md) · [Waveforms](analysis/Waveforms.csv) · [Mechanical changes](mechanical/Delta.csv)

## Interface and timing

* Control R501 measures the aggregate ahead of J562 to J589. On Power, R591 feeds J591 to L501 to J551 (SW1), and R592 feeds J592 to L502 to J590 (SW2). Each 5 mΩ phase shunt has its own protected Kelvin pair to U501. R501's Kelvin outputs remain diagnostic. The separate trip uses its force pads. Four formed phase conductors and the common feed replace the earlier single-winding arrangement.
* SYNCIN stays on J675 to J575. OPT at VCCA_D selects a 180° partner. Nominal phase pairs are 0°/180°, 120°/300° and 240°/60°. Rounded CH1/CH2 ticks are 0/500, 333/833 and 667/167 out of 1,000. The 90° SYNCOUT monitor returns on J581 to J681. Do not cascade it. A valid cold vacancy leaves two empty slots. A broken through-path, live loss or a lost leg requires a latched stop.
* A plausible feedback pulse can pass the digital checks even with no conversion. Prove both gate pairs, signed winding currents, command and veto behavior independently. No live reassignment, hot exchange or automatic restart.

## What still blocks release

1. **Fast faults and overvoltage.** The single-leg 32 V, 20 A, 8.1 µH, 1 µF probe reaches 27 A in 1.151 µs. There is no proven interruption path. A two-crest stop with R580 open can reach 69.534 V in the model. Both switch clamps, isolation, energy absorption, pickup, stability and loss of one phase need independent engineering proof. At three 24 V posts the reserved 450 W case requires 12.021 A per source, above nominal command.
2. **Hot copper and common returns.** The [updated balance](review/Balance.csv) supersedes the 4 mΩ estimate for the selected hot DC sensitivity. Partial charge paths alone reach 4.703/4.062 mΩ. At 24 V, 240 W DC and 100 µΩ per termination, clean boost demand rises from 11.463 to 11.518 A, with 11.865 A at the post. Worn demand is 11.886 A against 11.680 A nominal command. A separate parallel-return trial diverts 1.130 A through J571/J671. Resolve return isolation, asymmetric gate and Kelvin routing and the 7.54 mm R529 bond distance.
3. **Board rules and tool access.** Native ERC, DRC, unconnected and parity counts are zero at project severities, including DRC after zone refill. Enabling all five ignored rule classes on temporary copies gives [32 Power warnings](package/Warnings.csv), zero on Control. Thirty are footprint-name filters covering 24 lands, four SOD-323 diodes and two Q01 shunts. The other two are non-plated D503/D504 holes inside the rear C502 courtyard. They are [2.59 mm off the diode tab axes](../consolidation/mechanical/Formed.csv). **Keep these bores clear. No through-fasteners.** Verify package drawings, fabrication limits, U501 filled and capped vias, and the accessible joint sequence. All ten formed connections fail the closed straight-probe check.
4. **Cooling and fit.** The installed high-loss Q502 estimate is 167.6 °C at a 60 °C roof versus a 125 °C target. C02 gives 117.3 °C under idealized assumptions and 127.3 °C at a 70 °C roof. Neither is qualified. A 0.45 mm movement can cause interference. Maximum-width bodies have 0.015 mm per side and the bed allowance is below the height tolerance. The three stations repeat on 86 mm pitch. The 314 × 282 × 224 mm case occupies 19.835 L nominal and 20.069 L at independent upper tolerances. The 1,964 unplaced K01 envelopes remain unresolved. Nominal fit covers only the represented parts.

## Offline replay

Run from the repository root or the extracted DP1-Dual-Phase directory, one level above this file. Verify the archive before opening files in editors. Each ZIP includes its own SHA256SUMS. The external DP1-SHA256SUMS.txt covers the three ZIPs, PDF and preview. The combined archive carries selected frozen inputs at their repository paths. Earlier project documents can link beyond this subset. Use the full repository for those histories. External tool binaries and live price pages are excluded.

```sh
# In an extracted archive
sha256sum --check --quiet SHA256SUMS

# Verification on Linux, with assertions enabled
python3 -B dual-phase/magnetics/check.py --check
(cd dual-phase/kicad && /usr/bin/python3 -B verify.py)
python3 -B dual-phase/package/extra_rules.py
python3 -B dual-phase/analysis/check.py --check
python3 -B dual-phase/sync/check.py --check
bash dual-phase/mechanical/rebuild.sh audit
bash dual-phase/review/check.sh

# Slower native and STEP readback. Use a working copy.
bash dual-phase/mechanical/rebuild.sh verify
```

Use Python 3.10+, NumPy and SciPy, KiCad CLI and matching pcbnew 9.0.2, FreeCAD 1.0 with Debian Python modules, GCC with UBSan, the Arm embedded GNU C compiler, Icarus 12 and Yosys 0.52 with ABC. See [logic tooling](../firmware/kit/README.md). Source regenerators are described in the native project guides above. Full CAD regeneration uses Blender 4.3 for the views. Regeneration can overwrite outputs. Work in a disposable copy.

To rebuild this handoff use ReportLab, PyMuPDF, Pillow, KiCad CLI and Open Sans TTF in the standard Debian directory. The builder uses the current native projects and committed tables. Recheck all narrative conclusions if those inputs change.

```sh
out="$(mktemp -d)"
python3 -B dual-phase/package/brief.py "$out"
python3 -B dual-phase/package/bundle.py "$out"
(cd "$out" && sha256sum --check DP1-SHA256SUMS.txt)
```
