"""Build an offline archive from checked-in sources and verify the extracted copy."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'L501-Review'
REVIEW = 'studies/inductance-review'
TEAMS = ['studies/inductance-recheck', 'studies/inductance-options']
MFG = 'manufacturing/custom-parts'
C01 = 'Winding.md Drawings.pdf Inspection.csv L501.step L501.FCStd Axis.csv Geometry.csv Mass.csv Retention.csv Sections.csv'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def checked_files():
    files = {}
    versions = []
    for group in [*TEAMS, MFG, REVIEW]:
        rev = git('log', '-1', '--format=%H', '--', group).decode().strip()
        assert len(rev) == 40, group
        versions.append(f'{rev}  {group}')
        if group in TEAMS:
            names = [p.name for p in (ROOT/group).iterdir() if p.is_file()]
            assert {'README.md', 'check.py'} <= set(names)
        elif group == MFG:
            names = C01.split()
        else:
            names = [NAME+'.html', 'README.md', 'verify.py']
        for name in names:
            src = group+'/'+name
            out = name if group == REVIEW else src
            data = git('show', f'{rev}:{src}')
            assert (ROOT/src).read_bytes()==data, src
            files[out] = data
    files['VERSIONS.txt'] = ('\n'.join(versions)+'\n').encode()
    sums = [f'{hashlib.sha256(v).hexdigest()}  {k}\n' for k,v in sorted(files.items())]
    files['SHA256SUMS.txt'] = ''.join(sums).encode()
    return files


def build(destination):
    files = checked_files()
    destination.mkdir(exist_ok=True, parents=True)
    archive = destination/(NAME+'.zip')
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)/archive.name
        with ZipFile(temp, 'w') as z:
            for name, data in sorted(files.items()):
                info = ZipInfo(NAME+'/'+name, (2026,12,26,0,0,0))
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(temp) as z:
            assert z.testzip() is None and len(z.namelist())==len(files)
            z.extractall(tmp)
        folder = Path(tmp)/NAME
        for args in [[TEAMS[0]+'/check.py', '--standalone', '--check'],
                     [TEAMS[1]+'/check.py', '--check'], ['verify.py']]:
            subprocess.run([sys.executable,'-B',*args],cwd=folder,check=True)
        for k,v in files.items():
            assert (folder/k).read_bytes()==v, k
        archive.write_bytes(temp.read_bytes())
        (destination/(NAME+'.html')).write_bytes(files[NAME+'.html'])
        assert archive.read_bytes()==temp.read_bytes()
    print(files['VERSIONS.txt'].decode(), end='')
    print(archive, len(files),'files',hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_directory',type=Path)
    build(parser.parse_args().output_directory)
