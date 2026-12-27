# M65 · Enclosure and cold transport study

**One case, three identical 86 mm stations and one removable 450 W inverter.** The closed case measures **314 × 281.76 × 221.316 mm** in the model. A simultaneous adverse stack gives **19.94870 L**, including the two folded grips, all six clamps, cable restraints, controller, protected tail, caps and case tool. Batteries travel separately. The compact roster and continuous rating stay fixed. Extra stations would travel separately.

**Engineering hold · 0 units · 0 J.** These are CAD and analytical trials. The 0.05130 L headroom depends on measured flatness, loaded bow, temperature, grip stow and a qualified build. Another 0.60 mm in height alone would exceed 20 L. No tested loaded gauge, field release, environmental rating, AC approval, installed cost or authorization to make, carry or operate the kit follows.

| Review task | Start here | Supporting records |
| --- | --- | --- |
| Check the stack and fasteners | [Closed section](Closure.svg) · [Transport.FCStd](Transport.FCStd) · [STEP](Transport.step) | [Native readback](reports/TransportRead.csv) · [Extents](reports/Extents.csv) · [Order](reports/Order.csv) |
| Select and quote materials | [Materials and process](Process.md) · [Sheet layout](Sheet.svg) | [Parts](reports/Parts.csv) · [Mass](reports/Takeoff.csv) · [Replaced items](reports/Superseded.csv) · [Sources](Sources.csv) |
| Examine cold handling and verify the envelope | [Packing and gauge plan](Packing.md) · [Grip sections](Handling.svg) | [Envelope](reports/Envelope.csv) · [Outer stack](reports/Outer.csv) · [Interfaces](reports/Fits.csv) · [Lift clearances](reports/Corridor.csv) |
| Check optional switches, inverter key and 80 V parts | [Interface changes](Options.md) · [Sections](Interfaces.svg) · [Interfaces.FCStd](Interfaces.FCStd) · [STEP](Interfaces.step) | [Native readback](reports/InterfaceRead.csv) · [Combined study](reports/Kit.csv) · [Gap trials](reports/DampingGaps.csv) |

## Scope and controls

The calculation builds both occupied [station assemblies](../Station.md), including the [dock](../parts/dock/README.md), [controller](../Selection.md) and [reservoir](../Reservoir.md). It applies the transport changes and the candidate interfaces together. This is the proposed enclosure for #65 and a geometric input to #11 and #75. It supersedes the original travel skins, clip gauges, upper tray restraints, lower shelves and folded-sheet arithmetic for this trial. All dimensions are in mm unless indicated. The package uses the original dry inverter envelope. A different GFCI or DC cover outline, connector, separate outlet, sensor or cord needs a new loaded run. The optional inserts have no electrical substitution authority. In particular the 80 V mechanical trial does not select input capacitance.

* In **Transport**, expose Lid and Fasteners for the closed view. Set Review B3 to 8.35 mm to withdraw the 14 captive fasteners. Increase to 68.35 for 60 of cover rise. B6 turns the four keeper bodies from 0° to 90°. The common B2 control separates groups for inspection. Use one motion at a time and reset B2 before checking seats.
* In **Interfaces**, B3 withdraws the insulating station-one witness through 0.90. B7 and B8 depress independent consent keys through 0.83 each. Expose Controller roof and S06 gauges for the entry sections. Hidden return springs describe the seated allowance. Use B2 for a separated view only. STEP contains the static reference including hidden parts.
* Each inspection file omits unrelated internals. The [collision replay](review.py) uses all occupied parts in both poses and tests pairs changed since the previous occupied assembly. Roof and seal contacts may touch. No positive solid volume above 0.00001 mm³ is allowed. It separately records earlier failure cases. Bounding boxes can overlap across a void. The verifier only skips an enclosed volume after checking the applicable aperture. Flexible volumes, simplified solids and motion samples have the limits in the linked notes.
* The deployed comparison parks the empty case at X−740 relative to its packed coordinates. Covers rest inside it for inspection. There is no credit for transport with loose caps, unfixed rails, an open case or unclipped electrical hardware. Close and protect every terminal before any handling trial.

## Repeat offline

Use the Debian FreeCAD 1.0 and KiCad environment in [rebuild.sh](../rebuild.sh) from the repository root. The full verification entry point is `bash mechanical/rebuild.sh verify`. For an isolated check of this study after generating the predecessor records, use the commands below. The production script also checks the current [folded stock study](../../verification/cost/redesign/) as input.

```bash
(
  set -eu
  work=$(mktemp -d)
  export HOME=$work XDG_CONFIG_HOME=$work XDG_RUNTIME_DIR=$work
  export XDG_DATA_HOME=$work XDG_CACHE_HOME=$work TMPDIR=$work
  export OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
  export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
  cd mechanical/tools
  /usr/bin/python3 -B ../materials/review.py verify
)
```

Use `record` in place of `verify` when intentionally revising both native and exchange files, drawings and generated reports. Use `export` for both CAD pairs alone. The exporter uses a fresh process for each model. Replay reopens the stored documents, exercises the controls, checks the STEP solids and compares the regenerated records. [carrier.py](carrier.py), [cradle.py](cradle.py) and [release.py](release.py) define the case. [budget.py](budget.py), [packcheck.py](packcheck.py) and [bench.py](bench.py) implement the load and removal checks. [fixtures.py](fixtures.py), [consent.py](consent.py) and [inspection.py](inspection.py) define and check the options.
