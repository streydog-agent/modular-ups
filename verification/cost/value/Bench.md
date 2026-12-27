# Personal kit cost decision for #88

**HOLD · 27 December 2026 · 0 units, 0 J.** A three-station kit still misses $2,000 by **$789.40** in the low self-build case before tax, import charges, unresolved circuits or payment for personal labor. The study seeks **450 W total at one protected outlet** from three characterized batteries, excluded from cost. It cannot demonstrate that rating, an approved interruption chain, fit, affordable assembly or a purchase-ready basket. Preserve the primary design. Use the procurement findings separately from the proposed hardware changes.

## What the cash buys

[BenchCases](BenchCases.csv) reprices the original Guarded idea on unchanged quantities wherever the same MPN was found. It then substitutes selected parts and finally changes the circuit and packaging. Each step re-pools quantities. Three stations remain identical. The fourth is an economic expansion screen only.

| Three-station comparison | Listed USD | Stock shorts included | Boards | Low unquoted | Materials |
|---|---:|---:|---:|---:|---:|
| Guarded | 2,530.56 | 108.38 | 170 | 221.28 | 2,921.84 |
| Same items, alternate sellers | 2,351.59 | 70.24 | 170 | 221.28 | 2,742.87 |
| Also [substitute packages](BenchAliases.csv) | 2,196.44 | 70.24 | 170 | 221.28 | 2,587.72 |
| Revised circuit and construction | **2,195.57** | **0.00** | **174** | **229.83** | **2,599.40** |

A quoted $178.97 improvement comes from sellers and $155.15 from conditional package changes. The extensive redesign saves only **$0.87 more listed** while restoring protection hardware, correcting quantities and resolving displayed shortages. Low materials rise $11.68 at that step. A fourth station raises materials to $3,185.51 and has $10.12 in explicit shortages. It needs a new case, roster proof, interface, loads and safety qualification.

[BenchSteps](BenchSteps.csv) applies **all cuts to the $2,195.57 listed goods alone** with other underlying costs fixed. Every line is cumulative under low assumptions. For the import rows, duty follows the reduced LCSC value at a constant seller mix. Tax follows taxable cost. Solve list limit = (2000 / (1 + tax) − fixed charges) / (1 + duty × 457.53 / 2195.57). No discount has been offered.

| Cumulative one-kit step | USD due | List ceiling for $2,000 | Cut of listed goods |
|---|---:|---:|---:|
| Listed goods | 2,195.57 | 2,000.00 | 8.91% |
| Four bare-board pools | 2,369.57 | 1,826.00 | 16.83% |
| Low missing hardware | 2,599.40 | 1,596.17 | 27.30% |
| $48 supplies | 2,647.40 | 1,548.17 | 29.49% |
| $142 freight | **2,789.40** | **1,406.17** | **35.95%** |
| Illustrative 8% sales tax | 3,012.55 | 1,258.02 | 42.70% |
| Also 25% on LCSC, $20 brokerage | 3,157.68 | 1,176.72 | 46.40% |
| Also gross K1 sensitivity | 3,225.40 | 1,117.12 | 49.12% |
| Also gross R1 sensitivity | **3,311.80** | **1,041.08** | **52.58%** |

[BenchBuild](BenchBuild.csv) distinguishes low self **$2,789.40**, plan self **$4,211.77**, and low contract **$5,994.90**. Plan uses $881.84 for unquoted functions, $354 freight, $160 supplies, $20 brokerage, $114.38 duty and $311.98 tax. It would require an 88.66% list cut. Contract low includes $320 setup and dressing plus $2,933.50 conversion. Its fixed charges already exceed $2,000. Stress self reaches $8,513.10 using six-layer specials. Cash excludes design, qualification, tools, scrap, repair, calibration, repeat spins, any new fixtures beyond allowances and owner time. No assumed value for recovered stock.

