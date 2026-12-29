"""KiCad 9 adapter for the deterministic through-via signal router.

Coordinates are millimetres from the top-left corner, x right, y down,
including on B.Cu.  Net names are native (including leading sheet paths).
Run with /usr/bin/python3 -B.  See README.md for a complete invocation.
"""
from collections import defaultdict
from pathlib import Path
import subprocess

import pcbnew as pcb

HERE = Path(__file__).resolve().parent


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _xy(xy):
    return xy.x / 1e6, xy.y / 1e6


class Routing:
    """One layout, one selected set of routing layers, one through-via size."""

    def __init__(self, board, width_mm, height_mm, origin=(0, 0),
                 layers=('F.Cu', 'B.Cu', 'In2.Cu', 'In3.Cu'),
                 pitch=.1, width=.18, clearance=.16, via=(.60, .30),
                 via_mask=.20, edge=.5, via_pitch=.2, via_spacing=.25):
        self.board = board
        self.size = width_mm, height_mm
        self.origin, self.pitch, self.via = origin, pitch, via
        self.width, self.clearance, self.edge = width, clearance, edge
        self.via_pitch = max(1, round(via_pitch / pitch))
        self.via_mask, self.via_spacing = via_mask, via_spacing
        self.layers = tuple(layers)
        self.lids = tuple(board.GetLayerID(s) for s in self.layers)
        assert len(set(self.lids)) == len(self.layers)
        assert all(board.IsLayerEnabled(j) for j in self.lids)
        assert 0 < via[1] < via[0] and pitch > 0 and edge > 0
        self.shapes, self.jobs = [], defaultdict(list)
        self.classes, self.planes = {}, set()
        self.pads, self.pins = defaultdict(list), defaultdict(list)
        self.spec = {}
        self.manual = set()
        self.names, self.ids = ['-'], {'': 0}
        for f in board.GetFootprints():
            for pad in f.Pads():
                name = pad.GetNetname()
                if not name or not pad.GetNumber():
                    continue
                mask = self._padmask(pad)
                assert mask, (f.GetReference(), pad.GetNumber(), self.layers)
                point = (*self._coord(pad.GetPosition()), mask, name)
                self.pads[f.GetReference() + '.' + pad.GetNumber()].append(point)
                self.pins[name].append(point)

    def _coord(self, v):
        x, y = _xy(v)
        return round(x - self.origin[0], 6), round(y - self.origin[1], 6)

    def _id(self, name):
        if name not in self.ids:
            self.ids[name] = len(self.names)
            self.names.append(name)
        return self.ids[name]

    def _mask(self, layers):
        if layers is None:
            return (1 << len(self.layers))-1
        if isinstance(layers, str):
            layers = [layers]
        return sum(1 << self.layers.index(s) for s in layers)

    def _padmask(self, pad):
        return sum(1 << i for i, lid in enumerate(self.lids) if pad.IsOnLayer(lid))

    def rule(self, net, *, width=None, clearance=None, layers=None,
             via_cost=5., turn_cost=1., priority=0):
        """Set per-net routing parameters. Costs are equivalent length in mm."""
        self.spec[net] = (width or self.width,
                          self.clearance if clearance is None else clearance,
                          self._mask(layers), via_cost, turn_cost, priority)
        return self

    def _rule(self, net):
        if net not in self.spec:
            self.rule(net)
        return self.spec[net]

    def plane(self, net, points, *, inset=None, cut=False):
        """Declare an available plane area. Does not create KiCad zones."""
        self.planes.add(net)
        inset = self.via[0]/2 if inset is None else inset
        self.shapes.append(('P', self._id(net), int(cut), inset, len(points),
                            *(d for xy in points for d in xy)))
        return self

    def block(self, points, *, layers=None, vias=True, net='', clearance=None):
        """Reserve a polygon for a fixed net or as a keepout. Does not add copper."""
        self.shapes.append(('K', self._id(net), self._mask(layers), int(vias),
                            self.clearance if clearance is None else clearance,
                            len(points), *(d for xy in points for d in xy)))
        return self

    def pin(self, label, index=0):
        """Return the pad centre, routing layer mask and native net name."""
        return self.pads[label][index]

    def _append(self, net, pins, to_plane, ordered, rules):
        if rules:
            self.rule(net, **rules)
        self._rule(net)
        if to_plane is None:
            to_plane = net in self.planes
        assert not to_plane or net in self.planes, ('missing plane', net)
        assert all(p[3] == net and p[2] for p in pins), (net, pins)
        if len(pins) < 2 and not to_plane:
            return
        self.jobs[net].append((int(to_plane), int(ordered), pins))

    def connect(self, net, pins, *, to_plane=None, ordered=False, **rules):
        """Add a connection group. Pin entries are 'Ref.1' or (x, y, layer).
        For an ordered group the first pin is the root. Otherwise the router
        connects nearest neighbours first. Each group must be self-contained.
        """
        points = []
        for p in pins:
            if isinstance(p, str):
                if p not in self.pads:
                    raise KeyError(p)
                points.extend(self.pads[p])
            else:
                x, y, layers = p
                points.append((x, y, self._mask(layers), net))
        self.manual.add(net)
        self._append(net, points, to_plane, ordered, rules)
        return self

    def remaining(self, exclude=()):
        """Schedule all nets with no explicit group, except named exclusions."""
        for net in sorted(set(self.pins)-self.manual-set(exclude)-set(self.jobs)):
            pins = sorted(self.pins[net])
            self._append(net, pins, None, False, {})
        return self

    def _static(self):
        for f in self.board.GetFootprints():
            for pad in f.Pads():
                name = pad.GetNetname()
                mask = self._padmask(pad)
                x, y = self._coord(pad.GetPosition())
                a, b = _xy(pad.GetSize())
                rot = pad.GetOrientationDegrees()/90
                assert abs(rot - round(rot)) < .00001, f.GetReference()
                if round(rot) % 2:
                    a, b = b, a
                shape = pad.GetShape()
                rr = 0
                if shape in (pcb.PAD_SHAPE_CIRCLE, pcb.PAD_SHAPE_OVAL):
                    rr = min(a, b)/2
                if shape == pcb.PAD_SHAPE_ROUNDRECT:
                    rr = pad.GetRoundRectCornerRadius()/1e6
                # A bounding box is conservative for chamfers and asymmetric
                # masks. A mask/paste-only aperture blocks drilling too.
                gap = max(self._rule(name)[1], (pad.GetLocalClearance() or 0)/1e6)
                if pad.GetAttribute() == pcb.PAD_ATTRIB_NPTH:
                    mask = self._mask(None)
                    name, gap = '', max(gap, .3)
                yield ('B', self._id(name), mask, gap, self.via_mask, x, y, a, b, rr)
        for t in self.board.GetTracks():
            name = t.GetNetname()
            gap = self._rule(name)[1]
            if isinstance(t, pcb.PCB_VIA):
                a = t.GetWidth(pcb.F_Cu)/1e6
                yield ('B', self._id(name), self._mask(None), gap, self.via_spacing,
                       *self._coord(t.GetPosition()), a, a, a/2)
            else:
                a = t.GetWidth()/1e6
                if isinstance(t, pcb.PCB_ARC):
                    raise ValueError('approximate fixed track arcs before routing')
                lid = t.GetLayer()
                mask = (1 << self.lids.index(lid)) if lid in self.lids else 0
                yield ('T', self._id(name), mask, gap, *self._coord(t.GetStart()),
                       *self._coord(t.GetEnd()), a)

    def export(self, dst):
        """Write a small, human-readable geometry file for the C++ solver."""
        with open(dst, 'w') as stream:
            def emit(*args):
                print(*(f'{x:.7g}' if isinstance(x, float) else x for x in args),
                      file=stream)
            emit('R1', *self.size, self.pitch, len(self.layers), self.via[0],
                 self.edge, self.via_pitch, self.via_spacing)
            jobs = sorted(self.jobs, key=lambda n: (-self._rule(n)[-1], n))
            for name in jobs:
                groups = self.jobs[name]
                emit('N', self._id(name), *self._rule(name)[:-1], len(groups))
                for plane, ordered, pins in groups:
                    emit(plane, ordered, len(pins), *(d for p in pins for d in p[:3]))
            for row in self._static():
                emit(*row)
            for row in self.shapes:
                emit(*row)
        Path(dst).with_suffix('.nets').write_text(
            ''.join(f'{i} {n}\n' for i, n in enumerate(self.names)))

    def read(self, src, *, add=True):
        """Import successful routes. Returns tuples in the local coordinate system."""
        routes = []
        def pt(x, y):
            return pcb.VECTOR2I_MM(x + self.origin[0], y + self.origin[1])
        for line in Path(src).read_text().splitlines():
            kind, key, layer, x, y, a, b, w = line.split()
            name = self.names[int(key)]
            x, y, a, b, w = map(float, (x, y, a, b, w))
            lay = self.layers[int(layer)]
            routes.append((name, kind, lay, x, y, a, b, w))
            if not add:
                continue
            if kind == 'V':
                seg = pcb.PCB_VIA(self.board)
                seg.SetPosition(pt(x, y))
                seg.SetDrill(pcb.FromMM(self.via[1]))
                seg.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
                seg.SetWidth(pcb.F_Cu, pcb.FromMM(w))
            else:
                assert kind == 'T' and (x, y) != (a, b)
                seg = pcb.PCB_TRACK(self.board)
                seg.SetStart(pt(x, y))
                seg.SetEnd(pt(a, b))
                seg.SetLayer(self.board.GetLayerID(lay))
                seg.SetWidth(pcb.FromMM(w))
            seg.SetNet(self.board.FindNet(name))
            self.board.Add(seg)
        return routes

    def run(self, workdir, *, rounds=75, polish=1, add=True, binary=None):
        """Build privately, route, then modify the board only on success."""
        work = Path(workdir).resolve()
        work.mkdir(parents=True, exist_ok=True)
        job, out = work/'route.in', work/'route.out'
        self.export(job)
        if binary is None:
            binary = work/'router'
            src = HERE/'router.cpp'
            if not binary.exists() or binary.stat().st_mtime < src.stat().st_mtime:
                subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wextra',
                                str(src), '-o', str(binary)], check=True)
        with job.open() as fi, out.open('w') as fo, (work/'route.log').open('w') as log:
            proc = subprocess.run([str(binary), str(rounds), str(polish)],
                                  stdin=fi, stdout=fo, stderr=log)
        if proc.returncode:
            raise RuntimeError(f'Router exit {proc.returncode}, see {work}/route.log '
                               f'and {work}/route.nets. The board was not changed.')
        return self.read(out, add=add)
