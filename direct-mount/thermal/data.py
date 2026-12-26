"""Deterministic CSV reports for offline engineering comparisons."""
import csv
import os
from pathlib import Path
import sys

os.environ['OPENBLAS_NUM_THREADS'] = '1'
D = Path(__file__).resolve().parent
MECH = D.parent / 'mechanical'
POWER = D.parent / 'kicad/Power/Power.kicad_pcb'
DP1 = D.parents[1] / 'dual-phase'
sys.path.insert(0, str(DP1 / 'analysis'))


def read(path):
    with (D / path).open() as stream:
        return list(csv.DictReader(stream))


def save(name, rows):
    assert __debug__ and sys.argv[1:] in ([], ['--write'])
    rows = list(rows)
    keys = list(rows[0])
    assert all(list(p) == keys for p in rows)

    def cell(x):
        if isinstance(x, float):
            return str(round(x, 6))
        return str(x)

    data = [keys + ['release']]
    for p in rows:
        data.append([cell(p[k]) for k in keys] + ['HOLD'])
    dest = D / (name + '.csv')
    if '--write' in sys.argv:
        with dest.open('w') as stream:
            csv.writer(stream, lineterminator='\n').writerows(data)
    with dest.open() as stream:
        saved = list(csv.reader(stream))
    assert len(saved) == len(data), (name, len(data), len(saved))
    for i, (a, b) in enumerate(zip(data, saved)):
        assert a == b, (name, i, a, b)
    print(f'{name}   {len(rows)} records   HOLD', flush=True)
