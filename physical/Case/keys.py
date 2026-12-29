"""Short hex drivers captive in the left cheek of each separate grip."""
from datum import *

XK=68.70
ZK=97.50


def wrench(af):
    # Keep flats in register throughout the bend. Full solid, no tube.
    b=V(XK,79.50,ZK)
    c=b+4.*Z
    r=af/sqrt(3.)
    points=[b+r*(X*cos(i*pi/3.)-Z*sin(i*pi/3.)) for i in range(7)]
    bend=Part.Face(Part.makePolygon(points)).revolve(c,X,90.)
    return union(regular(af,V(XK,52.,ZK),27.5*Y),bend,regular(af,c+4.*Y,17.5*Z))


def clip(af,vertical=False):
    # 5 mm contact strip. Open inboard. Bond only the external cheek.
    d=3.7 if af==3. else 2.10
    h=1.20 if af==3. else .65
    if vertical:
        shape=block(66.,80.,110.,71.30,87.,115.)
        hole=cyl(d,(XK,83.5,109.8),5.4*Z)
        mouth=block(XK,83.5-h,109.8,71.5,83.5+h,115.2)
    else:
        shape=block(66.,56.,94.,71.30,61.,101.)
        hole=cyl(d,(XK,55.8,ZK),5.4*Y)
        mouth=block(XK,55.8,ZK-h,71.5,61.2,ZK+h)
    return bore(shape,hole,mouth)


def install(m,n,f):
    af=(3.,1.5)[n]
    label=str(n)
    m.add('Key'+label,'L wrench • %.1f AF'%af,f.apply(wrench(af)),STEEL,
          'S2 steel','form','CK-Wrench-%g'%af,note='Remove with lid shut through carrying opening.')
    seat=clip(af)
    for j,s in enumerate((seat,shift(seat,15.*Y),clip(af,True))):
        m.add('KeyClip'+label+str(j),'Driver retainer',f.apply(s),SEAL,'FR polyurethane 80A',
              'mould','CK-Wrench-clip-%g'%af)
