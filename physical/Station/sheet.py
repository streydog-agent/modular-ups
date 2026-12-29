"""Folded sheet generator with the flat, bend-axis table and tooling datums.

Channel sections are normal to Y. The die tangent is modelled with a true
quarter-annulus on each side, not sharp corners or intersecting flat walls.
Positive span heights are measured from the outside of the web. Blank X and
Y share the coordinate system of its unbent web. No flat compensation for
coating. Material input is in mm. Final setup depends on a bend coupon.
"""
from dataclasses import dataclass
from math import pi
from solid import *


@dataclass(frozen=True)
class Metal:
    stock: str = CASE
    thickness: float = 1.20
    inside: float = 1.50
    k: float = .40
    die: float = 10.
    @property
    def allowance(self):
        return pi*.5*(self.inside+self.k*self.thickness)
    @property
    def outside(self):
        return self.thickness+self.inside
    @property
    def deduction(self):
        return 2.*self.outside-self.allowance


@dataclass(frozen=True)
class Axis:
    sequence: int
    description: str
    x: float
    y0: float
    y1: float
    direction: str
    gauge: float


@dataclass(frozen=True)
class Hole:
    location: str
    function: str
    a: float
    b: float
    diameter: float
    countersink: float = 0.
    stage: str = 'laser'


def quarter(center,a,b,run,t,r):
    """True bend along Y. a and b are unit vectors towards outer tangencies."""
    c=V(center)
    mid=(a+b).normalize()
    out=r+t
    p=c+out*a
    q=c+out*b
    u=c+r*b
    v=c+r*a
    edges=[Part.Arc(p,c+out*mid,q).toShape(), Part.makeLine(q,u),
           Part.Arc(u,c+r*mid,v).toShape(), Part.makeLine(v,p)]
    return Part.Face(Part.Wire(edges)).extrude(run)


