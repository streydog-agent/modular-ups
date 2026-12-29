"""Adapter attachment, independent control access and fuse service."""
from loadkit import *
from carrier import carrier
from interlocks import guards
from schurter import socket as fecsocket,hole as fechole
from metals import plane,S08,ready

FEC=V(-79.50,64.5,74)
STOP=V(-78.35,100.75,39.)
CANOPY='Control deck'
SUPPORT='Dock hardware'
FUSE_POSTS=(-93.90,-64.90)
COVER_Y=59.30
REAR=STOP.y+36.50
MOUTH=REAR-8.72

def ports():
    """ZBE102. Same exit trial as ST stop. One NC only behind the metal collar."""
    co=cos(radians(10))
    si=sin(radians(10))
    for pin,h,sign in ((11,15.70,1.),(12,-16.30,-1.)):
        p=V(STOP.x,MOUTH,STOP.z+h)
        t=si*Y+sign*co*Z
        normal=co*Y-sign*si*Z
        yield pin,p,t,p-t*6.05+normal*3.50,normal

def stop():
    """Metal XB4 collar with the single ZBE102 in the centre seat."""
    m=Model('S9150',CANOPY)
    # The head drawing specifies 39.5 above the panel and 57 total.
    # Bottom mounting part fits inside the matching ZB4BZ009. The 36.5
    # dimension behind the panel in ZBE102 p5 includes that collar.
    barrel=union(cyl(22,(0,0,-17.5),17.6*Z),cyl(29,(0,0,0),5.5*Z),
                 cyl(25,(0,0,5.45),20.2*Z))
    m.add('S9150_Barrel','ZB4BS844 · turn to release',barrel,STEEL,
          'chrome-plated metal',PURCHASE,'ZB4BS844',origin='ZB4BS844 p5')
    cap=union(cyl(29,(0,0,25.65),7.35*Z),cone(29,40,(0,0,33),1.4*Z),
              cyl(40,(0,0,34.4),4.1*Z),cone(40,36,(0,0,38.5),1.*Z))
    m.add('S9150_Red','Ø40 stop mushroom',cap,RED,'actuator',
          PURCHASE,'Included with head',origin='ZB4BS844 p5',role='stop')
    collar=union(lever_plate(-14.5,-23.25,-10,29,46.5,8.5,2.5),
                 cyl(27,(0,0,-18.),8.1*Z))
    m.add('S9150_Collar','Metal fixing collar',bore(collar,cyl(22.2,(0,0,-18.1),17.*Z)),
          TIN,'die casting',PURCHASE,'ZB4BZ009',origin='ZBE102 p5')
    a=Model('Operator').merge(m,basis=(STOP,X,Z,-Y))
    base=prism([(STOP.x-4.90,REAR+d,STOP.z+h) for d,h in (
        (0.,-14.8),(0.,14.2),(-4.12,15.7),(-14.,15.7),(-18.50,13.8),
        (-18.50,-12.8),(-9.987,-16.30),(-4.12,-16.30))],9.80*X)
    for n,p,t,q,w in ports():
        # Trial wire clearance, deliberately smaller than ST. The 3.75
        # envelope makes a degenerate trim on exchange. No OEM machining.
        base=bore(base,cyl(3.60,p+.25*t,-8.70*t),cyl(6.10,q-.02*w,6.8*w))
        slot=bore(cyl(5.52,q,1.1*w),
                  orient(block(-3.,-.45,0.,3.,.45,1.),q+.45*w,X,w.cross(X),w))
        a.add('S9150_T'+str(n),'NC clamp · PZ1 or blade 4',slot,
              TIN,SS,PURCHASE,'Included with ZBE102')
    a.add('S9150','ZBE102 · one NC block',base,BLACK,'contact block',PURCHASE,
          'ZBE102',origin='ZBE102 p5',note='Confirm actual port pitch and orientation installed.')
    return a

def fuse(draw=0.):
    return Model('Fuse').merge(fecsocket('2101',panel_t=1.5,draw=draw,
                          fuse='0314020.MXP'),basis=(FEC,-X,Y,-Z),
                          note='F2101 gauge sample, keyed flat to +X. Selection on HOLD')

