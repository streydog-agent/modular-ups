"""Local lane retention. Repeated three times. All dimensions installed."""
from datum import *
from loom import packed
from strain import FLOAT

BAND='FR polyurethane 80A'
PAD='FR polyurethane 95A'
ELAST='FR VMQ'
RIBS=((24.5,10.75),(78.,10.75),(141.,10.75),(158.,10.75),(222.,10.75),
      (267.,10.75),(307.,5.55),(356.,5.55),(388.,3.65),(398.,3.65))


def relieve(s):
    x,y,z,a,b,c=bounds(s)
    cuts=[block(i-1.,y-.1,-.1,i+1.,b+.1,h) for cent,h in RIBS
          for i in (cent-4.,) if x<i+1. and a>i-1. and z<h]
    return bore(s,*cuts)


def snap(count=2):
    # A short 4.8 chord permits a true R43 through either end. The mouth
    # is narrower than a free sleeve. Insert each captured core separately.
    m=4.50 if count==2 else 0.
    s=block(-2.4,-4.35-m,0.,2.4,4.35+m,ZLOOM)
    for y in ((-m,m) if count==2 else (0.,)):
        s=union(s,cyl(8.70,(-2.4,y,ZLOOM),4.8*X))
        s=bore(s,cyl(7.20,(-2.5,y,ZLOOM),5.*X),
               block(-2.5,y-2.80,ZLOOM,2.5,y+2.80,ZLOOM+5.))
    return s


def clips(m):
    coords=((60.,10.,X,Y),(60.,105.,X,Y),(12.50,57.50,Y,-X),
            (132.,25.50,X,Y),(132.,105.,X,Y),(267.0,14.,X,Y),(269.5,70.5,X,Y))
    for i,(x,y,u,v) in enumerate(coords):
        shape=orient(snap(2 if i<5 else 1),V(x,y,0.),u,v,Z)
        a=relieve(shape)
        m.add('Snap'+str(i),'Lead • push seat',a,SEAL,ELAST,'mould',
              'CK-Twin' if i<5 else 'CK-One',
              note='7.20 bore on 4.8 chord. Press separately through 5.60 throat.')


def arc(cx,cy,cz,d1,d2,width,y,z):
    p=V(cx-.50*width,cy,cz)
    shape=ring(2.*d2,2.*d1,p,width*X)
    clip=block(p.x-.1,cy,cz,p.x+width+.1,cy+y*(d2+.1),cz+z*(d2+.1))
    return shape.common(clip).removeSplitter()


def strap(centre=8.85,ceiling=29.75):
    # Two identical jaw straps fit in opposite orientations. The plug strap
    # is longer and spans the entire loose screw gauge. 0.8 carrying strip.
    r=2.40
    a=centre
    top=ceiling-r
    w=9.0
    parts=[block(-w/2.,-a,ceiling,w/2.,a,ceiling+.80)]
    for s in (-1.,1.):
        parts.append(arc(0.,s*a,top,r,r+.8,w,s,1.))
        parts.append(block(-w/2.,s*(a+r),14. if s<0 else 17.20,w/2.,s*(a+r+.80),top))
    d=a+5.60
    parts.append(arc(0.,d,17.20,r,r+.8,w,-1.,-1.))
    parts.append(block(-w/2.,d,14.00,w/2.,d+2.40,14.80))
    lip=roundrect(-5.5,d+.50,13.60,18.,11.50,1.60,1.40)
    eye=cyl(4.30,(0.,d+6.25,13.40),2.*Z)
    slot=block(0.,d+4.55,13.4,7.5,d+7.95,15.40)
    release=cyl(6.70,(7.50,d+6.25,13.40),2.*Z)
    parts.append(bore(lip,eye,slot,release))
    return union(*parts)


def button(centre):
    d=centre+5.60
    p=V(0.,d+6.25,13.60)
    return union(cyl(3.90,p,1.85*Z),cyl(6.2,p+1.85*Z,1.25*Z),
                 cone(6.20,5.20,p+3.10*Z,.5*Z))


