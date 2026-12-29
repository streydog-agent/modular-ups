"""Covered J9302 park. A pinned stainless split collar captures the nose."""
from plug_lock import *
from branch import X1

W=SOCKET_FRAME[3]
U=V(X-W*W.dot(X)).normalize()
D=W.cross(U) # approximately down
FRAME=(SOCKET_P,U,D,W)
OUT='Socket parking'
CY=20.30
AXIS=V(0,CY,0)
ZSTART=27.15
ZEND=32.25
Z0=30.4
LATCH_Y=-23.
BAND_D=39.2
LINER_D=37.2
BUSH_D=35.45
TRAVEL=120.
SWING='collar'

def loc(x,y,z):
    return transform_point((x,y,z),FRAME)

def section(a,positive):
    sign=1 if positive else -1
    return bore(a,block(0,-32,15,-sign*32,32,60))

def collar(m,opening):
    # Positive retention by the rear shoulder and closed face, with
    # flexible linings to avoid fretting the industrial connector.
    outer=ring(BAND_D,LINER_D,ZSTART*Z,(ZEND-ZSTART)*Z)
    cushion=ring(LINER_D,BUSH_D,(ZSTART+.1)*Z,(ZEND-ZSTART-.2)*Z)
    plug=V(4.,LATCH_Y,Z0)
    pin=cyl(3.5,AXIS+27.20*Z,4.48*Z)
    hinge_col=block(-3.,18.32,27.1,3.,22.25,31.80)
    for name,positive in [('Fixed',False),('Leaf',True)]:
        role=SWING if positive else ''
        clip=section(outer,positive)
        seat=bore(section(cushion,positive),hinge_col)
        direction=1. if positive else -1.
        ear=lever_plate(0.,-26.1,27.2,direction*4.,8.,6.4,.8,X) if positive else (
            lever_plate(-5.25,-26.1,27.2,5.25,8.,6.4,.8,X))
        ear=bore(ear,cyl(BAND_D,O,36*Z))
        ear=union(ear,block(0.,-21.,27.2,direction*4.,-18.8,33.6))
        ear=bore(ear,cyl(LINER_D,O,36*Z))
        if positive:
            ear=bore(ear,cyl(2.85,plug+.1*X,-4.5*X))
        else:
            ear=bore(ear,cyl(2.5,plug+.1*X,-10.*X))
        # The leaf and its lugs are welded as a subassembly.
        band=union(clip,ear)
        band=bore(band,hinge_col)
        starts=[(28.65,1.58)] if positive else [(27.20,1.35),(30.33,1.35)]
        for z,h in starts:
            b=cyl(3.50,AXIS+z*Z,h*Z)
            tang=block(direction*.65,18.25,z,direction*3.7,20.35,z+h)
            b=union(b,tang)
            b=bore(b,cyl(1.57,AXIS+(z-.1)*Z,(h+.2)*Z),cyl(LINER_D,O,36.*Z))
            band=union(band,b)
        m.add('Collar'+name,'Rolled collar with hinge and latch',band,
              STEEL,SS,CUT,'LD-52'+name[0],role=role,
              note='1.0 band, R18.6 inner, trim and jig-weld lugs')
        m.add('Collar'+name+'Liner','Elastomer saddle',seat,BLACK,'VMQ FR 55A',
              CUT,'LD-53',role=role)
    pin=cyl(1.55,AXIS+27.20*Z,4.48*Z)
    m.add('CollarPin','Headed hinge pin',pin,TIN,SS,TURN,'LD-54',
          note='Stake fixed ends flush after fitting the leaf')
    d=plug+(4.40*X if opening else O)
    bolt=screw(2.5,d,-8*X,head=4.5,h=2.5,hexsize=2.)
    bolt=bore(bolt,ring(3.1,1.80,d,-5.*X))
    m.add('CollarScrew','Captive shoulder screw',bolt,
          TIN,'17-4 PH H1150',TURN,'LD-54B',role=SWING,note='M2.5 × 8 AF2')
    sleeve=ring(2.85,2.0,plug,-.60*X)
    c=V(0,LATCH_Y,Z0)
    halves=combine(*[bore(sleeve,block(3.,c.y-2.,Z0,4.1,c.y+2.,Z0+s*2.))
                       for s in (-1.,1.)])
    m.add('CollarSleeve','Split thread stop',halves,STEEL,SS,CUT,'LD-54C',role=SWING,
          note='Matched pair, stake flush around relieved shank')

def cap(m):
    # Disc never contacts the apertures. The seated connector withdraws
    # across the blank parallel to the face after the split band is open.
    face=53.40
    plate=cyl(28.4,face*Z,1.50*Z)
    for alpha in (180.,216.):
        a=block(-19.40,-2.4,face,-11.5,2.4,face+1.50)
        rib=block(-19.40,-2.4,ZEND,-18.25,2.4,face)
        a=union(a,rib)
        a.rotate(O,Z,alpha)
        plate=union(plate,a)
    m.add('OutputBlank','Protected 5-15R face',plate,STEEL,SS,CUT,'LD-55',role=SWING,
          note='Two flush-welded ribs retained at the moving band')
    m.add('OutputPad','Insulating face pad',cyl(28.0,(face-.24)*Z,.24*Z),BLACK,
          'FR polycarbonate',LASER,'LD-57',role=SWING,note='Bond on inner face of metal disk')
    # Through the flat inside surface of the outer wall, no hole into
    # the branch enclosure. Short jig weld after fixturing.
    area=block(-25.,-6.75,27.9,-16.8,6.75,31.65)
    rear=bore(area,cyl(BAND_D,O,40.*Z))
    body=orient(rear,*FRAME)
    return bore(body,block(X1-10.,59,0.,X1,201.,80.))

def cradle(swing=0.,release=False):
    assert 0.<=swing<=TRAVEL and (not swing or release)
    m=Model('Covered outlet',OUT)
    collar(m,release)
    anchor=cap(m)
    if swing:
        for p in m.items.values():
            if p.role==SWING:
                p.shape.rotate(AXIS,Z,swing)
    group=Model('Socket park').merge(m,basis=FRAME)
    group.add('OutletLand','Collar welding saddle',anchor,STEEL,SS,CUT,'LD-56')
    return group

if __name__=='__main__':
    from branch_fit import branch
    from outlet import face,oem
    from earth import earth
    branchkit=branch().merge(stowed()).merge(earth(True))
    branchkit.merge(keeper(True)).merge(parkwell()).merge(face()).merge(oem())
    a=cradle()
    print('Axes',vec(U),vec(D),vec(W))
    a.check()
    print('Deep',deep(a))
    print('Cold',list(a.collisions(branchkit)))
    print('Open',list(Model('Released').merge(a,v=BRANCH_MOVE).collisions(deployed())))
