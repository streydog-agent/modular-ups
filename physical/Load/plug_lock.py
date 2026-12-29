"""Transfer lock for 5266-CA. Same screws and return pins in both positions."""
from cord import *
from metals import *

LOCKSET='Captive plug'
BACK=32.9184
TIE_Y=21.
TIE_X=13.8
PLATE_T=2.50
PLATE_TOP=-.95
PLATE_BOTTOM=PLATE_TOP-PLATE_T
POST=26.65
SHOULDER=26.28
SLEEVE_END=20.60
WITHDRAW=SHOULDER-SLEEVE_END
KEY_Y=21.65
KEY_X=6.
BUTTONS=[('Test',-KEY_X,RED),('Reset',KEY_X,SKIRT)]
LOCKS=[('T',-TIE_X),('B',TIE_X)]
SPINDLE=2.40
MAX_TRAVEL=2.20
KEY_TIP=31.15
PRESS='PEI V-0'
BUSH='Glass-filled PEEK'
FACER='FR-4 G10'
M25=Metal(FACER,PLATE_T,0.,.5,0.)
HOLDING='Leviton 5266-CA ORC8216 + PK-A3159. Sample inspection required'

def rear(m,loose=0.):
    # The pressure gasket touches the rear circular rib. Both clamp
    # screws and the cord exit remain completely clear during service.
    pad=lever_plate(-11.,-7.,PLATE_TOP,22.,17.,-.51-PLATE_TOP,2.5)
    m.add('GripPad','Retaining pad · fitted thickness .44',pad,BLACK,
          'VMQ FR 50A + PSA',CUT,'LD-40',
          note='Temporary shear retention, no cord load. Qualify adhesive and approval.')
    # Counterbored control edges admit fingertip travel. The shank guide
    # bears on the flat front, independent of residual pocket thickness.
    profile=lever_plate(-18.1,-8.,0.,36.2,33.25,PLATE_T,2.8)
    for tag,x,color in BUTTONS:
        c=V(x,KEY_Y,-.01)
        profile=bore(profile,cyl(8.7,c,1.46*Z))
    cap=Plate(M25,PLATE_BOTTOM*Z,X,Y,Z,profile)
    for name,x in LOCKS:
        cap.drill('Transfer lock',x,TIE_Y,3.4,6.8)
    for tag,x,color in BUTTONS:
        cap.drill('Return pin',x,KEY_Y,5.8)
    a=cap.finish(m,'Transfer','Insulating rear lock',SKIRT)
    a.process=CUT
    a.part='LD-41'
    a.note='After contour mill Ø8.7 × 1.45 deep on two button axes from rear'
    for name,x in LOCKS:
        p=V(x,TIE_Y,PLATE_BOTTOM+.08)
        bolt=screw(3.,p,35*Z,flat=True,head=6.,hexsize=2.)
        relief=V(x,TIE_Y,-1.35)
        bolt=bore(bolt,ring(3.50,2.15,relief,(SHOULDER-relief.z)*Z))
        m.add('KeeperBolt'+name,'Transfer screw · M3 × 35',
              shift(bolt,-loose*WITHDRAW*Z),STEEL,'17-4 PH H1150',TURN,'LD-41B',
              note='AF2. Turn relieved stem before thread. Radius root 0.10 maximum.')
        a=V(x,TIE_Y,PLATE_TOP)
        boss=ring(7.0,3.4,a,(POST-PLATE_TOP)*Z)
        boss=bore(boss,cyl(5.3,a-.02*Z,(SLEEVE_END-PLATE_TOP+.02)*Z))
        m.add('KeeperPost'+name,'Hard stop column',boss,SKIRT,BUSH,CUT,'LD-42')
        sleeve=ring(5.3,2.35,a,(SLEEVE_END-PLATE_TOP)*Z)
        halves=combine(*[bore(sleeve,block(x-3.,a.y,PLATE_TOP-.01,x+3.,
              a.y+sign*3.,SLEEVE_END+.01)) for sign in (-1.,1.)])
        m.add('KeeperClip'+name,'Split captive bearing',halves,BLACK,BUSH,CUT,'LD-42C',
              note='Matched halves. Slide post over sleeve, bond to rear lock.')

