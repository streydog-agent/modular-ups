"""Cold review of a stored board plus the real production hierarchy."""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
import hashlib
import re
import shutil

from substrate import k,HERE,SOURCE,CIRCUIT,DNP,MOUNTS,drc,hierarchy
import assembly
import audit
import dfm
import freeze
import packages
import paths
import rules
import stack


def native(pcb,source):
    """Compare each full label, pad, net, UUID path and population independently."""
    tree=ElementTree.parse(source)
    root=re.search(r'\(uuid "([^"]+)"\)',(SOURCE/'Control.kicad_sch').read_text())[1]
    symbols={s.get('ref'):s for s in tree.iterfind('./components/comp')}
    assert set(symbols)==CIRCUIT.keys()
    expected={}
    for net in tree.iterfind('./nets/net'):
        for node in net.findall('node'):
            pair=node.get('ref'),node.get('pin')
            assert pair not in expected
            expected[pair]=net.get('name'),node.get('pinfunction',''),node.get('pintype','')
    assert len(expected)==1069
    nc=0
    for f in pcb.GetFootprints():
        ref=f.GetReference()
        if ref in MOUNTS:
            assert f.IsBoardOnly()
            continue
        symbol=symbols.pop(ref)
        assert not f.IsBoardOnly()
        row=CIRCUIT[ref]
        nets=dict(w.split('=',1) for w in row['Pin_nets'].split())
        sheet=symbol.find('sheetpath').get('tstamps').strip('/')
        assert f.GetPath().AsString().strip('/').split('/')==[root,sheet,symbol.findtext('tstamps')],ref
        assert f.GetValue()==symbol.findtext('value')==row['Value']
        assert f.GetFPIDAsString()==symbol.findtext('footprint')==row['Footprint']
        assert bool(len(f.Models()))==(row['Population']=='FIT')
        if ref in DNP:assert f.GetLocalSolderPasteMarginRatio()==-.5
        for pad in f.Pads():
            pin=pad.GetNumber()
            if not pin:continue
            assert expected.pop((ref,pin))==(pad.GetNetname(),pad.GetPinFunction(),pad.GetPinType()),(ref,pin)
            legacy=nets.pop(pin)
            if legacy=='NC':
                assert pad.GetNetname().startswith('unconnected-'),(ref,pin)
                nc+=1
            else:
                assert legacy==pad.GetNetname().rsplit('/',1)[-1],(ref,pin,legacy,pad.GetNetname())
        assert not nets,ref
    assert not expected and not symbols
    print('455 native paths and 1069 pad identities, including',nc,'marked NC pins')


def clean(found):
    for name in ('violations','unconnected_items','schematic_parity'):
        assert not found[name],(name,found[name][:3])
    print('Native DRC, opens and schematic differences all zero, KiCad',found['kicad_version'])


def adverse(work):
    """Make two intentional errors only in the disposable copy, then detect both."""
    path=work/'Control.kicad_pcb'
    board=k.LoadBoard(str(path))
    track=max((t for t in board.GetTracks() if t.GetNetname().rsplit('/',1)[-1]=='CLK_A'),
              key=lambda t:t.GetLength())
    # Delete this disposable segment while KiCad owns it. Remove transfers
    # ownership to Python and can crash pcbnew 9.0.2 during garbage collection.
    board.Delete(track)
    board.FindFootprintByReference('TP7301').SetValue('DELIBERATE_TEST_MISMATCH')
    assert k.SaveBoard(str(path),board,True)
    found=drc(work)
    assert any('CLK_A' in str(entry) for entry in found['unconnected_items']),found['unconnected_items']
    assert any('TP7301' in str(entry) for entry in found['schematic_parity']),found['schematic_parity']
    print('Adverse fixture detected the CLK_A open and TP7301 identity change')


def verify(work,exercise):
    work.mkdir(exist_ok=True,parents=True)
    freeze.check()
    packages.prepare(HERE)
    path=HERE/'Control.kicad_pcb'
    print('Control PCB SHA-256',hashlib.sha256(path.read_bytes()).hexdigest())
    stack.verify(path)
    rules.roundtrip(path)
    for name in ('Control.kicad_pcb','Control.kicad_pro','fp-lib-table'):
        shutil.copyfile(HERE/name,work/name)
    for directory in [*HERE.glob('*.pretty'),HERE/'Shapes']:
        shutil.copytree(directory,work/directory.name)
    xml=hierarchy(work)
    board=k.LoadBoard(str(path))
    native(board,xml)
    assembly.extract(board,False)
    clean(drc(work))
    assert path.read_bytes()==(work/path.name).read_bytes()
    values,issues=audit.angles(board)
    assert not any(issues.values()),issues
    print(values)
    assert paths.report(board)==(HERE/'Review'/'Paths.csv').read_text()
    bores=dfm.clearances(board)
    dfm.track_space(board)
    dfm.stencil(board,work)
    dfm.ink(board,bores)
    if exercise:
        adverse(work)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--adverse',action='store_true',help='Exercise a disposable broken board')
    args=ap.parse_args()
    with TemporaryDirectory() as folder:
        verify(Path(folder),args.adverse)
