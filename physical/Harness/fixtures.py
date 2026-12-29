"""Identify, overlay and cross-check the provisional mechanical changes.

The station STEP remains owned by Station. All substitutions here are local
to the fit model. Dimensions in mm in the station frame.
"""
import csv
import hashlib
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
from terminals import HERE, ST, WIRE, FAN, read
from tubes import s, Part, V, vector, sweep
from solid import X, Y, Z, block, bore, bounds, cyl, ring, union

EX = ST / 'Exchange'
BEFORE = '1bbeef44b924b7a98d8585ffcbf91018b3d0e07b6a0ab3a13d94754b19e8525e'


def load(name):
    """Match body index, publication checksum, volume and extents before use."""
    row, = [r for r in read(EX/'Envelopes.csv') if r['Component'] == name]
    data = (EX/row['Path']).read_bytes()
    assert row['SHA256'] == hashlib.sha256(data).hexdigest()
    if row['Path'].endswith('.gz'):
        data = gzip.decompress(data)
    with TemporaryDirectory() as folder:
        file = Path(folder)/'segment.step'
        file.write_bytes(data)
        model = Part.read(str(file))
    records = [r for r in read(EX/'StationParts.csv') if r['Assembly'] == name]
    assert len(records) == int(row['Entries'])
    result = {}
    for obj, r in zip(model.childShapes(), records, strict=True):
        key = r['Instance']
        assert key not in result, key
        assert len(obj.Solids) == int(r['Solids']), key
        assert abs(obj.Volume-float(r['Volume_mm3'])) < .01, key
        corners = tuple(float(r[c+i+'_mm']) for i in ('0', '1') for c in 'XYZ')
        assert max(abs(x-y) for x, y in zip(bounds(obj), corners)) < .0002, key
        result[key] = obj
    return row['SHA256'], result


def overlay(st):
    """Installed maximum jacket. No inference of pressure, pull or free ID."""
    for ref, x in zip(('501', '1101'), (26.50, 51.50)):
        pod = st[ref+'Pod']
        # Fill only the aft wall and then move one 3.90 port down 1.45.
        plug = cyl(3.90, (x, 62.30, 67.), 1.40*Y)
        fix = bore(union(pod, plug), cyl(3.90, (x, 62.1, 65.55), 2.1*Y))
        assert abs(fix.Volume - pod.Volume) < .001
        yield ref+'Pod', fix
        for i, z in enumerate((65.55, 77.50)):
            yield ref+'Sleeve'+str(i), ring(3.90, WIRE[14].od, V(x, 62.2, z), 1.5*Y)
    for i, (x, y) in enumerate(((114.15, 86.70), (109.80, 92.20))):
        tube = ring(4.90, WIRE[10].od, V(x, y, 35.85), 9.15*Z)
        for j, sign in enumerate((-1, 1)):
            half = block(x, y-3., 35.6, x+3.*sign, y+3., 45.2)
            yield 'Force'+str(i)+'Bush'+str(j), tube.common(half).removeSplitter()
    cuts = [cyl(WIRE[int(r['AWG'])].od, (4.30, float(r['Y']), 25.8), 12.4*Z)
            for r in read(ST/'Comb.csv')]
    for k, a, b in (('L', 2.2, 4.3), ('R', 4.3, 6.4)):
        yield 'Comb'+k, bore(block(a, 53.15, 26., b, 140.85, 38.), *cuts)
    for key, sign in (('FanClipA', -1.), ('FanClipB', 1.)):
        pad = block(85., 198.+sign*.65, 17.55, 90., 198.+sign*.5*FAN.od, 23.05)
        yield key, union(st[key], pad)


def revised(st):
    items = dict(overlay(st))
    assert set(items) == {k for r in read(HERE/'StationChanges.csv') for k in r['Instance'].split()}
    for k, q in items.items():
        assert len(q.Solids) == 1 and q.Volume > 0., k
        q.check(True)
    return items


def adverse(st, alt):
    """Two actual clashes and a positive gap. Neither holder moves."""
    for ref, x, pin in (('501', 26.50, '1'), ('1101', 51.50, '2')):
        tab = st['FH'+ref+'_term'+pin]
        wrong = cyl(WIRE[14].metal, (x, 56.40, 67.), 5.8*Y)
        right = cyl(WIRE[14].metal, (x, 56.40, 65.55), 5.8*Y)
        hose = cyl(WIRE[14].od, (x, 62.20, 65.55), 2.0*Y)
        for kind, a, b, clash in [
            ('Strip at old Z vs tab', wrong, tab, True),
            ('Lower strip vs tab before solder', right, tab, False),
            ('Lower jacket vs old pod', hose, st[ref+'Pod'], True),
            ('Lower jacket vs old sleeve', hose, st[ref+'Sleeve0'], True),
            ('Lower jacket vs revised pod', hose, alt[ref+'Pod'], False),
            ('Lower jacket vs revised sleeve', hose, alt[ref+'Sleeve0'], False)
        ]:
            overlap = abs(a.common(b).Volume)
            gap = a.distToShape(b)[0]
            assert overlap > .1 if clash else overlap < .00001, (ref, kind, overlap)
            if kind.startswith('Lower strip'):
                assert abs(gap-(66.60-65.55-.5*WIRE[14].metal)) < 1.e-5
            yield ['FH'+ref+'.'+pin, kind, round(gap, 5), round(overlap, 5),
                   'Reject' if clash else 'Trial']


def write(output, header, rows):
    with (HERE/output).open('w', newline='', encoding='utf-8') as file:
        out = csv.writer(file, lineterminator='\n')
        out.writerow(header)
        out.writerows(rows)


def check():
    digest, st = load('Station')
    assert digest == BEFORE, 'Reconcile StationChanges.csv with the new publication'
    alt = revised(st)
    write('Adverse.csv', ['Terminal', 'Test', 'Gap_mm', 'Intersection_mm3', 'Disposition'],
          adverse(st, alt))
    write('Trial.csv', ['StationStepSHA256', 'Instance', 'Before_mm3', 'After_mm3',
                        'X0_mm', 'Y0_mm', 'Z0_mm', 'X1_mm', 'Y1_mm', 'Z1_mm'],
          [[digest, k, round(st[k].Volume, 5), round(v.Volume, 5),
            *[round(f, 5) for f in bounds(v)]] for k, v in alt.items()])
    print('Identified', len(st), 'station entries. Trial overlay', len(alt), 'entries.')


if __name__ == '__main__':
    check()
