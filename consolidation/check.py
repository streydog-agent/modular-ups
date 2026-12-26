"""Offline regression checks for the saved two-PCB review and kit. No operating authority."""
from pathlib import Path
from decimal import Decimal
from zipfile import ZipFile
import csv, json, os, subprocess, sys, tempfile
from boost.command import profile_table
from system import verify as verify_variants

D=Path(__file__).resolve().parent
os.chdir(D)
if not __debug__:raise RuntimeError('Enable Python assertions')

def table(name):
    with open(name) as f:return list(csv.DictReader(f))

if '--native' in sys.argv:
    subprocess.run([sys.executable,'-B','limits/check.py'],check=True)
    for tool,script,*args in [
            ('/usr/bin/python3','power/audit_capture.py'),
            ('/usr/bin/python3','power/check.py'),(sys.executable,'verify.py'),
            (sys.executable,'phase/verify.py','--board','--pins-only'),
            (sys.executable,'aux/delivery.py')]:
        subprocess.run([tool,'-B',script,*args],check=True)
    with tempfile.TemporaryDirectory() as temp:
        for card in ['head/ClockHead','../boards/clock/ClockHead']:
            for kind,task,options in [('sch','erc',[]),('pcb','drc',['--schematic-parity','--all-track-errors'])]:
                out=Path(temp)/'report.json'
                subprocess.run(['kicad-cli',kind,task,*options,'--severity-all','--format','json',
                                '-o',out,card+'.kicad_'+kind],check=True)
                data=json.loads(out.read_text())
                if kind=='sch':assert not any(p['violations'] for p in data['sheets'])
                else:assert not any(data[key] for key in ('violations','unconnected_items','schematic_parity'))

cards={r['PCB']:r for r in table('review/Native.csv')}
assert cards.keys()=={'Power','Control','Tail'}
for r in cards.values():
    assert all(r[k]=='0' for k in ('ERC','DRC','Unconnected','Parity')) and r['Release']=='HOLD'
assert len(table('review/Index.csv'))==sum(int(r['Footprints']) for r in cards.values())
assert len(table('review/PinMigration.csv'))==422
assert {r['reference'] for r in table('review/Index.csv') if r['board']=='Control' and r['dnp']=='1'}=={'JP602','R535','R546','R8405','R8408'}
assert {r['reference'] for r in table('review/Index.csv') if r['board']=='Control'}=={r['Ref'] for r in table('limits/Control/placement.csv')}
verify_variants()
for path,expected in [('limits/fit/KiCad3D.csv',164),('mechanical/KiCad3D.csv',63)]:
    rows=table(path)
    assert len(rows)==expected,(path,len(rows))
    assert all(r['comparison']=='PASS' and r['release']=='HOLD' for r in rows)
assert len(table('review/Harness.csv'))==13
assert len(table('mechanical/JointFit.csv'))==26 and len(table('mechanical/StrainRelief.csv'))==7
poses={r['state']:r for r in table('review/Kit.csv')}
assert poses.keys()=={'Packed','Deployed'}
for key,p in poses.items():
    assert int(p['routed_boards'])==3*2+1+1 and p['overlaps']=='0' and p['reload']=='PASS' and p['release']=='HOLD'
for group in ('Power','Control','Harness','Supports','Reserved'):
    installed=table('mechanical/Installed'+group+'.csv')
    expected={(pose,'Source'+str(n)+'   /   '+group) for pose in poses for n in range(1,4)}
    assert len(installed)==6 and {(r['configuration'],r['board']) for r in installed}==expected
    assert all(r['comparison']=='PASS' and int(r['solids'])>0 and r['release']=='HOLD' for r in installed)
print('PASS installed Power, Control C, harness, restraints and reservations in all six source placements')
for name in ['head/Head']+['mechanical/'+n for n in ['Control','Power','Harness','Source',*poses]]:
    with ZipFile(name+'.FCStd') as model:
        assert model.testzip() is None and 'Document.xml' in model.namelist()
w,d,h=[Decimal(poses['Packed'][k+'_mm']) for k in ('width','depth','height')]
with open('review/Case.csv','w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('growth_per_dimension_mm width_mm depth_mm height_mm liters under_20L release'.split())
    for extra in map(Decimal,['0','0.25','0.5','0.7','0.75','1']):
        liters=(w+extra)*(d+extra)*(h+extra)/1000000
        if not extra:
            assert liters<20
            print('Nominal packed volume',liters,'L')
        writer.writerow((extra,w+extra,d+extra,h+extra,liters,liters<20,'HOLD'))
incidents=table('phase/Incidents.csv')
assert len(incidents)==18 and all(r['restoration_without_new_arms']=='held_off'
        and r['PWM_PERMIT_after_31us']=='0' for r in incidents)
for path in ['review/ClockSweep.csv','head/Sweep.csv']:
    rows=table(path)
    assert len(rows)==216
    compact=[float(r['span_ns']) for r in rows if r['stations']=='3']
    assert len(compact)==72 and max(compact)<=15
    print(path,'three-source maximum span',max(compact),'ns')
mesh=table('power/Mesh.csv')
assert len(mesh)==3 and {float(row['grid_mm']) for row in mesh}=={.1,.125,.25}
assert all(r['branch']=='C502' and r['qualified']=='False' and
           all(float(r[k])>0 for k in ['supply_squares','return_squares','R_mohm','L_nH_proxy']) for r in mesh)
goal=table('limits/Goal.csv')
assert goal and all(r['C502']=='APL90A821LH080' and r['authorized_W']=='0' and r['release']=='HOLD' for r in goal)
for path in ('mechanical/Inventory.csv','limits/fit/Inventory.csv'):
    inventory=table(path)
    assert len([r for r in inventory if 'APL90A821LH080' in r['reference']])==1
    assert not any(r['reference'].startswith('C503') for r in inventory)
for path in ('Power','Control','Source','Packed','Deployed'):
    with ZipFile('mechanical/'+path+'.FCStd') as model:
        data=model.read('Document.xml')
        if path=='Power' or path=='Source':
            assert b'APL90A821LH080' in data and b'C503   /' not in data
        if path=='Control' or path=='Source':
            assert b'U8401' in data
assert 'APL90A821LH080' in Path('review/Explore.html').read_text()
assert Path('boost/ProfileCommand.csv').read_text()==profile_table()
print('PASS active APL90 reservoir, Control C and archived Control B host comparison')
print('PASS saved design checks. Fabrication, assembly, battery attachment and operation remain on hold.')
