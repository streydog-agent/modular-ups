# Magnetics and component prices

**Study scope.** Apply the [current evidence rule](../../docs/requirements.md#evidence-for-decisions). Historical thresholds, recommendations and pass/fail columns below reproduce the stated trials only. Re-establish limits for the actual parts and operating conditions before making a design decision.

**Use two Coilcraft AGP2923-103KL, 10 µH each, as the DP2 design basis.** Each of the three sources has one winding per 100 kHz phase. The six bodies cost **$57.30** in this US catalog sample. **HOLD** for engineering review. No orders, builds, substitutions or powered work authorized.

[Installed pair and protection study](Station.md) · [Operating map](Envelope.csv) · [Thermal limits](Temperature.csv) · [Extinction](Arrest.csv)

## Why 10 µH

Mouser via ECIA TrustedParts US, retrieved 26 December 2026 UTC. The table holds geometry, core family, tolerance and DC resistance constant. The listed currents correspond to **10%, 20% and 30% inductance reduction at 25 °C** relative to each part's zero-current value.

| Part and listing | µH | Trial µH | Bias points, A | In stock | USD each | Two | Six |
|---|---:|---:|---:|---:|---:|---:|---:|
| [AGP2923-472KL](https://www.trustedparts.com/en/search/AGP2923-472KL) | 4.7 | 3.807 | 63 / 69 / 72 | 186 | 8.39 | 16.78 | 50.34 |
| [AGP2923-103KL](https://www.trustedparts.com/en/search/AGP2923-103KL) | **10** | **8.10** | **30 / 34 / 37** | **259** | **9.55** | **19.10** | **57.30** |
| [AGP2923-153KL](https://www.trustedparts.com/en/search/AGP2923-153KL) | 15 | 12.15 | 20.5 / 23 / 24.5 | 2,230 | 8.39 | 16.78 | 50.34 |

The $6.96 premium per kit buys a useful compromise. At equal voltage and on-time, 4.7 µH gives 2.13 times the 10 µH current ramp. Interleaving can cancel input ripple while each winding still carries its own current. The 15 µH ramp is lower but the 27 A single-leg characterization target exceeds even its published 30% drop point. At 10 µH the room-temperature 10% drop point is 3 A above that target. A hypothetical 10% downward shift of that current consumes all 3 A. **27 A is a stress comparison.** Fault current may exceed it. See the [installed loss model](../thermal/) and [independent review](../review/) for DP2. No operating envelope is qualified.

[Coilcraft 932](https://www.mouser.com/datasheet/2/597/agp2923-253102.pdf) gives ±10% at 300 kHz, 0.1 Vrms. The trial multiplies minimum initial L by 0.90 for a bias sensitivity. This supplies no hot differential minimum. The separate 90% current sensitivity in [Comparison.csv](Comparison.csv) shifts the 10% bias point. Verify installed differential L, mutual coupling, temperature, transient response and both current directions across actual bias and fault excursions. Do not extrapolate the 8.1 µH model beyond characterized conditions or divide a single-leg fault equally between phases.

All three have nominal/max DCR 2.30/2.60 mΩ at 25 °C and reference 19/26 A at 20/40 K rise from 25 °C. The 26 A figure cannot override bias limits. The sheet lists −40 to +140 °C ambient with rated RMS current and +180 °C maximum part temperature. Retain the project's stricter limits. A copper estimate uses 2.60 × (1 + 0.00393 × 75) = 3.366 mΩ at 100 °C. At exactly 6 A RMS per winding the pair dissipates about 0.242 W from this term. Include actual ripple RMS, AC excess, proximity, core, joint and lead-frame heating separately. No verified core loss coefficients or installed thermal data are available.

## Installation and alternatives

[Terminals.csv](Terminals.csv) uses document 932-2's recommended **board top view** relative to the centered pin pattern, X right and Y down, in mm. Reflect Y in a Y-up frame before applying assembly rotations. Pin numbers are project assignments. [Phase paths](../../electronics/PhasePaths.csv) run from R591 or R592 through L501 or L502 directly to SW1 or SW2. No common terminal between windings.

* The body is 26.92 ±0.51 wide, 16.97 maximum deep and 23.24 ±0.51 high. Leads project 3.30 ±0.50. Allow 27.43 × 16.97 × 27.55 including leads. Two bodies weigh 74 g and take 54.86 mm side by side before separation. Check the actual mount, rounded reserve, electrical clearances, nearby metal and strain relief.
* Each body needs two separate force contacts. The tin-silver over copper terminals measure 3.81 × 0.76 on a stagger of 16.51 × 5.23. Recommended rectangular board slots are 4.83 × 1.54. Four Ø1.22 mechanical pins use a 15.90 × 11.38 pattern and Ø2.24 board holes. Keep the supports electrically isolated. The dimensions describe board openings. Check the [plated slots](../../electronics/Mounts.csv), unplated support bores and [independent floor supports](../../mechanical/reports/Supports.csv).
* [Windings.csv](Windings.csv) also compares SER2918H in all three values. Six 10 µH SMD parts cost $44.94 but give a 28 A 10% point and 2.86 mΩ maximum DCR. They require a different mounting interface including the third stability pad. Resolve the listing's 20% vs the manufacturer's 10% tolerance. The 15 µH AGP4233-153ME reaches 45 A at 10% drop but six cost $112.98. Its 40.30 × 36.80 × 33.30 maximum rectangular envelope including leads exceeds the 31 mm reserve depth on every axis. None is a drop-in alternate.

The visible Coilcraft sheets require prior approval for high-risk or medical use. The 932-1 PDF also contains preproduction wording in extracted text that is absent from the rendered footer. Obtain written confirmation of current production status, application approval, controlled drawings and mounting suitability.

## Three priced component lines

[Cost.csv](Cost.csv) retains the three DP1 prices for these unchanged parts. Other rows are mutually exclusive price comparisons. This is a **partial subtotal** for one three-source kit. It excludes the retained Q7801 switches, controllers, passives, boards, frames, wiring, assembly, screening, freight, tariffs, taxes and other system costs. It gives no savings credit against the original kit.

| Population | Distributor SKU | Need | Priced | USD tier | Extension |
|---|---|---:|---:|---:|---:|
| L501 and L502 | Mouser 994-AGP2923-103KL | 6 | 6 | 1+ at 9.55 | $57.30 |
| Four bridge MOSFETs per source | [Mouser 726-BSC035N10NS5ATM1](https://www.trustedparts.com/en/search/BSC035N10NS5ATMA1) | 12 | 12 | 10+ at 2.13 | $25.56 |
| R501, R591 and R592 | [DigiKey 118-CSS4J-4026K-5L00FCT-ND](https://www.trustedparts.com/en/search/CSS4J-4026K-5L00F) | 9 | 10 | 10+ at 1.604 | $16.04 |
| **Partial subtotal** | | | | | **$98.90** |

Nine shunts at $2.41 cost $21.69 and produce a $104.55 subtotal. Pricing ten leaves one extra and reduces spend by $5.65. Arrow lists twelve identical BSC035N10NS5ATMA1 for $25.00 rounded. Pricing through Mouser with the coils avoids a third vendor for a $0.56 difference. Stock of 21,899 MOSFETs and 4,032 shunts was listed for the selected offers.

**Shunt discrepancy.** DigiKey describes the exact Bourns CSS4J-4026K-5L00F as 3 W. The 08/19 sheet says 3 W at 70 °C terminal. The 11/21 sheet gives 4 W at 70 °C and 3 W at 130 °C. The [Q01](https://github.com/streydog-agent/modular-ups/tree/1b243a9223437bb2b394ae6264abda0041835a56/studies/shunt-selection/) archived 01/26 sheet specifies 4 W at 70 °C terminal, K type below 5 nH, and footnote 3 places 5 mΩ on factory request. Confirm the supplied lot, revision, reel cuts, derating, ESL and pulse limits in writing. The OEM standard reel is 1,500. The separate E packaging suffix is excluded. Catalog availability does not establish electrical qualification.

## Reproduction

[Offers.csv](Offers.csv) records exact US offers, source and distributor links, response SHA-256 digests, retrieval time, feed age, packaging, stock and all displayed USD breaks. [Sources.csv](Sources.csv) identifies technical sheets by revision and digest. No raw distributor pages are required. MOQ one and single-piece increments assumed for the listed trays and cuts. Factory tray counts differ. Some higher breaks exceed stock. Lead times remain unknown. Reconfirm availability and price before any separately authorized procurement.

Run `python3 -B check.py --check` here with Python 3.10+ and assertions enabled. Use `--write` to rebuild Cost.csv and Comparison.csv. The offline check compares selected models to the current station parts and validates pitch, quantities, applicable tiers, stock coverage, totals and sensitivities against the recorded facts. It cannot refresh stock or authenticate supplier responses.
