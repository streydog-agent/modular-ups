"""Flush carrying apertures and the two opposing machined blind grip frames."""
from datum import *
import keys

RIM_Z=122.75
FOOT_Z=SHELF+1.
CENTRES=(0,2)


def axis(i):
    lane_frame=lane(i)
    return Frame(lane_frame.p-TRAY*Z,lane_frame.u,lane_frame.v,lane_frame.w)


def hole():
    return roundrect(63.35,44.85,H-METAL-.15,121.30,48.30,METAL+.30,4.65)


def footprint(z,height):
    return roundrect(64.,45.50,z,120.,47.,height,4.0)


def pocket():
    outer=footprint(FOOT_Z,RIM_Z-FOOT_Z)
    inner=roundrect(66.,48.5,FOOT_Z-.1,116.,42.,RIM_Z-FOOT_Z+.20,2.0)
    wall=bore(outer,inner)
    # Mill the return from the open floor. The front root is full depth.
    hook=block(65.8,47.,113.75,182.2,62.,RIM_Z)
    hook=hook.makeFillet(4.30,[e for e in hook.Edges if e.BoundBox.XLength>100. and e.BoundBox.YMin>61.])
    return union(wall,hook)


def pad():
    return roundrect(66.,48.5,FOOT_Z,116.,42.,.25,2.)


def install(m):
    for n,i in enumerate(CENTRES):
        f=axis(i)
        keys.install(m,n,f)
        m.add('Well'+str(n),'Handwell • continuous root',f.apply(pocket()),INK,
              '6061-T6',CUT,'CK-Grip',note='Machine inverted. Secure perimeter to carry ribs.')
        m.add('BaseFilm'+str(n),'Handwell • finger land',f.apply(pad()),SKIRT,PC,LASER,'CK-GripPad')


def fingers(full=False):
    # Rectangular prisms overstate the required corridor of four fingers.
    bottom=91.55
    height=24. if full else 22.
    rise=block(72.,65.,bottom,176.,65.+height,180.)
    curl=block(72.,49.,bottom,176.,65.+height,bottom+height)
    return union(rise,curl)


def test():
    a=pocket()
    a.check(True)
    skin=bore(block(62.,42.,123.80,186.,94.,125.),hole())
    f=fingers()
    assert intersection(f,a)<1.e-6
    assert intersection(f,skin)<1.e-6
    assert intersection(f,pad())<1.e-6
    assert intersection(fingers(True),a)>10.
    print('Grip 104 x 22 swept • minima deck, frame, lid',
          *[round(f.distToShape(s)[0],4) for s in (pad(),a,skin)])


if __name__=='__main__':
    test()
