# Installed loom · Station handoff

**Engineering checkpoint · HOLD.** This nominal exchange is for the Station and integration reviews. It preserves the connection set at `7abdb79`. It is unsuitable for build release. No supplier order, wire fabrication or energization is authorized.

## Occupied assembly

Install [Harness.step.gz](Exchange/Harness.step.gz) once in the Station coordinate system at each X origin 0, 126 and 252 mm in the assembled row. There is no second rotation. The [index](Exchange/Parts.csv) follows STEP child order. It gives functional group, cut ID or part, process, colour, local bounds and volume. Check [size and SHA256](Exchange/Envelopes.csv) before use. The assembly represents 635 individual solids.

| Contents | Solids | Scope |
| --- | ---: | --- |
| Jacket and installed conductor | 138 | Includes concealed insulated lengths. Diameter includes the wire. |
| Exposed metal | 243 | Strips and windows on 129 cuts. Separate lead wires end at the sensor. |
| Integral NTC arms | 2 | From the RT1401 shoulder, one retained pair per station. |
| Solder | 199 | Wetting targets including 118 PCB laps. Purchased crimp deformation stays with Station. |
| Tinned copper | 4 | Two opposed tee saddles, the WET strip and the fused test link. |
| Polyolefin sleeves | 9 | Maximum recovery envelope over each thermal lap. |
| Formed silicone | 20 | Boots, junctions, parked ends, local restraint and test covers. |
| Supports, beds and shield | 20 | Eight rigid parts, eleven thin bonds and one barrier. |

Station already carries fixed connectors, internal contact and crimp envelopes, comb, fan clamp, battery bushings, holders, switches and resistor boots. The Station cap already contains its four conductor paths. The station cut ledger carries their kit allowance once. Do not copy the cap into these three loom instances. Case carries the detachable leads outward from JBAT1 and J110. Load wiring starts beyond the inverter dock.

The 14 changes in [Trial](Trial.csv) and both RT1401 lead exits are integral to Station. The current comparison reads Station directly. Do not add proxies to either model. Both the cartridge body and holder stay fixed. At J104 the strip remains on the fused positive node with a separate negative mid-strip on W9603. Both are internal inspection points. Complete the dielectric covers before the system becomes available for service.

## Load paths to preserve

[Transfer](Transfer.csv) defines six required patches, including two distinct patches on UpperRear. The direction points into the host. The checker tests 0.01 mm of both materials over each stated footprint. A mating patch is a geometric constraint. Qualify peel, shear, creep, installation preload and overload independently on representative parts.

- The common rail across Y112.45…151 supports P1 and P2 separately and the five rear signal taps through compliant beds. Its legs straddle the TS9414 to TS9415 wire. Support the S7 tee independently below the same UpperRear. Keep thermal lead paths free of the carrier and any screw head.
- The WET hanger bonds to the lower face of StopPost1. It cannot share a moving contact or bridge the stop linkage. The seven tails land on individual areas of a single copper strip using the frozen common. The test cover ends just ahead of UpperFront. A prior cover extending to Y65.90 crossed the rail by 13.992 mm³. The present web ends at Y65.29, with the two insulated bosses continuing to Y70.10.
- The inlet guard uses two hollow side shells and a central divider held to InletClip. Keep the apertures free. Never bond to the exposed epoxy or bare leads. The barrier over J7840 and the saddle behind it use the Power installed front surface. Twelve local boots at the other large Power rises isolate the tinned transition from external lead motion. Keep the comb grip separate from the 31 paired board connections.
- The carrier, post, bed and boot solids reserve installed space. SI 5145 is a candidate thin-bed bond, with SI 5607 proposed in vented tooling for junctions. Keep enough exposed perimeter for complete cure. Verify adhesion on the actual jacket, solder mask, FR-4 and moulded plastics. Test cross-section cure, ionic cleanliness, tracking, dielectric withstand and bond strength after storage, heat and vibration. No flammability credit or mechanical rating is assigned. The fan park cover retains separate blind ends on 1.40 pitch. Validate its 0.16 nominal divider and thin bottom wall or separate the terminations further.

## Junction geometry and outstanding review

[Joining](joining.py) and [retention](retention.py) dimension the occupied detail. Board solder toes and lug profiles are ideal wetting solids. The measured copper plane and allowable pad pull, solder spread, wetting, stress concentration and rework tool access still require process review. No nominal toe is permission to load a pad. No pick-and-place or solder process is changed at this checkpoint.

The two continuous 10 AWG seam cores each carry a 10.50 window. A half-hard C110 saddle bridges the exposed 14 AWG branch through 2.94 and 2.00 diameter channels. The branch on P2 carries a separate 5.00 window. Do not sever strands in any window. J104 positive uses the two bought fuse holders and a 0.54 × 4.24 section crosslink with solid drilled ends. Check finished wall after plating and the actual 14 AWG conductor bundle. The 1.23 minimum web at each tee, saddle resistance, insulation temperature, fuse coordination, fault current and the two test seals require loaded review.

