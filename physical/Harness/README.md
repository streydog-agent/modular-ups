# Station loom

**Engineering HOLD · 0 units, 0 J.** [Workshop.pdf](Workshop.pdf) contains the 17 A3 sheets. Read the [assembly and inspection instructions](Handoff.md) with them. All dimensions are nominal millimetres unless marked otherwise. No procurement, fabrication, assembly, programming, service or energized work is authorized. The [stage register](../../docs/Signoff.csv) and all open inhibits remain in force.

One identical loom goes inside each of S01, S02 and S03. The station circuit at `7abdb79` is unchanged. The [C3 schedules](../../electronics/Interconnect/README.md) include the approved stock-clip, holder and splice update. AC ends at the intact [factory GFCI](../../electronics/Inverter/README.md). There is no external AC wiring in this package.

| Find | Drawing | Controlling files |
|---|---|---|
| Assembly and board plans | HL01–03 | [Fitted model](Harness.FCStd), [STEP](Exchange/Harness.step.gz), [index](Exchange/Parts.csv), [landing targets](Seats.csv) |
| Removable tooling and parts | HL04–07 | [Former](Former.step), [bands](Former.csv), [blanks and origins](Details.csv), [features](Features.csv), [dispenses](Deposits.csv), [support faces](Transfer.csv) |
| Mating views, sensor, thermostats, fan | HL08–09 | [Cavity register](Pinmap.csv), [thermal laps](Splices.csv), [station anchors](../Station/Anchors.csv), [contact tooling](../Station/Sources.csv) |
| Cut, strip and bend | HL10–13 | [Cuts](Cuts.csv), [rough lengths](Blanks.csv), [mid-strips](Windows.csv), [3D form schedule](Forms.csv), [C3 reconciliation](Allowances.csv) |
| Tool sequence | HL14–15 | [Wire parking](Parking.csv), [crown probes](Irons.csv), [drivers](Drivers.csv), [actual copper checks](Landings.csv) |
| Bench records and detachable work tags | HL16–17 | [Isolated probes](Continuity.csv), [fault controls](Inspection.csv), [inspection sequence](Handoff.md#inspection-and-service) |
| Parts and loss review | All | [Net material](BOM.csv), [one-kit requirements](Purchase.csv), [source register](Sources.csv), [wire stock](Wire.csv), [current and heat](Handoff.md#operating-sensitivities) |

Print HL02 and HL03 at 100% with scaling disabled. Check the 100 mm bar and the 20 mm grid on both axes before using a print to locate anything. Fit to the actual measured faces. The temporary labels stay with the tray, away from the product.

## Inspecting the model

Open [Harness.FCStd](Harness.FCStd) in FreeCAD 1.0. Edit the green cells on **01 / Inspection settings**, recompute and press V then F to fit. B2 selects installed shapes (0), true cut axes (1), prewire before Control (2), or dry parts with flush rebate fills (3). B3 selects H001…H129 by number in modes 0 and 1. Restore 0 to see all. In mode 0 with all cuts, set B4 to 0 to hide covers and supports. In mode 3, set B5 to 0 for the machined surfaces. These are alternatives. The Python sources own the profiles. [Station.FCStd](../Station/Station.FCStd) already has the complete installed set.

For integration from STEP alone, use [one 635-solid publication](Exchange/Envelopes.csv) at each local Station origin, no rotation, X offsets 0, 126 and 252 in the row. Apply the enclosing assembly transform once. The passive key is already in Station's Cap. Never add the native inspection variants or the former to the product. [Station routing](../Station/Routing.md) controls the loaded cassette, joint poses and screw closure.

## Count once per kit

* The [129-piece list](Cuts.csv) repeats three times. Each set has 107 bulk cuts totalling 7,962.541 mm, 18 retained F20 tails and four fan leads. The integral leads total 1,508.515 mm per station and arrive with their devices. [Stock](Stock.csv) also shows **one** four-wire cap, 153.163 mm fitted. Its rough 104 mm orange and 103 mm blue are already in [Station purchasing](../Station/Purchase.csv). Keep that one job at the listed rough lengths or allow cutter overrun separately.
* [Harness purchase](Purchase.csv) covers only the three fixed looms. Reserve 28,068 mm rough plus up to 321 mm cutting tolerance by colour. The 354 mm black sleeve reserve covers 27 trial cuts. The 39 made pieces include all tees, links, supports and barriers. The process rows round up net volumes only. Add setup, offcuts, yield, tool stock, test coupons, flux, cleaning, dispensing losses and real pack sizes before quoting. The 100 ft colour and 4 ft sleeve options do not establish availability, price or minimum order.
* [Station](../Station/BOM.csv) owns connectors, contact hardware, boots, fan, nine switches per station in the thermal chain, RT1401, holder hardware and the key. Its fixed contacts include 18 Anderson 261G3-LPBK, 30 Molex 43030-0002 sockets and 24 Molex 43031-0002 pins for the three looms. The additional four sockets for Cap, six Anderson and twelve Molex pins on the moving plugs and the inverter dock are separate Station entries. The C3 allowances, resistance tables and cut lists are trace records. Avoid charging them again.
* [Case](../Case/Clamps.md) owns three sets of six detachable cuts, both tails from each factory loop, the Mueller clips, inline FH101, F101 and SP101. [Load](../Load/Wiring.md) owns inverter wiring beyond the dock.

## Inputs and replay

Use Linux system Python 3.13, NumPy, Debian FreeCAD 1.0.0, OCCT 7.8.1, KiCad 9 pcbnew, ReportLab 4.3.1, Noto Sans and DejaVu Sans Mono. Keep assertions enabled. [run.sh](run.sh) creates a disposable profile. Run in this directory. The first group reads the published package with no regeneration.

```sh
set -e
for job in terminals fixtures paircheck contacts shop masks inspection delivery transport workshop
do
    ./run.sh "$job.py"
done
./run.sh kitstep.py --source
./run.sh machining.py
./run.sh interfacefit.py
./run.sh dressing.py
./run.sh former.py
./run.sh workbench.py
```

For a focused check of the H122 changeover against the published order, run `./run.sh dressing.py --stage`. It retains both rejected late crossings and verifies the newly exposed tool paths. The full dressing run rebuilds the candidate order before applying this change.

For a deliberate change, adjust [route vertices](Routes.json), [fixed curves](stations.py), [end preparation](preparations.py), [cuts](pieces.py), [joints](joining.py) or [restraints](retention.py) at source. `./run.sh review.py` and `./run.sh ledger.py` rewrite the route and cut tables. Only for a new coordinated publication, `./run.sh kitstep.py --write` changes STEP and both exchange indexes. STEP headers can change on export. Re-verify every consumer after a geometry change. Run `interfacefit.py --write`, then the contact check. Regenerate machining, shop, dressing, masks, inspection, delivery, transport, former, workbench and workshop in that order with `--write` via the runner. Repeat readback and inspect the rendered PDF. Recheck the [electrical hierarchy](../../electronics/Interconnect/README.md#reproduction) separately.

[Paths](Paths.csv) covers 121 free-jacket routes. [Wire forms](wireforms.py) splits the 129 cuts into 381 curves. [Tube construction](tubes.py) uses exact lines and circular arcs, including a 65° cylinder seam rotation for TEE_F. A neutral-format export without surface curves failed deep validity on twelve boots and one oblique eye. [STEP export](kitstep.py) sets surface-curve mode before importing Part and [the eye](joining.py) rotates only the bore's mathematical seam. Re-imported solid identity, extent, volume and deep validity control.

[Static inputs](StaticInputs.csv) bind the exact installed Station and Harness digests. [Direct checks](interfacefit.py) include the native boards, maximum component budgets, adjacent and alternative hardware, keepouts and all loom bodies. Entries within 0.30 mm appear in [Static](Static.csv). Positive common volumes above 0.00001 mm³ stop the check. [Contact replay](contacts.py) requires 295 named external and 634 internal contacts. The historical [14 changes](StationChanges.csv), [trial](Trial.csv), [adverse ports](Adverse.csv) and [shoulder record](Shoulders.csv) refer to `77bcf27`. The current Station already includes the revisions. Never duplicate them by overlay. The prior 293-contact record remains at `61cb74b`.
