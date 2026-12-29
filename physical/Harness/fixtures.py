"""Read Station directly. Retain the failed 77bcf27 fuse-port tests in isolation."""
import csv
import hashlib
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
from terminals import HERE, ST, WIRE, read
from tubes import Part, V
from solid import Y, bore, bounds, cyl, ring, union

EX = ST / 'Exchange'
STAMP = '8c41791eb2611b7233264098a027ce2259be2f8e689ba68baeb1a3d56d2a0c5c'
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


def previous(st):
    # The old lower-port wall was 1.40 thick at Z67. Reconstruct that port
    # for the two adverse tests only. It is never merged into the fit model.
    old = dict(st)
    for ref, x in (('501', 26.50), ('1101', 51.50)):
        fill = cyl(3.90, (x, 62.30, 65.55), 1.40*Y)
        old[ref+'Pod'] = bore(union(st[ref+'Pod'], fill), cyl(3.90, (x, 62.1, 67.), 2.1*Y))
        old[ref+'Sleeve0'] = ring(3.90, 3.10, V(x, 62.2, 67.), 1.5*Y)
    return old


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


def station():
    digest, st = load('Station')
    assert digest == STAMP, 'Reconcile Station changes against the installed loom'
    requested = {k for r in read(HERE/'StationChanges.csv') for k in r['Instance'].split()}
    trial = read(HERE/'Trial.csv')
    assert len(trial) == len(requested) == 14
    assert {r['Instance'] for r in trial} == requested
    for row in trial:
        key = row['Instance']
        item = st[key]
        assert row['StationStepSHA256'] == BEFORE
        corners = tuple(float(row[c+i+'_mm']) for i in ('0', '1') for c in 'XYZ')
        assert max(abs(x-y) for x, y in zip(bounds(item), corners)) < .0001, key
        assert len(item.Solids) == 1 and abs(item.Volume-float(row['After_mm3'])) < .0001, key
    return st


def check():
    st = station()
    old = previous(st)
    for row in read(HERE/'Trial.csv'):
        key = row['Instance']
        if key.endswith(('Pod', 'Sleeve0')):
            assert abs(old[key].Volume-float(row['Before_mm3'])) < .0001, key
    assert [list(r.values()) for r in read(HERE/'Adverse.csv')] == [
        list(map(str, row)) for row in adverse(old, st)]
    print(len(st), 'direct station entries, 14 revised fixtures, 12 fuse-port controls.')


if __name__ == '__main__':
    check()