def deck():
    m=Model('Dock fittings',CANOPY)
    ringpanel=lever_plate(-93.2,100.75,13.,30.90,1.5,52.,3.,Y)
    ringpanel=bore(ringpanel,cyl(22.5,STOP-Y,3.*Y),
                   block(-94.,100.,12.,-82.,103.,23.25))
    m.add('OperatorPanel','Recessed 22.5 punched deck',ringpanel,AL,SS,LASER,'LD-11')
    front=lever_plate(-96.30,64.5,60.,33.80,1.5,25.8,1.50,Y)
    front=bore(front,orient(fechole(1.5),FEC,-X,Y,-Z))
    for x in FUSE_POSTS:
        for z in (65.,81.):
            front=bore(front,cyl(2.40,(x,64.49,z),1.56*Y))
    m.add('FusePanel','Service panel · FEC single flat',front,AL,SS,LASER,'LD-12')
    return m

def deadfront():
    """Replaceable fuse cassette. Cover closes the carrier slot for transport."""
    m=Model('FEC control',CANOPY)
    lid=plane(S08,COVER_Y*Y,Z,X,61.6,-96.3,85.4,-62.5,1.2)
    for i,x in enumerate(FUSE_POSTS,1):
        a,b=((-96.3,-91.55) if i==1 else (-67.20,-62.30))
        ear=block(a,66.,62.,b,70.50,83.80)
        for j,z in enumerate((65.,81.),1):
            p=V(x,64.5,z)
            ear=bore(ear,cyl(2.,p,5.4*Y))
            m.add('FaceSet'+str(i)+str(j),'FEC cassette screw',
                  screw(2.,p,5.*Y,head=3.80,h=2.,hexsize=1.50),
                  STEEL,SS,PURCHASE,'ISO 4762 M2 x 5')
        m.add('FuseEar'+str(i),'Weld-in threaded rail',ear,TIN,SS,CUT,'LD-86-'+str(i))
        p=V(x,COVER_Y,73.)
        collar=ring(4.0,2.,p+.80*Y,(64.50-COVER_Y-.80)*Y)
        collar=bore(collar,cs(2.,4.3,p-.01*Y,4.*Y))
        m.add('FuseShoulder'+str(i),'Cover stud · tapped',collar,STEEL,SS,TURN,
              'LD-87',note='Join to panel before mounting socket')
        lid.drill('Cold cover fastener',73.,x,2.4,4.30)
        m.add('FuseBlankBolt'+str(i),'Cover screw',
              screw(2.,p+.06*Y,4.*Y,head=3.60,hexsize=1.30,flat=True),
              STEEL,SS,TURN,'LD-88S',role='bench cover')
    a=ready(m,'FuseBlank',lid,'LD-88','Service-only fuse shield',ACCENT)
    a.role='bench cover'
    return m

def rail_seat():
    m=Model('Carrier seat',SUPPORT)
    seat=block(-12.,79.,57.5,-.7,168.5,59.5)
    # Independent anchors to the four threaded bushes. Bottom assembly
    # access. Only the lower wing reaches Z58.977. Keep a 7.50 web
    # across its relief and mill round internal transitions.
    seat=bore(seat,lever_plate(-4.5,144.,56.,5.8,7.,5.,1.))
    for i,y in enumerate(BOLTS):
        p=V(-4.8,y,57.5)
        seat=bore(seat,cyl(2.9,p-.2*Z,2.4*Z))
        m.add('RailBolt'+str(i+1),'M2.5 · four turns above rail base',
              screw(2.5,p,6*Z,head=4.5,h=2.5,hexsize=2),STEEL,SS,PURCHASE,
              'ISO 4762 M2.5 x 6')
    m.add('DockSole','Relieved INV shoulder',seat,AL,SS,LASER,'LD-13')
    return m

def populated(packed=True):
    kit=Model('Adapter')
    for assembly in [guards(packed),rail_seat(),carrier(),stop(),fuse(),deck()]:
        kit.merge(assembly)
    return kit

if __name__=='__main__':
    unit=populated()
    print('Self test',flush=True)
    invalid,bad=unit.check()
    print('Station test',flush=True)
    rail=station(True)
    overlap=list(unit.collisions(rail))
    print('Station common volume',overlap)
    assert not (invalid or bad or overlap)
