"""MEAN WELL NTS-450-148GFCI. Intact commercial appliance envelope in S01.

The 282A drawing gives the case, fixing pattern and DC terminal pitch. The
separate GFCI icon establishes a different pin clocking from the US drawing.
The suffix-specific outlets and depths are receiving gauges, not vendor CAD.
"""
from loadkit import *
from cord import ACX,DCX,OEMY,GFCIZ,PLUG_P

OEMBASE=GFCIZ-27.5
OEMTOP=OEMBASE+55
APPLIANCE='NTS-450'
APPLIANCE_SRC='NTS-450US vendor STEP + SPEC pp3, 6. Gauge GFCI suffix'
FG=V(DCX+11.30,94.056,13.3)
POLES={'DCP':V(DCX+4.6627,157.4,21.25),'DCN':V(DCX+4.6627,173.4,21.25)}
VENT_X=V(DCX,124.6,34.9)
SLOTS=[(x,y) for x in (DCX-165.,DCX-45.) for y in (OEMY-59.5,OEMY+59.5)]
SWITCH=V(DCX,95.15,42.65)
RC_X=ACX-4.8
RC_Y=180.3049
RC_Z=15.6256
ACF=PLUG_P.x
SPARE=147.5
BUTTON_Y=125.5
BUTTON_Z=(37.8,25.8)
VENTS=[(first+i*12,z) for first,z in [(90.45,11.05),(90.22,52.55)] for i in range(6)]

def add_oem(m,ref,caption,shape,color=BLACK):
    m.add('NTS_'+ref,caption,shape,color,'OEM',PURCHASE,
          'Included with INV90001',origin=APPLIANCE_SRC)

def base():
    """One 210 × 130 foot with four open Ø7 mounting slots."""
    a=ACX
    b=DCX
    y0,y1=OEMY-65,OEMY+65
    outline=[(a+6.4,y0+10),(a+16,y0),(b-16,y0),(b-6.4,y0+10),
             (b-6.4,y1-10),(b-16,y1),(a+16,y1),(a+6.4,y1-10)]
    flange=prism([(x,y,OEMBASE) for x,y in outline],2.*Z)
    for x,y in SLOTS:
        toward=1 if y>OEMY else -1
        flange=bore(flange,cyl(3.5*2,(x,y,OEMBASE-.2),2.5*Z),
                    block(x-3.5,y,OEMBASE-.2,x+3.5,y+8*toward,OEMBASE+2.2))
    for x in (DCX-165.,DCX-45.):
        for y in (OEMY-45.,OEMY+45.):
            flange=bore(flange,cyl(13,(x,y,OEMBASE-.1),.6*Z))
    return flange

