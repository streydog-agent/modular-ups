"""Material cuts, midspan windows and bare-loom topology from the occupied routes."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import numpy as np
from terminals import HERE, ST, NETS, NET, X, Y, Z, FAN, F20, WIRE, read
from forming import Axis, length, unit
from preparations import End, lap, lug, ramp, rise, side_exit
from stations import Run, shift
from wiring import all_wires, signal_lap

SPLICES = {r['Route']: tuple(float(r[k]) for k in ('Centre_mm', 'Length_mm', 'OD_mm'))
           for r in read(HERE/'Splices.csv')}
TAPS = ('S1', 'S2', 'S3', 'S4', 'S7', 'S8')


@dataclass(frozen=True)
class Window:
    pin: str
    start: float
    width: float


@dataclass(frozen=True)
class Piece:
    mark: str
    group: str
    stock: object
    a: End
    b: End
    core: object   # Axis of free jacket including any in-line strip window
    window: Window = None

    @property
    def cut(self):
        return self.a.debit+self.core.l+self.b.debit

    @property
    def color(self):
        if self.stock == FAN:
            return ['Red', 'Black', 'Yellow', 'Brown'][int(self.a.pin[-1])-1]
        if self.stock == F20:
            return 'Black'
        if self.stock.awg <= 14:
            return 'Black' if self.group in ('JBAT_N', 'P2') else 'Red'
        if self.mark.startswith('RH'):
            return 'White' if self.mark.endswith('_1') else 'Blue'
        if self.group in ('CANH', 'CLK_P_A', 'CLK_P_B', 'TX_Y'):
            return 'Orange'
        if self.group in ('CANL', 'CLK_N_A', 'CLK_N_B', 'TX_Z'):
            return 'Blue'
        if self.group.startswith('INTERLOCK'):
            return 'Yellow'
        if self.group in ('PANEL_N', 'START_RETURN', 'N_COM', 'P_COM', 'AIR_N', 'LOAD_RET',
                          'ARF_METAL', 'CLK_R_B') or 'GND' in self.group:
            return 'Black'
        return 'White'

    @property
    def purchase(self):
        if self.stock in (FAN, F20):
            return 'Integral'
        return 'Alpha '+self.stock.sku+' '+self.color

    def check(self):
        Run(self.mark, self.group, self.stock, self.a, self.b).check(self.core)
        if self.window:
            w = self.window
            assert w.width > 0. and 0. < w.start < w.start+w.width < self.core.l
            bar = self.core.cut(w.start, w.start+w.width)
            assert len(bar.elements) == 1 and not bar.radii
        if self.stock == F20:
            assert (self.a.method, self.b.method).count('F20') == 1
            assert self.cut+7. < 140., (self.mark, self.cut)
        if self.stock == FAN:
            assert self.a.method == 'FAN' and self.cut < 320.
        for end in (self.a, self.b):
            if end.method in ('PIN', 'SOCKET'):
                assert self.stock == WIRE[24]
            if end.method == 'STOP':
                assert self.stock == WIRE[22] and self.stock.metal > .53


def plans():
    routes = json.loads((HERE/'Routes.json').read_text())
    runs = list(all_wires())
    assert len(runs) == len({r.mark for r in runs})
    assert {r.mark for r in runs if not r.fixed} == set(routes)
    for f in runs:
        axis = f.shape(routes)
        f.check(axis)
        yield f, axis


def splice_form(p, d, side, stock_a, stock_b):
    """Symmetric bare offsets with a 4 mm parallel overlap.

    The two ends approach from opposite directions. Each unbent jacket
    stops the same axial distance from the centre of the lap.
    """
    offset = (stock_a.metal+stock_b.metal)*.25+.04
    r = 1.40
    a = np.arccos(1.-offset/(2.*r))
    reach = 2.*r*np.sin(a)
    start = p-(2.+reach+.30)*d
    return shift(Axis(start, d).line(.30), side, r, offset).line(4.)


def splice_data(f, axis):
    where, span, diameter = SPLICES[f.mark]
    seat = axis.cut(where-span/2-.1, where+span/2+.1)
    assert len(seat.elements) == 1 and not seat.radii, f.mark
    e, = seat.elements
    p, t = e.at(e.l/2), e.t
    side = unit(np.cross(t, Z if abs(t @ Z) < .85 else Y))
    left = WIRE[22] if f.mark == 'LOCAL_NC' else F20
    a = splice_form(p, t, side, left, F20)
    b = splice_form(p, -t, -side, left, F20)
    assert abs((a.p-b.p) @ t - 4.) < 1.e-6
    return a, b, left, where


def split(f, axis):
    a, b, left, where = splice_data(f, axis)
    pin = 'Lap.'+f.mark
    ends = []
    for bare in (a, b):
        start = bare.elements[0]
        ends.append(End(pin, start.p, -start.t, 3., bare.l, 'LAP4'))
    dx = np.dot(ends[1].p-ends[0].p, ends[0].t)*-.5
    assert 3. < dx < 4.
    yield Piece(f.mark+'a', f.group, left, f.a, ends[0], axis.cut(0., where-dx))
    yield Piece(f.mark+'b', f.group, F20, ends[1], f.b, axis.cut(where+dx, axis.l))


def join_s7(vector):
    a, first = vector['S7A']
    b, second = vector['S7B']
    path = Axis(a.a.p, a.a.t)
    for e in first.elements:
        path.plus(e)
    start = path.l
    path.line(12.)
    for e in second.elements:
        path.plus(e)
    assert abs(path.l - (first.l + second.l + 12.)) < .0001
    return Piece('S7', a.group, a.stock, a.a, b.b, path, Window('S7.Tap', start+3.8, 7.2))


def inline(f, axis):
    if f.mark in TAPS:
        centre = axis.elements[3]
        start = sum(e.l for e in axis.elements[:3]) + 61.50-centre.p[0]
        assert centre.t @ X > .999
        return Window(f.mark+'.Tap', start, 7.25)
    if f.mark.startswith('BUS'):
        centre = axis.elements[3]
        start = sum(e.l for e in axis.elements[:3]) + 57.75-centre.p[0]
        assert centre.t @ X > .999
        return Window('W9601.'+f.group, start, 10.50)
    if f.mark == 'W9603':
        # Negative test takeoff on the unbroken last vertical.
        assert axis.elements[-1].l > 13.
        return Window('J104.2', axis.l-10.50, 5.00)


def cuts(vector):
    for mark, (f, axis) in vector.items():
        if mark == 'S7A':
            yield join_s7(vector)
        elif mark == 'S7B':
            continue
        elif mark in SPLICES:
            yield from split(f, axis)
        else:
            yield Piece(mark, f.group, f.stock, f.a, f.b, axis, inline(f, axis))


def bare_end(piece, end, vector):
    """Bare conductor from its tip toward the jacket, or the reverse for a splice."""
    p, d, method = end.p, end.t, end.method
    if not end.strip:
        return None
    if method == 'LAP4':
        return splice_data(*vector[piece.mark[:-1]])[int(piece.mark.endswith('b'))]
    if method == 'SPLIT':
        toward = X if piece.mark == 'S7T' else -Y if piece.mark == 'S8T' else Y
        return signal_lap(p, -d, toward)
    if method == 'EYE':
        return lug(end.pin)
    if method == 'SIDE':
        return side_exit(end.pin)
    if method in ('RISE', 'RAMP', 'LAP', 'POST'):
        return dict(RISE=rise, RAMP=ramp, LAP=lap, POST=lap)[method](end.pin, piece.stock)
    return Axis(p-end.debit*d, d).line(end.strip)


def connectivity(items):
    """Trace actual piece ends and mid-strips. Break every device contact."""
    graph = defaultdict(set)
    names = Counter()
    for f in items:
        ends = [f.a.pin, f.b.pin] + ([f.window.pin] if f.window else [])
        names.update(ends)
        for pin in ends:
            graph[pin].update(ends)
    # Seven separate solder stations on the one Wet strip.
    joins = {'Wet.'+str(i+1) for i in range(7)}
    for pin in joins:
        assert names[pin] == 1
        graph[pin].update(joins)
    assert not (NET.keys()-names.keys())
    assert all(names[pin] == (2 if pin in ('J104.1', 'W9601.P1', 'W9601.P2') else 1) for pin in NET)
    for n in TAPS:
        assert names[n+'.Tap'] == 2
    for k in ('W9601.P1', 'W9601.P2'):
        assert names[k] == 2
    for k in SPLICES:
        assert names['Lap.'+k] == 2
    seen = set()
    groups = {}
    for k in sorted(graph):
        if k in seen:
            continue
        open_pins = [k]
        reached = set()
        while open_pins:
            old = open_pins.pop()
            reached.add(old)
            open_pins.extend(graph[old] - reached)
        seen.update(reached)
        field = reached & NET.keys()
        assert field, reached
        group = NET[min(field)]
        assert NETS[group] == field and group not in groups, (group, field)
        groups[group] = reached
    assert groups.keys() == NETS.keys()
    for f in items:
        assert {f.a.pin, f.b.pin} <= groups[f.group]
    return names, groups


def prepare():
    vector = {f.mark: (f, a) for f, a in plans()}
    material = {p.mark: p for p in cuts(vector)}
    assert len(material) == len(vector) - 1 + len(SPLICES)
    for p in material.values():
        p.check()
        for e in (p.a, p.b):
            bare = bare_end(p, e, vector)
            if bare:
                assert abs(bare.l - e.strip) < 1.e-6
                a = bare.elements[0]
                if e.method in ('SPLIT', 'LAP4'):
                    assert length(a.p-e.p) < 1.e-5 and length(a.t+e.t) < 1.e-6
                else:
                    assert length(bare.p-e.p+e.inside*e.t) < 1.e-5 and length(bare.t-e.t) < 1.e-6
    _, components = connectivity(material.values())
    return vector, material, components


if __name__ == '__main__':
    vector, material, components = prepare()
    print(len(vector), 'route sections', len(material), 'cuts', len(components), 'isolated groups')
