"""Captive rotating nut and non-rotating shoe. Translation 1 mm/revolution."""
from datum import *

AXIS=100.
HEIGHT=0.
WHEEL=20.4
PITCH=1.
STAKE=10.45
ANGLE=120.
SINE=sin(radians(ANGLE/2.))
TRAVEL=4.5
PAWL_OD=1.66
LOCK_Z=STAKE/sqrt(2.)
LOCK_X=AXIS-LOCK_Z


def post_y(d):
    return d/(2.*SINE)


def drive_y(d):
    return post_y(d)+.5*d


def axle(y):
    return V(AXIS,y,HEIGHT)


def key(lo,hi,d):
    cylinder=cyl(d,axle(lo),(hi-lo)*Y)
    a=d/2.-.35
    return cylinder.common(block(95.,lo-.1,-a,105.,hi+.1,a)).removeSplitter()


def boss(m):
    guide=bore(cyl(8.,axle(24.5),9.*Y),key(24.25,33.8,6.15))
    m.add('Boss','Shoe • anti-rotation guide',guide,EDGE,PEEK,CUT,'CK-Guide')
    collar=ring(14.,6.25,axle(38.60),.40*Y)
    m.add('Washer','Wheel • thrust washer',collar,EDGE,PEEK,TURN,'CK-Thrust')


def screwseat(m,d,empty=False):
    pos=drive_y(d)
    body=union(key(pos+2.,pos+32.30,6.),cyl(3.,axle(pos+1.),1.5*Y))
    m.add('Spindle','M6 × 1 spindle • twin longitudinal flats',body,EDGE,PEEK,CUT,'CK-Screw',
          role='shoe',note='Trial Ø6.00 flats ±2.65. Validate partial thread and upset boss.')
    shoe=bore(cyl(10.,axle(pos+.70),1.30*Y),cyl(3.,axle(pos+1.),1.5*Y))
    m.add('Foot','Post • welded pressure pad',shoe,SKIRT,PEEK,TURN,'CK-Pad',role='shoe')
    cast=cyl(10.,axle(pos-.25),.95*Y)
    boot=cast if empty else bore(cast,cyl(d,(AXIS,post_y(d),-10.),20.*Z))
    m.add('Cushion','Post • compliant pressure face',boot,SEAL,'dielectric elastomer',
          'mould','CK-Face',role='shoe',note='0.95 free. 0.25 compression at nominal centre.')


def wheel(m,clock=0.):
    blank=cyl(WHEEL,axle(33.80),4.80*Y)
    blank=blank.makeFillet(.35,[e for e in blank.Edges if e.Length>20.])
    grooves=[]
    for k in range(24):
        a=radians(15.*k+clock)
        grooves.append(cyl(2.10,axle(33.65)+STAKE*(cos(a)*X+sin(a)*Z),5.15*Y))
    nut=bore(blank,cyl(6.,axle(33.6),5.20*Y),*grooves)
    m.add('Wheel','Insulated adjusting nut • M6 × 1 • 24 stops',nut,SKIRT,GF,'mould','CK-Wheel',role='nut')


def back(m,a):
    plate=roundrect(-7.5,-15.50,0.,15.,31.,3.70,1.85)
    plate=orient(plate,V(100.,39.,0.),Z,X,Y)
    plate=bore(plate,cyl(6.35,axle(38.8),4.10*Y))
    for i,x in enumerate((88.,112.)):
        plate=union(plate,block(x-1.15,33.50,-5.2,x+1.15,39.,5.20))
        for j,z in enumerate((-3.6,3.6)):
            p=V(x,42.70,z)
            plate=bore(plate,cs(1.86,3.88,p+.02*Y,-9.50*Y))
            a=bore(a,cyl(1.60,V(x,33.65,z),-6.0*Y))
            m.add('Yoke'+str(i)+str(j),'Pressure bridge • M1.6',screw(1.60,p-.04*Y,-12.*Y,
                  flat=True,head=3.2,hexsize=1.0),STEEL,SS,PURCHASE,'DIN 7991 M1.6 x 12')
    m.add('Yoke','Mechanical pressure bridge',plate,SKIRT,GF,CUT,'CK-Frame')
    return a


def slider():
    x=LOCK_X
    return union(block(x-1.40,26.,6.45,x+1.40,28.,9.20),
                 block(x-.80,26.,9.,x+.80,28.,11.20),
                 cyl(PAWL_OD,(x,27.6,LOCK_Z),9.8*Y))


def safety(m,s=0.):
    """Axial locking finger offset by 45°. Guided spring and thumb piece."""
    assert 0.<=s<=TRAVEL
    x=LOCK_X
    m.add('Spring','Lock • spring annular gauge',
          ring(2.,1.55,(x,15.,8.25),(11.-s)*Y),STEEL,'302 spring',PURCHASE,'CK-Spring',
          note='Free 14, wire 0.20. Installed 11.0 to 6.5. Spring wire not resolved.')
    m.add('Pawl','Positive wheel stop',shift(slider(),-s*Y),AMBER,'PEEK GF30',CUT,
          'CK-Pawl',role='slider')
    button=roundrect(x-3.,24.,11.2,6.,5.,.6,.7)
    m.add('Button','Slide to release',shift(button,-s*Y),AMBER,'PEEK GF30',CUT,
          'CK-Tab',role='slider',note='Stake after the captive pawl guide.')


def chase(m,a):
    x=LOCK_X
    # A loose seat lets the slider enter before the spring is installed.
    seat=union(block(x-1.43,13.5,6.30,x+1.43,15.,9.30),
               cyl(1.20,(x,15.,8.25),6.*Y))
    m.add('Mandrel','Return spring • anti-buckling pilot',seat,SEAL,PEEK,CUT,'CK-Return-guide')
    a=bore(a,block(x-1.55,13.5,6.30,x+1.55,28.,11.4),
           block(x-2.60,13.5,9.30,x+2.60,29.,11.50),
           cyl(1.95,(x,27.90,LOCK_Z),6.0*Y))
    cover=bore(block(x-2.60,13.5,9.30,x+2.60,29.,11.),
               block(x-.92,21.38,9.18,x+.92,29.1,11.1))
    m.add('PawlGuide','Shoulder • captive slider and pilot seat',cover,SKIRT,
          PEEK,CUT,'CK-Slide',note='Fix two edges clear of slot after spring and slider.')
    return a


def apply(m,body,d):
    boss(m)
    screwseat(m,d)
    wheel(m)
    safety(m)
    return chase(m,back(m,body))
