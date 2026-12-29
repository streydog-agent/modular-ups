"""Adapter attachment, independent control access and fuse service."""
from loadkit import *
from carrier import carrier
from interlocks import guards
from schurter import socket as fecsocket,hole as fechole

FEC=V(-79.50,64.5,74)
STOP=V(-78.35,100.75,39.)
CANOPY='Control deck'
SUPPORT='Dock hardware'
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
        base=bore(base,cyl(3.75,p+.25*t,-8.70*t),cyl(6.10,q-.02*w,6.8*w))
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
    ringpanel=lever_plate(-93.2,100.75,13.,30.45,1.5,52.,3.,Y)
    ringpanel=bore(ringpanel,cyl(22.5,STOP-Y,3.*Y))
    m.add('OperatorPanel','Recessed 22.5 punched deck',ringpanel,AL,CASE,LASER,'LD-11')
    front=lever_plate(-96.,64.5,60.,33.,1.5,25.8,2.,Y)
    front=bore(front,orient(fechole(1.5),FEC,-X,Y,-Z))
    m.add('FusePanel','Service panel · FEC single flat',front,AL,CASE,LASER,'LD-12')
    return m

def rail_seat():
    m=Model('Carrier seat',SUPPORT)
    seat=block(-12.,79.,57.5,-.7,168.5,59.5)
    # Independent anchors to the four threaded bushes. Bottom assembly
    # access. The snap beam's lower tip reaches Z59.025 below the rail.
    seat=bore(seat,block(-11.8,143,56,0,152,61))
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
