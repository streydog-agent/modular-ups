"""A wire axis is a chain of exact lines and constant-radius planar arcs (mm).

Corners in Routes.json are virtual intersections, before mandrel bends.
Each radius is measured at the wire centre. Frenet normals are local to an arc.
"""
from dataclasses import dataclass
from itertools import pairwise
from math import acos, atan2, ceil, cos, sin, tan
import numpy as np


def length(v):
    return float(np.linalg.norm(v))


def unit(v):
    n = length(v)
    assert n > 1.e-8
    return v/n


@dataclass
class Element:
    p: np.ndarray
    t: np.ndarray
    l: float
    r: float = 0.
    n: np.ndarray = None

    def __post_init__(self):
        assert self.l > 1e-6 and abs(length(self.t)-1) < 1e-7
        if self.r:
            assert abs(length(self.n)-1) < 1e-7 and abs(self.t @ self.n) < 1e-7

    def at(self, s):
        if not self.r:
            return self.p + self.t*s
        a = s/self.r
        return self.p + self.r*(self.t*sin(a) + self.n*(1.-cos(a)))

    def tangent(self, s):
        if not self.r:
            return self.t.copy()
        return self.t*cos(s/self.r) + self.n*sin(s/self.r)

    def segment(self, a, b):
        assert -.00001 <= a < b <= self.l+.00001
        z = a/self.r if self.r else None
        normal = (self.n*cos(z) - self.t*sin(z)) if self.r else None
        return Element(self.at(a), self.tangent(a), b-a, self.r, normal)

    def chords(self, sag=.002, step=1e3):
        """Bounded-deviation subdivision for a second, kernel-independent screen."""
        if self.r:
            step = min(step, 2.*self.r*acos(1.-sag/self.r))
        n = max(1, ceil(self.l/step))
        return np.array([self.at(self.l*i/n) for i in range(n+1)])


class Axis:
    def __init__(self, p, t):
        self.p = np.array(p, dtype=float)
        self.t = unit(np.array(t, dtype=float))
        self.elements = []
        self.l = 0.

    def plus(self, element):
        assert length(self.p-element.p) < 1e-6 and length(self.t-element.t) < 1e-6
        self.p = element.at(element.l)
        self.t = element.tangent(element.l)
        self.l += element.l
        self.elements.append(element)
        return self

    def line(self, mm):
        return self.plus(Element(self.p, self.t, mm))

    def arc(self, side, radius, angle):
        assert radius > 0 and angle > 0.
        return self.plus(Element(self.p, self.t, radius*angle, radius, unit(side)))

    def to(self, q, d, radius):
        """Join a tangent-defined corner, measuring its actual axial clearance."""
        d = unit(d)
        v = np.cross(self.t, d)
        angle = atan2(length(v), self.t @ d)
        assert .002 < angle < np.pi-.002, angle
        trim = radius*tan(angle/2.)
        straight = length(q-self.p)-trim
        assert straight >= -1.e-6, (q, straight)
        if straight > 1.e-6:
            self.line(straight)
        assert length(self.p + trim*self.t - q) < 1e-5
        return self.arc(np.cross(v, self.t), radius, angle)

    def cut(self, a, b):
        assert -.00001 <= a < b <= self.l+.00001
        result = None
        s = 0.
        for e in self.elements:
            lo, hi = max(a-s, 0.), min(b-s, e.l)
            if hi-lo > 1.e-6:
                part = e.segment(lo, hi)
                if result is None:
                    result = Axis(part.p, part.t)
                result.plus(part)
            s += e.l
        assert abs(result.l - (b-a)) < .00001
        return result

    def chords(self, sag=.002, step=1e3):
        return np.vstack([self.elements[0].p] + [k.chords(sag, step)[1:] for k in self.elements])

    @property
    def radii(self):
        return [e.r for e in self.elements if e.r]

    @property
    def straights(self):
        return [e.l for e in self.elements if not e.r]


def form(a, b, route):
    """a,b are ends with first exposed jacket position p and outward tangent t.

    The first and last vertices are on those tangents. Interior vertices are
    absolute XYZ points. A single straight is encoded by an empty list.
    """
    axis = Axis(a.p, a.t)
    if route:
        corners = [a.p + route[0][0]*a.t]
        corners.extend(np.array(v[:3]) for v in route[1:-1])
        corners.append(b.p + route[-1][0]*b.t)
        for i, (p, q) in enumerate(pairwise(corners + [b.p])):
            axis.to(p, q-p, route[i][-1])
    axis.line(length(b.p-axis.p))
    assert length(axis.p-b.p) < 1e-5 and length(axis.t+b.t) < 1e-6
    return axis
