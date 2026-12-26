#!/usr/bin/python3
"""Read only the six selected projects. Regenerate HOLD CAM and placement data in a disposable checkout."""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from boards import BOARDS, HERE, SRC, OUT, ROOT, AUX, copper, write, digest


def invoke(args, destination, design, **kwargs):
    subprocess.run(['kicad-cli',*args.split(),'-o',str(destination),str(design)],
                   check=True, stdout=subprocess.PIPE, **kwargs)


def suppress(path, open_links):
    """Remove only explicit KiCad D03 flashes for open links. No other geometry changes."""
    original = path.read_text()
    ref = ''
    output = []
    for line in original.splitlines(keepends=True):
        if line.startswith('%TO.C,'):
            ref = line[6:].split('*')[0]
        if line.startswith('%TD*'):
            ref = ''
        if ref in open_links and re.fullmatch(r'X-?\d+Y-?\d+D03\*\s*',line):
            continue
        output.append(line)
    path.write_text(''.join(output))


def native(name, prj, out):
    out.mkdir(parents=True,exist_ok=True)
    board = prj/(name+'.kicad_pcb')
    sheet = prj/(name+'.kicad_sch')
    invoke('sch erc --severity-all --format json --exit-code-violations',out/'ERC.json',sheet)
    invoke('pcb drc --all-track-errors --schematic-parity --severity-all --format json --exit-code-violations',out/'DRC.json',board)
    invoke('sch export netlist --format kicadxml',out/'Circuit.xml',sheet)
    net = out/'Circuit.xml'
    net.write_text(net.read_text().replace(str(prj)+'/', 'consolidation/'+BOARDS[name][1]+'/').replace('/usr/share/kicad/', 'manufacturing/pcba/KiCad/'))
    invoke('pcb export pos --format csv --units mm --exclude-dnp',out/'tmp.csv',board)
    layers = ','.join(copper(name)+AUX)
    cam = out/'cam'
    cam.mkdir(exist_ok=True)
    invoke('pcb export gerbers --no-protel-ext --subtract-soldermask -l '+layers,str(cam)+'/',board)
    invoke('pcb export drill --excellon-separate-th',str(cam)+'/',board)


def export_all():
    assert subprocess.check_output(['kicad-cli','version'],text=True).strip()=='9.0.2'
    stock = Path('/usr/share/kicad')
    files = set()
    for name,(rev,directory,*_) in BOARDS.items():
        print('Checking',name,rev,flush=True)
        out = OUT/name
        project = SRC/directory
        temp = tempfile.TemporaryDirectory()
        prj = Path(temp.name)/project.name
        prj.mkdir()
        for pattern in ('*.kicad_pro','*.kicad_sch','*.kicad_pcb','*.kicad_sym','*.kicad_dru','*lib-table',
                        '*.pretty/*.kicad_mod','Models/*.step','Shapes/*.step','Quarter.step'):
            for item in project.glob(pattern):
                dest = prj/item.relative_to(project)
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(item,dest)
                files.add(item)
        required = [Path('footprints')/(lib+'.pretty')/(part+'.kicad_mod')
                    for lib,part in re.findall(r'\(footprint "([^":]+):([^"]+)"',(prj/(name+'.kicad_pcb')).read_text())
                    if not (prj/(lib+'.pretty')).exists()]
        required += [Path('symbols')/p for p in re.findall(r'KICAD9_SYMBOL_DIR\}/([^"]+)',(prj/'sym-lib-table').read_text())]
        for p in set(required):
            dest = HERE/'KiCad'/p
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(stock/p,dest)
            files.add(dest)
        native(name,prj,out)
        invoke('sch export pdf --exclude-pdf-metadata',out/'Schematic.pdf',prj/(name+'.kicad_sch'))
        for path in (out/'cam').glob('*_Paste.gbr'):
            suppress(path,BOARDS[name][-1])
        temp.cleanup()
    files.update(SRC/p for p in ['source-integration/Population.csv','source-integration/Index.csv','controller/Parts.csv',
                                 'controller/variants/Compact.csv','controller/variants/Instrument.csv','head/parts.csv',
                                 'tail/parts.csv','interfaces/Parts.csv','interfaces/Terminals.csv','interfaces/Pins.csv',
                                 'interfaces/Bindings.csv'])
    write(HERE/'Inputs.csv','path sha256',[(f.relative_to(ROOT),digest(f)) for f in sorted(files)])


if __name__=='__main__':
    export_all()
