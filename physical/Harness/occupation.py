"""The occupied station and its mating surfaces, loaded from published geometry."""
from dataclasses import dataclass
import numpy as np
from terminals import read
from fixtures import BEFORE, EX, load, revised
from tubes import Part, V
from solid import X, bounds, shift, orient
import boards


@dataclass
class Obstacle:
    scope: str
    name: str
    body: object

    def __post_init__(self):
        self.extent = bounds(self.body)

    @property
    def key(self):
        return self.scope+'/'+self.name


def station():
    stamp, stock = load('Station')
    assert stamp == BEFORE, 'Reconcile mechanical changes with the latest native build'
    return stock | revised(stock)


def mates():
    # Superpose alternatives for clearance testing only. Use local station axes.
    poses = read(EX/'Poses.csv')
    for stem in ('Member', 'Pilot', 'VacantRole', 'EndRole', 'Disengaged', 'Engaged',
                 'Plug', 'InletGuard', 'Cap', 'Keylock', 'stationlock'):
        _, parts = load(stem)
        if stem == 'Plug':
            r = next(r for r in poses if r['Component'] == stem and r['Frame'] == 'Row')
            basis = [V([float(r[k+c]) for c in ('xyz' if k else 'XYZ')]) for k in ('', 'U', 'V', 'W')]
        for name, body in parts.items():
            if stem == 'Plug':
                body = orient(body, *basis)
            if stem in ('Cap', 'Keylock', 'stationlock'):
                if stem == 'stationlock':
                    yield Obstacle(stem+'A', name, body)
                body = shift(body, 126.*X)
            yield Obstacle(stem, name, body)
    for stem in ('Aguard', 'Aguardlock', 'Aguardrear', 'INV', 'INVlock', 'INVrear'):
        rows = [r for r in read(EX/'Parts.csv') if r['Assembly'] == stem]
        obj = Part.read(str(EX/(stem+'.step')))
        for r, part in zip(rows, obj.childShapes(), strict=True):
            assert abs(part.Volume-float(r['Volume_mm3'])) < .01, (stem, r['Instance'])
            yield Obstacle(stem, r['Instance'], part)


def objects(native=True, peripheral=True):
    for name, shape in station().items():
        item = Obstacle('Station', name, shape)
        yield item
        if peripheral and item.extent[0] < 0.:
            yield Obstacle('Right', name, shift(shape, 126.*X))
        if peripheral and item.extent[3] > 126.:
            yield Obstacle('Left', name, shift(shape, -126.*X))
    if peripheral:
        yield from mates()
    for model in (boards.board_budget('Power'), boards.board_budget('Control'), boards.critical()):
        for name, part in model.items.items():
            yield Obstacle('Budget', name, part.shape)
    if native:
        for board in ('Power', 'Control'):
            pcb = boards.native(board)
            for name, body in boards.native_groups(pcb, board):
                yield Obstacle('Native', name, body)


class Search:
    """Conservative broad phase against exact boxes of every source body."""
    def __init__(self, items):
        self.items = list(items)
        extents = np.array([o.extent for o in self.items])
        self.lo, self.hi = extents[:, :3], extents[:, 3:]

    def candidates(self, low, high, margin):
        return np.flatnonzero(np.all((self.lo <= high+margin) & (self.hi >= low-margin), axis=1))

    def near(self, body, margin=0.):
        box = np.array(bounds(body))
        for i in self.candidates(box[:3], box[3:], margin+.00001):
            yield self.items[i]

    def tube(self, wire, margin=0.):
        # Bound each arc by 2 µm sagittal error, then bound swept balls by
        # boxes. Long diagonals receive additional 1 mm subdivision.
        p = wire.axis.chords(sag=.002, step=1.)
        m = margin+wire.diameter*.5+.00201
        hit = self.candidates(p.min(axis=0), p.max(axis=0), m)
        left = np.minimum(p[1:], p[:-1])[:, None, :]
        right = np.maximum(p[1:], p[:-1])[:, None, :]
        active = np.any(np.all((left <= self.hi[hit]+m) & (right >= self.lo[hit]-m), axis=2), axis=0)
        for i in hit[active]:
            yield self.items[i]
