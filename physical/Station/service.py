"""Two independent panel-fuse bays and their common captive access cover."""
from math import sin,cos,radians
from datums import FUSE_X,MATE_Z
from thermal import thermal_sensor,band
from sheet import Plate,Metal
from solid import *
from structure import AL6
from jackets import WIRE
import schurter


HINGE=V(0.,1.70,58.60)
FASTENER=V(39.,3.20,80.25)
OPEN_ANGLE=162.50
FREE=3.85
PANEL=2.
KEEPER=[(-5.,-16.),(5.,-16.),(8.15,-11.5),(8.15,-4.),(6.,1.52),
         (1.05,4.425),(-1.05,4.425),(-6.,1.52),(-8.15,-4.),(-8.15,-11.5)]


def actuator(m,pivot,angle,withdraw=None):
    """Roll a complete subassembly around X. Keep the captured fastener with it."""
    for p in m.items.values():
        if withdraw and p.role=='captive':
            p.shape=shift(p.shape,-withdraw*Y)
        p.shape.rotate(pivot,X,angle)


def hinge_left():
    return (4.10,66.50)


def cover(angle=0.,withdraw=0.):
    m=Model('Door','Cold service • cover')
    # Front plane 3.20. One flat leaf. Machined knuckles are flush riveted.
    panel=Plate(Metal(thickness=1.20),V(0.,3.2,0.),-X,Z,Y,
                roundrect(-75.6,59.,0.,72.2,25.45,1.2,1.15))
    panel.window(block(-13.50,58.9,-.1,-3.,60.50,1.4),
                 block(-76.,58.9,-.1,-66.20,60.50,1.4))
    panel.drill('Captive M3',-FASTENER.x,FASTENER.z,3.25)
    for i,x in enumerate(hinge_left()):
        center=x+4.25
        # The barrel is relieved on the end faces for the fixed support forks.
        part=union(cyl(2.6,V(x+2.20,1.70,58.60),4.10*X),
                   block(x+2.20,2.62,58.6,x+6.3,3.2,65.45))
        part=bore(part,cyl(1.34,(x+2.1,1.7,58.6),4.3*X),
                  cyl(1.6,(center,2.55,63.5),1.80*Y))
        m.add('Knuckle'+str(i),'Service • rotating ear',part,AL,SS,CUT,
              'ST-Ear',role='door')
        panel.drill('M1.6 ear rivet',-center,63.5,1.64)
        shaft=union(cyl(1.60,(center,2.50,63.5),1.95*Y),
                    cyl(2.85,(center,2.12,63.5),.50*Y),
                    cyl(2.85,(center,4.40,63.5),.35*Y))
        m.add('Rivet'+str(i),'Door • hinge pin stake',shaft,TIN,SS,TURN,
              'ST-Ear-pin',role='door')
    item=panel.finish(m,'Panel','Cold service • embossed label field',LID)
    item.role='door'
    for i,x in enumerate(FUSE_X):
        m.add('Liner'+str(i),'Guard • insulating pad',
              cyl(19.,(x,4.4,MATE_Z),.30*Y),WHITE,'PC V-0',LASER,
              'ST-FEC-liner',role='door')
        m.add('Seal'+str(i),'Guard • compressed ring',
              ring(23.40,20.30,V(x,4.4,MATE_Z),1.10*Y),SKIRT,
              'silicone foam','die cut','ST-FEC-seal',role='door',
              note='1.6 free. Contact and sealing verification open.')
    # Flow into unthreaded neck while backing out. The spring washer traps
    # the screw at the underside of the leaf after 3.85 mm release.
    p=FASTENER
    screw=union(cyl(5.5,p,-1.45*Y),cyl(2.25,p,5.72*Y),
                cyl(3.,p+5.70*Y,4.15*Y))
    screw=bore(screw,block(p.x-3.,1.65,p.z-.475,p.x+3.,2.65,p.z+.475))
    m.add('Screw','Retained • slotted M3 x 0.5',screw,TIN,SS,TURN,
          'ST-Captive-M3',role='captive')
    ret=ring(5.25,2.46,p+1.20*Y,.45*Y)
    ret=bore(ret,block(p.x-.93,4.25,p.z,p.x+.93,5.,p.z+3.))
    m.add('Retainer','Retained • spring washer',ret,STEEL,'301 spring',LASER,
          'ST-Captive-washer',role='door')
    boss=ring(5.85,3.32,V(39.,4.40,80.25),5.10*Y)
    boss=bore(boss,cyl(5.45,(39.,4.35,80.25),.65*Y))
    m.add('Collar','Cover • capture collar',boss,SHELL,GF,TURN,'ST-FEC-collar',
          role='door',note='Stake at leaf stop. Capture spring washer.')
    if angle>0 or withdraw>0:
        actuator(m,HINGE,angle,withdraw)
    return m


