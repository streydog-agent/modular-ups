"""Deterministic table generators for non-operational engineering studies."""
from csv import DictWriter
from io import StringIO
from pathlib import Path


def row(**items):
    return {**items, 'authorized_J': 0, 'status': 'HOLD'}


def form(x):
    if isinstance(x, float):
        return format(0. if abs(x) < 5e-8 else x, '.7f')
    return str(x)


def table(rows):
    handle = StringIO()
    writer = DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    for r in rows:
        assert r.keys() == rows[0].keys()
        assert r['authorized_J'] == 0 and r['status'] == 'HOLD'
        writer.writerow({a: form(b) for a, b in r.items()})
    return handle.getvalue()


def verify(base, reports, write):
    for name, data in reports.items():
        path = Path(base) / name
        payload = (table(data) if isinstance(data, list) else data).encode()
        if write:
            path.write_bytes(payload)
        elif payload != path.read_bytes():
            raise ValueError(f'{name} differs from the regenerated output')
        print(f'{name}   {len(payload):,} bytes')
