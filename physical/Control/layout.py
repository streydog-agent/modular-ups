"""Regenerate the distributed Control physical project from native source."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from substrate import HERE, Board, project, hierarchy, fill, drc, k
import assembly
import copper
import freeze
import geometry
import packages
import placement
import signals


def stage(folder,*,models=False):
    project(folder,chr(36)+'{KIPRJMOD}')
    packages.prepare(folder,write=True,models=models)
    b=Board(hierarchy(folder),libs=folder)
    placement.all_parts(b)
    copper.all_routes(b)
    return b


def verify(folder,b,write,partial):
    path=folder/'Control.kicad_pcb'
    b.save(path)
    pcb=fill(path)
    findings=drc(folder)
    assert not findings['schematic_parity'],findings['schematic_parity'][:2]
    if partial:
        # The fixed routing stage ends in an explicit branch on the B33 PGOOD
        # output. Persist only placement/terminal registers from this stage.
        assert [v['type'] for v in findings['violations']]==['track_dangling'],findings['violations'][:3]
        assert 'RAILS_OK' in findings['violations'][0]['items'][0]['description']
    else:
        assert not findings['violations'],findings['violations'][:3]
        assert not findings['unconnected_items'],findings['unconnected_items'][:3]
    gaps=geometry.mask_gaps(pcb)
    assert gaps[0][0]>=.15,gaps[:3]
    assembly.extract(pcb,write)
    print(len(pcb.GetFootprints()),'sites,',len(gaps),'vias, minimum mask opening to annulus',
          gaps[0][0],'mm, open items',len(findings['unconnected_items']))


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--work',type=Path,help='Empty build directory outside the checkout')
    ap.add_argument('--write',action='store_true',help='Refresh controlled assembly registers')
    ap.add_argument('--solve',action='store_true',help='Include global routing and final DRC')
    args=ap.parse_args()
    freeze.check()
    with TemporaryDirectory() as tmp:
        folder=args.work.resolve() if args.work else Path(tmp)
        assert not folder.is_relative_to(HERE.parents[1])
        b=stage(folder)
        if args.solve:
            signals.tasks(b).run(folder/'solver',rounds=70,polish=1)
        verify(folder,b,args.write,not args.solve)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    main()
