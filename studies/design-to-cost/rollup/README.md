# One-kit cost decision

**HOLD · one US kit · 26 December 2026 UTC · USD · P01 at b1c11a6.**

**The supplier evidence does not support a complete $1,500–$2,000 BOM.** Matching standalone codes absorb $1,846.06 while covering only 29.25% of product units and neither metered wire allocation. A wider comparison including conditional parts and raw materials reaches $3,011.52, already $1,011.52 over the upper target. Even removing all assembly-only prices leaves $2,915.87. These are partial comparisons with missing or unavailable items. A different, qualified design could cost less. No finished cost or lower bound has been established.

The target here includes three interchangeable Power/Control pairs, independent protection and sensing, chain, controller, bank, tail, removable 450 W inverter and dock, six isolated clips and complete leads, ten bare boards, three finished reactors, housing, seals, guards and case. It includes purchased fabrication and finished subassemblies. Assembly labor, setup, tooling, validation, freight, taxes and extra duties are separate. Batteries, future expansion stock, spares and separate prototype lots are excluded. The review preserves cold modular exchange, including a separately qualified expansion path. All release quantities remain zero. [Signoff](../../../engineering/Signoff.csv) controls.

## What each price means

Each row is a different scope or scenario. **Never add the rows.** Positive balances still have to cover every missing obligation. A negative balance is a shortfall before omissions.

| [Scenario](Budget.csv) | Observed or modeled spend | Left at $1,500 | Left at $2,000 |
|---|---:|---:|---:|
| LIST · matching codes with supported commercial status | $910.42 | $589.58 | $1,089.58 |
| COUNTED · same scope plus three limited distributor feeds with stock counts | $931.98 | $568.02 | $1,068.02 |
| CORE · reselect counted offers and pool by code | $993.81 | $506.19 | $1,006.19 |
| BASE · all matching standalone prices including limited supply | $1,846.06 | −$346.06 | $153.94 |
| BASE_POOL · merge common order codes | $1,838.67 | −$338.67 | $161.33 |
| REPACK · BASE with two conditional replacements at the same sites | $1,794.60 | −$294.60 | $205.40 |
| [Cumulative changes](Leverage.csv) including those two replacements | $1,783.49 | −$283.49 | $216.51 |
| TRIAL · broader partial comparison | $3,011.52 | −$1,511.52 | −$1,011.52 |
| TRIAL_POOL · merge common catalog order codes in TRIAL | $3,001.96 | −$1,501.96 | −$1,001.96 |
| TRIAL_CATALOG · TRIAL without JLCPCB parts | $2,915.87 | −$1,415.87 | −$915.87 |

