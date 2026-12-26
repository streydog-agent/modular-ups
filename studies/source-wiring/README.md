# W01 · Source harness installation study · #56

**HOLD.** All 35 added solids fit the nominal model. A trial 0.45 mm stack already exceeds the measured clearance at the L501 return to Control by **0.26018 mm**. The station also lacks room for the electronics meant to receive some of these leads. Do not dimension a production case from this overlay. Preserve the 86 mm pitch only as a study datum.

[FreeCAD overlay](Overlay.FCStd) · [STEP overlay](Overlay.step) · [Terminal audit](Interfaces.csv) · [Form geometry](Vertices.csv) · [Lengths](Lengths.csv) · [Cut proposals](../../manufacturing/harnesses/Cuts.csv) · [Drawing book](../../manufacturing/harnesses/Harness.pdf)

## Registration and ownership

In [K01](../../compact-kit/) select Source1, deployed. It already includes this overlay. For an independent view, superpose Overlay.FCStd on the station **without** W01. The overlay deliberately retains every existing M01 harness piece, both SH-LF-02 frames and their 4 mm departures, L501, K501, C502 with leads and vent keepout, the R1 additions and the protected residual allocations. No third source PCB. No double counting of shunts, jackets or board copper.

Inputs are the [M01 station](../../housings/source/) at 2498b6b, [#44](../shunt-interfaces/) at 3be64d0, [Power and Control R1](../../consolidation/source-integration/) at 95ed41c, [#55](../source-floorplan/) at e01dcc4 and [I1](../../consolidation/interfaces/) at bdae896. All remain inhibited studies. K01 supplies current lands, R501 geometry, the −7 mm Y correction at S21 and both poses. See [input digests](../../manufacturing/harnesses/Inputs.csv).

Coordinates are mm. +Y rear, +X across source stations, +Z up. Power maps (u,v,t) to (77−u,107+v,90.5+t). Control maps to (8+u,25+v,14−t). Rear t = −1.6. For source index i = 0…2 add (86i,0,0), plus (24,6,6) packed. Prefix overlay keys with W01_ in K01. Route IDs M01…08 here are insulated metal sections, distinct from the same numbered electronic partitions. W01/J labels are proposed joints, distinct from PCB J references. A star in the endpoint column marks an **unbuilt termination or reservation boundary**. Positions are tangent intersections unless identified as faces.

## Four-terminal departures and pickups

[Interfaces.csv](Interfaces.csv) joins the eight [external port IDs](../../consolidation/limits/Wiring/Endpoints.csv) to the actual frame departures in the deployed station and the seven Control pickups. It verifies each axis at both faces of the original 4 mm departures, net, numbering and contact. On the pickups it checks pad face, center, joint inset and contact to the installed R1 copper model. X8501–04 are on R8400 at (47,30,49) and X8505–08 on R502 at (73.5,142,48). Each uses a proposed WSK25122L000DEA. Retain the [frame drawing](../shunt-interfaces/SH-LF-02.svg), dielectric barriers, split leads and shell support requirements.

| Port | Finger | Path and remaining work |
|---|---|---|
| X8501 | .1 I2 | K8101.2 through K90008.1–2 to M01, RAW_IN only. Contact hardware missing. |
| X8502 | .2 E2 | W01 to TP8401, POST_KP. |
| X8503 | .3 I1 | M02, BAT_RAW downstream star only. I1 T10 uses Q401.2 drain. Reject #44 Q401.1 gate. T11 feeds F1401.1. Include R305.1, U402.1, U403.1 and TP401.1. Reconcile old TP3301.3 and regulator loads before any build. No tie to AUX_SW on U8103.1. |
| X8504 | .4 E1 | W02 to TP8402, POST_KN. |
| X8505 | .1 I2 | Power J553 → L553 → M03, OUT_AN. The 3.2 × 0.3 to 5 × 0.6 transition still needs a supported joint. |
| X8506 | .2 E2 | W03 to TP1203, OUT_KP on front copper. |
| X8507 | .3 I1 | M04 ends at (50,120,65). I1 T12/13 route OUT_K through Q90007/8 before K501.1. Include protected D90008.1 and U90139.6 branches. No direct bypass to K501. |
| X8508 | .4 E1 | W04 to TP1202, OUT_KN on front copper. |

TP8403, TP8404 and TP8405 receive A01, A02 and A03. Their parallel tails stop at Y40 Z20.9 into an unallocated U90108.3/.4/.5 interface. Its .7/.8 POST_K inputs need protected high-impedance distribution. Do not stack leads at TP8401/2. The seven 0.60 × 1.20 terminal bases have nominal 0.20 edge inset on R1 1 × 2 lands, including the revised TP1202/3. They require pad pull, peel and solder validation and insulated strain transfer. Each of W01…04 is a continuous OD 1 mm SH-LF-02 pigtail proposal, R6 minimum. Match by protected routing and characterize loop pickup. These are untwisted sweeps with length differences 4.1975 and 6.6211 mm. Twisting and added slack need a new envelope. Requote the complete pigtail on the frame.

R501 stays on Control with **different numbering**. I2/E2/I1/E1 correspond to .1/.2/.4/.3. E2 feeds CSB1 via J566/J580. E1 feeds CSA1 via J567/J579. The 1 W WSK25125L000DEA fails the required ≥2 W rating. Keep this a blocking design change even if the existing footprint fits.

## Metalwork and service

[Lengths.csv](Lengths.csv) records neutral axes for each extension beyond the [four Y100 exit pieces](../../consolidation/mechanical/Links.csv) and the other new paths. L551/552/553/554 continue at Z95.5, X25.5/20.5/65.5/60.5 into M05/06/03/07. Join tangentially or develop one supported blank for each pair. The study grants **zero** extra volume for a splice. The straight portions represent annealed tinned copper with film envelope, 5 × 0.6 inside 5.4 × 1 for M01/M02/M04 and 3.2 × 0.3 inside 3.6 × 0.6 for the others. Radii refer to centerlines. Where the strip sweeps in its wide plane, profile a flat blank or qualify a laminate and transition. Do not force an edgewise fold. Require grain, minimum web, plating, flat pattern, joint, dielectric, fatigue and forming samples. These links replace the proposed R15 force wire only after process validation.

* M05 and M08/F562A end at the L501 envelope. Resolve winding tabs and sense polarity. M06 runs J552–J563. M07 stops at the K90011 boundary ahead of J104.2. M560 and M561 stop at the M04 electronics allocation, pending JP401.2 and K90008.4. Keep JP401 open. F560…563 are foot allowances only. Carrier, welded joints, protective caps and creep paths remain open.
* At 100 °C the resistance screen is 0.01724 × axis mm × 1.3144 / section mm² in mΩ. It excludes contacts, the Y100 exits, constriction and high-frequency effects. M06 alone gives 5.213 mΩ or 0.751 W at a trial 12 A. M05 and M03 add 2.985 and 3.611 mΩ on their respective paths. Validate temperature, commutation inductance, ripple and fault forces before retaining this routing.
* G01 and G06 are molded pair webs and a comb. G02–04 propose bonding to S04. G05 restrains M03 at S03. Neither bond strength nor removal has been demonstrated. No lowering the base with leads captured. Rework requires access to release or replace those restraints. Qualify #44 shell bands at ±10 mm, 4–8 N each toward −X, 20 N tug and ≤0.5 N tab force as proposed test conditions. Additional weld supports, band travel and tool envelopes remain to design.
* [Access.csv](Access.csv) repeats 69 Ø0.9 mm straight probe paths against W01. M06 blocks J7403/4. Inspect them before M06. Inspect both +X frame views loose before seating. R8400 is obstructed by the M04/M08 reservation and R502 by S03, M03 and G05. The Ø0.48 × 8 pickup probes require inspection of J8401 before A01 and all seven pickups before dock and floor closure. Preclosure trials screen W01 only. No seated access credit. [Service.csv](Service.csv) screens eight existing driver gauges and S05 lift at seven offsets through 40 mm against the new pieces. No collision at these samples. Continuous sweep, removal of wired boards and actual welding or rework tools remain open.

## Geometric checks and required change

[Features.csv](Features.csv) logs 26,880 distinct item pairs. Conservative edge boxes expanded by the half-diagonal of each sweep eliminate pairs beyond 0.65 mm. OpenCASCADE evaluates 210 close candidates including individual land solids. [Clearances.csv](Clearances.csv) lists touches and gaps through that distance. [Clashes.csv](Clashes.csv) is empty at nominal, above 0.00001 mm³. Deliberate joints touch. A 0.05 gap to laminate at feet and towers is occupied by modeled land copper. [Adverse.csv](Adverse.csv) detects 7.503 mm³ into L703 with M561 raised by 2.65 mm and 5.967 mm³ into U707 with M06 raised by 1.70 mm.

| Limiting pair | Nominal mm | Remaining at 0.45 mm |
|---|---:|---:|
| M08 / Control | 0.18982 | −0.26018 |
| M05 and M06 / S23 at C502 | 0.350 | −0.100 |
| M06 / U611 | 0.350 | −0.100 |
| M05 / R526 | 0.370 | −0.080 |
| M03 / M06–07 logic allocation | 0.400 | −0.050 |
| G06 / trunk | 0.450 | 0 |
| W02 / F501 allowance and W01 | 0.500 | 0.050 |
| M05 / C502 vent path | 0.600 | 0.150 |

The trial combines 0.15 mm forming, 0.15 mounting and 0.15 movement in the closing direction. The 0.50 mm stress column is separate. These are challenges, not measured capabilities. #24 and #55 need at least **0.31018 mm** extra normal gap at M08 for even 0.05 mm residual under the 0.45 trial. Rework the J562 turn and shoe together, considering M06 below. Recover at least 0.15 mm around S23 and U611. A uniform case-height increase alone cannot recover these internal separations. Do not claim a net envelope change until the [external volume deficit](../source-floorplan/README.md) and support design have been reconciled.

[Retained.csv](Retained.csv) checks 78 cable pairs, two critical wall gaps and 26 joint insets for the unchanged 13 leads with seven M01 restraints. The limiting J579/580 gap of 0.20 leaves 0.05 after allowing 0.025 radial growth and 0.05 wander per lead. A 0.50 wall gap leaves 0.05 after 0.025 radial, 0.15 wire, 0.15 fixture and 0.125 motion. Joint inset 0.20 allows 0.15 registration with 0.05 left. These are maximum allocations. The 0.50 stress case fails both joint and cable budgets. Require process capability and installed measurements. No credit for slack, flash or motion beyond those allocations.

## Repeat offline

Use a disposable checkout with FreeCAD, Part and K01 source files. First run the overlay generation and fit audit. Rebuild K01 if the geometry changed, then audit the deployed file. The import adapter in loom.py does not read K01.

```sh
QT_QPA_PLATFORM=offscreen PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part /usr/bin/python3 -B studies/source-wiring/inspect_loom.py
python3 -B studies/source-wiring/interface.py
```

[Reopen.csv](Reopen.csv) independently reopens the native and STEP overlays, requiring exactly one valid solid per ID, <0.002 mm³ volume error and <0.0001 mm centroid displacement. [Harness validation](../../manufacturing/harnesses/) checks both poses. Keep JP602, R535, R546, R8405 and R8408 electrically open. No ordering, fabrication, programming or power.
