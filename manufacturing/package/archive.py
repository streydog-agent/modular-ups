"""Create and challenge PK01 ZIPs from committed bytes. Python 3.11+, Git and tar."""
import argparse
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import hub
from verify import ROOT,PK,Tags,read,require,digest,inventory,manifest

GROUPS=[
 ('studies/power-remedy/','Power conversion','R2 study only'),
 ('studies/fit-remedy/','Mechanical','FM01 study only'),
 ('studies/shunt-selection/','Analog','Q01 study only'),
 ('manufacturing/harnesses/CAN','Harness','CAN study only'),
 ('manufacturing/pcba/','PCB manufacturing','PCBA-01 compact'),
 ('manufacturing/purchasing/','Purchasing','P01 separate scenarios'),
 ('manufacturing/build-test/','Verification','BT01 separate stages'),
 ('manufacturing/harnesses/','Harness','H01-H08 W01'),
 ('manufacturing/custom-parts/','Power and thermal','C01'),
 ('manufacturing/package/','Release engineering','PK01 all scopes'),
 ('manufacturing/','Mechanical','M01 K01'),
 ('consolidation/source-integration/','Power and control','R1'),
 ('consolidation/controller/','Controller','R0'),
 ('consolidation/head/','Clock','S18 front'),
 ('consolidation/interfaces/','System electrical','I1'),
 ('consolidation/tail/','System electrical','Combined tail'),
 ('consolidation/','Design history','Control C and earlier'),
 ('compact-atlas/','PCB manufacturing','PCBA-01 compact'),
 ('compact-kit/','Mechanical','K01 compact'),
 ('housings/','Mechanical','M01'),
 ('firmware/kit/','Embedded','Inhibited diagnostics'),
 ('studies/inert-evidence/','Mechanical verification','IE01 plan'),
 ('studies/','Engineering','Separate study or verification'),
 ('reviews/','Design review','Unsigned evidence'),
 ('engineering/','Systems','Requirements and decisions'),
 ('verification/','Verification','All scopes'),
 ('references/','Systems','Reference requirements'),
]
def classify(p):
    for prefix,owner,scope in GROUPS:
        if p.startswith(prefix):
            return owner,scope
    if '/' not in p and p!='REV_D.md':
        return 'Release engineering','PK01 all scopes'
    return 'Design history','Reference only'
def control_files(root,rev,lite):
    edition='PK01-highlights' if lite else 'PK01-full'
    ident=f'{edition}\n{rev}\nHOLD\n'
    ident+='Modular UPS | Engineering review only | 0 units | 0 J\n'
    ident+='No physical work, purchase, programming or operation. No signatures.\n'
    ident+='Read START-HERE.pdf and open index.html. Preserve the original.\n'
    ident+='Compare the external ZIP digest first. Verify from the extraction root.\n'
    ident+='python3 -B manufacturing/package/verify.py'+('' if lite else ' --desk')+'\n'
    if lite:
        ident+='Excerpts only. Underlying citations, native files and desk checks require the full edition.\n'
    (root/'CANDIDATE.txt').write_text(ident)
    pairs={}
    files=sorted(inventory(root))
    with (root/'manifest.csv').open('x',encoding='utf-8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('file_id document relative_path revision edition owner scope status bytes sha256'.split())
        for i,name in enumerate(files,1):
            q=root/name
            pairs[name]=digest(q)
            writer.writerow((f'PK01-{i:05d}',q.name,name,rev,edition,*classify(name),'HOLD',q.stat().st_size,pairs[name]))
    pairs['manifest.csv']=digest(root/'manifest.csv')
    (root/'SHA256SUMS').write_text(''.join(pairs[k]+'  '+k+'\n' for k in sorted(pairs)))
    return edition
def brief(full,root):
    outputs=hub.render(True)
    for p,s in outputs.items():
        (root/p).parent.mkdir(parents=True,exist_ok=True)
        (root/p).write_text(s,encoding='utf-8')
    parser=Tags()
    parser.feed(outputs['index.html'])
    files={k for k in parser.links if not k.startswith('#')}
    files.update(['compact-atlas/data.js','compact-atlas/atlas.js',PK+'verify.py'])
    for name in sorted(files-set(outputs)):
        (root/name).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(full/name,root/name)
def write_zip(root,out,rev,lite):
    edition=control_files(root,rev,lite)
    filename='Modular-UPS-'+('Highlights' if lite else 'Review')
    path=out/(filename+'.zip')
    print('Creating',edition,'at',rev,flush=True)
    with zipfile.ZipFile(path,'x') as z:
        for p in sorted(inventory(root)):
            meta=zipfile.ZipInfo('Modular-UPS-'+edition+'-'+rev[:12]+'/'+p,(1980,1,1,0,0,0))
            meta.create_system=3
            meta.external_attr=(0o100755 if (root/p).stat().st_mode & 0o111 else 0o100644)<<16
            z.writestr(meta,(root/p).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=4)
    print('Verifying fresh extraction',path.name,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(path) as z:
            z.extractall(tmp)
        extracted,=Path(tmp).iterdir()
        cmd=[sys.executable,'-B',PK+'verify.py']
        subprocess.run(cmd+([] if lite else ['--desk']),cwd=extracted,check=True)
        require(subprocess.run(cmd+['--check-release'],cwd=extracted).returncode==3,'expected denied release')
        # Only mutate the isolated copy after all positive checks and the denial test.
        q=extracted/'manufacturing/purchasing/Order.csv'
        data=q.read_bytes()
        require(b',0,HOLD' in data,'quantity sentinel')
        q.write_bytes(data.replace(b',0,HOLD',b',1,HOLD',1))
        try:
            manifest(extracted)
        except ValueError as e:
            require(str(e)=='modified file manufacturing/purchasing/Order.csv',str(e))
            print('REJECT | changed release quantity on extracted copy')
        else:
            raise ValueError('corruption undetected')
    line=digest(path)+'  '+path.name+'\n'
    (out/(path.name+'.sha256')).write_text(line)
    print(line,end='',flush=True)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path,help='external output directory with unused ZIP names')
    args=ap.parse_args()
    out=args.directory.resolve()
    require(__debug__ and not out.is_relative_to(ROOT),'use an external directory and assertions')
    out.mkdir(parents=True,exist_ok=True)
    rev=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    with tempfile.TemporaryDirectory() as tmp:
        full=Path(tmp)/'full';lite=Path(tmp)/'highlights'
        full.mkdir()
        with subprocess.Popen(['git','archive','--format=tar',rev],cwd=ROOT,stdout=subprocess.PIPE) as git:
            subprocess.run(['tar','-xf','-'],cwd=full,stdin=git.stdout,check=True)
            require(git.wait()==0,'git archive failed')
        manifest_paths=set(subprocess.check_output(['git','ls-tree','-r','--name-only',rev],cwd=ROOT,text=True).splitlines())
        require(inventory(full)==manifest_paths,'source snapshot differs from tracked paths')
        for name in ('archive.py','verify.py','hub.py','home.html.in'):
            require(digest(full/PK/name)==digest(ROOT/PK/name),'packaging code differs from HEAD')
        for p,s in hub.render().items():
            require((full/p).read_bytes()==s.encode(),'stale committed index '+p)
        brief(full,lite)
        write_zip(full,out,rev,False)
        write_zip(lite,out,rev,True)
if __name__=='__main__':
    main()
