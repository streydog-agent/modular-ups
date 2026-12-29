# Travel case and battery leads

**Offline physical design · HOLD**. The owner resumed the [physical study](../Interface.md) after the C3 electrical freeze at `7abdb79`. Preserve [Signoff](../../docs/Signoff.csv). Zero units and zero joules. Mechanical review for #121 and #125 confers no procurement, construction, operation or release authority. Independent review under #127 remains open.

## Stock lead checkpoint

The [battery lead handoff](Clamps.md) matches the active C3 pin, wire and kit registers. It supersedes the former jaw-integral holder and interim screw-adjusted clips. There are **six stock Mueller BU-111 clips and three Littelfuse 150603 inline holders**. Each holder contains the existing 20 A 0314020.MXP. The [wire cuts](Cuts.csv), [factory tails](TailCuts.csv), [bend forms](Lays.csv), [supplier sources](LeadSources.csv) and [selected price lines](LeadQuotes.csv) belong to the same revision. Check the C3 substitutions, holder derating, single-jaw qualification and remaining unfused length before using these data.

The two clip envelopes, one guarded JBAT1/J110 boot, two filled flexible leads, a sealed reducer and a covered inline fuse fit each of three captive lanes. The [installed restraints](nests.py) repeat at X4, Y4 and 120 from the tray top at Z91.20. The rear lane rotates 180° about its own centre. [The fixture](reach.py) uses dry round posts. No battery is in the transport kit or approved by this work.

The assembly uses direct access to the OEM GFCI outlet. The earlier renderings at `7a63728` and corresponding viewer scenes containing the external AC box or screw-adjusted clips are **superseded**. Do not use them as dimensional references. The [case study](Travel.md) and [registered supports](Supports.md) describe the fitted load and five travelling tools. The [nine-sheet review drawing](Case.pdf) pairs with [cut profiles](Flats.csv), [bend settings](Bends.csv) and [individual trim locations](SeatJobs.csv). Review the [four updated views](Views/README.md) and the [front stop access checks](access.py). Complete native and neutral exports are in review.

## Replay

Run from the checkout with Debian FreeCAD 1.0, system Python, NumPy, SciPy, ReportLab and the DejaVu fonts. Review checks load native shapes, so allow time for the CAD kernel.

~~~sh
for check in loom holder bead clamp breakout operate sequence reach forces cuts strain access
do
    physical/Case/run.sh "$check" || exit 1
done
for check in gauge nests seating transit underside fieldkit pan handwell locks motion tapes parking supportfit registration mass deflect balance softbase limits profiles drawings
do
    physical/Case/run.sh "$check" || exit 1
done
~~~

The [source loader](sources.py) resolves shared station and inverter occurrences. The [pose table generator](composition.py) distinguishes storage, deployment and the separate off-row covers. The older display geometry omitted internal parts of the covered cable, but the [electrical form checks](breakout.py) track each conductor separately.
