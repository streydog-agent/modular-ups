# Purchasing plan for one 450 W kit

**Design review only. HOLD.** The [release decisions](../../docs/Signoff.csv) still control purchases, construction, firmware and testing. A dated retail listing does not release a device or establish suitability. This work used public catalog pages without submitting a design, requesting a quote or placing an order.

The work started from `c700fa27d8d9f597ca7f0ad8e096530095908399` on `design/distributed-450`. The material check uses the [complete-kit review](../Review/README.md) and final material tables at `e17c9e545161983179f007d65808fe26a2fac58a`.

## What the listed purchases cover

The [register](Register.csv) uses one kit and USD prices observed on 29 December 2026 UTC. The amounts below include only rows where observed stock covers the rounded order. A blank amount means the cost is unknown. No margin, exchange rate, discount, labor rate or shop inventory was assumed.

| Item group | Covered articles | Fitted | Cutting allowance | Excess stock | Cash to buy |
|---|---:|---:|---:|---:|---:|
| Exact GFCI appliance | 1 of 1 | $165.37 | $0.00 | $0.00 | $165.37 |
| Board components | 134 of 150 | $1,122.50 | $0.00 | $12.11 | $1,134.61 |
| Other catalog parts | 39 of 41 | $1,267.04 | $0.00 | $0.00 | $1,267.04 |
| Wire | 25 of 25 | $163.21 | $15.40 | $3,040.76 | $3,219.37 |
| Fasteners | 0 of 37 | | | | |
| Consumables | 1 of 7 | $3.57 | $0.03 | $1.05 | $4.65 |
| **Partial total** | **200 of 261** | **$2,721.69** | **$15.43** | **$3,053.92** | **$5,791.04** |

The covered materials alone use $2,737.12 including cutting allowance, $737.12 above the owner's approximate $2,000 planning goal. The largest fitted amounts are the three Cincon 12 V converters at $316.62, three station stop operators at $265.68 and the intact inverter at $165.37. The three largest surplus values belong to Alpha 6719 red positive cable at $456.62, Alpha 6719 black return cable at $447.32 and Alpha 6718 green/yellow frame-bond wire at $308.93.

**Total build cost remains unknown.** The [gap list](Gaps.csv) contains 53 missing prices or package terms and eight offers with insufficient stock. The [quote register](Scopes.csv) separately identifies 38 open work or delivery lots. `WIRE-KIT` is a mutually exclusive shop-supply alternative. Under that route the covered stock subtotal before wire is $2,571.67. Seek one shop quote for all 363 traceable blanks with normal cut losses and keep preparation labor separate. The prorated wire amounts are material allocations and cannot substitute for a supplier price.

## Material boundary

