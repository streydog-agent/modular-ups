# Three-battery 450 W kit · independent cost study #88

**Latest separate personal-build screen** [Repriced hardware, cash, labor and electrical limits](Bench.md) gives **$2,599.40 materials**, **$2,789.40 low self-build delivered before tax**, **$4,211.77 plan self-build** and **$5,994.90 low contract**. K1 and R1 remain separate sensitivities. No variant meets the target or the safety gates. The earlier Guarded study below is retained for comparison.

**27 December 2026 · HOLD · 0 units, 0 J. The $2,000 target remains out of reach.** Preserve two independent two-pole electronic interruptions at each battery. The preferred design to investigate, **Guarded**, needs **$2,530.56** in listed items alone, plus a $170 bare-board schedule and at least $221.28 of estimated parts in this model. That is **$2,921.84** before assembly and delivery. There is no complete purchasable basket or demonstrated 450 W rating.

Removing one battery interrupter in favor of a cold mechanical gap saves just **$44.26 for all three stations**. A manual gap protects service once open. It cannot interrupt a running fault. Keep the second cut even if the pack has its own BMS. The stronger opportunity is replacing duplicated frames, control modules, separate circuit boards and elaborate field joints with a common frame, integrated boards, measured solid-state switching and sealed cold-only fittings.

[Electrical decision and limits](Engineering.md) · [Factory outlet and shutdown](Outlet.md) · [Mechanical and manufacturing checks](Manufacture.md) · [Raw prices](Offers.csv) · [Sources](Sources.csv) · [One-kit comparison](Cases.csv)

## What is in one kit

Three identical 86 mm stations, Power and Control on each, two active synchronized LM5170 phases, six external service links plus two spares, three protected jaw harnesses with six clamps, one keyed starter contact at the first joint, four centralized auxiliary converters, clock and supervisor, six-circuit power bus and signals, protected distribution and storage, cooling, insulated tail, removable inverter with guards, all internal and battery wiring and one carrying enclosure. No purchased batteries. No accessories, hot exchange, unattended fallback, parallel raw packs, charging, external power source, extra oscillator for boost control, spare inverter or expansion station in the kit.

These are competing concepts against the [requirements](../../../docs/requirements.md) at the review baseline. Electrical and physical assumptions still require a separate decision by #19. In particular a factory receptacle with a qualified captive load changes the AC protection boundary, and Budget changes the battery isolation boundary. The comparison retains both rejected and incomplete approaches. It makes no edits to engineering releases, inhibits or original price records.

### One-off USD, before labor, tax or delivery

