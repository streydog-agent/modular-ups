"""Offline regression checks for the saved two-PCB review and kit. No operating authority."""
from pathlib import Path
from decimal import Decimal
from zipfile import ZipFile
import csv, json, os, subprocess, sys, tempfile
from boost.command import profile_table

D=Path(__file__).resolve().parent
os.chdir(D)
if not __debug__:raise RuntimeError('Enable Python assertions')

def table(name):
    with open(name) as f:return list(csv.DictReader(f))

if '--native' in sys.argv:
    subprocess.run([sys.executable,'-B','limits/check.py','--native-only'],check=True)
    for tool,script,*args in [
            ('/usr/bin/python3','control/verify.py'),('/usr/bin/python3','power/audit_capture.py'),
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
assert json.loads(Path('control/audit.json').read_text())['DNP']==['JP602']
for path in ('control/KiCad3D.csv','mechanical/KiCad3D.csv'):
    rows=table(path)
    assert len(rows)==(158 if path.startswith('control') else 64)
    assert all(r['comparison']=='PASS' and r['release']=='HOLD' for r in rows)
assert len(table('review/Harness.csv'))==13
assert len(table('mechanical/JointFit.csv'))==26 and len(table('mechanical/StrainRelief.csv'))==7
poses={r['state']:r for r in table('review/Kit.csv')}
assert poses.keys()=={'Packed','Deployed'}
for key,p in poses.items():
    assert int(p['routed_boards'])==3*2+1+1 and p['overlaps']=='0' and p['reload']=='PASS' and p['release']=='HOLD'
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
pair=table('power/Pairing.csv')
assert max(float(r['max_ratio']) for r in pair if r['screen']=='screened')<=.52
assert all(r['qualified']=='False' for r in pair)
capacity=table('aux/Capacity.csv')
assert len(capacity)==260 and all(r['authorized_W']=='0' for r in capacity)
assert Path('boost/ProfileCommand.csv').read_text()==profile_table()
print('PASS battery limits and nominal Control B pin comparison')
print('PASS saved design checks. Fabrication, assembly, battery attachment and operation remain on hold.')