The [Mouser 709-NTS-450-148US](https://www.mouser.com/en/ProductDetail/MEAN-WELL/NTS-450-148US?qs=iLbezkQI%252BsgrMBomQ7nq1w%3D%3D) appears **once** in every row above, $133.39 for one, 22 indicated. The conditional US 30% warning would add $40.02. For example, CORE becomes $1,033.83 and the BASE balance at $2,000 drops to $113.92. Confirm origin, duties, destination, shipping and availability at requote. The 450 W nameplate does not rate the assembled system.

## Reconciliation to the engineering ledger

[Order](../../../manufacturing/purchasing/Order.csv) has 808 product keys. The [allocation](../../../manufacturing/purchasing/Allocation.csv) has 1,797 product sites, each at three times source quantity plus common quantity. Its 4,195 units include sets, jobs and doses. Metered wire requires 4,686.581 mm with 6,000 mm modeled purchase. Two separate gap records add four units and $69 of reserves outside the $32,365.03 [planning model](../../../manufacturing/purchasing/Bridge.csv). The previous plan is useful for completeness and prioritization only. No line has a supplier quote.

| BASE price group | Price IDs | Product sites | Units needed / modeled buy | P01 for those units | Listed | Change |
|---|---:|---:|---:|---:|---:|---:|
| [Hardware](../hardware/README.md) | 12 | 16 | 129 / 129 | $1,197.50 | $303.27 | −$894.23 |
| [Boards](../boards/README.md) | 52 | 153 | 261 / 268 | $589.44 | $532.11 | −$57.33 |
| [Power](../power/README.md) including inverter | 64 | 427 | 837 / 843 | $1,032.19 | $1,010.68 | −$21.51 |
| **Total** | **128** | **596** | **1,227 / 1,240** | **$2,819.13** | **$1,846.06** | **−$973.07** |

The matching codes cover **111 whole lines** ($2,814.01 to $1,837.26) and **five partial lines** ($5.12 of $17.30 to $8.80). Those partial lines are four resistor values shared with the boards and the WSK25125L000DEA shunt. Count R2501 only at the matching price. R501 at three Control sites fails its 2 W requirement. Neither the loose 2 mΩ study nor the R2501 price covers the six R502/R8400 leadframes. The remaining 692 lines have no BASE price.

The normalized rate on each master key applies to its matched site quantities only. Thus 8.71% of P01 product dollars have matched comparisons and $29,545.90 of allowances remain untouched, including the wire rounding. The $973.07 difference corrects a planning assumption. It cannot be booked as realized savings.

- [Stock](Stock.csv) divides BASE into 60 LIST prices covering 785 units ($910.42 versus $1,855.25 P01) and 68 LIMITED covering 442 ($935.64 versus $963.88). LIMITED includes $21.56 on P.019–021 with numeric stock but feed and increment caveats, $174.94 with flags only, $10.40 unknown, $224.51 order or long lead, $390.49 unavailable and $113.74 discontinued. The discontinued residual count is excluded from COUNTED. A list price or stock count confers no reservation, fit, quality or production approval.
- [Shared](Shared.csv) finds twelve repeating BASE MPNs. Ten share a distributor order code, two use different sellers. Merging B101 and P.019 yields 20 TPS3700DDCR at $1.869, $37.38 versus $43.24. B071 with P.021 saves another $0.10. The rest of the $7.39 reduction is $1.42 on **zero-stock** BSS138W-7-F and one cent of rounding. Do not add the separate B101 ten-piece break. TRIAL has 33 repeating MPNs. Design lots for PCBA stay separate even where total stock is checked together. The $9.56 pooled sensitivity presumes joint buys even for unapproved options.
- [Core](Core.csv) is a separate sourcing exercise. It screens one counted offer per exact MPN across the three studies and [board listings](../boards/Listings.csv), omitting assembly-only, unavailable, flag-only and obsolete sources. It covers 434 sites, 915 units and 925 modeled purchases on 66 lines against $1,933.67 of P01. It moves six TI codes to counted distributors, including 12 CSD19536KCS at $4.365. B073 and B097 draw on P.004 and P.014. Four exact board resistor lots (B072, B074, B076, B077) use Newark codes from power, including the two surplus P.046 resistors. This assumes approved consignment. A separate JLCPCB lot would still face its own floor. Reconfirm five extended quantity tiers, cut tape, destination, duty and packaging. The higher total than COUNTED buys another 100 units of coverage.
- [Leverage](Leverage.csv) keeps the same 596 sites throughout. Four excess buys and two seller transfers take the pooled case to $1,834.95. Eleven SCWN03A-05 converters and six taped ECA1EHG222B replace P.006 and P.012 for another $51.46 potential reduction. Verify insulation, no-load operation, startup, pinout, lead dress, ESR and lifetime. This exercise retains other unavailable parts.

## Broader redesign comparison and missing costs

TRIAL starts afresh. Its 273 prices comprise $783.03 of board fits, $980.15 of hardware and material, and $1,248.34 of power components. Starting from BASE gives the same result by subtracting $166.90 for P.006/P.012, adding $115.44 for P.114/P.118, $289.12 for P.115/119/121/122/124, $250.92 for other board fits and $676.88 for hardware stock. The additional prices cover different work. $1,456.03 has LIST status and $1,555.49 is LIMITED. Five hardware LIST rows have stock flags without a quantity.

The $95.65 JLCPCB portion covers 742 placements, with 57 short or absent. It assumes separate assembly lots, loss floors and paid assembly. No JLCPCB materials credit can be presumed when using another board house. Separately, 17 additional I1 codes cover 513 placements for $79.37 under one hypothetical assembly setup. Exclude these from TRIAL pending host allocation, lot and fee review. Do not add the 51 I1 PCBA rows, overlapping MPN options, rejected components, tools, raw material alternatives or superseded parts.

[Backlog](Backlog.csv) lists 773 product sites untouched by TRIAL, 1,892 units and $23,328.50 of P01 assumptions. Of these, 505 sites (1,350 units) have **no priced record** in the three price schedules, 258 have only unselected PCBA prices and ten have comparison or rejected options only. TRIAL also touches 62 product sites with stock only (204 units plus both wire runs), and two gap sites. A partial material link leaves the finished item open.

| Major omissions | Required disposition |
|---|---|
| 161 board fits, ten bare boards and unsized I1 integration | Resolve ratings and layout, drill spans, coupons, wall copper, thermal vias, mask, retained clearances and test. Include U2501 and PCB2501 once in board scope. Keep the 16 unique omissions and paste holds. |
| 37 host jobs, 171 function units, 62 contact units, branch fuses, direct trip and proof circuits | Seek itemized coverage against [partitions](../power/Partitions.csv). Preserve dual two-pole battery cuts, return interruption, opposed branch cuts, per-can discharge and independent zero-energy verification. Pricing the P.007 AC relay bodies does not complete the AC path. |
| Three CP-L501 reactors and physical C501 installation | Quote complete matched windings, processing, insulation, A5 and test. All catalog reactor comparisons fail. P.122 buys three cans only. Reserve C501 upstream of isolation pending fault and integration work. Keep C502 separately. |
| Sealed cables, guarded connections, shutters, locks, panel conversion and M3501 | Retain six clip NTCs plus 15 distinct cooling probes. Price fuse assemblies at red jaws, terminations, tee flex, lugs, cold keying, guards, dielectric structure and finished surfaces. Resolve W2401, 98 bus interfaces and 123 guarded accesses. |

Price each material ID once across its associated scope. For example H041 serves 18 keys and H042 serves 14. Drop any H035 Kelvin length supplied with finished frames when re-quoting. H044 is blank stock only. M3501 remains additional to G07. Don't merge the Supervisor's C2101–04 with I1's bank cans, or use the same spare resistor at two sites.

## A redesign budget to test

Keep the [standard modular chain](../../dock-interface/README.md), coded tail, controller and replaceable appliance. Freeze only $436.66 for the listed appliance plus H001–012. For a first design challenge, divide the remaining $1,063.34 or $1,563.34 in proportion to the five weights below. **These are ceilings for fully covered scopes.** They do not establish supplier feasibility.

| [Cost challenge](Caps.csv) | Weight basis | $1,500 cap | $2,000 cap | Reduction from weight at $2,000 |
|---|---:|---:|---:|---:|
| Appliance | $133.39 | $133.39 | $133.39 | — |
| Chain parts, fans, clips, NTCs and local JST | $303.27 | $303.27 | $303.27 | — |
| Board fits including Carrier | $783.03 | $217.72 | $320.09 | $462.94 |
| Other power and protection | $1,114.95 | $310.01 | $455.78 | $659.17 |
| Remaining housing and wiring | $676.88 | $188.20 | $276.70 | $400.18 |
| Ten fabricated boards | $529.49 | $147.22 | $216.45 | $313.04 |
| Three finished reactors | $720.00 | $200.19 | $294.32 | No quoted baseline |
| **Complete BOM ceiling** | | **$1,500.00** | **$2,000.00** | |

The first three variable weights use partial TRIAL costs. The bare-board weight uses a hypothetical conventional re-layout with Tail and ClockHead pooling. It cannot be combined with the JLCPCB service as a sourced build. The **$720 reactor weight is solely P01's placeholder**. Replace it with a vendor comparison when available. To remove that assumption entirely, let *X* be the all-in sum for the other four variable groups. The maximum per reactor is ($1,063.34 − *X*) / 3 or ($1,563.34 − *X*) / 3. A negative result means no room even before magnetics. Round individual ceilings down. For instance with *X* = $1,400 there is no room at $1,500 and only $54.44 each at $2,000.

1. **Price power and safety first.** Repartition retained sensing and proofs from switched loads while preserving independent islands, clock veto, HEALTH and DOCK loops and manual cold recovery. Verify the [2.02 W allocation conflict](../power/README.md) before sizing supplies. Twenty-three isolated converters, six bank cans and two AC relay bodies already cost $399.08 in TRIAL. Only $56.70 remains in the upper power cap for all other power and protection. Obtain one- and three-source breakdowns with separate development and repeated costs. Reject any proposal losing redundancy, direct interruption, barriers, local protective earth or measured trip and hold margins.
2. **Re-layout within two boards per source.** Trial processor escape changes around the 352 remaining blind holes per Control. Preserve short power, measurement, thermal and trip paths. Compare qualified through-hole and filled-via panel offers, including inspection. Re-quote installed components with each route. Do not credit ordinary pooling against the existing files.
3. **Cost complete harnesses and enclosure together.** Compare supported straight crimp tees, grouped cut lengths, formed copper and common flat blanks with local structural inserts. Keep independent jaw islands, strain relief, physical locks, guard masks, dual proofs and forced cooling. Subtract the exact furnished material scope before using any bundle. Recheck electrical separation, wear, fault containment, loaded fit and thermal growth. [K01](../../../compact-kit/README.md) already reaches 20.068977 L at high limits. No claim of a complete sub-20 L fit survives the proposed changes.

### Separate costs of getting a working unit

A [partial assembly service price](../boards/Assembly.csv) for the existing SMT population is $592.09 before hand work, CAM, special verification or the unresolved I1 equipment. If assembly must fit inside the original ceilings, that service alone would leave $907.91 or $1,407.91 for everything else. The [P01 bench schedule](../../../manufacturing/purchasing/Bench.csv) independently assumes $2,125 setup, $4,223.55 conversion including 40 hours of final integration and $160 consumables. These overlap service offers. Do not add both. Reusable tools, fixtures and standards are separate. Eighteen support lines have no cost. No labor, freight, duty or tax is implicitly free.

## Offline audit and data dictionary

Run from the repository root with Python 3.10 or later.

```sh
python3 -B studies/design-to-cost/rollup/review.py
```

The check pins [input hashes](Inputs.csv), rebuilds the ledger and every comparison in memory, checks output bytes, and rejects 20 deliberate errors including stock, release, tier, aliasing, omitted material and double selection. The optional `--write` replaces only the derived CSVs here. Review source evidence and expectations before changing any input pins. The checks do not refresh listings or authorize purchase.

- [Prices](Prices.csv) contains all 444 domain records including unpriced groups. Use `base=1` or `trial=1` and sum unique IDs. `status` is commercial screening, `evidence` is stock evidence, `role` retains the domain category. Price source, SKU, observed date, SHA-256, USD unit and extension, sales unit, minimum, multiple, buy and selected break remain visible. `tiers` uses quantity@USD for board offers, selected quantity@USD for power and the original package or size text for hardware. Compare actual lots, multiply before cent rounding, round half up. Dates are public observations. Manufacturer pages, ECIA distributor feeds and JLCPCB service prices can change.
- [Sites](Sites.csv) and [Master](Master.csv) cross-reference allocation IDs and P01 keys with a separate Gap ledger. `scope` in Prices preserves original IDs, `lines` lists master or support keys, `sites` lists linked allocations. Hardware keys can span several sites. `base_p01_usd` contains only matched master-rate shares. `Sites.p01_usd` assigns stock rounding to the one site on each wire key. Never extend an already extended kit count again.
- [Summary](Summary.csv) partitions product sites and reserves once per comparison. Keys can recur across categories. LIST and LIMITED here mean retained exact-code rows. OPTION, PCBA and MATERIALS keep conditional scopes separate. [Stock](Stock.csv) instead partitions all price IDs by channel, commercial status and availability. It leaves mixed sales-unit counts blank. Blank prices are unknown. No price evidence releases hardware.
