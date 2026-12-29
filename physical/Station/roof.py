"""Metal shell, control cassette, captured momentaries and one pilot appointment."""
from datums import SWITCHES
from connectors import d2f
from sheet import Channel
from solid import *
import mounting


TOP=86.30
BELOW=85.10
OP={'S9672':5.37,'S9401':6.55,'S9685':6.55}
FREE={'S9672':5.95,'S9401':9.30,'S9685':9.30}
PILOT='S9685'
PRESS='S9672'
RESET='S9401'
POM='PEEK'
PILOT_HEAD='F1AD2C'
# Spring seat Z, mean diameter, wire diameter, active turns, uninstalled length.
# Plain ends in captive machined grooves. No conductive path to switch terminals.
SPRINGS={PRESS:(82.25,5.80,.24,4.50,4.00),RESET:(81.25,5.70,.15,2.50,5.40)}


def assist(ref,x,y,plane):
    low,d,wire,n,free=SPRINGS[ref]
    rise=plane-low-wire
    assert free>plane-low and rise/n>wire
    # Break at quadrants. Long single-patch coils are exceptionally slow in
    # OCCT self-interference analysis and are less stable after STEP exchange.
    count=int(n*4)
    base=Part.makeHelix(rise/n,rise/count,d/2).Edges[0]
    axis=[]
    for i in range(count):
        e=base.copy()
        e.rotate(O,Z,90.*i)
        e.translate(i*rise/count*Z)
        axis.append(e)
    path=Part.Wire(axis)
    start=path.Edges[0]
    section=Part.Wire([Part.makeCircle(wire/2,start.valueAt(start.FirstParameter),
                                      start.tangentAt(start.FirstParameter))])
    spring=path.makePipeShell([section],True,True)
    # Ends finish on the nominal contact planes. Adjust only the sub-micron
    # cylinder-tangent correction for the pitch of the first and last turns.
    lo,hi=bounds(spring)[2::3]
    scale=(plane-low)/(hi-lo)
    assert .9995<scale<1.0005
    spring.scale(scale)
    return shift(spring,V(x,y,low-lo*scale))


def hood():
    # Two long bends on matching axes, interrupted for the seam rails.
    l=Channel(TOP,-1)
    l.span(2.40,17.50,1.,80.,29.30)
    l.span(17.50,42.20,1.,89.10,29.30)
    l.span(42.20,78.20,1.,125.,29.30,29.30)
    l.span(78.20,104.70,9.25,116.75)
    l.span(104.70,155.25,1.,125.)
    l.span(155.25,169.,22.50,103.50)
    l.span(169.,201.60,1.,125.,29.30,29.30)
    # Two-piece, shouldered ear slot. Keep all corners off the formed radii.
    l.window(roundrect(8.75,75.00,84.9,53.75,28.20,1.65,.70))
    l.window(roundrect(24.40,70.95,84.9,19.45,36.30,1.65,.62))
    # Insulated tool approaches the release pad along -W.
    l.window(roundrect(67.60,85.8,84.9,8.80,6.60,1.65,1.25))
    # Tool enters only after the long seam lock has been removed.
    l.window(roundrect(7.90,153.05,84.9,2.35,2.80,1.65,.25))
    return l


def push(m,lid,ref,cuts,engaged):
    p=V(SWITCHES[ref][0])
    # Tip directly below the plunger centre or the moving lever end.
    start=ref==PRESS
    x,y=p.x,p.y+(-1.95 if start else 6.4)
    at=OP[ref] if engaged else FREE[ref]
    d2f(m,ref,travel=at)
    free_z=p.z+FREE[ref]
    now_z=p.z+at
    stroke=FREE[ref]-OP[ref]
    shoulder=84.9 if start else 84.7
    key='Start' if start else 'Reset'
    # An independent spring under each hat assists the switch return. The
    # stop is the outer land. Set the piston against the measured switch.
    stop=shoulder-stroke
    guide=80.4 if start else 80.95
    lower=free_z+.45
    assert lower<=guide
    seat=V(x,y,now_z)
    stem=union(cyl(1.65,seat,.20*Z),
               cyl(5.50,seat+.12*Z,.33*Z),
               cyl(3.65,seat+.4*Z,(shoulder-free_z+0.36)*Z))
    # End-stop disk just touches the moving switch. Guide retains the piston.
    stem=union(stem,cyl(1.64,seat,.25*Z))
    face=V(x,y,shoulder+now_z-free_z)
    button=bore(cyl(8.1,face,1.14*Z),cyl(3.65,face-.02*Z,.80*Z))
    m.add(key+'Stem',key+' • shouldered guide',stem,WHITE,POM,TURN,'ST-'+key+'-piston',
          role='momentary',note='Set after measuring operating height. Lock cap on stem.')
    m.add(key+'Hat',key+' • push cap',button,GREEN if start else ACCENT,POM,TURN,
          'ST-'+key+'-cap',role='momentary')
    m.add(key+'Spring',key+' • return assist',assist(ref,x,y,face.z),STEEL,
          '302 spring','wind','ST-'+key+'-spring',role='momentary')
    low=SPRINGS[ref][0]
    cuts.append(ring(6.85,4.65,V(x,y,low),(stop-low+.01)*Z))
    cuts.extend([cyl(4.00,(x,y,guide-.2),(BELOW-guide+.40)*Z),
                 cyl(5.85,(x,y,69.30),(lower-69.30)*Z),
                 cyl(8.50,(x,y,stop),(BELOW-stop+.3)*Z)])
    lid.drill(key,'web',(x,y,TOP),-Z,8.80)


