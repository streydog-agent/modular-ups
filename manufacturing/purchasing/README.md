# P01 · Compact kit purchasing review

**HOLD · 26 December 2026 UTC · USD · #71. Every authorized quantity is zero.** No supplier has been contacted. There are no quotes, approved substitutes or verified stock commitments. No buying, fabrication, assembly, programming, connection or powered testing is authorized. See [stage decisions](../../engineering/Signoff.csv).

[Open the offline reader](index.html) from an extracted checkout. Select a scenario, search for a code or reference and expand a row to see the owners, drawing and quantities. For example, `P.Power.C502` finds the three installed APL90s. [Order.csv](Order.csv) is the single planning list. The [14 draft packets](Packets.md) split those same lines for future price review. Never add the packets, original subsystem schedules or subassembly totals to the master list.

## What each scenario would require

| Independent case | Lines | Installed units¹ | Wire required → planning stock | Model subtotal | Scope |
|---|---:|---:|---:|---:|---|
| Compact kit | 808 | 4,195 | 4,686.581 → 6,000 mm | ≈ $32,400 | Three source pairs, common head, coded tail, six isolated-jaw clips, leads, bank, 450 W appliance and dock, housing, seals, covers and transport case |
| One-source prototype | 472 | 1,033 | 1,413.503 → 2,000 mm | ≈ $7,750 | Power and Control, source-local auxiliaries, one clip pair and source hardware only. Cannot operate as a UPS |
| R0 instrument | 36 | 192 | — | ≈ $260 | Bare Supervisor and its 191 fitted placements only |
| Service pool | 15 | 29 | — | ≈ $124 | K01 mechanical spares only. Extra electrical parts, feeder losses and qualifications need separate estimates |

¹ Units combine individual parts, complete sets, local integration jobs and RTV bead doses. Do not interpret the sum as a discrete piece count. Wire stock covers only two metered subsets. Other cables are specified as assemblies. [Totals](Totals.csv) give unrounded accounting to cents with a PRODUCT summary followed by its component groups. GAP is outside PRODUCT. Batteries are excluded throughout. **No expansion stock** is in the kit. [ExpansionStudy](ExpansionStudy.csv) preserves only the alternate 14-station I1 and wiring schedules, 7,480 I1 units and 1,355 harness units plus 20,235.114 mm. Those figures do not cover an entire expansion build. This option has no active quantity or price.

### Cost and uncertainty

This is a preliminary budget for one prototype lot. A finished or recurring production price cannot be inferred from it. **All 808 lines lack a supplier quote**, including 353 RFQ lines carrying about $20,200 of provisional costs. Exact cents below enable arithmetic checks only.

| Compact product scope | Planning USD | Coverage |
|---|---:|---|
| I1 unresolved functions and interfaces | 14,841.80 | 171 function units at $26, 37 integrations at $120, 62 contact assemblies at $35 or $95 and 337 other items at family rates |
| Harnesses and clamps | 6,459.50 | Parts, furnished cable assemblies, formed copper and unsized remainder allowances. Includes $5.81 modeled cut-stock rounding |
| Mechanical | 6,184.24 | 139 IDs from K01. Includes $55 for the H23 blank where the upstream schedule has no price |
| Other I1 | 1,786.40 | Includes INV90001 and the six LLS bank cans. PCB2501 is in board fabrication below |
| Board fabrication | 1,324.00 | Six designs, ten boards. Prototype bare-board allowances excluding setup |
| Routed placements | 1,049.09 | All 1,248 PCBA-owned fits, including $339.45 for unresolved sites. U2501 belongs to I1 |
| CP-L501 | 720.00 | Three complete C01 reactors at $240, including their matched adhesive kits |
| **Product subtotal** | **32,365.03** | Before services, tooling, spares and gaps |

The [cost bridge](Bridge.csv) traces $7,633.54 of upstream design estimates, $24,723.15 of additional allowances and comparison prices, $2.53 for shared-code normalization and $5.81 for stock rounding. See [sourcing.py](sourcing.py) for all local unit assumptions. Plans use the highest active input rate per shared code. The four affected codes are GRM188R71H103KA01D, TPS7A2033PDBVR, ISO7741DWR and SN74LVC1G04DBVR. Prototype-only rates can differ. The [C502 comparison](../../consolidation/System.md) contributes $36.27 for three straight-lead parts with no sort loss. Other rates are engineering estimates, including the selected appliance at $225 and the contacts and internal functions above. Supplier pack size, minimums, regional pricing, packaging and yield remain open.