def fasten(m,name,f,centre,height):
    s=strap(centre,height)
    m.add(name+'Band','Grip • transverse keeper',f.apply(s),ACCENT,BAND,'mould',
          'CK-Band-'+('Wide' if centre>10. else 'Jaw'),
          note='Shift eye sideways to release. Capture 3.9 stem in round end.')
    d=centre+5.60
    seat=roundrect(-5.50,d+.50,0.,18.,11.50,13.60,1.40)
    pin=union(seat,button(centre))
    clip=relieve(f.apply(pin))
    m.add(name+'Seat','Grip • keyhole button',clip,SEAL,PAD,'mould','CK-Seat-'+name)


def anchor(m,i):
    n='PN'[i]
    sign=1. if i else -1.
    y=14.0 if i else 70.5
    f=Frame(V(299.,y,0.),sign*X,sign*Y,Z)
    fasten(m,n,f,8.85,29.75)
    # Overmould the fixed side into the heel support. The strap is
    # replaceable with its foot. No rivet enters the lower bay.
    block0=block(-5.5,-12.85,0.,5.5,4.75,5.50)
    root=block(-5.5,-12.85,5.5,5.5,-10.95,14.)
    flange=block(-5.5,-12.85,14.,5.5,-12.05,22.)
    seat=block(-5.5,-4.75,5.5,5.5,4.75,7.0)
    m.add(n+'Anchor','Insulated heel support',relieve(f.apply(union(block0,root,flange,seat))),SEAL,
          PAD,'overmould','CK-Shoe')
    # Crosswise drift is opposed at the heel and mid-body, independent
    # of friction in the two load pads. Do not touch the fuse cover.
    for j,x in enumerate((319.,344.)):
        pad=block(x-4.,y-4.50,0.,x+4.,y+4.50,7.0)
        root=block(x-4.,y-12.8,0.,x+4.,y+12.8,3.)
        for side in (-1.,1.):
            cheek=block(x-4.,y+side*10.95,3.,x+4.,y+side*12.8,17.0)
            root=union(root,cheek)
        m.add(n+'Brace'+str(j),'Grip • side shoulders',relieve(union(root,pad)),SEAL,
              PAD,'mould','CK-Cradle')
    p=packed(i).p.x
    m.add(n+'Rest','Blind • sole bearing',block(374.,y-2.,0.,381.,y+18.,4.75),
          SKIRT,ELAST,'die cut','CK-Keeper-bed')
    front=p+8.-FLOAT-.70
    rear=p+114.+FLOAT+.70
    s1=block(front-3.50,y-4.,0.,front,y+4.,11.5)
    s2=block(rear,y+3.,0.,rear+3.60,y+10.,23.0)
    for label,s in [('Near',s1),('Far',s2)]:
        m.add(n+label,label+' • axial float stop',relieve(s),SKIRT,PAD,'mould','CK-'+label+'-'+n)


def plug(m):
    f=tr((196.,25.50,0.))
    fasten(m,'Inlet',f,17.0,29.95)
    root=union(block(190.5,3.60,0.,201.5,6.80,14.),
               block(190.5,3.60,14.,201.5,5.30,22.))
    m.add('Stem','Plug • fixed strap anchor',root,SEAL,PAD,'overmould','CK-Plug-foot')
    m.add('PlugBed','Plug • underside bearing',block(186.,14.,0.,200.,37.,.815),
          SKIRT,ELAST,'die cut','CK-Plug-seat')
    cap=block(191.50,16.,24.165,200.50,35.,29.95)
    m.add('Cap','Plug • protected upper shoulder',cap,SEAL,ELAST,'die cut','CK-Plug-crown')
    for i,(a,b) in enumerate(((7.50,11.30),(39.70,43.50))):
        m.add('PlugSide'+str(i),'Plug • fixed casing cheeks',block(191.,a,0.,201.,b,12.),
              SEAL,PAD,'mould','CK-Plug-Side')
    m.add('PlugA','Plug • rear abutment',block(166.,17.50,0.,170.1,33.50,9.0),
          SEAL,PAD,'mould','CK-Plug-tail')
    m.add('PlugB','Plug • front abutment',block(211.60,13.5,0.,215.6,36.5,10.),
          SEAL,PAD,'mould','CK-Plug-nose')


def cradles():
    m=Model('Seats','Cord retention')
    clips(m)
    for i in (0,1):
        anchor(m,i)
    plug(m)
    return m


if __name__=='__main__':
    m=cradles()
    print(m.strict())
    print(m.check())
