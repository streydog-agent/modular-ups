"""Independent terminal shields and OFF flap, fixed solely to the bed."""
from feed import *
from metals import *
from inspection import dcvent

RAMP='DC guard'
DECK='FG restraint'
SSHOE=Metal(CASE,1.5,1.8,.4,12.)
GROUND=((81.30,106.80,-82.),-87.80,(84.65,103.65))
SHROUD=((145.,185.50,-80.50),-86.2,(151.30,181.50))
SPLIT=POLES['DCP'].x+te.AXIS
CEIL=43.20
ROOT=36.70
RIM=80.00

def mount(m,group,s,part):
    (y,y1,x),bx,c=s
    q=plane(SSHOE,4.30*Z,X,Y,-102.7,y,x,y1,1.8)
    for i,r in enumerate(c,1):
        p=V(bx,r,4.30)
        q.drill('Underside fastener',bx,r,2.90,5.6)
        m.add(group+'Screw'+str(i),'Bottom mount',
              screw(2.5,p+.08*Z,5.*Z,flat=True,head=5.,hexsize=1.5),
              STEEL,SS,PURCHASE,'DIN 7991 M2.5 x 5')
    ready(m,group+'Plinth',q,part,'Bed extension · '+group,
          note='Weld with bed before machining clamps. No contact with case.')

def taps(core,s):
    _,x,ys=s
    return bore(core,*(cs(2.5,3.1,(x,y,5.7),4.45*Z) for y in ys))

def dc_shell():
    """Open +X for terminal seating and service, then fit split exit cover."""
    m=Model('Pole cap',RAMP)
    mount(m,'Pole',SHROUD,'LD-95')
    s=SPLIT
    bottom=block(-96.15,145.55,5.80,-81.25,185.25,10.40)
    core=taps(bottom,SHROUD)
    for y,y1 in [(145.55,146.70),(184.10,185.25)]:
        core=union(core,block(-96.15,y,10.3,-81.25,y1,ROOT))
    core=union(core,block(-96.15,145.55,ROOT,s,185.25,CEIL))
    face=block(-81.25,145.55,5.80,-80.00,185.25,CEIL)
    face=union(face,block(s,145.55,ROOT,-80.15,185.25,CEIL))
    for i,k in enumerate(POLES,1):
        p,t=axis(k,0.)
        tube=cyl(6.0,p,28.*t)
        core,face=bore(core,tube),bore(face,tube)
        # Ends are square to the conductor with >.22 relief at each
        # face of the split gland. A stock annulus can be slit and seated.
        mid=p+t*(.5*(ROOT+CEIL)-p.z)/t.z
        sleeve=ring(6.,NOMINAL[10][1],mid-2.5*t,5.*t)
        m.add(k+'Seal','Split pole grommet',sleeve,RED if k=='DCP' else BLACK,
              'FR VMQ 60A',CUT,'LD-96',note='Pre-slit, centred in split capture, squeezed OD.')
    for i,(y,z,l) in enumerate(((149.7,39.95,12.),(181.,39.95,12.),(165.4,8.10,6.)),1):
        p=V(-80.,y,z)
        core=bore(core,cyl(2.,p+.02*X,-(l+.85)*X))
        face=bore(face,cs(2.3,4.45,p+.01*X,-10.*X))
        m.add('ShieldSet'+str(i),'Terminal guard bolt',
              screw(2.,p-.08*X,-l*X,head=3.80,hexsize=1.30,flat=True),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x '+mm(l))
    m.add('PoleFrame','Unpierced sidewalls',core,SKIRT,GF,CUT,'LD-97')
    m.add('PolePanel','Polarity face',face,BLUE,GF,CUT,'LD-98')
    return m

AX=V(-95.01,85.26,0.)
PIVOT_TOP=55.4
PIVOT_LOW=29.6
SWING=108.

def fingerpost():
    import earth
    m=Model('PE and rocker',DECK)
    mount(m,'Rocker',GROUND,'LD-99')
    # The combined sleeve and cheeks lower over an already seated FG.
    body=block(-96.2,82.5,5.80,-82.7,105.80,22.35)
    void=block(-96.5,86.95,5.5,-84.70,101.16,21.10)
    body=bore(taps(body,GROUND),void,
              block(-93.40,101.62,11.5,-82.0,106.,23.),
              slot(V(-85.5,94.056,13.3),V(-85.5,94.056,5.),5.30,4.*X))
    body=union(body,
         block(-96.20,83.,22.35,-93.40,87.05,PIVOT_LOW),
         block(-96.20,103.25,22.35,-93.40,105.8,58.),
         block(-95.70,102.40,34.50,-94.12,103.55,51.50),
         block(-96.20,83.,PIVOT_TOP,-93.40,103.35,58.),
         block(-96.20,83.,27.,-93.40,103.35,PIVOT_LOW))
    p=AX+27.*Z
    body=bore(body,cyl(1.60,p-.10*Z,31.20*Z))
    m.add('SwitchWall','Rocker and ground shield',body,SKIRT,GF,CUT,'LD-100')
    m.add('SwitchPin','Head flush both ends',cyl(1.60,p,31.*Z),STEEL,SS,TURN,'LD-101',
          note='Stake in fixed ears. Verify friction after cycling.')
    for i,z in enumerate((PIVOT_LOW,PIVOT_TOP-.20),1):
        m.add('HingeDisc'+str(i),'Friction disc at fitted height',
              ring(2.80,1.66,AX+z*Z,.20*Z),SKIRT,'FR friction laminate',CUT,
              'LD-128',note='Sort for drag, verify open hold and ease of deliberate operation')
    # Slit on the outer radius after forming the curved channel. No tool
    # load on the jacket. Wrap onto an already seated conductor.
    a=V(-84.70,FG.y,earth.INLET.z)
    # Rotate the cylindrical seams away from the tangency of the curved
    # bore so STEP can retain its surface curves on re-import.
    rings=[]
    for d,p,v in ((5.28,a,2.05*X),(7.50,a+2.00*X-.45*Y,5.60*X)):
        q=cyl(d,p,v)
        q.rotate(p,X,45.)
        rings.append(q)
    collar=union(*rings)
    collar=bore(collar,earth.start().solid(earth.FEED_OD))
    m.add('FrameGrip','FG slit support',collar,BLACK,'VMQ FR 60A',CUT,
          'LD-129',note='Slit along outside of bend and bond through slot. 2–3% local squeeze trial.')
    return m

def door(angle=0.):
    a=Model('Switch shutter',DECK)
    # Off-only clearance tongue and stiff perimeter flange.
    flap=block(-94.12,85.26,29.80,-93.46,103.05,55.2)
    edge=ring(2.90,1.65,AX+29.8*Z,25.40*Z)
    tongue=block(-95.22,90.40,35.,-93.8,99.90,37.)
    blanks=union(flap,edge,tongue)
    blanks.rotate(AX,Z,-angle)
    a.add('SwitchDoor','Swing guard · OFF position only',blanks,ACCENT,
          'PEI V-0',CUT,'LD-102',role='shutter')
    return a

def shields():
    return dc_shell().merge(fingerpost())

if __name__=='__main__':
    a=shields().merge(door())
    print(a.check(),deep(a))
