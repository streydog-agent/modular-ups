"""Short runs to the C4 board and dry interlocks. All coordinates in S01."""
from feed import *
from carrier import GRIP_Y,WIRING,terminal
from keyswitch import exitwire,STRIP
from dock import ports

# All assignments reconciled against the committed inverter harness schedule.
LEDGER=read(BOARD/'Harness.csv')
CIRCUIT={int(r['To'][1:-2]):r for r in LEDGER if r['To'].startswith('W') and
         r['To'][1:-2].isdigit() and int(r['To'][1:-2])<=13}
HUE={1:'Black',2:'White',3:'Blue',4:'Orange',5:'Black',6:'Blue',7:'White',
     8:'Yellow',9:'Black',10:'Black',11:'Red',12:'Violet',13:'White'}
PALETTE={'Black':BLACK,'White':WHITE,'Blue':BLUE,'Orange':'D55525',
         'Red':RED,'Violet':'8451A2','Yellow':'ECD04B'}
R24=7.1
R20=8.8
PX=-1.59
CLAMP=6.50

def toe(i):
    y,z=terminal(WIRING[i-1])
    r=1.1 if i==8 else .80
    metal=NOMINAL[20 if i==8 else 24][2]
    edge=1.53 if i==8 else 1.38
    start=V(PX-metal/2-.09,y+edge,z)
    return Run(start,-Y).leg(start.y-GRIP_Y-r).turn(-X,r).leg(.22)

def stem(i):
    return Run(toe(i).pos,-X).to(V(-10.,GRIP_Y,terminal(WIRING[i-1])[1]))

def contact(q):
    if q.startswith('JINV1.'):
        # 2.20 in the turned sleeve, 0.50 before the insulation step.
        strip,buried=2.7,2.20
    else:
        strip,buried=2.7,6.50
    return Run(ENTRY[q]+buried*X,-X),strip

def U(a,b,x,r):
    """Connect two parallel -X exits with a tangent U in their common plane."""
    a=along(a,x)
    b=along(b,x)
    d=b.pos-a.pos
    assert d.Length>=2*r-.000001
    a.turn(unit(d),r).leg(max(0.,d.Length-2*r)).turn(X,r)
    return a.append(b.reverse())

def interlock(x=-24.70,theta=.32):
    b=exitwire('S90007',11).leg(.2).turn(X*cos(theta)+Z*sin(theta),R20)
    b.turn(Z,R20).turn(-Y,R20)
    a,s=contact('J9106.S7')
    along(a,x+R20).turn(-Z,R20)
    a.leg(a.pos.z-b.pos.z-R20).turn(Y,R20).leg(2.)
    transition(a,(b.pos.x-a.pos.x)*X,R20)
    return a.to(b.pos).append(b.reverse()),s

def shared():
    a=exitwire('S90007',12).leg(.2)
    b=exitwire('S90008',11).leg(.2)
    d=b.pos-a.pos
    return a.turn(d,R20).leg(d.Length-2*R20).turn(-Y,R20).append(b.reverse())

def at_stop(n):
    _,p,t,_,_=next(u for u in ports() if u[0]==n)
    return Run(p-CLAMP*t,t).leg(CLAMP+3.8).turn(Y,R20)

def lock():
    b=exitwire('S90008',12).leg(.2).turn(-X,R20)
    a=at_stop(11)
    along(b,a.pos.x+R20).turn(-Y,R20)
    a.leg(147.-a.pos.y)
    transition(a,Z*(b.pos.z-a.pos.z),R20,55.)
    return b.to(a.pos).append(a.reverse())

def stop_tail():
    a=at_stop(12)
    a.leg(151.-a.pos.y).turn(Z,R20).leg(32.4-a.pos.z-R20).turn(Y,R20)
    a.leg(178.4-a.pos.y-R20).turn(X,R20)
    along(a,-33.3)
    b=stem(8)
    transition(a,Y*(b.pos.y-a.pos.y)+Z*(b.pos.z-a.pos.z),R20,65.)
    return a.to(b.pos).append(b.reverse())

def spur():
    a=Run(W5_END,-X+.097*Y).leg(10.).turn(-X,R24)
    along(a,-46.5).turn(Y,R24)
    a.leg(GRIP_Y-a.pos.y-R24).turn(X,R24)
    b=stem(5)
    offset(a,GRIP_Y,b.pos.z,R24)
    return a.to(b.pos).append(b.reverse())

