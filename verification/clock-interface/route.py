"""Station clock routing trial in installed millimetres, with no third PCB."""
import csv
from itertools import product
from math import acos, ceil, cos, dist, floor, sin, tan
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH = ROOT / 'mechanical' / 'reports'
NETS = ('CLK5_ISO', 'CLK_A', 'CLK_B', 'CLK_R_ISO')
RADIUS = .50  # minimum centre-line fillet on formed/stamped gauge
STEP = .04    # bound missed distance on each curve by half sample spacing
OUTER = .30   # maximum insulated radius
DRIFT = .15   # relative to installed hardware per path


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def vector(a, b):
    return tuple(y-x for x, y in zip(a, b))


def offset(a, b, scale):
    return tuple(x+scale*y for x, y in zip(a, b))


def unit(a, b):
    return tuple(x/dist(a, b) for x in vector(a, b))


def rounded(wire):
    """Circular fillets tangent to adjacent lines. Return exact length and sampled points."""
    length, points = 0., [wire[0]]
    def straight(end):
        nonlocal length
        start = points[-1]
        size = dist(start, end)
        length += size
        steps = ceil(size/STEP)
        points.extend(offset(start, vector(start, end), i/steps) for i in range(1, steps+1))
    residue = 0
    for a, b, c in zip(wire, wire[1:], wire[2:]):
        d, e = unit(a, b), unit(b, c)
        q = sum(x*y for x, y in zip(d, e))
        angle = acos(q)
        trim = RADIUS*tan(angle/2)
        assert residue + trim < dist(a, b) and trim < dist(b, c)
        residue = trim
        normal = tuple((y-q*x)/sin(angle) for x, y in zip(d, e))
        start = offset(b, d, -trim)
        straight(start)
        steps = ceil(RADIUS*angle/STEP)
        length += RADIUS*angle
        for j in range(1, steps+1):
            t = angle*j/steps
            points.append(offset(offset(start, d, RADIUS*sin(t)), normal, RADIUS*(1-cos(t))))
        assert dist(points[-1], offset(b, e, trim)) < 1e-9
    straight(wire[-1])
    return length, points


def station():
    """Two opposed banks. Numbering follows the contacts, no mirror in Y or Z."""
    holes = {r['ref']+'.'+r['pin']: r for r in read(MECH/'StationHoles.csv')}
    for board, x, wall, start, turn, end in (
        ('J1801', 4., 5.25, 12., 35., 42.5),
        ('J1802', 82., 80.75, 74., 55., 49.5),
    ):
        for i, lane in enumerate((25.65, 23., 21.55, 20.1)):
            key = board+'.'+str(i+1)
            hole = holes[key]
            y, z = 39-4*i, 34.5+4*i
            assert (float(hole['x']), float(hole['y']), float(hole['width'])) == (end, y, .7)
            yield key, NETS[i], [(x,24.5,z),(wall,24.5,z),(wall,lane,z),(wall,lane,9.65),
                                 (start,lane,9.65),(turn,y,9.65),(end,y,9.65),(end,y,13.)]


def volume(path, key, boxes):
    # Exclude only the intentional cup termination, the serviced wall and
    # the ending pin. The transition inside S03 needs a new sealed moulding.
    side, i = ('A', 286) if key.startswith('J1801') else ('B', 290)
    exclude = {'MECH_Frame002' if side == 'A' else 'MECH_Frame003',
               f'J{side}_Clock', f'J{side}_C{key[-1]}', 'MECH_Control'+str(i+int(key[-1])-1)}
    lower = tuple(map(min, zip(*path)))
    upper = tuple(map(max, zip(*path)))
    best = (float('inf'), '')
    for name, a, b in boxes:
        if name in exclude:
            continue
        if any(x-u > 1.5 or l-y > 1.5 for x, y, l, u in zip(a, b, lower, upper)):
            continue
        # Euclidean distance to solid box. Even empty volume inside a box
        # counts as occupied, so this is conservative for all included parts.
        left, front, bottom = a
        right, back, top = b
        d2 = min(max(left-x, 0, x-right)**2 + max(front-y, 0, y-back)**2 +
                 max(bottom-z, 0, z-top)**2 for x, y, z in path)
        best = min(best, (d2**.5, name))
    d, nearest = best
    assert d > OUTER + DRIFT + STEP/2, (key, d, nearest)
    return nearest, d - OUTER - DRIFT - STEP/2


def routes():
    boxes = [(r['member'], *(tuple(float(r[c+i]) for c in 'xyz') for i in '01'))
             for r in read(MECH/'StationFit.csv')]
    assert len(boxes) >= 1000
    lengths, rows, points = {}, [], []
    grid = {}
    closest = float('inf')
    for key, net, wire in station():
        value, path = rounded(wire)
        nearest, margin = volume(path, key, boxes)
        lengths[key] = value
        for i, (x, y, z) in enumerate(wire):
            points.append([key, net, i, x, y, z, RADIUS if 0 < i < len(wire)-1 else 0])
        rows.append([key, net, round(value, 5), round(value * .017241 * (1+.00393*105)/.024, 4),
                     nearest, round(margin, 5)])
        # Search only within 2 mm. More distant pairs have >1 mm margin.
        for p in path:
            bin0 = [floor(v/2) for v in p]
            for cell in product(*(range(i-1, i+2) for i in bin0)):
                for q in grid.get(cell, ()):
                    closest = min(closest, dist(p, q))
        for p in path:
            grid.setdefault(tuple(floor(v/2) for v in p), []).append(p)
    margin = min(2., closest) - 2*(OUTER + DRIFT) - STEP
    assert margin > 0, margin
    return lengths, points, rows, margin


if __name__ == '__main__':
    print(routes()[2:])
