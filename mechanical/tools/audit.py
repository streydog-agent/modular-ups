"""Fast inventory regression. Run rebuild.sh verify for live OCCT readback."""
import csv,math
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
    folder=D.parent
    with ZipFile(folder/(name+'.FCStd')) as archive:
        assert 'Document.xml' in archive.namelist() and archive.testzip() is None
    path=folder/(name+'.step')
    with path.open('rb') as step:
        assert step.readline().strip()==b'ISO-10303-21;'
        step.seek(-128,2)
        assert step.read().strip().endswith(b'END-ISO-10303-21;')

source={key:r for (_,key),r in inventory('Source').items()}
assert len(source)==826
assert not {f'MECH_Interfaces{i:03d}' for i in range(1,7)} & source.keys()
assert not {'MECH_Panel014','MECH_Panel015','W01_W01','W01_W02'} & source.keys()
assert {'FS_Pivot','FS_Door','FS_Lock','FS_Danger','FS_TeeBoot','FS_W01','FS_W02'}<=source.keys()
for suffix in ('501','1101'):
    for prefix,item,code in [('FH'+suffix+'_Socket','FH','0031.1631'),
                             ('FH'+suffix+'_Carrier','FC','0031.1613'),
                             ('F'+suffix+'_Link','F','0314010.MXP')]:
        p=source['FS_'+prefix]
        assert code in p['title'] and p['item']==item+suffix
    assert 'FS_F'+suffix+'_Seal' in source
for r in rows('BayVolumes'):
    assert float(r['installed_mm3'])>=float(r['original_mm3'])>float(r['relieved_mm3'])
assert {p['id'] for p in rows('FuseRuns')}=={'T14','T15','T16','T17'}
assert {p['id'] for p in rows('FuseRuns') if float(p['guard_mm'])>=4}=={'T14','T17'}
assert len(rows('FuseContacts'))>=49 and all(float(r['gap_mm'])==0 for r in rows('FuseContacts'))
assert len(rows('FuseFit'))>=20 and all(float(r['residual'])>=0 for r in rows('FuseFit'))
assert len(rows('FuseAccess'))>=72 and all(int(r['hits'])==0 for r in rows('FuseAccess'))
for f in ['F501','F1101']:
    assert any(p['target']==f and 'maximum link' in p['test'] for p in rows('FuseAccess'))
with ZipFile(D.parent/'Service.FCStd') as archive:assert archive.testzip() is None
readback,=rows('ServiceReopen')
assert int(readback['features'])==len(source) and int(readback['moved'])==11
assert {'DP2_L501','DP2_L502','MP_L501_Stand','MP_L502_Stand','MP_Jacket','DP2_Control','DP2_Power','MP_M06','MP_D503_Pad','MP_D504_Pad','MP_LEG1_Tile','MP_LEG2_Tile'}<=source.keys()
assert not ({'MECH_Interfaces','MECH_Boards015','MECH_Cooler024','MECH_Cooler025',
             'W01_F562','W01_F562A','W01_M05','W01_M06','W01_M08'}&source.keys())
assert all(not k.startswith('R1_') and 'E55' not in r['title'] for k,r in source.items())
components=rows('Components')
parts={r['reference']:r for r in rows('../../electronics/Parts')}
assert len(parts)==540 and len(components)==540
assert Counter(r['board'] for r in components if r['model'])=={'Power':128,'Control':245}
for r in components:
    ref=r['ref']
    p=parts.pop(ref)
    assert all(p[f]==r[f] for f in ('board','value','face','dnp')),ref
    for x,y in [('u','u_mm'),('v','v_mm'),('angle','angle_deg')]:
        assert abs(float(p[y])-float(r[x]))<1e-6,ref
    if r['model']:
        assert source['DP2_'+ref]['deck']==p['board'],ref
