# Modular UPS assembly viewer

Open **Module** or use `?view=module` for the inside of battery station S01. **Show housing** restores the enclosure and **Hide housing** removes it again. Use `?view=module&housing=on` to start enclosed. **Inside** restores all internal parts. The two PCB buttons isolate each populated board. **Close-up** offers the battery plug, both side rails, fuse holders, full harness, board links, power leads and complete assembly. The checkboxes independently show each board, wiring, connectors and devices. Devices include the fan, chassis resistors, sensors and switches.

Drag to orbit, pinch or scroll to zoom and use two fingers, Shift-drag or right-drag to pan. **Fit** reframes the current inspection. **Reset** restores the opening cutaway in Module or the full kit in a kit view.

Both offline HTML files include both models, local scripts and static fallbacks. `Modular-UPS-Module.html` opens on S01. `Modular-UPS.html` opens on the [earlier whole kit](../Views/README.md). Deployed, Split, Packed and Closed retain revision `7a63728`, including the custom clamps and branch box. The six gray posts are test fixtures. The [packing study](../Travel.md) and [release holds](../../../docs/Signoff.csv) still apply. This display cannot establish fit, qualification or readiness to build.

## Which parts are shown

[Module facets](module_facets.py) selects the eight deployed S01 rows in the Row frame from [Poses.csv](../../Station/Exchange/Poses.csv). Each pose is applied once. This gives the station, member blank, free role parts, engaged levers, both native KiCad STEP files, seated battery plug and S01 bridge. [Routing](../../Station/Routing.md) specifies the board mapping from native (a,b,c) to (18−b,20+a,7.615+c) for Power and (18−b,20+a,51.215+c) for Control, in millimetres. The [installed harness](../../Harness/Handoff.md) receives one identity pose.

The sloped dark plug occupies the battery inlet at Y71.4–106.8 mm. The external battery leads, adjacent station and inverter dock are omitted. The left cutouts in the [lid](../../Station/roof.py) are seats for the omitted dock bridges, including the rear recess at Y155.25–169.00. The right seam bridges belong to S01. In the cutaway, the plug carrier and lid go with the housing so the physical contacts remain visible.

The first module used the wired Station working exchange on `design/distributed-450`, alongside base `b7fb0dd`. Its Station files were still awaiting their separate commit. Check the actual exchange hashes before rebuilding. The older 489-entry station in the base commit predates the harness integration and the exporter rejects that input.

| Source | SHA-256 | Installed solids |
|---|---|---:|
| Station.step.gz | `8c41791eb2611b7233264098a027ce2259be2f8e689ba68baeb1a3d56d2a0c5c` | 597 in 567 entries |
| Power.step | `f8c86bf36bce414918beb8f2114a0e4ed30f9f387030f35baa284c844e994c4a` | 1,866 |
| Control.step | `9c8bca52687623f91f5bdce5f48100a490d1785039db176f61c62daf3d00cf8d` | 2,397 |
| Harness.step.gz | `6dde5e96ec7990c95657ad8f32a0234b3bfdce5679bb4295300a37bd3dd7f567` | 635 |

The five remaining S01 attachments contribute 45 solids, giving 5,540 in all. There are 31 board links. [Module mesh](module_mesh.py) retains native RGB colours, metallic terminations and the dense pad layer. It simplifies separate board mesh components independently. The current display has 550,919 resting triangles and 39,842 while moving with every layer enabled. The 3,306,226-byte gzip loads on demand over HTTP. The separate 1,622,766-byte kit mesh has 48 deployed placements, 490,144 resting and 43,153 moving triangles. Both use [the same encoder](mesh.py), 1/64 mm coordinate increments and projected convex hulls for framing. Simplification introduces additional error.

## Build and refresh

Run from the checkout root with FreeCAD 1.0, Python, NumPy, SciPy, VTK 9.3, Python Playwright and Chromium. Keep temporary outputs outside the checkout. The web build and both standalone HTML files share the same template. The web server needs only the files in the final `www` directory.

~~~sh
set -eu
work=$(mktemp -d)
viewer=physical/Case/Viewer
mkdir -m 700 -p "$work/profile" "$work/module-cad"
(
  export HOME="$work/profile" TMPDIR="$work" XDG_RUNTIME_DIR="$work/profile"
  export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part
  /usr/bin/python3 -B "$viewer/module_facets.py" "$work/module-cad"
)
/usr/bin/python3 -B "$viewer/module_mesh.py" "$work/module-cad" "$work/module.gz"
~~~

`module_facets.py` reads each STEP and checks indexed entries, validity, counts, volume, bounds and source hashes. Only for unchanged native boards, append `--board-cache /path/to/cad` to reuse [Case exporter](../facets.py) facets whose STEP and colour table hashes both match. Station and Harness always use current geometry. Keep `module.gz` and `module.sources.json` together. The packager checks their digest and writes the two exchange identifiers into Model notes.

For a module-only update use the retained kit gzip, paired Deployed.png and matching revision. To refresh the four kit modes, generate a matched [kit scene](../studio.py) in the intended kit checkout, then run the following from that checkout with the matching fallback render. Confirm the current inventory, update the previous-design labels, placement counts and camera targets together when replacing the old study.

~~~sh
revision=$(git rev-parse --short HEAD)
mkdir -p "$work/kit-cad"
(
  cd physical/Case
  export HOME="$work/profile" TMPDIR="$work" XDG_RUNTIME_DIR="$work/profile"
  export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part:.
  /usr/bin/python3 -B facets.py "$work/kit-cad"
  /usr/bin/python3 -B composition.py "$work/kit-cad"
)
/usr/bin/python3 -B "$viewer/mesh.py" "$work/kit-cad" "$work/scene.gz"
~~~

To reproduce the existing kit with its cached facets, use the matching `scene.gz` and `revision=7a63728` in place of the preceding block. Its Views.json SHA-256 was `c3431fe019c29373ef7bd53cee6bf8b4f350fe6e054550107d54dd8d891c846b`. The staged first pass uses a temporary image while [capture.py](capture.py) renders the real module with an offline browser. Package the final copies with that image.

~~~sh
package_viewer() {
  python3 -B "$viewer/build.py" "$work/scene.gz" "$1" "$2" \
    --revision "$revision" --module "$work/module.gz" --module-image "$3" "${@:4}"
}
package_viewer "$work/stage" "$work/stage.html" physical/Case/Views/Deployed.png
python3 -B "$viewer/capture.py" "$work/stage" "$work/module.png"
package_viewer "$work/www" "$work/Modular-UPS.html" "$work/module.png"
package_viewer "$work/www" "$work/Modular-UPS-Module.html" "$work/module.png" --module-first
~~~

## Checks

~~~sh
python3 -B "$viewer/module_check.py" "$work/www" --pictures "$work/screens"
python3 -B "$viewer/module_check.py" "$work/Modular-UPS-Module.html"
python3 -B "$viewer/check.py" "$work/Modular-UPS.html"
make layout
~~~

[Module checks](module_check.py) also accept the HTTP URL ending in `?view=module`. [Whole-kit checks](check.py) accept `--url` followed by the root URL. They cover browser controls, emulated touch and two-finger gestures, narrow layouts, offline use, camera framing and a disabled WebGL context. The hosted single-module page requests its own mesh only. For a live update, copy new hashed assets first, then atomically replace index.html. Keep the existing filenames available to open sessions.
