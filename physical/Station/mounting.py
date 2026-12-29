"""D2F clamp hardware. The mounting axis points from head to threaded seat.

M2 bodies are shown to the thread major diameter. Flanged female bushes
close against the switch face, never against a contact or moving lever.
Mating clearance at the *switch* follows the separate tolerance fixture.
"""
from solid import *

TORQUE=(.08,.10)
WASHER=(4.50,2.20,.30)
D2F=5.80
STEEL17='17-4 PH H900'
WASHER_KEY='DIN 433 M2'
MATERIAL='A2-70'
SHANK=2.
PILOT=2.20
SPIGOT=3.4
FLANGE=4.3
RIM=.40
VENT_HEAD=1.30
VENT_HEIGHT=.60
VENT_PART="SFE-M2-8-A2"


def washer(m,tag,p,w):
    d,b,h=WASHER
    m.add(tag+'Washer','D2F • M2 plain washer',ring(d,b,p,h*w),TIN,SS,PURCHASE,WASHER_KEY)


def vent_screw(p,w):
    """DIN 84 M2x8. Ø3.8 by 1.30 at maximum, taper omitted in envelope."""
    raw=cyl(3.80,(0.,0.,0.),-VENT_HEAD*Z)
    cap=bore(raw,block(-2.,-.25,-1.4,2.,.25,VENT_HEIGHT-VENT_HEAD))
    return union(cyl(2.,p,8.*w),orient(cap,p,Y,w.cross(Y),w))


def bolt(m,tag,origin,w,length,nut,*,bridge=0.,grip=D2F,headroom=True,thin=False,
         vent=False):
    """L after any trim, nut thickness measured from switch rear face.
    An external cheek can transmit pressure from the plain washer.
    """
    tag+='Fix'
    p=V(origin)
    q=p+grip*w
    head=p-(bridge+WASHER[2])*w
    purchase=length in (8.,10.,12.,20.,25.)
    key=('DIN 912 M2 x '+str(int(length)) if purchase else 'ST-D2F-M2-'+str(length))
    engage=length-grip-bridge-WASHER[2]
    assert 1.09<engage<=nut+(.101 if vent else 1.e-6),(tag,engage,nut)
    washer(m,tag,head,w)
    if vent:
        assert length==8. and w==X and not headroom
        m.add(tag+'Bolt','C502 vent • slotted M2 × 8',vent_screw(head,w),STEEL,
              '304 SS',PURCHASE,VENT_PART,origin='Accu 6470 DIN 84',
              note='Use standard unmodified A2 part. Gauge X116.375 lower and X125.90 upper.')
    else:
        m.add(tag+'Bolt','D2F • socket M2 × '+str(length),
              screw(SHANK,head,length*w,head=3.8,h=2.,hexsize=1.5),STEEL,MATERIAL,
              PURCHASE if purchase else 'trim',key,
              note='Set to .08 to .10 Nm on washer after jigging. Check full usable engagement.')
    cap=q+nut*w
    sh,rim=(2.95,3.60) if thin else (SPIGOT,FLANGE)
    seat=union(cyl(sh,q,nut*w),cyl(rim,cap,-RIM*w))
    m.add(tag+'Seat','D2F • thread insert '+str(nut),
          bore(seat,cyl(2.,q-.01*w,(nut+.02)*w)),TIN,STEEL17,TURN,'ST-D2F-insert-'+str(nut),
          note='Captive press bush. Face toward switch. Qualify pull, spin and grip before fitting.')
    cuts=[cyl(PILOT,p-(bridge+.10)*w,(grip+nut+bridge+.20)*w),
          cyl(sh,q-.10*w,(nut+.30)*w),
          cyl(rim,cap-RIM*w,(RIM+.30)*w)]
    if headroom:
        cuts.append(cyl(4.90,p-bridge*w,-4.1*w))
    return cuts


def thin(m,tag,p,w,length):
    """Low headed screw and nut for the plug side of the two battery locks."""
    # Opposite plain washer is the driven interface. Two flats permit screw
    # reaction with a flat fork while the nut is set. Move no tools in use.
    tag+='Fix'
    centre=V(p)
    seat=centre+length*w
    head=bore(cyl(3.25,(0,0,0),-.36*Z),block(1.40,-2.,-.5,2.,2.,.1),
              block(-2.,-2.,-.5,-1.40,2.,.1))
    # Local X is global X. The axis of each assembly is +/-Y.
    head=orient(head,centre,X,w.cross(X),w)
    stem=cyl(2.,centre,(length+2.20)*w)
    m.add(tag+'Bolt','D2F • M2 thin head, hold flats',union(stem,head),STEEL,
          STEEL17,TURN,'ST-D2F-stud-'+str(round(length+2.20,2)))
    washer(m,tag,seat,w)
    nut=regular(4.,seat+.30*w,1.60*w)
    m.add(tag+'Nut','D2F • M2 nut',bore(nut,cyl(2.,seat,2.*w)),STEEL,SS,
          PURCHASE,'DIN 934 M2')
    return [cyl(PILOT,p-.01*w,(length+.11)*w)]
