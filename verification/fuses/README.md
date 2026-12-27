# F501 and F1101 · external branch fuses

**Study scope.** Apply the [current evidence rule](../../docs/requirements.md#evidence-for-decisions). Historical thresholds, recommendations and pass/fail columns below reproduce the stated trials only. Re-establish limits for the actual parts and operating conditions before making a design decision.

**Engineering HOLD · 0 units, 0 J.** The hardware choice establishes a fit and protection study. Fault duty, hot operation, environmental sealing and touch protection of the installed assembly remain unverified. Keep all existing inhibits and [stage restrictions](../../docs/requirements.md). Cold service only.

**Shared-rail update.** Both fuse positions, carriers and positive runs remain. [SharedStation](../../electronics/distribution/README.md) replaces the return contact with W9601. The M07 route to K90011, hot path budget and zero-sensing assignments below refer to the older installation. Verify the revised high-current bond, fault paths and service proof separately.

[Disconnect schematic](../../electronics/interfaces/Disconnect/Disconnect.kicad_pro) · [Fuse sheet](../../electronics/interfaces/Disconnect/Fuses.kicad_sch) · [Station](../../mechanical/Source.FCStd) · [Parts](../../electronics/interfaces/Parts.csv) · [Wire ends](../../electronics/interfaces/Breakout.csv)

## Parts for three stations

Each position takes one of each row. The two solder sockets stay attached to the panel. The removable slotted carriers hold the cartridges. Prices use the six-piece tier for each line at Farnell UK on 26 December 2026.

| References per station | Part and drawing | Stock code | Each, ex VAT | Six |
|---|---|---|---:|---:|
| FH501, FH1101 | [SCHURTER FEC 0031.1631](https://www.farnell.com/datasheets/3975272.pdf) solder socket and SW19 fixing nut | [1651783](https://uk.farnell.com/schurter/0031-1631/fuse-holder-10a-panel-mt/dp/1651783) | £3.96 | £23.76 |
| FC501, FC1101 | [SCHURTER 0031.1613](https://www.farnell.com/datasheets/3975271.pdf) black slotted 6.3 × 32 mm carrier | [1608341](https://uk.farnell.com/schurter/0031-1613/fuseholder-6-3x32mm-panel-mount/dp/1608341) | £3.69 | £22.14 |
| F501, F1101 | [Littelfuse 0314010.MXP](https://www.farnell.com/datasheets/4601088.pdf) 3AB 10 A fast ceramic cartridge | [1453896](https://uk.farnell.com/littelfuse/0314010-mxp/cartridge-fuse-fast-acting-10a/dp/1453896) | £1.11 | £6.66 |

**£52.56 for the six sets.** The [parts register](../../electronics/interfaces/Parts.csv) uses $67.20 with each unit rounded to cents at $1.2787/£, the [18 Dec 2026 H.10 observation](https://www.federalreserve.gov/releases/h10/20261221/). [Offers.csv](Offers.csv) records stock, tiers and fingerprints of the pages and drawings reviewed. Requote before any future order. Shipping, taxes, spares, service door, fasteners, seals, insulation, wiring and labor are outside these three lines.

The 29 Nov 2022 FEC drawing pp. 2–4 pairs these components as 0031.1633. Count the socket and carrier separately once. The [socket model](https://www.farnell.com/datasheets/1022213.pdf) and [listing photo](https://uk.farnell.com/productimages/standard/en_GB/1651783-40.jpg) show the fixing nut. Require one matching nut with each socket and verify pack contents. Reject an incomplete kit. The 30 Nov 2022 carrier sheet p. 2 distinguishes 0031.1613 from the 5 × 20 carrier and the fingergrip version.

## Interface and service

* Route K501.2 → OUT_F → FH501.1 deep → **F501** → FH501.2 carrier → BUS_TAP at J104.1 → FH1101.1 carrier → **F1101** → FH1101.2 deep → TEE_F → Q90009.2. The numbers are project assignments. Confirm the tab-to-contact map by continuity on loose samples before fixing the harness. The source and tee each face a recessed fixed contact. Either side of either socket can be energized. Keep the two unfused stubs short, independently sheathed, restrained and insulated through the joints.
* FEC pp. 1–3 give a 19 mm flange, 4 mm projection, 56.5 mm overall depth, M16×2 P1 mounting, 9 mm maximum panel and 1.2 N·m **maximum nut** torque. Use the single-flat hole, diameter 16.00–16.15 mm and 15.00–15.15 mm across the flat. The driver slot is 7 × 1.8 mm. Confirm carrier engagement and tool torque separately. The 11.85 mm carrier diameter and 34.5 mm maximum length describe its outside.
* The 314 drawing p. 3 gives diameter 6.35 ±0.30 and length 31.75 ±1.12 mm. Relative to 6.3 × 32, diameter spans −0.25 to +0.35 mm and length −1.37 to +0.87 mm. A modeled 7.2 mm bore leaves 0.275–0.575 mm radial play. The installed nominal ends need 1.12 mm travel each way in aggregate. SCHURTER omits actual bore, contact travel and retention limits. Require manufacturer fit confirmation and four corner gauges combining Ø6.05/6.65 with 30.63/32.87 mm. Check minimum preload, short-link retention, long-link closure, extraction without leaving a ferrule behind, cycling and vibration. No contact or retention credit from the model.
* The PC2, IP40 socket sits under a separate gasketed, captive service cover. No water rating follows. Verify ingress after cycling, insulation, rear boots, anti-rotation and both poles against applicable touch probes with either or both carriers seated, partly withdrawn or absent, including a stuck or broken link. Reject accessible conductors or any condition that could expose the adjacent live cavity. No live extraction or load breaking.
* For future qualified service follow [cold isolation](../../docs/requirements.md#fuse-service) before opening the cover. Lock out all batteries, starters, auxiliary supplies, external feeds and the common bus. Prove zero current and discharge with a proved instrument at protected points on OUT_F, BUS_TAP, TEE_F, head and isolated stores including CAP_P, relative to returns and case. Check residual energy, meter loading and rebound at each island. A stop command, blown link or dark display gives no clearance. Missing proof or access blocks service.
* Diagnose the fault and inspect both positions. With verified isolation, release the captive cover screw and use the slotted carrier to remove the named link from outside. Keep both boards and cooling in place. Replace only with the specified cartridge after qualification. Reject damaged holders, loose contacts or compromised seals. Verify seating, continuity, insulation, seals and closed cover before any separately authorized restart. No added mechanical interlock.

### Missing proof with the cover closed

**Service remains blocked.** In the [Disconnect pin register](../../electronics/interfaces/Pins.csv), U90140 and U90141 see BUS_TAP and TEE_P. Neither sees OUT_F or TEE_F directly. U90139 sees OUT_F but also lacks TEE_F. An open tee switch can separate TEE_F from TEE_P, a broken T15 or T16 can split BUS_TAP, and the retired K90011 could separate J104.2 (TEE_N) from PGND. The monitors are provisional and cannot prove isolation after losing power.

A future option is a separate keyed, sealed, touch-protected test port accessible with the cover shut. It is absent from the current circuit and housing. Give each of the four holder tabs and each of PGND, TEE_N and case two independent sense paths. Put two series voltage- and pulse-rated limiters at each pickup inside the insulated termination, ahead of any added lead. Keep the paths floating and separate. Review single faults, leakage, insulation, routing, ingress and fit before adopting this option.

An isolated, independently powered tester would need proof before and after use, checks for opens, crossed leads and failed limiters, and removal of all test stimuli. Measure each contact against both returns, case and the other contacts. Bound initial voltage, polarity, common mode, meter loading, uncertainty and rebound. Require separate evidence for current, stored energy and all other islands. A voltage reading alone cannot clear service.

**False low example.** With two hypothetical 100 kΩ limiters per lead and a 10 MΩ differential input, the meter reads 0.48077 V from a stiff 0.5 V source. A 5 V island behind 100 MΩ reads only 0.45290 V. The meter can also discharge a floating capacitor before recording it. Neither figure is a pass threshold. Unknown source impedance, unproven continuity or unresolved rebound blocks service.

## Electrical screen

The FEC and cap sheets state **600 V DC, 20 A UL/CSA**. The separate IEC heat rating for this cartridge size is 4 W at 10 A and 23 °C. Holder ambient range is −40 to +85 °C. The socket sheet gives ≤10 mΩ at 100 mA. The 314/324 sheet, 29 Oct 2024 pp. 1–3, code 010., specifies **10 kA at 125 V DC**, 10.5 mΩ nominal cold and 206 A²s nominal melting at 100 A. Confirm applicable agency conditions. The assembly has no established short-circuit withstand or breaking rating.

The 240 W goal and fuse marking cannot bound a fault. Calculate current from actual loading, voltage and ripple. The link's 25% continuous derating and a conservative 0.90 temperature factor from p. 2 give a 6.75 A comparison within the holder ambient range. Normal RMS, ripple, inrush, overload duration, repetition, aging and local heat must be qualified separately.

### Drop and heat

[Heating.csv](Heating.csv) uses DC current for mean drop and DC² plus zero-mean ripple RMS² for heat. At 5 A, two cold links plus two 10 mΩ socket allowances give 41 mΩ, 205 mV and 1.025 W. The [46 mΩ thermal allocation](../thermal/loads.py) would leave 5 mΩ for four solder joints at 1.25 mΩ each. This reconciles the original 1.15 W screen only. Measure complete assemblies by four-wire methods, including hot and aged extremes.

| Trial with doubled link resistance | Pair loss | Each link | Margin at 60 °C | Margin at 65 °C |
|---|---:|---:|---:|---:|
| 5 A | 1.675 W | 0.525 W | +0.375 W | −0.025 W |
| 6 A | 2.412 W | 0.756 W | +0.144 W | −0.256 W |
| 8 A | 4.288 W | 1.344 W | −0.444 W | −0.844 W |

Margins compare **one link** to 0.9 and 0.5 W read conservatively from the lower 1.0 In curve on FEC p. 3 for 6.3 × 32. These are local air temperatures. Measure the sealed bay and terminal hot spots. Doubling link resistance is a sensitivity with no upper-bound claim. The 6 and 8 A cases show sustained heating if current persists. 8 A exceeds the continuous comparison. For pulses integrate actual current squared over time and evaluate cooling between events. No pulse rating follows.

At 24 V input, 240 W, 5 K recirculation, [Joints.csv](../thermal/Joints.csv) leaves 2.89 K clean and **−2.54 K worn** against the 70 °C group limit including 3 K allowance. A sealed bay needs its own thermal test. Recompute installed losses and trips before release. Replace the original term once in the energy balance to avoid double counting.

For [T14–T17](../../mechanical/reports/FuseRuns.csv), the 141.85 mm routed total plus 10 mm per end and 0.5 mm tolerance per run gives 223.85 mm of copper. A 16 AWG trial at 1.31 mm², 17.24 mΩ·mm²/m at 20 °C and 0.00393/K gives 3.52 mΩ at 70 °C and 0.088 W at 5 A. Verify actual stranded resistance, bend, termination, jacket, bundle ampacity and fault duty. The trial gives no cut length or wire approval.

The [export balance](../thermal/Balance.csv) already allocates R502, K501, both fuse assemblies and a 20 mΩ remainder called J104_links. At the [100 °C copper trial](../thermal/balance.py), T14–T17 consume 3.87 mΩ and M03/M04/M07 consume 5.598 mΩ of that same remainder. Only 10.53 mΩ remains for Q90007–Q90010, K90011, terminals and other branch connections. Even a hypothetical 3 mΩ per FET overspends it by 1.47 mΩ before the return contact or connectors. Rebuild the complete hot branch budget with measured values. Calculate shared tee-to-head losses separately. Exclude K90011 on the permanent return.

### Protection in both directions

[Storage.csv](Storage.csv) uses **illustrative isolated RC loops** with an ideal conductor at the fuse location. At 52.5 V the compact head's six nominal 6,800 µF cans store 56.23 J. [C502](../../electronics/README.md) alone stores 1.13 J and can remain charged if R580 opens. The isolated source model uses E = CV²/2, initial current V/R and unrestricted integral E/R. At 5.25 mΩ the simple initial-current expression reaches 10 kA. The 5 mΩ head trial exceeds that comparison. No measured loop impedance, available fault current or clearing time follows. Assess actual ESR, inductance, wiring, maximum battery contribution, other stations, switches, failed semiconductors and separated segments.

* A short at J104 can receive independent contributions through opposite links. A fault outside the pair can leave one local feed unfused. Assess each end separately with either disconnect failed and the other sources active. Equal cartridges in series give no guaranteed selectivity. Coordinate F2101 and the individual bank fuses, battery protection, hardware cuts, K501, tee switch and clamps.
* At reference conditions the sheet permits up to one hour at 13.5 A and 15 s at 20 A, with a four-hour minimum hold at 10 A. Current-limited faults may never clear. Retain independent fast shutdown, reverse and overcurrent sensing, discharge and latched restart controls. Trace faults below fuse pickup and with individual conductors open.
* Require worst-case DC interruption data at the actual time constant, peak let-through, arc voltage, total clearing I²t and pulse aging. Compare against both holders, conductors, solder joints, switches, J104 and adjacent insulation. Nominal melting I²t alone cannot establish those limits. Reject if either end lacks margin, containment or verified zero-energy access.

Run `python3 -B verification/fuses/check.py --check` offline to compare the six parts rows, currency estimates, monitor coverage, meter loading, wire lengths, thermal allocation, store populations and calculated tables. `--write` regenerates the two trial tables after reviewing assumptions. A passing comparison leaves all [stage decisions](../../docs/Signoff.csv) unchanged.