def token(m,lid,cuts,pilot):
    x,y,z=SWITCHES[PILOT][0]
    y+=6.40
    p=V(x,y,84.65)
    # Thread into a turned metal bush retained by the operator cassette.
    # Blank has no pin. Two blanks plus one coded pin in the three-station kit.
    d2f(m,PILOT,travel=OP[PILOT] if pilot else FREE[PILOT])
    cuts.extend([cyl(7.5,p-3.25*Z,3.45*Z),cyl(4.25,p-8.60*Z,9.*Z),
                 cyl(9.0,p,.6*Z)])
    m.add('PilotNut','Pilot • M6 x 0.75 insert',ring(7.48,6.,p,-3.20*Z),BRASS,
          'knurled brass',TURN,'ST-Pilot-bush')
    lid.drill('Pilot','web',(x,y,TOP),-Z,9.35)
    head=union(cyl(6.,p,-3.*Z),cyl(8.5,p,1.45*Z))
    for sign in (-1,1):
        head=bore(head,cyl(1.15,p+2.75*sign*X+1.6*Z,-1.45*Z))
    # The same tool fits the unique token and its two blanks. This does
    # not change the physical pilot coding or authorize transfer in use.
    head=bore(head,block(x-1.55,y-.35,p.z+.60,x+1.55,y+.35,p.z+1.60))
    if pilot:
        # Cross-pin drive. Stem ends 0.25 beyond the adjusted operating point.
        head=union(head,cyl(1.70,(x,y,z+OP[PILOT]),4.22*Z))
    m.add('PilotToken' if pilot else 'Blank','S02 • unique appointment' if pilot else 'No pilot • blank',
          head,PILOT_HEAD if pilot else SKIRT,POM,TURN,'C3-PILOT' if pilot else 'ST-Pilot-blank',
          role='pilot' if pilot else 'blank',
          note='Pin fixture or shared slotted driver. Check installed travel. Lock after assignment.')


def mount(m,lid,pilot=False,pressed=()):
    # Replaceable carrier for all three local upper controls.
    body=block(67.75,19.20,69.55,80.25,67.95,BELOW)
    cuts=[]
    # Mill through from below. Both neighbouring pockets must stop at
    # the unloaded RESET shoulder. A deeper pilot pocket also eats its seat.
    for i,(ref,hi) in enumerate(((PRESS,80.40),(RESET,80.75),(PILOT,80.75))):
        x,y,z=SWITCHES[ref][0]
        cuts.append(roundrect(x-3.15,y-6.82,69.25,6.30,14.,hi-69.25,.80))
        for j,yy in enumerate((y-3.25,y+3.25)):
            cuts.extend(mounting.bolt(m,ref+str(j),V(71.10,yy,z),X,8.,3.30))
    for ref in (PRESS,RESET):
        push(m,lid,ref,cuts,ref in pressed)
    token(m,lid,cuts,pilot)
    for i,(x,y) in enumerate(((69.35,29.80),(78.65,39.5),(69.35,57.0),(78.65,57.0))):
        p=V(x,y,TOP)
        lid.drill('Control cassette','web',p,-Z,3.0,4.484)
        cuts.append(cs(2.,2.54,p-1.19*Z,-5.*Z))
        m.add('CtrlCap'+str(i),'Upper controls • M2 flush',
              screw(2.,p-.04*Z,-5.*Z,flat=True,head=4.,hexsize=1.30),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 5')
    housing=bore(body,*cuts)
    m.add('Controls','START, RESET and S02 pilot • carrier',housing,SHELL,GF,CUT,'ST-Controls')