class Channel:
    def __init__(self,z0,up=1,stock=Metal()):
        self.z0=z0
        self.up=up
        self.m=stock
        self.flat=[]
        self.formed=[]
        self.tools=[]
        self.punches=[]
        self.axes=[]
        self.holes=[]
        self.segments=[]
        self.native=[]
    @property
    def t(self):
        return self.m.thickness
    def span(self,y0,y1,x0,x1,left=0.,right=0.,lip=(0.,0.)):
        """One registered Y interval. Lip widths, when present, include outside radius."""
        self.segments.append((y0,y1,x0,x1,left,right,*lip))
        t,b,h=self.t,self.m.allowance,self.m.outside
        run=Y*(y1-y0)
        u=self.up
        z=self.z0
        a=x0+h*(left>0)
        d=x1-h*(right>0)
        web=block(a,y0,z,d,y1,z+u*t)
        for i,(x,w,g,foot) in enumerate(((a,left,-1,lip[0]),(d,right,1,lip[1]))):
            if not w:
                assert not foot
                continue
            end=w-(h if foot else 0.)
            assert end>h
            self.formed.append(quarter((x,y0,z+u*h),-u*Z,g*X,run,t,h-t))
            self.formed.append(block(x+g*h,y0,z+u*h,x+g*(h-t),y1,z+u*end))
            name='Left' if i==0 else 'Right'
            self.axes.append(Axis(3+i,name+' web',x+g*b/2,y0,y1,
                                  'UP' if u>0 else 'DOWN',w))
            if foot:
                assert foot>h
                self.formed.append(quarter((x,y0,z+u*end),g*X,u*Z,run,t,h-t))
                self.formed.append(block(x,y0,z+u*(w-t),x-g*(foot-h),y1,z+u*w))
                self.axes.append(Axis(1+i,name+' return',x+g*(1.5*b+end-h),y0,y1,
                                      'UP' if u>0 else 'DOWN',foot))
            edge=x+g*(b+end-h+(b+foot-h if foot else 0.))
            if i==0:
                a=edge
            else:
                d=edge
        self.formed.append(web)
        self.flat.append(block(a,y0,0,d,y1,t))
        return self
    def drill(self,feature,location,p,axis,dia,head=0.,*,post=False):
        """Hole from outer face of plain or folded metal, also develop laser circle."""
        p=V(p)
        # Pick up the actual folds before the structural and witness drills.
        # This also avoids deforming the end-cover holes on a V10 lower die.
        post=post or dia<=5.10
        h,b=self.m.outside,self.m.allowance
        tool=cs(dia,head,p-.002*axis,(self.t+.02)*axis) if head else cyl(
            dia,p-.002*axis,(self.t+.02)*axis)
        self.tools.append(tool)
        a,yy=p.x,p.y
        if location=='flange':
            assert post
        elif location=='wall':
            g=-axis.x
            assert abs(g)==1
            a+=g*((p.z-self.z0)*self.up+b-2*h)
        else:
            assert location=='web'
        if not post:
            self.punches.append(cyl(dia,(a,yy,-.1),(self.t+.2)*Z))
        self.holes.append(Hole(location,feature,a,yy,dia,head,'post' if post else 'laser'))
    def strap_slot(self,edge,y,z,g=1):
        """Pierce width 3.40 along Y and height 1.55 on a side wall."""
        h,b=self.m.outside,self.m.allowance
        a=edge+g*((z-self.z0)*self.up+b-2*h)
        self.punches.append(roundrect(a-.775,y-1.70,-.1,1.55,3.4,self.t+.2,.5))
        self.tools.append(orient(roundrect(-1.70,-.775,-.1,3.4,1.55,self.t+.2,.5),
                                 V(edge,y,z),Y,-g*Z,-g*X))
    def window(self,cut):
        """Window on a flat web. Input tool must span the entire stock."""
        self.tools.append(cut)
        self.punches.append(shift(cut,Z*(-self.z0+(self.t if self.up<0 else 0.))))
    def bends(self):
        result=[]
        for a in sorted(self.axes,key=lambda b:(b.sequence,b.x,b.y0)):
            if (result and result[-1].sequence==a.sequence and abs(result[-1].x-a.x)<.0001
                    and abs(a.y0-result[-1].y1)<.0001):
                c=result.pop()
                a=replace(c,y1=a.y1,gauge=max(c.gauge,a.gauge))
            result.append(a)
        return result
    def finish(self,m,ref,label,color,basis=None):
        self.basis=basis or (O,X,Y,Z)
        self.base=union(*self.formed)
        self.shape=bore(self.base,*self.tools)
        if basis is not None:
            self.shape=orient(self.shape,*basis)
            self.formed=[orient(p,*basis) for p in self.formed]
        self.blank=bore(union(*self.flat),*self.punches)
        assert len(self.blank.Solids)==len(self.shape.Solids)==1
        return m.add(ref,label,self.shape,color,self.m.stock,FORM,native=self)


class Plate:
    """Profile in local XY. +Z points into the sheet. Keeps a 1:1 laser blank."""
    def __init__(self,stock,point,u,v,w,profile):
        self.m=stock
        self.basis=(V(point),u,v,w)
        self.base=profile
        self.holes=[]
        self.punches=[]
        self.tools=[]
    @property
    def t(self):
        return self.m.thickness
    def drill(self,feature,x,y,dia,head=0.,post=False):
        # Clamp the finished profile on a backing plate for small bores.
        # This includes both service lugs and the bonded barrel seat.
        post=post or dia<=5.20
        p=V(x,y,-.002)
        a=cyl(dia,p,(self.t+.02)*Z)
        if not post:
            self.punches.append(a)
        self.holes.append(Hole('web',feature,x,y,dia,head,'post' if post else 'laser'))
        self.tools.append(cs(dia,head,p,(self.t+.02)*Z) if head else a)
    def window(self,*cuts):
        self.punches.extend(cuts)
        self.tools.extend(cuts)
    def bends(self):
        return []
    def finish(self,m,ref,label,color):
        self.shape=orient(bore(self.base,*self.tools),*self.basis)
        self.blank=bore(self.base,*self.punches)
        assert len(self.blank.Solids)==len(self.shape.Solids)==1,ref
        return m.add(ref,label,self.shape,color,self.m.stock,LASER,native=self)
