"""Re-run KiCad without modifying design files. No suppressed report rows."""
import csv, subprocess, tempfile, json, os, sys
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
os.chdir(root)
atlas=json.loads(Path('boards/review/geometry.json').read_text())
rows=[]
def run(*args):
    cp=subprocess.run(['kicad-cli',*args],capture_output=True,text=True)
    if cp.returncode:raise RuntimeError(cp.stdout+cp.stderr)
def load(fn):return json.loads(fn.read_text())
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for b in atlas:
        board=Path('boards/review')/b['path']
        sch=board.with_suffix('.kicad_sch')
        cfg=load(board.with_suffix('.kicad_pro'))['board']['design_settings']
        assert not cfg.get('drc_exclusions',[])
        run('sch','erc','--severity-all','--format','json','-o',d/'e',sch)
        run('pcb','drc','--all-track-errors','--schematic-parity','--severity-all','--format','json','-o',d/'d',board)
        run('sch','export','netlist','--format','kicadxml','-o',d/'n',sch)
        dr=load(d/'d'); er=load(d/'e')
        numbers=[sum(len(x['violations']) for x in er['sheets'])]+[len(dr[x]) for x in ('violations','unconnected_items','schematic_parity')]
        assert not any(numbers),(board,numbers,dr,er)
        schpins={(n.get('ref'),n.get('pin')):w.get('name') for w in ET.parse(d/'n').findall('nets/net') for n in w.findall('node')}
        pads={(r,num):net for r,num,net,*_ in b['pads'] if num}
        def normalized(t):return t.lstrip('/') if not t.startswith('unconnected-') else 'NC'
        mismatches=[(k,pads.get(k),schpins.get(k)) for k in set(pads)|set(schpins) if normalized(pads.get(k,''))!=normalized(schpins.get(k,''))]
        assert not mismatches,(board,mismatches[:6])
        row=[board.stem,dr['kicad_version'],len(b['parts']),len(pads),len(b['tracks']),len(b['vias']),len(b['layers']),*numbers,'HOLD']
        print(*row,flush=True);rows.append(row)
target=Path('boards/review/Native.csv')
header='card,KiCad,footprints,numbered_pads,trace_segments,vias,layers,ERC,DRC,unconnected,parity,release'
text=header+'\n'+''.join(','.join(map(str,r))+'\n' for r in rows)
if '--record' in sys.argv:target.write_text(text)
else:assert target.read_text()==text
