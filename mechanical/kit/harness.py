"""Three removable H01 harnesses. Nominal dry-store and bench-display poses.

Coordinates are in mm. BU-111 size and open span follow supplier drawing 1046.
Profiles, boot, 6.5 OD per six-wire bundle, keyed plug, and fuse are studies only.
The uncompressed lay and curvature checks below refer to composite centrelines.
"""
import math
import FreeCAD as App, Part
V=App.Vector
X=V(1,0,0)
Z=V(0,0,1)
RAD=3.25
PITCH=28.5
COIL=51.
metrics=[]

def _profile(vertices,z,h):
    p=[V(x,y,z) for x,y in vertices]
    return Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(0,0,h))

def _bezier(*pts):
    curve=Part.BezierCurve();curve.setPoles(list(pts))
    return curve.toShape()

def _wire(edges):
    start=edges[0]
    section=Part.Wire(Part.makeCircle(RAD,start.valueAt(start.FirstParameter),start.tangentAt(start.FirstParameter)))
    return Part.Wire(edges).makePipeShell([section],True,False)

def _min_r(edges):
    curv=max(abs(e.curvatureAt(e.FirstParameter+(e.LastParameter-e.FirstParameter)*i/100)) for e in edges for i in range(101))
    return 1/max(curv,1e-12)

def _clip(a,g,side,front,yaw):
    # Clip local X points from the jaw to the strain-relief exit. Both nylon
    # halves stop at the insulated pivot. The modeled brass inserts never meet.
    c='red' if side<0 else 'dark'
    tag='P  ' if side<0 else 'N  '
    def place(n,col,shape):
        shape.rotate(V(),Z,yaw);shape.translate(front)
        a.add(g,tag+n,col,shape)
    pivot=Part.makeCylinder(10.5,20,V(48,0,-10))
    for d in (-1,1):
        upper=[(0,3),(0,5),(3,7.7),(8,10),(16,12),(23,13),(32,13),(45,10.2),
               (53,10.2),(62,12.7),(88,22.1),(96,24),(98,24),(98,17.9),(78,11),
               (65,6.4),(55,3.2),(48,.55),(40,.55),(31,4.9),(20,5.95),(17,6),
               (3,6),(2,3)]
        teeth=[(3,6),(17,6),(17,1.7),(15.8,1.2),(13.7,3.8),(11.7,.55),
               (9.7,3.8),(7.8,.55),(5.8,3.8),(4.3,1.2),(3,2.6)]
        def profile(pts,z,h):return _profile([(x,y*d) for x,y in pts],z,h)
        arm=profile(upper,-8.5,17).cut(pivot)
        place('Nylon Kelvin half',c,arm)
        place('Brass force teeth' if d==side else 'Brass sense teeth','gold',profile(teeth,-6.3,12.6))
        grip=[(70,15.60),(88,22.1),(96,24),(98,24),(98,26.5),(92,26.5),(70,18.45)]
        place('Grip shoulder',c,profile(grip,-8.5,17))
        # Low-profile molded jaw-end protection and probe cover
        place('J tap protection' if d==side else 'K V and NTC cover','trim',
              profile([(14,6.75),(31,6.75),(31,11),(21,11.4),(14,10.5)],8.5,2 if d==side else 3.5))
    # Removable cold-service keeper with a tapered grip spacer, captive
    # cheeks and lock reservation. The static spacer is shown in locked pose.
    guard=[(82,-12),(95,-16.7),(95,16.7),(82,12)]
    place('Retractable keeper | parked wedge','blue',_profile(guard,-9,18))
    for z in (-10.5,9):
        slab=Part.makeBox(17,49,1.5,V(80,-24.5,z))
        place('Keeper cheek','blue',slab.makeFillet(.6,slab.Edges))
    place('Keeper actuator reserve','trim',Part.makeCylinder(5,1.25,V(88,0,10.5)))
    place('Guard proof flag','orange',Part.makeBox(6,1.7,.45,V(85,-.85,11.75)))
    # Split from the force arm. Route K,V,TH,TL as an insulated flex allocation
    # on the outside of the pivot, beyond both caps. No exposed bare loops.
    points=[(26,7),(43,7),(52,7),(68,-13),(79,-18),(79,-13.6),(70.5,-9.5),
            (54,11),(43,11),(26,11)]
    saddle=_profile([(x,-side*y) for x,y in points],12,1.3)
    place('K V TH TL | over-pivot flex channel', 'trim',saddle)
    place('Protected flex return at boot arm','case',Part.makeBox(6,3.7,3.5,V(73,13*side-1.85,8.5)))
    place('Insulated pivot',c,pivot)
    for z in (-11,10):place('Pivot cap','metal',Part.makeCylinder(3.2,1,V(48,0,z)))
    # Axial brake allocation allows locking at variable throat widths.
    # Grips and wedges are illustrated in their shut, off-post position.
    place('Captive axial jaw brake | proof required','case',Part.makeCylinder(6,1.7,V(48,0,11)))
    place('Jaw brake trapped-key witness','orange',Part.makeBox(7,1.75,.5,V(44.5,-.875,12.7)))
    for x,r,h in [(98,4.45,2),(100,3.7,1),(101,4.3,2),(103,3.7,1),(104,4.25,3)]:
        place('Boot rib',c,Part.makeCylinder(r,h,V(x,side*22,0),X))
    if side<0:
        fuse=Part.makeBox(24,10,11,V(107,-27,-5.5))
        place('Positive fuse cover / rating open','case',fuse.makeFillet(1.4,fuse.Edges))
        place('Fuse marker','orange',Part.makeBox(13,5,1,V(112,-24.5,5.5)))
    else:
        place('Negative cable anchor','case',Part.makeCylinder(4.4,7,V(107,22,0),X))
    return front+App.Rotation(Z,yaw).multVec(V(131 if side<0 else 114,side*22,0))

