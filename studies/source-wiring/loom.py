"""W01. Station wiring in mm. A standalone FreeCAD overlay on the K01 source.
No legacy part is removed. No body allowance is a completed physical connector.
"""
from math import sin, cos, acos, tan, pi
from functools import lru_cache
import FreeCAD as App
import Part

V = App.Vector
X,Y,Z = (V(1,0,0), V(0,1,0), V(0,0,1))
COLOURS = dict(M="DA9042", W="0069A8", A="984974", J="CE993F", G="549C91", F="AC5830")
def fillets(points, radii):
    """Round the tangent intersections in 3D, rejecting reverse tangent lengths."""
    unit=lambda p: p/p.Length
    edges=[]
    def line(a,b,u):
        assert (b-a).dot(u)>-1e-6, (a,b,u)
        if (b-a).Length>1e-6: edges.append(Part.makeLine(a,b))
    p=points[0]
    assert len(points)==len(radii)+2
    for a,b,c,r in zip(points,points[1:],points[2:],radii):
        i,o=unit(b-a),unit(c-b)
        angle=acos(i.dot(o))
        t=r*tan(angle/2)
        q,h=b-i*t,b+o*t
        line(p,q,i)
        centre=q+(o-i*cos(angle))*(r/sin(angle))
        m=centre+unit(q+h-centre*2)*r
        edges.append(Part.Arc(q,m,h).toShape())
        p=h
    line(p,points[-1],points[-1]-points[-2])
    return Part.Wire(edges)

def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))

class Loom:
    def __init__(self):
        self.parts={}
        self.links={}
        self.vertices=[]
        self.routes={}
        self.axes={}
        self.ends={}
    def add(self,k,net,s,a,b):
        assert k not in self.parts and s.isValid() and len(s.Solids)==1,k
        self.parts[k]=s
        self.links[k]=(net,a,b)
        return s
    def sweep(self,k,net,a,b,vertices,radii,w,t=0,u=None):
        pts=[V(*p) for p in vertices]
        if isinstance(radii,(float,int)): radii=[radii]*(len(pts)-2)
        for i,(p,r) in enumerate(zip(pts,[0]+radii+[0])):
            self.vertices.append((k,i,*p,r))
        axis=fillets(pts,radii)
        self.axes[k]=axis
        self.routes[k]=(axis.Length,min(radii,default=0),w,t)
        self.ends[k]=pts[0],pts[-1]
        start=pts[0]
        normal=(pts[1]-start).normalize()
        if t:
            v=normal.cross(u)
            assert abs(v.Length-1)<1e-7
            pts=[start+u*(i*w/2)+v*(j*t/2) for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]]
            face=Part.makePolygon(pts+pts[:1])
            area=w*t
        else:
            face=Part.Wire(Part.makeCircle(w/2,start,normal))
            area=pi*w*w/4
        s=axis.makePipeShell([face],True,False)
        assert abs(s.Volume/area-axis.Length)<.02,(k,s.Volume,area,axis.Length)
        self.add(k,net,s,a,b)
    def anchor(self,k,shape,ids,base):
        for ref in ids:
            old=shape.Volume
            shape=shape.cut(self.parts[ref])
            assert old-shape.Volume>.02,(k,ref)
        self.add(k,'relief',shape,' '.join(ids),base)