**Uncertainty is concentrated in interface design.** A 50% change to the 607 RFQ-unit assumptions alone moves the product estimate by about $7,400 either way. This is a sensitivity test, with no implied confidence interval or upper bound. The [partition credit schedule](Partitions.csv) maps each interface to unique allocation IDs. A host allowance covers local implementation and integration only. For an all-inclusive offer, remove exactly the covered host and component shares before adding the bid. A quote covering all 37 integration jobs alone would replace $4,440. Do not add the full-coverage credit again. See the [bundle rules](Packets.md#scope-and-credits).

### Separate setup, conversion, tools and unknowns

[Bench](Bench.csv) contains 39 support lines with scenario quantities and scope. [Support totals](SupportTotals.csv) keep initial setup and tooling apart from repeated conversion. For the kit the priced portions are approximately $2,125 for one-time PCB and assembly setup, $4,224 for 1,233 SMT placements, 16 hand operations and 40 hours of final integration, plus $160 of lot consumables. Tool, fixture and reference-equipment estimates are approximately $2,190, $3,975 and $8,300 respectively. These last three are possible reusable purchases. Credit available calibrated assets and services already provided by a contractor. None of these values is included in the product subtotal.

**Eighteen support lines have no cost.** They cover protective test facilities, crimp and logic tooling, calibration fees, five laboratory capabilities, attrition, freight, tax and six mechanical or consumable obligations with unknown usage. A blank means no estimate. Do not roll it into a zero-dollar purchase. Additional nonrecurring engineering, host development, sample lots, vendor setup, sorting, certification, inspection, rework and loaded validation may dominate cost. No delivered total is available.

[Actions](Actions.csv) assigns 36 open items. [Gaps](Gaps.csv) reserves $69 separately for the unassigned C501 input-reservoir study and M3501 insulating cover. Neither has an active order line, validated installation or approved design. Retire the reserve only after reconciling the future owner and net added material. Other gaps include the W2401 paired return and lug ends, shutter and contact interfaces, head feedthroughs, float fastener count, unresolved probe hardware, 98 unallocated bus interfaces and 123 guarded access obligations. The proposal prices the scheduled scope and selected allowances. A complete physical build still requires these decisions.

### How to lower the estimate without weakening protection

1. Seek itemized one- and three-station comparisons for the nine repeated host scopes, the jaw pods and the contact assemblies. Price shared engineering once. Preserve independent channels, interruption, isolation, thermal and proof requirements and the two-board source limit.
2. Obtain a harness quotation separating custom tools, sample pulls and repeated sets. Compare approved continuous stampings against split formed pieces, then retire the superseded lines. Reconcile furnished clamps, Kelvin leads, integral NTC tails and sensor pairs before crediting any bundled work.
3. Compare combined panel and setup bids only within compatible stack, finish and test rules. Pool approved cut-tape purchases across boards after review. A full reel for a handful of placements may erase the unit-price benefit.
4. Compare rental or qualified lab service against the reusable equipment list. Keep calibration traceability, uncertainty, containment and independent witnessing in every option.

## Reconstruct the population

[Allocation](Allocation.csv) gives each of 1,797 active design rows and two separate gap rows an ID, owner, source, revision, specification and master line. For every site, kit = 3 × prototype + common. Entries in the original compact schedules are already extended. A common requirement appears once. `Cat.*` groups identical explicit candidate strings, `Set.*` retains conditional harness requests, and `Study.*` preserves each unresolved value and footprint group. Only combine study rows after a shared code and rating are approved. [Exclusions](Exclusions.csv) records all inactive positions, including the duplicate I1 carrier placement, open links, lands, ports, boundaries, tools and expansion stock.

| Source | Pinned input | Counting rule |
|---|---|---|
| [PCBA-01](../pcba/README.md) | 00c09b5, [R1](../../consolidation/source-integration/README.md) 95ed41c | Three Power and three Control boards, Supervisor R0, ClockHead S18-front, Carrier I1 and Tail L3.2. Six unique designs. Hold all 16 distinct DNP sites and matched paste omissions. No C503 or Q01 population |
| [I1](../../consolidation/interfaces/README.md) | bdae896 | 2,012 units across 20 active partitions. Includes PCB2501, U2501, M2503, INV90001, C2101–06 and RT1401–05. No extra host PCB is approved. The earlier [fit summary](../../consolidation/review/Kit.csv) counts a different board subset |
| [K01](../mechanical/README.md) | 242982e | 599 installed units. Includes three B1401 fans, six populated SH-LF-02 frames containing R502 and R8400, T08, T09 body, H23 blank and mechanical portions of the appliance dock |
| [H01–08](../harnesses/README.md) | 619225c, W01 1153385 | 66 positive harness rows of 67 harness-owned definitions. H07-P inactive. H08 fixtures separate. H01-RT included. H04-TS and H04-X count signal contacts and transitions only |
| [C01](../custom-parts/README.md) | 90e44a3 | One finished L501 per source. S27, M05/M08, probe sets and fixtures remain outside the reactor |
| [Calibration](../../firmware/kit/Calibration.csv) | b45911f | 15 channel records for reference standards. No target access or calibration release |

The [input hashes](Inputs.csv) identify the actual files read and technical sources behind these joins. The mechanical envelope remains a study. Unrouted functions and unassigned parts still need a renewed mass, clearance, thermal and packed-volume review. Proposed board or fit remedies outside the pinned releases are excluded.

## Read the sourcing evidence

- [AVL](AVL.csv) lists 168 candidate codes or conditional requests. **Zero are approved.** [Evidence](Evidence.csv) records 82 manufacturer PDFs by URL, retrieval date, page or table, finding and SHA-256. A document match can mean a family or package only. 105 candidate lines have a document ID. The rest use design references or search links where available. Distributor links are lookup routes, with no availability or pricing claim.
- [Leads](Leads.csv) covers all 833 unspecified board fits. The 132 groups comprise 33 manufacturer-table studies covering 269 fits, 47 family-code studies covering 280, 28 prior proposals covering 173 and 24 open design questions covering 111. All 30 prior leads remain in `research_lead`, including M087 and M132 where a separate catalog study was possible. `study_only` and `study_code` are never released codes.
- [Pin checks](PinChecks.csv) compare 33 selected design mappings. They screen for regressions in pin number, function and selected nets. They cannot qualify a land pattern, creepage path, tab, bias network, placement transform, performance limit or production part. See the [specific rejection risks](Packets.md#technical-review).

All rows are UTF-8 CSV. Import identifiers and codes as text and monetary or quantity fields as decimal. `*_required` is installed demand, `*_plan` is modeled purchase quantity, `*_unit_USD` and `*_USD` give rate and extension. A nonzero requirement is rounded up to a multiple at or above the minimum, then extended and rounded half up to cents. Zero demand stays zero. The provisional minimum and multiple are one unit, dose or set, or 1,000 mm for wire. A factory pack is evidence only. Recalculate from a supplier offer and validated losses before any future requisition. `release_qty` is the only authorization column and remains zero.

## Repeat the offline audit

From the repository root with Python 3.10 or newer and the standard library, run

```sh
python3 -B manufacturing/purchasing/verify.py
```

This regenerates all 30 outputs in memory, checks exact bytes and local links, reruns variant, source and cost joins and exercises 41 deliberately bad inputs or quote responses. Duplicate, missing, miscounted or incorrectly revised sites, a polarity reversal, an attempted substitute, premature release and commercial shortfalls must fail. The separate `verify.py --check-release` intentionally exits nonzero even on a clean checkout. Passing bookkeeping cannot supply missing engineering approvals.

To review a controlled source change in a scratch copy, inspect the affected schedules, update assumptions and independent expectations with justification, then run `python3 -B manufacturing/purchasing/build.py --write` and the read-only audit again. Never regenerate to suppress a failure. Reconcile every changed input hash before adopting another baseline.
