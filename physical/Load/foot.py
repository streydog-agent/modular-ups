"""Fold-away bench support on the right wall of QF. All dimensions finished."""
from branch_shell import *

P=V(-361.00,129.,2.45)
ANGLE=78.
REACH=64.
WIDTH=6.6
TOP=6.25
BOTTOM=P.z
PT=16.
D=V(sin(radians(ANGLE)),cos(radians(ANGLE)),0.)
LOCK='Shoe arm'
HINGE='Foot pivot'

def foot(swing=0.):
    assert 0<=swing<=ANGLE
    m=Model(LOCK)
    # Turn away from the wall. The welded fixed ear sits above the arm.
    knuckle=lever_plate(X1,P.y-3.50,TOP+.10,7.45,7.,4.10,1.)
    knuckle=bore(knuckle,cyl(3.,P-Z,11*Z))
    m.add('FootEar','Weld-on knuckle, M3 tapped',knuckle,STEEL,SS,CUT,'LD-106')
    shaft=union(cyl(5.8,P-.95*Z,.95*Z),cyl(3.0,P,7.8*Z))
    shaft=bore(shaft,regular(1.50,P-.96*Z,1.35*Z))
    m.add('FootPin','M3 fine shoulder spindle',shaft,TIN,SS,TURN,'LD-107',
          note='M3x.35 after 3.90 shoulder. Install from below, stake')
    arm=lever_plate(P.x-WIDTH*.50,P.y-WIDTH*.50,BOTTOM,WIDTH,REACH+WIDTH,TOP-BOTTOM,3.24)
    arm=bore(arm,cyl(3.15,P-.10*Z,5.*Z))
    arm=union(arm,cyl(6.3,P+REACH*Y,1.10*-Z))
    m.add('Support','Swinging stabilizer foot',arm,AL,'6061-T6',CUT,'LD-108',
          role='swing',note='Hard anodized. Field assembly occurs while both tools hold QF.')
    m.add('SupportPad','High friction heel',cyl(6.2,P+REACH*Y-1.1*Z,-.85*Z),
          BLACK,'VMQ FR 65A',CUT,'LD-109',role='swing')
    # A fitted friction stack gives resistance to unintended return. Stops
    # are in the folded and open sectors. Establish torque after cycling.
    m.add('DragDisc','Fitted thrust friction disc',ring(6.0,3.05,V(P.x,P.y,TOP),.10*Z),
          SKIRT,'Friction laminate',CUT,'LD-110')
    for name,c in [('Folded',P+28.*Y),('Open',P+10.*D)]:
        if name=='Folded':
            stop=block(X1,c.y-2.,2.7,P.x-WIDTH*.50,c.y+2.,6.1)
        else:
            n=V(D.y,-D.x,0.)
            a=P+2.50*D+WIDTH*.5*n
            b=P+3.40*D+WIDTH*.5*n
            stop=prism([V(X1,P.y-6.4,2.65),V(b.x,P.y-6.4,2.65),
                        V(b.x,b.y,2.65),V(a.x,a.y,2.65),V(X1,a.y+(X1-a.x)*D.y/D.x,2.65)],3.30*Z)
            stop=bore(stop,cyl(7.3,P-.01*Z,4.*Z))
        m.add('Stop'+name,'Rotation stop',stop,STEEL,SS,CUT,
              'LD-111'+name[0],note='Weld to apron, dress in final jig')
    for p in m.items.values():
        if p.role=='swing':
            p.shape.rotate(P,Z,-swing)
    return m

if __name__=='__main__':
    import collar as c
    from branch_fit import branch
    q=branch().merge(c.parkwell())
    full=Model('Stow').merge(q).merge(c.cradle()).merge(c.stowed()).merge(c.keeper(True))
    m=foot()
    print('Deep',deep(m))
    print('Stow hits',list(m.collisions(full)))
    print('Self',list(m.collisions()))
    for i in range(0,121,10):
        a=c.cradle(i,True)
        assert not list(m.collisions(a)),(i,list(m.collisions(a)))
    for i in range(0,79,3):
        a=foot(i)
        errors=list(a.collisions())+list(a.collisions(q))+list(a.collisions(c.cradle()))
        assert not errors,(i,errors)
    print('Bench centre',vec(P+REACH*D))