**K1 and R1 are outside these three build scenarios.** One trial R401 is carried per Power board at $6.24 total. The rest of #48 K1 is pending reconciliation. The provisional +65 Control positions each means 195 gross, with 11 Control and one mount superseded per station, ten aliases and two RFQ blocks to remap on the primary. Six ICs at $2.50 and 59 smaller positions at $0.10 per station make $62.70 gross. Take no removal credit without a mapping to this architecture. #80 R1 lacks an installed count here. The additional $80 tests four boundaries with four $4 devices and sixteen $0.25 support parts each. Those 80 assumed positions are a sensitivity only. Neither estimate validates a component, rail load, queue, circuit or placement. Neither is an upper bound.

The existing [32 unquoted functions](BenchMissing.csv) cover **72 units of parts or groups** including joint insulation, latches, guard hardware, rails, panel, protected access and trims. The physical count inside those groups is unknown. The cost of any additional independent AC disconnect, revised #79 board or coupon work, missing primary fault senders, a replacement open-return barrier, guaranteed brake cutoff, or a larger package is unresolved.

## Where a redesign can earn money

[BenchGroups](BenchGroups.csv), [BenchSectors](BenchSectors.csv) and [BenchDrivers](BenchDrivers.csv) allocate pooled cash, including excess. Recompute breaks and shipment counts before claiming savings.

* P and C consume $979.48, H and B $539.06. The four board populations therefore claim $1,518.54 before bare boards. Jaw harnesses, other station hardware, dock, tail, interfaces and stock claim $677.03. All station sets together move from $1,386.64 to $1,120.94. Station hardware drops $183.05 → $89.35 by removing service connectors, folding fins and fitting simpler witnesses. More of the frame, shared fasteners and supports must now be made locally.
* Free Control and head logic populations would still leave $2,053.75 low. Free H and B leave $2,250.34. Free mechanical sheet, copper and controller brick combined save only $202.53. Cutting all four electronics populations by **51.98%** would meet low at unchanged incidental costs. That would require new technology or repeat-production terms. A procurement target is more credible than deleting a safety lane.
* The selected analog, comparator and reference families cost $288.88. The driver and protection families cost $197.06. The STM32 and tinyAVR populations combined cost $35.75. Use the two existing station cores for the separate slow scans. Retain independent timing, proof, current, reverse, temperature and overvoltage decisions without MCU permission. A single multiplexed ADC cannot guarantee simultaneous short-circuit pickup, response on loss of its reference or a veto after its own failure. Slow LM2901B quads need open-collector pulls, valid common mode and independent fast comparators.
* A single 248 × 180 mm head would occupy 69.19 in², outside the 60 in² pool. It also abandons the stacked package. Even free H and B boards save $70. The UWE-12/10-Q48N-C costs $54.38 for one at Sager. A $48.3516 alternative needing 42 with only two displayed is unusable. A smaller auxiliary converter must survive startup, transfer and fan load. The 51.82 W run estimate alone cannot qualify one. The six selected 80 V LLS cans require ten purchased for $59.40. A cheaper or smaller bank must still pass #51 with an open path, real aging, 39 mF installed and 16 mΩ. Selection yield is unproved.
* Dropping the inverter saves at most its $165.37 and forfeits AC service. Even removing an entire one-third share of the station groups, $373.65 before re-pooling, would leave over $2,415 and sacrifice useful power and independent sourcing. A fixed non-expandable frame may remove some tail and interfaces, only $61.50 combined. Cold-only exchange, no surge and no parallel raw packs already apply. Enlarging the case might improve routing but does not eliminate protection. Refuse deletion of the second battery cut, permanent raw taps, reduced thermal isolation, omitted fuses or a bypassed outlet interlock.

## Reproducible procurement and labor

[BenchPlacement](BenchPlacement.csv) applies [changes](BenchDelta.csv) and [physical moves](BenchMoves.csv) before replicating gates and pooling per MPN. [BenchOrders](BenchOrders.csv) use [original prices](Offers.csv) and [dated replacements](AlternateOffers.csv), including order code, pack, tier, time and source digest. [Cuts](BenchCuts.csv) require continuous lengths. No stock is reserved. Quantity is checked on the date shown for the individual offer. A field lacking a verified step still needs a seller check. All unit prices are USD.

