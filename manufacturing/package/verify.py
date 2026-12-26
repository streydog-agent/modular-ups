"""Read-only PK01 archive verification and desk review. No hardware or network."""
import argparse
import csv
import hashlib
from html.parser import HTMLParser
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT=Path(__file__).resolve().parents[2]
PK='manufacturing/package/'
CONTROLS={'manifest.csv','SHA256SUMS'}
DECISIONS='engineering/Signoff.csv'

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def safe(name):
    p=PurePosixPath(name)
    require(name and not p.is_absolute() and '..' not in p.parts and str(p)==name and '\\' not in name and all(32<=ord(c)<127 for c in name),'invalid path '+repr(name))

def inventory(root):
    names=set()
    for d,dirs,files in os.walk(root):
        for n in dirs+files:
            f=Path(d,n)
            require(not f.is_symlink(),'link in archive '+n)
        for name in files:
            path=Path(d,name).relative_to(root).as_posix()
            safe(path)
            names.add(path)
    require(len(set(s.casefold() for s in names))==len(names),'case collision')
    return names

def manifest(root):
    names=inventory(root)
    for p in (*CONTROLS,'CANDIDATE.txt','START-HERE.pdf','index.html',PK+'verify.py'):
        require(p in names,'missing '+p)
    meta=(root/'CANDIDATE.txt').read_text().splitlines()
    require(meta[0] in ('PK01-full','PK01-highlights') and re.fullmatch('[0-9a-f]{40}',meta[1]) and meta[2]=='HOLD','bad candidate control')
    edition,rev=meta[:2]
    rows=read(root/'manifest.csv')
    paths=[row['relative_path'] for row in rows]
    require(paths==sorted(names-CONTROLS),'missing, duplicated or extra files')
    expected=dict()
    for p,r in zip(paths,rows):
        f=root/p
        require(r['revision']==rev and r['status']=='HOLD' and r['edition']==edition,'manifest scope '+p)
        require(r['owner'] and r['scope'] and r['file_id'] and r['document'],'manifest metadata '+p)
        require(r['bytes']==str(f.stat().st_size) and r['sha256']==digest(f),'modified file '+p)
        expected[p]=r['sha256']
    expected['manifest.csv']=digest(root/'manifest.csv')
    lines=[expected[k]+'  '+k for k in sorted(expected)]
    require(lines==(root/'SHA256SUMS').read_text().splitlines(),'checksum list mismatch')
    print(edition,rev,len(rows),'payload files plus manifest.csv and SHA256SUMS validated',flush=True)
    return edition,names

class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.ids=set()
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k=='id' and v:
                self.ids.add(v)
            if k in ('href','src') and v:
                self.links.append(v)

def local(root,source,link):
    fields=urlsplit(link)
    if fields.scheme in ('https','http','mailto','data') or fields.netloc: return 0
    p=(source.parent/unquote(fields.path)).resolve()
    require(not fields.scheme and not fields.path.startswith('/') and p.is_relative_to(root) and p.exists(),'broken link '+str(source.relative_to(root))+' -> '+link)
    return 1

def links(root,names):
    total=0
    for name in sorted(names):
        f=root/name
        if name.endswith('.md'):
            for entry in re.findall(r'\]\(([^)\n]+)\)',f.read_text(encoding='utf-8')):
                if not entry.startswith('#'):
                    total+=local(root,f,entry)
        if name.endswith('.html'):
            parser=Tags()
            parser.feed(f.read_text(encoding='utf-8'))
            for entry in parser.links:
                if entry.startswith('#'):
                    if name=='index.html':
                        require(entry[1:] in parser.ids,'missing anchor '+entry)
                else:
                    total+=local(root,f,entry)
    for i,row in enumerate(read(root/PK/'Files.csv'),1):
        require(row['sequence']==f'{i:03d}' and row['permission']=='HOLD','file index status')
        total+=local(root,root/'index.html',row['relative_path'])
    inputs=('Corrections.md','Stops.csv','GateStops.csv','PacketStops.csv')
    tag=hashlib.sha256(b''.join((root/'reviews/prototype'/k).read_bytes() for k in inputs)).hexdigest().encode()
    require(tag in (root/PK/'Review-notes.pdf').read_bytes(),'stale corrective sheets')
    print(total,'relative Markdown targets, static HTML links and file index entries resolved')