@lru_cache(maxsize=1)
def station():
    l=Loom()
    run=l.sweep
    # Each shunt includes 4 mm blades and 4 mm insulated pigtail starts in M01.
    # Force paths are outer jacket sections, centred Cu strips 0.2 in from sides.
    run('M01','RAW_IN','R8400.1','K90008.2*',[(47,30,28),(47,30,23),(53,30,23)],2.4,5.4,1,Y)
    run('M02','BAT_RAW','R8400.3','Q401.2*',[(47,30,70),(47,30,75),(53,30,75)],2.4,5.4,1,Y)
    run('M03','OUT_AN','J553.1','R502.1',
        [(65.5,100,95.5),(65.5,94.5,95.5),(78.7,94.5,95.5),(78.7,94.5,87.3),
         (72.5,94.5,87.3),(72.5,136.3,87.3),(79,136.3,87.3),(79,136.3,77),
         (79,142,69),(79,142,21),(73.5,142,21),(73.5,142,27)],
        [3.5,1.6,1.6,3,3,1.6,5,5,2,2],3.6,.6,X)
    run('M04','OUT_K','R502.3','Q90007.2*',[(73.5,142,69),(73.5,142,75.35),
        (50,142,75.35),(50,120,75.35),(50,120,65)], [2.4,6,2.4],5.4,1,Y)
    run('M05','SW1','J551.1','L501.SW*',
        [(25.5,100,95.5),(25.5,88.5,95.5),(7.4,88.5,95.5),(7.4,88.5,87.15),
         (17.8,88.5,87.15),(17.8,139.1,87.15),(7.8,139.1,87.15),(7.8,139.1,65),
         (10,139.1,65)],[3.5,1.6,1.6,3,3,1.6,1.6],3.6,.6,X)
    run('M06','PGND','J552.1','J563.1',
        [(20.5,100,95.5),(20.5,94.5,95.5),(7.4,94.5,95.5),(7.4,94.5,87.15),
         (13.2,94.5,87.15),(13.2,134.4,87.15),(7.1,134.4,87.15),(7.1,134.4,22),
         (7.1,128.6,16.2),(7.1,128.6,10.25),(33,128.6,10.25),(42,128.6,11.95),(72,128.6,11.95),(72,122.5,11.95)],
         [3.5,1.6,1.6,3,3,1.6,3,3,1.6,3,3,3],3.6,.6,X)
    run('M07','PGND','J554.1','K90011.1*',
        [(60.5,100,95.5),(60.5,82,95.5),(72,82,95.5),(72,82,94)],
         [3,1.35],3.6,.6,X)
    run('M08','L_IN','J562.1','L501.IN*',
        [(62,122.5,13.3),(62,131.95,13.3),(62,131.95,20)],1.6,3.6,.6,X)
    l.add('F562A','L_IN',box(60.4,132.25,17.6,3.2,.35,2.4),'M08','L501.IN*')
    run('M560','BOOST_IN','J560.1','M04*',
        [(62,55.5,10.65),(62,49,10.65),(57,43.5,10.65),(57,22.5,10.65),(57,22.5,15.6)],
        [3.5,3.5,1.6],3.6,.6,X)
    run('M561','PGND','J561.1','M04*',[(72,55.5,10.65),(72,22.5,10.65),(72,22.5,15.6)],
        1.6,3.6,.6,X)
    for n,x,y,z in [(560,62,55.5,10.65),(561,72,55.5,10.65),(562,62,122.5,13.3),(563,72,122.5,11.95)]:
        key={562:'M08',563:'M06'}.get(n,'M'+str(n))
        y0=y-4.8 if n<562 else y
        l.add('F'+str(n),l.links[key][0],box(x-1.6,y0,z+.3,3.2,4.8,13.95-z-.3),
            'J'+str(n)+'.1',key)
    # Separate conditional pickup terminals on the two PCB faces.
    for pin,net,x,y,z in [(8401,'POST_KP',10.5,52,18.8),(8402,'POST_KN',14.5,52,18.8),
                           (1203,'OUT_KP',17.08,51.15,11.1),(1202,'OUT_KN',14.54,51.15,11.1),
                           (8403,'PACK_PWM',10.5,66.5,20.9),(8404,'POST_AVG',18.5,62,20.9),
                           (8405,'PACK_SET',20.3,67,20.9)]:
        p='TP'+str(pin)+'.1'
        face=15.65 if z>15.6 else 13.95
        l.add('J'+str(pin),net,box(x-.3,y-.6,min(face,z-.5),.6,1.2,
                                     max(face,z+.5)-min(face,z-.5)),p,'wire weld')
    for i,(x,y,X1,Y1,z) in enumerate([(10.5,42.5,33,48.15,48),(14.5,44,31,48.15,50)]):
        run('W0'+str(i+1),('POST_KP','POST_KN')[i],('R8400.2','R8400.4')[i],'J840'+str(i+1),
            [(47,42,z),(47,Y1,z),(X1,Y1,z),(X1,Y1,39.7),(X1,y,33),
             (X1,y,18.8),(x,y,18.8),(x,51.4,18.8)],6,1)
    for i,(x,y,x1,y1,z) in enumerate([(17.08,109,74,160.2,47),(14.54,111,72,162.2,49)]):
        run('W0'+str(i+3),('OUT_KP','OUT_KN')[i],('R502.2','R502.4')[i],'J'+str(1203-i),
            [(73.5,154,z),(73.5,y1,z),(73.5,y1,35),(x1,y1,23),(x1,y1,10.35),
             (x1,y,10.35),(x,y,10.35),(x,64,10.35),(x,56,11.1),(x,51.75,11.1)],6,1)
    for i,(x,y,net) in enumerate([(10.5,66.5,'PACK_PWM'),(18.5,62,'POST_AVG'),(20.3,67,'PACK_SET')]):
        run('A0'+str(i+1),net,'J'+str(8403+i),'U90108.'+str(3+i)+'*',
            [(x,y-.6,20.9),(x,40,20.9)],[],.6)
    l.anchor('G01',box(22.2,41.1,17.8,3,4,2),['W01','W02'],'pair')
    l.anchor('G02',box(13.5,78,9,4.6,3,2.3),['W03','W04'],'S04')
    l.anchor('G03',box(45,107.8,9,3,4.4,2.3),['W03','W04'],'S04')
    l.anchor('G04',box(71,149,9,4,3,2.3),['W03','W04'],'S04')
    l.anchor('G05',box(78.35,139,44,1.65,6,5),['M03'],'S03')
    l.anchor('G06',box(9.6,55,20.25,11.7,2,1.3),['A01','A02','A03'],'comb')
    return l

def extra(packed:bool):
    """Yield all pieces in stable source order, already in global K01 coordinates."""
    l=station()
    out=[]
    for i in range(3):
        d=V(86*i,0,0)+(V(24,6,6) if packed else V())
        for k,s in l.parts.items():
            out.append(('Source'+str(i+1),k+' / '+l.links[k][0],COLOURS[k[0]],s.translated(d)))
    return out
