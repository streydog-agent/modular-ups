"""Regenerate the distributed Control physical project from native source."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from substrate import HERE, Board, project, hierarchy, fill, drc, k
import shutil
import wiring
import assembly
import copper
import freeze
import geometry
import legend
import stack
import packages
import placement
import signals


def stage(folder,*,models=False):
    project(folder,chr(36)+'{KIPRJMOD}')
    if models:
        shutil.copytree(HERE/'Shapes',folder/'Shapes',dirs_exist_ok=True)
    packages.prepare(folder,write=True,models=models)
    b=Board(hierarchy(folder),libs=folder)
    placement.all_parts(b)
    copper.all_routes(b)
    return b


def verify(folder,b,write,partial):
    path=folder/'Control.kicad_pcb'
    b.save(path)
    pcb=fill(path)
    stack.verify(path)
    findings=drc(folder)
    assert not findings['schematic_parity'],findings['schematic_parity'][:2]
    if partial:
        # The partial stage deliberately ends at two future branch sites.
        # Neither is permitted to remain open on the completed board.
        expected={'track_dangling':'RAILS_OK', 'via_dangling':'TEST_FIRE'}
        assert len(findings['violations'])==2,findings['violations'][:3]
        for item in findings['violations']:
            assert expected.pop(item['type']) in item['items'][0]['description']
        assert not expected
    else:
        assert not findings['violations'],findings['violations'][:3]
        assert not findings['unconnected_items'],findings['unconnected_items'][:3]
    gaps=geometry.mask_gaps(pcb)
    assert gaps[0][0]>=(.15 if partial else .20),gaps[:3]
    assembly.extract(pcb,write)
    print(len(pcb.GetFootprints()),'sites,',len(gaps),'vias, minimum mask opening to annulus',
          gaps[0][0],'mm, open items',len(findings['unconnected_items']))


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--work',type=Path,help='Empty build directory outside the checkout')
    ap.add_argument('--write',action='store_true',help='Install checked project and schedules')
    route=ap.add_mutually_exclusive_group()
    route.add_argument('--solve',action='store_true',help='Start a new global route from the fixed stage')
    route.add_argument('--fixed',action='store_true',help='Only exercise explicit copper and placement')
    args=ap.parse_args()
    freeze.check()
    with TemporaryDirectory() as tmp:
        folder=args.work.resolve() if args.work else Path(tmp)
        assert not folder.is_relative_to(HERE.parents[1])
        b=stage(folder,models=not args.fixed)
        if args.solve:
            signals.tasks(b).run(folder/'solver',rounds=110,polish=4)
            wiring.persist(folder/'solver',folder/'Tracks.csv')
        elif not args.fixed:
            wiring.install(b,wiring.load(HERE/'Tracks.csv'))
        if not args.fixed:
            legend.apply(b)
        verify(folder,b,args.write,args.fixed)
        if not args.fixed and (args.write or not args.solve):
            packages.prepare(HERE,write=args.write)
            for name in ('Control.kicad_pcb','Control.kicad_pro','fp-lib-table'):
                if args.write:
                    shutil.copyfile(folder/name,HERE/name)
                assert (folder/name).read_bytes()==(HERE/name).read_bytes(),f'Stale {name}'
            if args.solve and args.write:
                shutil.copyfile(folder/'Tracks.csv',HERE/'Tracks.csv')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    main()