assert not parts
assert len(rows('Lands'))==1498 and len(rows('Drills'))==30
assert not any(p.startswith(('MP_J551','MP_J590','MP_J591','MP_J592')) for p in source)
assert len([v for v in source if v.startswith('MP_Fin')])==35
assert sum(float(s['volume_mm3']) for k,s in source.items() if k.startswith('MP_Logic'))==11994
for r in ['L501','L502']:
    pkg,=[p for p in components if p['ref']==r]
    assert pkg['face']=='B.Cu' and pkg['value'].startswith('AGP2923-103KL')
    assert len([p for p in rows('Drills') if p['ref']==r and not p['pin']])==4
    assert all(p['plating']==('PTH' if p['pin'] else 'NPTH') for p in rows('Drills') if p['ref']==r)
    for pin in '12':
        for suffix in ['Wall','Solder']:assert 'DP2_'+r+'_'+pin+'_'+suffix in source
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
    # Only the front guards and deployed H01 geometry change. The
    # terminated leads retain their length. The bisection in harness.py
    # shifts each clamp rigidly along Y to follow its own new rise.
    jaw={}
    for key,r in objects.items():
        assert all(r[f]==base[key][f] for f in ('title','deck','solids')),key
        a,b=key
        delta=[float(r[f])-float(base[key][f]) for f in ('x0','y0','z0','x1','y1','z1')]
        expected=[0]*6
        if pack and b=='J101':expected=[0,0,15]*2
        if not pack and a.startswith('Harness'):
            index=int(b[1:])%60
            if index<5:expected=[0,0,15]*2
            else:
                change=jaw.setdefault((a,index>32),delta[1])
                assert 4<change<9
                if index in (32,59):expected=[0,change,0,0,0,15]
                else:expected=[0,change,0]*2
        assert max(abs(i-j) for i,j in zip(delta,expected))<.0001,(name,key,delta)
    assert len(jaw)==(0 if pack else 6)
    if not pack:
        # Constant OD sweep volume divided by cross-section is an
        # independent installed length check against the stowed model.
        stored=inventory('Packed')
        for key,r in objects.items():
            if r['deck']=='Cable':
                delta=abs(float(r['volume_mm3'])-float(stored[key]['volume_mm3']))
                assert delta/(math.pi*3.25**2)<.003,key

assert all(float(p['gap_mm'])==0 for p in rows('Contacts')) and len(rows('Contacts'))>=165
assert len(rows('Pads'))==6 and all(float(p['gap_mm'])==0 for p in rows('Pads'))
assert len(rows('Registration'))==14
for p in rows('Registration'):
    if p['pin'][:1]=='M':
        assert p['net']=='none' and p['hole_X']==p['hole_Y']=='2.24'
    elif p['part']!='C502':
        assert abs(float(p['nearest_wall_mm'])-.309565)<1.e-5
        assert float(p['above_Cu_mm'])==1.56
assert len(rows('Inlet'))==11 and 'MP_FanSeal' in source
assert all(10<=float(r['value'])<=30 for r in rows('Inlet') if r['units']=='percent')
assert all(float(source['MP_'+r+'_Copper']['z0'])==90.42 and float(source['MP_'+r+'_Mask']['z1'])==90.5
           for r in ('SW1','SW2','LEG1','LEG2'))
assert all(float(source['MP_'+r+'_Film']['z0'])==88.90 and float(source['MP_'+r+'_Film']['z1'])==88.98
           for r in ('Q502','Q602'))
valid('Nest')
nest=inventory('Nest')
v,=rows('NestReopen')
assert int(v['objects'])==len(nest) and v['STEP_solids']==v['FCStd_solids']
assert len(rows('Transfer'))==19 and all(r['clashes']=='0' for r in rows('Transfer'))
assert float(rows('Pilot')[0]['remaining_mm'])>0>float(rows('Pilot')[-1]['remaining_mm'])
for (u,k),p in nest.items():
    if u in ('Card','Loose parts'):
        assert p['volume_mm3']==source[k]['volume_mm3'] and not k.endswith('_Solder'),k
assert len(rows('ReservoirFit'))==62 and all(int(r['clashes'])>0 for r in rows('ReservoirFit'))
assert len(rows('ReservoirSupport'))==20
assert len(rows('Supports'))==6 and len(rows('Stacks'))>=20
assert len(rows('Lift'))==8 and all(int(r['hits'])==0 for r in rows('Lift'))
assert len(rows('Access'))==40 and all(int(r['hits'])==0 for r in rows('Access') if r['stage']!='closed')
assert all(r['samples']==r['inside'] for r in rows('FootZone')) and sum(int(r['inside']) for r in rows('FootZone'))==17220
tests=rows('Adverse')
assert all(r['result']=='clear' for r in tests if float(r['dx'])==.15)
assert len([r for r in tests if r['result']=='clash'])==7
case=rows('Case')
assert float(case[0]['litres'])<20<float(case[-1]['litres'])
print('DP2 geometry and stored risk checks complete / HOLD')
