"""FreeCAD swept solids, using separate orthogonal frames for the torus seams."""
import sys
from math import degrees, pi
from terminals import ST

if str(ST) not in sys.path:
    sys.path.append(str(ST))
import solid as s
from solid import Part, App, V


def vector(v):
    return V(*map(float, v))


def tube(element, diameter):
    p, t = vector(element.p), vector(element.t)
    if element.r == 0.:
        return s.cyl(diameter, p, t*float(element.l))
    n = vector(element.n)
    assert element.r > diameter/2
    local = Part.makeTorus(float(element.r), float(diameter/2), s.O, s.Z, 0., 360.,
                           degrees(element.l/element.r))
    return s.orient(local, p+n*float(element.r), -n, t, t.cross(n))


def sweep(axis, diameter, check=True, history=None):
    """Re-index an artificial cylinder seam if OCCT fails its Boolean checks.

    Rotating a full cylinder around its own axis changes neither path nor OD.
    Reject all invalid solids. A failed first seam is recorded in the audit.
    """
    area = pi*(diameter*.5)**2
    errors = []
    for phase in (0., 65., 150., 245.):
        parts = []
        for e in axis.elements:
            q = tube(e, diameter)
            if phase and not e.r:
                q.rotate(vector(e.p), vector(e.t), phase)
            parts.append(q)
        try:
            shape = s.union(*parts)
            assert abs(axis.l*area - shape.Volume) < .001, (shape.Volume, axis.l*area)
            assert len(shape.Solids) == 1
            if check:
                shape.check(True)
            return shape
        except (Part.OCCError, RuntimeError, ValueError, AssertionError) as exc:
            errors.append((phase, str(exc)[:110]))
            if history is not None:
                history.append(errors[-1])
    raise ValueError(errors)
