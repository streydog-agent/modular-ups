"""Closed type 304 branch enclosure. Two L walls and a removable dead front."""
from branch import *
from metals import *
from bond import LUG_END,FEED_OD
from branch_leads import paths,GRIP_STRIP,CORE_D,EARTH_X

TOP=Z1-T
FLOOR=Z0+T
WIDTH=X1-X0
LENGTH=Y1-Y0
CORNERS=(V(X1,Y0),V(X0,Y1))
SCREWS=[V(x,y,Z1) for y in (65.5,164.5) for x in (X0+4.,X1-4.)]
WINDOW=(176.,72.2,198.3,84.1)
THROAT_X=X1
NECK_Y=160.55
NECK_FLOOR=67.00
NECK_TOP=86.30
CLAMP_XS=(-354.25,-348.25)
CLAMP_Z=71.15
BRACES=(76.,171.70)
HOOK_X=-401.35

def rim():
    a=block(X0,Y0,0,X1,Y1,T)
    edges=[e for e in a.Edges if abs(e.tangentAt(0).z)>.99 and
           min(hypot(e.CenterOfMass.x-p.x,e.CenterOfMass.y-p.y) for p in CORNERS)<.01]
    return a.makeFillet(S08.outside,edges)

def faces(m):
    s=Plate(S08,Z0*Z,X,Y,Z,rim())
    ready(m,'QFloor',s,'LD-17','Welded base',SHELL)
    for i,base in enumerate([V(X0,Y0,0),V(X1,Y1,0)]):
        u=1 if i==0 else -1
        # One long side and one short return. Other diagonal is welded.
        frame=(base,u*Y,Z,u*X)
        wall=Channel(0,stock=S08)
        wall.span(FLOOR,TOP,T,LENGTH,0,WIDTH)
        if i:
            a,b,c,d=WINDOW
            # The cable relief reaches a free edge, clear of the bend. The
            # separate gland sleeve interrupts the straight top seam locally.
            window=lever_plate(Y1-c,b,-.2,c-a,d-b,1.4,1.)
            wall.window(window)
            wall.drill('Earth lead','web',V(Y1-LUG_END.y,LUG_END.z,0.),Z,6.2)
        ready(m,'QSide'+str(i+1),wall,'LD-'+str(18+i),
              'Jacket feed side' if i else 'DIN side',SHELL,frame)
    lid=Plate(S08,V(0,0,Z1),X,-Y,-Z,
              orient(rim(),V(0,0,T),X,-Y,-Z))
    # Orient laser coordinates looking at the outside. Negative Y is
    # intentional, so the countersink is always on the marked face.
    for i,p in enumerate(SCREWS,1):
        lid.drill('Access cover',p.x,-p.y,2.7,4.5)
        counterfast(m,'QLidBolt'+str(i),p,-Z)
        boss=block(p.x-3.2,p.y-3.5,TOP-8,p.x+3.2,p.y+3.5,TOP)
        boss=bore(boss,cs(2.,3.2,p-.79*Z,-8.5*Z))
        m.add('QLug'+str(i),'Corner return tapped M2',boss,STEEL,SS,CUT,'LD-20')
    lid.window(lever_plate(CX-9.7,-CY-16.,-.2,19.4,32.,1.4,2.5))
    for i in (2,3):
        socket=bearings.LOCS['QF'+str(i)]
        lid.drill('Flush socket QF'+str(i),socket.x,-socket.y,8.5)
        m.add('QLidSocket'+str(i),'Closed button boss',bearings.head(socket),
              STEEL,SS,CUT,'LD-62-'+str(i),note='Continuous sealed joint, dress flush')
    for i,y in enumerate(BRACES,1):
        hole=lever_plate(HOOK_X,-y-1.30,-.2,4.00,2.60,1.50,.40)
        lid.window(hole)
        eye=lever_plate(HOOK_X-.75,y-2.05,83.20,5.50,4.10,2.40,.65)
        eye=bore(eye,lever_plate(HOOK_X,y-1.30,83.95,4.00,2.60,2.,.40))
        m.add('QLidEye'+str(i),'Blind brace pocket',eye,STEEL,SS,CUT,'LD-104',
              note='Laser seam to cover, leak and proof test, passivate')
    ready(m,'QLid',lid,'LD-21','Captive dead front',SHELL)

