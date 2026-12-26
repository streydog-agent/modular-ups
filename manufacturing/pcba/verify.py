#!/usr/bin/env python3
"""Portable integrity and assembly audit. --native also reruns KiCad in temporary directories."""
import argparse
import json
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from boards import ATLAS, BOARDS, HERE, OUT, ROOT, SRC, digest, populations, table, write
from cam import equal, read_cam, read_gbr, stencil
from crosscheck import check_signals, purchase, stack
from sourcing import unresolved

MANIFEST = HERE/'Payload.csv'


def inspect_board(n,sites,out):
    scene = sites['items']
    layers,holes,index = read_cam(out/'cam',n)
    assert all(not p.name.endswith('.gbrjob') for p in (out/'cam').iterdir())
    equal('CAM register', [tuple(row.values()) for row in table(out/'Plots.csv')],[tuple(map(str,row)) for row in index])
    xml = ET.parse(out/'Circuit.xml')
    pins = {(node.get('ref'),node.get('pin'),net.get('name')) for net in xml.findall('nets/net') for node in net.findall('node')}
    pads = table(out/'Pads.csv')
    equal('PCB to schematic',pins,{(p['ref'],p['pin'],p['net']) for p in pads if p['pin']})
    assert len(xml.findall('components/comp'))==len(scene)
    for e in xml.findall('components/comp'):
        item = scene[e.get('ref')]
        assert item['value']==e.findtext('value') and item['fp']==e.findtext('footprint')
        assert (item['status']=='DNP')==(e.find('property[@name="dnp"]') is not None)
    for face in 'FB':
        expected = [(r,p[0],p[1],round((p[2]+a['x0'])*1e6),round((p[3]+a['y0'])*1e6))
                    for r,a in scene.items() for p in a['pads'] if p[0] and face in p[8]]
        equal(n+' copper',expected,[(r,p,net,x,y) for r,p,net,x,y,_ in layers[face+'.Cu'] if p])
        deposited = Counter(stencil(f)[0] for f in layers[face+'.Paste'])
        assert set(deposited)=={r for r,a in scene.items() if a['op']=='SMT' and a['side']==('top' if face=='F' else 'bottom')},'paste population'
    positions = []
    for side in ('top','bottom'):
        for p in table(out/(side+'.csv')):
            assert p['Side']==side
            g = scene[p['Ref']]
            assert (p['Side'],p['Val'],p['Package'])==(g['side'],g['value'],g['fp'].split(':')[1])
            assert round(float(p['PosX'])-g['x0'],6)==g['u'] and round(-float(p['PosY'])-g['y0'],6)==g['v'],'placement origin'
            assert float(p['Rot'])==g['rot']
            positions.append(p['Ref'])
    equal('placed configuration',positions,[r for r,g in scene.items() if g['status']=='FIT'])
    assembly = table(out/'Assembly.csv')
    equal('assembly', [r['reference'] for r in assembly], scene.keys())
    assert all(r['status']==scene[r['reference']]['status'] and r['release']=='HOLD' for r in assembly),'assembly population'
    assert sum(int(r['count']) for r in table(out/'Drill.csv'))==len(holes)
    assert all(not s['violations'] for s in json.loads((out/'ERC.json').read_text())['sheets'])
    drc = json.loads((out/'DRC.json').read_text())
    assert not any(drc[k] for k in ['violations','unconnected_items','schematic_parity'])


def attacks(data):
    # Test semantics without relying on a checksum failure.
    cases = [('missing copper','Control','cam/Control-In4_Cu.gbr','layer set'),
             ('flipped rear','Power','bottom.csv','placement origin'),
             ('fitted link','Supervisor','Assembly.csv','assembly population'),
             ('returned aperture','Control','cam/Control-B_Paste.gbr','paste population'),
             ('missing blind span','Control','cam/Control-front-in2.drl','drill set')]
    for case,n,name,reason in cases:
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory)/n
            shutil.copytree(OUT/n,base)
            file=base/name
            if case.startswith('missing'):
                file.unlink()
            else:
                s=file.read_text()
                if case=='flipped rear':
                    altered=s.replace(',4.000000,-45.500000,',',64.000000,-45.500000,',1)
                elif case=='fitted link':
                    altered=s.replace(',DNP,',',FIT,',1)
                else:
                    altered=s.replace('X111800000Y-119175000D03*\n','',1).replace('%TO.C,JP602*%','%TO.C,JP602*%\nX128275000Y-115900000D03*',1)
                assert s!=altered
                file.write_text(altered)
            try:
                inspect_board(n,data[n],base)
            except (AssertionError,ValueError) as err:
                assert reason in str(err),(case,str(err))
                print('Rejected',case,'/',reason)
            else:
                raise RuntimeError('Fault accepted: '+case)


