"""Offline gate trace, blank records and prospective energy study. No permission output."""
from argparse import ArgumentParser
import csv
import io
from math import isfinite, isclose
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(file):
    with (ROOT/file).open() as f:
        rows = list(csv.DictReader(f))
    assert rows and all(None not in row and all(row.values()) for row in rows), file
    return rows


def table(name, columns, data):
    f = io.StringIO()
    w = csv.writer(f, lineterminator='\n')
    w.writerow(columns.split())
    w.writerows(data)
    target = HERE/name
    if args.write_studies:
        target.write_text(f.getvalue())
    else:
        assert target.read_bytes()==f.getvalue().encode(),name


def budget(caps, coils, contributions, complete):
    """Each value must be a separately substantiated nonnegative upper bound in SI."""
    if not (complete and contributions):
        return None
    energy = 0.
    for sensitivity,items in [('capacitor',caps),('inductor',coils),('source',contributions)]:
        for item in items:
            assert len(item)==(3 if sensitivity=='source' else 2)
            if any(x is None or not isfinite(x) or x<0 for x in item):
                return None
            if sensitivity=='source':
                volts,amps,seconds = item
                energy += volts*amps*seconds
            else:
                element,peak = item
                energy += 0.5*element*peak**2
    return energy if isfinite(energy) else None


def study():
    # Analytical self-tests include two opposed feeds. Never net contributions.
    assert isclose(budget([(0.001,10)],[(1e-3,2)],[(10,2,.01),(5,1,.02)],True),.352)
    for fault in (None,-1,float('nan'),float('inf')):
        assert budget([],[],[(10,1,.01),(20,2,fault)],True) is None
    assert budget([],[],[(10,1,.01)],False) is None
    assert budget([(1,1)],[],[],True) is None

    # Reconcile #9's upper sensitivity, including the intentionally missing C501.
    islands = read('studies/bank-states/Islands.csv')
    assert len(islands)==589
    for i in islands:
        c = float(i['bank_mF'])+1.1476*int(i['local'])+.56664*int(i['lv'])
        assert isclose(c,float(i['total_mF']),abs_tol=1e-6)
        assert isclose(c*1.25,float(i['energy_50V_J']),abs_tol=1e-6)
    cases = []
    for n,bank in [(1,0),(3,50),(14,160),(16,160),(16,163.2)]:
        for bulk in (False,True):
            hv = (bank+n*1.1476)*.001
            lv = n*(2.2+(470 if bulk else 0))*1.2e-6
            coils = [(81.6e-6,27)]*n
            # Separate diagnostic voltage assumptions for the two domains.
            caps = [(hv,52.5),(lv,32)]
            subtotal = .5*hv*52.5**2+.5*lv*32**2+n*.5*coils[0][0]*27**2
            assert budget(caps,coils,[(None,None,None)],True) is None
            cases.append([n,bank,'historical allowance' if bulk else 'no C501',round(hv*1000,7),
                round(lv*1000,7),round(.5*hv*52.5**2,8),round(.5*lv*32**2,8),
                round(n*.5*81.6e-6*27**2,8),round(subtotal,8),'UNKNOWN',0,'HOLD'])
    table('Energy.csv','stations assumed_bank_mF input_variant HV_mF LV_mF HV_at_52V5_J LV_at_32V_J winding_at_27A_J subtotal_J prospective_total_J permitted_J status',cases)


def forms():
    gates = read(HERE/'Evidence.csv')
    faults = read(HERE/'Faults.csv')
    with (ROOT/'engineering/Signoff.csv').open() as f:
        register = {r['stage']:r for r in csv.DictReader(f)}
    assert len(register)==6 and {g['register'] for g in gates}==set(register)
    assert all(r['decision'] in ('PENDING','HOLD') and r['ceiling_now'].startswith('0 ')
               and not any(r[k] for k in ('revision','reviewer','date')) for r in register.values())
    ids = [g['ID'] for g in gates]
    assert ids==[f'G{i:02}' for i in range(1,18)]
    for j,g in enumerate(gates):
        assert set(re.findall('G[0-9]+',g['prerequisite']))<=set(ids[:j])
    assert len(faults)==len({f['case'] for f in faults})==14
    assert {i for f in faults for i in f['scope'].split()}<=set(ids)
    assert {i for f in faults for i in f['basis'].split() if i.startswith('F')}==set('F1 F2 F3 F4 F5'.split())
    assert {i for f in faults for i in f['basis'].split() if i.startswith('§')}=={'§31','§43','§51','§55'}
    # No command writes into the actual Signoff register or any populated field record.
    for file in ['Decision.csv','Sources.csv','Witness.csv','Segments.csv']:
        with (HERE/file).open() as f:
            body = list(csv.reader(f))
        assert len(body)==1 and len(set(body[0]))==len(body[0]),file
    print('Six register rows, 17 distinct scopes, 14 adverse groups. All unsigned.')


if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--write-studies',action='store_true',help='rewrite Energy.csv only')
    args = parser.parse_args()
    forms()
    study()
    print('589 storage sensitivities reproduced. Unknown energy gives no authority.')
