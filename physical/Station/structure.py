"""Lower tray, positive location and force paths for both circuit boards."""
from datums import BOLTS, RIGHT_BOLTS, PHYSICAL, INTERCONNECT, read
from solid import *
from sheet import Channel


POSTS=((22.,24.),(22.,176.),(114.,24.),(114.,176.))
SEAT='polyimide laminate'
AL6='6061-T6'
PPS='PPS-GF40'


def tray():
    c=Channel(.6)
    # Front service recess ends before the uninterrupted left wall.
    c.span(2.4,41.3,1.,125.,56.2,36.9)
    c.span(41.3,77.,1.,125.,56.2,56.2)
    c.span(77.,78.5,1.,125.,54.7,54.7)
    # Trim 3.20 from the B return locally for the second stop block.
    # Cut the relief from the web edge, leaving the return bend continuous.
    c.span(78.50,84.25,1.,125.,58.9,58.9,(8.2,5.0))
    c.span(84.25,142.5,1.,125.,58.9,58.9,(8.2,7.8))
    # One interrupted return adjacent to the 43020 release window. The
    # opposite side stays interrupted so either fixture works with one blank.
    c.span(142.5,152.5,1.,125.,54.7,54.7)
    c.span(152.5,168.5,1.,125.,58.9,58.9,(8.2,7.8))
    c.span(168.5,170.,1.,125.,54.7,54.7)
    c.span(170.,201.6,1.,125.,56.2,56.2)
    return c


def seat_threads(m,c):
    # Two common tapped holes at every station for the detachable D4DS-K1 seat
    # bracket. Stake the matching backer before masking and final thread chase.
    p=block(2.2,141.4,6.5,3.8,148.6,31.5)
    for z in (11.,27.):
        c.drill('Seat M3','wall',(1.,145.,z),X,3.,post=True)
        p=bore(p,cyl(3.,(2.,145.,z),2.*X))
    m.add('Doubler','Detachable key • 2x M3 through after joining',p,AL,
          CASE,LASER,'ST-Seat',note='Spot weld, drill and thread with tray.')


def rail_hardware(m,c):
    for x in (6.35,119.65):
        for y in (BOLTS if x<63. else RIGHT_BOLTS):
            k='Clamp'+('L' if x<63 else 'R')+str(y).replace('.','_')
            c.drill(k,'flange',(x,y,59.5),-Z,2.8,post=True)
            # Long driver from below, before liner and card stack.
            c.drill(k+' hex access','web',(x,y,.6),Z,3.5,post=True)
            m.add(k,'Carrier • low head M2.5',
                  screw(2.5,V(x,y,58.3),5.*Z,head=4.5,h=1.55,hexsize=1.5),
                  STEEL,SS,PURCHASE,'Low head M2.5 x 5')


