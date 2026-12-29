"""Hidden-line projections and feature schedules from the registered STEP children.

Exactly one instance per distinct make item, in packed orientation. The projected
linework is a view, not a CAM source. Keep ports, blind reliefs and stock separate.
"""
from release_fit import fixed
from loadkit import *
import TechDraw
import json
from math import degrees

MAKE=('turn','machine','cast in fixture','preform')
HEADER='Part Instance Assembly Qty LowerXYZ ExtentXYZ Volume_mm3 Notes State'
FEATURES='Part Instance Face Surface Side AxisA_XYZ AxisB_XYZ DiaA_mm DiaB_mm Arc_deg State'
X3,Y3,Z3=V(1,1,0),V(-1,1,2),V(1,-1,1)
VIEWS={'Plan':(X,Y,Z),'Front':(X,Z,-Y),'Side':(Y,Z,X),'Pictorial':(X3,Y3,Z3)}

def solidset():
    models={name:fixed(name) for name in ('LoadAdapter','LoadOEM','LoadStored','LoadParking')}
    return {k:x.shape for m in models.values() for k,x in m.items.items()}

def curves(s):
    groups=[]
    # The convenience project() API omits the true outlines of cylinders.
    # Include both projected silhouettes, omitting only seams and isoparameters.
    edges=TechDraw.projectEx(s,Z)
    assert len(edges)==10
    for group in ((0,3),(1,),(5,8),(6,)):
        lines=[]
        for e in (edge for j in group for edge in edges[j].Edges):
            if e.Length<.00005:continue
            if isinstance(e.Curve,Part.Line):points=(e.valueAt(e.FirstParameter),e.valueAt(e.LastParameter))
            else:points=e.discretize(Deflection=.006)
            lines.append([[round(a.x,5),round(a.y,5)] for a in points])
        groups.append(lines)
    assert len(groups)==4
    return groups

def project(s):
    result={}
    for name,triad in VIEWS.items():
        a=s.copy()
        r=App.Rotation(*triad,'ZXY').inverted()
        a.Placement=App.Placement(O,r).multiply(s.Placement)
        result[name]=curves(a)
        q=[p for group in result[name][:2] for line in group for p in line]
        b=bounds(a)
        for i in (0,1):
            lo=min(p[i] for p in q)
            hi=max(p[i] for p in q)
            assert lo>b[i]-.025 and hi<b[i+3]+.025,(name,b,lo,hi)
            assert lo<b[i]+.035 and hi>b[i+3]-.035,(name,b,lo,hi)
    return result

def apertures(key,ref,s):
    # Axis endpoints span the full face domain. Partial intersections and
    # tangent cylinders can yield multiple faces on a common machining axis.
    for i,face in enumerate(s.Faces,1):
        c=face.Surface
        if not isinstance(c,(Part.Cylinder,Part.Cone)):continue
        u,v,m,n=face.ParameterRange
        def point(w):
            a=c.value(.5*(u+v),w)
            q=c.Center + c.Axis*(a-c.Center).dot(c.Axis)
            return q,2.*(q-a).Length
        t='Cylinder' if isinstance(c,Part.Cylinder) else 'Cone'
        a,d=point(m)
        b,h=point(n)
        if d<1.e-5 or h<1.e-5 or (b-a).Length<1.e-5:continue
        mid=c.value(.5*(u+v),.5*(m+n))
        direction=face.normalAt(.5*(u+v),.5*(m+n))
        cut='Inside' if direction.dot(mid-.5*(a+b))<0 else 'Outside'
        yield (key,ref,i,t,cut,pstr(a),pstr(b),mm(d),mm(h),mm(degrees(v-u)),HOLD)

def run(write,target=None):
    reg={r['Instance']:r for r in read(HERE/'Exchange/LoadParts.csv') if r['Assembly']!='LoadExpanded'}
    solid=solidset()
    specs=[]; feature=[]; linework={}
    for sku in read(HERE/'BOM.csv'):
        if sku['Operation'] not in MAKE:continue
        key=sku['Part']
        names=sku['Instances'].split()
        ref=names[0]
        p=reg[ref]
        s=solid[ref]
        assert all(reg[name]['Part']==key for name in names)
        for name in names:
            delta=abs(solid[name].Volume-s.Volume)
            assert delta<.0005,(name,delta)
        b=bounds(s)
        low=V(*b[:3])
        ext=V(*b[3:])-low
        t=shift(s,-low)
        print(key,ref,pstr(ext),flush=True)
        specs.append((key,ref,p['Assembly'],len(names),pstr(low),pstr(ext),mm(s.Volume),p['Note'],HOLD))
        feature.extend(apertures(key,ref,t))
        if target is not None:linework[key]=project(t)
    schedule(HERE/'Details.csv',HEADER,specs,write)
    schedule(HERE/'Surfaces.csv',FEATURES,feature,write)
    if target is not None:Path(target).write_text(json.dumps(linework,separators=(',',':')))
    print(len(specs),'distinct details',len(feature),'curved faces')

if __name__=='__main__':
    out=sys.argv[sys.argv.index('--json')+1] if '--json' in sys.argv else None
    run('--write' in sys.argv,out)