Of 274 order codes at [13 sellers](BenchSuppliers.csv), 268 have quantities covering demand, $1,946.02. Six totaling $249.55 lack numeric stock. These are 1881, 19856, 7126, WP45-10, Wire-RB-10-25 and mp-00002188. Selected fitted value $2,147.75 leaves $47.82 in overbuy and rounding. For example buy 295 FS32X225K101EGG for 291, 21 GYC for 18 installed and three selection samples, ten LLS for six installed, and three feet of 3365/26 for 180 mm × 3 plus 95 mm.

[LCSC manifest](ImportTerms.csv) covers 75 lines, **$457.53**, 367.116 g summed catalog weight before packaging. Check both Shenzhen and immediate quantities, the split increment and minimum. Stock transferable to another territory is unproved. International listings give no proof of US eligibility, local inventory, origin, authenticity of a specific lot, landed duty or delivery. The [terms and source register](BenchSources.csv) includes FCA freight prepaid or EXW freight collect, with importer obligations for licenses, duties and brokerage. The $3 charge below $15 does not apply. No optional reel service assumed. Freight depends on parcel dimensions, service and address. Replace one generic parcel by $25 / $55 / $120 and test 0 / 25 / 50% import plus $0 / $20 / $60 brokerage. The other twelve parcels, four board lots and oversize handling remain. These are sensitivities, never an assessed tariff or carrier quote.

[Labor](BenchLabor.csv) counts **5,845 SMT**, 86 through-hole placements, 224 crimp positions and at least 572 soldered ends across 82 wires per station and 40 head links. The earlier working estimate of 5,820 SMT was provisional. At 180 / 90 / 45 SMT per hour, population alone takes 32.47 / 64.94 / 129.89 hours. Add PTH assembly, wire preparation, mechanical work, setup and inspection at the explicit rates for **109.38 / 218.57 / 423.52 hours**. These imply personal work valued separately at $2,734.56 / $8,742.98 / $25,411.33. The added K1 and R1 sensitivity alone adds 2.44 / 4.58 / 9.17 hours of placement and inspection.

[Yield](BenchYield.csv) illustrates independent placement defects. At 100 ppm, 5,931 placements imply only 55.26% completely clean first passes. A 90% clean kit would need under 17.77 ppm. These calculations exclude loom, common stencil, lot, design and field failures. [Split procurement](BenchPhases.csv) reuses actual surplus. Funding one inert station population plus full P/C board pools starts at $577.35. Continuing through two repeats, head and all bulk stock, wiring and inverter would require $2,723.69 before shipping, $124.29 above one combined materials order. Split pricing cannot promise future stock. Resolve all following gates on paper before even inert commissioning. Any later prototype program must separately fund placement coupons, paste process, thermal and insulation tests, inspection and repair, authorized independent fault correlation and repeat boards.

## Electrical disposition

The proposed circuit is a costed parts allocation. No wiring authority or ready-to-run sequence follows from it. Keep the [earlier engineering gates](Engineering.md) and [outlet restrictions](Outlet.md) including absent batteries for every change, sealed fuse access, autonomous pack protection, no charging, slot-one starter and inhibited restarts on any discrepancy.

* Each station retains LM5170 at the single distributed 100 kHz reference, two mounted SER2918H-103KL coils, four auxiliary rails, permanent P2 and two independent opposed two-pole battery cuts. Keep R9670 before the split, R401 dedicated to U401 and R411 main-only. CSS4J-4026R-1L00F is 75 ppm/K versus the 50 ppm/K requirement. The 50 Ω RSET and 43.12 kΩ ILIM choices need tolerance and real interruption proof. A 102-position M1 allocation per station supplements fast phase and sum shutdowns. No credit for MCU logs as an independent limiter.
* A positive switch with its own source uses LM74502DDFR and opposed FETs where bidirectional blocking is needed. Keep TPSI3050DWZR for floating negative or isolated channels. LM74502 is a slow selector. Two 74.4 nC gates with 20 µA net need about 7.44 ms before other losses. Check C and VCAP bias, hot pull current, direct discharge, default-off permits and EN loss separately. Its 65 V class and the existing SMCJ54CA peak are incompatible without additional evidence or a local protective change. No fast-stop credit. CRSM038N10N4 needs hot resistance, clamping, SOA and gate qualification. Preserve both DC load poles, K240 A/B independent vetoes, precharge and matched main bypass. Q5011 is an independent series brake cutoff candidate. A timer and a second transistor alone cannot clear the approximately 334 W welded-sink exposure. Prove the interruption at hot current with lost bias, both failure directions, timeout, resistor energy and fire isolation.
* Three 2 mΩ head pickups at gain 20 give 40 mV/A, nominally 2.5 V at +25 A around 1.5 V. Retest saturation and common mode. The MCP3204, OPA2388 and REF5030 meter allocation requires SPI, acquisition, filtering, reference, calibration and coherent windows. Four channels at 8 ksample/s × 24 clocks require 768 kHz before gaps on 937.5 kHz. DC input metering cannot bound reactive AC loads. An unmodified NTS-450-148GFCI has no output margin at 450 W. Retain the factory grounding and GFCI envelope. Missing independent AC isolation, pilot, dead-output or overload proof blocks release.

