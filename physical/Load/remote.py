"""Retained dry contact. Two continuous 24 AWG loops with a guarded XH exit."""
from feed import *
from carrier import WIRING,terminal

RC_OD=NOMINAL[24][1]
RC_METAL=NOMINAL[24][2]
SLOT_Y=198.92
RC_FRONT=-104.
RC_BACK=-228.
RC_CROWN=25.8756
RC_GROOVE=46.3756
SHELF_X=(-25.55,-27.35)
JST_CORE=2.1
JST_INSERT=.8
RC_TAILS=tuple(terminal(r) for r in WIRING[11:])

def launch(pin,travel):
    z=RC_Z+(1.25 if pin==1 else -1.25)
    s=Run((RC_X+JST_CORE+JST_INSERT,RC_Y,z),-X)
    s.leg(10+JST_CORE+JST_INSERT).turn(X,.5*(SLOT_Y-RC_Y),Y)
    return s.translated(-travel*X)

def into_card(pin):
    y,z=RC_TAILS[pin-1]
    start=V(-1.59-RC_METAL/2-.09,y,z+1.45)
    toe=Run(start,-Z).leg(1.70)
    transition(toe,V(-2.32-start.x,0,0),.75,45.)
    strip=toe.length
    toe.to(V(-2.32,y,13.6)).turn(-X,7.2)
    shelf=SHELF_X[pin-1]
    along(toe,shelf+7.2)
    toe.turn(Z,7.2)
    # Both U bends share their centres, so neighbouring radii differ
    # by exactly the connector pitch throughout both reversals.
    top=2*(RC_GROOVE-RC_CROWN)+launch(pin,0.).start.z
    toe.to(V(shelf,y,top-7.2)).turn(Y,7.2)
    toe.to(V(shelf,SLOT_Y-7.2,top)).turn(-X,7.2)
    return toe,strip

def loop(pin,travel):
    assert 0<=travel<=-OEM_MOVE.x
    a=launch(pin,travel)
    short,strip=into_card(pin)
    along(a,RC_FRONT-travel)
    a.turn(-X,RC_CROWN-a.pos.z,Z)
    along(a,RC_BACK-.5*travel)
    a.turn(X,RC_GROOVE-a.pos.z,Z)
    a.to(short.pos).append(short.reverse())
    return a,strip

def rc(travel):
    m=Model('Remote wires','Isolated remote')
    for pin in (1,2):
        key='RC'+str(pin)
        a,b=loop(pin,travel)
        ref='W'+str(11+pin)+'.1'
        # The last jacket bend stops at the rear grip, before the stripped
        # dogleg. Register the bare curved metal separately from insulation.
        first=a.reaches[-3]
        tail=Run(first.start,first.tangent)
        tail.reaches=a.reaches[-3:]
        tail.pos=a.pos
        tail.tangent=a.tangent
        assert abs(tail.length-b)<1e-5
        jacket=Run(a.start,a.reaches[0].tangent)
        jacket.reaches=a.reaches[:-3]
        jacket.pos=first.start
        jacket.tangent=first.tangent
        assert jacket.minimum>=7.19
        lead(m,key,key,jacket,24,'Violet' if pin==1 else 'White',
             'J402.'+str(pin),ref,JST_CORE,0.,'8451A2' if pin==1 else WHITE,
             'JST XH pp1–2 and W12–13')
        part=m.items[key]
        a.cut=(*jacket.cut[:6],b,jacket.cut[7])
        part.native=a
        part.shape=union(part.shape,tail.solid(RC_METAL))
        assert len(part.shape.Solids)==1
        part.note=mm(a.length)+' routed mm. Keep separate from clock and P2.'
    return m

def xh_lock():
    m=Model('XH lock','Isolated remote')
    # Fit over the two insulated wires before terminating the plug.
    # The broad lip catches the housing. A separate insert grips the wires.
    base=block(-315.35,176.5,12.,-311.65,193.,21.)
    rubber=block(-315.25,RC_Y-1.75,RC_Z-2.72,-311.70,RC_Y+1.75,RC_Z+2.72)
    base=bore(base,block(-315.46,RC_Y-1.75,RC_Z-2.72,-311.6,RC_Y+1.75,RC_Z+2.72))
    for z in (RC_Z-1.25,RC_Z+1.25):
        rubber=bore(rubber,cyl(RC_OD,(-316.,RC_Y,z),6.*X))
    for i,y in enumerate((185.9,190.5),1):
        q=V(-313.5,y,12.)
        base=bore(base,cyl(2.35,q-.1*Z,9.2*Z))
        m.add('RCLockBolt'+str(i),'M2 to lower cheek',screw(2.,q,12.*Z,h=2.,head=3.8,
              hexsize=1.50),STEEL,SS,PURCHASE,'ISO 4762 M2 x 12')
    m.add('RCLock','J402 blind backstop',base,SKIRT,GF,CUT,'LD-63')
    m.add('RCGrommet','Twin prethreaded jacket grip',rubber,BLACK,'VMQ 60A',CUT,'LD-64',
          note='Overmould into backstop. Verify relaxed diameter and trial pull.')
    return m

def guide():
    # Thin double-sided sleeve follows the shoe exteriors in the case
    # lane. Keep the entire rolling envelope open for both nested turns.
    m=Model('RC race','Isolated remote')
    x0,x1=-294.,-90.
    stock='FR PC 0.40'
    m.add('RCWall','Remote liner',block(x0,197.58,12.3,x1,197.98,60.45),SKIRT,stock,
          LASER,'LD-65')
    m.add('RCStrip','Remote cover',block(x0,199.86,12.3,x1,200.26,60.45),SKIRT,stock,
          LASER,'LD-65')
    for i,z in enumerate((12.3,59.57),1):
        m.add('RCWeb'+str(i),'Insulated edge spacer',block(x0,197.98,z,x1,199.86,z+.88),
              BLACK,'FR PC 0.88',LASER,'LD-66',
              note='Edge-weld continuous. Radius entrances. Inspect seam.')
    for i,x in enumerate((-261.75,-141.75),1):
        m.add('RCTape'+str(i),'Anchor film to outer shoe',
              block(x-6.75,197.50,12.55,x+6.75,197.58,47.70),
              WHITE,'dielectric adhesive 0.08',LASER,'LD-67')
    return m

if __name__=='__main__':
    from dock import populated
    from appliance_base import bed
    from outlet import face
    from cord import stowed,deployed
    from plug_lock import parkwell,keeper
    scene=populated().merge(station(True))
    for i in (1,2,3,4):
        scene.add('Dock'+str(i),'Case bearing',bearings.head(bearings.LOCS['Dock'+str(i)]))
    for t in (0.,196.):
        current=rc(t)
        print('RC',t,[(mm(p.native.length),p.native.cut[6]) for p in current.items.values()])
        print(deep(current),current.check())
        m=Model('Fit').merge(scene).merge(pairs(t)).merge(keeper(t==0),v=O if not t else OEM_MOVE)
        m.merge(oem(),v=-t*X).merge(bed(),v=-t*X).merge(face(t==0),v=-t*X)
        m.merge(stowed() if not t else deployed())
        if not t: m.merge(parkwell())
        print('Collisions',list(current.collisions(m)))
