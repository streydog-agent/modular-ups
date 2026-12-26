"""Regenerate the offline power studies without modifying their inputs."""
import csv
import importlib.util
import io
import math
import os
from pathlib import Path
import sys

os.environ['OPENBLAS_NUM_THREADS'] = '1'
ROOT = Path(__file__).resolve().parents[2]
STUDIES = ROOT / 'studies'
LIMITS = ROOT / 'consolidation/limits'
sys.path[:0] = [str(LIMITS / 'reservoir'), str(LIMITS)]
CASES = {
    'shunt-interfaces': 'shunts',
    'local-ovp': 'protection',
    'reservoir-ripple': 'ripple',
    'outer-loop': 'loop',
    'loss-timing': 'timing',
    'coupled-validation': 'chain',
    'winding': 'magnet',
    'boost-stage': 'boost',
    'current-envelope': 'profile',
    'trip-accuracy': 'accuracy',
    'input-protection': 'front',
    'branch-interruption': 'branch',
    'bank-states': 'storage',
    'thermal-design': 'heat'
}


def read(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


def cell(value):
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(value)
        return round(float(value), 7) or 0
    return value


def save(path, rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, list(rows[0]) + ['release'], lineterminator='\n')
    writer.writeheader()
    for row in rows:
        assert row.keys() == rows[0].keys(), path
        writer.writerow({k: cell(v) for k, v in row.items()} | {'release': 'HOLD'})
    emit(path, stream.getvalue())
    print(f'{path.relative_to(STUDIES)}   {len(rows)} rows', flush=True)


def emit(path, text):
    if '--check' in sys.argv:
        if text != path.read_text():
            raise ValueError(f'Out of date {path}')
    else:
        path.write_text(text)


if __name__ == '__main__':
    assert __debug__, 'Run without -O to preserve assertions'
    sys.modules['run'] = sys.modules['__main__']
    targets = sys.argv[1:]
    if '--check' in targets:
        targets.remove('--check')
    for name in targets or CASES:
        m = CASES[name]
        module(m, STUDIES/name/(m + '.py')).study()
    print('Power studies passed their numerical checks. Offline only. HOLD.')
