"""Deterministic millimetre DXFs and independent path/area audit.

Usage with ezdxf 1.4, Python 3.11+. Regenerate source profiles first.
"""
from pathlib import Path
from collections import defaultdict
import math
import csv
import io
import sys
import ezdxf
from ezdxf import bbox
import hashlib

ROOT=Path(__file__).resolve().parent
FOLDER=ROOT/'Flats'
REPORT=ROOT/'FlatCheck.csv'
ezdxf.options.write_fixed_meta_data_for_testing=True

def load(name):
    with (ROOT/(name+'.csv')).open(newline='',encoding='utf-8') as f:
        return list(csv.DictReader(f))

def grouped(name):
    by=defaultdict(list)
    for p in load(name):by[p['Part']].append(p)
    return by

def build(w,a,paths,forming):
    doc=ezdxf.new('R2000')
    doc.units=4
    doc.header['$MEASUREMENT']=1
    doc.header['$LUNITS']=2
    doc.header['$LUPREC']=4
    doc.header['$INSBASE']=(0,0,0)
    m=doc.modelspace()
    doc.layers.add('CUT',color=7)
    for z,col in [('UP',3),('DOWN',1)]:
        doc.layers.add('BEND_'+z+'_REF',color=col)
    m.dxf.extmin=(0,0,0)
    m.dxf.extmax=(w,a,0)
    for c in paths:
        c={k:float(v) if k in ('X1','X2','Y1','Y2','Cx','Cy') and v else v
           for k,v in c.items()}
        k=c['Kind']
        layer={'layer':'CUT'}
        if k=='LINE':
            m.add_line((c['X1'],c['Y1']),(c['X2'],c['Y2']),dxfattribs=layer)
        elif k=='CIRCLE':
            m.add_circle((c['Cx'],c['Cy']),float(c['Radius']),dxfattribs=layer)
        else:
            assert k=='ARC'
            begin,sweep=float(c['Start_deg']),float(c['Sweep_deg'])
            end=begin+sweep
            if sweep<0.:end,begin=begin,end
            m.add_arc((c['Cx'],c['Cy']),float(c['Radius']),begin%360,end%360,dxfattribs=layer)
    for b in forming:
        dx=float(b['X_mm'])
        m.add_line((dx,float(b['Y0_mm'])),(dx,float(b['Y1_mm'])),
                   dxfattribs={'layer':'BEND_'+b['Direction']+'_REF'})
    raw=io.StringIO()
    doc.write(raw)
    return raw.getvalue().encode('ascii')

def area(segment,row):
    """Oriented line integral. Match every arc in both direction and sweep."""
    kind=segment.dxftype()
    assert row['Kind']==kind and segment.dxf.layer=='CUT'
    if kind=='LINE':
        a,b=segment.dxf.start,segment.dxf.end
        result=a.x*b.y-a.y*b.x
    else:
        r=segment.dxf.radius
        assert abs(r-float(row['Radius']))<1.e-7
        x,y,z=segment.dxf.center
        assert abs(z)<1.e-7
        assert math.hypot(x-float(row['Cx']),y-float(row['Cy']))<1.e-7
        theta=math.radians(float(row['Sweep_deg']))
        if kind=='CIRCLE':
            assert abs(abs(theta)-math.tau)<1.e-7
            return .5*theta*r*r
        start=segment.dxf.start_angle
        stop=segment.dxf.end_angle
        delta=math.radians((stop-start)%360.)
        assert abs(delta-abs(theta))<1.e-7,(delta,theta)
        a,b=segment.start_point,segment.end_point
        if theta<0:a,b=b,a
        result=x*(b.y-a.y)-y*(b.x-a.x)+r*r*theta
    for p,n in [(a,'1'),(b,'2')]:
        assert math.hypot(p.x-float(row['X'+n]),p.y-float(row['Y'+n]))<1.e-6
    return .5*result

def check(path,data,rows,bends):
    part=data['Part']
    doc=ezdxf.readfile(path)
    audited=doc.audit()
    assert not audited.errors and not audited.fixes,part
    assert doc.units==4
    m=doc.modelspace()
    assert len(m)==len(rows)+len(bends)
    rings=defaultdict(list)
    debit=defaultdict(float)
    for e,c in zip(list(m)[:len(rows)],rows,strict=True):
        rings[c['Loop']].append(c)
        debit[c['Loop']]+=area(e,c)
    assert len(rings)==int(data['Loops'])
    for loop,items in rings.items():
        for a,b in zip(items,items[1:]+items[:1],strict=True):
            assert math.hypot(float(a['X2'])-float(b['X1']),float(a['Y2'])-float(b['Y1']))<1.e-6,part
        assert (debit[loop]>0)==(loop=='0'),(part,loop,debit)
    for e,b in zip(list(m)[len(rows):],bends,strict=True):
        assert e.dxftype()=='LINE' and e.dxf.layer=='BEND_'+b['Direction']+'_REF'
        assert abs(e.dxf.start.x-float(b['X_mm']))<1e-7 and abs(e.dxf.end.x-e.dxf.start.x)<1.e-7
        assert abs(e.dxf.start.y-float(b['Y0_mm']))<1e-7 and abs(e.dxf.end.y-float(b['Y1_mm']))<1e-7
    total=sum(debit.values())
    assert abs(total-float(data['Area_mm2']))<.001,(part,total,data['Area_mm2'])
    b=bbox.extents(m)
    # ezdxf cubic spline proxy for analytic arcs, relaxed for large circles.
    assert max(abs(b.extmin.x),abs(b.extmin.y),abs(float(data['Width_mm'])-b.extmax.x),
               abs(float(data['Height_mm'])-b.extmax.y))<.005,(part,b)
    return [part,path.name,len(rows),len(bends),len(rings),round(total,6),
            hashlib.sha256(path.read_bytes()).hexdigest(),'HOLD']

def run(write):
    items=load('Stock')
    profiles=grouped('Profiles')
    bends=grouped('Brake')
    report=io.StringIO()
    w=csv.writer(report,lineterminator='\n')
    w.writerow('Part File CUT Reference Loops Area_mm2 SHA256 State'.split())
    if write:FOLDER.mkdir(exist_ok=True)
    for data in items:
        part=data['Part']
        path=FOLDER/(part+'.dxf')
        raw=build(float(data['Width_mm']),float(data['Height_mm']),profiles[part],bends[part])
        if write:path.write_bytes(raw)
        assert path.read_bytes()==raw,path
        w.writerow(check(path,data,profiles[part],bends[part]))
    assert len(list(FOLDER.glob('*.dxf')))==len(items)
    if write:REPORT.write_text(report.getvalue())
    assert REPORT.read_text()==report.getvalue()
    print('DXF replay',len(items),'profiles',sum(len(q) for q in bends.values()),'bend lines')

if __name__=='__main__':run('--write' in sys.argv)