def case(m):
    m.add('INV90001','NTS-450-148GFCI · four mounting slots on 120 × 119',base(),AL,
          'aluminium',PURCHASE,'NTS-450-148GFCI',origin=APPLIANCE_SRC,
          note='Verify port gauges on actual horizontal GFCI suffix')
    # The upper, narrower heatsink and lower extruded sides remain within
    # the 282A front section. Short end steps locate both removable covers.
    def side(y):
        return [(y,OEMBASE+2.),(y,OEMBASE+8.3),(y+1,OEMBASE+9.2),
                (y+1,OEMBASE+40.4),(y,OEMBASE+41.9),(y+1.3,OEMBASE+50.3),
                (y+2.7,OEMBASE+52.5),(y+11.,OEMTOP-1),(y+12.,OEMTOP)]
    points=side(OEMY-55)
    points+= [(2*OEMY-y,z) for y,z in points[::-1]]
    def run(x,dx):
        return prism([(x,y,z) for y,z in points],dx*X)
    body=run(ACX+6,198)
    pads=[]
    for x in (DCX-165.,DCX-45.):
        for y in (OEMY-45.,OEMY+45.):
            pads.append(cyl(12,(x,y,OEMBASE-.5),Z))
    add_oem(m,'Feet','Four feet · .50 below flange',combine(*pads),BLACK)
    ends=[]
    screws=[]
    for x in (ACX+32.5,DCX-32.5):
        f=lever_plate(x-17,OEMY-13.25,OEMTOP,34,26.5,8.85,3.)
        ends.append(bore(f,cyl(5.6,(x,OEMY,OEMTOP+2.25),8*Z)))
        screws.append(cyl(5.5,(x,OEMY,OEMTOP+2.25),7.58*Z))
    add_oem(m,'HandleEnds','OEM strap shoes · keep free',combine(*ends),BLACK)
    add_oem(m,'HandleStuds','Strap hardware · 9.83 over nominal',combine(*screws),TIN)
    add_oem(m,'Handle','OEM carrying strap · retained',
            block(ACX+49.5,OEMY-9.75,OEMTOP+2.4,DCX-49.5,OEMY+9.75,OEMTOP+6.9),SKIRT)
    # Longitudinal heat fins are fixed within the drawing outline.
    for d in (-1,1):
        for k in (18.,24.,30.,36.):
            y=OEMY+k*d
            body=bore(body,block(ACX+5,y-.82,OEMTOP-1.5,DCX-5,y+.82,OEMTOP+.2))
    faces=[run(ACX,6),run(DCX-6,6)]
    relief=[]
    for y in [SPARE,PLUG_P.y]:
        for w,t in [(-6.35,8.1),(6.35,6.6)]:
            relief.append(block(ACF-.1,y+3.175-t/2,GFCIZ+w-1.2,
                                ACF+18.,y+3.175+t/2,GFCIZ+w+1.2))
        relief.append(block(ACF-.1,y+2.,GFCIZ-12.,ACF+18.,y+4.35,GFCIZ-6.3))
        relief.append(cyl(5.8,(ACF-.1,y-8.7122,GFCIZ),22*X))
    body=bore(body,*relief)
    add_oem(m,'Housing','Case 282A · horizontal',body,'417997')
    # The AC end carries intake slots above and below its output panel.
    openings=[slot(V(ACX-.1,y,z),V(ACX-.1,y+8,z),2.5,6.2*X) for y,z in VENTS]
    cut=block(ACX-.1,164.7,8.7,ACX+6.5,184.2,20.4)
    faces[0]=bore(faces[0],cut,*(openings+relief))
    body_cut=block(ACX+5.8,164.7,8.7,ACX+13,184.2,20.4)
    m.items['NTS_Housing'].shape=bore(body,body_cut)
    fanhole=cyl(34.5,VENT_X-3.1*X,3.3*X)
    faces[1]=bore(faces[1],fanhole)
    for y in (108.9,140.9):
        for z in (18.8,50.8):
            faces[1]=bore(faces[1],cyl(4.8,(DCX+.1,y,z),-2.4*X))
    for z in (47.,51.,55.):
        faces[1]=bore(faces[1],slot(V(DCX+.1,176,z),V(DCX+.1,185,z),2.1,-2.4*X))
    for i,(x,d) in enumerate([(ACX,1),(DCX,-1)]):
        for y in (83.7,183.3):
            for z in (8.1,52.8):
                p=V(x,y,z)
                faces[i]=bore(faces[i],cyl(3.35,p-.1*d*X,2*d*X))
                add_oem(m,('AC' if i==0 else 'DC')+mm(y+z).replace('.','_'),
                        'End-cover fastener',cyl(3.1,p,d*1.85*X),STEEL)
        add_oem(m,'AC' if i==0 else 'DC','Factory end cover',faces[i],SKIRT)
    add_oem(m,'Plenum','Air path · inspect on actual unit',
            cyl(34.45,VENT_X-3.1*X,1.95*X),'162B33')
    rings=[ring(r,r-1.7,VENT_X-1.*X,1.*X) for r in (34.5,27.,19.,11.)]
    spokes=[]
    for i in range(4):
        spoke=block(DCX-1,VENT_X.y-.45,VENT_X.z+5,DCX,
                    VENT_X.y+.45,VENT_X.z+17.15)
        spoke.rotate(VENT_X,X,90*i+45)
        spokes.append(spoke)
    add_oem(m,'FanGuard','Fixed fan screen',union(*(rings+spokes)),STEEL)
    outlet=lever_plate(ACF,90.5,14.95,2.4,68.,33.7,3.8,X)
    for z in BUTTON_Z:
        outlet=bore(outlet,lever_plate(ACF-.1,BUTTON_Y-4.2,z-4.7,1.98,8.4,9.4,.90,X))
    add_oem(m,'GFCI','Duplex GFCI · suffix gauge',bore(outlet,*relief),WHITE)
    for key,z,color in [('Test',BUTTON_Z[0],RED),('Reset',BUTTON_Z[1],BLACK)]:
        push=lever_plate(ACF-1.2,BUTTON_Y-4,z-4.5,1.2,8,9,.9,X)
        add_oem(m,key,'GFCI '+key,push,color)
    for k,z in enumerate((28.,35.,42.)):
        add_oem(m,'Lamp'+str(k+1),['Load','DC input','Status'][k],
                cyl(3.45,(ACX,RC_Y,z),-1.*X),[GOLD,BLUE,GREEN][k])
    add_oem(m,'DIP','DIP 1–4 · check 120 V 60 Hz',block(ACX+5.05,165.45,9.3756,ACX+12.9,176.95,19.3756),RED)
    for k in range(4):
        y=175.3-2.5*k
        z=16. if k<2 else 12.
        add_oem(m,'Setting'+str(k+1),'Gauge index '+('ON' if k<2 else 'OFF'),
                xy(ACX+4.,y-.72,z,1.05,1.44,2.75),WHITE)

