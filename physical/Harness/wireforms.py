"""Separate jacket and exposed metal volumes for a single actual station."""
from dataclasses import dataclass
from forming import Axis, length
from pieces import bare_end, prepare


@dataclass(frozen=True)
class Wireform:
    piece: str
    detail: str
    pin: str
    axis: Axis
    diameter: float

    @property
    def name(self):
        return self.piece+'_'+self.detail

    @property
    def bare(self):
        return self.detail in ('MetalA', 'MetalB', 'Takeoff')


def jacket(p, lo, hi):
    """Extend a jacket through its recessed contact entrances to the true strip edges."""
    path = p.core.cut(lo, hi)
    a = p.a.inside if lo == 0. else 0.
    b = p.b.inside if hi == p.core.l else 0.
    if a or b:
        t = path.elements[0].t
        result = Axis(path.elements[0].p-a*t, t)
        for i, e in enumerate(path.elements):
            extra = (a if i == 0 else 0.) + (b if i+1 == len(path.elements) else 0.)
            if extra:
                assert e.r == 0.
                result.line(e.l+extra)
            else:
                result.plus(e)
        assert abs(path.l+a+b-result.l) < .00001
        return result
    return path


def surfaces(p, plans):
    for e, suffix in ((p.a, 'A'), (p.b, 'B')):
        axis = bare_end(p, e, plans)
        if axis:
            yield Wireform(p.mark, 'Metal'+suffix, e.pin, axis, p.stock.metal)
    if not p.window:
        yield Wireform(p.mark, 'Jacket', '', jacket(p, 0., p.core.l), p.stock.od)
        return
    a, b = p.window.start, p.window.start+p.window.width
    yield Wireform(p.mark, 'JacketA', '', jacket(p, 0., a), p.stock.od)
    yield Wireform(p.mark, 'Takeoff', p.window.pin, p.core.cut(a, b), p.stock.metal)
    yield Wireform(p.mark, 'JacketB', '', jacket(p, b, p.core.l), p.stock.od)


def forms(pieces, plans):
    for p in pieces.values():
        records = list(surfaces(p, plans))
        assert abs(sum(r.axis.l for r in records)-p.cut) < .00001, p.mark
        yield from records
