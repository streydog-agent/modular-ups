"""Independent reader for the metric KiCad 9 X2 / routed Excellon subset used here.

Coordinates after parsing are local millimetres with v down, looking through F.Cu.
The copper check also rasterizes these commands without using a KiCad plotter.
"""
from collections import Counter, defaultdict
import hashlib
from dataclasses import dataclass, field
import math
from typing import NamedTuple
import re

import cairo
import numpy as np
from scipy import ndimage


class Flash(NamedTuple):
    x: float
    y: float
    w: float
    h: float
    r: float
    ref: str = ""
    pin: str = ""
    net: str = ""


class Stroke(NamedTuple):
    start: tuple
    end: tuple
    width: float
    net: str
    center: tuple = ()


class Drill(NamedTuple):
    x: float
    y: float
    w: float
    h: float
    kind: str


@dataclass
class Film:
    function: str
    flashes: list = field(default_factory=list)
    strokes: list = field(default_factory=list)
    regions: list = field(default_factory=list)

    def extent(self):
        left, top, right, bottom = [], [], [], []
        def add(x, y, dx=0., dy=0.):
            left.append(x-dx)
            right.append(x+dx)
            top.append(y-dy)
            bottom.append(y+dy)
        for a in self.flashes:
            add(a.x, a.y, a.w/2, a.h/2)
        for _, points in self.regions:
            for p in points:
                add(*p)
        for s in self.strokes:
            # The profile uses the routed centreline, regardless of pen size.
            r = 0 if self.function.startswith("Profile") else s.width/2
            add(*s.start, r, r)
            add(*s.end, r, r)
            if s.center and r:
                # In the legends these are semicircles composing full dots.
                rr = math.dist(s.start, s.center) + r
                add(*s.center, rr, rr)
        if not left:
            return ()
        return tuple(round(x, 6) for x in (min(left), min(top), max(right), max(bottom)))


def tool_shape(name, args):
    a = list(map(float, args.split("X")))
    if name == "C":
        return a[0], a[0], a[0]/2
    if name in ("R", "O"):
        return (*a, 0. if name == "R" else min(a)/2)
    assert name == "RoundRect" and len(a) == 10 and a[-1] == 0
    r, x, y = a[:3]
    assert set(zip(a[1:9:2], a[2:9:2])) == {(u, v) for u in (x, -x) for v in (y, -y)}
    return round(2*(r+abs(x)), 6), round(2*(r+abs(y)), 6), r


MOVE = re.compile(r"X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*")


def parse(image, function):
    """Keep pad attributes and emitted contours. Reject unsupported geometry."""
    assert f"%TF.FileFunction,{function}*%" in image
    if not function.startswith("Profile"):
        polarity = "Negative" if function.startswith("Soldermask") else "Positive"
        assert f"%TF.FilePolarity,{polarity}*%" in image
    assert "%FSLAX46Y46*%" in image and "%MOMM*%" in image
    assert "%TF.SameCoordinates,Original*%" in image and image.rstrip().endswith("M02*")
    film = Film(function)
    tools = {}
    active = here = region = None
    ref = pin = net = ""
    arc = False
    macro = []
    for line in image.splitlines():
        if line == "%AMRoundRect*":
            assert not macro
            macro = [line]
        elif macro:
            macro.append(line)
            if line.endswith("*%"):
                # The accepted macro is one solid box, four disks and four
                # joining side strokes. Check it before taking rounded-box data.
                assert hashlib.sha256("\n".join(macro).encode()).hexdigest() == (
                    "78ea2da1c831b912aac7b862a7a0c5b5244739715d6569e28b7c6f840d601a07")
                macro.clear()
        elif line.startswith("%ADD"):
            a = re.fullmatch(r"%ADD(\d+)(\w+),([-\dX.]+)\*%", line)
            assert a and a[1] not in tools, line
            tools[a[1]] = tool_shape(a[2], a[3])
        elif line.startswith("D"):
            active = tools[line[1:-1]]
        elif line.startswith("%TO.P,"):
            ref, pin = line[6:-2].split(",")[:2]
        elif line.startswith("%TO.C,"):
            ref, pin = line[6:-2], ""
        elif line.startswith("%TO.N,"):
            net = line[6:-2]
        elif line == "%TD*%":
            ref = pin = net = ""
        elif line == "G36*":
            assert region is None
            region = []
        elif line == "G37*":
            assert len(region) >= 4 and region[0] == region[-1], (function, region[:1], region[-1:])
            film.regions.append((net, region[:-1]))
            region = None
        elif line in ("G01*", "G02*"):
            arc = line == "G02*"
        elif line.startswith("X"):
            m = MOVE.fullmatch(line)
            assert m, line
            p = int(m[1])/1e6, -int(m[2])/1e6
            if region is not None:
                assert not arc and m[5] == ("1" if region else "2")
                region.append(p)
            elif m[5] == "3":
                film.flashes.append(Flash(*p, *active, ref, pin, net))
            elif m[5] == "1":
                c = ()
                if arc:
                    c = (round(here[0]+int(m[3])/1e6, 6), round(here[1]-int(m[4])/1e6, 6))
                    assert abs(math.dist(here, c)-math.dist(p, c)) < .000002
                else:
                    assert m[3] is None
                assert active[0] == active[1] == 2*active[2]
                film.strokes.append(Stroke(here, p, active[0], net, c))
            here = p
        else:
            assert (line.startswith(("G04 ", "%TF.", "%TA.")) or line in (
                "%FSLAX46Y46*%", "%MOMM*%", "%LPD*%", "%TD.AperFunction*%", "G75*", "M02*")), line
    assert not macro and not arc and region is None
    return film


