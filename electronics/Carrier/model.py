"""Create the local KiCad body from Cincon CQB100W8, drawing p. 10 (mm)."""
from pathlib import Path

import FreeCAD as App
import Part

V = App.Vector
# KiCad STEP +Y runs toward the upper edge in top view. The manufacturer's
# figure is an underside view. Holes in the case are NOT PCB fasteners.
body = Part.makeBox(57.90, 36.80, 12.70, V(-28.95, -18.40, 0))
for x, y in [(-23.6, 13.1), (23.6, -13.1)]:
    body = body.cut(Part.makeCylinder(1.5, 13, V(x, y, 0)))
pins = []
for x, offsets in [(-25.4, (7.62, 0, -7.62)), (25.4, (-7.62, -3.81, 0, 3.81, 7.62))]:
    for y in offsets:
        radius = 0.75 if x > 0 and abs(y) == 7.62 else 0.50
        pins.append(Part.makeCylinder(radius, 4.8, V(x, y, -4.8)))
shape = Part.makeCompound([body, *pins])
assert shape.isValid() and len(shape.Solids) == 9
path = str(Path(__file__).with_name("CQB100W8.step"))
shape.exportStep(path)
copy = Part.read(path)
assert len(copy.Solids) == 9 and abs(copy.Volume - shape.Volume) < .001
