"""Flat development and inspection schedules from the actual fitted parts.

Coordinates are millimetres. Blank origin is the lower left of the bounding
rectangle. Only CUT in the DXFs is through stock. Fixtures are separate.
"""
from load_exchange import *
from sheet import Plate,Channel
from math import degrees
from collections import defaultdict
from plug_lock import PARK_FRAME
import braces

BLANK='Part Instance Qty Material Profile Thickness_mm Width_mm Height_mm Area_mm2 Loops Origin_XYZ U V W Note State'
BEND='Part Stroke Side Direction Angle_deg Thickness_mm Radius_mm Kfactor Vdie_mm BA_mm BD_mm X_mm Y0_mm Y1_mm FormedOD_mm State'
PIERCE='Part Feature Location X_mm Y_mm Diameter_mm Stage Counter_mm Depth_mm Entry State'
CUT='Part Loop Contour Kind X1 Y1 X2 Y2 Cx Cy Radius Start_deg Sweep_deg State'
MID='Plate dimensions include finish. Cut outside nominal, dress to net in fixture.'
TX='Transfer'
BASE_CSV={'Stock.csv':BLANK,'Brake.csv':BEND,'Pierce.csv':PIERCE,'Profiles.csv':CUT}

def xyz(shape,basis):
    a=shape.copy()
    p,u,v,w=basis
    f=App.Placement(p,App.Rotation(u,v,w,'ZXY')).inverse()
    a.Placement=f.multiply(a.Placement)
    return a

def profile(p):
    # Hand-edited components never substitute a rectangle for a fitted face.
    native=p.native
    if isinstance(native,(Plate,Channel)):
        basis=native.basis
        if p.ref==TX:
            q=transform_point(basis[0],PARK_FRAME)
            basis=(q,*PARK_FRAME[1:])
        return native.blank,basis,native.t
    if p.ref=='OutputPad':
        f=max((f for f in p.shape.Faces if isinstance(f.Surface,Part.Plane)),key=lambda f:f.Area)
        normal=-f.normalAt(0,0)
        u=normal.cross(Y).normalize()
        return cyl(28.,O,.24*Z),(f.CenterOfMass,u,normal.cross(u),normal),.24
    size=bounds(p.shape)
    d=[size[i+3]-size[i] for i in range(3)]
    n=d.index(min(d))
    t=d[n]
    axes=[X,Y,Z]
    basis=(V(*size[:3]),axes[(n+1)%3],axes[(n+2)%3],axes[n])
    return xyz(p.shape,basis),basis,t

def face(shape,t,p):
    b=bounds(shape)
    assert abs(b[2])<1e-5 and abs(b[5]-t)<1e-5,(p.ref,b,t)
    at=max((q for q in shape.Faces if isinstance(q.Surface,Part.Plane)
               and abs(q.CenterOfMass.z-t)<1.e-5),key=lambda f:f.Area)
    if p.ref!=TX:
        assert abs(shape.Volume-at.Area*t)<.0005,(p.ref,shape.Volume,at.Area*t)
    return at

def value(x):
    v=round(x,8)
    return mm(v) if round(v,4)==v else str(v)

def contour(part,f,o):
    outer=f.OuterWire
    rings=[outer]+[w for w in f.Wires if not w.isSame(outer)]
    for i,w in enumerate(rings):
        for n,e in enumerate(w.OrderedEdges):
            a=e.valueAt(e.FirstParameter)-o
            b=e.valueAt(e.LastParameter)-o
            if e.Orientation=='Reversed':a,b=b,a
            if isinstance(e.Curve,Part.Line):
                kind='LINE'
                d=['']*5
            else:
                c=e.Curve
                assert isinstance(c,Part.Circle) and abs(c.Axis.z)>.9999,(part,c)
                centre=c.Center-o
                sign=(1 if c.Axis.z>0 else -1)*(-1 if e.Orientation=='Reversed' else 1)
                sweep=degrees(e.Length/c.Radius)
                kind='CIRCLE' if sweep>359.99999 else 'ARC'
                angle=degrees(atan2(a.y-centre.y,a.x-centre.x))%360
                d=[value(k) for k in [centre.x,centre.y,c.Radius,angle,sign*sweep]]
            yield (part,i,n,kind,value(a.x),value(a.y),value(b.x),value(b.y),*d,HOLD)

