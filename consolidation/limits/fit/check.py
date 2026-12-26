"""Read saved Control C fit artifacts. Geometry is built and reopened by run.sh."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from hashlib import sha256
from collections import Counter
import csv

root=Path(__file__).resolve().parent
def rows(path):
    with (root/path).open() as f:
        return list(csv.DictReader(f))

audit={r['item']:r['result'] for r in rows('Audit.csv')}
assert audit['KiCad SHA256']==sha256((root/'../Control/Control.kicad_pcb').read_bytes()).hexdigest()
assert audit['Release']=='HOLD' and not rows('Interference.csv')
assert all(float(p['nominal_mm'])>=0 for p in rows('Bounds.csv'))
assert all(float(p['nominal_mm'])>=0 for p in rows('HarnessClearance.csv'))
assert {p['reference'] for p in rows('PadAccess.csv')}=={f'TP840{i}' for i in range(1,6)}
inventory=rows('Inventory.csv')
def retained(records):
    return Counter(tuple(r.items()) for r in records if r['group']!='Control')
assert retained(inventory)==retained(rows('../../mechanical/Inventory.csv'))
for name in ('Control','Source'):
    with ZipFile(root/(name+'.FCStd')) as archive:
        assert archive.testzip() is None
        tree=ET.fromstring(archive.read('Document.xml'))
        n=len(tree.findall("./Objects/Object[@type='Part::Feature']"))
        assert n==int(audit[name+' features'])==sum(name=='Source' or r['group']==name for r in inventory)
        assert int(audit[name+' solids'])==sum(int(r['solids']) for r in inventory if name=='Source' or r['group']==name)
        assert audit[name+' reload']=='PASS'
print('Control C saved geometry, placement and external inventory checks passed. HOLD.')