def check_scope(root):
    scopes=read(root/PK/'Applicability.csv')
    expect={'Isolated instrument':'260.15','Single source':'7753.09','Compact':'32365.03','Service pool':'123.56','Expansion':'','Fit':'','Alternates':''}
    require(len(scopes)==len(expect) and {r['scope']:r['planning_cost_USD'] for r in scopes}==expect,'applicability or price drift')
    checklist=read(root/'verification/kit-deliverables.csv')
    require(len(checklist)==38 and len({r['Owner issue'] for r in checklist})==38,'incomplete checklist')
    for row in scopes:
        require((row['lot_units'],row['physical_J'],row['permissions'])==('0','0','HOLD'),'application permission')
        local(root,root/'index.html',row['record'])
    for row in checklist:
        require(row['Status']=='HOLD' and not row['Reviewed by'],'unchecked approval')
        if row['Evidence path']:
            local(root,root/'index.html',row['Evidence path'])
    stages=read(root/DECISIONS)
    require(len(stages)==6 and all(r['decision']==('PENDING' if i==0 else 'HOLD') and r['ceiling_now'].startswith('0 ') and not r['reviewer'] for i,r in enumerate(stages)),'stage progression')
    fixtures=read(root/'manufacturing/build-test/Fixtures.csv')
    require([r['gate'] for r in fixtures]==[f'G{i:02}' for i in range(1,18)] and all(r['status']=='HOLD' and r['permitted_J']=='0' for r in fixtures),'fixture decision')
    require(not read(root/'studies/stage-permissions/Decision.csv'),'signed stage form in review tree')
    rec=read(root/'manufacturing/build-test/Route.csv')
    require(len(rec)==138 and (rec[99]['subject'],rec[99]['card'])==('S02','A09'),'sequence drift')
    tests=read(root/'manufacturing/build-test/Tests.csv')
    require({r['id'] for r in tests}-{r['card'] for r in rec}=={'T40','T41'},'missing test or mixed expansion')
    require(all(r['status']=='HOLD' for r in rec) and all(r['status']==('EXCLUDED' if r['id'] in ('T40','T41') else 'HOLD') for r in tests),'unsafe test route')
    for row in read(root/'manufacturing/purchasing/Allocation.csv'):
        for k in ('source','drawing'):
            if row[k]:
                local(root,root/'index.html',row[k])
    print('61 omission checks, six stage records, 17 gates, 138 route entries, 45 cards and allocation source links checked')

CHECKS=(
    'studies/active-checks/check.py',
    'studies/requirements/check.py',
    'studies/stage-permissions/check.py',
    'reviews/architecture/audit.py',
    'reviews/prototype/audit.py',
    'manufacturing/pcba/verify.py',
    'manufacturing/purchasing/verify.py',
    'manufacturing/build-test/verify.py',
    'studies/inert-evidence/plan.py',
    'studies/fit-remedy/audit.py',
)

def desk(root):
    from hub import render
    for f,s in render().items():
        require((root/f).read_bytes()==s.encode('utf-8'),'stale desk index '+f)
    check_scope(root)
    for script in CHECKS:
        print('---',script,flush=True)
        subprocess.run([sys.executable,'-B',script],cwd=root,check=True)
    print('Desk checks complete. No physical evidence or authority.')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--desk',action='store_true',help='run the full desk suite after integrity checks')
    ap.add_argument('--check-release',action='store_true',help='intentionally deny release')
    args=ap.parse_args()
    require(__debug__,'rerun without Python optimization')
    if (ROOT/'.git').exists() and not any((ROOT/p).exists() for p in CONTROLS|{'CANDIDATE.txt'}):
        edition='checkout'
        names=set(subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().strip('\0').split('\0'))
        names.update(['index.html','README.md','BUILD_PACKAGE.md',PK+'README.md'])
        print('Git working tree. No archive identity or completeness claim.')
    else:
        edition,names=manifest(ROOT)
    links(ROOT,names)
    if args.desk:
        require(edition!='PK01-highlights','full edition required for --desk')
        desk(ROOT)
    if args.check_release:
        print('DENIED. PK01 is an unsigned review. No release path.',file=sys.stderr)
        return 3
    print('HOLD | 0 units | 0 J | no approved lot, programming, physical work or power.')
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,KeyError,IndexError,subprocess.CalledProcessError) as e:
        sys.exit('STOP. '+str(e))
