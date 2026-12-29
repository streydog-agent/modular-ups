"""Build or verify the KiCad 9 Power PCB from the distributed Power sheets."""
import argparse
import shutil
from tempfile import TemporaryDirectory

from board import *
from assembly import csv_exports
import packages, stack, legend
import placement, sense, gate, plates, floating, drivers, analog, signals, voltage, legs, supplies
from project import create_project
from quality import measure


MANUAL=(sense,gate,plates,floating,drivers,analog,voltage,legs,supplies)
PROJECT=('Power.kicad_pcb','Power.kicad_pro','fp-lib-table')
RSLAYERS=(F,B,I2,I3)


def save_signals(source, target):
    names=dict(line.split(' ',1) for line in (source/'route.nets').read_text().splitlines())
    assert any(' conflicts 0,' in line for line in (source/'route.log').read_text().splitlines())
    with target.open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['Net','Layer','X_mm','Y_mm','EndX_mm','EndY_mm','Width_mm','Drill_mm'])
        for line in (source/'route.out').read_text().splitlines():
            kind,key,layer,x,y,a,b,w=line.split()
            x,y,a,b,w=map(float,(x,y,a,b,w))
            if kind=='V':
                writer.writerow([names[key],'F-B',x,y,'','',w,.30])
            else:
                assert kind=='T'
                writer.writerow([names[key],('F.Cu','B.Cu','In2.Cu','In3.Cu')[int(layer)],x,y,a,b,w,''])


def install_signals(d,source):
    with source.open() as f:
        for row in csv.DictReader(f):
            label=row['Net'].split('/')[-1]
            assert d.net[label].GetNetname()==row['Net']
            a=(float(row['X_mm']),float(row['Y_mm']))
            w=float(row['Width_mm'])
            if row['Layer']=='F-B':
                d.via(label,*a,w,float(row['Drill_mm']))
            else:
                layer=d.board.GetLayerID(row['Layer'])
                assert layer in RSLAYERS
                d.track(label,layer,w,a,(float(row['EndX_mm']),float(row['EndY_mm'])))


def stage_files(folder,review):
    """Keep the canonical schematic as the only source. Stage parity beside the PCB."""
    folder.mkdir(parents=True,exist_ok=True)
    for src in sorted([*SCH.glob('*.kicad_sch'),*SCH.glob('*.kicad_sym'),SCH/'sym-lib-table']):
        shutil.copyfile(src,folder/src.name)
    for lib in sorted(HERE.glob('*.pretty')):
        shutil.copytree(lib,folder/lib.name,dirs_exist_ok=True)
    for src in (HERE/'Shapes',SCH/'Shapes'):
        dest=folder/'Shapes' if src.parent==HERE else folder.parents[1]/'electronics/Power/Shapes'
        shutil.copytree(src,dest,dirs_exist_ok=True)
    if review:
        for p in PROJECT:
            shutil.copyfile(HERE/p,folder/p)
    else:
        create_project(folder,artwork=True)
        shutil.copyfile(HERE/'fp-lib-table',folder/'fp-lib-table')


def verify(b,xml):
    doc=ET.parse(xml)
    components={c.get('ref'):c for c in doc.findall('components/comp')}
    expected={(p.get('ref'),p.get('pin')):net.get('name')
              for net in doc.findall('nets/net') for p in net.findall('node')}
    d=Layout(b)
    assert len(expected)==706 and len(components)==290
    assert set(d.f)==set(components)|SHIFT and len(b.GetFootprints())==292
    assert b.GetCopperLayerCount()==6
    for fp in set(PADS.values()):
        lib,part=fp.split(':')
        original=packages.source(fp).read_text()
        local=(HERE/(lib+'.pretty')/(part+'.kicad_mod')).read_text()
        assert packages.pads(original)==packages.pads(local) and packages.pads(original),fp
    observed={}
    fitted=0
    for ref,f in d.f.items():
        assert bool(f.IsDNP())==(ref in DNP),ref
        if ref in SHIFT:
            assert f.GetAttributes() & pcb.FP_BOARD_ONLY
        else:
            c=components[ref]
            assert f.GetFPIDAsString()==c.findtext('footprint')==PADS[ref]
            assert f.GetValue()==c.findtext('value'),ref
            props={v.get('name'):v.get('value') for v in c.findall('property')}
            assert ('dnp' in props)==(ref in DNP)
            if POP[ref]['Population']=='FIT':
                assert len(f.Models())==1,ref
                fitted+=1
        labels=set()
        for p in f.Pads():
            if not p.GetNumber():
                continue
            key=ref,p.GetNumber()
            assert p.GetNetname()==expected[key],(key,p.GetNetname(),expected[key])
            observed[key]=p.GetNetname()
            labels.add(p.GetNetname())
            if ref in DNP:
                layer=pcb.B_Paste if f.IsFlipped() else pcb.F_Paste
                if p.IsOnLayer(layer):
                    margin=xy(p.GetSolderPasteMargin(layer))
                    assert all(a+2*t<=0 for a,t in zip(xy(p.GetSize()),margin)),ref
        if ref in DNP:
            assert len(labels)==2 and '' not in labels,ref
    assert fitted==228 and observed==expected
    print('Matched 290 schematic references, 706 numbered pins and 228 fitted envelopes.')
    print('Verified all 8 DNP footprints against their original net assignments and paste-free lands.')
    return d