def lining(m):
    color='C3C8BF'
    stock='FR polycarbonate 0.35'
    base=lever_plate(X0+T+.15,Y0+T+.15,FLOOR,WIDTH-2*T-.3,LENGTH-2*T-.3,LINER,1.6)
    for s in (-1,1):
        base=bore(base,cyl(8.5,(CX,CY+s*8,FLOOR-.1),.7*Z))
    m.add('DINMat','Rail wiring liner',base,color,stock,LASER,'LD-22')
    for n,x in enumerate((X0+T,X1-T-LINER)):
        liner=block(x,Y0+T+1.75,FLOOR+LINER,x+LINER,Y1-T-1.75,TOP-.2)
        if n:
            a,b,c,d=WINDOW
            liner=bore(liner,lever_plate(x-.5,a-.25,b-.25,1.2,c-a+.5,d-b+.5,1.,X),
                 cyl(6.6,(x-.5,LUG_END.y,LUG_END.z),1.2*X))
        for y in (65.5,164.5):
            liner=bore(liner,block(x-.5,y-3.8,TOP-8.4,x+1.,y+3.8,TOP+.1))
        # Isolate external terminal areas. PE shelf attaches to bare ears.
        if not n:
            liner=bore(liner,block(x-.5,78.5,64.5,x+1.,90.4,TOP+.1))
        m.add('DINSide'+str(n+1),'Side insulation',liner,color,stock,LASER,'LD-'+str(n+23))
    for n,y in enumerate((Y0+T,Y1-T-LINER)):
        a=block(X0+T+1.75,y,FLOOR+LINER,X1-T-1.75,y+LINER,TOP-.2)
        if not n:
            for x in (-391.35,-377.6):
                a=bore(a,block(x-4.4,y-.1,59.2,x+4.4,y+.6,64.7))
        m.add('DINEnd'+str(n+1),'End insulation',a,color,stock,LASER,'LD-'+str(n+25))

def gland(m):
    # Fixed dual grip. A low-profile channel reacts rubber compression.
    up=Channel(NECK_TOP,up=-1,stock=S08)
    up.span(-CLAMP_X,-X1,NECK_Y,Y1,NECK_TOP-NECK_FLOOR,NECK_TOP-NECK_FLOOR)
    steel=block(X1,NECK_Y+T,NECK_FLOOR,CLAMP_X,Y1-T,NECK_FLOOR+T)
    m.add('QNeckBase','Grip shelf · welded to apron',steel,STEEL,SS,LASER,'LD-27')
    elast=block(GRIP_STRIP,NECK_Y+T,NECK_FLOOR+T,CLAMP_X,Y1-T,NECK_TOP-T)
    elast=elast.makeFillet(1.65,[e for e in elast.Edges if abs(e.tangentAt(0).x)>.99
                                  and e.CenterOfMass.z>85.])
    for p in GRIPS:
        elast=bore(elast,cyl(JACKET,p+.1*X,-12.*X))
    for n,x in enumerate(CLAMP_XS,1):
        p=V(x,NECK_Y+T,CLAMP_Z)
        q=V(x,Y1-T,CLAMP_Z)
        rod=union(cyl(4.,p,q-p),block(x-1.75,p.y,NECK_FLOOR+T,x+1.75,q.y,CLAMP_Z))
        elast=bore(elast,cyl(4.1,p-.1*Y,q-p+.2*Y),
                    block(x-1.8,p.y-.1,NECK_FLOOR+.5,x+1.8,q.y+.1,CLAMP_Z))
        for sign,tip in [(1,p),(-1,q)]:
            face=tip-sign*T*Y
            normal=sign*Y
            rod=bore(rod,cs(2.,3.2,tip-.01*normal,6.5*normal))
            counterfast(m,'QGripBolt'+str(n)+('F' if sign>0 else 'R'),face,normal)
            up.drill('Pressure tie','wall',V(face.y,-face.x,face.z),sign*X,2.7,4.5,post=True)
        m.add('QBrace'+str(n),'Welded M2 cross beam',rod,STEEL,SS,CUT,'LD-28')
    # Two cast halves fit under the channel and preserve both intact jackets.
    lower=bore(elast,block(X1-.1,NECK_Y,79.18,CLAMP_X+.1,Y1,NECK_TOP+.1))
    upper=bore(elast,block(X1-.1,NECK_Y,NECK_FLOOR,CLAMP_X+.1,Y1,79.18))
    m.add('QSaddle','Twin pressure shoe',lower,BLACK,'VMQ 65A',CUT,'LD-29')
    m.add('QAnvil','Twin crown insert',upper,BLACK,'VMQ 65A',CUT,'LD-30')
    ready(m,'QGrip',up,'LD-31','Thermally isolated gland cap',STEEL,(O,Y,-X,Z))