[BenchPower](BenchPower.csv) tests 450 W at 90% inverter efficiency, 500 W at its input. The station **boost** path has two different bounds. At the highest profile voltage the most efficient boost could send the most current into the branch. Assume unity, meaning a lossless upper bound of 100%, until a smaller maximum is proved. To respect 6 A × 46 V = 276 W per branch, command at most 276 / (upper post voltage × boost maximum) − 0.2 A, rounded down and capped at the separate 11.452 A trial. For delivered power use the opposite corner, 84% **minimum** boost efficiency, lowest post voltage and 0.1 A less than command. No case requires conversion above 100%.

| 24.5–25.1 V, three stations | Unity maximum | 97% maximum, unproved |
|---|---:|---:|
| Command per station A | 10.796 | 11.136 |
| Available W after 1.666 W base transport | 658.705 | 679.696 |
| Inverter + dock loss W | 500 + 9.259 | 500 + 9.259 |
| Auxiliary feed + head allowance W | 69.384 + 20 | 69.384 + 20 |
| Reserve W | 65.870 | 67.970 |
| Remaining W | **−5.810** | **+13.083** |

SYS12 equivalent is 46.4223 W base + 0.8942 W M1 + 1.5 W head and 1 W per station provisional for added supervision and return functions, 51.8165 W total. Use 75% auxiliary efficiency and include the main feed resistance. The branch model lacks final K1/R1 current profiles and their added wiring loss. Reserve is the largest of 45 W, 10% and recovery energy per 95.786 ms. A 50 mΩ dock, 100 mV extra drop and 1.5× load trial leave only 68 mV over 45 V. This is no guarantee at actual crest or alarm tolerance. The 27.8–29.2 V branch fails even with the 97% ceiling. No trial authorizes an arbitrary pack current, software override or operation on loss of one station.

## Local storage and startup challenge

The original #46 A2 screen reached 52.829 V and 3.761 mA at 29.2 V. Do not reuse it. [BenchPulse](BenchPulse.csv) tests a different arrangement with four direct GYC1K560MCW1GS on HV_LOCAL and 48 independent strings of two 2.2 µF 100 V FS32X225K101EGG. Two more GYC and C551 remain upstream of Q_ISO. Each HV ceramic gets its own 2.2 MΩ resistor. A single ceramic short leaves the other rated for full voltage. A single open loses a string. Keep midpoint lands separate, mechanically isolate the pair members and prohibit a shared crack line. No flex termination or crack immunity is established. A bridged pair, a shorted hybrid or C551 still needs independent current interruption and containment. The healthy downstream blocking path must prevent the 80.97 J maximum head bank from feeding a local fault. Local HV energy remains about 0.574 J at 52.5 V using four 87.36 µF and 48 × 1.3915 µF upper values.

[Source C153036](BenchSources.csv) gives class II tests and insulation, including 100 Ω·F or 10 GΩ, whichever is smaller for this nominal value, following conditioning. Nominal 2.2 µF gives 45.45 MΩ under that test. It supplies no accepted installed hot-start leakage or end-of-life 51 V biased capacitance. Even 0.9 × 0.85 × 2.2 = 1.683 µF before aging and DC bias needs at least 59.42% further retention to meet **1 µF per member**. Two series members then give 0.5 µF. Assume 24 mΩ and 6 nH per string, 31.36 µF, 53 mΩ and 15 nH per hybrid and 0.2 nH common ceramic neck. Prove actual values including placement, vias, copper, aging, hot cycling and single-open redistribution. The proposed 288 HV chips and 288 bleeds occupy **5,713.92 mm²** of two-sided land reservations across three stations, before routing. Their two purchase lines including C551 cost $17.65 but add substantial placement burden.

