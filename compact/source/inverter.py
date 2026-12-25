"""NTS-450-148 packaging study with a guarded outlet and detachable DC/control lead.

Body envelope per MEAN WELL NTS-450-SPEC 2024-11-25, case 282A. The catalog
body length excludes projecting terminals. All added shrouds, extrusion details,
safety equipment, user controls, cable dimensions and interfaces are provisional.
No authority to manufacture, energize or substitute for a listed AC assembly.
"""
import math
import FreeCAD as App, Part
V=App.Vector
Z=V(0,0,1); X=V(1,0,0)
# Both poses use identical jacket centreline length, measured tail to tail.
OD=10.0
BOOT=34.0
LEG=149.0
PACK_R=46.0
RUN_R=40.0
TAIL_LENGTH=2*LEG+math.pi*PACK_R
INLET_Y=34.0
INLET_Z=46.0
HEAD_Y=167.0
OFFSET=300+2*BOOT+4*RUN_R-1
UP=(TAIL_LENGTH-2*math.pi*RUN_R-(HEAD_Y-INLET_Y))/2
CREST=HEAD_Y+UP+2*RUN_R

def _case(a):
    g='Inverter'
    def box(*p):return a.box(g,*p)
    def cyl(*p):return a.cyl(g,*p)
    # Flange pitch from case drawing. Elongation and fillets are schematic.
    base=Part.makeBox(210,130,1.5,V(21,1.5,3))
    for x in (66,186):
        for y,direction in ((7,-1),(126,1)):
            bore=Part.makeCylinder(3.5,3,V(x,y,2))
            throat=Part.makeBox(7,8,3,V(x-3.5,y-8 if direction<0 else y,2))
            base=base.cut(bore.fuse(throat))
    a.add(g,'282A / mounting flanges','metal',base)
    for x in (37,215):
        for y in (18,115):
            cyl('Isolating foot','dark',x,y,0,6,3)
    # The assembled supply is a keep-in solid. It contains no modeled circuitry.
    box('NTS-450-148 / 210 x 130 x 55 envelope','metal',27,12,4.5,198,109,50,4)
    for y in (15,19.5,24,28.5,102,106.5,111,115.5):
        box('Longitudinal extrusion rib','shell',30,y,54.5,192,2.5,3.5,1)
    for y in (35,96):
        box('Raised lid bead','case',30,y,54.5,192,2,2.4,.7)
    for x in (21,225):
        box('Factory end cap / captive','case',x,11,4.5,6,111,53.5,2.3)
    # Marking represents conversion direction only. The assembly has no approved rating.
    box('Inverter badge','case',43,42,54.5,166,49,1,.4)
    box('DC marking / solid','mark',58,69,55.5,26,2,.3)
    for i in range(3):
        box('DC marking / dash','mark',58+i*10,62,55.5,6,2,.3)
    def badge(label,color,points):
        path=[V(x,y,55.5) for x,y in points]
        a.add(g,label,color,Part.Face(Part.makePolygon(path+[path[0]])).extrude(Z*.3))
    badge('Power direction','orange',[(104,65),(127,65),(127,59),(140,66.5),(127,74),(127,68),(104,68)])
    wave=[(151+42*i/40,66.5+9*math.sin(math.pi*i/20)) for i in range(41)]
    badge('AC sine marking','mark',[(x,y+1.4) for x,y in wave]+[(x,y-1.4) for x,y in reversed(wave)])
    for x in (49,203):
        for y in (48,85):
            cyl('ID plate fixing','metal',x,y,55.5,1.6,.6)
    # Terminal and guarded feed interface. Only the mating plane is represented.
    box('Terminal guard allowance / verify lugs','dark',5,14,6,16,37,52,2.5)
    box('Inlet frame','orange',3,19,34,2,30,23,.8)
    box('Combined DC and signal inlet / no AC','ink',1,20.5,35,2,27,21,.8)
    for xcol,y in [('red',28),('metal',40)]:
        cyl('Polarity witness',xcol,4,y,23,4,1,'x')
    # Fan stays exposed at left. No service allowance is inferred from catalog bounds.
    cyl('Cooling grille background','ink',17,71,31,18,4,'x')
    cyl('Fan hub','trim',15,71,31,5,2,'x')
    for rad in (9,13,17):
        rim=Part.makeCylinder(rad,1.2,V(15.8,71,31),X).cut(Part.makeCylinder(rad-1,1.6,V(15.6,71,31),X))
        a.add(g,'Radial fan guard','metal',rim)
    for angle in (0,60,120):
        bar=Part.makeBox(.8,36,1.6,V(15,53,30.2))
        bar.rotate(V(15,71,31),X,angle)
        # Split across the hub to keep positive volumes separate.
        bar=bar.cut(Part.makeCylinder(5.1,2,V(14.5,71,31),X))
        a.add(g,'Fan guard brace','trim',bar)
    box('Power switch guard','ink',18,95,28,3,20,23,1)
    box('Off position / operating switch','red',15,98,32,3,14,15,.7)
    cyl('Chassis bond allowance','gold',14,105,16,4.2,7,'x')
    for y in (55,87):
        for z in (11,51):cyl('Fan fixing','metal',20,y,z,1.6,1,'x')
    for i in range(7):
        box('Extrusion front relief','trim',40,11,12+5*i,172,1,1.4,.4)

