"""Round cable stock following tangent lines and exact circular arcs."""
from loadkit import *
from math import degrees,atan2

def unit(v):
    a=V(v)
    assert a.Length>.00001,v
    return a*(1./a.Length)

def bent(v,normal,degrees):
    return App.Rotation(normal,degrees).multVec(v)

@dataclass
class Reach:
    start: object
    end: object
    tangent: object
    centre: object=None
    rad: float=0.
    angle: float=0.

    @property
    def length(self):
        return self.rad*self.angle if self.rad else (self.end-self.start).Length

    def at(self,f):
        if not self.rad:
            return self.start+f*(self.end-self.start)
        a=self.angle*f
        return self.centre+(self.start-self.centre)*cos(a)+self.tangent*(self.rad*sin(a))

    def edge(self):
        if not self.rad:
            return Part.makeLine(self.start,self.end)
        return Part.Arc(self.start,self.at(.5),self.end).toShape()

class Run:
    def __init__(self,p,v=None):
        self.pos=V(p)
        self.tangent=unit(v) if v is not None else None
        self.reaches=[]
    @property
    def length(self):
        return sum(r.length for r in self.reaches)
    @property
    def minimum(self):
        return min((r.rad for r in self.reaches if r.rad),default=1.e10)
    @property
    def start(self):
        return self.reaches[0].start
    def leg(self,length):
        if abs(length)<1.e-6:
            return self
        assert length>0 and self.tangent is not None,(vec(self.pos),length)
        target=self.pos+self.tangent*length
        self.reaches.append(Reach(self.pos,target,self.tangent))
        self.pos=target
        return self
    def to(self,end):
        v=V(end)-self.pos
        if v.Length<1.e-6:
            return self
        if self.tangent is not None:
            assert (unit(v)-self.tangent).Length<.00001,(vec(self.pos),vec(end),vec(self.tangent))
        self.tangent=unit(v)
        return self.leg(v.Length)
    def turn(self,v,radius,side=None):
        """Circular arc. Give a centre-facing normal at 180 degrees."""
        a,b=self.tangent,unit(v)
        if (a-b).Length<1.e-7:
            return self
        angle=acos(min(1.,max(-1.,a.dot(b))))
        n=unit(side) if side is not None else unit(b-a*a.dot(b))
        assert abs(n.dot(a))<.00001 and 0<angle<=pi and radius>0
        centre=self.pos+n*radius
        target=centre+(a*sin(angle)-n*cos(angle))*radius
        self.reaches.append(Reach(self.pos,target,a,centre,radius,angle))
        self.tangent=b
        self.pos=target
        return self
    def line(self):
        return Part.Wire([p.edge() for p in self.reaches])
    def solid(self,d):
        section=Part.Wire([Part.makeCircle(d/2,self.start,self.reaches[0].tangent)])
        shell=self.line().makePipeShell([section],True,False)
        assert shell.isValid() and abs(shell.Volume-.25*pi*d*d*self.length)<.003*max(1,shell.Volume),(
           vec(self.start),vec(self.pos),shell.Volume,self.length)
        shell.check(True)
        return shell
    def append(self,other):
        assert (self.pos-other.start).Length<.00001
        assert (self.tangent-other.reaches[0].tangent).Length<.00001
        self.reaches.extend(other.reaches)
        self.pos=other.pos
        self.tangent=other.tangent
        return self
    def translated(self,d):
        a=Run(self.start+d,self.reaches[0].tangent)
        for r in self.reaches:
            a.reaches.append(replace(r,start=r.start+d,end=r.end+d,
                                     centre=r.centre+d if r.rad else None))
        a.pos=self.pos+d
        a.tangent=self.tangent
        return a
    def reverse(self):
        a=Run(self.pos,-self.tangent)
        for reach in self.reaches[::-1]:
            if reach.rad:
                a.turn(-reach.tangent,reach.rad,reach.centre-reach.end)
            else:
                a.leg(reach.length)
        assert (a.pos-self.start).Length<.0001
        return a

def rounded(points,radius):
    """Fillet a 3-D polyline. Reject overlapping tangencies."""
    a=[V(p) for p in points]
    assert len(a)>1
    radii=radius if isinstance(radius,(list,tuple)) else [radius]*(len(a)-2)
    assert len(radii)==len(a)-2
    run=Run(a[0],a[1]-a[0])
    for p,q,r in zip(a[1:],a[2:],radii):
        t=unit(q-p)
        c=t.dot(run.tangent)
        assert c>-.999999
        trim=r*sqrt(max(0.,1.-c)/(1+c))
        run.to(p-trim*run.tangent)
        run.turn(t,r)
    return run.to(a[-1])

def wire(m,label,net,run,d,col,material,source,kind,role=''):
    m.add(label,net,run.solid(d),col,material,'cut and terminate',
          kind,origin=source,note=mm(run.length)+' routed mm',role=role)
    m.items[label].native=run

def line_table(m):
    for name,p in m.items.items():
        if isinstance(p.native,Run):
            for i,r in enumerate(p.native.reaches,1):
                yield (m.name,name,i,pstr(r.start),pstr(r.end),
                       pstr(r.centre) if r.rad else '',mm(r.rad),mm(degrees(r.angle)),
                       pstr(r.tangent),mm(r.length))

def bare(m,label,p,axis,length,core,d):
    """Strip a straight window and keep the conductor continuous."""
    assert length>0. and 0.<core<d
    k=m.items[label]
    a=k.shape
    # The copper envelope is intentionally a single smooth cylinder.
    shell=ring(d+.2,core,p,length*unit(axis))
    cut=bore(a,shell)
    target=length*pi*.25*(d*d-core*core)
    assert abs(a.Volume-cut.Volume-target)<.005*target,(label,a.Volume-cut.Volume,target)
    assert len(cut.Solids)==1
    cut.check(True)
    k.shape=cut

def transition(run,delta,r,degrees=45.):
    """Monotone S in a normal plane, preserving the initial tangent."""
    a=run.tangent
    n=V(delta)
    assert abs(n.dot(a))<1.e-6
    if n.Length<1.e-5:
        return run
    b=min(radians(degrees),acos(1-min(1.,n.Length/(2*r))))
    span=(n.Length-2*r*(1.-cos(b)))/sin(b)
    return run.turn(a*cos(b)+unit(n)*sin(b),r).leg(span).turn(a,r)
