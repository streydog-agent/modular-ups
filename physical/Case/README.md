# Travel case and battery leads

**Offline mechanical design · HOLD.** The complete three-station kit fits within **19.056 L** in rigid CAD. The assigned simultaneous outside limits give **19.8114 L**. The loaded spans, grip strength, contact loads, cable current and source protection remain unqualified. Mechanical review covers #121 and #125. Preserve [Signoff](../../docs/Signoff.csv) and the independent review under #127. Zero units and zero joules. No procurement, construction, live trial or release.

[Open the FreeCAD kit](Kit.FCStd) · [View all four arrangements](Views/README.md) · [Nine drawing sheets](Case.pdf) · [Packed bill](BOM.csv)

![Three stations and the inverter at left, removable tray holding six spring clips and their leads at right](Views/Split.png)

## What travels

* Three [station assemblies](../Station/README.md) with their populated boards, mounted [harnesses](../Harness/README.md), S02 pilot token, shared interfaces, end key and guards. The [inverter and dock](../Load/Pack.md) include the rolling wires and their parked interfaces. The OEM GFCI is the AC outlet.
* Six stock Mueller spring clips and one guarded boot per pair. Each red lead carries the existing 20 A 0314020.MXP ceramic F101 in a covered Littelfuse 01500603Z. The [lead handoff](Clamps.md) specifies the short unfused tail, 14-to-10 AWG transition and insulated temperature circuits. Littelfuse’s general holder guidance gives **12 A at 25 °C**. The 16 A design case needs specific supporting evidence.
* Five service tools. The 1.5 and 3 AF keys ride inside the recessed grips. The 2 AF key, two-ended blade driver and release wedge share the fitted pocket at the left end of the load well.
* The shell, lid, carrying tray, restraints, two loading slings and all covers. Only batteries lie outside the kit. The three paired post gauges shown in the dry fit are fixtures. No external AC cable or separate AC enclosure is included.

The [working bill](BOM.csv) counts each of the 83 packed occurrences once. For case material use the 142 lines left after excluding `Process = installed reference`. Those 31 excluded lines cover 27 imported assemblies and the four tool pieces in [Station purchasing](../Station/Purchase.csv). The wedge and three pieces of the two-ended driver travel in the case. The three hex keys belong to Case. The source bills for [Station](../Station/BOM.csv) and [Load](../Load/BOM.csv) describe their constituent parts. An installed wire set, contact, end guard or alternate posture is never a second purchase.

Seven priced cable article lines total **USD 154.89** at the [recorded quantity breaks](LeadQuotes.csv). Blank prices remain unknown. The [mass estimate](Mass.csv) is 13.212 kg with separate assumptions for incomplete supplier envelopes, joins and populated boards.

## Inspect the model

The standalone FreeCAD file has 55 component definitions with 2,218 body records. Opening the full model may take several minutes. Open the first spreadsheet, change **B2** to one of the integers below, return to the 3D view and use Fit All. Linked occurrences share internal definitions. Keep the definition library hidden. The six views show 82, 83, 82, 42, 62 and 86 linked occurrences in order. The full component sources remain in their respective physical folders.

| B2 | View |
|---:|---|
| 0 | Lower well and lead tray side by side. The upper group moves +450 in X and −87.30 in Z for display. |
| 1 | Packed kit with its cover and all tools. Governing outside dimensions. |
| 2 | Same registered position with the lid hidden. |
| 3 | Lower well, including the removable loading slings. |
| 4 | Dry deployment with six Ø10 post gauges. |
| 5 | Dry deployment plus the vacated case, folded textile gauges and stationary guard parking. |

Decompress [Packed.step.gz](Exchange/Packed.step.gz) and [Deployed.step.gz](Exchange/Deployed.step.gz) before importing. The neutral exports correspond to settings 1 and 5, respectively. The [assembly register](Exchange/Envelopes.csv) gives exact counts, bounding coordinates, volumes and SHA-256 digests. [Readback](Exchange/Readback.csv) records the reopened solids, spans, volume and SHA-256 in each format. The mm³ values sum the modelled solid volumes. The 20 L check uses the outside spans. On reopening, the [check](package.py) requires the same solid count, each extreme within 0.001 mm and relative volume difference below 0.001%. The STEP assembly hierarchy preserves repeated parts. Surface colours aid review in FreeCAD.