def _plug(a,g,centre,yaw):
    # Local x=0 is the guarded, flat mating plane. The two looms emerge from
    # x=-34. Individual contact cavities and pin numbering remain intentionally open.
    def place(n,col,x,y,z,w,d,h,r):
        body=Part.makeBox(w,d,h,V(x,y,z))
        if r:body=body.makeFillet(r,body.Edges)
        body.rotate(V(),Z,yaw);body.translate(centre);a.add(g,n,col,body)
    place('J101 J102 J103 | combined guarded boot','case',-30,-16,-9.5,23,32,19,2)
    place('Shrouded contact face | envelope','trim',-7,-17,-11,7,34,22,1)
    place('Keyed keeper','blue',-24,-6,9.5 if yaw else -11,15,12,1.5,.4)
    for d in (-1,1):
        body=Part.makeCylinder(5.3,4,V(-34,d*8,0),X)
        body.rotate(V(),Z,yaw);body.translate(centre)
        a.add(g,'Two insulated six-wire entries','red' if (d<0) != bool(yaw) else 'dark',body)

def _stored(side,z):
    # Opposite handed coils share a footprint but occupy separate axial bands.
    pos=side<0
    y=57.5+side*COIL
    x0=132 if pos else 115
    rise=-7.25 if pos else 7.25
    z0=z+(10.75 if pos else 17.25);z1=z0+rise
    start=V(x0,y,z+14);turn=V(168,y,z0);end=V(168,y,z1)
    curve=Part.BSplineCurve()
    pts=[]
    for i in range(65):
        t=2*math.pi*i/64
        pts.append(V(168+COIL*math.sin(t),57.5+side*COIL*math.cos(t),z0+(rise/2)*(1-math.cos(t/2))))
    pts[0]=turn;pts[-1]=end
    curve.interpolate(Points=pts,InitialTangent=X,FinalTangent=X,Scale=False)
    dest=V(265,57.5+side*8,z+14)
    # Cubic tangent offsets approximately equalize projected bend radii.
    return [_bezier(start,start+X*16,turn-X*16,turn),curve.toShape(),
            Part.makeLine(end,V(201,y,z1)),
            _bezier(V(201,y,z1),V(230,y,z1),dest-X*29,dest)]

def _bench(start,angle,dest):
    # Free cable lies across the bench and rises gently to the rear of the plug.
    # Position the endpoints by centreline length rather than using a scaled coil.
    v=App.Rotation(Z,angle).multVec(X)
    u0=V(dest.x-start.x,dest.y-start.y,0);u0.normalize()
    p=start+u0*82;p.z=3.5
    q=dest-u0*144;q.z=3.5
    return [_bezier(start,start+v*28,p-u0*30,p),Part.makeLine(p,q),
            _bezier(q,q+u0*58,dest-V(0,57,0),dest)]

def build(a,packed):
    """Add harness solids to the parent assembly, leaving identification in metrics."""
    metrics.clear()
    for j,port in enumerate((43,129,215)):
        g='Harness'+str(j+1);z=j*PITCH
        _plug(a,g,V(299,57.5,z+14) if packed else V(port,0,65),0 if packed else 90)
        for side in (-1,1):
            routes=_stored(side,z)
            target=sum(e.Length for e in routes)
            if packed:
                front=V(1,57.5+side*29,z+14)
                _clip(a,g,side,front,0)
            else:
                i=2*j+(1 if side>0 else 0)
                angle=97+(i-2.5)*5
                x=186+(i-2.5)*98
                off=App.Rotation(Z,angle).multVec(V(131 if side<0 else 114,side*22,0))
                dest=V(port+side*8,-34,65)
                lo=380.;hi=730.
                for _ in range(18):
                    dist=(lo+hi)/2
                    front=V(x,-dist,11)
                    routes=_bench(front+off,angle,dest)
                    if sum(e.Length for e in routes)<target:lo=dist
                    else:hi=dist
                _clip(a,g,side,front,angle)
            pole='P' if side<0 else 'N'
            length=sum(e.Length for e in routes)
            a.add(g,pole+' | Force + K J V TH TL | OD 6.5','red' if side<0 else 'dark',_wire(routes))
            metrics.append((g,pole,length+(24 if side<0 else 7),_min_r(routes),front.y))
