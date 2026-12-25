# L3.1 · Two docking systems

The 86 mm repeated interface carries the paired trunk. The controller's other face accepts one inverter with its own feet. J405 reserves an isolated monitor feed independent of J401. Only the upgrade adds J406 for the switched bank. The geometry and numerical checks below support a new design review. All parts, protection functions and physical tests remain on hold.

## Source capture and rework · A05

- A new two-stage pilot enters the socket at 3.25 mm remaining travel. Its straight land enters at 1.75 mm, before the insulating nose at 1.50 mm. The socket has 0.30 mm radial play. The parked bar has 1.80 mm lateral clearance to the receiver. The receiver is now only 2.70 mm wide, so prove clamp strength, final travel, positive opening, retention, wear and seat feedback separately.
- [Capture](Capture.csv) samples ten openings for each of eight initial offsets on the J106/J105A face pair, including ±1.10 mm in Y and Z simultaneously. Offset per affected axis falls linearly from 1.10 to 0.12 mm between 3.25 and 1.75 mm remaining stroke. All 80 sampled poses clear. Guided motion is prescribed. Sliding force, float, angular errors and insertion under load are unverified.
- Four forced-offset checks repeat the original ±1.10 mm Y challenge. At 3.40 mm opening the drawbars clear. At 1.49 mm the shrouds clear but a rigidly displaced pilot overlaps the sleeve by 5.43 mm³ total across the two guides. **Stop on misalignment.** Real guidance must recenter or reject before the plug enters. The [full nominal study](../review/dock_approach.csv) separately checks five pairings using complete assembly geometry.
- [Service](Service.csv) places the 90 × 64 mm R4 rear section through a 92 × 66 mm R5 opening after external face, cassette and seal removal. The wall alone gives 1.00 mm nominal clearance. Simultaneous ±0.30 mm displacement on both axes leaves 0.576 mm. A further assumed 0.2 mm radial loss on each part leaves 0.176 mm. Check real terminations and strain relief, accessible fasteners, a separate positive gasket termination and ingress after rework. The 30 mm straight-through bay still has just 9 mm each side of the tee.

## Manufacturing and service · A05, A10, A14

[Logical docks](Logical_docks.csv) expands the H02–04 connector schedule to 128 logical positions for a three-source chain. J105A uses L31-A-14 and J107 uses L31-T-06 despite the common housing. J107 omits P1–4, S3–6 and S11–12. The matrix accounts for 12 power pins, 16 power sockets, 36 signal pins, 40 signal sockets and 24 omissions. The source checks that matching functions agree and rechecks the L3.1 schedule when present. Obtain controlled front/rear views, contact and tool data, wire and die approval, lot traceability and physical continuity evidence before releasing any cavity.

The M02P, M02N and M03 allocations are 32 × 1.2 × 62 mm boards starting at local X9, Y20/27.5/35 and Z18.6. Each allows 1.5 mm on its low-Y face and 3.8 mm on the M02 high-Y faces or 3.5 mm for M03. This leaves 1.0 mm between adjacent component volumes. Isolation, creepage, stack, mounting, headers, package clearances and thermal behavior remain unverified.

[Wear replay](Wear_replay.csv) demonstrates conservative serialized tracking. Count every mating, including each transit cover until measured evidence allows exemption. Enter both affected faces separately. A trip with one contacting cover and one operational engagement reaches inspection at 40 trips and retirement at 50 from new. Factory and repair cycles also count. Damage, missing initial history or unknown history permanently retire that serial in this model. Inspection evidence never resets the counter. TRACK only records cycle status. Battery leads require a separate flex and attachment qualification and remain unapproved.

To replay another ledger, supply its first four columns only, exactly as in the example and in event order. Run the following from the mechanical directory with FreeCAD Python. The first command regenerates review tables and the second prints the replay without changing those tables.

```bash
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B source/joint_check.py
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B source/joint_check.py ledger.csv
```

## Inverter installation and cooling · A06, A11

[Fasteners](Fasteners.csv) checks 12 positions across the two OEM body studies before attaching the upgrade bank. A low 11 × 7 × 4 mm rectangular nut enters each slot from the nearest side below the fins. An M4-size retention study provides a 12 mm underside tool path. The modeled sweeps clear. Final threaded engagement, retention, torque, flange loads and service access with the pod removed need physical proof.

[DC entry](DC_entry.csv) gives upward terminal keepouts of Ø8 mm and Ø10 mm. The compact guard still leaves only 2 mm between its projecting key and support. The upward bosses avoid assuming a cable can turn in that gap. Verify supplier terminal locations, actual lugs, the entire insulated cable path, bend radii, shutter travel, polarity, ID and separate startup power. The shutter drawings reserve exterior space only.

[Air](Air.csv) checks unobstructed vertical outlet prisms above both fan discs. The added side cheeks give 873 and 2,144 mm² gross areas. At assumed 91% conversion and 15 K air rise, 1.2 kJ/m³K gives 2.47 and 8.24 L/s. Even the larger throat is only about 1% above fan disc area. Pressure loss at the turn, blocked flow, intake restriction and installed fan curves are unresolved. Require thermal soak at least three hours and equilibrium at every monitored point before any rating. The 80% rows are separate stress cases.

## Temperature monitoring · A12

The model identifies RT1101–4 at both main poles of the upstream and downstream termination boundaries of every source and RT1201–2 at J106. [Single-pole stress](Pole_stress.csv) reports incremental heat and voltage from assumed extra resistance and the path required to restrict additional rise to 15 K. These are sensitivities. At 57.92 A a worn pole adding 0.40 mΩ produces another 1.34 W even with the local battery removed.

Require a verified thermal bond to the actual crimp. Bound hot-spot gradient, latency, uncertainty, residual heating and margin against material limits throughout wear life. Monitor both poles and interrupt aggregate through-current independently of the local converter. Include auxiliary contacts, sensor faults and the first active seam. No threshold, current rating or functional trip follows from these CAD locations.