The [pose table](Exchange/Poses.csv) gives 83 packed and 86 deployed occurrences in mm. Use X,Y,Z as the translation and U,V,W as the basis columns. The primary deployed frame begins at S01. The case is at (620, 270, 2.10) in that frame. The [case part register](Exchange/CaseParts.csv) records local geometry including alternate poses. The repeated links give 17,774 packed and 17,798 deployed solids including all six dry posts in the deployment. [Source hashes](Exchange/Sources.csv) reference the imported equipment. Each station occurrence includes the 597-solid housing and installed hardware, one 635-solid internal harness, one Power and one Control assembly, plus its individually registered interfaces.

## Review and fabrication data

| Review | Files |
|---|---|
| Loaded outside spans, closure sequence, guard parking, handling and tolerance limits | [Travel](Travel.md), [Outside](Outside.csv), [Lift](Lift.csv), [Parking](Parking.csv) |
| Load surfaces, pin depths, spring fit and structural sensitivity | [Supports](Supports.md), [Lands](Lands.csv), [BearingFit](BearingFit.csv), [Compliance](Compliance.csv) |
| Panels, grips, locks, seats and tool recesses | [A3 drawings](Case.pdf), [flat register](Flats.csv), [DXF profiles](Flats), [bend settings](Bends.csv), [secondary trims](SeatJobs.csv) |
| Cable fit, supplier references, temperature leads and post access | [Battery leads](Clamps.md), [supplier documents](LeadSources.csv), [cuts](Cuts.csv), [factory tails](TailCuts.csv), [bend forms](Lays.csv), [stop access](access.py) |

The earlier pictures at `7a63728` with an external AC assembly and screw-adjusted clips are superseded. Use the linked files for the present geometry. Commercial parts use published dimensions, material allowances and envelope models where detailed geometry is unavailable. Do not infer grip force, interruption capability or tool accessibility solely from appearance.

## Replay

From the checkout root use Debian FreeCAD 1.0, system Python, NumPy, SciPy, ReportLab and DejaVu fonts. Image generation additionally uses Blender 4.3 with Cycles on CPU. Allow time and disk space for repeated STEP import and geometry checks. The two simultaneous STEP imports used about 3.5 GB of memory each in the full check. Set `CASE_LOW_MEMORY=1` for serial readback. No network or external file links are needed.

~~~sh
for check in loom holder bead clamp breakout operate sequence reach strain forces cuts access
do
    physical/Case/run.sh "$check" || exit 1
done
for check in sources gauge nests seating transit underside fieldkit pan handwell locks motion tapes parking
do
    physical/Case/run.sh "$check" || exit 1
done
for check in supportfit registration mass deflect balance softbase limits profiles drawings inventory package
do
    physical/Case/run.sh "$check" || exit 1
done
~~~

Use a new destination when regenerating outside the checkout. File headers include dates, so compare counts, placements, source fingerprints and spans across builds. Native build and readback run in separate processes. The drawing check without a destination compares against the stored PDF.

~~~sh
out=$(mktemp -d)
physical/Case/run.sh export "$out/kit"
physical/Case/run.sh drawings "$out/Case.pdf"
physical/Case/run.sh meshes "$out/meshes"
physical/Case/run.sh views "$out/images"
~~~

The [electrical cross-check](cuts.py) reads active `electronics/Interconnect/{Pins,Wires,Kit}.csv`. [Inventory](inventory.py) checks the C3 cable articles against the station rows in `BOM.csv`, keeping the RT1401 ambient sensor in the station. [Force and fault screens](forces.py) consume `Clearing.csv`. After an electrical-only revision, reconcile the references and run cuts, strain, forces and inventory. The [CAD source register](Exchange/Sources.csv) hashes the physical equipment, pose and part registers, tools and board colour maps. A change to any listed source calls for renewed registration, both exports and readback. Recheck the manufacturing documents, bill and views whenever the geometry or labels change.
