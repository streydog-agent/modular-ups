"""BU-111 stock keep-outs. Never use these profiles to make a clip.

X points from the cable to the teeth. The cabled arm supplies one pole.
Closed reference is the measured artwork rescaled to Mueller's nominal
spans. Internal paths, tooth height and the pivot require incoming samples.
"""
from lead import *
import bead

PAD_Y=26.67
HUB=20.8
PIV_X=PIVOT.x


def slab(coords,z,h):
    return prism([(x,y,z) for x,y in coords],h*Z)


def profile(points,h):
    s=slab(points,-h/2.,h)
    # Small radii protect the hand. Do not alter the two datum faces.
    edges=[e for e in s.Edges if e.BoundBox.ZLength<.001]
    return s.makeFillet(.45,edges)


@lru_cache(None)
def halves():
    # Rotating halves are *one* purchased clip. Projected silhouettes
    # digitized from the vendor photograph. Angles are not toleranced.
    hub=cyl(HUB,(PIV_X,0.,-13.),26.*Z)
    outer=[(10.5,25.48),(12.,PAD_Y),(15.,PAD_Y),(20.,25.40),(34.,20.50),
           (38.,18.45),(47.,15.10),(53.,13.10),(58.,12.1),(64.,12.1),
           (72.,13.4),(80.,13.75),(87.,13.38),(93.,12.20),(100.,10.0),
           (105.2,7.1),(106.68,5.55),(106.68,1.40),(105.9,.0),(105.,.0),
           (105.,5.50),(90.,5.50),(78.,5.0),(73.,4.60),(69.,3.10),
           (63.,.4),(58.,.4),(46.,4.20),(33.,9.),(21.,13.),(12.,16.)]
    # Socket is coaxial with the ribbed cable entry. Back of the other
    # handle is closed. Both seat outside the factory pivot.
    fixed=profile(outer,15.4)
    finger=profile(outer,15.4)
    axis=rotate(-WING,EXIT)
    big=2.*EXIT.x/sin(radians(WING))
    ribs=[cyl(big,EXIT,11.75*axis.u)]
    for x in (1.,2.35,3.70,5.05,6.40,7.75,9.10):
        ribs.append(cyl(8.42,EXIT+x*axis.u,.66*axis.u))
    fixed=union(fixed,*ribs)
    # Shoulder hole for a sleeved, single insulated stock wire only.
    fixed=bore(fixed,hub,cyl(4.9,EXIT-.1*axis.u,12.10*axis.u),
               cyl(4.20,EXIT+11.99*axis.u,5.01*axis.u))
    finger=bore(finger,hub)
    # Brass insert with isolated serrations. Front and deep contact
    # witnesses. The polylines are contact gauges, not factory tooling.
    rake=[(90.,5.50),(105.,5.50),(105.,GAP),(102.9,2.90),(101.6,.60),
          (99.8,2.90),(98.8,.50),(97.,2.9),(96.,GAP),
          (94.4,2.90),(93.,.60),(91.5,2.90),(90.,.68)]
    tooth=slab(rake,-6.1,12.2)
    pin=cyl(5.4,(PIV_X,0.,-11.175),22.35*Z)
    pivot=ring(HUB,5.4,V(PIV_X,0.,-10.45),20.9*Z)
    pivot=pivot.makeFillet(.8,[e for e in pivot.Edges if e.Length>40.])
    pin=bore(pin,cyl(3.2,(PIV_X,0.,10.6),1.0*Z),cyl(3.2,(PIV_X,0.,-11.6),1.0*Z))
    return fixed,finger,tooth,pivot,pin


def clip(i,opening=0.):
    """Local stock model. Body includes the concealed spring allocation."""
    name=CLIPS[i]
    colour=('D72832','25252C')[i]
    m=Model('Stock'+'PN'[i],name+' • '+NAMES[i])
    fixed,finger,tooth,pivot,pin=halves()
    moving=arm(opening).at(Frame(O,X,-Y,-Z))
    for k,title,shape,c,s in (
        ('CableArm','Nylon • solder side',fixed,colour,'nylon'),
        ('Grip','Nylon • squeeze arm',moving.apply(finger),colour,'nylon'),
        ('Jaw','Brass • post path',tooth,BRASS,'brass'),
        ('Isolated','Brass • floating jaw',moving.apply(tooth),GOLD,'brass'),
        ('Pivot','Insulated pivot and return spring space',pivot,colour,'nylon'),
        ('Pin','Pivot heads',pin,STEEL,'steel')):
        m.add(k,name+' • '+title,shape,c,s,PURCHASE,name,origin='Mueller BU-111-@',
              note='Included with one stock clip. Envelope only. No published internal build.')
    return m


def jaw(i,d=None):
    """Installed posture in the shoulder basis. d=None is stored."""
    stored=d is None
    m=Model(('Jaw' if stored else 'Open')+'PN'[i],NAMES[i]+' • '+CLIPS[i])
    s=clip(i,0. if stored else angle(d))
    bead.install(s,i)
    return m.merge(s,basis=stock(i).basis())


def blind():
    """One slip-over dielectric travel cap, common to red and black clips."""
    m=Model('JawBlind','Travel • tooth cover')
    shell=roundrect(85.,-15.5,-13.35,24.,31.,23.15,1.5)
    pocket=roundrect(83.,-14.4,-12.45,25.,28.8,21.15,1.)
    m.add('Keeper','Pull-off insulating cap',bore(shell,pocket),ACCENT,
          'dielectric elastomer','dip mould','CK-Cap',note='Slide over closed jaw in storage.')
    return m


def stored(i):
    return jaw(i).merge(blind(),basis=stock(i).basis())


if __name__=='__main__':
    for i in (0,1):
        m=clip(i)
        assert not m.strict()
        assert m.check()==([],[])
        b=dim(m.shape)
        assert all(abs(h-l-n)<1.e-4 for l,h,n in zip(b,b[3:],SIZE)),b
        full=stored(i)
        assert full.check()==([],[])
        assert clip(i,angle(20.)).check()==([],[])
