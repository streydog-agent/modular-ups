"""Selective station role plungers and the two nonconducting A-face blanks."""
from connectors import d2f
from datums import SWITCHES
from solid import *
import mounting


PRESS=179.05
NOSE=-1.02
SEATED=126.+NOSE
FREE=.58
RING=123.70
BUMPER=124.43
SHIM=.56
FLANGE=.26
TIP=3.5
RELIEF=124.69
GUIDE=3.64
SHOULDER=4.74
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
            lid.drill(ref+' cam','wall',(125.,PRESS,z),-X,GUIDE,post=True)
            # Back-counterbore in the formed wall. Stop flange cannot pass.
            lid.tools.append(cyl(SHOULDER,(123.70,PRESS,z),(RELIEF-123.70)*X))
    buttons(m)
    for i,y in enumerate((177.75,184.25)):
        tools.extend(mounting.bolt(m,'Role'+str(i),V(118.5,y,80.90),
                                   -Z,22.,3.60,bridge=1.40,grip=17.80))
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
    support=bore(body,*tools)
    for y in (177.75,184.25):
        for z in (68.90,80.90):
            support=union(support,ring(4.3,2.20,V(118.5,y,z),.15*Z))
        support=union(support,ring(4.3,2.20,V(118.5,y,74.95),.15*Z))
    m.add('RoleStand','B • channel for two role proofs',support,SHELL,
          GF,CUT,'ST-Role-stand')
    # The retired A locations must never carry copper or a through plunger.
    for i,z in enumerate((66.,78.)):
        if lid is not None:
            lid.drill('Target dielectric','wall',(1.,172.,z),X,4.55)
        # LD-06 reaches +0.34 beyond the two flush inverter lands.
        # Stop 0.46 short of that bezel. Keep the full bore and flange.
        tip=union(cyl(4.50,(.80,172.,z),1.55*X),
                  cyl(6.2,(2.2,172.,z),1.0*X))
        m.add('APlug'+str(i+1),'A • insulating witness '+str(i+1),tip,
              WHITE,'unfilled PEEK',TURN,'ST-Blank',
              note='Bond back flange to wall. End at X0.80. No conductor.')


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
