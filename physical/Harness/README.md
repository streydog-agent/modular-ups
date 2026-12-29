# Station wiring · mechanical fit record

**Engineering study · HOLD.** Scope starts at the fixed JBAT2, J102 and J103 contacts. One copy per station. Preserve the circuit at `7abdb79`. No sourcing, fabrication, programming or live work is authorized. This first routing checkpoint carries the two fuse gland rejects and a reproducible fixture request. Its partial path table is for mechanical review only.

## Station interface

[The change table](StationChanges.csv) identifies all 14 trial solids in the [Station exchange](../Station/Exchange/StationParts.csv) at `77bcf27`. [Trial](Trial.csv) records STEP SHA256, exact body keys, volumes and outer limits. No electronics, contact positions or housing files change here. The coordinates use the Station frame, in mm.

The FH501.1 and FH1101.2 straight tail solution at the existing gland axis Z67 intersects each deep tab by 5.728 mm³. A centre at Z65.55 permits an underside lap with a nominal 0.110 mm solder gap, but cuts both the old sleeve and rear wall. Moving the lower Ø3.90 hole and sleeve down 1.45 mm clears the jacket by 0.705 mm to the pod wall. The stationary tab and socket stay put. [Adverse](Adverse.csv) includes both rejected paths. Verify bought tag position, eye, terminal orientation, insulation recession, fillet, resulting radial wall and pull before accepting this change.

Trial liners assume installed contact at published or proposed maximum jacket OD. The OD of a real crimp lot, elastic recovery, heat ageing, diameter of free tooling and load transfer all need verification. A zero radial gap in CAD says nothing about retention. Keep pressure off board pads.

## Inputs and replay

- [Wire](Wire.csv) retains supplier identifiers, URLs and SHA256 of retrieved Alpha EcoWire pages. Radius is at least 5 diameters to the inside for these stationary insulated runs. Trial integral moulded tails use 6 diameters to the inside. Contact and termination allowances require process approval. For Micro-Fit contacts the trial selects 6712 lots measuring 1.10 through 1.143 mm for the 63901-8800 applicator. PP 261G3-LPBK on 6719 needs Anderson confirmation of the tool and strip. S9400 uses larger 22 AWG leads at its four screws for metal area.
- [terminals.py](terminals.py) reconciles the two PCB pad tables and all C3 side pairs, board links and station pins against the installed anchors. The isolated bare loom has 105 groups covering 225 terminal names, including two parked fan wires. X1011 and X1012 each lie on continuous copper inside a grip.
- [Paths](Paths.csv) currently covers 51 free-jacket envelopes. [Routes](Routes.json) gives virtual bend vertices and centreline radii for the variable routes. The two end vertices are scalar distances along outward tangents. Interior vertices use XYZ. See [stations.py](stations.py) for comb, boot and trunk forms. Debits count copper beyond each free jacket end. Tee joints, remaining branches, individual cuts, restraints, connector operations, tolerance, motion, native solids and the independent interference audit remain in work.
- [tubes.py](tubes.py) constructs each solid from exact cylinders and trimmed tori. Check end tangency, minimum bend radius, straight lead-in, single-solid volume and OCCT deep validity. TEE_F on OCCT 7.8.1 fails its first Boolean self-intersection test with the default cylinder seam. A 65° rotation of the artificial cylinder seams preserves every centreline and OD while passing the same deep check. Reseams counts failed attempts.

Run from this directory with the Station FreeCAD 1.0 and Debian NumPy environment. These commands regenerate the three review tables locally.

```sh
export PYTHONPATH="$PWD:$PWD/../Station:/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
/usr/bin/python3 -B terminals.py
/usr/bin/python3 -B fixtures.py
/usr/bin/python3 -B review.py
```
