"""Adapter attachment, independent control access and fuse service."""
from loadkit import *
from carrier import carrier
from interlocks import guards
from schurter import socket as fecsocket,hole as fechole

FEC=V(-79.50,64.5,74)
STOP=V(-78.35,100.75,39.)
CANOPY='Control deck'
SUPPORT='Dock hardware'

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
    block1=lever_plate(-5,-16,-36.5,10,32,18.5,1.)
    for d in (-1,1):
        block1=bore(block1,cyl(2.6,(0,17*d,-28.5),-9*d*Y),cyl(5.2,(0,d*11,-37),6*Z))
        m.add('S9150_T'+str(11 if d>0 else 12),'Operator clamp screw',
              cyl(5,(0,d*11,-31),-3.*Z),BRASS,'alloy',PURCHASE,'Included with ZBE102')
    m.add('S9150','ZBE102 · one NC block',block1,BLACK,'contact block',PURCHASE,
          'ZBE102',origin='ZBE102 p5')
    return Model('Operator').merge(m,basis=(STOP,X,Z,-Y))

def fuse(draw=0.):
    return Model('Fuse').merge(fecsocket('2101',panel_t=1.5,draw=draw,
                          fuse='0314020.MXP'),v=FEC,note='F2101 gauge sample. Selection on HOLD')

def deck():
    m=Model('Dock fittings',CANOPY)
    ringpanel=lever_plate(-93.2,100.75,13.,30.45,1.5,52.,3.,Y)
    ringpanel=bore(ringpanel,cyl(22.5,STOP-Y,3.*Y))
    m.add('OperatorPanel','Recessed 22.5 punched deck',ringpanel,AL,CASE,LASER,'LD-11')
    front=lever_plate(-96.,64.5,60.,33.,1.5,25.8,2.,Y)
    front=bore(front,shift(fechole(1.5),FEC))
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
