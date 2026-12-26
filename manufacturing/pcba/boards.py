"""Inhibited routed population. Input paths are relative to the repository."""
import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / 'consolidation'
OUT = HERE / 'HOLD'
ATLAS = ROOT / 'compact-atlas'
# revision, directory, CAD top-left x/y, width, height, copper count, omitted locations
BOARDS = {
    'Power': ('R1', 'source-integration/Power', 0, 0, 68, 56, 4, set()),
    'Control': ('R1', 'source-integration/Control', 100, 50, 70, 106, 6, set('JP602 R535 R546 R8405 R8408'.split())),
    'Supervisor': ('R0', 'controller', 100, 50, 60, 112, 6,
                   set('R2627 R2628 R3120 R3121 R3122 R3123 R3220 R3221 R3222 R3223'.split())),
    'ClockHead': ('S18-front', 'head', 100, 70, 77, 40, 4, set()),
    'Carrier': ('I1', 'interfaces/Carrier', 100, 50, 60, 42, 2, {'R2504'}),
    'Tail': ('L3.2', 'tail', 100, 70, 56, 40, 2, set())
}
BOM = ('board revision reference value footprint status candidate source owner single_review compact_review '
       'instrument_review expansion_active approved_alternative release')
PLACEMENT = 'Ref Val Package PosX PosY Rot Side'
AUX = ['F.Mask','B.Mask','F.Silkscreen','B.Silkscreen','F.Paste','B.Paste','Edge.Cuts']


def copper(n):
    return ['F.Cu']+[f'In{i}.Cu' for i in range(1, BOARDS[n][6]-1)]+['B.Cu']


def table(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write(path, keys, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(keys.split())
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def populations():
    """Yield source-record keyed choices. FIT is hypothetical, never an order flag."""
    for n,(rev,directory,*_) in BOARDS.items():
        if rev == 'R1':
            schedule = 'source-integration/Population.csv'
            functions = {r['reference']:r['role'] for r in table(SRC/'source-integration/Index.csv') if r['board']==n}
        elif n == 'Supervisor':
            schedule = 'controller/Parts.csv'
            variants = [{r['Ref']:r for r in table(SRC/'controller/variants'/f'{v}.csv')}
                        for v in ['Compact','Instrument']]
        elif n == 'Carrier':
            schedule = 'interfaces/Parts.csv'
        else:
            schedule = f'{directory}/parts.csv'
        data = {}
        for item in table(SRC/schedule):
            r = {k.lower():v for k,v in item.items()}
            ref = r.get('reference', r.get('ref'))
            if rev == 'R1':
                if r['board'] != n:
                    continue
                action = r['action']
                kind = {'OPEN':'DNP','LAND':'LAND'}.get(action,'FIT')
                assert int(r['compact_review'])==3*int(r['single_review'])==3*(kind=='FIT')
                candidate = r['candidate']
                function = functions[ref]
            elif n == 'Supervisor':
                kind = {'FIT':'FIT','DNP':'DNP','PCB':'LAND'}[r['compact']]
                assert all(v[ref]['Fit']==r['compact'] and v[ref]['MPN']==r['mpn'] and
                           int(v[ref]['Qty'])==int(r['qty'])==(kind=='FIT') for v in variants)
                candidate, function = r['mpn'], r['role']
            elif n == 'Carrier':
                if r['assembly']!='Carrier' or ref not in {'J9001','J9002','J9003','J9004','U2501','R2504'}:
                    continue
                kind = {'BUY':'FIT','DNP':'DNP','PORT':'LAND'}[r['kind']]
                assert int(r['compact_qty'])==(kind=='FIT')
                candidate, function = r['mpn'], r['description']
            else:
                kind = 'LAND' if ref.startswith(('J','TP')) else 'FIT'
                candidate = r['candidate'] if ref in ('U3801','U3805') else '-'
                r['value'] = r['candidate']
                function = r['function']
            if kind != 'FIT' or candidate=='-':
                candidate = ''
            fit = int(kind=='FIT')
            qty = (fit,fit*3,0) if rev=='R1' else (0,fit,fit*int(n=='Supervisor'))
            assert ref not in data and r.get('status',r.get('release'))=='HOLD'
            data[ref] = [n,rev,ref,r.get('value'),r.get('footprint'),kind,candidate,'consolidation/'+schedule,
                         'I1' if n=='Carrier' else 'PCBA',*qty,0,'NONE','HOLD',function]
        assert {ref for ref,row in data.items() if row[5]=='DNP'}==BOARDS[n][-1]
        yield n, dict(sorted(data.items()))
