"""Independent pair clearance certificate using bounded chord capsules.

The swept disc around a line or arc lies inside the chord capsules inflated
by the centreline sag. A capsule at a free end includes a half-sphere beyond
the cut plane, so overlapping capsules require investigation in exact CAD.
"""
from math import sqrt
import numpy as np
from pieces import prepare
from wireforms import forms

SAG = .002


class Capsule:
    def __init__(self, curve, diameter):
        self.r = diameter*.5
        self.points = curve.chords(sag=SAG)
        self.p = self.points[:-1]
        self.v = np.diff(self.points, axis=0)
        self.low = self.points.min(axis=0)
        self.high = self.points.max(axis=0)
        self.eps = SAG if curve.radii else 0.


def dot(u, v):
    return np.einsum('...i,...i->...', u, v)


def distance(p, v, q, w):
    """Squared minimum over all finite segment pairs including parallel pairs."""
    diff = p-q
    a, b, c = dot(v, v), dot(v, w), dot(w, w)
    d, e = dot(v, diff), dot(w, diff)
    # Four finite-edge projections plus the interior skew-line optimum.
    def sq(x, y):
        vec = diff+x[..., None]*v-y[..., None]*w
        return dot(vec, vec)

    zero = np.array(0.)
    one = np.array(1.)
    res = np.minimum(sq(zero, np.clip(e/c, 0., 1.)),
                     sq(one, np.clip((b+e)/c, 0., 1.)))
    res = np.minimum(res, sq(np.clip(-d/a, 0., 1.), zero))
    res = np.minimum(res, sq(np.clip((b-d)/a, 0., 1.), one))
    # Cross products avoid the cancellation in a*c-b*b for shallow angles.
    cross = np.cross(v, w)
    det = dot(cross, cross)
    parallel = det < 1.e-22*a*c
    safe = np.where(parallel, 1., det)
    x = dot(np.cross(-diff, w), cross)/safe
    y = dot(np.cross(-diff, v), cross)/safe
    interior = (x >= 0.) & (x <= 1.) & (y >= 0.) & (y <= 1.) & ~parallel
    return np.minimum(res, np.where(interior, sq(x, y), np.inf))


def nearest(a, b):
    radius = a.r+b.r+a.eps+b.eps
    d = distance(a.p[:, None], a.v[:, None], b.p[None, :], b.v[None, :])
    return sqrt(float(np.min(d))) - radius


def within(curves, margin):
    p = np.stack([k.low for k in curves])
    q = np.stack([k.high for k in curves])
    r = np.array([k.r+k.eps for k in curves])
    for i, a in enumerate(curves[:-1]):
        delta = np.maximum(0., np.maximum(a.low-q[i+1:], p[i+1:]-a.high))
        for j in np.flatnonzero(dot(delta, delta) <= (margin+r[i]+r[i+1:])**2):
            yield i, int(i+1+j)


def review(wires, margin=.60):
    proxies = [Capsule(w.axis, w.diameter) for w in wires]
    for i, j in within(proxies, margin):
        a, b = wires[i], wires[j]
        if a.piece == b.piece:
            continue  # Internal free-jacket validity is checked independently.
        gap = nearest(proxies[i], proxies[j])
        if gap < margin:
            yield a, b, gap


def controls():
    from forming import Axis
    # The corner endpoint distances are all > 3.5 mm. A point-only test
    # would miss this 0.40 mm overlap of two nominal 1.00 mm conductors.
    base = Capsule(Axis((-5., 0., 0.), (1., 0., 0.)).line(10.), 1.)
    other = Capsule(Axis((0., -4., .60), (0., 1., 0.)).line(8.), 1.)
    assert abs(nearest(base, other)+.40) < 1.e-6
    skew = Capsule(Axis((0., 2., 0.), (-1., 0., 0.)).line(10.), 1.)
    assert abs(nearest(base, skew)-1.) < 1.e-6


def check():
    controls()
    plans, items, groups = prepare()
    wires = list(forms(items, plans))
    nearby = list(review(wires))
    bad = [(a.name, b.name, round(g, 4)) for a, b, g in nearby
           if g < 0.]
    print(len(wires), 'wire solids,', len(nearby), 'close pairs and', len(bad), 'inter-piece alarms.')
    for row in bad:
        print(*row)
    assert not bad
    print('Closest cross-group centreline-capsule gap',
          min((round(g, 4), a.name, b.name) for a, b, g in nearby
              if items[a.piece].group != items[b.piece].group))


if __name__ == '__main__':
    check()
