"""Check the assembled Power STEP against the actual fitted seats on both faces."""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
SEAT={'F':1.585,'B':-.085}
TOL=2.e-5

def fitted():
    with (HERE/'Assembly.csv').open(newline='') as f:
        records={r['Ref']:r for r in csv.DictReader(f) if r['Population']=='FIT'}
    assert len(records)==228
    return records


def verify_positions(path):
    """Read each XCAF instance transform independently of the board exporter."""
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
        # The CSS4J body has a 0.10 mm library seating offset.
        offset=.10 if name in ('R591','R592') else 0.
        expected=(float(r['X_mm']),-float(r['Y_mm']),SEAT[r['Side']]+offset)
        assert math.dist(p,expected)<TOL,(name,p,expected)
        assert math.dist(z,(0.,0.,1. if r['Side']=='F' else -1.))<TOL
        assert math.dist(x,(math.cos(a),math.sin(a),0.))<TOL,(name,x,a)
    print(len(labels),'fitted STEP instances agree in XY, seating, face and angle')


def normalize(path):
    data=path.read_text(encoding='latin1')
    data=re.sub(r"'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d'","'2026-12-29T00:00:00'",data)
    data=re.sub(r"FILE_NAME\('[^']*'",f"FILE_NAME('{path.name}'",data)
    path.write_text('\n'.join(line.rstrip() for line in data.splitlines())+'\n',encoding='latin1')
    order_colors(path)


# Same OCCT normalization as the Control occupancy check.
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
            context=int(re.search(r',\s*#(\d+)\)$',body)[1])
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
    path=folder/'Power.step'
    result=subprocess.run(['kicad-cli','pcb','export','step','--force','--no-dnp',
                           '--user-origin','0x0mm','--include-pads','-o',str(path),
                           str(HERE/'Power.kicad_pcb')],capture_output=True,text=True,check=True)
    assert 'error' not in (result.stdout+result.stderr).lower(),result
    normalize(path)
    verify_positions(path)
    return path


def solids(path):
    """Reimport the assembly. Fit each part solid to its face and own courtyard."""
    import cadquery as cq
    shape=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
    assert shape.isValid()
    all_solids=shape.Solids()
    b=shape.BoundingBox()
    extents=(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
    assert math.dist(extents,(0.,160.,-100.,0.,-3.885,62.485))<TOL,extents
    parts=fitted()
    bounds={key:tuple(float(r[c+'_mm']) for c in ('Left','Top','Right','Bottom','Height','Underhang'))
            for key,r in parts.items()}
    groups=defaultdict(list)
    boards=pads=0
    for solid in all_solids:
        b=solid.BoundingBox()
        if b.zmin>=SEAT['B']-TOL and b.zmax<=SEAT['F']+TOL:
            if abs(b.xlen-160.)<TOL:
                assert abs(b.ylen-100.)<TOL and abs(b.zlen-1.50)<TOL
                boards+=1
            else:
                pads+=1
            continue
        side='B' if b.zmax<0 else 'F'
        match=[ref for ref,(l,t,r,d,h,u) in bounds.items() if parts[ref]['Side']==side
               and l-TOL<=b.xmin and r+TOL>=b.xmax and t-TOL<=-b.ymax and d+TOL>=-b.ymin]
        assert len(match)==1,(match,b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
        ref=match[0]
        h,u=bounds[ref][-2:]
        if side=='F':
            assert b.zmax<=SEAT[side]+h+TOL,(ref,b.zmax,h)
            assert b.zmin>=SEAT['B']-u-TOL,(ref,b.zmin,u)
        else:
            assert b.zmin>=SEAT[side]-h-TOL and b.zmax<=SEAT[side]+TOL,(ref,b.zmin,b.zmax,h)
        groups[ref].append(b)
    assert groups.keys()==parts.keys(),parts.keys()-groups.keys()
    assert boards==1 and pads==814 and len(all_solids)==1866,(boards,pads,len(all_solids))
    print(len(all_solids),'valid solids,',pads,'pad solids,',len(groups),'fitted courtyards')
    print('Native STEP extents',*(round(v,5) for v in extents))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--write',action='store_true',help='Install checked native export')
    ap.add_argument('--native',action='store_true',help='Re-export in a temporary directory')
    ap.add_argument('--solids',action='store_true',help='Validate the solids in CadQuery')
    args=ap.parse_args()
    dest=HERE/'Power.step'
    with TemporaryDirectory() as tmp:
        if args.write or args.native:
            path=export(Path(tmp))
        else:
            path=dest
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
