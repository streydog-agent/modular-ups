# Modular UPS assembly viewer

Rotate the [deployed assembly](../Views/README.md) in a modern WebGL 2 browser. Drag with a mouse or one finger. Pinch or scroll to zoom. Use two fingers, Shift-drag or the right mouse button to pan. **Fit** restores the full assembly at the current angle. **Reset** returns to the opening camera. The camera fits the selected region while orbiting until the first manual zoom or pan.

The blue inverter and branch box occupy the left end of the wide deployed view. The tall portrait camera puts that end toward the top. The six gray posts are test fixtures. Batteries are external. The other layouts use the packed placement with the tray shifted, the lid removed or the case closed. The assembly remains a preliminary [packing study](../Travel.md) with open [release holds](../../../docs/Signoff.csv). Display meshes cannot qualify fit, wiring or operation.

## Build from a CAD checkpoint

Use a checkout containing the paired Station and Load exchange tables and a matching [fallback render](../Views/Deployed.png). The first viewer used `design/distributed-450` at `7a63728`. To use another checkpoint regenerate the matching facets, render and revision label together. Avoid mixing cached meshes with a changed exchange.

Run the following from the checkout root in Bash with Debian FreeCAD 1.0, Python 3, NumPy, SciPy and VTK 9.3. Keep the output outside the checkout. If the two facet exporters have already run for the same render, point `work` at that workspace and skip the subshell.

~~~sh
set -eu
work=$(mktemp -d)
revision=$(git rev-parse --short HEAD)
mkdir -p "$work/cad" "$work/profile"
(
  cd physical/Case
  export HOME="$work/profile" XDG_RUNTIME_DIR="$work/profile" QT_QPA_PLATFORM=offscreen
  export PYTHONPATH=/usr/lib/freecad/lib:/usr/share/freecad/Mod/Part:/usr/lib/freecad/Mod/Part:.
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  /usr/bin/python3 -B facets.py "$work/cad"
  /usr/bin/python3 -B composition.py "$work/cad"
)
viewer=physical/Case/Viewer
/usr/bin/python3 -B "$viewer/mesh.py" "$work/cad" "$work/scene.gz"
/usr/bin/python3 -B "$viewer/build.py" "$work/scene.gz" "$work/www" \
  "$work/Modular-UPS.html" --revision "$revision"
~~~

Open `Modular-UPS.html` for offline use. The file embeds the scene and fallback image. For HTTP serve only `$work/www`, for example with `python3 -m http.server 3000 --bind 127.0.0.1 --directory "$work/www"`. The HTML uses local JavaScript, CSS and browser gzip decompression. A browser without WebGL 2 or DecompressionStream shows the source render.

## Geometry and checks

[mesh.py](mesh.py) reads the same indexed FreeCAD triangles, component colors and column-vector poses as [studio.py](../studio.py). It excludes Park and Internal layers and applies the same lid and split-tray rules. The camera fits projected convex hulls. World units are millimetres. The display exporter simplifies each part separately, omits dense PCB pad geometry and quantizes vertex coordinates to 1/64 mm. That step size does not bound the simplification error. Small features and hidden internals drop out during movement. The more detailed display meshes return when the camera stops. Authoritative geometry remains in the source CAD.

For `7a63728` the deployed display has 48 placements, 490,144 resting triangles and 43,153 during motion. The four layouts share one 1,622,766-byte gzip file. The source placement manifest `Views.json` had SHA-256 `c3431fe019c29373ef7bd53cee6bf8b4f350fe6e054550107d54dd8d891c846b`. On a later revision, compare the actual placement counts, camera presets, named motion features and all four layouts with the updated source before accepting the viewer.

With Python Playwright and Chromium, run the self-check from the checkout root. Supply `--url` with a running local viewer to additionally exercise the HTTP path.

~~~sh
python3 -B physical/Case/Viewer/check.py "$work/Modular-UPS.html" --pictures "$work/screens"
make layout
~~~

The browser checks cover desktop, phone and tablet sizes, two-finger input, rotation bounds, zoom, pan, keyboard shortcuts, focus, four layouts and offline operation. The adverse case disables the graphics context and requires a readable embedded image. Touch input is emulated. The checks cover viewer behavior only.
