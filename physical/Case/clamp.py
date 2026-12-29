"""C3-CLIP-P and C3-CLIP-N, local X from the cable toward the socket.

The only current-carrying tooth is stationary. A retained, insulated screw
shoe seats the termination against a V instead of carrying the current.
"""
from datum import *
import bead,well,gallery

import adjust
from adjust import AXIS,HEIGHT,post_y,drive_y

COPPER='silver on C110'


def plug_stop(d=10.,gauge=False):
    y=post_y(d)
    if gauge:
        return cyl(d,(AXIS,y,-13.5),17.5*Z)
    flange=roundrect(87.5,-5.0,-13.25,25.,31.,2.25,1.5)
    return union(cyl(d,(AXIS,y,-11.),15.*Z),flange)


def grip(shell,pole):
    a=roundrect(8.,-10.5,-11.,106.,21.,22.,4.50)
    b=roundrect(85.5,1.,-11.,28.5,32.5,22.,1.50)
    a=union(a,b)
    horizontal=[e for e in a.Edges if e.BoundBox.ZLength<.001]
    a=a.makeFillet(1.5,horizontal)
    a=bore(a,block(89.,-3.50,-11.5,111.,24.5,5.0),
           cyl(8.,(AXIS,24.25,HEIGHT),10.*Y),cyl(10.4,(0.,0.,0.),12.*X))
    # Cover pocket, drilled and tapped before installing the sealed witness.
    a=bore(a,roundrect(34.8,-7.7,8.6,54.4,15.4,3.,1.7),
           cyl(11.8,(9.3,0,0),1.5*X))
    for x in (38.,86.):
        for y in (-4.5,4.5):
            a=bore(a,cyl(2.,(x,y,4.15),5.0*Z),cyl(2.25,(x,y,7.00),2.00*Z))
    # Lead gland and jaw bridge extend to the body. Far side remains sealed.
    for x in (15.,18.3,21.6,24.9,28.2):
        ledge=roundrect(x,-7.,10.5,1.6,14.,1.25,.75)
        a=union(a,ledge)
    # Markings are raised, permanent features. Colour is redundant.
    mark=roundrect(95.,6.,11.,10.,2.,.4,.9)
    if pole=='P':
        mark=union(mark,roundrect(99.,2.,11.,2.,10.,.4,.9))
    shell.add('Polarity','Permanent polarity marker',mark,WHITE if pole=='P' else ACCENT,
              'wear pad','overmould','CK-Sign-'+pole)
    return gallery.recess(shell,a,pole)


def access(m,pole):
    cover=roundrect(35.,-7.5,8.60,54.,15.,2.40,1.6)
    hits=[]
    for i,x in enumerate((38.,86.)):
        for j,y in enumerate((-4.5,4.5)):
            p=V(x,y,11.)
            hits.append(cs(2.30,4.65,p+.025*Z,-2.50*Z))
            hits.append(cyl(3.35,(x,y,8.55),.85*Z))
            shank=screw(2.,p-.04*Z,-6.*Z,flat=True,head=4.,hexsize=1.25)
            shank=bore(shank,ring(2.10,1.55,V(x,y,6.96),2.66*Z))
            clip=ring(3.35,1.72,V(x,y,9.20),.20*Z)
            ref=str(i)+str(j)
            m.add('Cap'+ref,'Fuse well • captive M2',shank,STEEL,SS,TURN,'CK-M2-service',
                  role='cover',note='2.00 thread. 2.15 withdrawal to release.')
            m.add('Catch'+ref,'Service • staked capture washer',clip,STEEL,'301 spring',LASER,
                  'CK-Lock',role='cover')
    cover=bore(cover,*hits)
    if pole=='P':
        glyph=roundrect(50.,-4.0,11.,24.,8.,.2,1.20)
        glyph=bore(glyph,roundrect(53.,-2.2,10.9,18.,4.4,.50,.65))
        m.add('LinkMarker','F101 • guarded source fuse',glyph,AMBER,'high adhesion PET','print','CK-Warn')
    m.add('Lid','Guarded link • lid' if pole=='P' else 'Return • service blind',cover,
          INK if pole=='P' else SEAL,GF,CUT,'CK-Cover',role='cover')


def neck(m,pole):
    g=ring(10.4,6.80,V(8.,0.,0.),4.*X)
    ribs=[g,ring(8.4,6.80,O,8.*X),ring(11.8,10.4,V(9.30,0,0),1.5*X)]
    for x in (0.,2.5,5.,7.):
        ribs.append(ring(9.5,8.40,V(x,0,0),1.*X))
    m.add('Boot','Jacket • exit relief',union(*ribs),SKIRT,
          'dielectric silicone','mould','C3-CLIP-SLEEVE')


def tooth(m):
    r=7./sqrt(3.)
    tooth=prism([(x,y,-8.) for x,y in [(93.,-3.5),(107.,-3.5),(107.,r),(100.,0.),(93.,r)]],13.*Z)
    m.add('Tooth','Sole post contact • stationary 120° V',tooth,BRASS,COPPER,CUT,'CK-V')


def jaw(i,d=10.):
    pole='PN'[i]
    m=Model('Jaw'+pole,'JAW'+str(i+1)+' • insulated clamp')
    a=grip(m,pole)
    a=adjust.apply(m,a,d)
    access(m,pole)
    neck(m,pole)
    tooth(m)
    well.install(m,i)
    bead.install(m,i)
    gallery.split(m,a,pole)
    return m


def blind():
    m=Model('JawBlind','Travel • protected jaw')
    m.add('Keeper','Insulating plug • close under shoe',plug_stop(),ACCENT,GF,'mould','CK-Blind')
    return m


if __name__=='__main__':
    for i in (0,1):
        m=jaw(i).merge(blind())
        assert not m.strict()
        assert m.check()==([],[])
