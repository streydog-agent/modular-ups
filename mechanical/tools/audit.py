"""Fast inventory regression. Run rebuild.sh verify for live OCCT readback."""
import csv
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

D=Path(__file__).resolve().parents[1]/'reports'
def rows(name):
    with (D/(name+'.csv')).open() as stream:
        return list(csv.DictReader(stream))
def inventory(name):
    data=rows(name)
    index={(r['unit'],r['key']):r for r in data}
    assert len(data)==len(index)
    return index
def valid(name):
    folder=D.parent/'parts/fixtures' if name in ('Guides','CoolingTrial','C02') else D.parent
    with ZipFile(folder/(name+'.FCStd')) as archive:
        assert 'Document.xml' in archive.namelist() and archive.testzip() is None
    if name!='C02':
        path=folder/(name+'.step')
        with path.open('rb') as step:
            assert step.readline().strip()==b'ISO-10303-21;'
            step.seek(-128,2)
            assert step.read().strip().endswith(b'END-ISO-10303-21;')

source={key:r for (_,key),r in inventory('Source').items()}
assert len(source)==724
assert {'MP_L501_Body','MP_L502_Body','DP1_Control','DP1_Power','MP_M06','MECH_Cooler026','MECH_Cooler027'}<=source.keys()
assert not ({'MECH_Interfaces','MECH_Boards015','MECH_Cooler024','MECH_Cooler025',
             'W01_F562','W01_F562A','W01_M05','W01_M06','W01_M08'}&source.keys())
assert all(not k.startswith('R1_') and 'E55' not in r['title'] for k,r in source.items())
components=rows('Components')
parts={r['reference']:r for r in rows('../../electronics/Parts')}
assert len(parts)==544 and len(components)==542
assert Counter(r['board'] for r in components if r['model'])=={'Power':126,'Control':245}
for r in components:
    ref=r['ref']
    p=parts.pop(ref)
    assert all(p[f]==r[f] for f in ('board','value','face','dnp')),ref
    for x,y in [('u','u_mm'),('v','v_mm'),('angle','angle_deg')]:
        assert abs(float(p[y])-float(r[x]))<1e-6,ref
    if r['model']:
        assert source['DP1_'+ref]['deck']==p['board'],ref
assert set(parts)=={'L501','L502'} and all(p['face']=='off board' and p['value'].startswith('AGP2923-103KL') for p in parts.values())
assert len(rows('Lands'))==1494 and len(rows('Drills'))==20
def connectors(name):
    return {p['ref']:p for p in rows(name) if p['ref'].startswith('J')}
old=connectors('../kit/reference/Lands')
lands=connectors('Lands')
titles={tuple(p.strip() for p in r['title'].split('/')) for r in source.values() if r['deck']=='Harness'}
for i in range(570,583):
    a='J'+str(i)
    b='J'+str({579:567,580:566}.get(i,i+100))
    net=lands[b]['net']
    assert old[a]==lands[a] and old[b]==lands[b],a
    assert lands[a]['net'].lstrip('/')==net and (a,net,b) in titles,a
    if i in [575,581]:assert net=={575:'SYNCIN',581:'SYNCOUT'}[i]

for name in ['Source','Packed','Deployed']:
    valid(name)
    objects=inventory(name)
    a,=rows(name+'Audit')
    v,=rows(name+'Reopen')
    assert int(a['objects'])==len(objects)==int(v['objects'])
    assert not rows(name+'Clashes') and int(a['hits'])==0
    assert v['valid']=='PASS' and v['FCStd_solids']==v['STEP_solids']
    assert sum(int(r['solids']) for r in objects.values())==int(v['FCStd_solids'])
    assert all(r['release']=='HOLD' for r in objects.values())
    print(name,len(objects),'objects',v['STEP_solids'],'solids')
    if name=='Source':continue
    pack=name=='Packed'
    if pack:assert [float(a[k]) for k in ('width','depth','height')]==[314,282,224]
    assert sum(r['deck']=='Cable' and 'OD 6.5' in r['title'] for r in objects.values())==6
    assert sum('Insulated pivot' in r['title'] for r in objects.values())==6
    base={key:r for key,r in inventory('../kit/reference/'+name).items() if not key[0].startswith('Source')}
    for i in range(3):
        unit='Source'+str(i+1)
        delta=((24+86*i,6,6) if pack else (86*i,0,0))*2
        for key,m in source.items():
            r=objects.pop((unit,key))
            assert all(m[k]==r[k] for k in ('title','deck','solids','item','rgb')),key
            for field,d in zip('x0 y0 z0 x1 y1 z1'.split(),delta):
                assert abs(float(m[field])+d-float(r[field]))<.0001,(name,unit,key,field)
    assert base.keys()==objects.keys()
    for key,r in objects.items():
        assert all(r[f]==base[key][f] for f in ('title','deck','solids','x0','y0','z0','x1','y1','z1')),key

for name,key,count in [('Contacts','gap_mm',66),('Pads','pad_gap_mm',6),('TrialFit','hits',19)]:
    data=rows(name)
    assert len(data)==count and not any(float(p[key]) for p in data)
for trial in rows('TrialReopen'):
    valid(trial['file'])
    assert trial['valid']=='PASS' and trial['FCStd_solids']==trial['STEP_solids']
valid('C02')
variant,=rows('C02')
assert len(source.keys()-set(variant['removed'].split())|set(variant['added'].split()))==int(variant['features'])==734
assert len(rows('FootZone'))==2 and all(r['samples']==r['inside']=='4200' for r in rows('FootZone'))
rejected,=[r for r in rows('GuideTrial') if r['result']=='reject']
assert float(rejected['trial_dx'])==-.45 and float(rejected['intersection_mm3'])>.13
thermal={(r['case'],r['cap']):float(r['margin_K']) for r in rows('Bridge')}
assert thermal['screen','installed']<0<thermal['screen','CoolingTrial']
assert thermal['hot','CoolingTrial']<0
assert float(rows('Case')[0]['litres'])<20<float(rows('Case')[-1]['litres'])
print('DP1 geometry and stored risk checks complete / HOLD')
