"""D4NS front entry and D4DS-K1 retention, staged independently of contacts.

The switch model uses the manufacturer's external sections and mounting holes.
The keyway models the required empty swept volume, not the internal cam.
"""
from loadkit import *

# Local U across face, V from head to gland, W outward. The seated front
# slot centre is 7.5 from the top. Bodies mount on their rear surfaces W=0.
FRAMES={
    'S90007':(V(-58.5,67.5,17),-Z, Y,X),
    'S90008':(V(-42,67.5,35.35), X,Y,Z)}
NAMES={'S90007':SEAT,'S90008':LOCK}
SWITCH_SOURCE='Omron D4NS/D4NS-SK pp7, 10, 12, 13'
KEY_SOURCE='Omron D4NS/D4NS-SK pp8, 10, 12'
INSERTION=45.25
KEY_REAR=INSERTION+4.5
KEY_FACE=KEY_REAR-17.5
TIP=KEY_FACE-28.
GLAND=24.5
STEM=9.

def body():
    """One-conduit 1BF. Unused 21 and 22 remain internal."""
    from keyswitch import hatch,lugs
    m=Model('Switch')
    # 31.5 depth near cover. Lower pad positions are optional locating studs.
    shell=union(lever_plate(-15.5,32.,0.,31.,64.,30.,1.1),
                lever_plate(-15.,36.,29.4,30.,55.,2.1,.6))
    slots=[]
    for a in (-1,1):
        # Omron's mounting diagram offers 20 or 22 pitch, 2.5 offset.
        slots+=[slot(V(a*10,41,-1),V(a*11,38.5,-1),4.3,34*Z),
                cyl(9.4,(a*10,41,22),11*Z),cyl(4.0,(a*11,88,-1),6*Z)]
    shell=bore(shell,*slots,cyl(20.4,(0,86,14.2),11*Y))
    # The alternating red cap/opening detail is sectional. The opening
    # admits the full tongue width and no part of the mounting shoulder.
    head=lever_plate(-15.1,0,0,30.2,32,30.6,.8)
    head=bore(head,block(-10.1,5.3,2.5,10.1,9.7,31.5),
              block(-9.8,15.5,30.0,9.8,25.5,31.))
    shell,lid=hatch(shell)
    m.add('Shell','D4NS-1BF · 2 NC body',shell,BLACK,'Omron resin',PURCHASE,'D4NS-1BF',origin=SWITCH_SOURCE)
    m.add('Lid','D4NS-1BF · access lid',lid,BLACK,'Omron resin',PURCHASE,
          'Included with D4NS-1BF',origin=SWITCH_SOURCE)
    lugs(m)
    m.add('Head','Front keyway · blind upper entry',head,RED,'Omron resin',PURCHASE,'Included with body',origin=SWITCH_SOURCE)
    m.add('Code','Contact schedule · 11/12 used',lever_plate(-9.8,51,31.50,19.6,33,.10,.7),
          WHITE,'marking',PURCHASE,'Included with body',origin=SWITCH_SOURCE)
    for sign in (-1,1):
        x=10*sign
        p=V(x,41,22)
        add_washer(m,'Washer'+str(x),p,Z)
        # 22.8 to -2.2. Check seating depth on each actual counterbore.
        m.add('Bolt'+str(x),'M4 body attachment',
              screw(4.,p+.8*Z,-25.*Z,head=7.,h=4.,hexsize=3.),
              STEEL,SS,PURCHASE,'ISO 4762 M4 x 25',origin=SWITCH_SOURCE)
    # The commercial gland must have a nonmetallic body and <=9 threaded.
    body=union(cyl(20.4,(0,96-STEM,14.2),STEM*Y),
               regular(24,(0,96,14.2),5*Y),cyl(22,(0,101,14.2),(GLAND-5)*Y),
               regular(24,(0,96+GLAND-11,14.2),9*Y))
    body=body.common(cyl(26.5,(0,85,14.2),40*Y))
    body=bore(body,cyl(6.3,(0,85,14.2),40*Y))
    m.add('Gland','Pg13.5 · non-metallic gland',body,SKIRT,NYLON,PURCHASE,
          '53015030',origin='LAPP SKINTOP ST PG 13.5',
          note='SW24. C33.5 assembly gauge. D9 thread. Verify at installed torque')
    return m

def key():
    """D4DS-K1, longitudinal normal W, plate centre V=7.5."""
    m=Model('Key')
    base=lever_plate(-15.,6.5,KEY_FACE,30.,2.,17.5,1.,Y)
    tongue=block(-6.5,6.5,TIP,6.5,8.5,KEY_FACE)
    cuts=[block(-3.9,6.2,TIP+9.,3.9,8.8,TIP+21.3),block(-3.5,6.2,TIP-.1,3.5,8.8,TIP+7.6)]
    for s in (-1,1):
        cuts+=[slot(V(s*4.,6.25,INSERTION),V(s*11.,6.25,INSERTION),4.3,2.5*Y)]
    m.add('Key','D4DS-K1 · 28 mm key blade',bore(union(base,tongue),*cuts),TIN,SS,PURCHASE,'D4DS-K1',origin=KEY_SOURCE)
    for i,u in enumerate((-7.5,7.5)):
        p=V(u,6.5,INSERTION)
        add_washer(m,'KeyWasher'+str(i),p,-Y)
        m.add('KeyBolt'+str(i),'Tamper-resistant M4',
              screw(4,p-.8*Y,8*Y,head=7.6,h=2.2,hexsize=2.5),STEEL,SS,
              PURCHASE,'ISO 7380-1 M4 x 8 security drive',origin=KEY_SOURCE)
    return m