def dc(m):
    """Front barrier screws. Preserve the original switch and FG."""
    y,z=SWITCH.y,SWITCH.z
    add_oem(m,'Rocker','Factory switch · protective fingers required',
            lever_plate(DCX,y-7.55,z-10.55,.8,15.1,21.1,1.,X),BLACK)
    rocker=prism([(DCX+.8,y-6,z-8.5),(DCX+1.,y-6,z-8.5),
                  (DCX+2.2,y-6,z+8.5),(DCX+.8,y-6,z+8.5)],12*Y)
    add_oem(m,'Off','Factory OFF position',rocker,SKIRT)
    shell=union(block(DCX,147.4,11.4,DCX+2.,183.4,31.1),
                *[lever_plate(DCX+1.9,y-2.,11.4,13.01,4.,19.7,2.,Y)
                  for y in (149.4,165.4,181.4)])
    add_oem(m,'Barriers','DC terminal block · pitch 16',shell,BLACK)
    for name,p in POLES.items():
        add_oem(m,name,'DC '+name+' captive pad',
                block(DCX+2.,p.y-5.75,p.z-8.,p.x,p.y+5.75,p.z+8.),TIN)
        q=p+.99*X
        add_oem(m,name+'_Bolt','Factory fastener · gauge M5',
                screw(5.,q,-.99*X,head=9.6,h=3.65,hexsize=3.),STEEL)
    seat=block(DCX,FG.y-6.5,6.3,FG.x,FG.y+6.5,20.3)
    # Re-index the periodic B-rep seams only. Default seam at the meeting
    # of both perpendicular bores fails the OCCT STEP argument check.
    ports=[]
    for d,p,v in ((8,FG+.1*X,-11.5*X),(6,FG-6*X,7.1*Z)):
        tool=cyl(d,p,v)
        tool.rotate(p,v,150.)
        ports.append(tool)
    seat=bore(seat,*ports)
    add_oem(m,'FG','Chassis clamp · Ø8 inlet, vertical screw',seat,STEEL)
    add_oem(m,'FG_Screw','Factory clamp fastener · threaded reach gauge',
            screw(6,FG-6*X+4.2*Z,-2.6*Z,head=6.,h=2.8,hexsize=3),TIN)

def remote(m):
    """Retain the complete JST XH plug on the isolated two-pin input."""
    # XHP-2 nominal outline and terminal pitch. The mating header can be
    # an equivalent per MEAN WELL. Keep a separate retention arm.
    # XHP-2: 7.75 long, B5.7, C7.3. Leave the installation reach
    # unmodified. Full C width reserved even between the two lock ears.
    area=block(RC_X,RC_Y-2.85,RC_Z-3.65,RC_X+7.75,RC_Y+2.85,RC_Z+3.65)
    for z in (RC_Z-1.25,RC_Z+1.25):
        area=bore(area,block(RC_X-.2,RC_Y-1.22,z-1.,RC_X+8.,RC_Y+1.22,z+1.))
    add_oem(m,'RC','RC header · floating dry input',
            block(RC_X+7.75,RC_Y-2.925,RC_Z-3.8,ACX+10.9,RC_Y+2.925,RC_Z+3.8),WHITE)
    m.add('J402','RC mating plug · inspect lock',area,WHITE,NYLON,PURCHASE,
          'XHP-2',origin='NTS-450-SPEC p6')
    for k,sign in enumerate((1,-1),1):
        z=RC_Z+sign*1.25
        pin=V(RC_X+.12,RC_Y,z)
        crimp=bore(block(pin.x,RC_Y-1.20,z-.975,pin.x+6.5,RC_Y+1.20,z+.975),
                   cyl(1.2,pin-.2*X,.88*X),cyl(.69,pin+.61*X,2.31*X),
                   block(pin.x+3.17,RC_Y-.335,z-.335,pin.x+6.6,RC_Y+.335,z+.335))
        m.add('J402_'+str(k),'J402.'+str(k),crimp,
              TIN,'tin plated',PURCHASE,'SXH-001T-P0.6')
        add_oem(m,'RemotePin'+str(k),'RC contact '+str(k),
                block(pin.x+3.32,RC_Y-.32,z-.32,RC_X+7.75,RC_Y+.32,z+.32),TIN)

@lru_cache(None)
def oem():
    m=Model('OEM',APPLIANCE)
    case(m)
    dc(m)
    remote(m)
    return m

if __name__=='__main__':
    from cord import stowed
    from dock import populated
    unit=oem()
    unit.check()
    print('Dock overlap',list(unit.collisions(populated())))
    print('Cord overlap',list(unit.collisions(stowed())))
