"""The captive cord. Cycle two elbows around one nested set of AC bends."""
from loadkit import *
from leads import Run,unit,wire
from math import degrees

# The KiCad field diagram uses J9301/J9302 on NEMA 5-15. Fitted elbows in
# this installation are mechanically indexed. No change in L / N / PE order.
INPUT='5266-CA'
OUTPUT='5269-CA'
JACKET=11.2
BEND=56.5
MATERIAL='12/3 SJEOOW · black/white/green'
GRADE='12/3 SJEOOW'
DATA='Leviton PK-A3159 + Southwire 550396 OD gauge'
RUNS='Mains cord'
DROP=2**-.5
DCX=-96.75
ACX=DCX-210.
OEMY=133.5
GFCIZ=31.8
# Operating. In the GFCI front view, +Y reads left and +Z reads up.
# With the sideways earth contact to the right, aim the elbow outboard.
FACE_Y=103.5
ACF=ACX-2.4
PLUG_P=V(ACF,FACE_Y,GFCIZ)
PLUG_E=-Y
PLUG_U=(-PLUG_E).cross(X)
PLUG_FRAME=(PLUG_P-32.9184*X,PLUG_U,-PLUG_E,X)
PLUG_W=PLUG_P-17.9*X+34.2*PLUG_E
# Stored. The elbow, backstop and bolts together index into a blind
# three-well cradle. No OEM port occupied. Both mouths are covered.
PARK_E=V(0,-DROP,DROP)
PARK_A=V(0,DROP,DROP)
PARK_W=V(-336.50,158.,GFCIZ)+34.2*PARK_E
PARK_P=PARK_W+17.9*PARK_A-34.2*PARK_E
PARK_FRAME=(PARK_P-32.9184*PARK_A,X,-PARK_E,PARK_A)
def polar(yaw,pitch):
    return V(sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch))

def aim(v):
    return App.Rotation(Z,4.03636).multVec(App.Rotation(X,-10.63393).multVec(v))

SOCKET_E=aim(V(cos(.91858234),0,sin(.91858234)))
SOCKET_P=V(-342.30753,65.30308,28.22903)
SOCKET_FRAME=(SOCKET_P,aim(Y).cross(SOCKET_E),-SOCKET_E,aim(Y))
SOCKET_W=SOCKET_P+14.4*aim(Y)+34.16*SOCKET_E
CLAMP_X=-345.
INNER_X=-228.0
OUTER_X=-158.5
OEM_MOVE=-196.*X


def plug_profile(output=False):
    """Supplier profiles in the measured STEP frame. +Z toward mating face."""
    face=52.6542 if output else 32.9184
    barrel=union(cyl(38.96,O,26.58*Z),cyl(35.32,(0,0,26.5),(face-26.5)*Z))
    projection=34.16 if output else 34.2
    # Cover the entire supplier clamp and screw section, including the
    # compression zone. The cord sweep starts at the external face.
    grip=prism([(-17.88,-7.56,0),(-17.88,-32.3,0),(-16.1,-projection,0),
                (16.1,-projection,0),(17.88,-32.3,0),(17.88,-7.56,0)],26.58*Z)
    # The two fastener wells bridge the spine behind the end. Count the
    # entire backrib and both metal heads. A recess is no clearance.
    back=union(block(-16.50,-28.4,-1.905,16.50,-22.20,0),
               cyl(37.1,(0,0,-.51),.51*Z))
    for x in (-13.48,13.48):
        back=bore(back,cyl(5.84,(x,-25.36,-2),2.2*Z))
    barrel=union(barrel,grip,back)
    if output:
        barrel=bore(barrel,
                    block(-7.43,-6.4,face-18,-5.27,.05,face+.1),
                    block(5.27,-7.25,face-18,7.43,.9,face+.1),
                    cyl(4.9,(0,8.7122,face+.1),-21.6*Z))
    return barrel

def prongs(frame):
    # Leviton Fig 5. PE follows the grip. Rotate husk and blades together.
    # Placeholder rectangular tab and cylindrical earth gauges use the
    # maximum protrusions measured in ORC8216-M01.
    tabs=[]
    for name,x in [('L',-6.35),('N',6.35)]:
        blade=block(x-.775,0,32.9184,x+.775,6.35,32.9184+17.0434)
        blade=bore(blade,cyl(3.15,(x-1.,3.175,32.9184+13),2*X))
        tabs.append((name,orient(blade,*frame)))
    tabs.append(('PE',orient(cyl(4.75,(0,-8.7122,32.9184),21.0058*Z),*frame)))
    return tabs

