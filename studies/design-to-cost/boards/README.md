# Ten-board cost review for one US compact kit

**HOLD · b1c11a6 · 26 December 2026 UTC · USD.** Six designs, ten bare boards and 1,249 fitted components. No quotes, orders, file uploads, approved changes or hardware authority. [Signoff](../../../engineering/Signoff.csv) and the [purchasing review](../../../manufacturing/purchasing/README.md) remain controlling.

**Rework the layout and sourcing plan before counting PCB savings.** Public prices cover 1,088 placements at $783.03 in a mixed comparison. Only 71 are exact standalone matches with numeric stock sufficient for the modeled buys. Carrying the old $145.65 for the remaining 161 placements gives $928.68 before bare boards. Even conventional board pricing for the same outlines would add about $680. The resulting $1,608.62 screen already leaves only $391.38 at a $2,000 ceiling for all off-board obligations including the inverter. This combines incompatible procurement channels for cost sensitivity. It cannot be purchased as a package or taken as a lower bound.

## What the component figures buy

[Prices.csv](Prices.csv) partitions the [allocation IDs](../../../manufacturing/purchasing/Allocation.csv) exactly once, including I.U2501 and I.PCB2501, excluding every other I1 allocation. BASE, OPTION and GAP cover **different placements**. Count only the units in `scope` for shared order lines. `demand` shows design quantities. [Coverage.csv](Coverage.csv) joins each availability group back to those rows.

| Case | Fits | Modeled buy | Catalog comparison | Same scope in P01 |
|---|---:|---:|---:|---:|
| BASE · exact standalone codes | 261 | 268 | $532.11 | $589.44 |
| OPTION · unapproved suffixes, research leads, different ceramics or assembly-only supply | 827 | 1,760 | $250.92 | $403.00 |
| GAP · no usable comparison | 161 | — | — | $145.65 |
| **Components** | **1,249** | **2,028 on priced rows** | **$783.03 partial** | **$1,138.09** |
| GAP · bare boards | 10 | — | — | $1,324.00 |

- **BASE** has 71 LIST units at $159.74 with numeric stock. LIMITED comprises 62 units at $88.58 showing generic TI InStock, 63 at $10.40 with unknown stock, 64 at $176.98 with zero stock and the $96.41 Carrier brick with a 54-week manufacturer lead. No stock is reserved.
- **OPTION** splits into 85 placements from standalone catalogs at $155.27 and 742 assembly-only placements modeled as 1,675 components at $95.65. The latter include 57 placements short of stock or at zero. These are investigation candidates. No known rejected replacement is credited. OPTION includes 75 exact strings priced via assembly, five sites with a changed capacitor suffix, 64 sites with other identifier or suffix changes and 683 previously unspecified sites. The 683 comprise 463 using existing study strings and 220 testing alternative ceramics. Grouping for comparison never resolves individual ratings or establishes common sourcing approval.
- Of **833 unspecified fits**, 39 still lack a usable listing for the study code and 111 across 24 design-only groups lack an adequate selection basis. Examples include D501 and D502 energy and clamp requirements, matched dividers, timing, installed capacitance and L/R tracking. [Leads.csv](../../../manufacturing/purchasing/Leads.csv) gives site-level obligations. Eleven more fits with captured candidate strings remain open, including R501. A stock shortfall on a priced line remains visible separately.

[Listing evidence](Listings.csv) gives 196 observations with URLs, stock indication, selected packaging, breaks through 1,000 units where available and retrieval hashes. [Comparisons.csv](Comparisons.csv) evaluates the relevant offers against each demand. **Never sum alternatives.** Availability codes 0–3 mean numeric coverage, generic in-stock, unknown and short/absent/long-lead respectively. The sort prefers standalone supply, then availability evidence (0 or 1, then 2, then 3), then extended cost. Prices are before tax, freight, new tariffs, qualification, special handling and supplier minimum basket charges. Newark direct includes applicable duties displayed at retrieval. Dynamic prices and inventories can change.

