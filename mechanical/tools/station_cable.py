"""A common removable plug and coil, matching both occupied kit poses."""
import math

from assemble import App, Part, V, Piece, pose, apply, bounds
from base import Assembly,palette
from loom import X,Y,Z
from station_port import plug, X0, Z0
import harness


def coil(side,z):
    """Gain 10 mm of headroom for the keyed connector without shortening it.

    Keep the 51 semi-minor and the clamp stem. Shift the final tangent to
    X190 and enlarge the semi-major by 3.07. This preserves the original
    wire length to a fraction of a millimetre in both axial bands.
    """
    start = V(168,57.5+side*51,z+(10.75 if side<0 else 17.25))
    end = start + Z*(7.25*side)
    curve = Part.BSplineCurve()
    pts = []
    for i in range(65):
        t = 2*math.pi*i/64
        pts.append(start+V(54.07*math.sin(t),side*51*(math.cos(t)-1),
                           side*7.25/2*(1-math.cos(t/2))))
    pts[0],pts[-1] = start,end
    curve.interpolate(Points=pts,InitialTangent=X,FinalTangent=X,Scale=False)
    root = V(190,end.y,end.z)
    dest = V(255,57.5+side*8,z+14)
    previous = harness._stored(side,z)
    paths = [previous[0],curve.toShape(),Part.makeLine(end,root),
             harness._bezier(root,root+32*X,dest-32*X,dest)]
    assert abs(sum(e.Length for e in paths)-sum(e.Length for e in previous))<.12
    return paths


def path(j,side,packed):
    z = j*harness.PITCH
    routes = coil(side,z)
    if packed:
        return V(1,57.5+side*29,z+14),0,routes
    target = sum(e.Length for e in routes)
    i = 2*j+(1 if side>0 else 0)
    angle = 97+(i-2.5)*5
    x = 186+(i-2.5)*98
    off = App.Rotation(Z,angle).multVec(V(131 if side<0 else 114,side*22,0))
    dest = V(86*j+X0+side*8,-34,Z0)
    lo,hi = 380.,730.
    for _ in range(23):
        d = (lo+hi)/2
        front = V(x,-d,11)
        routes = harness._bench(front+off,angle,dest)
        if sum(e.Length for e in routes)<target:
            lo = d
        else:
            hi = d
    assert abs(sum(e.Length for e in routes)-target)<.001
    return front,angle,routes


def install(parts,packed):
    """Remove every legacy 60-part lead and fit the same new keyed assembly."""
    active = set()
    data = []
    def add(p):
        assert p.uid not in parts
        parts[p.uid] = p
        active.add(p.uid)
    fitting = plug()
    # P15, P16 and P17 outer guide pairs follow the larger X radius.
    # Both lids carry their moved guides in either pose.
    if packed:
        for name,i in (('Leaf1',114),('Leaf2',126),('Lid',137)):
            for offset,delta in ((0,-3.07),(1,3.07)):
                key = name+'/K'+str(i+offset)
                old = parts.pop(key)
                assert old.title=='Coil guide'
                add(Piece(old.unit,old.family,old.key,old.title,old.color,
                          old.shape.translated(X*delta),old.part))
    cover = Part.makeBox(34,9.65,22,V(X0-17,0,Z0-11))
    # Blank each extension separately, leaving a continuous nose.
    for x,z,w,t in ((41.0,73.5,16.25,7.2),(40.67,65.56,27.66,4.75),(57.85,75.5,16.20,8.80)):
        cover = cover.cut(Part.makeBox(w,9.2,t,V(x,-.1,z)))
    cap = Piece('Harness1','Clamp','JawCover','Contact protection • 0.55 front web',
                palette['blue'],cover,'Tether restraint required')

    for j in range(3):
        unit = 'Harness'+str(j+1)
        pre = [k for k,p in parts.items() if p.unit==unit]
        assert len(pre)==60
        for k in pre:
            del parts[k]
        tr = pose(unit,packed)
        if packed:
            r = App.Rotation(V(1,1,0),180)
            base = V(289,57.5,14+harness.PITCH*j)-r.multVec(V(X0,0,Z0))
            transform = tr.multiply(App.Placement(base,r))
            # The single captive cover still seats on the new stop plane.
            blank = 'Blank'+str(j+1)
            k = blank+'/J101'
            label = parts.pop(k)
            add(Piece(blank,label.family,'J101',label.title,label.color,
                      label.shape.translated(V(14.4,0,3.5)),label.part))
        else:
            transform = App.Placement(V(j*86,0,0),App.Rotation())
        for p in fitting.values():
            add(p.placed(unit,transform))
        if packed:
            add(cap.placed(unit,transform))
        else:
            # Retain it below the exterior boot, not in the fuse access path.
            turn = App.Rotation(X,-90)
            offset = V(X0+86*j,-18,Z0-11)-turn.multVec(V(X0,0,Z0))
            add(cap.placed(unit,App.Placement(offset,turn)))
        for side in (-1,1):
            front,ang,edges = path(j,side,packed)
            pole = 'P' if side<0 else 'N'
            clips = Assembly()
            harness._clip(clips,unit,side,front,ang)
            for i,(_,label,c,s) in enumerate(clips.items):
                add(Piece(unit,'Clamp',pole+'%02d'%i,label,palette[c],apply(s,tr)))
            w = harness._wire(edges)
            add(Piece(unit,'Cable','Lead'+pole,pole+' • six conductors',
                      palette['red' if side<0 else 'dark'],apply(w,tr),'Ø6.5 composite trial'))
            length = sum(e.Length for e in edges)
            delta = 24 if side<0 else 7
            entry = parts[unit+'/Entry'+str(0 if side<0 else 1)]
            tip = tr.multVec(edges[-1].valueAt(edges[-1].LastParameter))
            assert entry.shape.distToShape(Part.Vertex(tip))[0]<1e-5
            data.append(['Packed' if packed else 'Deployed',unit,pole,
                         round(length,4),delta,round(length+delta,4),
                         round(harness._min_r(edges),4),*[round(n,4) for n in tip]])
    return active,data