def board_supports(m,c):
    """Follow actual substrate volumes. Thread envelopes include the engaged length."""
    for x,y in POSTS:
        k=('A' if x==22 else 'B')+('Fr' if y==24 else 'Re')
        p=V(x,y,.6)
        c.drill(k,'web',p,Z,2.2,4.58)
        m.add(k+'FloorBolt','Floor • M2 flush',
              screw(2.,p+.04*Z,4.*Z,flat=True,head=4.,hexsize=1.25),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 4')
        stand=bore(cyl(6.,(x,y,1.8),5.55*Z),
                   cs(2.,2.54,(x,y,1.79),3.01*Z),cyl(2.5,(x,y,4.80),2.85*Z))
        m.add(k+'Support','Power • 5.55 step spacer',stand,AL,AL6,TURN,'ST-Step')
        for side,z in (('B',7.35),('F',9.20)):
            m.add(k+'Film'+side,'Power • insulating seat',ring(6.30,2.66,V(x,y,z),.25*Z),
                  WHITE,'PEEK',TURN,'ST-M25-film')
        if x==114.:
            m.add(k+'Cap','Power • M2.5 x 4',screw(2.5,V(x,y,9.45),-4.*Z),
                  STEEL,SS,PURCHASE,'M2.5 x 4')
        else:
            spacer=union(cyl(2.5,(x,y,5.45),4.05*Z),regular(5.4,V(x,y,9.45),35.75*Z))
            spacer=bore(spacer,cyl(2.5,(x,y,39.),6.25*Z))
            m.add(k+'Pillar','Control • 36 step, M2.5 both ends',spacer,AL,
                  AL6,TURN,'ST-36')
            tie=block(18.8,y-3.15,45.2,87.2,y+3.15,49.2)
            for xx,l,hole in ((22.,12.,2.75),(84.,6.,2.5)):
                tag=k+('Near' if xx==22 else 'Far')
                tie=bore(tie,cyl(hole,(xx,y,45.1),4.2*Z))
                m.add(tag+'Shim','Control • insulating collar',
                      ring(6.,2.75,V(xx,y,49.2),2.*Z),WHITE,PPS,TURN,'ST-Isolate')
                m.add(tag+'Film','Control • insulating seat',ring(6.3,2.66,V(xx,y,52.8),.25*Z),
                      WHITE,'PEEK',TURN,'ST-M25-film')
                m.add(tag+'Screw','Control • M2.5 x '+str(int(l)),
                      screw(2.5,V(xx,y,53.05),-l*Z),STEEL,SS,PURCHASE,
                      'M2.5 x '+str(int(l)))
            m.add(k+'Beam','Control • 66 mm cantilever',tie,AL,AL6,CUT,'ST-Beam')
    for i,(xx,yy) in enumerate(((32.4,122.9),(58.6,170.1))):
        k='U9652_'+str(i+1)
        m.add(k+'Washer','CQB • slip washer',ring(6.15,3.30,V(xx,yy,7.1),.50*Z),
              WHITE,'PEEK',TURN,'ST-PEEK-M3')
        m.add(k+'Bolt','CQB • M3 x 6',screw(3.,V(xx,yy,7.10),6.*Z,
              head=5.5,h=2.,hexsize=2.),STEEL,SS,PURCHASE,'DIN 7984 M3 x 6')


def thermal_stack(m):
    # Insulation above both metal surfaces. No protective earth, negative
    # terminal or control wire is connected to this metalwork.
    c=Channel(1.9)
    c.span(66.,125.,39.,123.7,right=46.)
    m.add('FloorBond','Spreader • thermal transfer adhesive',
          block(39.,66.,1.8,121.,125.,1.9),WHITE,'dielectric thermal film',LASER,'ST-Bond')
    m.add('WallBond','Spreader • side transfer adhesive',
          bore(block(123.7,66.,4.6,123.8,125.,47.9),
              *[block(123.65,108.25,z-.8,123.9,111.75,z+.8) for z in (33.5,45.5)]),WHITE,'dielectric thermal film',LASER,'ST-Bond-side')
    openings=[cyl(7.,(x,y,1.7),.5*Z) for x,y in POSTS]
    openings.append(block(38.75,65.75,1.7,122.,125.25,2.2))
    for y in RIGHT_BOLTS[:3]:
        c.drill('Hex access','web',(119.65,y,1.9),Z,3.5,post=True)
    for z in (33.5,45.5):
        c.strap_slot(123.7,110.,z)
    c.finish(m,'Spreader','Upright spreader • TS9413',AL)
    upper=[]
    for i,x in enumerate((50.,75.)):
        k='Pad'+str(i+1)
        upper.append(block(x-8.,98.5,3.,x+8.,102.35,3.55))
        m.add(k+'Bar','Switch bridge • thermal shoe',block(x-7.65,98.6,3.1,x+7.65,102.3,6.10),
              AL,AL6,CUT,'ST-Shoe',note='Bond thinly against chassis. No copper contact.')
        m.add(k+'Film','Switch bridge • compliant dielectric',
              block(x-7.5,98.8,6.10,x+7.5,102.1,7.53),
              ACCENT,'silicone thermal dielectric',LASER,'ST-TIM',
              note='1.8 free, 1.43 installed trial. Check board load and isolation.')
    film=bore(roundrect(12.,16.,1.8,109.,172.,.25,3.),*openings)
    m.add('FloorFilm','Power • abrasion and insulation liner',film,SKIRT,SEAT,LASER,'ST-Liner')
    film=bore(block(39.,66.,3.1,121.,125.,3.35),*upper)
    m.add('HotFilm','Spreader • insulation liner',film,SKIRT,SEAT,LASER,'ST-Liner-trunk')


def base():
    c=tray()
    m=Model('Station','Frame')
    for z in (33.5,45.5):
        c.strap_slot(125.,110.,z)
    seat_threads(m,c)
    rail_hardware(m,c)
    board_supports(m,c)
    thermal_stack(m)
    return m,c