- ECIA TrustedParts US shows distributor SKU, packaging, MOQ, inventory and age of the feed. Exact manufacturer and MPN were screened together. For example, UMW and Multicomp hits for other manufacturers’ codes were excluded. Single-piece increments for cut tape, tube, tray and each are inferred where the feed gives only MOQ 1. TI uses the first applicable quantity range on the part page, with unit increments inferred from the 1+ tier. Do not use the structured-data volume price for a one-off. Newark direct uses the published USD ex-tax tier, minimum and multiple.
- JLCPCB parts require their PCBA service. The [JLCParts index](https://yaqwsx.github.io/jlcparts/) helped locate identifiers. The JLCPCB part-detail pages supply the actual prices and stock fields. The modeled assembly quantity per design is the greater of 1, the advertised assembly floor (`leastPatchNumber`) and placements plus `lossNumber`. `moq` in these rows is the modeled effective floor. `pack` is a one-placement assumption. Large-run attrition rates and advance full-reel procurement are excluded. Confirm the actual floor, losses, payment and stock allocation with the assembler. No standalone sale is implied.
- Compare separate research populations by design. Keep unlike approval states, other teams’ allocations and independent design lots separate even when an MPN recurs. Check repeated selected SKUs against combined demand. Apply the break to actual modeled units and round each line to cents half up. `p01_usd` uses the [normalized kit rate](../../../manufacturing/purchasing/Order.csv), including Carrier. No phase, source or service pool is added twice.

## Decisions that move the budget

The ten largest comparisons consume $423.71. The first three alone are the Carrier supply, independent RMS measurement and four processors. A $450 component plus $150 bare-board allocation is an aggressive design exercise for the $2,000 target. Components alone miss by $333.03 before open sites and $478.68 with their old allowances.

| Driver | One-kit evidence | Decision |
|---|---:|---|
| B107 · negative-enable iQE48017A120V-001-R | [Newark](https://www.newark.com/tdk-lambda/iqe48017a120v-001-r/dc-dc-converter-ite-quarter-brick/dp/66W2393) $96.41 | Rebuild the auxiliary worst-case startup and steady-state power budget before considering a smaller isolated converter. Preserve negative logic, inhibit, sense ties, trim, insulation and cooling. The current 15.382 W heat case needs ≤2.60 K/W for 40 K rise. |
| B004 · three LTC1968IMS8#PBF | [DigiKey via ECIA](https://www.trustedparts.com/en/search/LTC1968IMS8) $70.56 vs [JLCPCB](https://jlcpcb.com/partdetail/C107779) $32.08 | $38.48 gross opportunity if the assembly route is already qualified. Keep local true RMS protection. Confirm suffix, crest factor, bandwidth, bias, timing and fault coverage. |
| B095 · STM32G474RET6 | [DigiKey via ECIA](https://www.trustedparts.com/en/search/STM32G474RET6) $42.80, zero stock vs [JLCPCB](https://jlcpcb.com/partdetail/C521608) $51.89 | $9.09 extra for an assembly supply path. Retain independent station execution, clocks, watchdogs and supervisor. |
| B068 and B051 · LM5170 and CSD19536KCS | [TI](https://www.ti.com/product/LM5170-Q1/part-details/LM5170QPHPRQ1) $37.24 and [TI](https://www.ti.com/product/CSD19536KCS/part-details/CSD19536KCS) $21.45 | Already using TI small tiers. Reconfirm inventory and landed pricing. Preserve switch margin, insulation, losses and arrest performance. |
| B043, B066 and B063 | $36.27 APL90 straight leads, $33.66 Lattice at zero stock, $32.60 isolated clock transceivers | No forming yield assumed. No credit for losing a reservoir, independent phase proof or isolation. |
| B012, B005 and B011 | $26.02 comparator, $24.87 reference, $23.28 isolation FET studies | Recheck offset, delay and fault limits. Vishay PowerPAK 8 × 8L requires an overlay against LFPAK88 and possible new copper. |

[Breaks.csv](Breaks.csv) finds $4.52 on exact codes and $1.56 on candidates by crossing quantity breaks with small excess buys. For B101, ten TPS3700DDCR cost $18.69 against $22.68 for nine. Recalculate after any common purchase with off-board demand. Even crediting all $6.08 and the $38.48 RMS difference before process fees leaves $884.12 including open allowances. Further savings require a new architecture or a revised allocation. No mass-production tier is charged to one kit.

## Bare-board process comparison

[Fabrication.csv](Fabrication.csv) uses the [Gold Phoenix US-dollar calculator](https://www.goldphoenixpcb.com/pcb-special-price.html), one 50 in² lot per design. The [source register](ProcessSources.csv) records the public pages and their hashes. This is a conventional **through-hole layout benchmark**. No supplier has priced these Gerbers.

| Design | Boards | Total area in² | Base lot | Configured comparison | Why the actual price stays open |
|---|---:|---:|---:|---:|---|
| Power | 3 | 17.71 | $79.99 | $109.99 | Four finished 70 µm foils, 16 filled and capped thermal vias, retained ring and ≥25 µm wall |
| Control | 3 | 34.50 | $119.99 | $159.99 | 70/70/35/35/70/70 µm mixed stack, 352 blind holes per card, U1802 thermal vias |
| Supervisor | 1 | 10.42 | $119.99 | $159.99 | 35 µm outer, 18 µm inner, 745 small holes, separators and refill review |
| ClockHead | 1 | 4.77 | $79.99 | $99.99 | Controlled return path and S18 seat |
| Carrier | 1 | 3.91 | $39.99 | $79.99 | 70 µm foils, eight plated fits and isolation exclusion |
| Tail | 1 | 3.47 | $39.99 | $69.99 | Stack, lead fit and test acceptance pending |
| **Total** | **10** | | **$479.94** | **$679.94** | **No credit against P01 booked** |

Use the calculator's layer-specific 50 in² PriceMap and additions in USD. Select 0.062 inch nominal FR4, green mask, one silk side, simple outline, normal turn and lead-free HAL (+$10 each). Two-ounce menu selections add $10 on Power and Carrier, $20 on Control. Use 11 mil hole pricing (+$10 each) for 0.30 mm, ≤8 mil (+$15) and 4 mil trace (+$15) for 0.20/0.125 mm Supervisor. Others assume ≥7 mil trace/space. Select electrical testing, +$20 on each two-layer lot. These menu choices cannot specify the actual stack. Finish, test, payment fees and shipping require confirmation.

Dividing 50 in² by each board area gives a capacity ceiling only. Even a trial single-row arrangement with 5 mm rails all around and 2 mm between cards fits the area budget for three Power cards (218 × 66 mm, 22.30 in²) or three Controls (224 × 116 mm, 40.28 in²). No panel, routing allowance, score, coupon space, yield or accepted quantity is established. Keep scores and tooling outside populated profiles. No mixed-project discount.

[Gold Phoenix pooling](https://www.goldphoenixpcb.com/index.php?model=pcBPool&func=MainPCBPool&op=NewShowPCBPoolMainPage) is a separate comparison. Reach the 10 in² threshold with three copies per design. Tail at $0.50/in² costs $5.21 and ClockHead at $1/in² costs $14.32 before freight and unresolved inspection. The 1 oz, 1.6 mm, lead-free HAL pool needs an 8 mil ring. ClockHead's 0.65/0.30 mm vias leave 0.175 mm against 0.2032 mm. Re-layout, dielectric and timing validation are mandatory. Replacing only those two benchmarks gives $529.49, still $379.49 above the $150 exercise.

### First technical iteration

1. Start at [Control's via trial](../../../consolidation/source-integration/ViaTrial.csv). Of 438 original candidates, 86 moved to through drills. The 352 left have 250 track and 102 land limits. Ninety fall in the local 30–40 × 30–60 mm window. Move processor escape routing and barrier exits first. Repartition control signals while keeping short Kelvin, trip and clock paths. Re-route on a conventional six-layer trial preserving force copper and isolation. Never convert blind holes in place or thin copper to get an advertised price.
2. Preserve [source rules](../../board-rules/README.md), fill and cap, coupon and microsection evidence, high-current return, insulation and thermal margins. [JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities) reports 18 µm average plating and 0.075–0.125 mm laser blind vias. Neither proves ≥25 µm wall or Ø0.30 mm blind spans. [PCB Fab Express](https://ecommerce.pcbfabexpress.com/rpa/) lists 20–30 µm walls and at most 1 oz inner copper in its conventional process. Neither its quick-turn service nor JLCPCB's $2 six-layer headline establishes a compliant cost.
3. Carry R501 as failed. [Q01](../../shunt-selection/README.md) needs factory availability, hot Kelvin, SOA and independent threshold proof. Preserve C501, C502/R580 open-path protection, freewheel and clamp obligations. Resolve J7822 mask and R0 refill findings in [library transfer](../../library-transfer/README.md). Keep the 16 unique omissions and paste suppressions. No starter or third source board.
4. Preserve the [synchronized chain](../../clock-validation/README.md), isolated CAN and clock, independent dual veto and return cuts, heterogeneous source limits, cold re-enrollment, S18-front and coded Tail separation. Recheck stack field solutions, jitter, loaded timing, loop stability, current interruption, loss of one source, thermal and [installation](../../../manufacturing/pcba/Process.md) tolerances before taking any value credit.

## Assembly remains separate

[Assembly.csv](Assembly.csv) applies [JLCPCB Standard PCBA](https://jlcpcb.com/help/article/pcb-assembly-price) to five SMT designs. Seven sides × ($25.56 setup + $8.21 stencil) gives $236.39. A one-feed-per-design-and-P01-line model adds 228 × $1.53 = $348.84. The 1,233 placements represent 4,285 distinct SMT reference/pin joints × $0.0016 = $6.856. After line rounding the partial service comparison is **$592.09**. A $1.53 feeder saving per eliminated line makes approved passive consolidation more useful than chasing sub-cent prices. Compare against P01's $1,375 assembly setup and $431.55 SMT including optical inspection only after equalizing scope.

No bare boards, components, CAM, freight, hand work (16 parts), consumables, fixtures, confirmation, X-ray, inspection, custom paste, rework or validation are priced in this service figure. Minimum lot, handling, feeder count, second-side loading, consignment and acceptance remain open. No assumption that JLCPCB will assemble another vendor's boards.

Run `python3 -B studies/design-to-cost/boards/review.py` from the repository root. It reconstructs the grouped demand, stock comparison, prices, break options and process arithmetic offline and checks the outputs byte for byte. Listings and process source records are frozen observations. The optional `--write` regenerates the derived CSVs after a reviewed change. The checks cannot refresh supplier data or authorize use.
