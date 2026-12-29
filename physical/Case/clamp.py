"""C3-CLIP-P and C3-CLIP-N, local X from the cable toward the socket.

The only current-carrying tooth is stationary. A retained, insulated screw
shoe seats the termination against a V instead of carrying the current.
"""
from datum import *

AXIS=100.
HEIGHT=-1.50
APEX=14.-5.*sqrt(2.)
BAY=(35.,-7.5,-6.,89.,7.5,11.)
COPPER='silver on C110'
PHOS='plated spring copper'


def post_y(diameter):
    return APEX+(diameter/2.)*sqrt(2.)


def drive_y(diameter):
    return post_y(diameter)+.5*diameter


def plug_stop(d=10.,gauge=False):
    y=post_y(d)
    if gauge:
        return cyl(d,(AXIS,y,-13.5),17.5*Z)
    flange=roundrect(90.5,5.5,-13.25,19.,17.,2.25,2.5)
    return union(cyl(d,(AXIS,y,-11.),15.*Z),flange)


def grip(shell,pole):
    a=roundrect(8.,-10.5,-11.,106.,21.,22.,4.50)
    b=roundrect(85.5,1.,-11.,28.5,32.5,22.,4.50)
    a=union(a,b)
    horizontal=[e for e in a.Edges if e.BoundBox.ZLength<.001]
    a=a.makeFillet(1.5,horizontal)
    a=bore(a,block(92.,4.,-11.5,108.,24.5,5.0),
           cyl(8.,(AXIS,24.25,HEIGHT),10.*Y),cyl(10.4,(0.,0.,0.),12.*X))
    # Cover pocket, drilled and tapped before installing the sealed witness.
    a=bore(a,roundrect(34.8,-7.7,8.6,54.4,15.4,3.,1.7),
           block(41.,-6.4,-1.8,82.,6.4,9.0))
    for x in (38.,86.):
        for y in (-4.5,4.5):
            a=bore(a,cyl(2.,(x,y,3.9),6.*Z))
    # Lead gland and jaw bridge extend to the body. Far side remains sealed.
    for x in (15.,18.3,21.6,24.9,28.2):
        ledge=roundrect(x,-7.,10.5,1.6,14.,1.25,.75)
        a=union(a,ledge)
    # Markings are raised, permanent features. Colour is redundant.
    mark=roundrect(95.,11.,11.,10.,2.,.4,.9)
    if pole=='P':
        mark=union(mark,roundrect(99.,7.,11.,2.,10.,.4,.9))
    shell.add('Polarity','Permanent polarity marker',mark,WHITE if pole=='P' else ACCENT,
              'wear pad','overmould','CK-Sign-'+pole)
    return a


def drive(m,d):
    pos=drive_y(d)
    def axle(at):
        return V(AXIS,at,HEIGHT)
    bushing=ring(8.,6.,axle(24.5),9.*Y)
    m.add('Boss','Shoe • captured M6 female thread',bushing,EDGE,PEEK,TURN,'CK-Thread')
    # A peened shoulder passes through an insulating shoe after shaft insertion.
    screwbody=union(cyl(6.,axle(pos+2.),18.*Y),cyl(3.,axle(pos+.5),2.*Y))
    m.add('Spindle','Stationary post • M6 x 1 adjuster',screwbody,EDGE,PEEK,TURN,'CK-Turn')
    shoe=bore(cyl(10.,axle(pos),2.*Y),cyl(3.,axle(pos+.5),2.*Y))
    m.add('Foot','Post • pressure pad',shoe,SKIRT,PEEK,TURN,'CK-Pad')
    wheel=cyl(19.,axle(pos+17.5),6.*Y)
    wheel=wheel.makeFillet(.62,[e for e in wheel.Edges if e.Length>20])
    grooves=[]
    for k in range(24):
        a=radians(360*k/24.)
        grooves.append(cyl(1.7,axle(pos+17.)+9.80*(cos(a)*X+sin(a)*Z),7.*Y))
    wheel=bore(wheel,cyl(6.,axle(pos+17.),3.*Y),*grooves,
               regular(4.,axle(pos+23.55),-3.2*Y))
    m.add('Wheel','Insulated adjustment • 24 scallops',wheel,SKIRT,GF,'mould','CK-Wheel')


def access(m,pole):
    cover=roundrect(35.,-7.5,8.60,54.,15.,2.40,1.6)
    hits=[]
    for i,x in enumerate((38.,86.)):
        for j,y in enumerate((-4.5,4.5)):
            p=V(x,y,11.)
            hits.append(cs(2.30,4.65,p+.025*Z,-2.50*Z))
            m.add('Cap'+str(i)+str(j),'Well • flush M2 screw',screw(2.,p-.04*Z,-6.*Z,
                        flat=True,head=4.,hexsize=1.25),STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
    cover=bore(cover,*hits)
    if pole=='P':
        glyph=roundrect(50.,-4.0,11.,24.,8.,.2,1.20)
        glyph=bore(glyph,roundrect(53.,-2.2,10.9,18.,4.4,.50,.65))
        m.add('LinkMarker','F101 • guarded source fuse',glyph,AMBER,'high adhesion PET','print','CK-Warn')
    m.add('Lid','Guarded link • lid' if pole=='P' else 'Return • service blind',cover,
          INK if pole=='P' else SEAL,GF,CUT,'CK-Cover')


def neck(m,pole):
    g=ring(10.4,6.80,V(8.,0.,0.),4.*X)
    ribs=[g,ring(8.4,6.80,O,8.*X)]
    for x in (0.,2.5,5.,7.):
        ribs.append(ring(9.5,8.40,V(x,0,0),1.*X))
    m.add('Boot','Jacket • exit relief',union(*ribs),SKIRT,
          'dielectric silicone','mould','C3-CLIP-SLEEVE')


def tooth(m):
    r=APEX+6.
    tooth=prism([(x,y,-8.) for x,y in [(94.,4.),(106.,4.),(106.,r),(100.,APEX),(94.,r)]],13.*Z)
    m.add('Tooth','Sole post contact • stationary 90° V',tooth,BRASS,COPPER,CUT,'CK-V')


def jaw(i,d=10.):
    pole='PN'[i]
    m=Model('Jaw'+pole,'JAW'+str(i+1)+' • insulated clamp')
    a=grip(m,pole)
    drive(m,d)
    access(m,pole)
    neck(m,pole)
    tooth(m)
    m.add('Shell','Moulded grip • '+pole,a,RED if i==0 else BLACK,GF,'mould','C3-CLIP-'+pole)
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