def elbow(label,model,frame,*,output=False):
    g=Model(label,'Cord ends')
    p,u,v,w=frame
    col=SKIRT if output else BLACK
    g.add(label,'NEMA 5-15'+('R' if output else 'P')+' · 90° cord',
          orient(plug_profile(output),*frame),col,'industrial nylon',PURCHASE,
          model,origin='Leviton '+model+' supplier drawing + STEP')
    for idx,x in enumerate([-13.48,13.48]):
        cap=cyl(5.82,(x,-25.36,0),-1.905*Z)
        cap=bore(cap,block(x-2.2,-25.8,-2.1,x+2.2,-24.92,-1.1))
        g.add(label+'_Clamp'+str(idx+1),'Grip screw',orient(cap,*frame),STEEL,
              'plated steel',PURCHASE,'Included with '+model)
    if not output:
        for name,tab in prongs(frame):
            g.add(label+'_'+name,'Factory '+name+' contact',tab,BRASS,'plated brass',
                  PURCHASE,'Included with '+model)
    return g

def inward():
    # Starting at 45 degrees keeps the strain grip off the lower RC cable.
    # A three-arc corner reaches the inner bight with a true +X tangent.
    t=polar(.2531853377,.4270827629)
    u=polar(.8648999059,.0050064023)
    return Run(PARK_W,PARK_E).leg(1.).turn(t,BEND+.09484447).turn(u,BEND+.11837854).turn(X,BEND+.03657276)

def outward():
    t=polar(1.84475377,.188692)
    u=polar(1.03167644,-.27174196)
    return Run(SOCKET_W,SOCKET_E).leg(1.55818).turn(t,BEND).turn(u,BEND).turn(X,BEND)

def stow(path,x,dz):
    # One bight lies flat above the second cable's entry. The shallower
    # cord then rises over the handle at the DC end on a tilted half-circle.
    n=V(0,sqrt((2*BEND)**2-dz*dz),dz)
    return path.leg(x-path.pos.x).turn(-X,BEND,n).leg(x-CLAMP_X)

def elbows():
    return Model('Cord ends').merge(elbow('J9301',INPUT,PARK_FRAME)).merge(
          elbow('J9302',OUTPUT,SOCKET_FRAME,output=True))

def inlet_home():
    return stow(inward(),INNER_X,0.)

def outlet_home():
    return stow(outward(),OUTER_X,12.50)

def service_inlet():
    # Outboard elbow points away from TEST/RESET and the remote. Keep
    # a straight length to the clamp and both appliance vent paths clear.
    arm=Run(PLUG_W,PLUG_E).leg(17.).turn(-X,60.)
    ref=inlet_home()
    d=ref.pos-arm.pos
    transverse=d-X*d.x
    a=radians(60.)
    r=60.
    reach=(transverse.Length-2*r*(1-cos(a)))/sin(a)
    slope=unit(transverse)*sin(a)-X*cos(a)
    arm=arm.turn(slope,r).leg(reach).turn(-X,r)
    arm=arm.leg(ref.length-arm.length-30.) # allowance for grip straight
    return arm.leg(30.).translated(OEM_MOVE)

BRANCH_MOVE=service_inlet().pos-inlet_home().pos

def service_outlet():
    # The socket travels with the branch. Its face is vertical. Keep both
    # mains jackets above the FG feed and the first hand span unobstructed.
    a=outlet_home()
    p=Run(a.pos+BRANCH_MOVE,X)
    radius=80.
    p=p.leg(60.).turn(Y,radius)
    fall=p.pos.z-23.
    alpha=radians(26.)
    slope=Y*cos(alpha)-Z*sin(alpha)
    straight=(fall-2*radius*(1-cos(alpha)))/sin(alpha)
    p=p.turn(slope,radius).leg(straight).turn(Y,radius)
    return p.leg(a.length-p.length)

def service_end():
    p=service_outlet().pos-14.4*X+34.16*Y
    return (p,-Z,Y,X)

def routes(packed=True):
    return [inlet_home(),outlet_home()] if packed else [service_inlet(),service_outlet().reverse()]

def deployed():
    m=Model('Deployed',RUNS)
    for n,p,col in zip(('Inlet','Outlet'),routes(False),(BLACK,SKIRT)):
        wire(m,n,'OEM L/N/PE' if n=='Inlet' else 'Load L/N/PE',p,
             JACKET,col,MATERIAL,DATA,GRADE,role='cord')
    m.merge(elbow('J9301',INPUT,PLUG_FRAME),v=OEM_MOVE)
    m.merge(elbow('J9302',OUTPUT,service_end(),output=True))
    return m

def stowed():
    m=Model('Stowed',RUNS)
    for n,p in zip(('Inlet','Outlet'),routes()):
        wire(m,n,'OEM L/N/PE' if n=='Inlet' else 'Load L/N/PE',p,
             JACKET,BLACK if n=='Inlet' else SKIRT,MATERIAL,DATA,GRADE,role='cord')
    return m.merge(elbows())

if __name__=='__main__':
    print('OEM shift',vec(OEM_MOVE),'breaker shift',vec(BRANCH_MOVE))
    deployed().check()
    m=stowed()
    m.check()
    for name,p in m.items.items():
        print(name,vec(bounds(p.shape)),(vec(p.native.pos),mm(p.native.length))
              if isinstance(p.native,Run) else '')
