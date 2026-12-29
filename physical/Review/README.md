# Complete kit review

**Offline engineering only · HOLD.** This review began with `736b916` on `design/distributed-450`. It checks the three repeated stations, intact inverter and dock, six battery leads and travel case. No circuits, firmware thresholds, sign-offs or battery qualifications change. The reviewer made the corrections below. Separate acceptance under [Signoff](../../docs/Signoff.csv) remains open.

## Findings and dispositions

* **Assembly clash corrected.** Reopening the deployed STEP found two 1.095159 mm³ intersections. LD-06 had passed a Ø2.30 target probe, but the two Ø4.50 PEEK blanks on S01 struck its Ø3.80 holes. The revised [MP-064](../Station/Manufacture.md#a-face-dielectric-blanks) nose ends at X0.80. All six use the same 2.40 overall length. That leaves 0.46 axially at LD-06, or 0.16 under the proposed combined error. The B-side lid and body on the preceding station clear by 1.80 and 1.645 mm. Both target lands, the PCB, mask, contact registration and closed end remain unchanged. [Inspect via tenting](../Load/README.md) at both apertures. The nearest Ø0.35 drill mouth has 0.175 nominal radial margin. Confirm centring, retention and dielectric performance under contamination and after cycling.
* **Fan access corrected.** A 30° turn of any modelled M3 fan nut enters the barrel by 0.09039 mm³. A Ø7.50 socket also fouls. Hold a flat toward the barrel with the [open counterhold](../Station/Manufacture.md#thin-parts-inserts-and-drive-profiles) on the detached fan. Turn the slotted MP-121 screw. Its 0.14 projection past the nut and 0.2774 radial barrel clearance need tolerance and retention evidence.
* **Handling.** On the [battery plug](../Station/README.md), lift at guide release. The former 13 mm straight pull hits two A-rail screws. For [S9400](../Case/Travel.md), Schneider specifies 4.3 mm total operating travel. The 0.10 flange margin belongs to an adverse 8.00 external stroke. Verify force, positive opening, twist reset and actual motion.
* **Case and forming.** [Outside](../Case/Outside.csv) gives 424 × 355 × 126.6 mm or 19.055832 L including the bottom doubler. Adding every assigned excursion once gives 427 × 358 × 129.6 or **19.8114336 L**. Only 1.23354 mm of extra height remains at that width and depth. The 131 mm case fails. [Trial mass](../Case/Mass.csv) is 13.212 kg including both sliding spans once. Structural checks use 16.65 kg. Gauge after loading and environmental conditioning. The 146 sheet profiles and 21 brake records reconcile by file and bend calculations. Require bend coupons, material certification, compensated tools and post-form inspection, particularly the [0.20882 web](../Station/Manufacture.md#tight-features-and-adverse-checks).
* **Inverter.** The generic 282A ±1 mm tolerance cannot establish exact NTS-450-148GFCI fit. The [receiving overlay and clearance trial](../Load/Inspection.md) use an assumed face. The Ø38 approach leaves only 0.50 at a projected slot. Obtain the controlled option drawing or verify the actual appliance, slot and button access, clear ventilation, protective continuity and source approval. The intact factory outlets end the kit. The [installer still must resolve branch protection](../../docs/User-Manual.md#before-installation) for both outlets.

## One-kit material boundary

Use [Station Demand](../Station/Purchase.csv), [Harness QtyKit](../Harness/Purchase.csv), [Load Qty](../Load/BOM.csv) excluding `Unit = asm`, and [Case Qty](../Case/BOM.csv) excluding `Process = installed reference`. These leave 198, 34, 121 and 142 rows. The purchased PCB placements are the FIT rows on three Power, three Control and one Inverter board, 1,490 total. Charge Power's four chassis resistors per station through Station. The wedge and three driver pieces also count there. Case adds the three hex keys. The [seven quoted articles](../Case/LeadQuotes.csv) are a subset only.

The wire check uses upper cut lengths on the bulk loom (28,389 mm), passive key (211 mm) and the [six packed cut patterns](../Case/Cuts.csv) repeated three times (10,145.4 mm). Add the 19 [Load blanks](../Load/ControlStock.csv) and [bond](../Load/Bond.csv) at 4,256 mm for **43,001.4 mm** of Alpha wire across different gauges and colours. Exclude integral fan, thermostat and fuse-holder tails. Allow for pack quantities, qualification cuts and waste separately.

* **Station** uses 6713 22 AWG at S9400.11/.12/.21/.22 on H126/H066/H074/H057 respectively, superseding the four 24 AWG planning allowances for fit only. The nearest jacket bend limit across all 279 Alpha arcs is H052 with 0.0635 mm left at maximum OD. A 0.10 reduction fails. Check the [block entry, tool order and retention](../Harness/Handoff.md).
* **Load** uses 6714 20 AWG for INTERLOCK, SEAT, LOCK and STOP from J9106.S7 through both D4NS bodies and S9150 to W8, superseding four 24 AWG allowances. S8 remains 24 AWG. Require [termination approval](../Load/Wiring.md#end-preparation), including the 63900-4500 crimp, ring and bare clamp acceptance, and strain and wetting on W8. Preserve all interlocks.

## 450 W sensitivity at three equal gross shares

Assume a linear load, 91% typical NTS efficiency at 50 V, and [run](../../electronics/Control/Reconcile.csv) auxiliary outputs of 13.6352, 13.6352 and 14.6171 W at 80% conversion from P1. Each station supplies **(450/0.91 + 41.8875/0.80)/3 = 182.2883 W gross**. After its own takeoff S01 and S02 each export 165.2443 W net, S03 exports 164.0169 W. [Battery-fed bias and uneven shares](../Case/Clamps.md#power-and-fault-limitations) are separate comparisons.

The third column uses the indicated loaded voltage at the PCB as in [Demand](../Power/Demand.csv). The fourth instead places that voltage at each battery post. It solves I(V − IR) = gross / boost efficiency with [6.731259 mΩ](../Harness/PathsR.csv) of 85 °C leads including the station pair and **3.55 mΩ nominal cold F101**. Currents and watts below are per station.

| Batteries | Boost | A at given PCB V | A at given post V | PCB V in post case | Wire + F101 W in post case |
|---|---:|---:|---:|---:|---:|
| 3 × 12 V | 95% | 15.990 | 16.215 | 11.833 | 2.703 |
| 3 × 24 V | 95% | 7.995 | 8.023 | 23.918 | 0.662 |
| 3 × 12 V | 90% | 16.879 | 17.130 | 11.824 | 3.017 |
| 3 × 24 V | 90% | 8.439 | 8.470 | 23.913 | 0.738 |
| 3 × 12 V | 80% | 18.988 | 19.308 | 11.801 | 3.833 |
| 3 × 24 V | 80% | 9.494 | 9.533 | 23.902 | 0.934 |

Even the optimistic 12 V post case exceeds K402's 16 A carry point and the [25 °C holder and cartridge guidance](../Case/Clamps.md#power-and-fault-limitations) of 12 and 15 A. The [Power heat screen](../Power/Review.md) also challenges 95% efficiency. These mean-current examples omit contact losses, hot fuse rise, unequal sharing, RMS ripple and all output-distribution drops. They give no operating permission at either voltage. Verify heating and source fault energy including the **40.264 mm unfused** positive tail. The 20 A fuse cannot protect that segment.

## Reproduce

Run from the repository root with assertions enabled. The first test uses standard Python. [Profiles](profiles.py) needs ezdxf 1.4.5. The last three checks use Debian FreeCAD 1.0 and NumPy.

~~~sh
python3 -B physical/Review/check.py
python3 -B physical/Review/profiles.py
physical/Harness/run.sh ../Review/tooling.py
physical/Harness/run.sh ../Review/fit.py Packed
physical/Harness/run.sh ../Review/fit.py Deployed
~~~

The 146 DXFs cover 425 blanks across the bills, 215 from Station, 35 from Load and 175 from Case. Follow [Load stock profiles](../Load/Manufacture.md#reading-the-set) for the 13 cold-cut pieces. The files contain 1,254 CUT entities and one separate bend reference. Each outline closes at 0.00001 mm coordinate resolution. Independent line and circular segment integration gives a maximum net area discrepancy below 0.000007 mm².

[Fit](fit.py) reads the issued neutral assemblies independently of their generators, verifies member counts, placements and outer dimensions, and checks cross-assembly candidate solids for common volume over 0.00001 mm³. It proves empty regions of the pan and lift loops before rejecting candidates inside those regions. [Station](../Station/README.md), [Harness](../Harness/README.md) and [Load](../Load/Resume.md) separately cover internal interference and motion.

| [Kit STEP](../Case/Exchange/Envelopes.csv) | Placements | Solids | Pairs within proven voids | Pairs tested by solid intersection | Interferences |
|---|---:|---:|---:|---:|---:|
| Packed | 83 | 17,774 | 21,519 | 2,144 | 0 |
| Deployed | 86 | 17,798 | 0 | 2,402 | 0 |

Both runs also checked straight axial separation at all six blanks. For this clearance check the opposing solids were allowed 0.30 extra axial approach and 0.25 each way along Y and Z. For aperture coverage, keep the **combined radial** error within 0.25 as specified in [Manufacture](../Station/Manufacture.md#a-face-dielectric-blanks).

Use [MP-064 on page 16](../Station/Machining.pdf#page=16) and the [station solid register](../Station/Exchange/StationParts.csv) for the nose depth. The shaded views illustrate assembly order. The 0.80 shortening removes 25.447 mm³ of PEEK from each station and 76.341 mm³ from either kit position. It preserves the outer dimensions and the hole patterns. A nominal dry fit does not establish clearances through manufacture, transport or live service.
