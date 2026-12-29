"""Cross-members and witnesses, with the roof detached from the power inlet."""
from datums import SWITCHES
from connectors import d2f
from roof import BELOW,TOP
import boot
import keeper
import mounting
from solid import *


FREE=9.30
HELD=6.55
YAW=(108.50,108.50)
LEFT_PAD=(4.60,108.50)
RIGHT_PAD=(121.40,108.50)
KEY_TRAVEL=2.75
KEY_THREAD=2.30
KEY_PITCH=.50
KEY_DIA=4.
KEY_TIP=3.00
KEY_STOP=.70
KEY_OFFSET=1.42
KEY_HEIGHT=80.05


def post_screw(m,frame,ref,p,length,entered,source):
    """Recessed M2 screw from roof. Post is pierced on station Z."""
    frame.drill(ref,'web',p,-Z,3.0,4.484)
    m.add(ref,source+' • M2 flush',screw(2.,p-.04*Z,-length*Z,
          flat=True,head=4.,hexsize=1.30),STEEL,SS,PURCHASE,
          'DIN 7991 M2 x '+str(int(length)))
    return cs(2.,2.54,p-1.19*Z,-(entered+.01)*Z)


def seats(m,front,withdraw,released,opened):
    # Only the centre lock plungers belong to the moving boot. The lid and
    # the captured inhibit key have independent witnesses.
    if front:
        group=('S9407','S9402')
    else:
        group=('S9408','S9403','S9406')
    low,high=(65.50,75.40) if front else (102.80,112.20)
    bars=[]
    cuts=[]
    for h,ref in enumerate(group):
        high=75.40 if front else (113.20 if ref=="S9408" else 112.20)
        x,y,z=SWITCHES[ref][0]
        latch=ref in ('S9402','S9403')
        if latch:
            travel=min(FREE,HELD+withdraw)
        else:
            travel=FREE if (released if ref=='S9407' else opened) else HELD
        d2f(m,ref,travel=travel)
        # Thin heads clear the sliding battery boot. The opposite nuts
        # tighten on plain washers before installation of either bridge.
        if latch:
            d=1. if front else -1.
            end=y+2.90*d
            land=end-8.50*d
            for i,xx in enumerate((x-3.25,x+3.25)):
                a=V(xx,end,z)
                bars.extend((block(xx-2.40,land,67.55,xx+2.40,y-2.90*d,72.65),
                             block(xx-1.65,land,72.50,xx+1.65,y-3.10*d,80.75)))
                cuts.extend(mounting.thin(m,ref+str(i),a,-d*Y,8.50))
            # A separate steel wear insert avoids loaded polymer threads.
            yy=keeper.EDGE[0 if front else 1]
            p=V(keeper.AXIS,yy,keeper.SUPPORT)
            cuts.append(cyl(3.15,p+.1*Z,-2.55*Z))
            m.add(ref+'Sleeve','M2 • threaded steel bush',
                  ring(3.12,2.,p,-2.35*Z),STEEL,SS,TURN,'ST-Boot-sleeve')
        else:
            bars.append(block(x-6.60,low,68.25,x+6.60,high,81.30))
            cuts.append(block(x-6.72,y-3.,68.,x+7.05,y+3.,80.30))
            for i,xx in enumerate((x-3.25,x+3.25)):
                d=-1. if ref=='S9406' else 1.
                nut={'S9406':1.98,'S9407':2.55,'S9408':1.25}[ref]
                cuts.extend(mounting.bolt(m,ref+str(i),V(xx,y-2.90*d,z),
                                          d*Y,7.25 if ref=='S9408' else 8.,nut))
    return bars,cuts


