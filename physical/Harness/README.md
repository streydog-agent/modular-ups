# Station wiring · mechanical fit record

**Engineering study · HOLD.** Scope starts at the fixed JBAT2, J102 and J103 contacts. One copy per station. Preserve the circuit at `7abdb79`. No sourcing, fabrication, programming or live work is authorized. The [assembly handoff](Handoff.md) covers the installed station loom, provisional joint geometry and stationary fixture changes. The nominal cut list is for mechanical review only.

| Assembly | Electrical boundary | Fit evidence |
| --- | --- | --- |
| [Station loom STEP](Exchange/Harness.step.gz) • [635 items](Exchange/Parts.csv) | [129 cuts](Cuts.csv) • [105 isolated groups](Continuity.csv) | [Attachment faces](Transfer.csv) • [Clearance pairs](Static.csv) |

## Station interface

[The change table](StationChanges.csv) identifies all 14 historical overlays against `77bcf27`. The [Station exchange](../Station/Exchange/StationParts.csv) incorporates them and both RT1401 shoulders. [Trial](Trial.csv) records STEP SHA256, exact body keys, volumes and outer limits. No electronics, contact positions or housing files change here. The coordinates use the Station frame, in mm.

The FH501.1 and FH1101.2 straight tail solution at the existing gland axis Z67 intersects each deep tab by 5.728 mm³. A centre at Z65.55 permits an underside lap with a nominal 0.110 mm solder gap, but cuts both the old sleeve and rear wall. Moving the lower Ø3.90 hole and sleeve down 1.45 mm clears the jacket by 0.705 mm to the pod wall. The stationary tab and socket stay put. [Adverse](Adverse.csv) includes both rejected paths. Verify bought tag position, eye, terminal orientation, insulation recession, fillet, resulting radial wall and pull before accepting this change.

Trial liners assume installed contact at published or proposed maximum jacket OD. The OD of a real crimp lot, elastic recovery, heat ageing, diameter of free tooling and load transfer all need verification. A zero radial gap in CAD says nothing about retention. Keep pressure off board pads.

## Material and trace

[The nominal cut register](Cuts.csv) has 129 pieces per station. From end A to B, add both strips, both jacket recesses and the routed length. [Windows](Windows.csv) gives mid-strip intervals from cut end A, including any strip and recess. Keep the through strands whole. The extra material over the direct chord serves the routed bends. It is not all available as service slack.

[Stock](Stock.csv) counts Alpha bulk stock for three identical stations plus one set of four [cap wires](../Station/KeyHarness.csv) totaling 153.163 mm. It excludes attached supplier leads and setup consumption. Per station, 7,962.541 mm of Alpha and 1,508.515 mm retained from integral tails are modelled. Twenty-two attached leads cover the nine bimetal switches and four fan wires. The yellow tach and brown PWM ends are isolated separately. [Allowances](Allowances.csv) reconciles every Station entry from [C3](../../electronics/Interconnect/Wires.csv), separating case, cartridge, cap and resistor-pair ownership. [Continuity](Continuity.csv) uses the isolated harness graph, including each contact, branch and mid-strip. It keeps independent PGND terminals separate until the boards are attached.

**Detachable leads belong to [Case](../Case/Clamps.md).** The positive cable has two entries on FUSED_P. A sealed step-down splice connects the 14 AWG holder tail to 10 AWG stock. The 650 mm C3 allowances are superseded by [fitted cuts](../Case/Cuts.csv). Both [holder tails](../Case/TailCuts.csv) come from a single supplied loop per set. Neither the bulk lead cable nor the holder tails enter this station stock tally.

[Pocket and return forms](preparations.py) include five 38° ramps toward −X to clear the first resistor bank on Control. These present a 1.65 mm toe on a 2.00 mm pad. Both battery feeds have R24 on leaving the boot and R23 below the grip, with a 2.170 mm flat on each transverse foot. BATN passes over the unused western portion of the positive copper. A 0.40 dielectric barrier on a 0.10 bed and a twin saddle now occupy those positions. Lower fuse exits, pad forms, tooling, tolerances, heat, strain relief, attachment strength, motion and assembly remain open.

## Inputs and replay

- [Wire](Wire.csv) retains supplier identifiers, URLs and SHA256 of retrieved Alpha EcoWire pages. Radius is at least 5 diameters to the inside for these stationary insulated runs. Trial integral moulded tails use 6 diameters to the inside. Contact and termination allowances require process approval. For Micro-Fit contacts the trial selects 6712 lots measuring 1.10 through 1.143 mm for the 63901-8800 applicator. PP 261G3-LPBK on 6719 needs Anderson confirmation of the tool and strip. S9400 uses larger 22 AWG leads at its four screws for metal area.
- [terminals.py](terminals.py) reconciles the two PCB pad tables and all C3 side pairs, board links and station pins against the installed anchors. The isolated bare loom has 105 groups covering 225 terminal names, including two parked fan wires. X1011 and X1012 each lie on continuous copper inside a grip.
- [Paths](Paths.csv) covers 121 free-jacket envelopes. [Routes](Routes.json) gives virtual bend vertices and centreline radii for the variable routes. The two end vertices are scalar distances along outward tangents. Interior vertices use XYZ. See [stations.py](stations.py) for comb, boot and trunk forms. Debits count copper beyond each free jacket end. S7A and S7B lie on one conductor with a 12 mm central section. Each of nine thermostat links in [Splices](Splices.csv) uses a centre-referenced lap with two bare offsets and 4.00 mm overlap. The catalogue or buyer must confirm supplier length, strip, actual strand size and exit geometry.
- [tubes.py](tubes.py) constructs each solid from exact cylinders and trimmed tori. Check end tangency, minimum bend radius, straight lead-in, single-solid volume and OCCT deep validity. TEE_F on OCCT 7.8.1 fails its first Boolean self-intersection test with the default cylinder seam. A 65° rotation of the artificial cylinder seams preserves every centreline and OD while passing the same deep check. Reseams counts failed attempts.

[Wireforms](wireforms.py) splits recesses, windows, insulated runs and exposed ends into 381 exact curves with radii. [Paircheck](paircheck.py) independently checks different pieces with inflated chord capsules. The closest cross-group bound is 0.1559 mm on the active fan pair. Its validity is limited to the assumed Ø1.24 mm maximum jacket. This check includes same-net pieces. It excludes self-overlap and surrounding hardware. It does not certify final insulation or assembly.

Run from this directory with the Station FreeCAD 1.0 and Debian NumPy environment. These commands regenerate the review tables locally.

```sh
export PYTHONPATH="$PWD:$PWD/../Station:/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part"
/usr/bin/python3 -B terminals.py
/usr/bin/python3 -B fixtures.py
/usr/bin/python3 -B review.py
/usr/bin/python3 -B ledger.py
/usr/bin/python3 -B paircheck.py
/usr/bin/python3 -B kitstep.py
/usr/bin/python3 -B interfacefit.py
/usr/bin/python3 -B contacts.py
```
