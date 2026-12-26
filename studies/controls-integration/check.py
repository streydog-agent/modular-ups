#!/usr/bin/env python3
"""Rebuild only host tables in these studies, or compare with --check."""
import csv, io, sys, tempfile, subprocess, argparse, difflib
from pathlib import Path
from host import ROOT, HOST, compile_host

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    if not __debug__:
        raise SystemExit("assertions required")
    for folder in ('acquisition','pack-supervisor','dispatch','cold-session'):
        sys.path.insert(0,str(ROOT/'studies'/folder))
    import clamps, head, supervisor, network, allocate, integration, deadlines
    def save(name,rows):
        file=ROOT/'studies'/name
        out=io.StringIO()
        writer=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        for row in rows:
            assert row.keys()==rows[0].keys()
            writer.writerow(row)
        data=out.getvalue()
        if args.check:
            saved=file.read_bytes().decode()
            if saved!=data:
                print(''.join(difflib.unified_diff(saved.splitlines(True),data.splitlines(True)))[:2000])
                raise SystemExit(f'changed {file}')
        else:
            file.write_bytes(data.encode())
        print(f'{name} {len(rows)} rows')
    for cmd in [['sh',HOST/'test.sh'],[sys.executable,'-B',HOST/'interlocks.py'],
                [sys.executable,'-B',ROOT/'consolidation/limits/pack/test_model.py']]:
        subprocess.run(cmd,check=True)
    with tempfile.TemporaryDirectory() as wd:
        lib=compile_host(Path(wd))
        for study in (clamps,head,supervisor,network,allocate,integration,deadlines):
            study.test(lib,save)
        assert lib.authorized_w()==0
    print('PASS simulated inputs only. Zero authority. HOLD')

if __name__=='__main__':
    main()
