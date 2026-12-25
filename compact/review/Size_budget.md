# C3 | Packed size and fit limits

**The concept occupies 18.71 L in storage.** The 314 × 266 × 224 mm outer box is 27.55% smaller by volume than the [Jackery Explorer 2000 v2](https://www.jackery.com/products/jackery-explorer-2000-v2-portable-power-station). Its sorted edges are 21, 26 and 40 mm shorter than the Jackery's 335 × 292 × 264 mm. The comparison includes the carrying case and excludes the three external batteries. It applies only to the dry, disconnected, discharged kit.

**The main fit risks are the cable exits and the protected AC outlet.** Keep the nominal box as the packing target. Reserve the remaining clearance up to the 320 × 270 × 230 mm stretch envelope only after measuring supplier parts. Its 19.872 L leaves little room for protrusions.

## Where the space goes

| Allocation | Nominal mm | Box volume |
|---|---:|---:|
| Shared DC chassis with three cartridges | 300 × 250 × 112 | 8.400 L |
| Three two-pole harnesses, six clamps and three plugs | 300 × 115 × 93 | 3.209 L |
| **DC subtotal, sum of allocated boxes** | | **11.609 L** |
| Detached inverter, AC protection and feed | 300 × 133 × 93 | 3.711 L |
| Case, packing, dividers and other space | | 3.390 L |
| **Complete outer case** | **314 × 266 × 224** | **18.709 L** |

The DC subtotal counts the two occupied zones. Removing the inverter leaves the same exterior case. The 308 × 260 mm nominal inner plan leaves 4 mm per side in X and 3 mm in Y around the 300 × 254 mm upper allocation, including 6 mm for separation and clearance. Height combines 4 mm base, 2 mm pad, 112 mm chassis, 2 mm stand-off, 3 mm shelf, 1 mm liner, 93 mm upper zone, 2 mm clearance and 5 mm lid. Internal electronics are allowances. In particular, the 98 × 48 × 80 mm storage and metering bay allows only 0.376 L for the bank, measurement and protection.

## Fit checks before committing the case

- **Clips.** The [Mueller BU-111](https://www.muellerelectric.com/product_files/1046/DS-BU-111-%40.pdf) is 107 × 53 × 22 mm lying flat. A pair on 58 mm centers leaves a nominal 5 mm between grip envelopes and 2 mm against each outer side. The modeled positive fuse cover uses 24 mm length. At 57 mm overall grip height, the side clearance vanishes. Measure the fully fitted thermistor, resistor pods, boots, fuse holder and insulated covers.
- **Harness winding.** Each pole uses about 495 mm between the clip exit and plug, including the fuse or boot. A 6.5 mm six-wire jacket on a 51 mm centerline radius occupies 108.5 mm across the 115 mm bay. The tighter curved exit reaches about 25.7 mm radius, only 3.95 jacket diameters. A 27.5 mm occupied layer, 30.5 mm pitch and 0.6 mm separator leave **1.20 mm each side**. Reducing the box to 218 mm height reduces this gap to 0.20 mm. Within each layer the turn separation of 7.25 mm gives only 0.75 mm axial clearance with the current jacket. A larger jacket needs new routing. Test springback, bend limits, closure and actual reach with a physical loom.
- **Inverter and feed.** [MEAN WELL NTS-450](https://www.meanwell.com/Upload/PDF/NTS-450/NTS-450-SPEC.PDF), case 282A dated 2024-11-25, gives 210 × 130 × 55 mm with ±1 mm mechanical tolerance. The 133 mm bay leaves only 1 mm per side at maximum body width when centered. The 10 mm feed has 442.5 mm of cable between 34 mm boots. Its packed radius is 46 mm and the deployed study uses 40 mm. The two 24 mm wide plugs span 116 mm across the bay. A 60 mm bend radius would raise this to 144 mm, 11 mm too wide. Verify lug projection, plug strain relief, insulation and the feed's combined power and control bundle.
- **AC protection.** The nominal X stack uses 20 mm inlet allowance, 210 mm body, 4 mm seam and 64 mm pod, leaving 1 mm at each end. The 64 × 122 × 56 mm shell offers **at most 0.437 L before walls**. The adapter insertion must extend into it. Reconcile actual outlet depth, two independent monitored disconnects, shock protection, breaker, limiter, reset, grounding, insulation spacing and cable routing. No complete assembly has been selected. Preserve the protective functions if the case needs to grow.

## Sensitivity to substituted hardware

| Illustrative change | Revised outer mm | Liters | Implication |
|---|---:|---:|---|
| Tighter 28.5 mm layer pitch | 314 × 266 × 218 | 18.21 | Only 0.20 mm at separator |
| Inverter body +1 mm on every axis | 315 × 267 × 225 | 18.92 | Retains nominal spacing |
| Protection pod width 80 mm | 330 × 266 × 224 | 19.66 | Exceeds stretch length |
| 7.5 mm jacket at 60 mm minimum coil radius | 314 × 285 × 224 | 20.05 | Depth only, layer redesign still required |
| Both larger pod and larger winding | 330 × 285 × 224 | 21.07 | Exceeds 20 L |
| [NTS-2200](https://www.meanwell.com/Upload/PDF/NTS-2200/NTS-2200-SPEC.PDF) in this stack | 524 × 406 × 267 | 56.80 | Its bare 420 × 270 × 98 mm case already exceeds the reference length |

These projections keep the same arrangement. They do not establish a minimum across all orientations. The 6.5 mm jacket is provisional. An illustrative 3.9 mm force conductor plus five 1.5 mm signals, 72% packing fraction and 0.4 mm outer wall estimate a 6.86 mm bundle before allowance for twist or shielding. The sensitivity sweeps do not specify approved bend radii or cable construction.

Run `python3 source/budget.py` from the directory containing the C3 README to reproduce the [volume](budget_volumes.csv), [case](budget_cases.csv), [layer](budget_layers.csv), [clip](budget_clips.csv), [bundle](budget_bundles.csv), [coil](budget_coils.csv) and [feed](budget_feed.csv) tables. The model screens geometric allowances only. Check the actual packed kit separately from deployed cooling and service clearances.