def _guard(a):
    g='ACguard'
    def box(*p):return a.box(g,*p)
    def cyl(*p):return a.cyl(g,*p)
    # 4 mm is only the external seam. The 64 mm pod must also house coupling depth.
    box('Locked adapter / insertion continues inside pod','dark',231,17,6,4,99,50,1.5)
    box('AC protection allowance only / 64 mm constraint','case',235,7,3,64,122,56,4)
    for x in (245,289):
        for y in (18,115):
            cyl('Pod foot','dark',x,y,0,5,3)
    box('Interlocked outlet bezel','orange',239,5,7,56,2,48,.8)
    box('Outlet shield','dark',240,4,8,54,1,46,.35)
    # Receptacle face in relief. Visual keying only, no contact design.
    cyl('Guarded US outlet / 120 V study','signal',260,3,31,16.8,1,'y')
    for x,h in ((253,10),(266,8)):
        box('Blade slot indication','ink',x-1.35,2.6,35-h/2,2.7,.4,h,.16)
    cyl('Earth slot indication','ink',260,2.6,23,2.55,.4,'y')
    for z,col in ((22,'red'),(39,'shell')):
        cyl('Test and reset bezel','trim',285,3.3,z,5.4,.7,'y')
        cyl('Local reset' if z==22 else 'Trip test',col,285,2.5,z,4,.8,'y')
    box('Safety module top cover','trim',238,10,59,58,116,2,.9)
    for x in (243,291):
        for y in (16,120):
            cyl('Captive pod fixing','metal',x,y,61,2,.6)
    # Independent proof windows and mechanical reset guard.
    box('Status strip','ink',247,25,61,40,14,1,.4)
    for i,col in enumerate(('metal','gold','red')):
        cyl('Unlit protection lens',col,255+12*i,32,62,2.5,.7)
    box('External limiter protective shield','dark',246,48,61,42,58,1.2,.5)
    for y in (57,62,67,72,77,82,87,92,97):
        box('Insulating rib','trim',250,y,62.2,34,2.5,1.2,.55)
    for x in (237,296):
        box('Retention guard','orange',x,18,59,1,97,1.8,.35)

def _plug(a,face,y,z,direction,variant):
    g='Feed'
    def p(start,length):
        return face+start if direction>0 else face-start-length
    a.box(g,variant+' / keyed plug','dark',p(0,16),y-12,z-10,16,24,20,2.2)
    a.box(g,'Witness collar','orange',p(16,3),y-11,z-9,3,22,18,1.4)
    a.cyl(g,'Grip boot','trim',p(19,6),y,z,8,6,'x')
    for start in (25,28,31):
        a.cyl(g,'Flex relief ridge','dark',p(start,1.8),y,z,7,1.8,'x')
        a.cyl(g,'Flex relief neck','case',p(start+1.8,1.2),y,z,5.9,1.2,'x')
    a.box(g,'Latch tab','metal',p(4,8),y-4,z+10,8,8,1.1,.45)

def _feed(a,packed):
    g='Feed'; radius=OD/2
    def curve(x,y,z,r,start,extent):
        v=V(x,y,z)
        shape=Part.makeTorus(r,radius,v,Z,-180,180,extent)
        shape.rotate(v,Z,start)
        a.add(g,'Signal and 48 V lead / bend','case',shape)
    def straight(x,y,z,run,axis):
        a.cyl(g,'Signal and 48 V lead / straight','case',x,y,z,radius,run,axis)
    if packed:
        y=66.5;z=74;xs=13+BOOT
        for side,name in ((-1,'DC end'),(1,'Inverter end')):
            _plug(a,13,y+PACK_R*side,z,1,name)
            straight(xs,y+PACK_R*side,z,LEG,'x')
        curve(xs+LEG,y,z,PACK_R,-90,180)
        # Study straps support the detached lead on the inverter top, never during use.
        for x in (84,176):
            for yp in (y-PACK_R,y+PACK_R):
                a.box(g,'Transport saddle','trim',x,yp-7,58,11,14,11,1)
                a.box(g,'Removable retaining strip','orange',x,yp-7,79,11,14,1.8,.75)
                for yb in (yp-7,yp+5.4):
                    a.box(g,'Transport band','orange',x,yb,69,11,1.6,10,.65)
    else:
        R=RUN_R;x=300+BOOT;y=HEAD_Y;z=INLET_Z
        _plug(a,300,y,z,1,'DC end')
        curve(x,y+R,z,R,-90,90)
        straight(x+R,y+R,z,UP,'y')
        curve(x+2*R,y+R+UP,z,R,0,180)
        straight(x+3*R,INLET_Y+R,z,UP+y-INLET_Y,'y')
        curve(x+4*R,INLET_Y+R,z,R,180,90)
        _plug(a,x+4*R+BOOT,INLET_Y,z,-1,'Inverter end')

def build(a,packed):
    first=len(a.items)
    _case(a)
    _guard(a)
    if not packed:
        for _,_,_,shape in a.items[first:]:shape.translate(V(OFFSET,0,0))
    _feed(a,packed)
