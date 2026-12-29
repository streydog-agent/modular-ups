"""Parts, frames and interfaces for the inhibited load module. Units mm."""
from pathlib import Path
import csv
import io
import os
import sys

HERE=Path(__file__).resolve().parent
PHYSICAL=HERE.parent
ROOT=PHYSICAL.parent
STATION=PHYSICAL/'Station'
ELECTRICAL=ROOT/'electronics'/'Inverter'
sys.path.insert(0,os.getenv('FREECAD_LIB','/usr/lib/freecad/lib'))
sys.path.extend(['/usr/share/freecad/Mod/Part','/usr/lib/freecad/Mod/Part',str(STATION)])
import FreeCAD as App
# OCCT otherwise reconstructs pcurves on reading STEP, invalidating e.g.
# the intersection of the tilted FEC tag with the socket body. Preserve
# local user preferences. Start the generator in a fresh interpreter.
_general=App.ParamGet('User parameter:BaseApp/Preferences/Mod/Part/General')
_old=_general.GetInt('WriteSurfaceCurveMode',-1)
_general.SetInt('WriteSurfaceCurveMode',1)
import Part
if _old==-1:
    _general.RemInt('WriteSurfaceCurveMode')
else:
    _general.SetInt('WriteSurfaceCurveMode',_old)
import FreeCADGui  # compound serializers in stand-alone version
from solid import *
from datums import BOLTS
from math import hypot,atan2,pi,acos,ceil,sqrt
from functools import lru_cache

# Consume case coordinates directly. Do not synthesize a second set of
# load-bearing lands in this exchange or on the case side.
sys.path.append(str(PHYSICAL/'Case'))
import bearings

def schedule(path,columns,rows,write):
    data=io.StringIO()
    w=csv.writer(data,lineterminator='\n')
    w.writerow(columns.split())
    w.writerows(rows)
    if write:
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_text(data.getvalue())
    assert path.read_bytes()==data.getvalue().encode(),path

def read(path):
    with path.open(encoding='utf-8',newline='') as stream:
        return list(csv.DictReader(stream))

def vec(v):
    return tuple(round(c,4)+0. for c in v)

def mm(num):
    return str(round(num,4)+0.).removesuffix('.0')

def pstr(point):
    return ' '.join(mm(c) for c in point)

def drill(d,start,end):
    return cyl(d,start,V(end)-V(start))

def cylinder_between(d,p,q):
    return cyl(d,p,V(q)-V(p))

def slot(p,q,d,normal):
    """True round-ended slot with cap centres p and q."""
    v=V(q)-V(p)
    side=v.cross(normal).normalize()*(d*.5)
    return union(cyl(d,p,normal),cyl(d,q,normal),
                 prism([V(p)+side,V(q)+side,V(q)-side,V(p)-side],normal))

def lever_plate(x,y,z,dx,dy,dz,r,axis=Z):
    a=xy(x,y,z,dx,dy,dz)
    return a.makeFillet(r,[e for e in a.Edges if abs(e.tangentAt(0).dot(axis))>.99])

def add_washer(m,name,p,axis,*,d=4.3,od=9.,h=.8,role=''):
    m.add(name,'Bearing washer',ring(od,d,p,h*axis),TIN,SS,PURCHASE,
          'ISO 7089 M'+mm(round(d)),role=role)

def transform_point(p,xyz):
    origin,u,v,w=xyz
    return V(origin)+p[0]*u+p[1]*v+p[2]*w

def transform_shape(a,xyz):
    return orient(a,*xyz)

# Dock, board and contacts share S01 axes. Inverter copper pads at Z=-.04
# on the actual STEP are flush at X=0. Copper thickness does not move datums.
C4FRAME=(V(-.04,169,84),-Z,-Y,-X)
BOARD=PHYSICAL/'Inverter'
SEAT='Seat switch'
LOCK='Lock switch'
C4='Signal carrier'
LIMITS=(-332.00,59.,0.,11.7,200.5,86.7)

def station(packed):
    names=['INV','INVlock']
    names+=['INVguard','INVrear'] if packed else ['Aguardrear']
    result=Model('Station','Reference interfaces')
    inventory=read(STATION/'Exchange'/'Parts.csv')
    for name in names:
        points=[p for p in inventory if p['Assembly']==name]
        shape=station_body(name)
        seq=shape.Solids
        i=0
        for p in points:
            n=int(p['Solids'])
            piece=combine(*seq[i:i+n])
            i+=n
            demand=tuple(float(p[k+'_mm']) for k in ('X0','Y0','Z0','X1','Y1','Z1'))
            assert max(abs(a-b) for a,b in zip(bounds(piece),demand))<.002,(name,p['Instance'],bounds(piece),demand)
            result.add(name+'_'+p['Instance'],p['Description'],piece,p['RGB'],p['Material'],
                       'Station export',p['Part'],role=p['Motion'],origin='Station/Exchange/'+name+'.step',
                       note='Station register, charge INV set once to load')
        assert i==len(seq)
    return result

@lru_cache(None)
def station_body(name):
    part=Part.read(str(STATION/'Exchange'/(name+'.step')))
    assert part.isValid()
    return part

def deep(m):
    """OCC BOP argument analysis per physical solid, including sweeps."""
    failures=[]
    count=0
    for key,p in m.items.items():
        for index,s in enumerate(p.shape.Solids,1):
            count+=1
            try:
                s.check(True)
            except Exception as ex:
                failures.append((key,index,str(ex)[:200]))
    return count,failures
