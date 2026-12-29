"""ABB SU202M-C6 occupied external gauge, rail and cable entry seats.

The 111 mm dimension includes the terminal shields. They are kept separate
from the 85 mm body. The width and depth include the linked moving lever.
"""
from loadkit import *
from cord import inlet_home,outlet_home,CLAMP_X,BRANCH_MOVE,JACKET

BRANCH='Branch breaker'
RET='Breaker enclosure'
AC='AC conductors'
EARTH='Permanent PE'
X0,X1=-403.45,-364.85
Y0,Y1=59.55,200.30
Z0,Z1=.50,86.40
T=.80
LINER=.35
CX,CY=(X0+X1)/2,129.25
DIN=14.40
Q='QF90001'
QDAT='ABB SU200 M p7 2CDC022007F0014'
GRIPS=(inlet_home().pos,outlet_home().pos)
POLE={'L':CX-8.75,'N':CX+8.75}
# Terminal throat, dress and driver dimensions are qualification gauges.
PORT=DIN+20.
WIREZ=4.20
INSIDE_Z=Z0+T+LINER
GRIP_STRIP=-356.80
FL='AISI 304 2B'
HUB='IEC 60715 TH35-7.5'
FER='ABB 2CDS272337R0064'

def Qadd(m,name,label,shape,color,material='ABB body',**kw):
    m.add(Q+name,label,shape,color,material,PURCHASE,'Included with '+Q,origin=QDAT,**kw)

def body():
    m=Model(Q,BRANCH)
    for kind,x in POLE.items():
        face=WHITE if kind=='L' else 'D8DFE1'
        half=8.75
        near,far=x-half,x+half
        # Rail clearance between the two rear mouldings. The DIN retaining
        # clip projects 6.9 behind datum and captures the rolled foot.
        core=lever_plate(near,CY-42.5,DIN,17.5,85.,49.5,1.6,X)
        ridge=lever_plate(near+.25,CY-22.5,DIN+48.,17.,45.,9.,.9,X)
        core=union(core,ridge)
        rear=block(near+.1,CY-42.,DIN-6.9,far-.1,CY-17.8,DIN+.25)
        shoulder=block(near+.1,CY+17.8,DIN-4.5,far-.1,CY+38.,DIN+.25)
        core=union(core,rear,shoulder)
        for sign,number in [(1,'1' if kind=='L' else '3'),(-1,'2' if kind=='L' else '4')]:
            # Unoccupied busbar channels are retained in the gauge.
            at=CY+sign*42.5
            entry=block(x-3.9,at-15*sign,PORT-4.,x+3.9,at+.1*sign,PORT+4.)
            bus=block(x-3.8,at-12*sign,DIN+10,x+3.8,at+.1*sign,DIN+14.05)
            p=V(x,CY+sign*34.2,DIN+49.5)
            core=bore(core,entry,bus,cyl(8.6,p+.2*Z,-8*Z))
            fast=cyl(8.1,p-7.8*Z,5.6*Z)
            fast=bore(fast,block(x-.55,p.y-3.2,p.z-3.5,x+.55,p.y+3.2,p.z),
                      block(x-3.2,p.y-.55,p.z-3.5,x+3.2,p.y+.55,p.z))
            Qadd(m,'_T'+number,'Pole '+number+' · PZ2',fast,TIN,'ABB terminal')
            shroud=lever_plate(near+.4,at,DIN+1.5,16.7,13*sign,46.2,2.75,X)
            # Recessed centre of the insulating arc shield.
            shroud=bore(shroud,block(x-6.6,at-.1*sign,DIN+7,
                                     x+6.6,at+13.2*sign,DIN+43.6))
            Qadd(m,'_Shield'+number,'Insulating terminal shield',shroud,face)
        core=bore(core,block(x-6.2,CY-10,DIN+54,x+6.2,CY+10,DIN+57.25))
        if kind=='L':
            m.add(Q,'SU202M-C6 · 2P common trip',core,face,'ABB body',PURCHASE,
                  '2CDS272337R0064',origin=QDAT,note='1/3 OEM, 2/4 protected. Neutral approval open')
        else:
            Qadd(m,'_N','Second pole · paired neutral',core,face)
        Qadd(m,'_Flag'+kind,'Position flag',block(x-7.7,CY+11.,DIN+57.,
                 x+7.7,CY+13.,DIN+57.18),GREEN)
        Qadd(m,'_Mark'+kind,'SU202M-C6 marking',block(x-7.7,CY+14.,DIN+57.,
                 x+7.7,CY+20.5,DIN+57.12),SKIRT)
    # Both handles are tied. The raised face is kept below the service
    # shutter. The outermost moving point reaches 69 above the DIN datum.
    handle=lever_plate(CX-17.35,CY-9.5,DIN+63.,34.7,10.,6.,1.8,X)
    for x in POLE.values():
        arm=prism([(x-5.,CY-5.,DIN+54.),(x-5.,CY+5.,DIN+54.),
                   (x-5.,CY+.25,DIN+64.),(x-5.,CY-8.5,DIN+64.)],10*X)
        handle=union(handle,arm)
    Qadd(m,'_Handle','Common operator · off',handle,BLACK,role='trip')
    return m

def rail():
    m=Model('DIN',RET)
    # 35×7.5 top-hat, 1 mm steel, commercial roll-formed section.
    n=CX-18.05
    z=DIN-7.5
    foot=block(n,CY-13.5,z,n+36.1,CY+13.5,z+1.)
    for s in (-1,1):
        edge=block(n,CY+s*12.5,z+.8,n+36.1,CY+s*13.5,DIN)
        lip=block(n,CY+s*12.5,DIN-1.,n+36.1,CY+s*17.5,DIN)
        foot=union(foot,edge,lip)
        p=V(CX,CY+s*8.,z+1.)
        foot=bore(foot,cyl(3.3,p+.2*Z,-1.5*Z))
        base=V(CX,p.y,Z0+T)
        m.add('DINPost'+str(s),'Riser · M3, bond to tub',
            ring(8.,3.,base,(z-Z0-T)*Z),STEEL,SS,TURN,'LD-14')
        m.add('DINBolt'+str(s),'Rail clamp M3',screw(3.,p,-6.*Z,head=5.7,
              h=1.65,hexsize=2.),TIN,SS,PURCHASE,'ISO 7380-1 M3 x 6')
    m.add('Rail','TH35-7.5 · 36.1 cut between ends',foot,STEEL,
          'zinc plated steel 1.0','saw + finish',HUB)
    return m

def popup(m):
    m.merge(body())
    m.merge(rail())
    return m

if __name__=='__main__':
    m=popup(Model('Branch'))
    m.check()