def actuators(m,key=None,travel=0.):
    assert key in (None,'Test','Reset') and 0.<=travel<=MAX_TRAVEL
    for name,x,col in BUTTONS:
        s=travel if name==key else 0.
        p=V(x,KEY_Y,0.)
        # Spring cassette. A pressed front guide captures the shoulder on
        # the shaft. A separate rear plunger pad is permanently headed on.
        sleeve=union(ring(5.7,4.4,p+(PLATE_TOP-.15)*Z,.16*Z),
                     ring(6.45,4.4,p+PLATE_TOP*Z,.24*Z),
                     ring(5.15,4.4,p-.72*Z,4.02*Z),
                     ring(5.15,2.65,p+3.30*Z,4.20*Z))
        m.add('Guide'+name,'Captive return guide',sleeve,BLACK,BUSH,CUT,'LD-43')
        q=p+(-4.30+s)*Z
        plunger=union(cyl(5.4,q,1.*Z),cyl(SPINDLE,q+.95*Z,(KEY_TIP+3.35)*Z),
                      cyl(3.75,p+(7.50+s)*Z,.86*Z))
        m.add('Key'+name,'GFCI '+name+' · insulating push pin',plunger,col,PRESS,CUT,
              'LD-44'+name[0],role='probe')
        spring=ring(4.15,3.45,q+Z,(6.60-s)*Z)
        m.add('Spring'+name,'Return spring loaded envelope',spring,STEEL,'302 spring',
              PURCHASE,'Ø4.15 × .35 × 7.5 compression spring',
              note='Envelope only. Qualify minimum return and no coil bind at 4.4 loaded')

def keeper(packed=True,key=None,travel=0.,loose=0.):
    m=Model('Transfer',LOCKSET)
    assert 0.<=loose<=1.
    rear(m,loose)
    actuators(m,key,travel)
    return Model('Transfer').merge(m,basis=PARK_FRAME if packed else PLUG_FRAME)

def insert(m,frame,pred):
    # Common M3 press inserts in both seats. Keep the blind floor intact.
    for tag,x in LOCKS:
        place=V(x,TIE_Y,POST)
        shell=ring(5.1,3.0,place,5.4*Z)
        m.add(pred+'Insert'+tag,'Retained M3 insert',orient(shell,*frame),BRASS,
              'brass',PURCHASE,'M3 OD5.1 × 5.4 locking insert',
              note='No locking compound near the mating face. Confirm minimum thread depth')

def parkwell():
    # Local +Z into the blind pockets. Minimum mould wall applies
    # around and behind each individual PE and line blade.
    m=Model('Blind cradle','Branch parking')
    h=37.
    plate=union(cyl(39.8,BACK*Z,(h-BACK)*Z),ring(39.8,36.6,(BACK-2.9)*Z,2.9*Z),
                lever_plate(-17.5,4.,BACK,35.,20.7,h-BACK,2.),
                lever_plate(-27.8,-7.,BACK,14.,23.,h-BACK,1.))
    for tag,x in LOCKS:
        c=V(x,TIE_Y,POST)
        plate=union(plate,cyl(7.2,c,(BACK+.3-POST)*Z))
        plate=bore(plate,cyl(5.1,c-.05*Z,5.5*Z))
    for tag,x,col in BUTTONS:
        plate=bore(plate,cyl(5.0,(x,KEY_Y,BACK-.1),1.6*Z))
    # Prongs are never used for structural retention.
    pe=V(0,-8.7122,BACK)
    plate=union(plate,cyl(8.45,pe+Z,22.25*Z))
    plate=bore(plate,cyl(5.75,pe-.1*Z,21.87*Z))
    for x in (-6.35,6.35):
        tip=lever_plate(x-2.7,-2.15,h-.2,5.4,10.65,15.65,1.)
        plate=union(plate,tip)
        plate=bore(plate,block(x-1.20,-.45,BACK-.1,x+1.20,6.80,BACK+17.95))
    # Welding land against X1 and two external attachment bolts.
    heel=block(-28.35,-6.5,37.,-19.85,15.5,43.2)
    for i,y in enumerate((-2.,11.),1):
        a=V(-24.1,y,BACK)
        heel=bore(heel,cyl(3.,a+4.*Z,6.4*Z))
        plate=bore(plate,cyl(3.4,a-.1*Z,4.3*Z))
        m.add('HolsterBolt'+str(i),'Cradle screw · M3',
              screw(3.,a,9*Z,head=5.5,h=3.,hexsize=2.),STEEL,SS,PURCHASE,'M3 x 9 A2')
    m.add('Holster','Blind three-pocket sleeve',plate,ACCENT,GF,CUT,'LD-45',
          note='No metal or electrical contacts in the three wells')
    m.add('HolsterLand','Cradle weld pad',heel,STEEL,SS,CUT,'LD-46')
    g=Model('Blind cradle').merge(m,basis=PARK_FRAME)
    insert(g,PARK_FRAME,'Park')
    return g

if __name__=='__main__':
    from branch_fit import branch
    from appliance import oem
    from earth import earth
    fixture=branch()
    seat=parkwell()
    for packed in (True,False):
        kit=keeper(packed)
        if not packed:
            kit=Model('Open lock').merge(kit,v=OEM_MOVE)
        box=Model('Cold' if packed else 'Open')
        box.merge(fixture,v=O if packed else BRANCH_MOVE)
        box.merge(stowed() if packed else deployed())
        box.merge(oem(),v=O if packed else OEM_MOVE).merge(earth(packed))
        kit.merge(seat,v=O if packed else BRANCH_MOVE)
        kit.check()
        print(deep(kit))
        print('Common',list(kit.collisions(box)),flush=True)
