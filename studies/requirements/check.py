"""Trace the proposed matrix to the snapshot and independent lockouts."""
import csv
from pathlib import Path
D = Path(__file__).resolve().parent
R = D.parents[1]
def rows(name):
    with (R/name).open() as f:
        return list(csv.DictReader(f))
if not __debug__: raise RuntimeError('assertions required')
matrix = rows(D/'Matrix.csv')
changes = rows('tdr/brief/Changes.csv')
tests = {r['ID'] for r in rows('l31/review/Verification.csv')}
assert len(matrix) == len(set(r['change'] for r in matrix)) == 16
for row in matrix:
    assert None not in row and all(row.values()) and row['stage']=='HOLD'
    assert row['kind'] in {'architecture','goal','disabled','scope','assumption'}
    assert (R/row['basis_at_242982e']).is_file()
    assert set(row['verification'].split()) <= tests
assert [(r['change'],r['requirements']) for r in matrix[:11]]==[(r['ID'],r['Req']) for r in changes]
assert {i for r in matrix for i in r['requirements'].split()}=={r['ID'] for r in rows('tdr/brief/Requirements.csv')}
assert 'No 450 W setting' in matrix[7]['compact']
assert 'No M05' in matrix[8]['instrument']
assert len(rows('compact-kit/BoardMap.csv'))==10
assert sum(int(r['instrument_review']) for r in rows('manufacturing/pcba/Procurement.csv'))==191
assert not any(int(r['instrument_review']) for r in rows('manufacturing/pcba/Procurement.csv') if r['board']!='Supervisor')
assert not any(int(r['Instrument_qty']) for r in rows('consolidation/interfaces/Parts.csv'))
assert all(r['decision'] in {'PENDING','HOLD'} for r in rows('engineering/Signoff.csv'))
print('D01–D11 and R01–R16 traced. All populations on HOLD.')
