"""Check the ordered harness exchange against each stationary and boundary solid."""
from collections import Counter
import sys
from terminals import HERE, read
from occupation import Obstacle, Search, objects
from wireforms import forms
from pieces import prepare
from kitstep import LIST, STEP, loaded, digest, BOX
from fixtures import BEFORE, write
from solid import block, bounds, positive_overlap, union, cyl, Y
import numpy as np
from paircheck import review, controls


def encloses(a, b, eps=1.e-5):
    return all(x <= y+eps and u >= v-eps for x, y, u, v in zip(a, b, a[3:], b[3:]))


def compare(a, b):
    gap = a.body.distToShape(b.body)[0]
    vol = 0.
    # Surface distance alone cannot detect a wholly enclosed solid.
    if positive_overlap(a.extent, b.extent):
        if gap < 1.e-5 or encloses(a.extent, b.extent) or encloses(b.extent, a.extent):
            vol = abs(a.body.common(b.body).Volume)
        elif len(b.body.Solids) != 1:
            for solid in b.body.Solids:
                ext = bounds(solid)
                if encloses(a.extent, ext) or encloses(ext, a.extent):
                    vol += abs(a.body.common(solid).Volume)
    return gap, vol


def adverse():
    controls()
    a = Obstacle('Adverse', 'Inner', block(1., 2., 3., 3., 4., 7.))
    b = Obstacle('Adverse', 'Outer', block(0., 0., 0., 9., 9., 9.))
    assert abs(compare(a, b)[1]-16.) < 1.e-5
    c = Obstacle('Adverse', 'Crossing', block(2.9, 1., 4., 4.6, 6., 5.))
    assert abs(compare(a, c)[1]-.2) < 1.e-5


def pairs(assembly, environment, margin):
    details = {k: Obstacle('Harness', k, obj) for k, obj in assembly.items()}
    plans, material, _ = prepare()
    wires = {w.name: w for w in forms(material, plans)}
    env = Search(environment)
    rest = Search(v for k, v in details.items() if k not in wires)
    groups = {}
    for k, q in wires.items():
        body = details[k]
        groups.setdefault(q.piece, []).append(body)
        for candidates in (env, rest):
            for target in candidates.tube(q, margin):
                yield body, target
    # Exact checks within a cut include both butt ends of each sleeve/jacket.
    for entries in groups.values():
        for pos, a in enumerate(entries):
            for b in entries[:pos]:
                if positive_overlap(a.extent, b.extent, -margin):
                    yield a, b
    # Independent conservative all-piece chord screen precedes OCC.
    for w, v, floor in review(list(wires.values()), margin):
        assert floor > 0., (w.name, v.name, floor)
        yield details[w.name], details[v.name]
    for a in rest.items:
        for b in rest.near(a.body, margin):
            if a.name < b.name:
                yield a, b
        for b in env.near(a.body, margin):
            yield a, b


def transfer(assembly, environment):
    """Probe both sides of each intended attachment, including the host material."""
    lookup = {e.key: e for e in environment}
    for row in read(HERE/'Transfer.csv'):
        v = row['Direction']
        idx = 'XYZ'.index(v[-1])
        size = .01
        delta = size*np.eye(3)[idx]*(1. if v[0] == '+' else -1.)
        a, b = (np.array([float(row[c+n]) for c in 'XYZ']) for n in '01')
        assert b[idx] == a[idx]
        target = np.prod(np.delete(b-a, idx))
        assert target > 0.
        host = lookup[row['Host']].body
        bed = assembly[row['Anchor']]
        one = block(*map(float, a), *map(float, b+delta))
        two = block(*map(float, a), *map(float, b-delta))
        coverage = host.common(one).Volume/size
        actual = bed.common(two).Volume/size
        print(row['Anchor'], 'target', round(target, 4), 'host', round(coverage, 4),
              'seat', round(actual, 4), flush=True)
        assert min(coverage, actual) > target*.99999, row['Anchor']


