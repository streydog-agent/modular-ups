# B7 · Three stations, a passive key and a protected inverter

[Issue 109](https://github.com/streydog-agent/modular-ups/issues/109) · [Packed and deployed FreeCAD study](Trial.FCStd) · [Mating and power map](Joints.md) · [Cooling](Cooling.md) · [Next design decisions](#what-has-to-change)

**Reject this packaging.** The [owner's limit](../../../docs/requirements.md) is strictly below 20 L, batteries excluded. Even the smallest tested thin-case upper trial occupies **30.82 L**. The full first trial reaches **36.18 L**. Keeping all the rigid modules, fuse access and six leads and just changing the stacking order cannot recover that difference. Size, heat, polarity, continuity and fault protection remain open. No production design, electrical rating or physical action is authorized. Retain [engineering HOLD](../../../docs/Signoff.csv).

![Two occupied decks, including the protected outlet and six lead sets by tier](Packed.svg)

## What is actually in the case

This is a clearance model for the proposed population. Open [Trial.FCStd](Trial.FCStd), hide or show the groups by pose, then select a member to see its `Items` list. Packed contents are initially visible, case and second pose hidden. Both use the same origin for comparison. The sheets above and below show separate layers. [Gauges](Gauges.csv) records every occupied or reserved rectangular volume, with minimum XYZ and extents in mm. Shells and boards are solid clearance allowances. Empty air ducts are reserved exactly once. A touch between gauge boundaries carries no assembly or tolerance credit.

* Lower deck Z8…138. Three mated, isolated-for-storage stations each **112 × 194 × 130**. A 12 mm travel guard on the first A face, 26 mm passive cap on the last B. The separate 90 × 370 × 130 DC unit lies across the back behind a second 12 mm guard. No starter head. All three stations keep the same two-board population, including leader hardware.
* Upper deck Z142…244. The intact NTS-450-148GFCI sits in a 264 × 148 × 76 cradle. Separate 26 mm over-cradle cord bay. The 104 × 148 × 100 protected outlet keeps the breaker, four relays, meter, permanent PE, lock and guards. Three 362 × 134 × 34 lead drawers hold **all six jaws** and all flexible lengths. No charger or external service instruments included. [Case](Case.csv) charges the greater extremum where hardware shares an edge.
* First shell 390 × 312 × 252. Each side has a 3 mm skin allocation for 1.5 mm 5052-H32 sheet, liner and joint allowance, and 5 mm crush strip or pad. [Material lead](../../../mechanical/materials/Sources.csv) A5. Include the 4 mm separator, restraint ribs and end clamp. Add both corner strips (2 each), hasp 10 or catches 8, rear hinge 6, feet 4 and strap plus anchors 10. Fasteners, seals and head recesses must fit inside these gauges. Strength, fold, shock, retention and actual sealing remain unproved.
* Outer allowance per axis in [geometry.py](geometry.py) is the sum of 40 K × 70 ppm/K differential conditioning trial, stack X/Y/Z of 2.10/1.90/1.80, 1.00 bulge, 1.50 hardware spread and 0.20 measurement. Stack X covers three station pitches at +0.30, cap and blank at +0.20 each and two edges at +0.40. Y covers two rows at +0.40, guard +0.30 and two edges +0.40 each. Z covers lower +0.40, separator +0.20, three tiers +0.20 each and two edges +0.30 each. These are proposed *additional* budgets on maximum body gauges. Apply every positive term together. Where a supplier has no guaranteed maximum or an edge is flush, larger dimensions or interference remain possible. Actual packed metrology, vibration and tolerance proof remain open.
* [Independent historical trial](../../../mechanical/reports/Case.csv) also fails, 19.834752 nominal to 20.068977 L upper. It did not contain this population.

![Actual occupied deployed gauges with horizontal appliance, separated bays and cable reach](Deployed.svg)

## Cables, clamps and service

The [harness paths](Harness.csv) keep one 500 mm flexible span per jaw plus 150 mm combined jaw and boot termination allowance per conductor. The [previous split jaw](../../../mechanical/kit/harness.py) uses Mueller BU-111-2/0, 98 × 53 grip profile and up to 114 including negative relief. Each revised 116 × 54 × 30 reserve includes keeper, moving brake, sense and pivot guards. A separate 54 × 15 × 17 positive cartridge and holder runs beside the jaw. Its entry jumper and contact cover must prevent any unprotected flying positive wire. Verify post shape, keeper travel, isolated jaws, conductors and actual fuse/holder before accepting the outline.

A 6.8 OD composite is a **supplier limit**, one 5.26 mm² force wire plus five sense leads per jaw. A 4.45 jacket with a ring of 1.0 OD senses already needs 6.45 OD, leaving only 0.175 radial jacket. At the old 1.35 exit limit this becomes 7.15 before covering and fails. The loose space between five wires cannot be treated as a guaranteed round cable. Get a real construction, temperatures, flex life, flammability, minimum bend and the complete insulated breakout. Keep separate strain relief at both terminations. Do not hang a clamp from its contacts. Require pull and twist tests, clamp restraint through a trip, no keeper release while energized, no current through sense returns.

* Primary storage uses one smoothly rising turn per conductor and an S bend (43 minimum radius). The deployed S curves turn in the true three-dimensional planes at radius 104. The positive and negative leads may cross in projection. [Checks](geometry.py) rotate the **same gland and jaw attachment points**, including the fuse location, into the second pose. Both scenes retain every module and fitting. Nominal service clearances exclude removed power harnesses.
* Six other free spans occupy the two levels above the appliance. Three 4.45 OD runs for DC+, DC− and PE plus one 6 OD control bundle have 480 mm each. One 9 OD protected mains flex and one 6 OD remote/isolated control bundle have 400 mm each. The rigid ends, crossing compartments and retention occupy separate allowances. The AC pair and PE must remain captive. Their guarded fold from stored ends to the port boxes, actual pin count, control crossings at the cradle, conductor sizes, abrasion partitions and service slack are **unresolved**. The deployed straight spans are maximum reach, with no slack credit. Keep the bays closer and recheck the surplus bows and every permanent bond before accepting a deployment.
* For every centerline the provisional bend floor is 6 × OD. Chords sampled at ≤0.16 mm include a conservative 0.10 mm per cable for discretization at the tested curvatures. Skip the first diameter only at its own terminal, check other wraps more than two diameters along-wire away, compare every cable and occupied gauge. The test rejects both a 40 mm bend and a coil compressed to 6.4 mm pitch. No dynamic or tolerance margin follows from the nominal paths.
* [Service](Service.csv) checks captive screw access, the 2.5 mm flap's swept box and two independent 24 mm diameter pull-tool envelopes extending 102 mm per station. Holder axes at X50/78, Z32, front entry −Y. With the hinge at Y1 Z16 the far corner sweeps 33.095 mm, the open panel reaches Z18.5 and the pull gauge starts at Z20. Keep the remaining seal out of these paths. See [Joints](Joints.md) for the actual holder and **required cold isolation**. A successful geometric pull cannot prove absence of voltage.

## What has to change

The rigid station, DC, AC, OEM, key and three drawer envelopes sum to **22.915 L** even without the case. The actual smaller rectangular reservations inside them total about **13.274 L**, plus 0.182 L of flexible cable. Neither sum predicts a production layout. The difference explains why a complete redesign is worth testing, while a new carton alone fails.

[Partitions](Partitions.csv) searches orthogonal, recursively divided boxes. At each split it tries every orientation, both alignments of the other axes, a 1 mm divider and removes dominated outer dimensions. It retains candidates up to 35 L interior, enough to include every smaller feasible combination under those assumptions. D includes the DC guard. A keeps the captive AC, OEM and cord bay together. SK is the cold source row, T one drawer. The numbers at each join are the mating spans plus an implicit divider. For each trial allow only 6 mm per outside wall including **all flush fittings** and reduce hardware spread to 0.60 mm. This deliberately optimistic limit requires new retention and latch hardware.

| Change | Effect | Upper result |
|---|---|---|
| Mated drawers, thinner case and reorientation | Best interior 235 × 297 × 374. A further 10.821 L must come out of the upper gauge | 30.821 L |
| Nest jaw pairs around 1½ helical turns, 208 × 164 × 39 | Net rigid saving 0.957 L. Radius bound 41.73 mm. New rear exits required. The footprints pack worse | 31.950 L |
| Separate every source and protect both ends | Each station needs two blanks. Cap retained | 33.178 L |
| Force 344 × 250 × 228 nominal | 19.608 L nominal already grows past 20. Contents also collide | 20.611 L before resolving collisions |

[Reduction](Reduction.csv) gives the real components that miss the last attempt. Inside 332 × 238 × 216, try lower 111, divider 1 and upper 104. The lower tier needs three 98 × 164 stations, the key, two 12 mm blinds and a 61 × 332 DC bay. Upper is OEM and AC in 120 depth, a 1 mm divider and trays in 117. At unchanged origins **50 source gauges per station and 42 DC gauges** overrun. The `cannot_rotate` column includes parts that cannot enter even after independent axis permutation.

1. **Station reduction needed 3.122 L.** Neither 104 × 186 laminate fits. A 98 × 164 outline loses at least 3,272 mm² per Control before edge, power and mount allowances. Rework the front pair of FECs, breaker and release, then relocate the complete trunk mating row, fan and fin pack. A bare smaller switch cannot replace both loaded poles and a manual release on loss. Preserve the two PCBs and all cold vetoes.
2. **DC reduction needed 2.081 L.** Six 10 mF cans already need 77 × 116 plus vent, too wide for 61. A single file extends to 233 and conflicts with the stationary face and disconnects. The shorter Nichicon LLS1K682MELC 35 × 40 alternative saves 10 mm of can length, but six only give 26.112 mF low. Ten would require four more fused drains and change fault and startup limits. Try a split carrier along the existing dock walls only after checking new loop area, cooling, service isolation and fault duty. A shelf across a vent is unavailable.
3. **Cradle and AC reduction needed 1.193 L.** The actual 210 × 130 × 55 NTS body alone fails 120 depth, even with all locks removed. [B4](../startup/Outlet.md) also rejects the rating for 450 W at the protected outlet. The larger 295 × 184 × 70 TS-700 alternative adds **2.30 L bare**. Reopen the complete appliance, protection and orientation in B8/C4 before choosing the next outline. No credit for stripping the OEM shell, dropping the second AC cut or operating in storage.
4. **Drawer and cap reduction needed 1.168 L.** Retain all three electrical harnesses and the passive TX fold. Consider using wall pockets for cable turns only after verifying permanent strain relief and separate covers. Release the key mechanism volume only against a smaller demonstrated interlock.

## Reproduce and classify

From the repository root, Python with NumPy, SciPy and a C compiler, then the Linux FreeCAD 1.0 environment used by the repository.

~~~sh
python3 -B verification/distributed/fit/check.py --check
sh verification/distributed/fit/freecad.sh --check
python3 -B mechanical/fixtures/station/project.py
~~~

Use `--write` instead of `--check` only to regenerate the corresponding evidence deliberately. [model.py](model.py) generates the dimensions, [draw.py](draw.py) the views and [cad.py](cad.py) the native model. The latter reopens the saved solids independently, checks every box, names and volumes and both cable ends, validity and cable volumes to 0.3%. Curved FreeCAD lofts are visualization solids. Cable clearances use the analytical paths. The CAD does not resolve individual PCB placements, terminal crimps, port folds, clamps in motion or production tolerances.

**Separate historical replay.** The inherited S4/R1 station and materials checks now consume [digest-pinned projections](../../../mechanical/fixtures/station/README.md) of their original electrical input. [PlacementDelta](PlacementDelta.csv) independently compares the current 181 references against the 169 assignments. Of the 156 matches, 20 changed role, quantity or candidate. Another 25 are new and 13 retired. The checker deliberately rejects a corrupted fixture. No current device is assigned a legacy position. C3/C6 must replace the historical comparison for live fit only once a new authoritative assignment and physical inventory exist.

[Board budget](Cooling.md) · [Pin and proof map](Joints.md) · [Offline checker](check.py). Current inputs come from A1–A3, B2–B6 on `design/distributed-450`. Applicable gates remain [open](../../../docs/Signoff.csv). Pricing follows C6.