def notes(p):
    by={'Bed':'4 recesses on W side. Countersinks in datum face before welding.',
        'QGrip':'Fold DOWN. Drill after forming with both cross ties.',
        'QLid':'Install two closed sockets and two backed eyes after piercing.',
        'QSide2':'Round jacket relief and earth hole. Dress both perimeters.',
        'Plinth':'Drill two through bores in right wall after forming.',
        'Bail':'Single brake. Weld pin eyes and tab in checker.',
        'DockRoof':'Machine 90 degree seats from W side in keyed backing jig.',
        'StudShelf':'Weld studs before closing shell. Protect both seat faces.',
        'DockSole':'Clearance under Micro-Fit clip. Do not break left web.',
        'Transfer':'Route flat. Pocket both returns from datum face.',
        'AntiTip1':'Routed G10 service hook. Seal both faces and cut edges.',
        'Mask':'Clear dielectric. No added copper, ink or metal.',
        'PEInsert1':'Roll direction along length. Break edges flush before casting.'}
    if p.ref in by:return by[p.ref]
    if p.material in (SS,CASE):return MID
    return 'Include adhesive within fitted thickness. Check dielectric rating.'

def register(data,p,qty):
    part=p.part
    blank,basis,t=profile(p)
    f=face(blank,t,p)
    x,y,_,x1,y1,_=bounds(f)
    o=V(x,y,0.)
    start=transform_point(o,basis)
    kind=('Metal' if p.material in (SS,CASE,'301 1/2 hard') else
          'Route' if p.ref in (TX,'AntiTip1') else 'Knife')
    data['Stock.csv'].append((part,p.ref,qty,p.material,kind,mm(t),mm(x1-x),mm(y1-y),
                              value(f.Area),len(f.Wires),pstr(start),*(pstr(a) for a in basis[1:]),notes(p),HOLD))
    data['Profiles.csv']+=list(contour(part,f,o))
    if not isinstance(p.native,(Plate,Channel)):return
    s=p.native
    for seq,b in enumerate(s.bends(),1):
        a=s.m
        data['Brake.csv'].append((part,seq,b.description,b.direction,90,mm(t),mm(a.inside),
                       a.k,mm(a.die),mm(a.allowance),mm(a.deduction),mm(b.x-x),mm(b.y0-y),
                       mm(b.y1-y),mm(b.gauge),HOLD))
    for h in s.holes:
        stage={'post':'Drill after form','laser':'In CUT','sink':'In CUT'}[h.stage]
        if p.ref==TX and h.function=='Return pin':
            counter,depth=8.70,1.45
        else:
            counter,depth=h.countersink,0.
        side='W side' if p.ref=='DockRoof' else ('Outside' if h.location=='wall' else 'Datum')
        data['Pierce.csv'].append((part,h.function,h.location,mm(h.a-x),mm(h.b-y),
                      mm(h.diameter),stage,mm(counter),mm(depth),side,HOLD))
    if p.ref=='Bed':
        for u in (-261.75,-141.75):
            for v in (88.5,178.5):
                data['Pierce.csv'].append((part,'Foot recess','web',mm(u-x),mm(v-y),
                                    0,'Mill blind',13.60,.80,'W side',HOLD))

def production(units,save=False):
    data={k:[] for k in BASE_CSV}
    jobs=defaultdict(list)
    for m in (*units.values(),braces.packed()):
        if m.name=='LoadExpanded':continue
        for p in m.items.values():
            if p.process.startswith('laser') or p.part in ('LD-41','LD-105'):
                jobs[p.part].append(p)
    for part,group in sorted(jobs.items()):
        assert len(set(round(p.shape.Volume,4) for p in group))==1,part
        register(data,group[0],len(group))
    for name,header in BASE_CSV.items():
        schedule(HERE/name,header,data[name],save)
        print(name,len(data[name]))
    print('Total pieces',sum(len(a) for a in jobs.values()))

if __name__=='__main__':
    production(inventory(),'--write' in sys.argv)
