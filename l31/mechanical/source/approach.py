"""Check nominal axial translations of the Rev D compact source dock, in mm.

Run with PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -B source/approach.py
from the chain directory. Proxies are rigid, with parked latch envelopes and
compressed seals. The checks deliberately make no statement about rated fit.
"""
from pathlib import Path
import csv

from base import Assembly, V
import dock
import head


OFFSETS = (16.0, 8.0, 7.5, 5.0, 3.25, 2.0, 1.5, 1.0, 0.5, 0.0)
MIN_DEPTH = 1e-6
MAX_INTERSECTION = 1e-5


def _parts(name, generate):
    collection = Assembly()
    generate(collection)
    _, violations = collection.check()
    if violations:
        raise ValueError((name, violations))
    return [(label, shape, shape.optimalBoundingBox(False, False))
            for _, label, _, shape in collection.items]


def _head(a):
    head.head(a)
    dock.right(a, 'Head')


def _depth(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)


def _opposing_pairs(left, right, pitch):
    # Only axial displacement varies. Retain every pair whose Y and Z projections
    # overlap and whose X ranges can meet at some nonnegative opening.
    for key, shape, a in left:
        for tag, other, b in right:
            if a.XMax < b.XMin + pitch:
                continue
            if min(_depth(a.YMin, a.YMax, b.YMin, b.YMax),
                   _depth(a.ZMin, a.ZMax, b.ZMin, b.ZMax)) < MIN_DEPTH:
                continue
            yield key, shape, a, tag, other, b


def _measure(pair, left, right, pitch):
    pairs = list(_opposing_pairs(left, right, pitch))
    for gap in OFFSETS:
        dx = pitch + gap
        trials, volumes = 0, []
        for name_a, a, box_a, name_b, b, box_b in pairs:
            if _depth(box_a.XMin, box_a.XMax, box_b.XMin+dx, box_b.XMax+dx) < MIN_DEPTH:
                continue
            shifted = b.copy()
            shifted.translate(V(dx, 0, 0))
            volume = abs(a.common(shifted).Volume)
            trials += 1
            volumes.append(volume)
            if volume > MAX_INTERSECTION:
                raise ValueError((pair, gap, name_a, name_b, volume))
        yield pair, gap, trials, round(sum(volumes), 7)


def main():
    controller = _parts('Head', _head)
    module = _parts('Source', lambda a: dock.source(a, 1))
    tail = _parts('Tail', dock.tail)
    guard_a = _parts('CoverA', dock.cover_a)
    guard_b = _parts('CoverB', dock.cover_b)
    # Verify that the sleeve test is sensitive to a deliberately misplaced peg.
    # This simulated overlap is a harness self-check, never a permitted offset.
    peg = next(q for n, q, _ in controller if n == 'Asymmetric locating taper').copy()
    sleeve = next(q for n, q, _ in module if n == 'Dry guide socket')
    peg.translate(V(0, 1, 0))
    if abs(peg.common(sleeve).Volume) <= MAX_INTERSECTION:
        raise AssertionError('Misaligned guide was missed')
    tests = [
        ('Head J106 to J105A', controller, module, 0),
        ('J105B to J105A', module, module, dock.PITCH),
        ('J105B to J107', module, tail, dock.PITCH),
        ('Cover A to J105A', guard_a, module, 0),
        ('Head J106 to Cover B', controller, guard_b, 0),
    ]
    rows = [row for job in tests for row in _measure(*job)]
    path = Path(__file__).resolve().parents[1] / 'review' / 'dock_approach.csv'
    path.parent.mkdir(exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow(('interface', 'additional_opening_mm', 'candidate_pairs',
                         'total_common_volume_mm3'))
        writer.writerows(rows)
    print(f'{len(rows)} nominal poses, {sum(row[2] for row in rows)} candidate pairs, '
          f'maximum total common volume {max(row[3] for row in rows)} mm³')


if __name__ == '__main__':
    main()
