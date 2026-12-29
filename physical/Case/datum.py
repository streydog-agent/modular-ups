"""Cold physical kit placement in mm. The mechanical register uses basis columns."""
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
from math import pi,acos,asin,atan2,degrees,radians,cos,sin,sqrt
import csv,sys,os

HERE=Path(__file__).resolve().parent
PHYSICAL=HERE.parent
sys.path.insert(0,str(PHYSICAL/'Station'))
from solid import *
from radii import Bend


def rows(p):
    with p.open(newline='',encoding='utf8') as f:
        return list(csv.DictReader(f))


@dataclass(frozen=True)
class Frame:
    p: object
    u: object
    v: object
    w: object

    def __post_init__(self):
        assert (self.u.cross(self.v)-self.w).Length<1.e-6
        assert max(abs(x.Length-1.) for x in (self.u,self.v,self.w))<1.e-6

    def basis(self):
        return self.p,self.u,self.v,self.w

    def delta(self,pt):
        x,y,z=pt
        return x*self.u+y*self.v+z*self.w

    def move(self,p):
        return self.p+self.delta(p)

    def at(self,f):
        return Frame(self.move(f.p),self.delta(f.u),self.delta(f.v),self.delta(f.w))

    def inverse(self):
        q=Frame(O,*[V(*k) for k in zip(self.u,self.v,self.w)])
        return q.at(tr(-self.p))

    def apply(self,s):
        return orient(s,*self.basis())

    def placement(self):
        return App.Placement(self.p,App.Rotation(self.u,self.v,self.w,'ZXY'))

    @staticmethod
    def pose(r):
        vec=lambda labels: V(*[float(r[c]) for c in labels])
        return Frame(vec('XYZ'),*(vec([axis+c for c in 'xyz']) for axis in 'UVW'))


def tr(v=O):
    return Frame(V(v),X,Y,Z)


def boot(index=0):
    a=radians(15.)
    return Frame(V(59.5+126*index,0.,79.),V(cos(a),0.,-sin(a)),Y,V(sin(a),0.,cos(a)))


def numbers(f):
    return [round(k,10)+0. for b in f.basis() for k in b]


def nominal():
    return (424.,355.,125.)


# Physical body outside. Add the carry hardware separately.
L,D,H=nominal()
METAL=1.20
ROW=tr((16.3,3.7,1.90))
LOAD=tr((407.9,151.,2.00))
RESERVE=(-403.5,59.,0.,11.70,200.5,86.70)
SHELF=89.95
TRAY=91.20
SLOT=116.
ZLOOM=18.50
NEUTRAL=500.
BOOT_X=161.
BOOT_Y=21.
PACK_PLUG=tr((BOOT_X+43.60,BOOT_Y-84.6,ZLOOM+.715))
STATION=PHYSICAL/'Station'
EL=PHYSICAL.parent/'electronics'/'Interconnect'
INK='102D43'
EDGE='8DA5AC'
SEAL='426174'
PEEK='unfilled PEEK'


def lane(i):
    assert 0<=i<=2
    if i==2:
        return Frame(V(L-4.,D-4.,TRAY),-X,-Y,Z)
    return tr((4.,4.+i*SLOT,TRAY))


def dim(s):
    return tuple(round(x,5)+0. for x in bounds(s))
