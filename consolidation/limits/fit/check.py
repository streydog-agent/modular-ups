"""Read saved Control C fit artifacts. Geometry is built and reopened by run.sh."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from hashlib import sha256
import csv

root=Path(__file__).resolve().parent
def rows(path):
    with (root/path).open() as f:
        return list(csv.DictReader(f))

audit={r['item']:r['result'] for r in rows('Audit.csv')}
assert audit['KiCad SHA256']==sha256((root/'../Control/Control.kicad_pcb').read_bytes()).hexdigest()
assert audit['Power SHA256']==sha256((root/'../../power/Power.kicad_pcb').read_bytes()).hexdigest()
assert audit['Release']=='HOLD' and not rows('Interference.csv')
assert all(float(p['nominal_mm'])>=0 for p in rows('Bounds.csv'))
assert all(float(p['nominal_mm'])>=0 for p in rows('HarnessClearance.csv'))
assert {p['reference'] for p in rows('PadAccess.csv')}=={f'TP840{i}' for i in range(1,6)}
inventory=rows('Inventory.csv')
assert inventory==rows('../../mechanical/Inventory.csv')
names=[r['reference'] for r in inventory]
assert sum(n.startswith('C502   /   APL90A821LH080') for n in names)==1
assert not any(n.startswith('C503') for n in names)
assert sum(n.startswith('C502   /   clamp ') for n in names)==2
assert sum(n.startswith('U8401   /   INA241') for n in names)==1
assert not {n.split()[0] for n in names}&{'R535','R546','R8405','R8408','JP602'}
assert all(float(r['nearest_hole_mm'])>0 for r in rows('../../mechanical/Clamps.csv'))
assert {r['pin']:r['net'] for r in rows('../../mechanical/APLLeads.csv')}=={'1':'/HV_LOCAL','2':'/PGND'}
for name in ('Control','Source'):
    with ZipFile(root/(name+'.FCStd')) as archive:
        assert archive.testzip() is None
        tree=ET.fromstring(archive.read('Document.xml'))
        n=len(tree.findall("./Objects/Object[@type='Part::Feature']"))
        assert n==int(audit[name+' features'])==sum(name=='Source' or r['group']==name for r in inventory)
        assert int(audit[name+' solids'])==sum(int(r['solids']) for r in inventory if name=='Source' or r['group']==name)
        assert audit[name+' reload']=='PASS'
print('Control C saved geometry, placement and external inventory checks passed. HOLD.')
