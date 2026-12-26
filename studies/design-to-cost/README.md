# Compact UPS design-to-cost decision

**HOLD · 26 December 2026 UTC · one US kit · USD · baseline b1c11a6**

**The supplier evidence does not support $1,500–$2,000 for the complete kit.** Keep the modular chain and removable 450 W inverter. The next design should put the independent protection functions on the existing Power and Control pair wherever isolation permits, use repeated guarded harnesses and simplify the enclosure. Price the complete assemblies before setting a new target.

[Open the offline report](index.html) to test bids, inspect the stock breakdown or search by supplier, SKU, part number or allocation. [Read the arithmetic](rollup/README.md) and [independent challenge](challenge/README.md). No supplier quote, order, approved change, fabrication or powered test. Every release quantity is zero. The [signoff record](../../engineering/Signoff.csv) controls.

## One kit, three alternative comparisons

The target covers three interchangeable sources, controller, coded tail, bank, inverter and dock, six isolated-jaw clips and leads, guards, housing and transport case. Batteries, service spares and expansion stock are excluded. Figures below cover selected purchases. A finished cost also needs missing hardware, conversion, setup, inspection, validation, delivery and applicable tax and duties.

| Separate comparison | Partial amount | Left at $1,500 | Left at $2,000 |
|---|---:|---:|---:|
| [CORE](rollup/Core.csv) · 66 exact codes with numeric inventory, 915 required units | $993.81 | $506.19 | $1,006.19 |
| [BASE](rollup/Prices.csv) · 128 exact-code prices, including $935.64 with supply limitations | $1,846.06 | −$346.06 | $153.94 |
| [TRIAL](rollup/Summary.csv) · 273 selections including unapproved changes, assembly-only parts and raw stock | $3,011.52 | −$1,511.52 | −$1,011.52 |

Never add these rows. None establishes a floor. In [Prices.csv](rollup/Prices.csv) filter on **either** `base=1` **or** `trial=1` and sum unique price IDs, counting shared material once. Other rows include conflicting or rejected alternatives, tools and gaps. CORE uses its own sourcing schedule. Verify units, lots, tiers and order increments. ECIA links point to distributor feeds. Inventory changes and no stock is reserved.

- [Mouser](https://www.mouser.com/en/ProductDetail/MEAN-WELL/NTS-450-148US?qs=iLbezkQI%252BsgrMBomQ7nq1w%3D%3D) lists one NTS-450-148US at $133.39, 22 shown. Full application of its 30% warning would bring this to $173.41. [TRC](https://www.trcelectronics.com/products/mean-well-nts-450-148us) showed six at $149.48 including tariff. Confirm landed prices. The 450 W nameplate establishes no system output.
- BASE comprises $1,010.68 in power including the appliance, $532.11 in board components and $303.27 in hardware. The $910.42 LIST subset has indicated inventory. LIMITED rows include $390.49 unavailable and $113.74 discontinued. The remaining exact prices cover other order, feed and stock uncertainties. See [stock evidence](rollup/Stock.csv).
- [Coverage](rollup/Master.csv) is 111 full, five partial and 692 unmatched product lines. Apply the $1,846.06 to the same quantities worth $2,819.13 in [P01](../../manufacturing/purchasing/README.md). This corrects $973.07 of assumptions, including $750.98 in Amphenol parts. The resulting $31,391.96 ledger still contains $29,545.90 in old allowances. It cannot establish a build price.
- [The broader trial](rollup/Backlog.csv) leaves 773 product allocation rows untouched and many others partially priced. With $133.39 for the inverter and $303.27 for twelve hardware rows, just $1,063.34–$1,563.34 remains for every other obligation. [Proportional spending limits](rollup/Caps.csv) give an aggressive design test with no funded assembly margin.

## Next design decisions

1. [Power and protection](power/README.md) carries 607 unresolved units. Split shared engineering from repeat cost across the [20 partitions](power/Partitions.csv). Preserve independent battery, branch, return and AC cuts, sensing, proof, isolation, per-can discharge and retained shutdown. Resolve the auxiliary power budget before choosing smaller converters.
2. [Hardware](hardware/README.md) needs a terminated harness bid with jaw protection, insulated tees, supports and pull tests, plus formed panels with local structural inserts. Existing $676.88 stock trials omit conversion. Retain separate HEALTH and DOCK paths, isolated CAN and clock, independent latch proof, guarded cold exchange and manual re-enrollment. No live separation. Recheck strict packed volume below 20 L with all hardware. Current independent upper limits reach 20.069 L.
3. [Boards](boards/README.md) need a reroute before conventional pricing applies. Keep two boards per source, heavy copper, fast trips, insulation and thermal requirements. Recheck R501, C501, masks and refill. Preserve a keyed future inverter interface and qualify any larger appliance and bank separately.
4. **L501** requires one [CP-L501 C01](../../manufacturing/custom-parts/README.md) per module, three finished reactors. Retain 68 µH ±5% initially, 12 A RMS and incremental inductance 54.4–81.6 µH through pulsed 27 A bias at 0, 25, 60 and 100 °C. T1–T2 DCR must be ≤17.80 mΩ at 20 °C and ≤23.40 mΩ at 100 °C. Keep the rounded 58 × 31 × 58 mm envelope. Review the [drawings](../../manufacturing/custom-parts/Drawings.pdf), [winding](../../manufacturing/custom-parts/Winding.md), [inspection](../../manufacturing/custom-parts/Inspection.csv) and [STEP](../../manufacturing/custom-parts/L501.step). A 60 µH nominal series proposal misses the initial tolerance. Any inductance change requires reselecting control parameters, current waveforms and protection limits together. No price credit against the $720 allowance.
5. [Purchasing changes](rollup/Leverage.csv) reduce BASE by only $62.57 under favorable pooling, break, seller and substitution assumptions. Even $1,783.49 retains unavailable parts. Charge only scope-matched improvements. Keep engineering and acceptance costs separate from recurring hardware.

## Repeat the checks

From the extracted bundle root or repository root, use Python 3.10+ and the standard library.

```sh
python3 -B studies/design-to-cost/boards/review.py
python3 -B studies/design-to-cost/hardware/check.py
python3 -B studies/design-to-cost/power/verify.py
python3 -B studies/design-to-cost/rollup/review.py
python3 -B studies/design-to-cost/challenge/check.py
python3 -B studies/design-to-cost/report/build.py
```

The last check compares the HTML to its inputs. Add `--write` to that command only to regenerate the HTML after review. Optional UI checks in `report/smoke.py` require Playwright for Python and Chromium. Use `report/package.py OUTPUT_DIRECTORY` to stage and verify a bundle. The ZIP includes the study, baseline inputs used in these six checks and the C01 reference files. Broader design links require the full repository at b1c11a6. Price observations and page hashes support audit of the recorded comparison. The checks cannot refresh stock or qualify the design.
