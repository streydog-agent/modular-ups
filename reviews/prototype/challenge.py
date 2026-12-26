"""Re-extract a trusted full PK01, challenge a disposable copy and leave the original unchanged."""
from argparse import ArgumentParser
from contextlib import contextmanager
import csv
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from audit import audit, boards, BT, check, digest, FW, HA, harness, PC, PUR, read, reconstruct, ROOT, route

VERIFY = [sys.executable, '-B', 'manufacturing/package/verify.py']


def extract(path, revision, expected, temp, git):
    check(re.fullmatch('[0-9a-f]{40}',revision) and re.fullmatch('[0-9a-f]{64}',expected),'identity format')
    check(digest(path)==expected, 'untrusted archive')
    base='Modular-UPS-PK01-full-'+revision[:12]
    print('Full archive:',revision,expected,flush=True)
    with ZipFile(path) as archive:
        names=set()
        for z in archive.infolist():
            name=z.filename
            check(z.orig_filename==name and name.startswith(base+'/') and all(32<=ord(c)<127 for c in name)
                  and ':' not in name and chr(92) not in name and not {'','.','..'} & set(name.split('/'))
                  and name.casefold() not in names and stat.S_ISREG(z.external_attr >> 16), 'ZIP path or type '+name)
            names.add(name.casefold())
        archive.extractall(temp)
    root=temp/base
    files={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    entries=read(root/'manifest.csv')
    check(len(files)==len(names)==len(entries)+2 and
          [r['relative_path'] for r in entries]==sorted(files-{'manifest.csv','SHA256SUMS'}),'archive shape')
    check((root/'CANDIDATE.txt').read_text().splitlines()[:3]==['PK01-full',revision,'HOLD'],'edition')
    sums={}
    for i,r in enumerate(entries,1):
        n=r['relative_path']
        check((r['revision'],r['edition'],r['status'],r['file_id'],r['document'])==
              (revision,'PK01-full','HOLD',f'PK01-{i:05}',Path(n).name),n+' control')
        sums[n]=digest(root/n)
        check(r['sha256']==sums[n] and int(r['bytes'])==(root/n).stat().st_size,n+' digest')
    sums['manifest.csv']=digest(root/'manifest.csv')
    check((root/'SHA256SUMS').read_text()==''.join(sums[n]+'  '+n+'\n' for n in sorted(sums)),'checksum list')
    if git:
        tree=subprocess.check_output(['git','ls-tree','-rz',revision],cwd=ROOT)
        tracked=set()
        for item in tree.rstrip(b'\0').split(b'\0'):
            spec,name=item.decode().split('\t',1)
            mode,kind,object_id=spec.split()
            tracked.add(name)
            f=root/name
            check(kind=='blob' and f.is_file(),name+' Git entry')
            # Verify the Git object identity independently of the packaging script.
            h=hashlib.sha1(b'blob '+str(f.stat().st_size).encode()+b'\0',usedforsecurity=False)
            with f.open('rb') as stream:
                for block in iter(lambda: stream.read(1024*1024), b''):
                    h.update(block)
            check(h.hexdigest()==object_id,name+' Git content')
        check(tracked==files-{'CANDIDATE.txt','manifest.csv','SHA256SUMS'},'tracked scope')
        print(len(tracked),'Git blobs matched',flush=True)
    print(len(files),'ZIP entries and manifest checked',flush=True)
    return root


@contextmanager
def changed(path,selector,updates):
    original=path.read_bytes()
    records=read(path)
    rows=[r for r in records if all(r[k]==v for k,v in selector.items())]
    check(len(rows)==1,'missing test target '+str(selector))
    rows[0].update(updates)
    try:
        with path.open('w',encoding='utf-8',newline='') as stream:
            w=csv.DictWriter(stream,fieldnames=records[0].keys(),lineterminator='\n')
            w.writeheader()
            w.writerows(records)
        check(path.read_bytes()!=original,'unchanged adversarial trial')
        yield
    finally:
        path.write_bytes(original)


def exercise(root):
    # Invoke the published reader on unchanged material, including its explicit release denial.
    subprocess.run(VERIFY+['--desk'],cwd=root,check=True)
    check(subprocess.run(VERIFY+['--check-release'],cwd=root).returncode==3,'release denial missing')
    audit(root)
    sites,tools=reconstruct(root,None)
    pads=boards(root,sites,tools)
    wires=harness(root,sites,pads,None)
    checks={
        'order':lambda:reconstruct(root,None),
        'board':lambda:boards(root,sites,tools),
        'wire':lambda:harness(root,sites,pads,None),
        'visit':lambda:route(root,sites,tools,wires,None)
    }
    # Bypass the digest guard for each direct semantic check to identify latent cross-file errors.
    probes=[
        ('order',PUR+'Order.csv',{'line':'Cat.APL90A821LH080'},{'release_qty':'1'}),
        ('order',PUR+'Allocation.csv',{'id':'P.Power.C502'},{'kit':'6'}),
        ('order',BT+'forms/Receipt.csv',{'allocation_id':'W.H05-30'},{'kit_plan':'5000'}),
        ('board',PC+'HOLD/Control/Assembly.csv',{'reference':'JP602'},{'status':'FIT'}),
        ('board',FW+'Devices.csv',{'article':'S1','device':'U701'},{'program_or_source':'U2202-HOLD-1.1.bin'}),
        ('wire',HA+'Connections.csv',{'Span':'B0144'},{'Evidence':'wire'}),
        ('wire',HA+'Connections.csv',{'Span':'B0244'},{'To':'Tail.J1301.1'}),
        ('visit',BT+'Route.csv',{'seq':'060'},{'gate':'G10'}),
        ('visit',BT+'Route.csv',{'seq':'134'},{'card':'T40'}),
        ('visit',BT+'forms/Runs.csv',{'test':'T45'},{'verdict':'PASS'}),
    ]
    for i,(group,name,where,change) in enumerate(probes):
        with changed(root/name,where,change):
            if i==0:
                damaged=subprocess.run(VERIFY,cwd=root,text=True,capture_output=True)
                check(damaged.returncode!=0 and 'modified file '+name in damaged.stderr,'damaged ZIP extraction undetected')
            try:
                checks[group]()
            except ValueError as error:
                check(str(error).startswith('STOP: '),'unexpected error')
                print('REJECT',name,where,change,str(error))
            else:
                raise ValueError('undetected '+str(change))
    subprocess.run(VERIFY,cwd=root,check=True)
    print('Ten altered records rejected. Restored extraction rechecked. HOLD.')


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('archive',type=Path)
    ap.add_argument('revision',help='independently supplied full Git revision')
    ap.add_argument('sha256',help='independently supplied full ZIP digest')
    ap.add_argument('--git',action='store_true',help='also require all committed blobs in local Git')
    args=ap.parse_args()
    check(__debug__ and not os.environ.get('PYTHONOPTIMIZE'),'run without optimization')
    with TemporaryDirectory() as temp:
        root=extract(args.archive,args.revision,args.sha256,Path(temp),args.git)
        exercise(root)


if __name__=='__main__':
    main()
