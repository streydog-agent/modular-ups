#!/usr/bin/python3
"""Rebuild L01 in a temporary tree. Refuse input drift before invoking pinned helpers."""
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import hashlib
import os
import sys
import tempfile

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PCBA=ROOT/'manufacturing/pcba'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    # The broader upstream inventory includes all six CAD files, local and Debian symbols,
    # footprints, STEP references used for placement and the original BOM/variant inputs.
    with (PCBA/'Inputs.csv').open() as f:
        for row in csv.DictReader(f):
            path=ROOT/row['path']
            if not path.is_file() or digest(path)!=row['sha256']:
                raise ValueError('Upstream PCBA input drift: '+row['path'])
    files={PCBA/p for p in ['Inputs.csv','boards.py','cam.py','Stack.csv','OpenLinks.csv','Inventory.csv',
                             'KiCad/footprints/COPYRIGHT','KiCad/symbols/COPYRIGHT']}
    for folder in (PCBA/'HOLD').iterdir():
        files.update(folder/n for n in ['Assembly.csv','Circuit.xml','Drill.csv','Pads.csv'])
        for suffix in ['_Paste.gbr','_Mask.gbr']:
            files.update((folder/'cam').glob('*'+suffix))
    files.update((PCBA/'HOLD/Supervisor/cam').glob('*_Cu.gbr'))
    files.add(PCBA/'HOLD/Power/cam/Power-PTH.drl')
    files.update(ROOT/p for p in [
        'consolidation/review/PinMigration.csv','consolidation/source-integration/Delta.csv',
        'consolidation/source-integration/common.py','consolidation/source-integration/feeder.py',
        'consolidation/source-integration/Sharing.csv','consolidation/source-integration/Feeder.csv',
        'consolidation/controller/layout.py','consolidation/controller/capture.py',
        'consolidation/interfaces/Assemblies.csv','manufacturing/purchasing/Allocation.csv',
        'manufacturing/harnesses/PortMap.csv','manufacturing/harnesses/Connections.csv',
        'manufacturing/harnesses/Changes.csv','reviews/architecture/Decision.csv','engineering/Signoff.csv',
        'studies/apl90-mount/Insertion.csv','studies/apl90-mount/Stack.csv',
        'studies/apl90-mount/AP90.svg','studies/board-rules/Isolation.csv'])
    return ''.join(f'{digest(p)}  {p.relative_to(ROOT)}\n' for p in sorted(files))


def package(root):
    return ''.join(f'{digest(p)}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*'))
                   if p.is_file() and p!=root/'Manifest.sha256')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',type=Path,help='Write a comparison library to a NEW external folder.')
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError('Assertions required')
    pinned=sources()
    fresh=(args.candidate or HERE/'L01').resolve()
    if args.candidate:
        if fresh.is_relative_to(ROOT) or fresh.exists():
            raise ValueError('Choose a new folder outside the checkout')
    elif pinned!=(fresh/'Inputs.sha256').read_text() or package(fresh)!=(fresh/'Manifest.sha256').read_text():
        raise ValueError('L01 input or output drift')
    with tempfile.TemporaryDirectory() as path:
        temp=Path(path)
        os.environ.update(HOME=path,XDG_CONFIG_HOME=str(temp/'config'),XDG_CACHE_HOME=str(temp/'cache'),
                          XDG_DATA_HOME=str(temp/'data'),MUPS_ROOT=str(ROOT))
        import native, physical, trial, contracts, detail
        if native.k.Version()!='9.0.2' or native.cli(temp,'version').strip()!='9.0.2':
            raise RuntimeError('KiCad 9.0.2 and matching pcbnew required')
        target=temp/'L01'
        devices=native.build(target,temp)
        out=defaultdict(list)
        nets={}
        for b in native.BOARDS:
            result=native.native(b,temp,devices)
            nets.update(physical.physical(target,temp,b,devices,result,out))
            fills=trial.refill(out,b,temp)
            if b=='Power':
                base=fills
        assert len(nets)==2265 and len(devices)==765
        assert all(abs(row[-2])<=.00001 for row in out['Refill'])
        contracts.register(out,devices,nets)
        contracts.interfaces(out,devices,nets)
        contracts.exercise(out,devices,nets)
        trial.move(temp,out,base)
        trial.supervisor(temp,out)
        board=native.k.LoadBoard(str(temp/'Power/Power.kicad_pcb'))
        detail.figure(board,out,target/'J7822.svg')
        assert [(r[0],r[1]) for r in out['Copper'] if not r[4]]==[
            ('plain-refill','In1.Cu'),('plain-refill','In4.Cu')]
        assert sum(r[-2]>0 for r in out['Supervisor'] if r[0]=='plain-refill')==10
        headers=physical.HEADERS|trial.HEADERS|contracts.HEADERS
        assert out.keys()==headers.keys()
        for key,rows in out.items():
            assert rows and all(len(r)==len(headers[key].split()) and r[-1]=='HOLD' for r in rows),key
            clean=[[0.0 if isinstance(v,float) and v==0 else v for v in row] for row in rows]
            native.write(target/(key+'.csv'),headers[key],clean)
        assert sources()==pinned
        (target/'Inputs.sha256').write_text(pinned)
        actual=package(target)
        (target/'Manifest.sha256').write_text(actual)
        if args.candidate:
            import shutil
            shutil.copytree(target,fresh)
            print('Review candidate only:',fresh)
        elif actual!=package(fresh):
            a=set(actual.splitlines())
            z=set(package(fresh).splitlines())
            raise ValueError(f'L01 replay drift: {sorted(a^z)[:12]}')
    print('L01 HOLD. Six transfers, 765 sites, 2265 pins, 16 omitted PCB links. No release.')


if __name__=='__main__':
    main()