def face():
    m=Model('FEC','Cold service • fixed face')
    plate=Plate(Metal(thickness=PANEL),V(0.,9.50,0.),-X,Z,Y,
                block(-79.60,57.2,0.,-2.20,85.,PANEL))
    plate.window(prism([(-2.,83.,-.1),(-4.3,85.30,-.1),(-2.,85.30,-.1)],2.2*Z))
    for i,x in enumerate(hinge_left()):
        # Double shear fork with 1.25 pin peened into the fixed cheeks.
        pin=cyl(1.25,(x,1.7,58.6),8.50*X)
        m.add('HingePin'+str(i),'Cover • captive hinge axle',pin,TIN,SS,TURN,'ST-Axle')
        for j,xx in enumerate((x,x+6.45)):
            # Locate the ears outside the leaf's moving edges.
            ear=union(cyl(2.65,(xx,1.7,58.6),2.05*X),
                      block(xx,1.70,57.275,xx+2.05,9.5,59.925))
            ear=bore(ear,cyl(1.27,(xx-.1,1.7,58.6),2.25*X))
            m.add('Hinge'+str(i)+str(j),'Cover • staked fork lug',ear,AL,AL6,CUT,
                  'ST-Lug',note='Fixture weld to machined face before finishing.')
    # Positive steel barrel and a hard stop on the trapped cover screw.
    boss=ring(5.15,3.0,V(39.,9.50,80.25),4.50*Y)
    m.add('Receiver','Captive nut • M3 x 0.5',boss,BRASS,'knurled brass',TURN,
          'ST-Service-insert')
    plate.drill('M3 insert',-39.,80.25,5.18)
    for i,x in enumerate(FUSE_X):
        plate.window(orient(schurter.hole(PANEL),V(-x,MATE_Z,0.),-X,Z,Y))
        surround=ring(23.90,19.85,V(x,5.50,MATE_Z),4.*Y)
        for sign in (-1,1):
            # Front access with the annular dielectric ferrule still off.
            pt=V(x,9.5,MATE_Z+11.25*sign)
            plate.drill('Insulating standoff',-x,pt.z,1.84,3.484)
            m.add('PodBolt'+str(i)+str(sign+1),'Bell support • M1.6',
                  screw(1.6,pt+.04*Y,5.*Y,flat=True,head=3.0,hexsize=.9),
                  TIN,SS,PURCHASE,'M1.6 x 5 d3.0')
        m.add('Bezel'+str(i),'Bay '+str(i+1)+' • insulating ferrule',surround,
              SKIRT,GF,TURN,'ST-FEC-rim',note='Retain insulating rim with panel bond.')
    for i,x in enumerate((5.4,76.20)):
        post=block(x-3.2,11.50,57.2,x+3.2,18.6,85.1)
        if i==0:
            post=bore(post,prism([(2.10,11.40,83.15),(4.25,11.40,85.30),
                                  (2.10,11.40,85.30)],7.4*Y))
        for j,z in enumerate((65.5,80.)):
            p=V(x,9.5,z)
            plate.drill('Bridge M2.5',-x,z,2.75,5.504)
            post=bore(post,cyl(2.5,p+1.96*Y,5.40*Y))
            m.add('FaceBolt'+str(i)+str(j),'Panel • M2.5 flush',
                  screw(2.5,p+.05*Y,6.*Y,flat=True,head=5.,hexsize=1.50),
                  STEEL,SS,PURCHASE,'DIN 7991 M2.5 x 6')
        m.add('Post'+str(i),'Fuse • stanchion',post,AL,AL6,CUT,'ST-FEC-brace')
    plate.finish(m,'Plate','Dual slot service face',SHELL)
    return m


