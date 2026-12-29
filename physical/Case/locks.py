"""Inward-retracting carrying locks. All heads remain with the cassette."""
from datum import *

LOCK_Y=(12.,119.50,235.50,343.)
AXIS_Z=110.50
POST_INSIDE=19.5
POST_OUTSIDE=3.5
POST_LO=SHELF+1.
WALL_BORE=8.50
HEAD=8.0
MOUTH=4.60
SEAT_Z=AXIS_Z-.5*(WALL_BORE-HEAD)
LIMIT_X=15.96
RELEASE=3.10


def stations():
    for side in range(2):
        for j,y in enumerate(LOCK_Y):
            turn=1.-2.*side
            yield str(side)+str(j),Frame(V(L*side,y,0.),turn*X,turn*Y,Z),j in (0,3)


def panel_bore():
    return cyl(WALL_BORE,(-.10,0.,SEAT_Z),1.50*X)


def bush():
    return ring(13.00,WALL_BORE,(METAL,0.,SEAT_Z),1.20*X)


def reverse(stroke=0.):
    assert 0<=stroke<=RELEASE
    p=V(0.,0.,AXIS_Z)
    screw=union(cone(MOUTH,HEAD,p+.10*X,1.10*X),
                cyl(HEAD,p+1.20*X,1.20*X),cyl(10.,p+2.40*X,1.20*X),
                cyl(3.30,p+3.60*X,5.95*X),cyl(5.,p+9.55*X,4.95*X))
    socket=regular(3.,p,2.60*X)
    return shift(bore(screw,socket),stroke*X)


def peg():
    return cyl(1.40,(8.50,2.48,102.50),20.30*Z)


def inhibit():
    return cyl(2.40,(LIMIT_X,0.,106.80),17.*Z)


def lid_axis():
    return V(6.50,-3.20,H)


def lid_hole():
    return cs(2.90,5.80,lid_axis()+.02*Z,-1.70*Z)


def closure(withdraw=0.):
    p=lid_axis()-.05*Z
    drive=screw(2.50,p,-9.0*Z,flat=True,head=5.,hexsize=1.5)
    drive=bore(drive,ring(2.60,1.85,V(p.x,p.y,119.10),4.30*Z))
    return shift(drive,withdraw*Z)


def keeper():
    p=lid_axis()
    stem=ring(5.20,4.50,p-1.75*Z,.55*Z)
    capture=ring(5.20,2.03,p-2.00*Z,.25*Z)
    return union(stem,capture)


def receiver(end):
    block0=block(POST_OUTSIDE,-7.5,POST_LO,POST_INSIDE,7.5,H-METAL-.05)
    p=V(0.,0.,AXIS_Z)
    holes=[cyl(10.45,p+3.40*X,3.60*X),cyl(5.,p+6.9*X,11.35*X),
           cyl(1.40,(8.50,2.48,102.50),21.55*Z),
           cyl(2.90,(LIMIT_X,0.,105.90),18.2*Z)]
    if end:
        c=lid_axis()
        holes.extend([cyl(5.55,c-.9*Z,-1.45*Z),cyl(2.95,c-.95*Z,-4.85*Z),
                      cyl(2.50,c-5.70*Z,-3.70*Z)])
    return bore(block0,*holes)


def positions(model,skin,stage):
    """Stage 'Base', 'Roof' or 'Shelf'. Rear and front corner blocks match."""
    bores=[]
    for ref,frame,end in stations():
        def put(item,label,s,color,stock,process,name,**other):
            return model.add(item+ref,label,frame.apply(s),color,stock,process,name,**other)
        if stage=='Base':
            bores.append(frame.apply(panel_bore()))
            put('Ring','Sidewall • thrust collar',bush(),AL,CASE,LASER,'CK-Boss')
        elif stage=='Roof':
            put('Inhibit','Carry lock • positive inhibit rod',inhibit(),AL,'5052',TURN,'CK-Interlock',
                note='Inside weld before finish. Blocks tray screw withdrawal.')
            if end:
                bores.append(frame.apply(lid_hole()))
                put('LidBolt','Top cover • captive M2.5',closure(),STEEL,SS,TURN,'CK-Roof-screw',
                    role='cover bolt',note='Release 3.60. Hex 1.50.')
                put('Trap','Top cover • swaged keeper',keeper(),STEEL,'301 spring',TURN,'CK-Roof-clip')
        else:
            assert stage=='Shelf'
            put('Dock','Carry lock • transfer block',receiver(end),INK,'6061-T6',CUT,
                'CK-Corner' if end else 'CK-Spine')
            put('Barrel','Carry lock • retract inward',reverse(),STEEL,'17-4 H1150',TURN,'CK-Lock-M5',
                note='M5 × 0.50. Hex 3. Inward to retract. Outward to secure.',role='carry screw')
            put('Pin','Carry lock • travel stop',peg(),STEEL,'17-4 H1150',TURN,'CK-Stop-dowel')
    return bore(skin,*bores)


def trial(end):
    m=Model('Locks')
    panel=bore(block(0.,-10.,98.,1.20,10.,123.8),panel_bore())
    cover=block(-.1,-10.,123.8,22.,10.,125.)
    m.add('Wall','Wall',panel)
    m.add('Seat','Bearing ring',bush())
    m.add('Transfer','Transfer block',receiver(end))
    m.add('Peg','Thread stop',peg())
    retract=Model('Released')
    retract.add('Bolt','Barrel retracted',reverse(RELEASE))
    assert not list(m.collisions(retract))
    assert intersection(reverse(RELEASE),inhibit())>5.
    m.add('Bolt','Carry bolt',reverse())
    m.add('Lock','Blocking rod',inhibit())
    if end:
        cover=bore(cover,lid_hole())
        m.add('Cap','Roof seal',keeper())
        up=Model('Loose')
        up.add('Loose','Loosened',closure(3.60))
        assert not list(m.collisions(up))
        assert intersection(keeper(),closure(4.10))>.05
        m.add('Screw','Roof fastener',closure())
    m.add('Roof','Skin',cover)
    assert not m.strict()
    assert m.check()==([],[])


if __name__=='__main__':
    trial(True)
    trial(False)