def forward(m,tray,lid,withdraw=0.,released=False):
    added,cuts=seats(m,True,withdraw,released,False)
    # Lower left projection reaches the tray wall above the wire comb.
    rail=union(block(2.20,65.50,80.30,60.0,75.40,85.10),
               block(60.0,68.30,68.25,80.0,75.40,85.10),
               block(2.20,65.50,49.10,5.0,75.40,80.30),
               block(26.50,69.,79.85,43.95,75.40,82.20),*added)
    cuts.append(prism([(2.1,65.3,83.1),(4.4,65.3,85.40),(2.1,65.3,85.40)],10.3*Y))
    # The real J104.1 cover stops at Y65.29 except for its two round ends
    # below Z79.34. Keep both ribs continuous to the web at Z80.30.
    cuts.append(block(24.40,70.95,keeper.SUPPORT,43.95,75.70,86.4))
    # Sleeves and shoulders bring this witness load to the tray.
    for i,yy in enumerate((68.,73.)):
        p=V(1.,yy,52.60)
        tray.drill('Upper deck','wall',p,X,3.0,4.484)
        cuts.append(cs(2.,2.54,p+1.19*X,3.10*X))
        m.add('SupportFront'+str(i),'Inlet • left return M2',
              screw(2.,p+.04*X,4.*X,flat=True,head=4.,hexsize=1.30),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 4')
    for i,(x,y) in enumerate(((10.5,69.90),(49.,69.90),(76.25,71.85))):
        cuts.append(post_screw(m,lid,'FrontRail'+str(i),V(x,y,TOP),5.,4.50,'Intake rail'))
    shape=bore(rail,*cuts)
    assert len(shape.Solids)==1
    return m.add('UpperFront','Front rail • battery and key',shape,
                 SHELL,GF,CUT,'ST-Front-bridge')


def aft(m,lid,withdraw=0.,opened=False):
    added,cuts=seats(m,False,withdraw,False,opened)
    rail=union(block(2.15,105.20,83.0,123.85,112.30,85.1),
               block(8.,102.80,80.30,80.,112.20,85.10),
               block(61.,102.80,68.25,80.,112.20,85.10),
               block(26.50,102.80,79.85,43.95,109.0,82.20),*added)
    cuts.append(block(7.5,102.5,74.3,8.85,104.4,82.6))
    cuts.append(block(24.40,102.50,keeper.SUPPORT,43.95,107.25,86.4))
    for i,(x,y) in enumerate((LEFT_PAD,RIGHT_PAD)):
        # A permanently assembled support. The lid bears on a separate seat.
        p=V(x,y,85.10)
        cuts.append(cs(2.2,4.484,p+.002*Z,-2.5*Z))
        m.add('TieRail'+str(i),'Inlet • carrier M2',
              screw(2.,p-.04*Z,-8.*Z,flat=True,head=4.,hexsize=1.30),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 8')
    for i,(x,y) in enumerate(((12.5,108.35),(70.60,108.35))):
        cuts.append(post_screw(m,lid,'AftRail'+str(i),V(x,y,TOP),5.,4.45,'Outlet rail'))
    shape=bore(rail,*cuts)
    assert len(shape.Solids)==1
    return m.add('UpperRear','Rear rail • battery and lid',shape,
                 SHELL,GF,CUT,'ST-Back-bridge')


def action(m,front,rear,lid,key_up=False,opened=False):
    # The left witness is a threaded service key with a retained large head.
    # A separate closure plate and an independent screw prove the rear edge.
    for ref in ('S9407','S9408','S9406'):
        a=front if ref=='S9407' else rear
        ox,y,oz=SWITCHES[ref][0]
        x=ox+6.50
        if ref=='S9408':
            y+=.40   # Keep upset rim off the battery shoulder opening.
        pin=V(x,y,oz+HELD)
        roof=V(x,y,BELOW)
        cut=[cyl(2.50,pin,8.70*Z)]
        if ref=='S9408':
            # Interlocking insulated rivet. The moving lid supplies the pin.
            lid.drill('Guard witness','web',(x,y,TOP),-Z,2.25,3.254,post=True)
            part=union(cyl(1.90,pin,(BELOW-pin.z)*Z),
                       cyl(3.20,roof,-.60*Z),cyl(2.20,roof,1.11*Z),
                       cone(2.20,3.05,roof+.675*Z,.425*Z))
            m.add(ref+'Foot','Hood • insulated proof pin',part,WHITE,'unfilled PEEK',
                  TURN,'ST-Guard-pin-insert',role='roof',
                  note='Axially stake a 2.20 spigot into the 90 degree countersink. Test pull.')
            cut.append(cyl(3.80,roof+.01*Z,-.96*Z))
            a.shape=bore(a.shape,*cut)
            continue
        if ref=='S9406':
            p=V(x,y,TOP)
            # Deliberately oversized pilot. The head bears on a 0.5 wide
            # annulus, leaving 0.40 of full thickness before the lower face.
            lid.drill('Proof fastener','web',p,-Z,5.00,6.604,post=True)
            cut.append(cs(3.,4.40,roof+.01*Z,-5.20*Z))
            tip=p-6.10*Z
            body=bore(screw(3.,p-.10*Z,-6.*Z,flat=True,head=6.,hexsize=2.),
                      cyl(1.20,tip-.01*Z,1.81*Z))
            nose=union(cyl(1.90,pin,(tip.z-pin.z)*Z),cyl(1.20,tip,1.75*Z))
            m.add(ref+'Stud','Cover latched • shoulder M3',body,TIN,SS,TURN,
                  'ST-Hood-M3',role='roof',note='DIN 7991 M3 x 6 with blind pilot for retained tip.')
            m.add(ref+'Foot','Cover latched • insulating nose',nose,WHITE,
                  'unfilled PEEK',TURN,'ST-Hood-pin',role='roof')
        else:
            lid.drill('Service key','web',(x,y,TOP),-Z,6.45)
            cut.extend([cyl(6.1,roof+.1*Z,-1.90*Z),cyl(4.,roof-1.7*Z,-3.20*Z)])
            h=KEY_TRAVEL if key_up else 0.
            seat=roof-1.80*Z
            thread=seat-KEY_THREAD*Z
            head=union(cyl(5.75,seat,2.90*Z),cyl(KEY_DIA,thread,KEY_THREAD*Z),
                       cyl(1.70,pin,(thread.z-pin.z)*Z))
            # A staked through wire limits unscrewing to the inhibited height.
            head=union(head,cyl(KEY_TIP,pin,.4*Z))
            head=bore(head,block(x-2.05,y-.43,85.,x+2.05,y+.43,86.50))
            stop=V(x-KEY_OFFSET,65.50,KEY_HEIGHT)
            cut.extend([cyl(3.50,pin-.1*Z,3.70*Z),
                        cyl(KEY_STOP+.04,stop-.1*Y,10.10*Y)])
            m.add('KeyPin','Inhibit • through retainer',cyl(KEY_STOP,stop,9.90*Y),
                  TIN,'302 spring',CUT,'ST-Service-pin')
            m.add('ServiceKey','Inhibit • captured service key',shift(head,h*Z),AMBER,
                  'unfilled PEEK',TURN,'ST-Service-key',role='servicekey',
                  note='M4 x 0.50, 2.30 active. Fit cross pin only after screw installation.')
        a.shape=bore(a.shape,*cut)


def install(m,tray,lid,*,withdraw=0.,key_up=False,angle=0.):
    d=Model('Guard','Boot cradle')
    front=forward(d,tray,lid,withdraw,key_up)
    rear=aft(d,lid,withdraw)
    action(d,front,rear,lid,key_up)
    case=boot.fixed(angle)
    keeper.pressure(d,case,boot.BASIS,(front,rear))
    boot.deploy(d,case)
    m.merge(d)
