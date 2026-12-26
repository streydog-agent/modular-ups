# #53 · Clock entry selection

**Select the front entry for the I1 layout study. Keep the installation on hold.** The old through-wire interface leaves 0.10 mm behind a 0.7 mm hole. Allowing 1 mm joint height and 0.2 mm stack movement leaves a 1.10 mm deficit. A 90° rear bend adds a further unmodelled conflict. The alternative moves all nine joints to front copper. Use one transmitter and one combined tail. Do not mix either board with the other floor, contacts or wire exits.

[Dimensioned views, page 3](../../consolidation/interfaces/Interfaces.pdf) · [Front project](../../consolidation/head/) · [Alternative board](../../boards/clock/) · [Lead schedule](Leads.csv) · [Stack](Stack.csv)

Run `/usr/bin/python3 -B compare.py` with KiCad 9 pcbnew. The check reads both board files directly, requires 63 identical reference/pin/net assignments and all 14 clock segment coordinates, layers and widths to match, verifies the 9 hole removals and checks every lead against the mating board or designated isolated supply. [Pins.csv](Pins.csv) and [Tracks.csv](Tracks.csv) give the comparison. The 77 × 40 mm boards use u right and v down in front view. The opposite view uses 77 − u. Only J3805 moves laterally, from 65 to 66.3. Rear wire holes become rectangular or rounded 1.6 × 3.0 lands on a 4 mm pitch. The pin-1 indicator and actual key need a final mirror inspection at both ends.

| Interface | From front | Peer | Open work |
|---|---|---|---|
| J3801.1–4 | Floating 5 V, A, B, floating return | First Control J1801.1–4, each J1802 to next J1801, final A/B to Tail J1806 | Keep both supply contacts insulated at the end. The 146.756–181.030 mm centreline budgets include sharp insert turns. |
| J3804.1–3 | CLK3_H, HEAD_RET, active-high CLK_RST | Supervisor J2205.1–3 | The 9.5 mm boundary leads still need **at least** 87.350–91.451 mm farther straight-line reach to the retained pose, plus bends and relief. |
| J3805.1–2 | CLK5_ISO, CLK_R_ISO | [S18](../../consolidation/interfaces/schematics/HeadBias/) protected floating output | The 19.7 mm runs reach the overlay boundary. Converter, protected tail and grips are unplaced. |

## Fit and service

The [overlay](../../consolidation/head/Head.FCStd) places the copper at (−51 + v, 46 + u, 10.7), rear laminate Z9.1, on an insulating 41.2 × 78.2 × 1.7 carrier. A 42 × 79 pocket at (−52,45) is 1.6 deep with 2.4 remaining. With identical material, width and span the simple in-plane conductance ratio is 2.4/4 = 0.60 and rectangular flexural rigidity ratio is 0.60³ = 0.216. The insulating support and adhesive change the thermal path. Require a revised thermal map, load distribution and stiffness check around the recess, including corners and fasteners. Prior zero nominal overlap does not include these effects.

Reserve 1.7 × 3.2 × 1.35 front fillets above 0.06 copper. Use the reviewed 1.5 jacket envelope and nested 4.5/7.5/10.5/13.5 bends. The insert paths are only 0.95 square within 1.8 square passages. Insulation and engagement under float remain unproved. The assumed adverse errors consume the full 0.30 spacing between inserts and 0.05 radial clamp allowance. A 0.20 positional error also consumes the 0.17205 lead transition gap. Increase separation, control jacket diameter and qualify stamped radii and strain relief. Require positive wipe with both latches locked, insulation through full movement and both pilots opening before power-contact motion. No insertion or withdrawal while energized. Access only with the lid and upper assembly removed after independently verified cold isolation. Do not transfer pull load through the solder lands.

## Timing handoff

[Comparison.csv](Comparison.csv) reduces both historical sweeps at the same 15 ns criterion. Each row uses 72 cases. No 400 mV recrossing was flagged. Only three positions survive this test, without system authorization.

| Positions | Rear worst ns | Front worst ns | Front failures | Front margin ns |
|---|---:|---:|---:|---:|
| 3 | 4.975 | 5.0125 | 0 | 9.9875 |
| 14 | 29.850 | 29.8875 | 52 | −14.8875 |
| 16 | 34.350 | 34.3875 | 60 | −19.3875 |

For #10, #16 and #23 retain the shorter chain as a review subject only. Recheck source impedance, two 120 Ω terminations, installed pair velocity, launch symmetry, opens and unpowered receiver loading. Require differential TDR, first-to-last threshold delay in both directions at min/max temperature and voltage, duty, jitter, phase and slot skew at actual receiver and logic outputs. Include contact wear, cable variation, ground displacement and RF at every seam. The 15 ns limit includes receiver and threshold uncertainty. Any missing-edge ambiguity or excess skew inhibits dispatch. Longer chains need a demonstrated timing redesign.
