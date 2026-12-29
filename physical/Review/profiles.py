"""Read issued millimetre DXFs independently of the flat pattern generators."""
from collections import defaultdict
from hashlib import sha256
from math import pi, radians, sin
import ezdxf
from check import ROOT, rows


def contours(cuts):
    """Join unoriented edges. Each contributes a signed triangle and arc segment."""
    links = defaultdict(list)
    for k,edge in enumerate(cuts):
        kind = edge.dxftype()
        if kind=='CIRCLE':
            yield pi*edge.dxf.radius**2
            continue
        if kind=='LINE':
            a,b,extra = edge.dxf.start,edge.dxf.end,0.
        else:
            assert kind=='ARC', kind
            a,b = edge.start_point,edge.end_point
            sweep = radians((edge.dxf.end_angle-edge.dxf.start_angle)%360)
            extra = .5*edge.dxf.radius**2*(sweep-sin(sweep))
        part = .5*(a.x*b.y-b.x*a.y)+extra
        p,q = [(round(v.x,5),round(v.y,5)) for v in (a,b)]
        links[p].append((k,q,part))
        links[q].append((k,p,-part))
    assert all(len(v)==2 for v in links.values()), 'Open or branching outline'
    used = set()
    for head in links:
        k,p,total = links[head][0]
        if k in used:
            continue
        used.add(k)
        while p!=head:
            (k,p,part), = [e for e in links[p] if e[0] not in used]
            used.add(k)
            total += part
        yield abs(total)


def target_openings(cuts):
    mask, = [r for r in rows('Load/Stock') if r['Part']=='LD-06']
    assert (mask['U'],mask['V'])==('0 1 0','0 0 1')
    x,y,z = map(float,mask['Origin_XYZ'].split())
    assert abs(x+float(mask['Thickness_mm'])-.34)<.00001
    holes = {(round(y+e.dxf.center.x,5),round(z+e.dxf.center.y,5),e.dxf.radius)
             for e in cuts if e.dxftype()=='CIRCLE'}
    pads = {r['Ref']:(169+float(r['Y_mm']),84-float(r['X_mm']),float(r['Width_mm']))
            for r in rows('Inverter/Terminals') if r['Side']=='B'}
    assert pads=={'J9191':(172,66,2.3),'J9192':(172,78,2.3)}
    assert holes=={(y,z,1.90) for y,z,_ in pads.values()}


def check():
    errors = {}
    counts = defaultdict(int)
    for name in ('Case/Flats','Station/Sheets','Station/Cutouts','Load/FlatCheck'):
        for row in rows(name):
            path = ROOT/name.split('/')[0]/(row['Path'] if 'Path' in row else 'Flats/'+row['File'])
            assert path not in errors, path
            if 'SHA256' in row:
                assert sha256(path.read_bytes()).hexdigest()==row['SHA256'], path
            dxf = ezdxf.readfile(path)
            assert dxf.units==4, path
            cuts = []
            for edge in dxf.modelspace():
                layer = edge.dxf.layer
                assert layer in ('CUT','BEND_UP_REF'), (path,layer)
                counts[layer] += 1
                if layer=='CUT':
                    cuts.append(edge)
            if path.name=='LD-06.dxf':
                target_openings(cuts)
            areas = list(contours(cuts))
            assert len(areas)==int(row.get('Loops') or row['Contours']), path
            # Each file is one outside loop and zero or more inner cutouts.
            errors[path] = abs(2*max(areas)-sum(areas)-float(row['Area_mm2']))
            assert errors[path]<.00001, (path,errors[path])
    assert len(errors)==146
    print(len(errors),'profiles',dict(counts),'max area error mm²',max(errors.values()))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions')
    check()
