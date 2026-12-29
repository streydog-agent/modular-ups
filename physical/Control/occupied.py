"""Re-export Control.step and verify occupied sites and actual CAD envelopes."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import defaultdict
import csv
import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
SEAT=1.585   # KiCad model origin at front copper, under 0.015 mask
TOL=2.e-5


def fitted():
    with (HERE/'Assembly.csv').open(newline='') as f:
        records={r['Ref']:r for r in csv.DictReader(f) if r['Population']=='FIT'}
    assert len(records)==267
    return records


def verify_positions(path):
    """Check STEP placement coordinates and orientations independently of export."""
    text=path.read_text(encoding='latin1')
    xyz={i:tuple(map(float,coords.split(','))) for i,coords in re.findall(
        r"#(\d+) = (?:CARTESIAN_POINT|DIRECTION)\('',\s*\(([^)]*)\)\);",text)}
    axes={i:(p,z,x) for i,p,z,x in re.findall(
        r"#(\d+) = AXIS2_PLACEMENT_3D\('',#(\d+),#(\d+),#(\d+)\);",text)}
    labels=re.findall(
        r"ITEM_DEFINED_TRANSFORMATION\('','',#11,#(\d+)\);\s*"
        r"#\d+ = PRODUCT_DEFINITION_SHAPE\('Placement','Placement of an item',\s*#(\d+)\);\s*"
        r"#\2 = NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','([^']*)','',#5,#\d+,\$\);",text)
    records=fitted()
    assert len(labels)==len(records)
    assert set(records)=={name for i,group,name in labels}
    for i,group,name in labels:
        r=records[name]
        p,z,x=map(xyz.get,axes[i])
        a=math.radians(float(r['Rotation_deg']))
        expected=(float(r['X_mm']),-float(r['Y_mm']),SEAT)
        assert math.dist(p,expected)<TOL,(name,p,expected)
        assert math.dist(z,(0.,0.,1.))<TOL
        assert math.dist(x,(math.cos(a),math.sin(a),0.))<TOL,(name,x,a)
    print(len(labels),'STEP instances, XY, seating height and rotation agree with Assembly.csv')


def solids(path):
    """Reload the release drawing. Match every solid above the copper to a FIT site."""
    import cadquery as cq
    m=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    assert m.isValid()
    b=m.BoundingBox()
    bounds=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
    assert math.dist(bounds,(0,160,-70,0,0,5.847))<TOL,bounds
    parts=fitted()
    limits={key:tuple(float(r[label+'_mm']) for label in ('Left','Top','Right','Bottom','Height'))
            for key,r in parts.items()}
    groups=defaultdict(list)
    boards=pads=0
    for s in m.Solids():
        b=s.BoundingBox()
        if abs(b.zmin)<TOL:
            assert abs(b.zmax-1.5)<TOL and abs(b.xlen-160.)<TOL
            boards+=1
        elif abs(b.zmin-1.50)<TOL:
            assert abs(b.zmax-1.540)<TOL
            pads+=1
        else:
            assert b.zmin>=SEAT-TOL
            within=[ref for ref,(l,t,r,d,h) in limits.items()
                    if b.xmin>=l-TOL and b.xmax<=r+TOL and -b.ymax>=t-TOL and -b.ymin<=d+TOL]
            assert len(within)==1,(within,b.xmin,b.xmax,-b.ymax,-b.ymin)
            ref=within[0]
            assert b.zmax-SEAT<=limits[ref][-1]+TOL,(ref,b.zmax-SEAT,limits[ref][-1])
            groups[ref].append(b.zmax-SEAT)
    assert boards==1 and pads==1069,(boards,pads)
    assert groups.keys()==parts.keys(),parts.keys()-groups.keys()
    count=boards+pads+sum(len(q) for q in groups.values())
    assert count==2397,count
    print(count,'valid solids,',pads,'pad solids,',len(groups),
          'occupied courtyards, highest above seating plane',round(bounded_height(groups),3),'mm')


def bounded_height(groups):
    return max(max(values) for values in groups.values())


def order_colors(path):
    """Sort the presentation-only STEP tail emitted in OCCT hash-map order.

    Keep every geometric entity verbatim, as well as its colour assignments.
    Renumber only presentation nodes, by the representation context they serve.
    """
    text=path.read_text(encoding='latin1')
    kind='MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION'
    marker=re.search(r'^#(\d+) = '+kind,text,re.M)
    assert marker
    begin=int(marker[1])
    prefix=text[:marker.start()]
    tail,suffix=text[marker.start():].split('ENDSEC;',1)
    entries={int(i):body for i,body in re.findall(r'^#(\d+) = ([^;]+);',tail,re.M)}
    assert set(entries)==set(range(begin,begin+len(entries)))
    roots={}
    for i,body in entries.items():
        if body.startswith(kind):
            context=int(re.search(r',#(\d+)\)$',body)[1])
            assert context<begin and context not in roots
            roots[context]=i
    order={}
    def walk(i):
        if i>=begin and i not in order:
            order[i]=begin+len(order)
            for child in re.findall(r'#(\d+)',entries[i]):
                walk(int(child))
    for key in sorted(roots):
        walk(roots[key])
    assert len(order)==len(entries)
    def remap(m):
        i=int(m[1])
        return '#'+str(order.get(i,i))
    canon=[f'#{j} = '+re.sub(r'#(\d+)',remap,entries[i])+';\n' for i,j in order.items()]
    path.write_text(prefix+''.join(canon)+'ENDSEC;'+suffix,encoding='latin1')


def export(folder):
    from shapes import normalize
    path=folder/'Control.step'
    result=subprocess.run(['kicad-cli','pcb','export','step','--force','--no-dnp',
                           '--drill-origin','--include-pads','-o',str(path),
                           str(HERE/'Control.kicad_pcb')],capture_output=True,text=True,check=True)
    assert 'error' not in (result.stdout+result.stderr).lower(),result
    normalize(path)
    order_colors(path)
    return path


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true',help='Install checked native export')
    ap.add_argument('--native',action='store_true',help='Regenerate in a temporary directory')
    ap.add_argument('--solids',action='store_true',help='Validate the assembled solids in CadQuery')
    args=ap.parse_args()
    dest=HERE/'Control.step'
    with TemporaryDirectory() as tmp:
        path=export(Path(tmp)) if args.write or args.native else dest
        verify_positions(path)
        if args.solids or args.write:
            solids(path)
        if args.write:
            shutil.copyfile(path,dest)
        assert path.read_bytes()==dest.read_bytes(),'Stale occupied STEP drawing'


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    main()
