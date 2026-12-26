# DP1 · Formed copper links

[Hardware](../README.md) · [Release status](requirements.md) · [Offline checks](workflow.md#offline-checks) · [Original PDF source](https://github.com/streydog-agent/modular-ups/blob/998960286ecdc7aae940325cd10ee413f7c4364e/dual-phase/package/brief.py)

**Engineering HOLD.** DP1 is the baseline for the dual-phase design. Four formed copper links connect two separately supported inductors to each Power board. The installed switch cooling fails the high-loss screen.

The [station model](../mechanical/Source.FCStd) shows Power, Control, the formed conductors and two independent winding supports. [C02](../mechanical/parts/fixtures/C02.FCStd) is a cooling trial. Both kit poses retain the baseline cooling. Set `Review.B2` to 30 mm for an exploded view and restore 0 mm before measuring.

| Power assembly | Cooling trial |
| --- | --- |
| ![The Power board and its off-board conductors](../mechanical/views/Power.png) | ![Cooling trial](../mechanical/views/C02.png) |

[Board checks](../electronics/README.md) · [Station geometry](../mechanical/README.md) · [Independent review](../verification/review/) · [Timing and inhibits](../firmware/sync/)

## Why 10 µH

Mouser US prices via ECIA TrustedParts, 26 December 2026 UTC. Six parts at the one-piece tier. [Offers](../verification/magnetics/Offers.csv) lists prices, stock, packaging, sources and response digests. [Coilcraft 932](https://www.mouser.com/datasheet/2/597/agp2923-253102.pdf) supplies the 25 °C current at 10% loss of inductance. The model compares equal winding currents at 24 V stage input, 49.75 V switching span, 240 W demand and 88% assumed efficiency, 100 kHz per leg. Trial inductance is 0.90 × 0.90 × nominal for tolerance and bias.

| Part | Nominal | Each | Six | Trial L | Peak / winding | Sum ripple pp | 10% drop |
|---|---:|---:|---:|---:|---:|---:|---:|
| [AGP2923-472KL](https://www.trustedparts.com/en/search/AGP2923-472KL) | 4.7 µH | $8.39 | $50.34 | 3.807 µH | 19.256 A | 13.574 A | 63 A |
| [AGP2923-103KL](https://www.trustedparts.com/en/search/AGP2923-103KL) | **10 µH** | **$9.55** | **$57.30** | **8.100 µH** | **13.201 A** | **2.511 A** | **30 A** |
| [AGP2923-153KL](https://www.trustedparts.com/en/search/AGP2923-153KL) | 15 µH | $8.39 | $50.34 | 12.150 µH | 10.794 A | 0.695 A | 20.5 A |

The $6.96 premium buys an 81.5% modeled input ripple reduction versus 4.7 µH and lower bridge peak current. The 15 µH part has lower ripple but loses 30% of L at 24.5 A, below the 27 A transient comparison. The 10 µH part has a feasible candidate current-limit resistor range in the specific corner study. A 10% downward shift in its 30 A point would consume all the room-temperature margin. Verify actual differential inductance under heat, bias and transient stress. There is no guaranteed 8.1 µH floor.

**$98.90 covers three priced lines only.** Six coils cost $57.30, twelve BSC035N10NS5ATMA1 bridge MOSFETs cost $25.56 and ten CSS4J-4026K-5L00F shunts cost $16.04. The tenth shunt is spare. The price break saves $5.65 versus pricing nine. Confirm the factory shunt option and rating. Board costs, other parts, structural and thermal hardware, formed strips, assembly, screening, shipping and taxes remain outside the subtotal.

[Price evidence and alternate families](../verification/magnetics/README.md) · [Line extensions](../verification/magnetics/Cost.csv) · [Electrical assumptions](../verification/analysis/README.md) · [Waveforms](../verification/analysis/Waveforms.csv) · [Mechanical changes](../mechanical/reports/Delta.csv)

## Interface and timing

* Control R501 measures the aggregate ahead of J562 to J589. On Power, R591 feeds J591 to L501 to J551 (SW1), and R592 feeds J592 to L502 to J590 (SW2). Each 5 mΩ phase shunt has its own protected Kelvin pair to U501. R501's Kelvin outputs remain diagnostic. The separate trip uses its force pads. Four formed phase conductors and the common feed replace the earlier single-winding arrangement.
* SYNCIN stays on J675 to J575. OPT at VCCA_D selects a 180° partner. Nominal phase pairs are 0°/180°, 120°/300° and 240°/60°. Rounded CH1/CH2 ticks are 0/500, 333/833 and 667/167 out of 1,000. The 90° SYNCOUT monitor returns on J581 to J681. Do not cascade it. A valid cold vacancy leaves two empty slots. A broken through-path, live loss or a lost leg requires a latched stop.
* A plausible feedback pulse can pass the digital checks even with no conversion. Prove both gate pairs, signed winding currents, command and veto behavior independently. No live reassignment, hot exchange or automatic restart.

## What still blocks release

1. **Fast faults and overvoltage.** The single-leg 32 V, 20 A, 8.1 µH, 1 µF probe reaches 27 A in 1.151 µs. There is no proven interruption path. A two-crest stop with R580 open can reach 69.534 V in the model. Both switch clamps, isolation, energy absorption, pickup, stability and loss of one phase need independent engineering proof. At three 24 V posts the reserved 450 W case requires 12.021 A per source, above nominal command.
2. **Hot copper and common returns.** The [updated balance](../verification/review/Balance.csv) supersedes the 4 mΩ estimate for the selected hot DC sensitivity. Partial charge paths alone reach 4.703/4.062 mΩ. At 24 V, 240 W DC and 100 µΩ per termination, clean boost demand rises from 11.463 to 11.518 A, with 11.865 A at the post. Worn demand is 11.886 A against 11.680 A nominal command. A separate parallel-return trial diverts 1.130 A through J571/J671. Resolve return isolation, asymmetric gate and Kelvin routing and the 7.54 mm R529 bond distance.
3. **Board rules and tool access.** Native ERC, DRC, unconnected and parity counts are zero at project severities, including DRC after zone refill. Enabling all five ignored rule classes on temporary copies gives [32 Power warnings](../electronics/Warnings.csv), zero on Control. Thirty are footprint-name filters covering 24 lands, four SOD-323 diodes and two Q01 shunts. The other two are non-plated D503/D504 holes inside the rear C502 courtyard. They are [2.59 mm off the diode tab axes](https://github.com/streydog-agent/modular-ups/blob/1b243a9223437bb2b394ae6264abda0041835a56/consolidation/mechanical/Formed.csv). **Keep these bores clear. No through-fasteners.** Verify package drawings, fabrication limits, U501 filled and capped vias, and the accessible joint sequence. All ten formed connections fail the closed straight-probe check.
4. **Cooling and fit.** The installed high-loss Q502 estimate is 167.6 °C at a 60 °C roof versus a 125 °C target. C02 gives 117.3 °C under idealized assumptions and 127.3 °C at a 70 °C roof. Neither is qualified. A 0.45 mm movement can cause interference. Maximum-width bodies have 0.015 mm per side and the bed allowance is below the height tolerance. The three stations repeat on 86 mm pitch. The 314 × 282 × 224 mm case occupies 19.835 L nominal and 20.069 L at independent upper tolerances. The 1,964 unplaced K01 envelopes remain unresolved. Nominal fit covers only the represented parts.

[Packed view](../mechanical/views/Packed.png) · [Deployed view](../mechanical/views/Deployed.png) · [Return to hardware](../README.md)