The [solver](absorption.py) imposes a smooth 10 ns rise to two 15 A currents from 50.91 V. After 1 µs, each 11 µH winding decays against the bank with 31.5 V still driving it. It includes 2.475 mJ in the windings and 3.858 mJ further source energy in the nominal trial. Refinement halves the 7.8125 ps first interval step. Charge balance and energy residuals are checked. It excludes package ringing beyond the lumped terms, cross-coupling, real switch waveforms and threshold spread. Screen at 52.4 V to leave 0.1 V below 52.5 V.

| Refined peak | V |
|---|---:|
| Trial | 52.265 |
| One hybrid lost | 52.292 |
| One series string open | 52.275 |
| Common neck 0.5 nH | 53.331 |
| Cutoff delayed to 5 µs | 52.726 |
| Twelve strings | 53.594 |
| 17 A per phase | 52.445 |

The edge is dominated by impedance. Halving the trial capacitance barely changes its peak. No guaranteed common neck, hot impulse, interrupt time or DC bias bound exists. A lower-count version fails and the larger assembly cannot be credited. Requalify reverse blocking under the changed input storage, including the earlier 6 µs and 8 µs cases for low lead inductance. Recheck #51 line response, shaped branch and inverter loss, expiry to cessation, phase and aggregate fault directions, independent bias loss, and every service exclusion. No passive result replaces those requirements.

[BenchPilot](BenchPilot.csv) models a first-station cold charge only, with no energization permission. K_OUT requires a dead matched trunk, protections armed and PWM inhibited. Two 10 Ω ±5% AC03 elements on K_PRE charge local stores with K_B and K_BP open. Match proof of 83.5 mV ±2 mV caps actual 85.5 mV across at least 19 Ω. Guarantee pickup by 81.5 mV using 21.2 Ω maximum and 650 µF. Hardware needs independent slope and stall trips before closing K_MAIN, followed by a proved open precharge. Each isolated hybrid and C551 gets a normally conductive BSS126 with 27 kΩ upper, 39 kΩ source, 180 kΩ gate-source, protected negative gate bias and MMBT5551 permission. During mute the gate is pulled to its own return, with 3.25 V maximum source trial. M1 residual, leakage, divider and fan-in assumptions are explicit in the calculation. No path may defeat raw isolation or allow charge back to a pack.

Use the existing protected branch after F2101 and R2101, separate opposed K_BP with 22 Ω and K_B bypass for head charge. No unmetered starter tee. Use 92 mV ±2 mV versus 20.9–23.3 Ω, guaranteed at 90 mV. Account for 60 mF, 100 ms per proof dwell, two seconds overhead and 24 W controlled ramp to 48.4 V. At 29.2 V and selected leakage the local load is 3.569 mA, bank 2.680 mA and total 14.41 s before a 22 s early expiry. Keep a hard 30 s overall limit. The GYC value 224 µA is after two minutes at 20 °C. LLS 0.1 mA and ceramic 2 µA are selection targets. A 2.213 mA can or 15 µA ceramic population stalls the modeled start. No hot leakage guarantee, guaranteed selection yield or separately proved timing exists. A shorted local resistor leaves up to 104.45 W on the other at 31.5 V, 1.045 J even at a hypothetical 10 ms trip. A stalled bank resistor initially sees up to 47.5 W. Verify independent cut, no retrigger, hot pulse and thermal shutdown or reject. The separate 12 Ω inverter path still requires corrected capacitance and timing proof.

[BenchDecay](BenchDecay.csv) tests each isolated terminal with 0.5% rebound and 25 mV uncertainty below 1 V. Candidate discharge takes 27.3 s for a hybrid at 1 µA backfeed, 27.3 s per ceramic at 10 nA and 46.3 s per selected can. A 1 µA feed alone prevents safe decay on a ceramic. Each trapped island requires guarded dead proof. Missing discharge, failed mute or unavailable observation locks access.

