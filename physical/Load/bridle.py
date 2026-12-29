"""Front PE combs and articulated travel stay, attached only to the added bed."""
from appliance_base import *
from metals import S08
import earth

STATIONS=(-187.5,-157.5)
AT=STATIONS[0]
HINGE=V(AT,68.70,82.30)
PIV_Y=60.30
PIV_Z=1.72
EYE_Z=64.85
STAY='Travel stay'
PRESS='Blend pressure pad'
CLIPS='PE clip'
DETENT='Thumb lock'
T=86.25
REST=78.

def retainer(n,x):
    m=Model('Feed clips')
    name=str(n)
    # Fold down toward the front along an X axis. Top edge of the upper
    # jacket bears against the catch finger before the metal reaches the lead.
    p=V(x,PIV_Y,PIV_Z)
    axle=cyl(1.1,p-7.*X,14.*X)
    m.add('PEAxle'+name,'Fold-forward pin',axle,STEEL,SS,TURN,'LD-112')
    front=block(x-4.,59.72,PIV_Z,x+4.,59.99,74.20)
    front=union(front,ring(1.98,1.18,p-4.*X,8.*X))
    for low,high in ((6.67,7.30),(35.38,36.10),(40.30,41.02),
                     (69.10,69.85),(73.85,74.62)):
        front=union(front,block(x-4.,59.50,low,x+4.,63.30,high))
    # Continuous insert under the insulated fingers. Take the top pin
    # in the fixed rear edge. All release motions use the same AF1.5.
    spine=block(x-3.6,59.20,4.,x+3.6,59.72,74.40)
    stop=V(x,60.95,77.00)
    boss=block(x-4.,60.95,74.,x+4.,63.30,79.10)
    boss=bore(boss,cyl(2.14,stop-.10*Y,2.65*Y))
    front=bore(union(front,boss),spine)
    m.add('PEInsert'+name,'Stiffening insert',spine,STEEL,'301 1/2 hard',LASER,
          'LD-124',role=CLIPS,note='Bond broad face into PPS comb, insulate edges')
    pin=screw(2.,stop,5.55*Y,h=1.50,head=3.75,hexsize=1.50)
    pin=bore(pin,ring(2.4,1.45,stop,3.55*Y))
    m.add('PEBolt'+name,'M2 captive pull tab',pin,STEEL,'17-4 PH H1150',TURN,'LD-125',role=CLIPS)
    halves=ring(2.14,1.63,stop,.35*Y)
    halves=combine(*[bore(halves,block(x,60.5,75.5,x+q*2.,61.5,78.5)) for q in (-1.,1.)])
    m.add('PEStops'+name,'Retaining bush',halves,SKIRT,BUSH,CUT,'LD-126',role=CLIPS,
          note='Matched halves. Stake face into boss groove.')
    front=bore(front,cyl(1.18,p-4.2*X,8.4*X))
    m.add('PEComb'+name,'Swinging PE comb',front,ACCENT,GF,CUT,'LD-113',role=CLIPS)
    # Retention load is carried by fitted side friction surfaces. Stake
    # ends after adjusting the opening torque on conditioned laminates.
    ear=block(x-7.,63.65,BASE,x+7.,67.00,OEMBASE)
    for sign in (-1.,1.):
        a=p+sign*4.05*X
        web=block(a.x,PIV_Y,BASE,x+7.*sign,64.,2.70)
        ear=union(ear,web,cyl(2.06,a,sign*2.95*X))
    ear=bore(ear,cyl(1.10,p-7.1*X,14.2*X))
    # Bed-mounted heel at the precise tangent of the opening face.
    a=radians(REST)
    def uptake(y):
        return PIV_Z+(59.72-PIV_Y-(y-PIV_Y)*cos(a))/sin(a)
    foot=prism([(x-6.,y,z) for y,z in ((59.15,.62),(60.75,.62),
                      (60.75,uptake(60.75)),(59.15,uptake(59.15)))],12.*X)
    foot=bore(foot,cyl(2.12,p-4.05*X,8.10*X))
    ear=union(ear,foot)
    high=79.40
    upright=block(x-5.,63.65,OEMBASE,x+5.,67.,high)
    if n==1:
        grip=block(x-3.80,66.95,78.90,x+3.80,70.45,82.30)
        grip=union(grip,block(x-3.80,64.,78.9,x+3.80,67.,79.40),
                   block(x-2.,63.65,79.35,x+2.,64.75,84.85))
        grip=union(grip,cyl(3.50,HINGE-3.8*X,7.6*X))
        upright=bore(union(upright,grip),cyl(2.0,HINGE-4.1*X,8.2*X))
    upright=bore(upright,cyl(2.,stop,6.5*Y))
    m.add('PERail'+name,'Integral bed ear',union(ear,upright),AL,'6061-T6',CUT,
          'LD-'+str(113+n),note='Full edge weld to plate, jig before finishing, fixture bore')
    return m

