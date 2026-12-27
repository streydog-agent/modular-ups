# Compact kit redesign and decision for #86

**27 December 2026 · engineering HOLD.** Preserve three independent protected batteries and the 450 W AC objective. The best next electrical changes to qualify together are the isolated head converter, its two point-of-load regulators and a single moving cold-start interface at the head. They remove about $193 from the low one-kit comparison. **The revised assembly still misses $2,000 by $2,858.08** before personal labor or consumables. Changing a few safeguards cannot fund the kit. No circuit, fixture, order, operating limit or release is authorized.

[Design and owner handoff](Design.md) · [Review of lower-complexity alternatives](Trials.md) · [Changes and costs](Steps.csv) · [Kit positions](Kit.csv) · [Order quantities](Orders.csv) · [Unquoted content](Open.csv)

## One kit in USD

This is an independent revision study against [#84](../README.md) at [141fadb](https://github.com/streydog-agent/modular-ups/tree/141fadb/verification/cost). It retains the three 86 mm stations with Power and Control per station, one shared four-rail head, fixed clock and coded tail, one 450 W inverter, guards, six complete lead and clamp assemblies, and transport case. Batteries and future expansion are outside the kit. The input prices are snapshots on the dates in [Quotes](Quotes.csv). Estimates cover the remaining physical functions even where CAD or a feasible part is missing.

| Cost scope | Low | Planning | Stress |
|---|---:|---:|---:|
| #84 material cash from the frozen inputs | 4,968.07 | 14,000.85 | 43,826.41 |
| Same inverter from TRC, with the full S3 starter replacing old allowances | 5,108.40 | 13,914.35 | 42,803.48 |
| [Candidate fitted value](Fitted.csv) | 4,807.15 | 12,090.66 | 36,267.31 |
| **Candidate material cash** | **4,858.08** | **12,196.43** | **36,506.09** |
| Above the $2,000 goal | 2,858.08 | 10,196.43 | 34,506.09 |
| Self-assembly including consumables | 4,941.08 | 12,521.43 | 37,271.09 |
| Contract comparison with setup and integration | 7,540.88 | 25,538.73 | 80,586.59 |
| Contract comparison with freight, before tax | 7,610.88 | 25,808.73 | 81,536.59 |

Only a **$16.72 catalog reduction** is supported by an unchanged, count-covered purchasing choice in this comparison. One [NTS-450-148US at TRC](https://www.trcelectronics.com/products/mean-well-nts-450-148us) was $116.67 with six indicated versus $133.39 for the same code at Mouser. That puts the original $1,598.31 partial catalog cash at $1,581.59, still including shortages. Freight could consume the difference. No assumption of available funding, completed checkout or measured savings. The same three LCMXO2-1200HC-6SG32I at Newark 54AJ9921 add $4.38 versus an unavailable old listing. Every circuit, mechanical and fabrication delta remains **unverified**.

The candidate contains 1,941 accounting rows, including grouped and repeated positions. Of 196 pooled purchasing lines, 153 have numerical inventory covering the proposed buy ($1,698.16), 14 have only flags or no shown count ($198.68), and 29 fall short ($281.00). The sum of listed prices is **$2,177.84** including shortages, already above target. Another 129 pooled rate classes need $2,680.24 / $10,018.59 / $34,328.25. The upper scenario is a stress comparison, with no finite cost guarantee. The promising substitutions move prices onto actual order codes. Some increase the low estimate as previously optimistic blocks become better specified.

[Build](Build.csv) carries the [#84 support rates](Support.csv) for 1,258 SMT and 16 hand placements plus six design preparations, five stencil setups and one round of integration. Personal time is excluded from self-assembly. The shop comparison carries prior station and head labor including starter work. Requote actual placement exports, wire-end work, welding, forming, screening, yield, new receiver logic and fixtures after reroute. Each 100 additional SMT placements outside those labor lines would add $10 / $35 / $125. Remove any setup or consumables already included in an offer. Freight is provisional. Tax, duties, redesign engineering, qualification, field spares and scrap are outside. Tools, fixtures and lab in Build are separate reusable scenarios.

### What changed

All changes through **Candidate** accumulate in sequence. Dollar differences below include re-pooling of other sites. Positive numbers add cost. A credit embedded in one row cannot be credited again elsewhere.

| Step and receiving issue | Low change | Planning change | Decision |
|---|---:|---:|---|
| S3 · #5 #78 | +157.05 | −69.78 | Replace all 11 old starter entries. Include H keys and separate mechanics. |
| Stock · #20 #71 | +4.38 | +4.38 | Resolve the old FPGA shortage at the stated price. |
| Slide · #5 #55 #64 #78 #79 | −34.93 | −43.73 | Move one signed witness and spring mechanism to the sole head end. Preserve per-pack independent trips and positive position proof. |
| Primary · #49 #59 #79 | −104.29 | −103.04 | One 18–75 V UWE, converter fuse, two trim resistors and rerouted carrier. H start only. |
| Bucks · #20 #59 | −53.64 | −61.80 | Two synchronous buck ICs and separate inductors. |
| Window and Ceiling · #14 #20 #59 | −11.86 | −14.73 | Rework both 10 V pickup points and bus ceiling using local references. Pool the three existing Cooling.R90331 with Supervisor.R2153 and R2154. |
| Stores · #9 #14 #59 #60 | +30.03 | −107.77 | Nine independent Form B discharges, witnesses and revised brake, precharge and damping. |
| Drivers · #5 #14 #20 | +51.36 | −108.69 | Resolve high-side drives, health contacts and TOLL candidates while retaining both two-pole cuts. |
| Loom · #5 #11 #13 #55 #64 | +22.86 | −273.61 | Keyed terminal counts, cold service, branch bonds, protected leads and AC pilots. |
| Mechanical · #20 #54 #55 #70 #71 | −202.13 | −1,100.48 | Through vias on logic, same power stack, folded sheet and integral fins. Quote and fit required. |
| Can · #9 #54 | +21.48 | +120.45 | Upright can foil pair, studs, four probe paths, protective insert and three extra leads per station. |
| Residual · #14 #20 #60 | −26.16 | −26.16 | Combine dual comparators only within one independent lane. |
| Candidate · #7 #14 #19 #71 | +52.58 | −2.74 | Resolve order suffixes including the retained true RMS converters. |

The Ceiling step uses five [RT0603BRD0778K7L](https://www.newark.com/yageo/rt0603brd0778k7l/res-78k7-0-1-0-1w-thin-film-0603/dp/68AK9099) from one ten-piece minimum at $0.085 each. The same $0.85 order covers all five, so the three previously unpriced cooling resistors leave the PRECR allowance. This accounting correction lowers one-kit cash by $0.24 / $0.66 / $2.70 across the three scenarios. The installed count stays unchanged.

**#19 and #71 decision.** Hold prototype spending. Obtain fabrication and assembly quotes against a real routed design and solve contact interruption, independent release, thermal and AC limits before crediting reductions. [Stress](Stress.csv) re-buys the remainder after making whole functional groups free as a diagnostic only. Even free head and station guards, battery path, starter taps, dock and bare boards would leave **$2,167.63** on the low assumptions. This tests cost concentration. Those omissions would be unsafe and incomplete. The four separately priced exploratory redesigns in [Trials](Trials.md) offer no qualified savings.

[Lots](Lots.csv) keeps today's one-kit design and reprices actual quantity tiers for 3, 10 and 25 kits. At 25 kits low material is still $4,323.48 per kit and $476.54 per kit of the priced portion is stock-short. Rates for custom work remain unchanged. This is neither a factory quote nor the price available to one builder. An independent design should reset the fabrication and distribution assumptions together. Price integrated battery harnesses including the source fuse and proof contacts, common formed enclosures, one controlled assembly service with through-only boards, and a cold-only distribution clamp. Verify raw isolation, qualified loaded interruption, thermal paths and serviceability before comparing a reduced count. **For an unchanged remainder after guards and battery switching are made free, even the other kit content needs $752.11 removed** before assigning a dollar to replacements.

## Reproduce and update

From the project root with Python 3 and the standard library, run

```sh
python3 -B verification/cost/redesign/model.py --check
python3 -B verification/cost/redesign/test_model.py
```

* [Inputs](Inputs.csv) identifies original source files. [Base](Base.csv) retains normalized #84 installed quantities, physical descriptions and rate keys. [Terms](Terms.csv) contains #84 allowance and fabrication terms. [Options](Options.csv) describes the new rates and their basis. [Sources](Sources.csv) identifies technical documents separately from price observations. No network, CAD or branch switching is needed for replay.
* [S3](S3.csv), [Hardware](S3Hardware.csv), [Key](S3Key.csv), [Pins](S3Pins.csv) and [Placement](S3Placement.csv) freeze the 590 Ω revision. The [starter function](architecture.py) replaces all 11 earlier rows, including old head contact, before adding new sites. Later native transfer, lock, cooling, dock or #84 population changes require a fresh reconciliation. This study preserves the selector allowances and original conductor ownership unless the site is explicitly changed.
* [Delta](Delta.csv) gives owner issues, reference, former and replacement installed counts for one kit, functions, order or rate keys, action and all three cash deltas. Unchanged rows with a price movement appear as reprice. [Kit](Kit.csv) covers the full main trial. [Groups](Groups.csv) allocates cash by subsystem. Use [Orders](Orders.csv) joined to [Quotes](Quotes.csv) by tag and MPN for vendor, SKU, inventory, evidence date, URL, buy minimum, multiple and price breaks. Unused observations are comparators. These are planning records. There are no submitted orders.
* [Model](model.py) pools identical ordering codes, preserves distinct suffixes, and chooses extra pieces only when the extended cash falls. It keeps a stock-covered order covered. For an already short order even its cheapest shown price is flagged. Wire rates pool compatible gauges, add 10% and round up in feet. Each distinct fabrication lot has its own key. Purchased cash is allocated by proportional cumulative cents in sorted site order so totals reconcile exactly. [Open](Open.csv) exposes every unquoted rate, quantity, installed extension and pack cost. [Screen](screen.py) regenerates the electrical and geometry studies.
* For a reviewed input change, regenerate with `--write`, then repeat both checks. Never add the complete S3 or #9 package to an already updated #84 ledger. Diff [site keys](Delta.csv) against the receiving population, resolve retired placeholders and aliases, and re-pool the inventory once. The four exploratory steps each start from Candidate. Their deltas cannot be summed into the main trial.