* The [station purchase schedule](../Station/Purchase.csv) contributes 198 rows of Demand. It includes the four load dock groups, one passive key, travel wedge and driver. The six MP-064 blanks are unfilled PEEK at 3.5 × 7.5 × 7.5 mm. Quote their dielectric treatment, primer and about 4.15 mm³ of bond at the trial film plus losses in ST-BOND. The [case](../Case/BOM.csv) contributes 142 rows after 31 installed references are excluded. The case supplies the three hex keys.
* The [harness schedule](../Harness/Purchase.csv) contributes 34 rows of QtyKit. The [load bill](../Load/BOM.csv) contributes 121 rows of Qty after the C4 and four INV assembly references are excluded. The 13 nonmetal profile pieces use knife or routed operations. The 361 fabricated requirements are allocated to quote codes, so the shop prices stock and finishing once.
* [Power](../Power/Assembly.csv), [Control](../Control/Assembly.csv) and [Inverter](../Inverter/Assembly.csv) have 228, 267 and 5 fitted sites respectively. Three Power, three Control and one Inverter board require 1,460 SMT and 30 through-hole placements. Exclude all lands, 45 DNP positions and the 12 chassis positions already in Station. The board, stencil, assembly and setup lots are unpriced. Consignment, component losses, panel minimums and manual work require assembler review.
* The [clip lead records](../Case/LeadQuotes.csv) are cross-checks only. Three each of BU-111-2 and BU-111-0 make three stock clip pairs. Each positive lead includes one 01500603Z holder with captive tails, 0314020.MXP fuse and sealed 19164-0077 splice. Combine the three F101 fuses with the one load fuse. Combine six lead NTCs with three station NTCs. No custom jaws or duplicate lead subtotal are purchased.
* The load ends at the factory outlets of the [NTS-450-148GFCI listing](https://www.trcelectronics.com/products/mean-well-nts-450-148gfci). The direct listing showed one in stock with tariff included. Verify 120 V, 60 Hz operation, exact physical fit and [receiving checks](../Load/Inspection.md). The listing describes 110 V nominal. No ordinary US variant, AC breaker, extension or batteries enter this bill.
* The fastener pool preserves DIN and ISO standards, including the DIN 7991 head gauges. Any shared 304/A2 line must meet both material and dimensional requirements. Shop quotes must cover selection, sorting, trimming and finishing. The six unpriced process materials need qualified usable package yields, including mixtures and solder metal equivalent. Blank package fields leave the cost open.

### Wire and sleeve quantities

The [harness blanks](../Harness/Blanks.csv) give 28,389 mm at the upper cut limit plus a single 211 mm station-key reservation split into 105 blue and 106 orange mm. The [packed case cuts](../Case/Cuts.csv) contribute 10,145.4 mm using the upper rough tolerance multiplied by the three sets. Use blue for A/high and orange for B/low on clip leads. The [19 load trials](../Load/ControlStock.csv) and [bond blank](../Load/Bond.csv) add 4,256 mm. The total is 43,001.4 mm across 25 distinct Alpha gauge and color lines. Individual nominal paths sum to 38,080.3065 mm. The small rounding in the harness family bill is checked against those individual paths. Integral tails, alternate postures and earlier C3/C4 allocations contribute no extra wire.

The four S9400 pieces H126, H066, H074 and H057 use 22 AWG Alpha 6713. The load trials INTERLOCK, SEAT, LOCK and STOP use 20 AWG Alpha 6714. The control stock schedule records the prior 24 AWG value separately. The checks use the trial wire for procurement.

The quoted retail route uses 24 continuous 100 ft spools plus a [black 6714 listing in inches](https://www.onlinecomponents.com/en/productdetail/alpha-wire/6714bk001inches-58146430.html). Its 1,000 inch minimum at $0.0288 per inch costs $28.80. Verify continuity, cut fees and stock. This combination buys 756,920 mm, leaving 713,918.6 mm beyond the rough allowance. Sorting 24 AWG insulation, strand acceptance and valid dies remain open. For multiple kits, confirm a cutting plan before relying on total length across reels. The sleeve is separate. Its 27 blanks nominally consume 351 mm, with 354 mm reserved. A 6 in length yields 11 continuous 13.1 mm blanks, so the order rounds up to three lengths for one kit and 13 for five.

## Price evidence and use

[Retail observations](Offers.csv) record the manufacturer, exact order code, distributor, price breaks, stock, product and evidence links, timestamp and digest of each public response. An entry such as `10@1.25` means $1.25 per sale unit starting at ten. Use the last reached break. Pack size converts purchase units to the article's unit. Apply the order minimum and round upward to a whole order step. The direct Newark, LCSC and by-inch listings carry supplier increments. For a single-unit US distributor tier without a separate increment, the estimate uses one and calls for seller confirmation. The unavailable five-unit Vishay listing carries an unconfirmed five-unit step and contributes no cash. Prices cover the displayed items only. Reconfirm inventory, fees, taxes, order limits and terms.

Each article uses one seller and one set of order terms. The selection prioritizes an exact order code, sufficient stock and a practical package for one kit. The workbook keeps that seller when the kit count changes. It recalculates price breaks and flags short stock. It cannot compare freight, verify reservations or guarantee the least expensive combination. Each line rounds cash and fitted value to the nearest cent. The trim allowance brings fitted value to the rounded stock allocation for the rough cut. The rest of the cash becomes excess stock.

* [Aratas](https://www.aratas.com/us-en/) identifies itself as formerly Omron Components. Confirm marking and revision. A ten-digit Molex catalog number may add a leading zero and remove the dash. Lookalike devices from unrelated manufacturers were rejected.
* For STM32G474RET6 the [ST store](https://estore.st.com/en/stm32g474ret6-cpn.html) showed no stock. [LCSC C521608](https://www.lcsc.com/product-detail/C521608.html) showed 2,635 immediately shippable at the one-unit tier of $13.0959. Three cost $39.29. The [JLCPCB listing](https://jlcpcb.com/partdetail/C521608) showed $12.9729 for one through nine at that snapshot. JLCPCB retains components for assembly. Count only the retail line unless the assembler supplies the part.
* [Assembly references](AssemblyOffers.csv) match 103 manufacturer numbers representing 1,244 fitted sites. Page availability is the published product metadata, with no quantity assurance. Three retail gaps have an assembly listing marked in stock, BSS138W-7-F, RT0603BRD07261KL and RT0603BRD07324KL. Keep retail gaps open until a supplier prices sufficient parts. TLV9024PWR showed out of stock in the assembly library. Neither the library rates nor the seven optional shop tools are charged to a kit.
* Obtain a shop access quote covering compatible presses, the two FineAdjust ranges, ring and splice tooling, small-wire preparation, calibration, strips, coupons and inspection. JST AP-K2N and MK/SXH-001-06 require setup confirmation. The 1309G3 and 1309G8 listings are independent candidates pending Anderson confirmation of the conductor range. Never add both to the material total. The [station handoff](../Harness/Handoff.md), [clamp process](../Case/Clamps.md) and [load wiring](../Load/Wiring.md) control these decisions.

## Reproduce and check

From the repository root, run `python3 -B physical/Purchasing/register.py` to check the register against the current material tables. Add `--boards DIRECTORY` to compare the three review ZIPs, native bills, placements, through-hole sites and hand joints. The explicit `--write` option regenerates the register and open-item CSVs. Review the independent totals and source counts in the script before updating a baseline.

The workbook build uses the bundled spreadsheet runtime. Generate the intermediate file with `python3 -B physical/Purchasing/register.py --json "$WORK/data.json"` where `WORK` points to an isolated authoring directory. Copy the five scripts below into that directory and provide the runtime's `@oai/artifact-tool`. The formatter and checker scripts come with that runtime. Set `SCRIPTS` to their directory. Run these commands inside the authoring directory.

```sh
node workbook.mjs
python3 -B native.py
python3 -B quality.py --scripts "$SCRIPTS" --format
python3 -B saved.py Purchasing.xlsx
node verify.mjs Purchasing.xlsx
```

The builder verifies a fresh calculation and exports the workbook. Run `native.py` once per export for fixed web links, filters, pane splits and print areas. The quality check assigns print roles, checks worksheet structure, fonts, styles and formula ranges. The saved-file check compares material totals, every source row, quote scope, wire cut, price tier and shop reference. To cross-check the same values after recalculation in a second spreadsheet application, run `saved.py` with that copy and `--recalculated`.

The last command works on a disposable import. It compares one, two and five kits, including a half-cent case and sleeve yield. It tests blank and invalid counts, insufficient stock, zero and missing amounts, changed quantities, overlapping or absent tiers, and complete quotes in both wire routes. It never exports those edits. A quote is valid only for the entered count. Reconfirm supplier, scope and date if any underlying terms change.