def hinge(m):
    # Flanking stainless knuckles stay with the moving strap. The cylindrical
    # pivot washer seats are held on the two sides of the fixed post.
    for i,s in enumerate((-1,1),1):
        p=HINGE+s*4.1*X
        a=union(cyl(4.8,p,1.9*s*X),
               block(p.x,HINGE.y-.55,82.3,p.x+1.9*s,HINGE.y+1.2,T-.8))
        a=bore(a,cyl(2.12,p-.05*s*X,s*2.*X))
        m.add('BailEye'+str(i),'Moving pin eye',a,STEEL,SS,CUT,'LD-116',role=STAY,
              note='Pair, laser seam to strap underside')
    m.add('BailPin','Stake ends flush',cyl(2.,HINGE-6.*X,12.*X),TIN,SS,TURN,'LD-117')

def post(m):
    # Behind the RC race, clear of the upper bight. The quarter-turn
    # wing is transverse when locked. An open ended slot admits withdrawal.
    c=V(AT,198.12,EYE_Z)
    shaft=block(AT-5.8,190.5,54.,AT+5.8,196.7,69.5)
    flange=block(AT-5.8,195.0,60.95,AT+5.8,c.y,69.5)
    boss=union(shaft,flange)
    boss=bore(boss,cyl(2.60,c+.1*Y,-8.3*Y),cyl(4.6,c-5.4*Y,-3.*Y))
    m.add('BailPost','Welded rear catch',boss,STEEL,SS,CUT,'LD-118',
          note='Join to bridge beside second yoke, skim in jig')
    m.add('BailBeam','Edge beam from second shoe',block(-254.75,192.4,54.,AT-5.8,195.,61.2),
          STEEL,SS,CUT,'LD-127',note='Seam weld each end to fixed supports. Keep out of RC race.')
    head=lever_plate(AT-3.45,199.10,EYE_Z-1.72,6.90,1.15,3.44,.70,Y)
    thumb=union(cyl(2.50,c-5.40*Y,6.48*Y),head)
    thumb=bore(thumb,regular(1.5,V(AT,200.30,EYE_Z),-1.30*Y))
    m.add('BailTurn','AF1.5 quarter-turn lock',thumb,STEEL,SS,CUT,'LD-119',role=DETENT)
    m.add('BailTail','Staked friction head',cyl(4.0,c-5.4*Y,-1.8*Y),TIN,SS,TURN,'LD-120',
          note='Swage after insertion. Torque controlled by calibrated face preload.')

def strap(m):
    # The boss on the driver side is offset below the outer cable.
    u=Channel(T,up=-1,stock=S08)
    u.span(-AT-6.,-AT+6.,68.70,199.85,0.,T-68.90)
    ready(m,'Bail',u,'LD-121','Lift-off cord keeper',STEEL,(O,Y,-X,Z))
    m.items['Bail'].role=STAY
    clip=block(AT-5.80,198.20,61.90,AT+5.80,199.,69.6)
    clip=union(clip,block(AT-5.80,198.5,68.0,AT+5.80,199.85,68.9))
    clip=bore(clip,block(AT-2.10,198.1,61.8,AT+2.1,200.,68.55))
    m.add('BailTab','Welded latch extension',clip,STEEL,SS,CUT,'LD-122',role=STAY)
    # Wear surfaces lie just above the highest occupied jacket. No cable
    # insulation is trapped in the hinge, catch or edge of the metal.
    for i,(y,w) in enumerate(((71.5,16.),(155.,23.),(186.,11.)),1):
        pad=block(AT-5.9,y,T-1.14,AT+5.9,y+w,T-.8)
        m.add('BailPad'+str(i),'Cord wear face',pad,BLACK,'FR silicone + PSA',
              LASER,'LD-123-'+str(i),role=STAY,note='0.34 fitted maximum')

def retain():
    m=Model('Carriage').merge(retainer(1,STATIONS[0])).merge(retainer(2,STATIONS[1]))
    hinge(m)
    post(m)
    strap(m)
    return m

