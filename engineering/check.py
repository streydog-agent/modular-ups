"""Offline, revisioned artifact and permission checks."""
from pathlib import Path
import csv,hashlib,os,sys,subprocess
root=Path(__file__).resolve().parents[1]
os.chdir(root)
def table(fn):
    with open(fn) as f:return list(csv.DictReader(f))
def validate(mapping):
    assert len(mapping)==64
    for pin,pad,net in [(19,'PA5','SCLK_P'),(35,'PB13','SCLK_N'),(38,'PC6','DRDY_P'),(39,'PC7','DRDY_N')]:
        r=mapping[pin-1]
        assert (r['Pad'],r['Signal'])==(pad,net)
def status():
    files=[]
    for folder in ['boards','engineering','studies/L33_Feasibility','l32']:
        for p in Path(folder).rglob('*'):
            if p.is_file() and p.suffix in {'.c','.h','.cpp','.py','.sh','.sv','.v','.kicad_pcb','.kicad_pro','.kicad_sch','.kicad_sym','.json','.csv','.xml','.FCStd','.step','.html','.pdf','.png'} and not set(p.parts)&{'build','__pycache__'}:
                files.append(p)
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
def check_hashes(found,expected):
    assert found==expected, sorted(p for p in found.keys()|expected.keys() if found.get(p)!=expected.get(p))
def rejects(test):
    try:test()
    except AssertionError:return
    raise RuntimeError('Negative control was accepted')
m=table('l32/electrical/firmware_map.csv')
validate(m)
m[37]['Signal']='DRDY_N'
rejects(lambda:validate(m))
actual=status()
manifest=Path('engineering/checksums.sha256')
if '--record' in sys.argv:
    manifest.write_text(''.join(v+'  '+p+'\n' for p,v in actual.items()))
expected={line[66:]:line[:64] for line in manifest.read_text().splitlines()}
check_hashes(actual,expected)
actual['engineering/analysis/Poles.csv']=hashlib.sha256(b'stale').hexdigest()
rejects(lambda:check_hashes(actual,expected))
print('PASS',len(expected),'artifact hashes, stale poles and swapped DRDY rejected')
assert len(table('boards/review/Native.csv'))==9
assert not table('boards/review/Interference.csv')
assert all(r['decision'] in ('HOLD','PENDING') and not r['reviewer'] for r in table('engineering/Signoff.csv'))
for name in ['Guard','Dispatch','Poles','Ripple','Budget']:
    assert all(float(r['authorized_W'])==0 for r in table('engineering/analysis/'+name+'.csv'))
for cmd in [['python3','l32/checks/audit.py'],['python3','l32/clock/check_mapping.py'],['sh','engineering/controls/test.sh'],['python3','engineering/controls/interlocks.py']]:
    subprocess.run(cmd,check=True)
