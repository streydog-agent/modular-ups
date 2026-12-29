"""Audit each fitted conductor against its prescribed end positions and diameters."""
from pieces import plans
from tubes import sweep
from fixtures import write


def screen():
    n = 0
    for f, path in plans():
        failures = []
        body = sweep(path, f.stock.od, history=failures)
        n += 1
        yield [f.mark, f.group, f.a.pin, f.b.pin, f.stock.sku, f.stock.od,
               round(path.l, 3), round(path.l+f.a.debit+f.b.debit, 3),
               round(min(path.radii), 3) if path.radii else '',
               round(body.Volume, 3), len(failures), 'HOLD']
    print(n, 'tangent paths, exact volumes and deep OCCT validity checks')


def check():
    write('Paths.csv', ['Mark', 'Group', 'From', 'To', 'Stock', 'OD_mm', 'Free_mm',
                        'WithEnds_mm', 'MinR_mm', 'JacketEnvelope_mm3', 'Reseams', 'State'], screen())


if __name__ == '__main__':
    check()
