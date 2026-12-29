"""Selective station role plungers and the two nonconducting A-face blanks."""
from connectors import d2f
from datums import SWITCHES
from solid import *


PRESS=179.05
NOSE=-2.13
PILOT=(188.5,72.)
MOUNTS=((172.2,64.2),(172.2,79.6),(190.,62.2),(190.,80.8))


def watchers(m,lid=None):
    """B-side subassembly is measured here in station coordinates."""
    body=block(114.5,169.6,59.45,123.8,192.25,83.)
    tools=[]
    for i,(ref,z) in enumerate((('S9671',66.),('S9673',78.))):
        d2f(m,ref)
        tools.append(block(114.,174.45,z-3.02,124.,187.55,z+3.02))
        if lid is not None:
            lid.drill(ref+' cam','wall',(125.,PRESS,z),-X,3.75)
    for i,y in enumerate((177.75,184.25)):
        tools.append(cyl(1.96,(118.5,y,59.3),24.4*Z))
        m.add('RolePin'+str(i+1),'Position • double shear post',
              union(cyl(1.92,(118.5,y,59.45),23.55*Z),
                    cyl(2.8,(118.5,y,83.),.55*Z)),STEEL,SS,TURN,'ST-Role-post')
    y,z=PILOT
    tools.append(cyl(3.25,(124.,y,z),-3.4*X))
    if lid is not None:
        lid.drill('Cap key','wall',(125.,y,z),-X,3.45)
    for i,(y,z) in enumerate(MOUNTS):
        p=V(125.,y,z)
        tools.append(cs(2.,2.54,p-1.19*X,-5.40*X))
        if lid is not None:
            lid.drill('Role mount','wall',p,-X,2.2,4.58)
        m.add('RoleMount'+str(i+1),'Position • cheek M2',
              screw(2.,p-.04*X,-6.*X,flat=True,head=4.,hexsize=1.25),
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
        # Nylon-tipped M3 plunger. Tip at local X−2.13. OT is calibrated after
        # installation. Never use a common hard setting for the two plungers.
        a=union(cyl(2.68,p+NOSE*X,1.6*X),cyl(1.72,p-.55*X,1.24*X))
        m.add(k+'Tip',k+' • replaceable insulated tip',a,WHITE,'unfilled PEEK',
              TURN,'ST-Cam-tip')
        shank=bore(cyl(3.,p-.53*X,12.*X),
                   cyl(1.74,p-.55*X,1.28*X),regular(1.5,p+9.35*X,2.2*X))
        m.add(k+'Stud',k+' • M3 x 0.5',shank,STEEL,SS,TURN,'ST-Cam-stud')
        nut=bore(regular(5.5,p+7.65*X,2.4*X),cyl(3.,p+7.6*X,2.5*X))
        m.add(k+'Lock',k+' • M3 locknut',nut,STEEL,SS,PURCHASE,'DIN 934 M3')
    m.add('CamCarrier','End • role coding shroud',bore(main,*tools),
          SKIRT,GF,CUT,'ST-Cap-code')
