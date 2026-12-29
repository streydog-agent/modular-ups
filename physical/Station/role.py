"""Selective station role plungers and the two nonconducting A-face blanks."""
from connectors import d2f
from datums import SWITCHES
from solid import *


PRESS=179.05
NOSE=-1.02
SEATED=126.+NOSE
FREE=.58
RING=123.54
BUMPER=124.27
SHIM=.40
FLANGE=.27
TIP=3.5
RELIEF=124.63
PILOT=(188.5,72.)
MOUNTS=((172.2,64.2),(172.2,79.6),(190.,62.2),(190.,80.8))


def buttons(m,travel=0.,selections=(SHIM,SHIM)):
    """Two separately graded keepers. One retained disc per travel setting.

    Trim the disc to the measured OP against the common master cam. The
    calibrated stops stay with their own installed switch, not with the key.
    """
    for i,(ref,z) in enumerate((('S9671',66.),('S9673',78.))):
        p=V(RING+travel,PRESS,z)
        pocket=BUMPER-RING
        body=union(cyl(4.55,p,FLANGE*X),cyl(TIP,p,(SEATED-RING)*X))
        body=bore(body,cyl(2.92,p-.01*X,(pocket+.01)*X))
        m.add(ref+'Stop',ref+' • calibrated travel limiter',body,WHITE,
              'unfilled PEEK',TURN,'ST-Role-stop')
        t=selections[i]
        m.add(ref+'Grade',ref+' • matched depth disc',
              cyl(2.92,p+pocket*X,-t*X),AMBER,'unfilled PEEK',TURN,'C3-CAM-ADJ',
              note='One retained disc, select or lap to measured operation. Never stack.')


def watchers(m,lid=None):
    """B-side subassembly is measured here in station coordinates."""
    body=block(114.5,169.6,59.45,123.8,192.25,83.)
    tools=[]
    for i,(ref,z) in enumerate((('S9671',66.),('S9673',78.))):
        d2f(m,ref)
        tools.append(block(114.,174.45,z-3.02,124.,187.55,z+3.02))
        if lid is not None:
            lid.drill(ref+' cam','wall',(125.,PRESS,z),-X,3.75)
            # Back-counterbore in the formed wall. Stop flange cannot pass.
            lid.tools.append(cyl(5.,(123.70,PRESS,z),(RELIEF-123.70)*X))
    buttons(m)
    for i,y in enumerate((177.75,184.25)):
        tools.extend((cyl(2.,(118.5,y,62.),21.15*Z),
                      cyl(1.6,(118.5,y,59.3),3.0*Z)))
        pin=union(cyl(1.6,(118.5,y,59.65),2.35*Z),
                  cyl(1.92,(118.5,y,62.),21.*Z),
                  cyl(2.95,(118.5,y,83.),1.*Z))
        pin=bore(pin,regular(.9,V(118.5,y,84.01),-.67*Z))
        m.add('RolePin'+str(i+1),'Position • M1.6 shoulder keeper',
              pin,STEEL,SS,TURN,'ST-Role-post')
    y,z=PILOT
    tools.append(cyl(3.25,(124.,y,z),-3.4*X))
    if lid is not None:
        lid.drill('Cap key','wall',(125.,y,z),-X,3.45)
    for i,(y,z) in enumerate(MOUNTS):
        p=V(125.,y,z)
        tools.append(cs(2.,2.54,p-1.19*X,-5.40*X))
        if lid is not None:
            lid.drill('Role mount','wall',p,-X,3.0,4.484)
        m.add('RoleMount'+str(i+1),'Position • cheek M2',
              screw(2.,p-.04*X,-6.*X,flat=True,head=4.,hexsize=1.30),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
    m.add('RoleStand','B • channel for two role proofs',bore(body,*tools),SHELL,
          GF,CUT,'ST-Role-stand')
    # The retired A locations must never carry copper or a through plunger.
    for i,z in enumerate((66.,78.)):
        if lid is not None:
            lid.drill('Target dielectric','wall',(1.,172.,z),X,4.55)
        tip=union(cyl(4.50,(0.,172.,z),2.35*X),
                  cyl(6.2,(2.2,172.,z),1.0*X))
        m.add('APlug'+str(i+1),'A • insulating witness '+str(i+1),tip,
              WHITE,'unfilled PEEK',TURN,'ST-Blank',
              note='Bond back flange to wall. Flush at X0. No conductor.')


def cams(m):
    """Cap-local coordinates, X = 0 at B. Individually locked fine adjustment."""
    tools=[]
    main=union(block(.27,168.5,59.5,7.65,192.5,83.),
               block(-.6,175.5,62.8,1.,182.65,81.2),
               cyl(3.,(-4.7,*PILOT),5.1*X))
    for i,z in enumerate((66.,78.)):
        k='Cam'+str(i+1)
        p=V(0.,PRESS,z)
        tools.extend([cyl(3.16,p-.70*X,8.65*X),
                      cyl(4.60,p+1.90*X,5.85*X)])
        m.add(k+'Seat',k+' • knurled thread sleeve',
              ring(4.57,3.,p+1.90*X,5.75*X),BRASS,'brass',TURN,'ST-Cam-bush')
        # PEEK-tipped M3 plunger. Tip at local X−1.02. OT is calibrated after
        # installation. Never use a common hard setting for the two plungers.
        base=p+(NOSE+1.60)*X
        a=union(cyl(2.68,p+NOSE*X,1.6*X),cyl(1.72,base-.02*X,1.24*X))
        m.add(k+'Tip',k+' • replaceable insulated tip',a,WHITE,'unfilled PEEK',
              TURN,'ST-Cam-tip')
        shank=bore(cyl(3.,base,12.*X),
                   cyl(1.74,base-.02*X,1.28*X),regular(1.5,base+9.88*X,2.2*X))
        m.add(k+'Stud',k+' • M3 x 0.5',shank,STEEL,SS,TURN,'ST-Cam-stud')
        nut=bore(regular(5.5,p+7.65*X,2.4*X),cyl(3.,p+7.6*X,2.5*X))
        m.add(k+'Lock',k+' • M3 locknut',nut,STEEL,SS,PURCHASE,'DIN 934 M3')
    m.add('CamCarrier','End • role coding shroud',bore(main,*tools),
          SKIRT,GF,CUT,'ST-Cap-code')