def actuators():
    """Rigid brackets span the operators. Neither switch carries joint force."""
    m=Model('Key brackets','Dock hardware')
    # Wing at 76.2, K1 outer lip extends to Z85.1. Both heads clear the wing.
    rib=block(-57.5,76,72,-26.5,92,83)
    for x in (-49.5,-34.5):
        p=V(x,87.5,85.38)
        rib=bore(rib,cyl(4,(x,75.9,80.6),6.4*Y),cyl(4,(x,87.5,76.4),7*Z))
        m.add('Bridge'+mm(-x).replace('.','_'),'Wing countersunk fastener',
              screw(4,p,-8*Z,flat=True,head=8.,hexsize=2.5),STEEL,SS,
              PURCHASE,'DIN 7991 M4 x 8',role='lift')
    m.add('LockBoss','Tapped lock-key block',rib,AL,SS,CUT,'LD-01',role='lift')
    # Offset to Y75, forward of the carrier, so the D4DS tail can travel. Split
    # datum at the two arms. The key and bolts remain on this plate.
    arm=union(block(-2.5,138,3,1,157,32),block(-12.,153.5,3,1,157,32),
              block(-12.75,76.,3,-7.75,157.,32),block(-21.75,76.,3,-7.75,81.5,32))
    for z in (9.5,24.5):
        arm=bore(arm,cyl(4,(-13.25,75.9,z),7.*Y))
    for z in (11,27):
        p=V(-2.5,145,z)
        eye=V(-12.75,145,z)
        # Insert both screws from outside. Stake the two keepers
        # into the far wall after checking for a full free stroke.
        arm=bore(arm,cs(3.3,6.75,p-.05*X,4*X),cyl(6.50,eye-.1*X,5.2*X))
        m.add('SeatEye'+str(z),'Hex access and captive keeper',ring(6.5,3.80,eye,7.15*X),
              STEEL,SS,TURN,'LD-02R',role='transfer')
        m.add('SeatBolt'+str(z),'Transfer bolt for S01 A',
              screw(3,p+.07*X,6*X,flat=True,head=6,hexsize=2),STEEL,
              SS,PURCHASE,'DIN 7991 M3 x 6',role='transfer')
    m.add('SeatTongue','Offset cheek · transfer as a unit',arm,AL,SS,CUT,'LD-02',role='transfer')
    return m

def parking():
    """Stays on the detached guard after transferring the keyed bracket."""
    m=Model('Park','Dock hardware')
    return_plate=union(block(1,138,3,5,153,57.5),block(1,132,57.5,11.65,158,59.5))
    for z in (11,27):
        return_plate=bore(return_plate,cyl(3,(.9,145,z),4.3*X))
    for y in (136,154):
        p=V(8.95,y,57.5)
        return_plate=bore(return_plate,cyl(2.9,p-.2*Z,2.5*Z))
        m.add('GuardBolt'+str(y),'M2.5 to transit guard',
              screw(2.5,p,6*Z,head=4.5,h=2.5,hexsize=2),STEEL,SS,
              PURCHASE,'ISO 4762 M2.5 x 6',role='park')
    m.add('ParkPlate','Seat stowage · guard only',return_plate,AL,SS,CUT,'LD-03',role='park')
    return m

def supports():
    m=Model('Bearing plates','Dock hardware')
    for ref,xyz in FRAMES.items():
        # Tap at the 20 pitch. Anti-rotation location on paired shouldered
        # pins, 3.9 diameter and 4.2 high inside 4 +0.15 recesses.
        t=2.0 if ref=='S90008' else 3.
        plate=block(-19.50 if ref=='S90008' else -15,34,-t,15,94,0)
        for s in (-1,1):
            plate=bore(plate,cyl(4,(10*s,41,-t-.1),(t+.2)*Z))
            plate=union(plate,cyl(3.9,(11*s,88,0),4.2*Z))
        m.add(ref+'_Plate','D4NS locating backer',orient(plate,*xyz),AL,SS,CUT,
              'LD-04' if ref=='S90007' else 'LD-05',origin=SWITCH_SOURCE)
    edge=block(-61.5,101.5,35.35,-58.20,161.50,48.)
    for i,y in enumerate((117.,152.),1):
        p=V(-62.30,y,44.)
        edge=bore(edge,cyl(2.5,p,4.35*X))
        m.add('BackerBolt'+str(i),'Lock shelf attachment',screw(2.5,p,4.*X,
              head=4.50,h=2.5,hexsize=2.),STEEL,SS,PURCHASE,'ISO 4762 M2.5 x 4')
    m.add('BackerTab','Weld to lock shelf',edge,STEEL,SS,CUT,'LD-05T')
    return m

def guards(packed=True):
    m=Model('Interlocks')
    for ref,xyz in FRAMES.items():
        m.merge(body(),basis=xyz,prefix=ref+'_',group=NAMES[ref])
        m.merge(key(),basis=xyz,prefix=ref+'_',group=NAMES[ref],
                role='transfer' if ref=='S90007' else 'lift')
    m.merge(actuators())
    m.merge(supports())
    if packed:
        m.merge(parking())
    return m

if __name__=='__main__':
    for packed in [True,False]:
        g=guards(packed)
        g.merge(station(packed))
        g.check()
