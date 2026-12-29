"""Cold blind caps. Neither guard presents a locking tip to a live contact."""
from solid import *
import boot,keeper


TRAVEL=6.45
PATTERN=((77.80,-3.45),(100.40,3.40))


def retain(plug,release=0.):
    """Blind taps in the two outside rails, clear of both connector bores."""
    shell=plug.items['Shell']
    shell.shape=bore(shell.shape,*[cyl(1.60,(.05,y,z),-4.45*X) for y,z in PATTERN])
    return plug


def lead_cap():
    """Guard for the moving plug in plug axes. M1.6 shoulders stay with it."""
    m=Model('LeadGuard','Detached lead • guard')
    base=block(-.15,75.40,-17.90,TRAVEL,102.80,5.45)
    cuts=[block(-.30,77.65,-17.,4.,100.55,-6.00)]
    for y,z in boot.BATTERY:
        cuts.append(block(-.30,y-4.25,-4.48,4.60,y+4.25,4.48))
    for i,(y,z) in enumerate(PATTERN):
        p=V(TRAVEL,y,z)
        s=1 if i else -1
        cuts.extend((cyl(1.82,p+.05*X,-7.*X),cyl(3.14,p+.05*X,-1.20*X),
                     cyl(3.00,(3.65,y,z),.28*X),
                     block(3.65,y,z-1.10,3.93,y+3.*s,z+1.10)))
        pin=union(cyl(1.60,(-3.55,y,z),3.30*X),
                  cyl(1.22,(-.25,y,z),5.55*X),cyl(3.,(5.30,y,z),1.00*X))
        pin=bore(pin,block(5.73,y-1.55,z-.255,6.45,y+1.55,z+.255))
        m.add('CapScrew'+str(i),'Blind • captive M1.6 screw',pin,TIN,
              SS,TURN,'ST-Battery-blind',role='retained')
        clip=ring(2.90,1.30,(3.66,y,z),.24*X)
        clip=bore(clip,block(3.60,y,z-.43,4.,y+s*1.6,z+.43))
        m.add('CapRing'+str(i),'Blind • captive ring',clip,STEEL,
              '301 spring',LASER,'ST-Blind-ring',note='Stake outer edge after seating.')
    m.add('PlugCover','Jaw lead • insulating blind cap',bore(base,*cuts),
          AMBER,'PBT V-0','mould','ST-Battery-shield')
    return m


def station_cap(release=0.):
    """Fit a blind insert and close the open deck with the two short screws."""
    assert 0.<=release<=2.65
    m=Model('InletGuard','Station • closed inlet')
    # Two unconnected wells and a thermal recess, all bounded by solid walls.
    # No latch at the nose and no pin at either retention proof.
    block0=union(block(-6.5,75.6,-17.75,.15,102.60,5.15),
                 block(-12.15,75.75,-1.00,-6.1,80.0,3.20),
                 block(-12.15,98.7,-6.45,-6.1,102.55,2.50))
    cuts=[block(-11.40,99.40,-5.55,.30,102.05,1.85),
          cyl(3.0,(-11.35,77.80,1.20),11.70*X),
          block(-3.65,80.,-16.70,.25,98.20,-5.80)]
    for y,z in boot.BATTERY:
        cuts.append(block(-4.45,y-4.21,-4.30,.25,y+4.21,4.30))
    cap=orient(bore(block0,*cuts),*boot.BASIS)
    upper=union(roundrect(14.50,75.23,85.25,47.20,27.74,.9,.55),
                roundrect(17.15,75.52,84.55,44.55,27.16,1.2,.55),
                block(28.95,71.33,85.50,43.45,106.85,86.15))
    # Positive fingers down to the lock seats. Fixed guards remain on the
    # disconnected station only. Short screws do not touch either lever.
    ears=[]
    holes=[]
    for i,y in enumerate(keeper.EDGE):
        x=keeper.AXIS
        p=V(x,y,86.15)
        sign=1 if i else -1
        ears.extend((block(38.,y-1.93,82.20,43.45,y+1.93,85.65),
                     block(38.,y,84.90,43.45,y-2.8*sign,85.65)))
        holes.extend((cyl(2.20,p+.1*Z,-4.25*Z),cyl(3.58,p+.1*Z,-1.25*Z),
                      cyl(3.28,(x,y,84.80),.28*Z),
                      block(37.80,y-1.17,84.80,x,y+1.17,85.08)))
        screw=union(cyl(2.,(x,y,80.05),2.10*Z),cyl(1.34,(x,y,82.15),2.85*Z),
                    cyl(3.35,(x,y,85.0),1.0*Z))
        screw=bore(screw,block(x-2.,y-.32,85.35,x+2.,y+.32,86.20))
        clip=ring(3.15,1.44,(x,y,84.8),.20*Z)
        clip=bore(clip,block(x-2.,y-.57,84.71,x,y+.57,85.25))
        m.add('Seat'+str(i),'Inlet blind • M2 short captive',shift(screw,release*Z),TIN,
              SS,TURN,'ST-Inlet-lock',role='retained',note='Tip at Z80.05. Keep proof open.')
        m.add('SeatRing'+str(i),'Inlet blind • retainer',clip,STEEL,'301 spring',LASER,
              'ST-Inlet-ring',note='Stake after insertion.')
    complete=bore(union(cap,upper,*ears),*holes)
    assert len(complete.Solids)==1
    m.add('ColdShield','Station • disconnected guard',complete,ACCENT,GF,
          'mould','ST-Cold-shield',note='Gauged contacts. No boot proof.')
    return m


def plug(release=0.):
    return retain(boot.moving(release))
