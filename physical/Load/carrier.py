"""Real board STEP, keyed support, masked field face and dual cable restraint."""
from loadkit import *

CARRIER_SOURCE='Inverter/Assembly.csv and Inverter.step'
SUPPORT_Z=(11.,84.)
WIRING=sorted((p for p in read(BOARD/'Terminals.csv') if p['Ref'].startswith('W')),
              key=lambda p:int(p['Ref'][1:]))
POSTS=tuple((169.+float(p['Y_mm']),84.-float(p['X_mm'])) for p in
            read(BOARD/'Assembly.csv') if p['Population']=='HOLE')

def terminal(p):
    return (169.+float(p['Y_mm']),84.-float(p['X_mm']))

GRIP_Y=170.90

@lru_cache(None)
def board():
    s=Part.read(str(BOARD/'Inverter.step'))
    assert len(s.Solids)==66 and s.isValid()
    tray=orient(s,*C4FRAME)
    assert max(abs(a-b) for a,b in zip(bounds(tray),(-4.535,169,11,0,197,84)))<1e-4
    return tray

def mask():
    """Thin stepped cover bonded to dielectric rails outside the board edge."""
    # 0.24 polycarbonate + 0.10 clear stand-off. Keep contacts flush at X0.
    sheet=block(.1,168.8,9.,.34,199.,85.6)
    for y,z in ((172.,66.),(172.,78.)):
        sheet=bore(sheet,cyl(3.8,(-.1,y,z),.8*X))
    return sheet

def carrier():
    m=Model('Carrier',C4)
    m.add('Inverter','Inverter · KiCad production envelope',board(),GREEN,'FR-4 + ENIG',
          'KiCad','Inverter assembly',origin=CARRIER_SOURCE,note='Includes all 5 fitted parts')
    m.add('Mask','T172 mask · aperture-free except J9191 and J9192',
          mask(),'BCDADA','PC FR clear 0.24',LASER,'LD-06')
    # Glass-filled PPS frame. Rear insert screws stop before the PCB.
    tray=union(block(-8.5,197.4,8.8,.1,199,85.6),
               block(-8.5,169.2,8.8,.1,198,10.6),
               block(-8.5,169.2,84.4,.1,198,85.6),
               block(-8.5,169.2,9.,-7.,198.,85.6))
    # Open vertical slots for preterminated tails and release of RC leads.
    tray=bore(tray,block(-9,176.4,8,-.6,185.1,23))
    for i,(y,z) in enumerate(POSTS,1):
        post=union(cyl(4.4,(-7.1,y,z),5.55*X),cyl(2.24,(-1.55,y,z),1.24*X))
        post=bore(post,cyl(2.5,(-7.5,y,z),4.95*X))
        tray=bore(tray,cyl(2.9,(-8.7,y,z),2.*X))
        # Separate the contacting surfaces of the carrier and mounting seat.
        post=bore(post,block(-7.2,y-4,z-4,-7,y+4,z+4))
        m.add('Post'+str(i),'Keyed shoulder · Ø2.24 pilot',post,BLACK,GF,TURN,'LD-07')
        m.add('C4Bolt'+str(i),'Recessed carrier screw',
              screw(2.5,V(-8.5,y,z),5.*X,head=4.5,h=1.4,hexsize=1.5),STEEL,
              SS,PURCHASE,'ISO 7380-1 M2.5 x 5')
        m.add('Bond'+str(i),'Rear retaining dot',ring(4.4,2.8,(-.04,y,z),.14*X),
              WHITE,'Dielectric PSA film 0.14',LASER,'PL-01')
    grip=block(-7,169.6,32,-5,174.2,77.5)
    for p in WIRING[:11]:
        y,z=terminal(p)
        tray=bore(tray,cyl(1.75,(-9,GRIP_Y,z),3*X))
        d=1.46 if p['Ref']=='W8' else 1.15
        grip=bore(grip,cyl(d,(-7.2,GRIP_Y,z),2.4*X))
    # Two wraps at the RC lands, independent of the signal exit.
    tail=block(-7,176.4,15.8,-1.63,185.1,18.2)
    tray=union(tray,block(-8.5,176,15.8,-7,185.5,18.2))
    for p in WIRING[11:]:
        y,z=terminal(p)
        tail=bore(tail,cyl(1.15,(-2.32,y,15.5),3.*Z))
    tongue=block(-14.,185.,19.,-8.5,198.,76.)
    for i,z in enumerate((24.,71.),1):
        p=V(-18.,198.,z)
        tongue=union(tongue,block(-22.,195.,z-4.,-13.,198.,z+4.))
        tongue=bore(tongue,cs(2.90,5.60,p+.01*Y,-3.20*Y))
        m.add('CarrierBolt'+str(i),'Board seat to rear post',
              screw(2.5,p-.08*Y,-8.*Y,flat=True,head=5.,hexsize=1.50),
              STEEL,SS,PURCHASE,'DIN 7991 M2.5 x 8')
    tray=union(tray,tongue)
    m.add('RearFrame','Dielectric perimeter capture',tray,BLUE,GF,CUT,'LD-08')
    m.add('SignalGrip','Eleven tails · isolated comb',grip,BLACK,'VMQ 60A',CUT,'LD-09')
    m.add('RemoteGrip','Independent RC clamp',tail,SKIRT,'VMQ 60A',CUT,'LD-10')
    return m

if __name__=='__main__':
    from interlocks import guards
    a=carrier()
    a.check()
    print('Switch conflicts',list(a.collisions(guards())))
    print('Rail conflicts',list(a.collisions(station(True))))
