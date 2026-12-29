# Lower tier retention

**Offline mechanical review · HOLD.** The [load assembly](../Load/Pack.md) supplies the machined shoes, skids and dock. [Supports.csv](Supports.csv) describes the frame-side stock. Only the pins, cushions and lower guides belong to the case. The [land register](Lands.csv) refers to finished metal and gives nominal contact centres before subtracting blind seats. All dimensions in mm. No additional mount or appliance modification.

## Coordinates and contacts

Translate the load by (407.90, 151.00, 2.00) and each station by (16.30 + 126 i, 3.70, 1.90) for i = 0, 1, 2. X runs left to right and Y front to rear. Keep case hardware outside the entire [load prism](../Load/Reservations.csv), X75.90…419.60 Y210.00…351.50 Z2.00…88.70, except at designated lands. Preserve the stop and fuse no-contact volumes, the face of the GFCI and the rear moving spans. The shared [tools](fieldkit.py) occupy X12…71 in the vacated left end.

| Group | Upper pads | Lower pads | Target N on each upper / lower | Fitted range N |
|---|---:|---:|---:|---|
| Three stations | 12 | 12 | 17 / 17 | 14–20 |
| Inverter bed | 4 | 2 | 24 / 48 | 22–26 / 44–52 |
| Dock | 4 | 4 | 18 / 18 | 16–20 |

The [spring solution](BearingFit.csv) starts at **372 N per face** before gravity or overturning. Each skid is split into two calculation patches. Moment balance puts 46.76 and 49.24 on the two skids. Preserve the patch bias in BearingFit.csv. The shelf ribs and eight side receivers react the initial load before the lid is fitted. The partition stiffens the floor and stops 0.80 below the shelf. Keep that gap clear.

The sole seats at Z2.50. The upper load and station lands are 86.00 and 85.70 above their soles. With shelf underside Z89.95, the installed upper cushions measure 1.45 and 1.75 respectively. Control relative elevations to ±0.10 after fitting. Match free build locally, measure every preload and check conditioned rate, recovery and permanent set. A fitted error of ±0.04 is used in [the calculation](balance.py). Verify local tilt, edge pressure, pitch change, abrasion and residual set. No reliance on a nominal percentage of foam compression.

* **Inverter bed**. Four shoe bars continue above the original M5 seats. The front bridge reaches Y112. The round pocket is in shoe 1 and the slot is in shoe 4. Retain the shoe bearing footprint, M5 thread, mounting slots and dielectric skid faces. Prove the actual cross sections, inner radii, heat treatment, clamped joint, foot bending and electrical isolation.
* **Dock**. Two 21 × 12 heads transfer force into the plinth above Base1 and Base2. Two opposed posts at local (−21.90, 65.20) and (−19.00, 190.00) carry the other two pairs. Centre the small 5.50 × 7.00 pad on Dock3. Avoid the nearby switch, blade path, conductors and controls. Both plinth seats require distributed pressure.
* **Stations**. Load the sheet beside the folds, keeping force off connectors, guards, covers and switches. The frame witnesses on X1 and X125 span Y26.30…46.30 and Y163.30…183.30 over Z4.00…12.35. Front and rear guides bear on Y0.70 and Y203.30 over X2.15…6.15 and X119.85…123.85, Z13.10…22.10. Each internal side strip occupies 1.80 in the 2.00 seam, with 0.10 each side. Verify seam clearance with actual finish and conditioned material. Keep the electrical bridges unloaded.

The [clearance check](registration.py) also loads the three populated board STEP files. Each Power board spans packed Z5.630…72.000 and each Control spans Z53.115…58.962. The dock board spans Z13.000…86.000. All seven transformed boundaries lie inside their payload gauges and clear the bearing solids and vertical edge guides.

## Blind seats

Each independent load section receives one round locator and one obround. The long axis follows the line joining the pair. Angles in [Lands.csv](Lands.csv) are counterclockwise looking down from +Z. Seat width Ø4.20 +0.05/−0, full slot length 5.60 ±0.05, finished depth 3.50 ±0.05 and maximum edge break 0.15. Use a flat bottom. Check at least 1.15 sidewall and 1.60 solid bottom on the finished frame. Verify the paired pitch, floor thickness and profiles after finishing.

The case pins are resilient dielectric buttons. Full diameter 3.80 ±0.04, taper to Ø3.10 over the last 0.20, projection 2.20 ±0.05 below the pressure face. Nominal radial float 0.20 with another ±0.70 along each slot. After seating the round button, hold paired error within 0.12 across and 0.65 along the slot. Allow ±0.12 additional fitted bias in depth and ±0.60 axial movement. This leaves at least 0.48 bottom clearance and 1.08 full engagement past the edge break. Inspect ≥0.25 bottom clearance and ≥1.00 engagement under conditioned motion. The insulating shoulder carries compression. Never bottom a pin. Check extrusion, pull-through and bond strength. No electrical barrier rating is implied.

## Reactions and local bending

The 2g trial in [balance.py](balance.py) estimates horizontal round and slot reactions of 52.70 and 24.10 N for the bed and 53.55 and 31.15 N for the dock. At a separate 65 N lateral comparison on one pin, Ø3.76 with 1.08 engagement gives 16.0 MPa bearing and 5.85 MPa mean shear. At the bed shoe, 74.70 height gives 4.856 N m at the root. With a rectangular 7.8 seat the middle-third rule needs 3.74 kN ideal initial clamp before accounting for slot loss. Establish actual bolt grade, preload, anti-rotation, friction, edge lift, torque and combined loads before crediting the attachment.

[The arm calculation](bearings.py) uses 193 GPa and a leg plus a horizontal cantilever. The end movement under a vertical load F is F (e³/(3 Iarm) + e² h/Ileg)/E. OEM1 has offset 38.70 and height to the arm of 49.70. A 50 N comparison gives 1.935 N m, 40.95 MPa and 0.0847 mm. These values omit root stress concentration and joint compliance.

The column `Proof_N` in [Lands.csv](Lands.csv) records **individual axial sensitivities only**. These values are neither simultaneous loads nor owner requirements. At 2g the nominal plinth model peaks at Base1 30.370 N and Base2 28.999 N. The [load-side calculation](../Load/Sole.csv) gives 128.87 MPa for Base2 on a 0.80 sheet with an 18.5 one-way overhang. A 35 N comparison gives 155.54 MPa. The optional 100 N comparison predicts 444.4 MPa, above the assumed 205 MPa yield. Do not apply that load.

At 0.78 sheet and 1.0 grid the more flexible web boundary gives 0.04685 mean and 0.12980 edge deflection at Base2 under the 2g comparison. Adding each calculated mean compliance in series with the fitted pad gives the following separate sensitivity. Both preloads are refitted to 18 N.

| Seat | Trial rate, N/mm | Free build above installed, mm | Range at 2g, N |
|---|---:|---:|---:|
| Base1 | 41.873 | 0.5522 | 5.617–30.383 |
| Base2 | 39.628 | 0.5462 | 7.428–28.572 |

All 1,568 sampled cases still seat. This calculation omits pressure redistribution, coupling and seam compliance. Establish actual service forces and elastic travel, check full-area pressure, and measure local flexure in the assembled carrier before setting loads or accepting the fit. The structural trial and remaining uncertainties are in [Travel.md](Travel.md).

From the repository root use `physical/Case/run.sh supportfit` to check the actual STEP lands and clear pockets, `registration` for metal witnesses and vertical corridors, `balance` for the nominal spring cases and `softbase` for the local series sensitivity. These checks do not establish a lift or shock rating.