## Construction limits

[BenchFab](BenchFab.csv) uses four separate four-layer pools, 1 oz, 8 mil drill and ring and 5 mil spacing, subject to [manufacturing limits](Manufacture.md). P grows to 78 × 145 mm and C to 77 × 141 mm. Test P at y18–163, z4–82 and C at y19–160, z3–80 within the original 86 × 167 × 105 mm envelope. The earlier 19.219 L nominal enclosure and 19.592 L high case remain targets only. Proud latches gave 20.033 L. No original solid-model pass transfers. The primary 0.45 mm stress closure had 17 failures including two HV valve clearances. J9603 access, 140 supplier dimensions, structural support and fire barriers, vent routing and fastener captures are unresolved.

[BenchDensity](BenchDensity.csv) gives P/C/H/B 59.75 / 59.65 / 49.42 / 59.18% of both faces after limited PTH shadows. Full shadows raise C to 60.33% and B to 81.88%. Even 65 added 4.2 mm² positions per C raise the gross estimate to 60.91% before R1. If eleven superseded C parts were equally small, net 54 still gives about 60.69%. No automatic credit for removals. The 60% screen is a study rule. Routing, local current loops, tap isolation and thermal keepouts still decide feasibility. The 495 prior reserve locations cannot be assumed to coincide.

Three IDC leads and a terminated tail use four 321026SG0ABK00A01 headers and four 531426YBS1BW01 sockets, buying five and six. Retain the earlier 24 conductors and leave two dark. Nominal 8.8 + 13.6 − 5.7 = 16.7 mm against an 18 mm recess does not establish cable bend, dead-front, clamp or extraction clearance. Verify all pilots, clock skew, CAN timing, P2 loss and the absence of alternate returns. A 111.8 pF load exceeds a 100 pF characterisation. A stale decision, missed frame or unsafe link must inhibit operation. No live exchange.

[BenchAl](BenchAl.csv) nests 42 folded 75 × 19 mm fins in the existing 36 × 48 inch 5052 sheet by replacing three rear shutters with 28 mm returns relying on H02 and K02 shared walls. Independent insulated barriers remain required. A 14 mm leg, approximately 4.1 mm foot, 1.016 mm stock, 1 mm inner radius and 4.286 mm pitch need actual tooling and clamping checks. [BenchFins](BenchFins.csv) assumes 56 W total per station, 30 W through 0.0252 m² at 90% fin effectiveness, 35 °C inlet and 10 K interface rise. At 4 CFM and 40 W/m²K the trial exceeds 106 °C. Even favorable convection needs fan pressure with the fitted guards, installed pad resistance, hot component limits, measured derating and flow-loss shutdown. No thermal acceptance.

## Separate primary audit and replay

At the separately reviewed #59 snapshot, 917 price rows and 1,545 mixed units gave $1,871.06546 / $3,424.37596 / $8,514.04096 plus $25.799 T4 overbuy. The 1,538 nonzero project/reference entries reconcile including repeated switches and spares. Keep project in the key for C2101–4 and R2113. No duplicate charge was found for the brick, F2101/R2101, K/F/R2501, Q98705–12, R2401/04 or AC1 observer. Classification of twelve GRM capacitors and IO1 PLTs creates $12.48 and $4.362 plan variations. AC.Shock, Harness.AClocal and Host.AC retain historical scopes. Receiver, guard and codec costs do not cover missing DEAD_OUTPUT or LIMIT_OK senders, independent isolation or brake B01/B02. The 8 A Finder needs transient evidence. #79 extra board estimates $18 / $80 / $250 belong to the primary branch. These budgets are alternatives and cannot be added.

Run offline from this directory. The first command verifies the checked-in tables without changing any file. The second tests the original study plus import stock, counts, overbuy, cash, envelope, numerical convergence, pilot failure and power margins. Regenerate with `python3 -B study.py --write` only when changing inputs.

```sh
python3 -B study.py --check
python3 -B -m unittest -q test_value.py test_bench.py
```