def refill(d,target):
    # Reload once so that the project and net class settings are active.
    # aSkipSettings prevents a fresh BOARD from overwriting the strict
    # project with the editor defaults when its PCB is saved.
    settings=target.with_suffix('.kicad_pro')
    rules=settings.read_bytes()
    assert pcb.SaveBoard(str(target),d.board,True)
    assert settings.read_bytes()==rules
    stack.inject(target)
    board=pcb.LoadBoard(str(target))
    board.BuildConnectivity()
    filler=pcb.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    assert pcb.SaveBoard(str(target),board,True)
    assert settings.read_bytes()==rules


def process(work,args):
    assert not work.is_relative_to(ROOT), 'Use a scratch tree outside this checkout'
    folder=work/'physical/Power'
    stage_files(folder,args.check)
    xml=work/'Power.xml'
    export_xml(xml)
    target=folder/PROJECT[0]
    if not args.check:
        d=Layout(fresh(xml))
        d.outline()
        placement.place(d)
        assert d.placed==set(d.f)
        for m in MANUAL:
            m.install(d)
        if args.solve:
            signals.configure(d).run(work/'solver',rounds=45,polish=2,add=False)
            save_signals(work/'solver',work/'Tracks.csv')
        else:
            shutil.copyfile(HERE/'Tracks.csv',work/'Tracks.csv')
        install_signals(d,work/'Tracks.csv')
        legend.install(d)
        refill(d,target)
    design=json.loads((folder/PROJECT[1]).read_text())['board']['design_settings']
    assert not design['drc_exclusions'] and 'ignore' not in design['rule_severities'].values()
    for rule,limit in [('min_track_width',.20),('min_clearance',.20),
                       ('min_copper_edge_clearance',.50),('min_via_annular_width',.15),
                       ('min_silk_clearance',.15),('min_text_height',1.)]:
        assert design['rules'][rule]>=limit,rule
    subprocess.run(['kicad-cli','pcb','drc','--format','json','--schematic-parity',
                    '--severity-all','--all-track-errors','--exit-code-violations',
                    '-o',str(work/'drc.json'),target.name],check=True,cwd=folder)
    issues=json.loads((work/'drc.json').read_text())
    for key in ('violations','unconnected_items','schematic_parity'):
        assert issues[key]==[],key
    b=pcb.LoadBoard(str(target))
    stack.verify(target)
    assert b.GetDesignSettings().m_HasStackup
    assert b.GetDesignSettings().GetBoardThickness()==1600000
    d=verify(b,xml)
    metrics=measure(b)
    print(metrics['overall'])
    assert metrics['overall']['ring_to_mask_below_020']==0
    (work/'quality.json').write_text(json.dumps(metrics,indent=2)+'\n')
    csv_exports(d,work)
    legend.index(d,work)
    schedules=('Assembly.csv','Terminals.csv','Pairs.csv','Polarity.csv')
    if args.check:
        for name in schedules:
            assert (work/name).read_bytes()==(HERE/name).read_bytes(),name
    elif args.write:
        for name in (*schedules,'Tracks.csv'):
            shutil.copyfile(work/name,HERE/name)
        for name in PROJECT[:2]:
            shutil.copyfile(folder/name,HERE/name)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work',type=Path)
    ap.add_argument('--solve',action='store_true',help='Explore a new small-signal candidate in scratch')
    ap.add_argument('--check',action='store_true',help='Audit the existing native file')
    ap.add_argument('--write',action='store_true',help='Install a rebuilt, reviewed route')
    args=ap.parse_args()
    if sum((args.check,args.solve,args.write))>1:
        ap.error('Choose at most one of --check, --solve and --write')
    with TemporaryDirectory() as tmp:
        process((args.work or Path(tmp)).resolve(),args)
