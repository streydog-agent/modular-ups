# Compact 450 W cost review · 27 December 2026

**Hold. No credible $2,000 one-kit path on this population.** The available prices alone leave part of the budget unspent. The remaining work includes bare boards, missing parts, the full protective interfaces, custom harnesses, cooling, shells, case and assembly. There is no complete supplier quotation or finite guaranteed upper bound. No approval to procure, substitute, assemble or energize follows. All release quantities are zero.

This review answers [#84](https://github.com/streydog-agent/modular-ups/issues/84) for the [three-station compact configuration](../../docs/requirements.md) at `ee5b570d1a8d558d70bde303226f7d96dec41634`. Each 86 mm station has Power and Control and its own protected starter tap. One head carries the only four rail converters. Include the clock, coded tail, six clips and multitap leads, one removable protected US inverter, dock and transit pieces. Exclude battery purchases, any expansion station or pod and the larger inverter. The 450 W target still depends on battery entitlement, efficiency, thermal and AC qualification. The tap and selector designs remain under review. Uncommitted trials have no spend here.

## What the prices establish before estimates

US dollars, merchandise only. Each row below adds to the previous coverage. [Catalog](Catalog.csv) gives the disjoint counts. [Basket](Basket.csv) ranks **all** exact-name lines, including supply failures, by extended value. A stock flag is weaker evidence than an available count.

| Catalog coverage | Names | Fitted at selected tier | Cash including packs | Remaining of $2,000 |
|---|---:|---:|---:|---:|
| Shown count covers buy | 78 | 1,194.57 | 1,199.44 | 800.56 |
| Plus nine manufacturer flags | 87 | 1,291.89 | 1,300.41 | 699.59 |
| Plus 26 short or unconfirmed lines at listed prices | 113 | 1,586.57 | 1,598.31 | 401.69 |

The third line requires supply resolution. Even its fitted value is a **partial candidate BOM**, with no claim that the parts are suitable. The $1,598.31 case prices 984 of 1,451 named candidate units. The other 467 units belong to 55 names. Unspecified sites, blocks and fabricated pieces are additional. There is no measured cost for an approved kit.

* A minimum-only policy would price 984 fitted units at $1,627.77 and require 999 purchased units at $1,628.40. Buying extra only when the listed extended cost falls gives 1,132 pieces and saves $30.09 cash. Only $10.99 of that saving has sufficient numeric stock. Example — nine CSS4J shunts would cost $21.69, while ten cost $16.04. WSK25122L000DEA would fall from $47.16 for nine to $32.20 for ten, **with zero stock**. Treat the latter as a negotiation target.
* Four PLT values, ten sites, show only 1,000-piece minima with zero stock. Reel economics imply $58.45 at installed quantities but **$23,540.90** at minimum buys. Neither number contributes to the catalog subtotal or to the cash estimate. Obtain custom cuts or requalify ratios. Five more PLT values lack a sampled offer.
* Eighteen JLCPCB assembly-only names show $62.52 at installed quantities and $69.88 at minima, before assembly, attrition and fees. One shows stock below the minimum. These indications are conditional on that service. Another 33 names lack exact price evidence. [Unpriced](Unpriced.csv) covers all 55 exceptions. MPN spellings and suffixes are never silently merged.
* One [Cincon CQB100W8-36S12N](https://www.digikey.com/en/products/detail/cincon-electronics-co-ltd/CQB100W8-36S12N/29295335) consumes $181.39, the [NTS-450-148US](https://www.mouser.com/c/?q=709-NTS-450-148US) $133.39 and two [G7SA-3A1B DC12](https://www.mouser.com/c/?q=653-G7SA-3A1BDC12) $108.50. Those three positions take 26.68% of catalog fitted value. Counting U91001 again as U2501 would falsely add $181.39. Six complete service sets total $95.34. Six [AGP2923-103KL](https://www.mouser.com/c/?q=994-AGP2923-103KL) total $57.30. The two TPSM843A26RDGR contribute $50.92 with no shown stock. The 11 largest catalog lines account for 51.41%.

## Completing the budget with explicit assumptions

**Engineering scenarios only.** [Summary](Summary.csv) separates catalog extensions from every allowance, then reports cash and conversion. [Groups](Groups.csv) separates catalog dollars, unresolved component names, electronic functions including unspecified values, installation, mechanical parts and boards by subsystem. [Allowances](Allowances.csv) ranks sensitivity by rate class. No supplier has agreed to produce these assemblies at these prices.

| One kit, USD | Optimistic | Planning | Stress |
|---|---:|---:|---:|
| Partial catalog fitted incl short lines | 1,586.57 | 1,586.57 | 1,586.57 |
| 55 exceptional names | 257.93 | 583.58 | 1,259.40 |
| Electronic values and open functions | 1,492.50 | 5,166.13 | 17,499.20 |
| Additional installation and protected leads | 603.44 | 2,450.56 | 8,418.31 |
| CAD parts incl cooling, dock and case | 436.77 | 2,636.76 | 11,164.00 |
| Ten bare boards | 560.52 | 1,493.34 | 3,685.00 |
| **Modeled material at fitted quantities** | **4,937.73** | **13,916.94** | **43,612.48** |
| **Material cash incl excess** | **4,968.07** | **14,000.85** | **43,826.41** |
| Material and process consumables | 5,051.07 | 14,325.85 | 44,591.41 |
| First contract build incl setup and conversion | 7,650.87 | 27,343.15 | 87,906.91 |
| With provisional delivery before tax | 7,720.87 | 27,613.15 | 88,856.91 |

Figures to cents make the arithmetic reproducible. Treat the material result as roughly **$5k / $14k / $44k**, with no statistical confidence interval. The optimistic column assumes available offcuts, shared processes, owner fabrication of simple pieces, efficient integration and low small-lot costs for open circuits. Planning assumes mixed shop fabrication and integrated interfaces. Stress allows costly per-piece machining, more complex independent channels and expensive contact assemblies. Actual NRE, forced minimum lots, infeasible parts or failed qualification could exceed even stress. All three keep the listed catalog subtotal fixed, including shortages. An approved alternative could change any of them.

* [Rates](Rates.csv) specifies unit allowances in USD. References to [Benchmarks](Benchmarks.csv) give cost scale only. Individual geometries use allocated stock and per-piece processing, excluding build setup, joining and harness conversion. A functional unit may require several components. Open scopes assume exact-quantity availability except for the indicated board lots and wire. Additional supplier MOQ, setup and scrap exposure stays open.
* [Fabrication](Fabrication.csv) uses six design allowances. The **optimistic $573.56 cash** including minimum lots already exceeds the $401.69 residual. This is a sensitivity, never a supplier minimum. Gold Phoenix PF0/PF1 advertises $119.99 per ordinary six-layer 50 in² design. Its special excludes blind vias. The old 4L Power example at `7fcb192` is obsolete. Current Power uses six 70 µm layers with plated slots and [60 filled and capped vias](../../electronics/PowerVias.csv), 16 under U501. Control mixes six copper layers and 352 blind vias. Supervisor also uses six layers. Obtain separate small-lot quotes covering stack, lamination sequence, annular rings, planarization, fill/cap, plated slots, copper wall, coupons and test before pricing production. PF2 offers a useful ordinary pool comparison for 4L ClockHead and 2L Tail only. Their three-piece trial lots and the heavy-copper 2L Carrier remain unverified.
* [Support](Support.csv) separates 1,258 SMT placements and 16 hand sites from the additional station, head, AC, loom and joining hours. CAM, stencils, conversion and inspection use assumptions scaled from the old support model at `7fcb192` with new counts. Five SMT programs, six board designs. JLCPCB PA1's headline setup omits application-specific fixtures and host process work. Eliminate any supplier-included setup, consumables, press or test fees on receipt of a real quotation. Owner work still takes time and specialist tooling.
* Separate partial planning amounts are **$4,029.97 tools**, **$3,700 fixtures** and **$8,300 lab standards**. None enter the $2,000 test. [Fixture limits](../../docs/fixture-permissions.md) remain in force. Product design NRE, guard and limiter firmware, production test development, die or mold tooling, JTAG licensing, contained failure rigs, isolated recorders, three limited emulators, load/analyzer, safety laboratory, environmental testing, calibration services and destructive samples require scope and quotations. Freight is a scenario only. Sales tax, duties, possible distributor tariff surcharges and brokerage need actual lanes and jurisdiction. These unknowns have no assigned zero-cost credit.

## Audit and next work

[Population, evidence and redesign priorities](Review.md) explains exclusions, fit risks, substitutions to investigate and volume sensitivity. [Ledger](Ledger.csv) has one row per cost site. Trace a quoted row by exact MPN to [Basket](Basket.csv) and [Offers](Offers.csv). Use rate and scope columns to trace the rest. [Exclusions](Exclusions.csv) records removed populations and cross-sheet ownership.

Run from the repository root with standard Python 3, no network, CAD tools or old checkout required.

~~~sh
python3 -B verification/cost/cost.py --check
python3 -B -m unittest discover -s verification/cost
~~~

[Inputs](Inputs.csv) hashes the source files used for the population, process checks and price inputs. For a revised tap or head, re-evaluate physical aliases and quantities, update [Functions](Functions.csv), [Installation](Installation.csv) and offer or gap rows, and review new package counts and conversion assumptions. Rebuild the nine derived CSVs with `--write`, inspect the changes and reconcile this dated narrative before reuse. Do not append a trial BOM to the old tap or selector bill. A changed input, missing rate, unassigned root symbol or unknown MPN fails this replay until reconciled.
