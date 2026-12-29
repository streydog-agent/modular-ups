"""One stripped jacket window. Green core unbroken through the tee."""
from branch import *
from leads import Run,wire,unit,bare
from cord import MATERIAL,GRADE,DATA
from math import atan,asin

CORE_D=3.90
STRAND_D=2.36
SADDLE='Panduit GRCB15 pp5, 40, 68'
STOCK='Southwire 550396 12/3 SJEOOW'
FRAME_WIRE='12 AWG Cu green/yellow · unselected Class C'
CIRC={'L':BLACK,'N':WHITE,'PE':GREEN}
EARTH_X=(CX-13.45,CX+13.45)
PE_FRONT=64.15
PE_UPPER=73.6
PE_TURN=91.4
PEY=84.90
ENTRY_OD=JACKET
LAND=12.5
STEP=2.32

def split(c,net):
    # Clock the triad, allowing the pair to separate by local lift.
    p=GRIPS[c]
    y,z=(STEP,0.) if net=='PE' else (-STEP/2,(1 if net=='L' else -1)*STEP*sqrt(.75))
    a=V(0,y,z)
    if c:
        a=App.Rotation(X,-30.).multVec(a)
    return V(GRIP_STRIP,p.y,p.z)+a

def case_mouth(n):
    return Run(GRIPS[n],-X).leg(CLAMP_X-GRIP_STRIP)

def wire_data(n,side):
    x=POLE[side]
    p=split(n,side)
    return x,p,Run(p,-X)

def feed(side):
    x,p,a=wire_data(0,side)
    max_y=191.65
    r,s=13.,13.5
    z=p.z-PORT
    # The oblique entry keeps the layer above the outgoing conductor in
    # the same tiny end bay, without crossing the arc shield.
    lo,hi=0.,.75
    for _ in range(50):
        b=(lo+hi)/2
        length=((z-s*(1+sin(b)))/cos(b)-r)
        y=p.y+(r+length)*sin(b)+s*(1-cos(b))
        if y<max_y:
            lo=b
        else:
            hi=b
    a.leg(p.x-x-r).turn(V(0,sin(b),-cos(b)),r).leg(length).turn(-Y,s)
    return a.to(V(x,CY+42.5-LAND,PORT))

def drop(side):
    x,p,a=wire_data(1,side)
    y=196.25
    r=13.5
    b=.19 if side=='L' else .25
    reach=(y-p.y-r*sin(b)-r*(1-cos(b)))/sin(b)
    a.leg(p.x-x-r).turn(V(0,sin(b),-cos(b)),r).leg(reach).turn(-Z,r)
    a.leg(a.pos.z-WIREZ-r).turn(-Y,r)
    a.to(V(x,66.3+r,WIREZ)).turn(Z,r).leg(PORT-WIREZ-2*r).turn(Y,r)
    return a.to(V(x,CY-42.5+LAND,PORT))

def down_pe(n):
    p=split(n,'PE')
    x=EARTH_X[n]
    a=Run(p,-X)
    r=12.4
    if n==0:
        # Long core enters from the back. The large arcs ease the fan-out.
        da=.16
        t=V(-cos(da),sin(da),0)
        first=25.
        span=(p.x-x-r-2*first*sin(da))/cos(da)
        a.turn(t,first).leg(span).turn(-X,first)
        target=190.65
        b=.20
        length=(target-a.pos.y-r*sin(b)-r*(1-cos(b)))/sin(b)
        a.turn(V(0,sin(b),-cos(b)),r).leg(length).turn(-Z,r)
    else:
        a.leg(p.x-x-r).turn(-Z,r)
    a.leg(a.pos.z-WIREZ-r).turn(-Y,r)
    a.to(V(x,PE_FRONT+r,WIREZ)).turn(Z,r)
    a.to(V(x,PE_FRONT,PE_UPPER-r)).turn(Y,r)
    return a.to(V(x,PE_TURN,PE_UPPER))

def through_pe():
    a=down_pe(0)
    a.turn(-Y,(EARTH_X[1]-EARTH_X[0])/2,X)
    return a.append(down_pe(1).reverse())

def paths():
    m=Model('AC window',AC)
    for n,kind in enumerate(('OEM','LOAD')):
        wire(m,'Sleeve'+str(n+1),kind+' L/N/PE',case_mouth(n),ENTRY_OD,
             BLACK if not n else SKIRT,MATERIAL,DATA,GRADE,role='tail')
        for side in ('L','N'):
            name=kind+'_'+side
            a=feed(side) if not n else drop(side)
            wire(m,name,name,a,CORE_D,CIRC[side],'insulated Cu',STOCK,
                 'Included with '+GRADE,role='core')
            bare(m,name,a.pos,-a.tangent,LAND,STRAND_D,CORE_D)
    wire(m,'W90001','Permanent protective conductor',through_pe(),CORE_D,GREEN,
         'insulated Cu',STOCK,'Included with '+GRADE,role='earth')
    bare(m,'W90001',V(EARTH_X[0],PEY-6.,PE_UPPER),Y,12.,STRAND_D,CORE_D)
    return m

if __name__=='__main__':
    group=paths()
    for name,p in group.items.items():
        print(name,mm(p.native.length),mm(p.native.minimum),vec(bounds(p.shape)))
    group.check()
    print('Breaker overlap',list(group.collisions(popup(Model('Branch')))))
