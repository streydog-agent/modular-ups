"""Local lane retention. Repeated three times. All dimensions installed."""
from datum import *
from loom import packed
from lead import FLOAT,stock,PIVOT,YAW,BODY_X,Z_POWER
from clamp import halves,blind
import spines

BAND='FR polyurethane 80A'
PAD='FR polyurethane 95A'
ELAST='FR VMQ'
RIBS=tuple((x,h+spines.POST_LO-TRAY) for x,_,_,h in spines.local_ribs(1))

def relieve(s):
    x,y,z,a,b,c=bounds(s)
    cuts=[block(i-1.,y-.1,-.1,i+1.,b+.1,h) for cent,h in RIBS
          for i in (cent-4.,) if x<i+1. and a>i-1. and z<h]
    return bore(s,*cuts)


def snap(spacing):
    # Adjacent tangents share a moulded web and independent push throats.
    radius=4.20
    m=.5*spacing
    s=block(-2.4,-radius-m,0.,2.4,radius+m,ZLOOM)
    for y in (-m,m):
        s=union(s,cyl(2.*radius,(-2.4,y,ZLOOM),4.8*X))
    for y in (-m,m):
        s=bore(s,cyl(7.10,(-2.5,y,ZLOOM),5.*X),
               block(-2.5,y-2.80,ZLOOM,2.5,y+2.80,ZLOOM+5.))
    return s


def clips(m):
    coords=((60.,9.20,X,Y),(60.,101.05,X,Y),(14.075,55.,Y,-X),(132.,25.50,X,Y))
    for i,(x,y,u,v) in enumerate(coords):
        spacing=(7.60,8.10,7.85,9.)[i]
        a=relieve(orient(snap(spacing),V(x,y,0.),u,v,Z))
        m.add('Snap'+str(i),'Lead • push seat',a,SEAL,ELAST,'mould','CK-Twin-%g'%spacing,
              note='7.10 bore on 4.8 chord. Press separately through 5.60 throat.')
    # Only the moulded barrel rests in the centre seat. The OEM knob,
    # wires and thermal pair never bear the payload or the cover.
    x=packed(0).p.x+BODY_X+26.
    y=packed(0).p.y
    z=ZLOOM+Z_POWER
    stock=union(block(x-3.,y-7.30,0.,x+3.,y+7.30,z),cyl(14.6,(x-3.,y,z),6.*X))
    s=bore(stock,cyl(12.10,(x-4.,y,z),8.*X),block(x-4.,y-5.,z,x+4.,y+5.,z+8.))
    m.add('FuseSeat','Holder • snap below fixed barrel',relieve(s),SEAL,ELAST,'mould',
          'CK-BodySeat',note='Verify actual barrel section and strain. Do not load the lock.')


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
          'CK-Band-'+('Wide' if centre>16. else 'Jaw'),
          note='Shift eye sideways to release. Capture 3.9 stem in round end.')
    d=centre+5.60
    seat=roundrect(-5.50,d+.50,0.,18.,11.50,13.60,1.40)
    pin=union(seat,button(centre))
    clip=relieve(f.apply(pin))
    m.add(name+'Seat','Grip • keyhole button',clip,SEAL,PAD,'mould','CK-Seat-'+name)


def anchor(m,i):
    """Support the hub and covered nose. No part inside either stock arm."""
    n='PN'[i]
    sign=1. if i else -1.
    local=packed(i).frame().at(stock(i))
    mid=local.move(PIVOT)
    x,y=mid.x,mid.y
    f=Frame(V(x,y,0.),sign*X,sign*Y,Z)
    fasten(m,n,f,15.20,29.95)
    root=union(block(-5.5,-19.0,0.,5.5,-14.,4.0),
               block(-5.5,-19.0,4.,5.5,-17.2,14.),
               block(-5.5,-19.0,14.,5.5,-18.4,22.))
    m.add(n+'Anchor','Clip • outboard strap anchorage',relieve(f.apply(root)),SEAL,
          PAD,'overmould','CK-HubFoot')
    # Contact is on the moulded boss, away from both the protruding
    # rivet and the temperature wire. No stock hinge is clamped shut.
    pad=block(x-3.,y-7.0,0.,x+3.,y-3.8,mid.z-10.45)
    m.add(n+'Rest','Clip • hub bearing',relieve(pad),SKIRT,ELAST,'mould','CK-Hub')
    # A travelling cap has one pocket in either orientation. Side rails
    # index its edges. The two stops act on nylon or insulated cap only.
    b=bounds(local.apply(blind().shape))
    x0,y0,z0,x1,y1,z1=b
    mx,my=(x1+x0)*.50,(y1+y0)*.50
    s=block(mx-5.,my-10.,0.,mx+5.,my+10.,z0)
    m.add(n+'Pad','Cover • sole',relieve(s),SKIRT,ELAST,'die cut','CK-Keeper-bed')
    for j,v in enumerate((-1.,1.)):
        yy=my+v*15.5/cos(radians(YAW[i]))
        # Translation ±3 in X and the cap's nine degree lead angle
        # consume clearance before the travel shoe reaches the guide.
        side=block(mx-2.,yy+v*1.,0.,mx+2.,yy+v*1.85,14.)
        m.add(n+'Side'+str(j),'Cover • lateral guide',relieve(side),SEAL,PAD,'mould','CK-Fence')
    rear=x1+FLOAT+.30
    far=block(rear,y0+1.,0.,rear+1.60,y0+11.,20.)
    # Compute the rear nylon face, never react against an insulated wire.
    face=local.at(Frame(O,X,-Y,-Z))
    b=bounds(face.apply(halves()[1]))
    front=b[0]-FLOAT-.30
    near=block(front-2.,b[1]+1.,0.,front,b[1]+9.,19.)
    for label,s in [('Near',near),('Far',far)]:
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
