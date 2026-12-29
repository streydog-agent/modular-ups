"""Develop orthographic drawings and a machining register from Station.FCStd.

The view basis and TechDraw edge groups follow Load/project.py. Each job
uses a real, indexed solid. Positive XYZ in the source maps to positive XYZ
on the part. The job origin is the low corner of its local bounding box.
"""
import json,gzip,sys
from math import degrees
from pathlib import Path
from datums import HERE,read
from solid import App,Part,O,X,Y,Z,V,shift,bounds,HOLD
from ledgers import checkfile
from native import validate,TARGET
from field import stock
import TechDraw


VIEWS={'Plan':(X,Y,Z),'Front':(X,Z,-Y),'Side':(Y,Z,X),
       'Axon':(V(1,1,0),V(-1,1,2),V(1,-1,1))}


def number(n):
    return round(n,5) or 0.


def project(src):
    output={}
    for name,basis in VIEWS.items():
        s=src.copy()
        s.Placement=App.Placement(O,App.Rotation(*basis,'ZXY').inverted()).multiply(src.Placement)
        # HLR categories include the curved exterior silhouettes. Exclude
        # isoparametric lines and the duplicated seam on full revolutions.
        hlr=TechDraw.projectEx(s,Z)
        assert len(hlr)==10
        groups=[]
        for group in ((0,3),(1,),(5,8),(6,)):
            segments=[]
            for g in group:
                for edge in hlr[g].Edges:
                    if edge.Length<.00005:continue
                    if isinstance(edge.Curve,Part.Line):
                        sample=[edge.valueAt(p) for p in (edge.FirstParameter,edge.LastParameter)]
                    else:
                        sample=edge.discretize(Deflection=.005)
                    segments.append([[number(p.x),number(p.y)] for p in sample])
            groups.append(segments)
        ext=bounds(s)
        visible=[q for group in groups[:2] for curve in group for q in curve]
        for i in (0,1):
            values=[p[i] for p in visible]
            assert abs(min(values)-ext[i])<.04 and abs(max(values)-ext[i+3])<.04,(
                name,min(values),max(values),ext)
        output[name]=groups
    return output


def surfaces(ref,s):
    # Cylindrical walls include open slots, truncated corners and recesses.
    # Classify by outward face normal. These are references, not drill sizes.
    for i,face in enumerate(s.Faces,1):
        c=face.Surface
        if not isinstance(c,(Part.Cylinder,Part.Cone)):continue
        u,v,m,n=face.ParameterRange
        def point(w):
            a=c.value(.5*(u+v),w)
            q=c.Center+c.Axis*(a-c.Center).dot(c.Axis)
            return q,2.*(q-a).Length
        t='Cyl' if isinstance(c,Part.Cylinder) else 'Cone'
        a,d=point(m)
        b,h=point(n)
        if (b-a).Length<1.e-5:continue
        mid=c.value(.5*(u+v),.5*(m+n))
        direction=face.normalAt(.5*(u+v),.5*(m+n))
        side='Inside' if direction.dot(mid-.5*(a+b))<0 else 'Outside'
        yield [ref,i,t,side,*[number(v) for v in (*a,*b,d,h,degrees(v-u))],HOLD]


def fan_head(native):
    """MP-121 drawing only. Apply the shop drive to the same turned profile."""
    from solid import block,cone,cyl,union
    spec,=[q for q in read(HERE/'Fittings.csv') if q['Part']=='M3 x 8 90° d5.5']
    assert spec['Drive']=='Slot .80' and spec['Instruction'].startswith('Slot depth .70.')
    p=V(2.75,8.,2.75)
    turned=union(cyl(5.5,p,-.2*Y),cone(5.5,3.,p-.2*Y,-1.25*Y),cyl(3.,p,-8.*Y))
    # The native envelope has a 1.80 AF × 0.99 recess for the dry fit.
    # Check that all remaining stock and the gauge length are unchanged.
    assert abs(native.cut(turned).Volume)<.00001
    assert abs(turned.Volume-native.Volume-(3**.5/2)*1.8**2*.99)<.00001
    slot=block(-.1,7.30,2.35,5.6,8.1,3.15)
    # Clock the diametric slot away from both OD inspection axes.
    slot.rotate(p,Y,45.)
    slotted=turned.cut(slot)
    assert slotted.isValid() and len(slotted.Solids)==1
    assert max(abs(a-b) for a,b in zip(bounds(slotted),bounds(native)))<.00001
    print('Fan head CAD / slotted mm3',number(native.Volume),number(slotted.Volume),flush=True)
    return slotted


def review(path=None,write=False):
    doc=App.openDocument(str(TARGET))
    doc.recompute()
    validate(doc)
    models={(o.AssemblyID,o.InstanceID):o.Shape for o in doc.Objects if 'InstanceID' in o.PropertiesList}
    models.update({('Tools',o.ref):o.shape for o in stock().items.values()})
    table=[['Job','Face','Profile','Side','AX','AY','AZ','BX','BY','BZ','DA','DB','Arc_deg','State']]
    cache={}
    for r in read(HERE/'Jobs.csv')+read(HERE/'Sheets.csv'):
        key=r.get('Job',r.get('ID'))
        instance=r.get('Instance',r.get('Component'))
        s=models[r['Assembly'],instance]
        m=bounds(s)
        print(key,instance,flush=True)
        a=shift(s,-V(*m[:3]))
        if 'Job' in r:
            ext=[float(r['D'+k]) for k in 'XYZ']
            assert max(abs(v-d) for v,d in zip(bounds(a)[3:],ext))<.0001
            assert abs(s.Volume-float(r['Volume_mm3']))<.001
            table.extend(surfaces(key,a))
        if key=='MP-121':a=fan_head(a)
        if path:cache[key]=project(a)
    checkfile('Surfaces.csv',table,write)
    if path:
        with gzip.open(path,'wt',encoding='ascii',compresslevel=3) as f:
            json.dump(cache,f,separators=(',',':'))
    App.closeDocument(doc.Name)
    print(len(cache),'sets of views',len(table)-1,'revolved faces')


if __name__=='__main__':
    target=Path(sys.argv[sys.argv.index('--views')+1]) if '--views' in sys.argv else None
    review(target,'--write' in sys.argv)
