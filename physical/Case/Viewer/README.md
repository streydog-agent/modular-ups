# Modular UPS assembly viewer

**Deployed** opens the three stations with the MEAN WELL inverter, direct factory GFCI outlets and six Mueller clips on test posts. Choose **Inverter** for the outlet face or **Clamps** for the three pairs. Each positive lead has an inline F101. Batteries are external. The outlet face is provisional. See [receiving and installation](../../Load/Inspection.md) and [lead limitations](../Clamps.md).

**Split** shows the lower shell and removable lead tray side by side. **Packed** seats the tray. Choose **Clamp pair** to inspect S02. **Closed** adds the lid. See [packing and access](../Travel.md) for the physical handling sequence.

Open **Module** or use `?view=module` for the inside of battery station S01. **Show housing** restores the enclosure and **Hide housing** removes it again. Use `?view=module&housing=on` to start enclosed. **Inside** restores all internal parts. The two PCB buttons isolate each populated board. **Close-up** offers the battery plug, both side rails, fuse holders, full harness, board links, power leads and complete assembly. The checkboxes independently show each board, wiring, connectors and devices. Devices include the fan, chassis resistors, sensors and switches.

Drag to orbit, pinch or scroll to zoom and use two fingers, Shift-drag or right-drag to pan. **Fit** reframes the current inspection. **Reset** restores the opening cutaway in Module or the full kit in a kit view.

Both offline HTML files include both models, local scripts and static fallbacks. Open the file itself in a browser supporting WebGL 2 and gzip decompression streams. `Modular-UPS-Module.html` opens on S01 and `Modular-UPS.html` opens on Deployed. These inspection views cannot establish fit or qualification. [Release holds](../../../docs/Signoff.csv) remain in effect.

## Which parts are shown

[Module facets](module_facets.py) selects the eight deployed S01 rows in the Row frame from [Poses.csv](../../Station/Exchange/Poses.csv). Each pose is applied once. This gives the station, member blank, free role parts, engaged levers, both native KiCad STEP files, seated battery plug and S01 bridge. [Routing](../../Station/Routing.md) specifies the board mapping from native (a,b,c) to (18−b,20+a,7.615+c) for Power and (18−b,20+a,51.215+c) for Control, in millimetres. The [installed harness](../../Harness/Handoff.md) receives one identity pose.

The sloped dark plug occupies the battery inlet at Y71.4–106.8 mm. The external battery leads, adjacent station and inverter dock are omitted. The left cutouts in the [lid](../../Station/roof.py) are seats for the omitted dock bridges, including the rear recess at Y155.25–169.00. The right seam bridges belong to S01. In the cutaway, the plug carrier and lid go with the housing so the physical contacts remain visible.

All five views use the [verified kit](../../Review/README.md) from `e17c9e5` on `design/distributed-450`. The nine components shared by the S01 and kit exports have byte-identical triangle files before display simplification. Check the [exchange digests](../Exchange/Sources.csv) and the [pose register](../Exchange/Poses.csv) when rebuilding.

| Source | SHA-256 | Installed solids |
|---|---|---:|
| Station.step.gz | `a2760cbe37d4811eea360da64ec0eeccc4b3357ccee2ac4a37e696f3deb2d8d5` | 597 in 567 entries |
| Power.step | `f8c86bf36bce414918beb8f2114a0e4ed30f9f387030f35baa284c844e994c4a` | 1,866 |
| Control.step | `9c8bca52687623f91f5bdce5f48100a490d1785039db176f61c62daf3d00cf8d` | 2,397 |
| Harness.step.gz | `6dde5e96ec7990c95657ad8f32a0234b3bfdce5679bb4295300a37bd3dd7f567` | 635 |

The five remaining S01 attachments contribute 45 solids, giving 5,540 in all. There are 31 board links. [Module mesh](module_mesh.py) retains native RGB colours, metallic terminations and the dense pad layer. It simplifies separate board mesh components independently. With all layers on, Module has 550,919 triangles at rest and 39,842 while moving.