def shoulders(assembly, environment, save=False):
    """Retain the first result and test the two proposed integral resin shoulders."""
    old, = [o for o in environment if o.key == 'Station/RT1401']
    shape = union(old.body, *[cyl(.82, (x, 9.90, 48.), 1.10*Y) for x in (62., 64.54)])
    shape.check(True)
    assert len(shape.Solids) == 1 and shape.Volume > old.body.Volume
    new = Obstacle('Trial', 'RT1401', shape)
    # The ordered STEP replay already checks each extent to 0.0001 mm.
    nearby = [r['Instance'] for r in read(LIST)
              if positive_overlap(new.extent, tuple(float(r[c]) for c in BOX), -.301)]
    near = Search([o for o in environment if o is not old] +
                  [Obstacle('Harness', k, assembly[k]) for k in nearby])
    hits = set()
    for obj in near.near(shape, .30):
        gap, volume = compare(new, obj)
        assert volume <= .00001, obj.key
        if gap < .00001:
            hits.add(obj.key)
    assert hits == {'Station/InletClip', 'Harness/AIR_T_Tail', 'Harness/AIR_N_Tail'}, hits
    table = []
    for key, x in (('AIR_T_Tail', 62.), ('AIR_N_Tail', 64.54)):
        before = old.body.distToShape(assembly[key])[0]
        after = shape.distToShape(assembly[key])[0]
        assert .06382 < before < .06383 and after < .00001
        table.append(['77bcf27', 'RT1401', key, x, 9.90, 48., '+Y', .82, 1.10,
                      round(old.body.Volume, 6), round(shape.Volume, 6),
                      round(before, 6), round(after, 6), 'OPEN'])
    if save:
        write('Shoulders.csv', ['Station', 'Host', 'Lead', 'X', 'Y', 'Z', 'Axis', 'OD_mm',
              'Length_mm', 'Old_mm3', 'Trial_mm3', 'OldGap_mm', 'TrialGap_mm', 'State'], table)
    else:
        assert [list(r.values()) for r in read(HERE/'Shoulders.csv')] == [
            list(map(str, row)) for row in table]
    print('Two RT1401 shoulder gaps retained and trial exits verified.')


def static(assembly, environment, margin=.30, save=False):
    adverse()
    transfer(assembly, environment)
    shoulders(assembly, environment, save)
    terms = {r['Instance']: r for r in read(LIST)}
    assert terms.keys() == assembly.keys()
    inventory = sorted(pairs(assembly, environment, margin), key=lambda p: (p[0].key, p[1].key))
    assert len(inventory) == len({(a.key, b.key) for a, b in inventory})
    print(len(assembly), 'loom solids', len(environment), 'occupied entries',
          len(inventory), 'candidate pairs', flush=True)
    counts = Counter()
    near = []
    bad = []
    for i, (a, b) in enumerate(inventory):
        if i % 500 == 0:
            print(i, a.name, b.key, flush=True)
        gap, overlap = compare(a, b)
        if gap < margin or overlap > 1.e-5:
            hit = [a.name, b.scope, b.name, round(gap, 6), round(overlap, 7)]
            near.append(hit)
            if gap <= 1.e-5:
                counts[b.scope] += 1
            if overlap > 1.e-5:
                bad.append(hit)
                print('Overlap', hit, flush=True)
    print(len(near), 'near or touching. Face contacts', counts, flush=True)
    assert not bad, len(bad)
    if save:
        write('Static.csv', ['Loom', 'Owner', 'Target', 'SurfaceGap_mm', 'Common_mm3'], near)
        write('StaticInputs.csv',
              ['InstalledStation', 'LoomStepSHA256', 'StationStepSHA256BeforeOverlay',
               'Entries', 'Solids', 'Margin_mm', 'Candidates', 'Reported', 'State'],
              [['1', digest(STEP.read_bytes()), BEFORE, len(environment), len(assembly),
                margin, len(inventory), len(near), 'HOLD']])
    else:
        receipt, = read(HERE/'StaticInputs.csv')
        assert receipt['LoomStepSHA256'] == digest(STEP.read_bytes())
        assert receipt['StationStepSHA256BeforeOverlay'] == BEFORE
        assert float(receipt['Margin_mm']) == margin
        assert [int(receipt[k]) for k in ('Entries', 'Solids', 'Candidates', 'Reported')] == [
            len(environment), len(assembly), len(inventory), len(near)]
        expected = read(HERE/'Static.csv')
        assert len(near) == len(expected)
        for row, previous in zip(near, expected, strict=True):
            assert list(previous.values())[:3] == row[:3]
            assert abs(float(previous['SurfaceGap_mm'])-row[3]) < 1.e-5
    return near


if __name__ == '__main__':
    assert sys.argv[1:] in ([], ['--write'])
    static(loaded(), list(objects()), save=bool(sys.argv[1:]))