def shield(m,travel=0.):
    assert 0.<=travel<=28.
    # Guide lands are interrupted next to the two rear cover bosses.
    for side,sign in [('L',-1),('R',1)]:
        a=CX+sign*11.28
        run=[]
        for y0,y1 in [(111.5,160.4),(168.8,176.)]:
            outer=1.00 if sign<0 and y0>168. else 2.1
            wing=block(a,y0,83.91,a+sign*outer,y1,TOP)
            lip=block(a-sign*1.3,y0,83.91,a+sign*.5,y1,84.46)
            run.append(union(wing,lip))
        m.add('GuardGuide'+side,'Thumb shutter runner',combine(*run),
              SKIRT,GF,CUT,'LD-32'+side,note='Two matched lengths. Bond into lid fixture')
    for i,y in enumerate((111.25,174.25)):
        # Side runners limit lift. These two end stops trap the shutter
        # even with the cabinet open and the module inverted.
        m.add('GuardStop'+str(i),'Stroke stop',block(CX-9.,y,84.51,CX+9.,y+1.,TOP),
              SKIRT,GF,CUT,'LD-39',note='Bond after slider insertion')
    for i,y in enumerate((CY-22.,CY+11.)):
        # Independent baffles isolate the handle well and the PZ2 access.
        rib=block(CX-17.3,y,71.75,CX+17.3,y+11.,83.88)
        for sign in (-1,1):
            a=CX+sign*14.
            rib=union(rib,block(a,y,82.,a+sign*3.3,y+11.,TOP))
        m.add('QWell'+str(i),'Closed end of operator well',rib,BLACK,PC,CUT,'LD-33')
    p=lever_plate(CX-11.1,112.25,84.56,22.2,34.,.9,1.)
    for i in range(3):
        y=113.65+1.27*i
        p=union(p,block(CX-6.,y,85.33,CX+6.,y+.71,86.26))
    m.add('QShutter','Sliding guard · 28 stroke',shift(p,travel*Y),ACCENT,GF,
          CUT,'LD-34',role='slide')

def ties(m):
    # Two retained combs keep the four insulated cores clear of the DIN
    # rail and latch while the one-piece green is fitted without cutting.
    tracks=[*POLE.values(),*EARTH_X]
    for i,y in enumerate((101.,158.),1):
        g=block(CX-17.8,y-4.,INSIDE_Z,CX+17.8,y+4.,6.65)
        g=bore(g,*[cyl(CORE_D,(x,y-4.1,WIREZ),8.2*Y) for x in tracks])
        for tag,part,z in [('Seat','35',WIREZ),('Cap','36',WIREZ)]:
            a=bore(g,block(X0,y-4.2,z,X1,y+4.2,8. if tag=='Seat' else 1.))
            m.add('QComb'+str(i)+tag,'Four-core saddle '+tag.lower(),a,BLACK,
                  'VMQ 60A',CUT,'LD-'+part,note='Matched split shoe, bonded to liner')
    a,b,c,d=WINDOW
    cover=lever_plate(X1-T-LINER,a,b,T+LINER,c-a,d-b,1.,X)
    cut=lever_plate(X1-2,a+.42,b+.45,3.,c-a-.84,d-b-.7,.75,X)
    mouth=bore(cover,cut)
    m.add('QCuff','Dielectric window lip',mouth,BLACK,'FR polycarbonate',CUT,'LD-37')
    v=V(X1,LUG_END.y,LUG_END.z)
    button=union(cyl(6.2,v-(T+LINER)*X,(T+LINER)*X),
                 cyl(7.9,v,4.*X),cyl(6.4,v+3.9*X,4.1*X),
                 cyl(7.35,v-(T+LINER+.65)*X,.65*X))
    m.add('QEye','PE pass-through bush',bore(button,cyl(FEED_OD,v-2.*X,10.2*X)),
          BLACK,'VMQ 70A',CUT,'LD-38',note='Overmould and pull proof')

def shell():
    m=Model('Branch enclosure',RET)
    faces(m)
    lining(m)
    gland(m)
    shield(m)
    ties(m)
    return m

if __name__=='__main__':
    from bond import bond
    m=shell()
    m.check()
    print('Bond',list(m.collisions(bond())))
    print('Terminal bay',list(m.collisions(paths())))
    print('Breaker',list(m.collisions(popup(Model('Q')))))