def switches():
    m=Model('Interlocks','Stop chain')
    a,s=interlock()
    lead(m,'INTERLOCK','INTERLOCK',a,20,'Black','J9106.S7','S90007.11',s,STRIP,
         BLACK,'MICRO-FIT to ring lug')
    lead(m,'SEAT','SEAT',shared(),20,'Slate','S90007.12','S90008.11',STRIP,STRIP,
         '939493','Ring pair')
    lead(m,'LOCK','LOCK',lock(),20,'Orange','S90008.12','S9150.11',STRIP,CLAMP,
         PALETTE['Orange'],'Ring lug to ZBE102')
    small_lead(m,8,stop_tail(),CLAMP)
    small_lead(m,5,spur(),W5_STRIP)
    return m

def signal(i):
    row=CIRCUIT[i]
    a,strip=contact(row['From'])
    b=stem(i)
    if i<=4:
        along(a,-12.0)
        along(b,-12.0)
        offset(a,160.8,a.pos.z,R24)
        offset(b,175.4,b.pos.z,R24)
        a=U(a,b,-25.0,(a.pos-b.pos-X*(a.pos.x-b.pos.x)).Length/2.)
    else:
        turns={6:(26.10,20.12,7.27),7:(25.40,25.40,7.55),11:(21.20,25.60,7.),
               9:(22.69,16.58,6.95),10:(23.37,21.09,6.95)}
        x1,x2,r=turns[i]
        a=rounded([a.pos,V(-x1,a.pos.y,a.pos.z),V(-x2,b.pos.y,b.pos.z),b.start],r)
    return a,strip

def small_lead(m,i,a,strip):
    w=CIRCUIT[i]
    k=w['Net']
    awg=20 if i==8 else 24
    color=HUE[i]
    copper=toe(i)
    lead(m,k,k,a,awg,color,w['From'],w['To'],strip,0.,PALETTE[color],
         'INV contact to C4' if i not in (5,8) else 'Window or stop to C4')
    p=m.items[k]
    p.shape=union(p.shape,copper.solid(NOMINAL[awg][2]))
    assert len(p.shape.Solids)==1,k
    p.native.cut=(*a.cut[:6],copper.length,a.cut[7])
    p.native.append(copper.reverse())
    p.note=mm(a.length)+' mm finished. Insulate and grip behind first bend.'

def data(pins=(1,2,3,4,6,7,9,10,11)):
    m=Model('Signal cable','INV to carrier')
    for i in pins:
        a,strip=signal(i)
        small_lead(m,i,a,strip)
    return m

def joints():
    """Wet footprint per W pad plus clock cups and window lap. Section gauges."""
    m=Model('Termination','Control wiring')
    for i,row in enumerate(WIRING,1):
        y,z=terminal(row)
        rc=i>=12
        metal=NOMINAL[20 if i==8 else 24][2]
        p=V(PX,y,z)
        w=1.55 if i==8 else 1.15
        q=p-(.5*metal+.09)*X
        along_pad=Z if rc else Y
        if rc:
            # Avoid the root of the dogleg. The upper straight length
            # exceeds 1.5 mm before reaching the stripping shoulder.
            bead=block(PX-.31,y-.5*w,z-.19,PX,y+.5*w,z+1.30)
        if i==8:
            bead=block(PX-.31,y-.5,z-.5*w,PX,y+1.27,z+.5*w)
        elif not rc:
            bead=block(PX-.31,y-.24,z-.5*w,PX,y+1.27,z+.5*w)
        bead=bore(bead,cyl(metal,q-2.*along_pad,4.*along_pad))
        m.add('Solder'+str(i),row['Ref']+' wet land',bead,TIN,'SAC305','solder','LD-SOL')
    # Turned dry-contact clock tails are filled to the two-sided
    # electrical stop. No solder past the clearance to the jacket.
    for i in range(1,5):
        p=ENTRY['JINV1.C'+str(i)]
        bead=ring(1.35,NOMINAL[24][2],p,2.20*X)
        m.add('Cup'+str(i),'Clock solder cup',bead,TIN,'SAC305','solder','LD-SOL')
    # Unbroken return strands. Tapered offset clears both insulation
    # shoulders. Fully potted collar carries any load on the spur.
    a=spur()
    pool=block(-37.95,135.1,71.,-30.95,136.83,72.)
    pool=bore(pool,cyl(NOMINAL[10][2],SPLICE,-SPLICE_LEN*X),
              cyl(NOMINAL[24][2],a.start,10.*a.reaches[0].tangent))
    m.add('P2Lap','Window on unswitched DCN',pool,TIN,'SAC305','solder','LD-SOL')
    return m

if __name__=='__main__':
    from dock import populated
    from remote import rc
    m=data()
    print(m.check(),deep(m),flush=True)
    a=populated().merge(station(True)).merge(rc(0.)).merge(pairs(0.))
    for i in (1,2,3,4):
        a.add('Dock'+str(i),'Case bearing',bearings.head(bearings.LOCS['Dock'+str(i)]))
    print('Other',list(m.collisions(a)))