def lower():
    """Static lower supports for each mains loop. Positive nominal gap
    allows an unloaded lift, the upper bail arrests motion in inversion."""
    m=Model('Rest faces','Travel support')
    # Locate from the shoe bridge. Never attach a pad to the appliance.
    m.add('RestA','Inlet front support',
          lever_plate(-267.25,65.,66.,11.,11.,7.20,1.),BLACK,'VMQ FR 60A',
          CUT,'LD-130',note='Bonded to ShoeBar1. Finished height includes the bond.')
    # Smaller forward cantilever, rooted solely in the second PE upright.
    m.add('RestToe','Front carrier pad',
          block(-161.50,67.,59.65,-153.50,86.75,60.65),
          AL,'6061-T6',CUT,'LD-131',note='Mill integral with PERail2 before bore finishing.')
    # A short hat over the rear catch crosses the two 10 AWG return runs.
    # Both remain free. The cap is supported by the catch, not by the wires.
    m.add('RestPost','Pad root on catch',
          block(AT-5.,191.,69.50,AT+5.,196.5,71.30),STEEL,SS,LASER,'LD-132',
          note='Laser seam at both ends, power and RC leads installed later')
    m.add('RestSpan','Rear double pad shelf',
          lever_plate(AT-5.,148.,71.30,10.,49.,1.50,1.),
          STEEL,SS,LASER,'LD-133',note='Full-length roots on RestPost. Round and polish edges.')
    for i,label,a,t in [('B','Inlet rear',(AT-4.85,150.,72.80,9.70,26.),.42),
                         ('C','Outlet rear',(AT-4.85,186.5,72.80,9.70,10.25),.55),
                         ('D','Outlet front',(-161.35,74.70,60.65,7.70,11.90),.27)]:
        m.add('Rest'+i,label+' wear face',lever_plate(*a,t,.80),BLACK,
              'FR silicone + PSA',LASER,'LD-134'+i,note='Installed including adhesive')
    return m

def pose(m,front=0.,lift=0.,unlock=0.):
    assert 0.<=front<=REST and 0.<=lift<=90. and 0.<=unlock<=90.
    a=Model('Release').merge(m,v=O)
    for item in a.items.values():
        if item.role==STAY:
            item.shape.rotate(HINGE,X,lift)
        elif item.role==CLIPS:
            if front and item.ref.startswith('PEBolt'):
                item.shape.translate(-3.2*Y)
            item.shape.rotate(V(0,PIV_Y,PIV_Z),X,front)
        elif item.role==DETENT:
            item.shape.rotate(V(AT,0.,EYE_Z),Y,unlock)
    return a

if __name__=='__main__':
    from control import variable
    from remote import guide
    from cord import stowed
    m=retain()
    assert not deep(m)[1]
    assert m.check()==([],[])
    trunk=Model('Neighbors').merge(stowed()).merge(earth.earth(True))
    trunk.merge(bed()).merge(oem()).merge(variable(0.)).merge(guide())
    assert not list(m.collisions(trunk))
    print('Closed',flush=True)
    clear=pose(m,REST,90.,90.)
    assert bounds(clear.shape)[2]>.50
    print('Open',vec(bounds(clear.shape)))
    for kind,ref,post,axis,base,limit in [
          (CLIPS,'PEComb1','PERail1',X,V(0.,PIV_Y,PIV_Z),REST),
          (STAY,'Bail','PERail1',X,HINGE,90.)]:
        a=clear.items[ref].shape.copy()
        g=clear.items[post].shape
        assert a.distToShape(g)[0]<.00001,(ref,a.distToShape(g)[0])
        a.rotate(base,axis,2.)
        assert intersection(a,g)>.001,(ref,intersection(a,g))
        print('Refuse overrun',ref,mm(intersection(a,g)))
    # Sweep one group at a time against the remaining occupied assembly.
    for active,angles in [(CLIPS,range(0,79,3)),(DETENT,range(0,91,5)),
                          (STAY,range(0,91,3))]:
        for az in angles:
            params={CLIPS:(max(.1,az),0.,0.),DETENT:(REST,0.,az),STAY:(REST,az,90.)}
            a,b=Model('Moving'),Model('Fixed')
            for k,i in pose(m,*params[active]).items.items():
                (a if i.role==active else b).items[k]=i
            bad=list(a.collisions(b))+list(a.collisions(trunk))
            assert not bad,(active,az,bad)
        print('Swept',active,len(angles))