| Architecture | Counted stock | Unknown stock | Short | Listed total | Bare boards | Low material | Planning material |
|---|---:|---:|---:|---:|---:|---:|---:|
| [#84](../Summary.csv) | 1,199.44 | 100.97 | 297.90 | 1,598.31 | in estimates | 4,968.07 | 14,000.85 |
| [#86 as reviewed](../redesign/Steps.csv) | 1,698.16 | 198.68 | 281.00 | 2,177.84 | in estimates | 4,858.32 | 12,197.09 |
| Twin, external AC branch | 2,260.74 | 366.41 | 136.33 | 2,763.48 | 182 | 3,166.76 | 3,789.82 |
| Socket, unmodified GFCI | 2,177.95 | 364.75 | 108.38 | 2,651.08 | 170 | 3,042.36 | 3,665.42 |
| **Guarded, cold-only with both battery cuts** | **2,082.42** | **339.76** | **108.38** | **2,530.56** | **170** | **2,921.84** | **3,544.90** |
| Budget, one electronic assembly plus cold mechanical gap | 2,038.16 | 339.76 | 108.38 | 2,486.30 | 170 | 2,877.58 | 3,500.64 |

The #84 fitted catalog number is $1,586.57 before buying excess parts. The table uses one-kit cash including excess. [Crosswalk](Crosswalk.csv) maps all 1,941 positions and $4,858.32 at the reviewed #86 snapshot, grouped by reference prefix, to the proposed functions. The independently reported correction to #86 pools cooling R90331 with the quoted 78.7 kΩ order, reducing estimates by $0.24 / $0.66 / $2.70 with no new pack. Corrected low is $4,858.08. Guarded reduces this comparison by $1,936.24. This is mostly a change in the implementation and estimation of missing work. The supplier-listed spend **increases** by $352.72. No supplier agreed to build the difference.

* **Socket** selects the factory outlet while retaining both electronic battery assemblies, staged tee and both switched bank branch poles. **Guarded** adopts the cold tee, guarded bolted DC dock, single positive bank interruption, simpler phase witness and alternate reference choices while keeping both battery assemblies. Its list is [210 actual purchase codes](GuardedOrders.csv) expanded from [site quantities](GuardedPlacement.csv). The 187 counted rows, 13 unknown and 10 short all cost money. Group shares including all 29 estimated functions are in [GuardedGroups](GuardedGroups.csv).
* **Budget** removes B ±. Its [order](BudgetOrders.csv) and [placement](BudgetPlacement.csv) keep A ±, direction protection, both DC dock cuts and all service protections. [BudgetDelta](BudgetDelta.csv) reprices Socket → Budget after pooling and shows $164.78 of savings. Guarded recovers battery redundancy and retains $120.52 of those savings. Compare [changes](Changes.csv) on the same [master sites](Sites.csv). Air isolates B removal on Twin, $3,117.05. Cold combines Budget with the external AC branch, $2,997.54.
* Reduced, $2,949.46, intentionally tests more drastic omissions on Twin. Reject for loss of an active negative block, slow phase protection, contact evidence replaced by semiconductor assertions, unproved bypass, and permanent bank connection. A continuously connected 1 kΩ on each of six cans dissipates 13.82 W at 48 V and draws 144 mA during a 24 V start. Large adds $90.79 to Budget for a larger inverter alone. It fails the allocated case and needs re-engineering. No savings from these designs enter Guarded.

## Procurement method

[Offers](Offers.csv) freezes late December US catalog observations by exact MPN, distributor, SKU, pack, inventory, minimum, increment, quantity@USD tiers, source link, date and response SHA-256. ECIA observations identify the distributor through TrustedParts' US USD result. A stated price break alone provides weak pack evidence. Treat the first tier as minimum and use unit steps unless a larger observed pack, distributor minimum or multiple applies. For Newark use its product minimum and multiple when published. Reconfirm split-pack fees and cut quantities. Historical rows are identified in the basis column. Direct TRC tariff-inclusive observations take precedence over older search results. The snapshots contain extracted fields, without downloaded vendor web pages. No live availability, compatibility, brokerage or binding quote is asserted.

[study.py](study.py) expands P, C, J and S per station, other groups once. The cold variant changes are substitutions, including zero counts. The three direct variants discard the external AC assembly and its board, retaining the inverter and remote. [Gates](Gates.csv) adds the primary, split local storage and gate network once per actual isolated driver. Ranges in a site name are functional blocks. The numeric quantity controls. Wires use complete stock runs. Pool the entire kit by MPN, check for duplicate order codes, and evaluate every reachable price tier at a legal quantity. Prefer coverage, then minimum whole-line cash, round once per line. A flag or missing inventory is Unknown. Short includes zero stock and insufficient numerical inventory. No fictitious coverage by combining unconfirmed suppliers.

For example, 16 LMK316ABJ476ML-T cost $8.94 at $0.559, while 25 cost $6.85 at $0.274. Socket needs twelve WP45 bonded two-pole ends so it buys two ten-packs. Guarded needs ten ends, one $24.99 pack. In Guarded, fitted parts valued at selected unit prices total $2,457.96. The $72.60 balance includes package excess and rounding. Compared with stopping at each first legal quantity, shopping the breaks saves $57.35. Fitted material includes whole installed lengths and purchased packs as defined by the item. Neither recovered scrap nor a future order earns a rebate.

[Alternates](Alternates.csv) keeps second sources and rejected comparisons. The 375 mA axial signal fuse costs $43.55 for five despite no stock. Newark lists 22 Ω 100 W parts at a minimum 120, at least $621.60. A subsequent Mouser listing shows 118 of LTO100F22R00JTE3 at $9.77 each. A single 22 Ω device per station would replace six 12 Ω devices and save $14.37 at the selected prices, before any tariff or site changes. It needs new differential sensing and pulse review. Retain the split 24 Ω model here. For the exact eight 12 Ω devices, the listed $58.24 has unknown inventory. Mouser shows 285, and buying ten for $67 beats eight for $68.48. That replaces the line for +$8.76 plus possible tariff up to $6.70 on that subtotal. Keep the short status on LTO100F3R300FTE3 because an earlier direct observation of zero for that SKU outweighs a later unknown. See [Missing](Missing.csv) and [Gaps](Gaps.csv) for per-function fabrication, covers, interlocks, insulation, contacts, calibration, suppression and thermal allowances. These are estimates. Required changes that exceed them remain open.

### Assembly cost and pressure on the target

| Guarded route | Low | Planning | Stress |
|---|---:|---:|---:|
| Material including fabrication assumed in route | $2,921.84 | $3,544.90 | $6,281.41 |
| Self build, including supplies, delivery and assumed tax | $3,092.84 | $4,337.17 | $8,170.15 |
| Outsourced including setup, conversion, delivery and assumed tax | $6,232.94 | $20,057.49 | $61,947.78 |

[GuardedBuild](GuardedBuild.csv), [Socket](Build.csv), [Budget](BudgetBuild.csv) and [Assembly](Assembly.csv) separate sales tax at 0 / 8 / 10% of the respective gross bases, 13 seller parcels, four board shipments, oversize sheets and assembly costs. Low freight is $123, with $6 per seller, $5 EMS per board design and $25 oversize handling. Planning freight is $311. Stress substitutes the six-layer special lots, replacing the $170 pool. No additional generic tariff is assumed. Reconcile actual shipping, taxability, country of origin, duty, insurance, splits and card or import charges. Verify cost on all custom orders and remove duplicate handling only if documented.

Self assumes existing equipment, no paid personal time and $48 low consumables. Contract low includes $320 setup and dressing, $2,868.10 conversion for 4,031 SMT and 115 through-hole placements plus wire work, station, head, case and inspection allowances. Crimps, direct solder tails and off-board fittings belong to those allowances. Obtain two-face programming, panel yield, scrap, rework, setup, coatings, independent qualification and tooling prices separately. Prior [support estimates](../Support.csv) include partial planning amounts of $4,029.97 tools, $3,700 fixtures and $8,300 lab standards. They are outside merchandise along with engineering, firmware, field instruments, test loads, calibration, qualification and safety approvals. The captive user's approved load is external to the kit. Any required product-side AC witness beyond the covered DC interface is an unresolved addition.

**Staging cannot deliver a working $2,000 set.** [Phases](Phases.csv) reprices separate buys with spare stock carried forward. Guarded station sets alone before the common wire and case buy consume $1,604. Control and protection take the total to $2,481.13. The finished inventory would cost $2,989.66 before additional shipping or conversion. No intermediate stage can operate. [Pressure](Pressure.csv) shows Guarded would need a 36.43% cut across all listed merchandise even at the low custom and board assumptions. Halving all custom allowances still requires 32.06%. The stripped Budget stock-counted subset alone exceeds $2,000. These are thresholds for actual evidence, not promised discounts or an industry-wide lower bound.

**#19 and #71** should keep the target and spending hold. Advance only if an alternative produces traceable low-quantity costs, complete physical and routed geometry, a demonstrable safety chain and a verified 450 W boundary. A measured failure calls for a new part, mechanical arrangement or narrower admissible conditions with renewed costing. Do not hide failures in estimated savings.

## Reproduction

From this directory with Python 3 and the standard library, no external checkout, network access or hardware:

```sh
python3 -B study.py --check
python3 -B -m unittest -v test_value.py test_bench.py
```

`python3 -B study.py --write` regenerates 77 CSV tables locally. The source inputs are Offers, Sites, Changes, Gaps, Gates, Wiring, Loads, Area, Boards, Blanks, Assembly, AlternateOffers, AlternateGaps, BenchDelta, BenchMoves, BenchAliases and ImportTerms. Inverters, Alternates, Crosswalk, BenchSources and Sources are reference observations. The tests independently enumerate legal buy quantities, check cost and equipment counts, layout and cuts, and exercise electrical rejection cases. All operating and manufacturing permissions remain at zero.