The original RT1401 route placed the bend 2.50 from the body. [Vishay 29222](Sources.csv) requires at least 4.00. The revised lead begins with 4.50 straight, turns through 90° at R2.45, then runs 4.55 straight. Each nominal retained arm is 12.898 mm. Bend over a held lead without stressing the epoxy. The nominal diameter is 0.60. Only the copper lead category under 0.65 has the cited 340 °C maximum tip, 30 W maximum iron, 2 s maximum and at least 6 from the body. Confirm the actual wire and production tolerance. Leave the body unpotted and nonconductive fixtures clear of the sensing surface. No direct bond or shrink operation on the sensor is assumed.

On F20 laps the prototype sleeve stock is black FIT-221-3/32. Installed envelope Ø2.90 × 14.0, centred on the marked lap. Use the recovered dimension to qualify the sleeve lot, including longitudinal change, full coverage and shrink heating of the supplier lead and of the 6713 joint on LOCAL_NC. The installation envelope does not define the unshrunk cut. Confirm the upper temperature boundary at the sleeve, the solder joint, each exit and the thermostat. In particular TS414.2 has a short initial straight. The grip, press tooling and lead transfer process need explicit tests at this exit.

The step list covers mechanical reservation only. Remaining release work includes the actual trimming and service allowance limits, electrical and thermal loss reconciliation, strip and crimp qualifications, strain fixture and die drawings, full motion and assembly access proof, wire labels, traveller, continuity and acceptance instructions, native assembly and purchasing handoff. Apply [Station sources](../Station/Sources.csv) for connector contacts, switch terminals, F20, fan and holders in addition to [wire](Wire.csv) and [local](Sources.csv) evidence.

## Replay controls

The proposed early curve placement and all jacket sweeps passed native deep checks. A first neutral-format export without parametric surface curves failed OCCT 7.8.1 `check(True)` at twelve riser boots and the oblique S90071.3 eye. A plain validity check missed the issue. [kitstep.py](kitstep.py) sets FreeCAD's integer `WriteSurfaceCurveMode` to 1 before the first Part import and restores the preference. [joining.py](joining.py) rotates the mathematical seam of that one through-bore by 90° about its own axis. Both changes preserve the dimensions. Validate the re-imported solids, including their identity by index, extent and volume, before recombining them with the rest of the station.

Use [the replay commands](README.md#inputs-and-replay) for the published artifacts. To rebuild, use `kitstep.py --write` in a fresh Python interpreter, then `interfacefit.py --write` and `contacts.py`. Expect date-dependent STEP headers. Review changes in [Parts](Exchange/Parts.csv), bounds, shape validity, spatial contact pairs and publication hashes. Do not accept a new digest in isolation.

## Station fit checkpoint

The offline continuation started at `61cb74b` on `design/distributed-450`. Harness owns this folder only. The self-review target is the stationary fit of [the loom](Exchange/Harness.step.gz) published at `a32e5b1` against the actual assembled Station. A clash at the original fuse port, a crossing of complete segments and a fully enclosed test body must each be detected. Station owns the receiving geometry and independent acceptance.

[Static inputs](StaticInputs.csv) identify the integrated station publication and the re-imported loom. [Clearance pairs](Static.csv) lists bodies closer than 0.30 mm and cases of contact. Each probe uses installed millimetres. The screen includes board native solids, maximum component budgets and critical keepouts, the projected edges of adjacent stations, lock and mating parts, plug, guard and switch alternatives. It checks each alternative against the one installed loom. It makes no inference about simultaneous installation of mutually exclusive fixtures. For a stationary sweep [the search](occupation.py) conservatively bounds every arc by short segments with allowance for chord deviation and radius. The independent inter-wire screen uses distance between complete segments. [Exact comparison](interfacefit.py) adds the installed STEP bodies, including pieces that share a net, jackets tucked into the same cut, and the moulded and rigid parts. A positive common volume above 0.00001 mm³ stops the check. Two separated surfaces are also tested for enclosure.

[Contact replay](contacts.py) checks the intended counterpart of every external touch by name, requires every exposed end to meet a jacket and each soldered end to meet a fillet, and rejects contact between different functional groups. The two guard categories have no electrical function. Wire gauges, voltage rating and insulation quality require separate validation. Retain the checks when new fixture geometry arrives.

**Current direct fit.** All 295 named external interfaces including both RT1401 shoulders are present. There are 634 internal contacts. [Trial](Trial.csv), [Adverse](Adverse.csv) and [Shoulders](Shoulders.csv) remain dated adverse controls against `77bcf27`. The prior 293-contact table remains in Git at `61cb74b`. Reconstruct the old rounded bead to reproduce its 0.063825 mm exit gaps and the old ports to reproduce their collisions. No physical gap may be hidden by relaxing the contact threshold. Confirm the bought shape before crediting the model.