def bay(m,ref,x):
    center=V(x,0.,MATE_Z)
    k='TS9410' if ref=='501' else 'TS9411'
    p,u,v,w=thermal_sensor(m,k,None)
    # Conformal dielectric transfers to the barrel. The strap loads only the
    # case tab. Keep clear of the carrier, thread and terminal ends.
    bed=block(-4.,-4.6,-3.6,14.,4.6,0.)
    bed=bore(bed,cyl(14.6,(-4.1,0.,-8.3),18.2*X))
    m.add(k+'Saddle','Socket • radiused interface',orient(bed,p,u,v,w),
          ACCENT,'silicone thermal dielectric','mould','ST-TS-radius')
    # The return also bears on the socket. The underside of the barrel is
    # curved. Fit the concave surface before the lower keeper lap is closed.
    rest=bore(block(-2.3,-2.4,-15.925,2.3,2.4,-14.9),
              cyl(14.6,(-2.40,0.,-8.3),4.80*X))
    m.add(k+'Heel','FEC • arc support',orient(rest,p,u,v,w),ACCENT,
          'dielectric silicone','mould','ST-FEC-seat',
          note='Grade to measured insulated barrel. Loaded thickness .325 at centre.')
    strap=union(band(KEEPER),block(-1.85,-16.225,-1.10,1.85,-16.075,1.10))
    m.add(k+'Band','FEC • keeper',orient(strap,p,v,w,u),TIN,'301 stainless quarter hard',
          FORM,'ST-Band-FEC',note='2.20 x .15 closed loop, insulated bearing foot.')
    # Separate insulated glands around each pair of terminals. Full-arc
    # rear path and heat rise with the actual conductor and sleeve remain open.
    guard=orient(roundrect(-10.5,-10.65,0.,21.,21.3,19.6,3.),
                 V(x,44.1,MATE_Z),-X,Z,Y)
    ports=[cyl(14.85,(x,43.95,MATE_Z),1.80*Y),
           block(x-7.3,45.6,62.85,x+7.3,62.3,80.9),
           block(x-4.1,44.,76.,x+4.1,45.85,79.8)]
    # Lower jacket clears the underside lap. Both metal tag axes stay fixed.
    for i,z in enumerate((65.55,77.5)):
        ports.append(cyl(3.90,(x,62.1,z),2.1*Y))
        m.add(ref+'Sleeve'+str(i),'Tag • split silicone gland',
              ring(3.90,WIRE[14],V(x,62.2,z),1.50*Y),ACCENT,'silicone V-0',
              'mould','ST-FEC-grommet')
    # Running relief for the two case-switch wires leaving along Y.
    for z in (MATE_Z-1.57,MATE_Z+1.57):
        ports.append(cyl(3.25,(x+(-11.30 if ref=='501' else 11.30),43.85,z),20.2*Y))
    # Two overmoulded standoffs transfer wire loads to the plate. Fit the
    # bell after tightening the SW19 nut with a horizontal upper flat.
    for i,sign in enumerate((-1,1)):
        z=MATE_Z+sign*11.25
        ferrule=block(x-2.75,11.5,z-1.18,x+2.75,17.5,z+1.18)
        ferrule=union(ferrule,block(x-1.65,17.4,z-.65,x+1.65,20.30,z+.65))
        ferrule=bore(ferrule,cyl(1.6,(x,11.40,z),3.9*Y))
        m.add(ref+'Post'+str(i),'Bay • insert moulded tie',ferrule,STEEL,
              SS,CUT,'ST-Pod-insert')
        arm=block(x-2.75,17.50,z-1.20,x+2.75,48.8,z+1.20)
        guard=union(guard,bore(arm,ferrule))
    # Hoods enclose the tails until exiting through the rear glands.
    m.add(ref+'Pod','F'+ref+' • insulating end bell',bore(guard,*ports),SKIRT,
          GF,'mould','ST-FEC-pod',note='Two positively anchored tie bars. Nut clock and strain relief pending.')


def service(*,angle=0.,withdraw=0.,pull='',draw=0.,turn=0.):
    m=Model('Service','Service')
    m.merge(face(),prefix='FEC_')
    m.merge(cover(angle,withdraw),prefix='Door_')
    for ref,x in zip(('501','1101'),FUSE_X):
        m.merge(schurter.socket(ref,PANEL,draw if pull==ref else 0.,turn if pull==ref else 0.),
                v=V(x,9.50,MATE_Z))
        bay(m,ref,x)
    return m


def support(m,front,lid=None):
    post=m.items['FEC_Post1']
    # Integrated step to front face. Leave the bead, both fuse tails and
    # the high side return wires exposed to the removable top only.
    post.shape=union(post.shape,block(73.,2.2,40.,79.40,18.6,57.20))
    for i,z in enumerate((43.5,52.5)):
        front.punch('Face M2',76.2,z,2.25,4.484)
        post.shape=bore(post.shape,cyl(2.,(76.2,2.19,z),5.10*Y))
        m.add('FaceStair'+str(i),'Front • stanchion M2',
              screw(2.,V(76.2,.74,z),6.*Y,flat=True,head=4.,hexsize=1.30),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
    if lid is not None:
        for i,z in enumerate((60.5,73.)):
            p=V(1.,15.,z)
            lid.drill('Panel side','wall',p,X,3.0,4.484)
            post=m.items['FEC_Post0']
            post.shape=bore(post.shape,cs(2.,2.54,p+1.19*X,5.80*X))
            m.add('PanelMount'+str(i),'Left • stanchion M2',
                  screw(2.,p+.04*X,6.*X,flat=True,head=4.,hexsize=1.30),
                  STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
        lid.drill('Panel roof','web',(76.2,15.,86.3),-Z,3.0,4.484)
        post=m.items['FEC_Post1']
        post.shape=bore(post.shape,cs(2.,2.54,(76.2,15.,85.11),-4.95*Z))
        m.add('PanelRoof','Top • stanchion M2',
              screw(2.,V(76.2,15.,86.26),-5.*Z,flat=True,head=4.,hexsize=1.30),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 5')
