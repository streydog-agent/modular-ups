"""Indexed piece definitions and three constrained forms, in station coordinates."""
from dataclasses import dataclass
from math import pi, acos
from terminals import *
from preparations import End, prepared
from forming import Axis, form, length


@dataclass(frozen=True)
class Run:
    mark: str
    group: str
    stock: Stock
    a: End
    b: End
    fixed: object = None

    def shape(self, paths):
        return self.fixed or form(self.a, self.b, paths[self.mark])

    def check(self, path):
        start, end = path.elements[0], path.elements[-1]
        for point, tangent, e in ((start.p, start.t, self.a), (path.p, -path.t, self.b)):
            assert length(point-e.p) < 1.e-5, (self.mark, point, e)
            assert length(tangent-e.t) < 1.e-5, (self.mark, tangent, e)
        assert start.l >= self.a.straight-1.e-4 and end.l >= self.b.straight-1.e-4
        for i, r in enumerate(path.radii):
            # All following arcs are also checked at the actual splice position.
            bound = WIRE[22].min_rad if self.mark == 'LOCAL_NC' and i == 0 else self.stock.min_rad
            assert r >= bound, (self.mark, r, bound)


def run(mark, group, stock, a, b, fixed=None):
    if isinstance(stock, int):
        stock = WIRE[stock]
    aa, bb = [prepared(k, stock) if isinstance(k, str) else k for k in (a, b)]
    for end in (aa, bb):
        assert NET.get(end.pin, group) == group, (end.pin, group)
    result = Run(mark, group, stock, aa, bb, fixed(aa, bb) if fixed else None)
    if fixed:
        result.check(result.fixed)
    return result


def board(a, b):
    """Two 90° turns, pressure between Z26 and 38."""
    r = 12.50
    x = 4.30+r
    axis = Axis(a.p, a.t).line(a.p[0]-x).arc(Z, r, pi/2)
    axis.line(b.p[2]-a.p[2]-2*r).arc(X, r, pi/2).line(b.p[0]-x)
    return axis


def shift(axis, normal, radius, amount):
    angle = acos(1.-amount/(2*radius))
    initial = axis.t.copy()
    axis.arc(normal, radius, angle)
    toward = initial - (initial @ axis.t)*axis.t
    axis.arc(toward, radius, angle)
    return axis


def boot(a, b):
    """Free core. The two axes pass X1011/12 without a splice."""
    name = 'X1011' if a.pin == 'JBAT2.1' else 'X1012'
    grip, = [r for r in read(ST/'Boot.csv') if r['Point'] == name]
    i = np.array([float(grip[k]) for k in 'xyz'])
    delta = i[1]-a.p[1]
    axis = Axis(a.p, a.t).line(1.40)
    # R24 on the small offset left just 0.150 between unlike bend planes.
    shift(axis, np.sign(delta)*Y, 20.40, abs(delta))
    axis.line((i[0]-axis.p[0]-24.*(1.-W[0]))/U[0]).arc(-W, 24., 5*pi/12.)
    assert length(axis.p[:2]-i[:2]) < .0001
    assert axis.p[2] > 45. > i[2] > 35.85 > b.p[2]+23.
    axis.line(axis.p[2]-b.p[2]-23.).arc(-Y, 23., pi/2.)
    axis.line(axis.p[1]-b.p[1])
    return axis


def through(a, b):
    """Continuous 10 AWG copper through the tee. An arch at each end for float."""
    axis = Axis(a.p, a.t).line(6.)
    shift(axis, Z, 24., 2.50)
    axis.line(126.-2.*axis.p[0])
    shift(axis, -Z, 24., 2.50)
    return axis.line(6.)


def basic():
    side = read(ST/'Comb.csv')
    assert len(side) == 31
    for q, row in zip(side, read(HERE.parent/'Power'/'Pairs.csv'), strict=True):
        a, b = 'Power.'+row['Power'], 'Control.'+row['Control']
        assert (row['Index'], row['Power'], row['Control']) == (q['Index'], q['Power'], q['Control'])
        stock = WIRE[int(q['AWG'])]
        assert stock.od <= float(q['OD_limit'])
        assert int(OLDER[NET[a]]['AWG']) == stock.awg
        wire = run('B'+q['Index'], NET[a], stock, a, b, board)
        leg = wire.fixed.elements[2]
        assert length(leg.p[:2]-np.array((float(q['X_vertical']), float(q['Y'])))) < .0001
        assert leg.p[2] < 26. and leg.p[2]+leg.l > 38.
        yield wire
    yield run('BATP', 'JBAT_P', 10, 'JBAT2.1', 'Power.J7840.1', boot)
    yield run('BATN', 'JBAT_N', 10, 'JBAT2.2', 'Power.J7841.1', boot)
    for n in ('P1', 'P2'):
        yield run('BUS'+n[-1], n, 10, 'JA9105.'+n, 'JB9105.'+n, through)


if __name__ == '__main__':
    for f in basic():
        print(f.mark, round(f.fixed.l, 3), round(f.fixed.l+f.a.debit+f.b.debit, 3))