def compare_fresh(n,source):
    from export import native,suppress
    from inspect_boards import audit
    scene,summary,opens = audit(n,source)
    recorded = next(r for r in table(HERE/'Inventory.csv') if r['board']==n)
    assert list(recorded.values())==list(map(str,summary))
    equal('open locations',[tuple(r.values()) for r in table(HERE/'OpenLinks.csv') if r['board']==n],
          [tuple(map(str,r)) for r in opens])
    offline = json.loads((ATLAS/'data.js').read_text().split('=',1)[1].rstrip(';\n'))[n]
    for g in offline['items'].values():
        g.pop('ports',None)
    assert json.loads(json.dumps(scene))==offline,n
    with tempfile.TemporaryDirectory() as work:
        project = Path(work)/'input'
        project.mkdir()
        origin = SRC/BOARDS[n][1]
        for r in table(HERE/'Inputs.csv'):
            original = ROOT/r['path']
            if original.is_relative_to(origin):
                dest = project/original.relative_to(origin)
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(original,dest)
        regenerated = Path(work)/'out'
        native(n,project,regenerated)
        ref = OUT/n
        clean = lambda s: re.sub(r'<date>.*?</date>', '',s)
        assert clean((regenerated/'Circuit.xml').read_text())==clean((ref/'Circuit.xml').read_text())
        for file in (ref/'cam').iterdir():
            raw = regenerated/'cam'/file.name
            if file.name.endswith('_Paste.gbr'):
                side='Top' if '-F_' in file.name else 'Bot'
                flashes,_ = read_gbr(raw,'Paste,'+side,n)
                expected = [(r['ref'],round((float(r['u_mm'])+BOARDS[n][2])*1e6),round((float(r['v_mm'])+BOARDS[n][3])*1e6))
                            for r in table(HERE/'OpenLinks.csv') if r['board']==n and r['face']==('F' if side=='Top' else 'B') and r['raw_paste']=='1']
                equal('raw omitted flashes',[(r,x,y) for r,_,_,x,y,_ in flashes if r in BOARDS[n][-1]],expected)
                suppress(raw,BOARDS[n][-1])
            def stable(path):
                return [line for line in path.read_text().splitlines() if 'TF.CreationDate,' not in line and
                        not line.startswith(('G04 Created by KiCad','; DRILL file'))]
            assert stable(file)==stable(raw),file


def payload():
    for base in [HERE,ATLAS]:
        for f in sorted(base.rglob('*')):
            if not f.is_file() or f==MANIFEST or '__pycache__' in f.parts:
                continue
            n = f.relative_to(OUT).parts[0] if f.is_relative_to(OUT) else 'all'
            yield str(f.relative_to(ROOT)),n,BOARDS[n][0] if n!='all' else 'PCBA-01',str(f.stat().st_size),digest(f),'HOLD'


def check(native=False,record=False):
    if not __debug__:
        raise RuntimeError('Verification requires assertions. Disable Python optimization.')
    for r in table(HERE/'Inputs.csv'):
        p=ROOT/r['path']
        assert digest(p)==r['sha256'],p
    atlas = json.loads((ATLAS/'data.js').read_text().split('=',1)[1].rstrip(';\n'))
    assert list(atlas)==list(BOARDS)
    procurement = table(HERE/'Procurement.csv')
    expected = []
    for n,source in populations():
        inspect_board(n,atlas[n],OUT/n)
        for ref,row in source.items():
            if n=='Carrier':
                row[3:5]=[atlas[n]['items'][ref]['value'],atlas[n]['items'][ref]['fp']]
            expected.append(tuple(map(str,row[:-1])))
        if native:
            compare_fresh(n,source)
    equal('procurement', [tuple(row.values()) for row in procurement], expected)
    equal('stack', [tuple(row.values()) for row in table(HERE/'Stack.csv')],[tuple(map(str,r)) for n in BOARDS for r in stack(n)])
    checks,cuts=check_signals(atlas)
    for table_name,wanted in [('Cut',cuts),('Bindings',checks),('Packages',purchase(atlas))]:
        equal(table_name,[tuple(row.values()) for row in table(HERE/(table_name+'.csv'))],[tuple(map(str,r)) for r in wanted])
    assert len(procurement)==765
    equal('sourcing groups',[tuple(r.values()) for r in table(HERE/'Unresolved.csv')],[tuple(map(str,r)) for r in unresolved()])
    assert sum(int(r['compact_review']) for r in procurement)==1249
    assert sum(int(r['single_review']) for r in procurement)==347
    assert sum(int(r['instrument_review']) for r in procurement)==191
    assert sum(int(r['compact_review']) for r in procurement if r['candidate']=='APL90A821LH080')==3
    assert not any(r['reference']=='C503' for r in procurement)
    if native:
        from pin_review import examine
        equal('stock symbols',[tuple(r.values()) for r in table(HERE/'Stock.csv')],[tuple(map(str,r)) for r in examine()])
    attacks(atlas)
    if record:
        if not native:
            raise RuntimeError('Create the manifest only with --native')
        write(MANIFEST,'path board revision bytes sha256 release',payload())
    equal('payload hashes', [tuple(r.values()) for r in table(MANIFEST)],payload())
    print('Six designs, ten board instances. Review only. Manufacturing and power remain on HOLD.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',action='store_true',help='Repeat CAD comparison and replot to temporary storage')
    parser.add_argument('--record',action='store_true',help='Refresh inventory for a new review snapshot')
    args=parser.parse_args()
    check(args.native,args.record)
