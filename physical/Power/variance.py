"""Compare each original Power sheet with its 14 specific mechanical deltas undone."""
import argparse
from pathlib import Path
from io import StringIO
import csv
import subprocess
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SCH=ROOT/'electronics/Power'
BASE='7abdb79ac80eb8f229a7bb1286c9587209930d1a'
REASONS={
    'C552 C553 C554 C555':'Nichicon W common shoes. 4.3 × 5.6 with 3.3 gap. Pad 1 positive',
    'C90193 C90194 C90203 C90204':'TDK CKG57K stack. 1.75 × 4.75 lands with 4.10 gap',
    'J7815 J7816':'Direct 18 AWG pair. 1.8 × 3.4 tinned-wire landing without paste',
    'R591 R592':'Common Kelvin geometry. Force 1 and 4. B sense 2 and A sense 3',
    'U5801 U5802':'TI DDF0008A at 0.65 pitch with 2.60 row spacing',
    'U9652':'Cincon plated terminals. Six Ø1.60 and two Ø2.10',
    'K501':'Omron controlled Ø1.75 plated terminals and charged patch relief',
    'H553 H554':'Board-only Ø2.70 mounting hole without pads on a signal net',
}
REASON={ref:value for refs,value in REASONS.items() for ref in refs.split()}


def original(name):
    return subprocess.check_output(['git','show',BASE+':electronics/Power/'+name],cwd=ROOT)


def verify():
    old={r['Ref']:r['Footprint'] for r in csv.DictReader(original('Pads.csv').decode().splitlines())}
    current={r['Ref']:r['Footprint'] for r in csv.DictReader((SCH/'Pads.csv').read_text().splitlines())}
    refs={r['Ref']:r for r in csv.DictReader((HERE/'Assembly.csv').read_text().splitlines())}
    assert old.keys()==current.keys() and len(old)==290
    assert refs.keys()==set(old)|{'H553','H554'}
    changed={ref for ref in old if old[ref]!=current[ref]}
    assert changed==REASON.keys()-{'U9652','K501','H553','H554'}
    restored=set()
    for sheet in sorted(SCH.glob('*.kicad_sch')):
        lines=[]
        for line in sheet.read_bytes().splitlines(keepends=True):
            match=re.search(rb'\(property "Reference" "([^"]+)"',line)
            if match and match[1].decode() in changed:
                ref=match[1].decode()
                token=b'(property "Footprint" "'
                prop=token+current[ref].encode()+b'"'
                assert line.count(prop)==1 and ref not in restored
                line=line.replace(prop,token+old[ref].encode()+b'"')
                restored.add(ref)
            lines.append(line)
        assert b''.join(lines)==original(sheet.name),sheet
    assert restored==changed
    output=StringIO()
    w=csv.writer(output,lineterminator='\n')
    w.writerow(['Ref','MPN','Before','After','Reason','State'])
    for ref,note in sorted(REASON.items()):
        w.writerow([ref,refs[ref]['MPN'],old.get(ref,''),refs[ref]['Footprint'],note,'HOLD'])
    return output.getvalue()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    report=verify()
    path=HERE/'Evidence/Mechanical.csv'
    if args.write:
        path.write_text(report)
    assert path.read_text()==report
    print('All Power sheets match the frozen bytes after restoring 14 named footprint properties.')