def holes(text, plated, count):
    """G90 metric absolute, plated slots specified with a tool-down path."""
    tag = f'Plated,1,{count},PTH' if plated else f'NonPlated,1,{count},NPTH'
    assert "TF.FileFunction,"+tag in text and "\nMETRIC\n" in text and "\nG90\n" in text
    lines = [s for s in text.splitlines() if not s.startswith(";")]
    tools = {}
    result = []
    kind = None
    for row in text.splitlines():
        if row.startswith("; #@! TA.AperFunction"):
            kind = "via" if row.endswith("ViaDrill") else "terminal" if plated else "NPTH"
        if m := re.fullmatch(r"T(\d+)C([\d.]+)", row):
            assert kind and m[1] not in tools
            tools[m[1]] = float(m[2]), kind
    def coords(row):
        m = re.fullmatch(r"X(-?[\d.]+)Y(-?[\d.]+)", row)
        assert m, row
        return float(m[1]), -float(m[2])
    it = iter(lines[lines.index("G90")+1:])
    for line in it:
        if line.startswith("T"):
            d, kind = tools[line[1:]]
        elif line.startswith("X"):
            result.append(Drill(*coords(line), d, d, kind))
        elif line.startswith("G00"):
            a, b = coords(line[3:])
            down, cut, up = next(it), next(it), next(it)
            assert kind == "terminal" and down == "M15" and cut[:3] == "G01" and up == "M16"
            x, y = coords(cut[3:])
            assert (a == x) ^ (b == y)
            result.append(Drill(round((a+x)/2, 6), round((b+y)/2, 6),
                                round(abs(a-x)+d, 6), round(abs(b-y)+d, 6), "slot"))
        else:
            assert line in ("G05", "M30"), line
    assert lines[-1] == "M30" and result
    return result


def plate(ctx, a):
    x, y, w, h, r = a[:5]
    if not r:
        ctx.rectangle(x-w/2, y-h/2, w, h)
    else:
        dx, dy = w/2-r, h/2-r
        for i, (u, v) in enumerate(((dx, dy), (-dx, dy), (-dx, -dy), (dx, -dy))):
            ctx.arc(x+u, y+v, r, i*math.pi/2, (i+1)*math.pi/2)
    ctx.fill()


def components(film, dim, drills, resolution):
    """Flood fill exposed and buried copper after subtracting all bored material."""
    width, height = (int(v*resolution) for v in dim)
    pixels = np.zeros((height, width), dtype="uint8")
    surface = cairo.ImageSurface.create_for_data(pixels, cairo.FORMAT_A8, width, height)
    ctx = cairo.Context(surface)
    ctx.scale(resolution, resolution)
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    for _, path in film.regions:
        ctx.move_to(*path[0])
        for p in path[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.fill()
    for s in film.strokes:
        assert not s.center
        ctx.move_to(*s.start)
        ctx.line_to(*s.end)
        ctx.set_line_width(s.width)
        ctx.stroke()
    for a in film.flashes:
        plate(ctx, a)
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    for d in drills:
        plate(ctx, (*d[:4], min(d.w, d.h)/2))
    surface.flush()
    return ndimage.label(pixels)


def continuity(copper, dim, drills, resolution=40):
    """Join islands only at verified plated barrels. Every pad group must match one X2 net."""
    groups = defaultdict(set)
    owners = defaultdict(set)
    ports = {(d.x, d.y): d for d in drills if d.kind != "NPTH"}
    assert len(ports) == sum(d.kind != "NPTH" for d in drills)
    roots = {}
    def root(key):
        while key in roots:
            key = roots[key]
        return key
    def join(a, b):
        if root(a) != root(b):
            roots[root(b)] = root(a)
    for level, film in enumerate(copper):
        pixels, count = components(film, dim, drills, resolution)
        def sample(x, y):
            island = int(pixels[int(y*resolution), int(x*resolution)])
            assert island, (level, "missing annulus or pad", x, y)
            return level, island
        sites = set()
        for a in film.flashes:
            # KiCad Excellon writes a 1 um grid. Match without moving the drilled image.
            key = (a.x, a.y)
            if key not in ports and not a.ref:
                hits = [p for p in ports if max(abs(p[0]-a.x), abs(p[1]-a.y)) <= .000501]
                assert len(hits) == 1, (a, hits)
                key, = hits
            if key in ports:
                d = ports[key]
                # Four mid-ring samples, also at the long ends of plated slots.
                assert min(a.w-d.w, a.h-d.h) >= .249999
                dx, dy = (a.w+d.w)/4, (a.h+d.h)/4
                ring = {sample(a.x+u, a.y+v) for u, v in ((-dx, 0), (dx, 0), (0, -dy), (0, dy))}
                assert len(ring) == 1, ("cut ring", d)
                node = ring.pop()
                sites.add(key)
                join(("barrel", key), node)
            else:
                node = sample(*key)
            assert a.net
            owners[node].add(a.net)
        assert sites == set(ports), (level, sites ^ set(ports))
        assert {i for l, i in owners if l == level} == set(range(1, count+1)), ("orphan copper", level)
        del pixels
    for node, names in owners.items():
        groups[root(node)].update(names)
    shorts = [nets for nets in groups.values() if len(nets) > 1]
    assert not shorts, ("CAM short", shorts[:3])
    names = Counter(n for group in groups.values() for n in group)
    assert set(names.values()) == {1}, ("CAM open", names.most_common(3))
    return len(names)
