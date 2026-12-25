from pathlib import Path
import csv,math,zipfile
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def lookup(name,k):return {r[k]:r for r in rows(name)}
d=lookup('electrical/population','Ref')
geom=rows('mechanical/review/Deployed_inventory')
for kit,col,k in [('Packed','Schematic',6),('Deployed','Schematic',6),('Upgrade','Upgrade',20),('Expansion','Upgrade',20)]:
    g=rows('mechanical/review/'+kit+'_inventory')
    assert sum('LLS1K682MELB' in r['Description'] for r in g)==k
    assert sum(d[x][col]=='review' for x in ['C'+str(i) for i in [*range(2101,2107),*range(3601,3615)]])==k
    assert sum('M02P | Component keepout' in r['Description'] and abs(float(r['Ymax'])-float(r['Ymin'])-3.8)<.0001 for r in g)==(14 if kit=='Expansion' else 3)
    assert sum('J405 |' in r['Description'] for r in g)>=2
    assert sum('J406 | Cold auxiliary bank coupler' in r['Description'] for r in g)==(1 if k==20 else 0)
for name in ['DockCoupon','Recovery']:
    a,b=rows('coupon/'+name+'_audit')
    assert a['CAD overlaps']==b['CAD overlaps']=='0' and a['Solids']==b['Solids']
assert all(float(x['Remaining mm'])>0 for x in rows('mechanical/packing/Fit'))
assert min(float(x['Conditional gap mm']) for x in rows('mechanical/packing/Cable'))>.29
for j,x in enumerate(rows('mechanical/packing/Envelope')):
    assert (math.prod(float(x[h]) for h in ['Width mm','Depth mm','Height mm'])<20e6)==(j<2)
assert len(rows('mechanical/review/Reach'))==6
for row in rows('mechanical/review/Reach'):
    assert abs(float(row['Length error mm']))<.002 and float(row['Z mm'])==200
for path in Path('.').rglob('*.FCStd'):
    if 'build' not in path.parts:
        with zipfile.ZipFile(path) as z:assert z.testzip()==None and 'Document.xml' in z.namelist()
for r in rows('floorplan/allocation'):
    assert d[r['Reference']]['Value']==r['Schematic value']
pins=rows('electrical/fixtures/connector_schedule')
assert [sum(r['Reference']==t for r in pins) for t in ['J405','J406']]==[2,8]
assert len(rows('mechanical/interfaces/Logical_docks'))==128
assert len(rows('review/Actions'))==15 and len(rows('review/Verification'))==44
assert len(rows('electrical/verification/assignment'))==len(d)
assert all(float(r['Authorized W'])==0 for r in rows('dispatch/OrderSummary'))
print('Cross-check complete. Paired design counts, rerouted harnesses, M02 keepouts, reach, cases, interconnects, assignments and held outputs agree.')
