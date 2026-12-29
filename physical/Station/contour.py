"""CUT-only R2000 profiles in millimetres and a separate OCCT readback.

No bend lines, pilot marks or text in the cutter stream. A flat may include
closed voids inside one contour. Each piece starts at the lower left of the
profile bounds and presents its stated outside face to the reader.
"""
from math import atan2, degrees, radians, pi, cos, sin
from solid import Part, V, X, Y, Z, O, bounds, shift


def lower(shape):
    faces=[f for f in shape.Faces if abs(bounds(f)[2])+abs(bounds(f)[5])<.000001]
    assert len(faces)==1,len(faces)
    return faces[0]


def plain(source):
    a,b,z,*_=bounds(source)
    return shift(source,V(-a,-b,-z))


def fixed(v):
    return round(v+0.,8) or 0.


def vertex(p):
    return round(p.x,8),round(p.y,8)


def curves(face):
    """Canonical CCW arcs. Use the curve parameters, independent of wire traversal."""
    model=[]
    for w in face.Wires:
        for edge in w.Edges:
            assert edge.Length>1.e-6
            geom=edge.Curve
            p=edge.valueAt(edge.FirstParameter)
            q=edge.valueAt(edge.LastParameter)
            if isinstance(geom,Part.Line):
                a,b=sorted((vertex(p),vertex(q)))
                model.append(('LINE',*a,*b))
                continue
            assert isinstance(geom,Part.Circle) and abs(geom.Axis.z)>.9999999,type(geom)
            c=geom.Center
            if abs(edge.Length-2.*pi*geom.Radius)<1.e-7:
                model.append(('CIRCLE',*vertex(c),fixed(geom.Radius)))
                continue
            if geom.Axis.z<0:
                p,q=q,p
            lo=fixed(degrees(atan2(p.y-c.y,p.x-c.x))%360.)%360.
            hi=fixed(degrees(atan2(q.y-c.y,q.x-c.x))%360.)%360.
            assert abs(geom.Radius*radians((hi-lo)%360.)-edge.Length)<.00001
            model.append(('ARC',*vertex(c),fixed(geom.Radius),lo,hi))
    assert len(set(model))==len(model)>0
    return sorted(model)


def encode(face):
    lines=[]
    def out(*pairs):
        assert len(pairs)%2==0
        for key,val in zip(pairs[::2],pairs[1::2]):
            if isinstance(val,float):
                val=('%0.8f'%val).rstrip('0').rstrip('.')
                if val=='-0':
                    val='0'
            lines.append('%3d\n%s\n'%(key,val))
    a,b,c,width,height,t=bounds(face)
    assert sum(abs(v) for v in (a,b,c,t))<1.e-6
    out(0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1015',
        9,'$INSUNITS',70,4,9,'$MEASUREMENT',70,1,9,'$EXTMIN',10,0,20,0,30,0,
        9,'$EXTMAX',10,width,20,height,30,0,0,'ENDSEC')
    out(0,'SECTION',2,'TABLES',0,'TABLE',2,'LAYER',5,'2',100,'AcDbSymbolTable',70,1,
        0,'LAYER',5,'3',100,'AcDbSymbolTableRecord',100,'AcDbLayerTableRecord',
        2,'CUT',70,0,62,7,6,'CONTINUOUS',0,'ENDTAB',0,'ENDSEC')
    out(0,'SECTION',2,'ENTITIES')
    for i,(kind,u,v,*other) in enumerate(curves(face),256):
        out(0,kind,5,'%X'%i,100,'AcDbEntity',8,'CUT',100,
            'AcDbLine' if kind=='LINE' else 'AcDbCircle',10,u,20,v,30,0)
        if kind=='LINE':
            out(11,other[0],21,other[1],31,0)
        else:
            out(40,other[0])
            if kind=='ARC':
                out(100,'AcDbArc',50,other[1],51,other[2])
    out(0,'ENDSEC',0,'EOF')
    return ''.join(lines).encode('ascii')


def readback(path):
    records=path.read_text(encoding='ascii').splitlines()
    assert len(records)%2==0
    codes=[(int(k),v.strip()) for k,v in zip(records[::2],records[1::2])]
    assert codes[codes.index((9,'$INSUNITS'))+1]==(70,'4')
    start=codes.index((2,'ENTITIES'))+1
    edges=[]
    while codes[start]!=(0,'ENDSEC'):
        key,kind=codes[start]
        assert key==0 and kind in ('LINE','ARC','CIRCLE')
        stop=start+1
        while codes[stop][0]:
            stop+=1
        tags=dict(codes[start+1:stop])
        assert tags[8]=='CUT' and not float(tags[30])
        p=V(float(tags[10]),float(tags[20]),0.)
        if kind=='LINE':
            e=Part.makeLine(p,V(float(tags[11]),float(tags[21]),0.))
        elif kind=='ARC':
            a,b=float(tags[50]),float(tags[51])
            span=(b-a)%360.
            assert 0.<span<360.
            def pt(shift):
                angle=radians(a+span*shift)
                return p+V(cos(angle),sin(angle),0.)*float(tags[40])
            e=Part.Arc(pt(0.),pt(.5),pt(1.)).toShape()
        else:
            e=Part.makeCircle(float(tags[40]),p,Z)
        edges.append(e)
        start=stop
    loops=[]
    for group in Part.sortEdges(edges):
        wire=Part.Wire(group)
        assert wire.isClosed() and wire.isValid()
        f=Part.Face(wire)
        assert f.isValid() and f.Area>1.e-5
        loops.append(f)
    loops.sort(key=lambda p:p.Area,reverse=True)
    rebuilt=loops[0].cut(loops[1:]) if len(loops)>1 else loops[0]
    assert rebuilt.isValid() and len(rebuilt.Faces)==1 and len(rebuilt.Wires)==len(loops)
    assert len(rebuilt.Edges)==len(edges)
    return rebuilt.Faces[0]


def publish(path,face,write=False):
    """Re-read file contents. Reject changed contours and stale copies."""
    data=encode(face)
    if write:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    else:
        assert path.read_bytes()==data,path
    actual=readback(path)
    assert len(actual.Wires)==len(face.Wires) and len(actual.Edges)==len(face.Edges)
    assert abs(actual.Area-face.Area)<.00010 and abs(actual.Length-face.Length)<.00010
    area=actual.cut(face).Area+face.cut(actual).Area
    assert area<.00010,(path,area)
    return area
