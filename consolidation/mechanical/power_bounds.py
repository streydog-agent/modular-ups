"""Reconcile actual KiCad references and pin positions with generated FreeCAD features."""
from collections import defaultdict
from pathlib import Path
from screen import rows
import json,csv

D=Path(__file__).resolve().parent
def read(name):
    with (D / name).open() as f:return list(csv.DictReader(f))

def main():
    boards=json.loads((D/'../review/geometry.json').read_text())
    board=next(b for b in boards if b['id']=='Power')
    circuit={p['ref']:p for p in json.loads((D/'../boost/circuit.json').read_text())['parts']}
    contacts={r['reference']:r for r in read('Lands.csv') if r['board']=='Power'}
    solids=defaultdict(list)
    for item in read('Inventory.csv'):
        if item['group'] in ('Power','Harness'):
            ref=item['reference'].split()[0].split('.')[0]
            solids[ref].append(item)
    def close(x,y):return abs(float(x)-y)<.0001
    audit=[]
    for p in board['parts']:
        ref=p['ref'];face=p['face']
        mode='support' if ref in circuit else 'M05'
        features=solids[ref]
        if ref.startswith('H'):
            assert any(r[0]==ref and r[9]>0 for r in board['pads'])
            audit.append([ref,'drill only',face,'','','','','','','HOLD'])
            continue
        assert features,(ref,'missing feature')
        if ref.startswith('J'):
            obj=next(f for f in features if f['kind']=='bond')
            u,v=p['origin']
            entry=contacts[ref]
            assert close(entry['x_mm'],77-u) and close(entry['y_mm'],107+v)
            assert close(entry['z_mm'],88.9 if face=='B.Cu' else 90.5)
            mode='contact'
        else:
            obj=next(f for f in features if f['kind']=='component')
        bounds=[float(obj[k]) for k in 'x0 y0 z0 x1 y1 z1'.split()]
        if ref in circuit:
            u,v=p['origin']
            assert close((bounds[0]+bounds[3])/2,77-u) and close((bounds[1]+bounds[4])/2,107+v),ref
            assert bounds[5]<=88.9 if face=='B.Cu' else bounds[2]>=90.5
            if ref=='U501':mode='controller'
        audit.append([ref,mode,face,*bounds,'HOLD'])
    pins=read('U501.csv')
    assert len(pins)==49
    for item in pins:
        i=int(item['pin']);net=circuit['U501']['pins'][i-1]
        if net:
            assert net==item['net'].lstrip('/'),(i,net,item['net'])
        else:
            assert item['net'].startswith('unconnected-'),(i,item['net'])
    leads=read('Formed.csv')
    assert len(leads)==12
    assert all(min(float(row[k]) for k in ('nominal_radial_margin_mm','stock_reserve_mm',
                                          'after_shoulder_mm'))>0 for row in leads)
    rows('PowerBounds.csv','ref,role,face,x0,y0,z0,x1,y1,z1,release',audit)
    print('Power references checked',len(audit),'including',len(circuit),'controller references')
if __name__=='__main__':main()