The [kit encoder](mesh.py) reads 55 component definitions and checks 83 Packed and 86 Deployed placements. It omits parked items and the nine station board and loom placements hidden by the housings. Module retains these internals for S01. The cable fanouts, grips, live and isolated jaws, pivots, pins and fuse bodies remain visible during rotation. The lower well includes the lift tapes. Split moves the tray and leads together by +450 in X and −87.30 in Z for display.

| View | Display placements | Triangles at rest | While moving |
|---|---:|---:|---:|
| Deployed | 53 | 683,807 | 53,721 |
| Split | 73 | 713,875 | 59,852 |
| Packed | 73 | 713,875 | 59,852 |
| Closed | 74 | 715,917 | 60,171 |

The server loads only the selected scene on demand. The kit gzip is 2,582,265 bytes and S01 is 3,306,214 bytes. Both use 1/64 mm coordinate increments and projected convex hulls for framing. Reduced triangles introduce additional error. Use the [registered geometry](../Exchange/Envelopes.csv) for dimensions.

## Build and refresh

Run from the checkout root in Bash with FreeCAD 1.0, Python with assertions enabled, NumPy, SciPy, VTK 9.3, Python Playwright and Chromium. Keep temporary outputs outside the checkout. The web build and both standalone HTML files share one template. Serve only the final `www` directory.

~~~sh
set -eu
work=$(mktemp -d "$PWD/../ups-viewer.XXXXXX")
viewer=physical/Case/Viewer
revision=$(git rev-parse --short HEAD)
mkdir -m 700 -p "$work/profile" "$work/module-cad" "$work/kit-cad"
(
  cd physical/Case
  export HOME="$work/profile" TMPDIR="$work" XDG_RUNTIME_DIR="$work/profile"
  export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part:.
  /usr/bin/python3 -B facets.py "$work/kit-cad"
  /usr/bin/python3 -B composition.py "$work/kit-cad"
  /usr/bin/python3 -B Viewer/module_facets.py "$work/module-cad" --board-cache "$work/kit-cad"
)
/usr/bin/python3 -B "$viewer/mesh.py" "$work/kit-cad" "$work/scene.gz"
/usr/bin/python3 -B "$viewer/module_mesh.py" "$work/module-cad" "$work/module.gz"
~~~

The [case exporter](../facets.py) supplies board facets. The module exporter reuses them only when the STEP and colour table hashes match. It reopens the station and harness. Keep each gzip beside its `.sources.json` file. [Build](build.py) verifies both display digests and common exchange identifiers. The reviewed `Views.json` SHA-256 is `90c4d70d3bfa5bae2dd8e03cf31208b59135090ccec782dbe7754490f0f6aa86`.

The first pass uses a placeholder image. [Capture](capture.py) then renders both actual meshes in an offline browser for the static fallbacks.

~~~sh
package_viewer() {
  python3 -B "$viewer/build.py" "$work/scene.gz" "$1" "$2" \
    --revision "$revision" --module "$work/module.gz" --module-image "$3" "${@:4}"
}
package_viewer "$work/stage" "$work/stage.html" physical/Case/Views/Deployed.png
python3 -B "$viewer/capture.py" "$work/stage" "$work/module.png" --kit-target "$work/deployed.png"
package_viewer "$work/www" "$work/Modular-UPS.html" "$work/module.png" --kit-image "$work/deployed.png"
package_viewer "$work/www" "$work/Modular-UPS-Module.html" "$work/module.png" --kit-image "$work/deployed.png" --module-first
~~~

## Checks

~~~sh
python3 -B "$viewer/check.py" "$work/Modular-UPS.html" --staged "$work/www" --pictures "$work/screens"
python3 -B "$viewer/module_check.py" "$work/www" --pictures "$work/screens"
python3 -B "$viewer/module_check.py" "$work/Modular-UPS-Module.html"
python3 -B "$viewer/check.py" "$work/Modular-UPS.html"
make layout
~~~

[Module checks](module_check.py) also accept the HTTP URL ending in `?view=module`. [Whole-kit checks](check.py) accept `--url` followed by the root URL. They cover browser controls, emulated touch and two-finger gestures, narrow layouts, offline use, camera framing and a disabled WebGL context. The hosted single-module page requests its own mesh only. For a live update, copy new hashed assets first, then atomically replace index.html. Keep the existing filenames available to open sessions.
