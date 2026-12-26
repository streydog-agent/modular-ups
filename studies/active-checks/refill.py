"""Diagnostic only. Characterize KiCad 9.0.2's refill of the reference PGND, without a tolerance."""
from decimal import Decimal
from difflib import SequenceMatcher
from pathlib import Path
import csv
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1]/'consolidation/power'
PRIMARY = '672970655da19e36bd5ac5d18a41f119e6e0cbe0018f79ea8ef3c926ed6c3757'
REFILL = '8b9f9dbc8401116b4e6c03254d0896fed6883026cd1854fca1e4db5e13b5ed36'
XYZ = rb'\(xy ([-.0-9]+) ([-.0-9]+)\)'


def compare(a,b):
    assert hashlib.sha256(a).hexdigest()==PRIMARY
    assert hashlib.sha256(b).hexdigest()==REFILL
    def contour(data):
        # One filled polygon in a named zone. Require all the remaining bytes identical.
        start = data.index(b'\n\t(zone\n\t\t(net 3)\n\t\t(net_name "/PGND")\n\t\t(layer "In1.Cu")')
        begin = data.index(b'\n\t\t(filled_polygon',start)
        end = data.index(b'\n\t\t)',begin)
        pts = data.index(b'\n\t\t\t(pts',begin)
        return data[:pts]+data[end:], [tuple(int(Decimal(x.decode())*1000000) for x in pair)
                                       for pair in re.findall(XYZ,data[pts:end])]
    ra,x=contour(a)
    rb,y=contour(b)
    assert ra==rb
    f=io.StringIO()
    table=csv.writer(f,lineterminator='\n')
    table.writerow('start_nm original_nm refill_nm end_nm max_vertex_to_opposite_polyline_nm release'.split())
    for op,i,j,k,l in SequenceMatcher(a=x,b=y,autojunk=False).get_opcodes():
        if op=='equal':
            continue
        u,v=x[i-1:j+1],y[k-1:l+1]
        assert u[0]==v[0] and u[-1]==v[-1]
        def distance(p,a,b):
            x,y=p[0]-a[0],p[1]-a[1]
            dx,dy=b[0]-a[0],b[1]-a[1]
            t=min(1,max(0,(x*dx+y*dy)/(dx*dx+dy*dy)))
            return math.hypot(x-dx*t,y-dy*t)
        maximum=max(min(distance(p,a,b) for a,b in zip(dst,dst[1:]))
                    for src,dst in ((u,v),(v,u)) for p in src)
        def points(seq):
            return ' / '.join(str(x)+' '+str(y) for x,y in seq)
        table.writerow([points(u[:1]),points(u[1:-1]),points(v[1:-1]),points(u[-1:]),f'{maximum:.6f}','HOLD'])
    return f.getvalue()


def probe(work):
    # Imported only after choosing an isolated home.
    import pcbnew as p
    base=work/'Power.kicad_pcb'
    before=base.read_bytes()
    board=p.LoadBoard(str(base))
    board.BuildConnectivity()
    p.ZONE_FILLER(board).Fill(board.Zones())
    p.SaveBoard(str(base),board)
    after=base.read_bytes()
    print('Refilled',hashlib.sha256(after).hexdigest(), file=sys.stderr)
    # Restore project rules after SWIG save, never copy a changed PCB back.
    shutil.copy(SOURCE/'Power.kicad_pro',work)
    path=work/'drc.json'
    subprocess.run(['kicad-cli','pcb','drc','--format','json','--severity-all','--all-track-errors',
                    '--schematic-parity','-o',str(path),str(base)],check=True,stdout=sys.stderr)
    report=json.loads(path.read_text())
    if report["violations"]: print(report["violations"][0],file=sys.stderr)
    assert all(report[k]==[] for k in ('unconnected_items','schematic_parity','violations'))
    return compare(before,after)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    with tempfile.TemporaryDirectory() as td:
        work=Path(td).resolve()
        for k in ['HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME','XDG_DATA_HOME','XDG_RUNTIME_DIR']:
            os.environ[k]=td
        for folder in ('boost/Boost.pretty','control/WireHands.pretty'):
            shutil.copytree(SOURCE.parent/folder,work/folder)
        shutil.copytree(SOURCE,work/'Power',ignore=shutil.ignore_patterns('*.kicad_prl'))
        report=probe(work/'Power')
        if sys.argv[1:]==['--report']:
            print(report,end='')
        else:
            assert report==(HERE/'Pour.csv').read_text()
            print('Known refill difference reproduced. HOLD.')
