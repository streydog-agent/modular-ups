"""Cold-service joint master. All dimensions mm in the installed source frame.

A looks toward -X. B looks toward +X. Indexed stations use the same insert at
either end. PP and Micro-Fit solids are split gauges about a mated datum, not
claims about the contact wipe, spring shape, retention or actual cavity keys.
"""
from dataclasses import dataclass, replace
from math import cos, sin, radians, hypot

from assemble import Piece, Part, V, bounds, box
from coldparts import pinx, annulus, oblong, carrier
from hardware import join
from loom import X, Y, Z

NAVY, TEAL, ARCTIC, STEEL = '17394E', '007F78', 'C8E2E5', '8CA3B0'
RED, GOLD, ROSE, LIME = 'CD412D', 'DFA044', 'C34372', 'A4BB51'
VIOLET, BLUE, GRAPHITE, BRASS = '70689F', '2675A3', '273239', 'C17F43'
POWER = (
    ('P1', 56, 54,   'BUS48',   RED),
    ('P2', 71, 54,   'SYS_RET', GRAPHITE),
    ('P3', 89, 45.5, 'SYS12',   GOLD),
    ('P4',101, 45.5, 'SYS5',    TEAL),
    ('P5', 89, 56.5, 'SYS3V3',  BLUE),
    ('P6',101, 56.5, 'SYS10V5', ROSE))
PILOTS = ((23,76,3.5),(151,28,2.9))
SIGNALS = ('CANH','CANL','RUN_A_P','RUN_A_N','RUN_B_P','RUN_B_N',
           'HEALTH_F','HEALTH_R','DOCK_F','DOCK_R','NC','NC')
CLOCK = ('CLK5_ISO','CLK_A','CLK_B','CLK_R_ISO')
COLD = ((49.8,'TAP_OUT',RED),(57.7,'PRESS_N',GRAPHITE))
SIDES = {'Source1':'AB','Head':'B','Tail':'A','CoverA':'B','CoverB':'A'}


@dataclass(frozen=True)
class Index:
    """The fixed datums shared by geometry, sequence and tolerance checks."""
    pitch: float = 86
    tip: float = 10.35
    throat: float = -1.8
    taper: float = 1.95
    guide_play: float = .10
    shroud: float = 5
    seat: float = 1.
    pilot_z: float = 67.4
    stroke: float = 11.4
    settle: float = .5
    overrun: float = 1.7
    grip: float = 1.25  # latch over-centre take-up beyond the spring datum
    groove: float = .40
    free: float = 3.02
    mated: float = 41.2
    length: float = 24.6

    @property
    def lap(self):
        return 2*self.length-self.mated


INDEX = Index()


def block(x,y,z,u,v,w):
    """Make a box by its two corners. Reverse only the X direction."""
    assert u!=x and v>y and w>z, (x,y,z,u,v,w)
    return box(min(x,u),y,z,abs(u-x),v-y,w-z)


def yzrect(a,b,y,z,w,h):
    return block(a,y-w/2,z-h/2,b,y+w/2,z+h/2)


def seal(a,b):
    return oblong(a,36,16,b-a,102,76,'X',4).cut(oblong(a-1,38,18,b-a+2,98,72,'X',2))


def profile_at(x,y,z,w,h,direction):
    """Rounded-ended hole floating along the line between pilot axes."""
    direction=direction/hypot(direction.y,direction.z)
    arm = direction * h
    p = V(x,y,z)
    i=Part.makeCylinder(w/2,15,p-arm,X)
    j=Part.makeCylinder(w/2,15,p+arm,X)
    off=V(0,-direction.z,direction.y)*(w/2)
    v=[p+arm+off,p-arm+off,p-arm-off,p+arm-off]
    web=Part.Face(Part.makePolygon(v+[v[0]])).extrude(X*15)
    return join(i,j,web)


class Interface:
    """Build one occurrence at x=0. A single template serves every joint."""
    def __init__(self,unit,side,g=INDEX):
        assert side in SIDES[unit]
        self.unit,self.side,self.g=unit,side,g
        self.A=side=='A'
        self.head=unit=='Head'
        self.tail=unit=='Tail'
        self.blank=unit.startswith('Cover')
        self.n=1 if self.A else -1
        self.depth=4 if self.blank else (7 if self.head else 6)
        self.parts={}
        self.cuts=[]
        self.face=block(g.seat*self.n,41.25,21.25,self.depth*self.n,132.75,86.75)

    def add(self,code,title,s,color,family='Cassette',stock=''):
        assert s.isValid() and len(s.Solids)>0 and s.Volume>1e-5,(self.unit,code)
        k='J'+self.side+'_'+code
        assert k not in self.parts,k
        self.parts[k]=Piece(self.unit,family,k,title,color,s,stock)

    def wall(self,s):
        self.cuts.append(s)

    def aperture(self,s):
        self.face=self.face.cut(s)

    def base(self):
        g,n=self.g,self.n
        for i,(y,z,r) in enumerate(PILOTS,1):
            yz=y,z
            if self.A:
                sleeve=join(pinx(g.throat,yz,r+1.15,(7.70 if self.tail else 10.95)-g.throat),
                            pinx(0,yz,r+2.45,4))
                bore=(pinx(-2.5,yz,r+g.guide_play,15) if i==1 else
                      profile_at(-2.5,y,z,2*(r+g.guide_play),.48,V(0,128,-48)))
                self.add('Guide'+str(i),'Round bore' if i==1 else 'Relieved bore',
                         sleeve.cut(bore),TEAL,'Alignment','Replaceable insulating bushing')
                self.wall(pinx(3.9,yz,r+1.24,7.4))
            else:
                tip=g.tip-g.taper
                gauge=join(pinx(-5.65,yz,r,5.65+tip),pinx(-4,yz,r+2.45,1.60),
                           Part.makeCone(r,r-1.7,g.taper,V(tip,y,z),X))
                self.add('Guide'+str(i),'Tapered pilot '+str(i),gauge,STEEL,'Alignment',
                         'Hardened passivated pilot with isolation shoulder')
                self.wall(pinx(-5.73,yz,r+.05,1.85))
        for i,y in enumerate((11,156)):
            for j,z in enumerate((16,85)):
                yz=(12.85 if i==0 else 161.15,z+3.5)
                pad=join(box(0 if self.A else -4,y,z,4,7,7),
                         pinx(4 if self.A else -5.48,yz,.8,1.48))
                self.add('Pad'+str(1+2*i+j),'Insulating stop and retention peg',pad,
                         ARCTIC,'Alignment','Matched ground set')
                self.wall(pinx(3.8 if self.A else -5.55,yz,.86,1.75))
        land=block(n*g.seat,35,15,n*4,139,93).cut(block(-5,41,21,5,133,87))
        if not self.A:
            land=land.cut(seal(-g.seat-g.groove,0))
            self.add('Seal','Replaceable VMQ frame • compressed',
                     seal(-g.seat-g.groove,g.seat),LIME,'Seals','Microcellular VMQ')
        self.add('Land','A flat land' if self.A else 'B grooved land',land,NAVY,'Seals')
        if not self.blank:
            bead=block(4*n,41,21,self.depth*n,133,87).cut(block(-8,41.25,21.25,8,132.75,86.75))
            self.add('Bead','Secondary dry perimeter • compressed',bead,TEAL,'Seals')
            self.wall(block(3.98*n,41,21,(self.depth+.01)*n,133,87))
        # Independent clock carrier. Original harness centre lines are retained.
        body=block(n*.52,17,31,n*4,32,50)
        bead=block(n*.02,17,31,n*.52,32,50).cut(block(-1,18,32,1,31,49))
        self.add('ClockSeal','Separate clock seal',bead,LIME,'Clock')
        for j,net in enumerate(CLOCK):
            if self.blank or (self.tail and j in (0,3)):
                continue
            yz=24.5,34.5+4*j
            body=body.cut(pinx(-5,yz,1.15,10))
            q=(pinx(0,yz,1.15,4) if self.A else
               join(pinx(-4,yz,1.15,1.1),pinx(-2.9,yz,1,.4),
                    pinx(-2.5,yz,.8,2.1),pinx(-.4,yz,.45,.4)))
            self.add('C'+str(j+1),net,q,GOLD,'Clock',
                     'Potted pad' if self.A else 'P70-1000045R • potted feed gauge')
        self.add('Clock','Clock isolation cup',body,NAVY,'Clock')

    def keys(self):
        # Keyed spines intrude into the old cavity bodies before any PP overlap.
        # X origins defined by stop plane. Caps have no active signal/key parts.
        for role,y,z in (('A',87,68),('B',96,67)):
            if role==self.side:
                self.add('Key','Polarizing rib '+role,yzrect(-self.n*(7.3 if self.A else 9.45),self.n, y,z,6,7),
                         GOLD,'Alignment','Glass-filled key')
            else:
                self.aperture(yzrect(-11,11,y,z,7.7,8.7))
                if self.blank:
                    self.wall(yzrect(3.9*self.n,10.2*self.n,y,z,7.7,8.7))
                elif self.tail:
                    self.wall(yzrect(3.9,10.2,y,z,7.7,8.7))
        # The non-electric blank must admit the head's stationary dog. The
        # coded tail stops on this extra key before any conductive approach.
        if self.head:
            self.add('HeadOnly','Tail exclusion blade',yzrect(-1,10.55,83,32,6.4,7),
                     GOLD,'Alignment','Head only')
        elif self.A and not self.tail:
            tool=yzrect(-2,11.25,83,32,8,8.6)
            self.aperture(tool)
            if self.blank:
                self.wall(tool)

    def monitors(self):
        # Dry, independently fed mechanical seating probes. A retained cap
        # closes these two contacts but still lacks the end codes.
        for i,(y,z) in enumerate(((46,30),(128,78.8)),1):
            if self.A:
                self.add('Face'+str(i),'Seat target '+str(i),yzrect(0,1,y,z,5,6),
                         ARCTIC,'Alignment','Separate insulating target')
            elif not self.blank:
                self.aperture(yzrect(-8,1,y,z,6,7))
                self.add('Face'+str(i),'Independent seat monitor '+str(i),
                         join(yzrect(-10.8,-1.5,y,z,6,7),pinx(-1.5,(y,z),1.15,1.5)),
                         GOLD,'Alignment','Normally open compression proof RFQ')

    def finish(self):
        self.add('Insert','Moulded rear web and individual sealed seats',self.face,
                 BLUE if self.A else TEAL,'Cassette')
        return self.parts

    def mounted(self):
        t=V(self.g.pitch,0,0) if self.unit=='Source1' and not self.A else V()
        return {k:replace(p,shape=p.shape.translated(t)) for k,p in self.parts.items()}


def pp(a,y,z,left,g=INDEX):
    """Interlocking *envelope* halves. a is the mated centre of lap."""
    b=g.lap/2
    if left:
        return join(yzrect(a-g.mated/2,a-b,y,z,7.9,8.4),
                    yzrect(a-b,a+b,y,z-2.125,7.9,4.15))
    return join(yzrect(a+b,a+g.mated/2,y,z,7.9,8.4),
                yzrect(a-b,a+b,y,z+2.125,7.9,4.15))


def trunk(j):
    """Six segregated PP wire housings and rear wire restraints, no tail metal."""
    g,n=j.g,j.n
    outer=block(-5,49.7,38.1,1,107.3,62.6)
    cup=block(-6,50.7,39.1,5.65,106.3,61.6)
    if j.A:
        j.add('Skirt','A impact rim and overlapping dry sleeve',outer.cut(cup),NAVY)
        if not j.blank:
            j.aperture(cup)
        else:
            j.aperture(cup)
            j.wall(cup)
        if j.tail or j.blank:
            # Six electrically separate end closures enter the six B wells.
            for k,y,z,net,_ in POWER:
                j.add('Blind'+k,k+'  /  '+net+' • no metal',
                      yzrect(4.65,5.65,y,z,7.0,7.5),TEAL,'Trunk','Insulating end stop')
            return
        core=block(6,51.2,39.8,19.8,105.8,61.1)
    else:
        j.aperture(block(-5.65,49.05,37.45,0,107.95,63.25))
        if j.blank:
            j.wall(block(-5.65,49.05,37.45,0,107.95,63.25))
            return
        j.aperture(block(-8,51.15,39.75,0,105.85,61.15))
        core=block(-19.8,51.2,39.8,g.shroud,105.8,61.1)
        if j.head:
            core=core.cut(block(-21,52,39,-10.35,84,47.7))
            for y in (56,71):
                # Existing RT1201 and RT1202 crimp pickups.
                core=core.cut(yzrect(-12.3,-7.7,y,60.25,4.6,3))
    grip=block(20.9*n,51.5,40.3,26*n,105.5,60.85)
    if j.unit=='Source1' and not j.A:
        grip=grip.cut(block(-27,74,58,-22.5,86,63))
    if j.head:
        grip=grip.cut(block(-27,52,39,-20,84,47.7))
    for k,y,z,net,color in POWER:
        bore=yzrect(-20,20,y,z,8.35,8.85)
        core=core.cut(bore)
        j.aperture(bore)
        j.add(k,k+'  /  '+net,pp(0,y,z,not j.A,g),color,'Trunk','1327 FP • 261G3-LPBK gauge')
        length=7.4
        j.add(k+'Lead',k+'  /  crimp exit',pinx(20.6 if j.A else -28,(y,z),2.25,length),
              color,'Trunk','10 AWG • Ø4.5 max')
        grip=grip.cut(pinx(20 if j.A else -27,(y,z),2.25,7))
    j.add('Block','Six individual insulated ways',core,ARCTIC)
    j.add('Collet','Insulated clamping web',grip,TEAL,'Restraint')


def signals(j):
    """Vertical two-row 3 mm signal grid, blocked polarizing pair at S11/12."""
    # 43020 body 16.89, 43025 body 14, mated 24.77. Nominal split at
    # centre of 6.12 mm overlap. Latch and spring cavities explicitly relieved.
    if j.blank:
        if j.A:
            j.aperture(yzrect(-2,4,117,54,15,26))
        else:
            j.aperture(yzrect(-4,2,117,54,15,26))
        return
    n=j.n
    j.aperture(yzrect(-8,8,117,54,14.4,25.6))
    if j.A:
        body=join(yzrect(3.06,10.94,117,54,8.28,18.85),
                  yzrect(-3.06,3.06,117,54,5.65,17.65))
        j.add('Tongue','43025  /  captive release arm sweep',
              yzrect(-3.06,10.94,122.92,54,2.54,6),STEEL,'Signals','Relief gauge')
    else:
        body=yzrect(-13.83,3.06,117,54,6.85,18.85).cut(yzrect(-3.06,4,117,54,5.85,17.85))
        # Anchor panel behind the split insert. Panel spring envelope includes
        # the moulded lugs, with no reliance on them for case retention.
        panel=yzrect(-9.25,-7.25,117,54,13.9,25.1)
        aperture=join(yzrect(-10,-7,117,54,7.1,19.21),
                      yzrect(-10,-7,117,54,4.06,22.89),
                      yzrect(-10,-7,121.2,54,1.98,19.21))
        j.add('Clip','43020  /  2 mm panel cutout datum',panel.cut(aperture),
              ARCTIC,'Signals')
    end=10.94 if j.A else -13.83
    stem=22 if j.A and not j.tail else (15 if j.tail else -22)
    for k,net in enumerate(SIGNALS,1):
        if k>10 or (j.tail and k in (3,4,5,6)):
            continue
        yz=115.5+3*((k-1)//6),46.5+3*((k-1)%6)
        # Alias numbers only. Moulded order and wipe require supplier mapping.
        j.add('S'+str(k),'S'+str(k)+'  /  '+net,
              pinx(min(end,stem),yz,.75,abs(stem-end)),GOLD if k in (1,2) else BLUE,
              'Signals','Insulated feed gauge')
    if j.A:
        # Spring plunger is reached from the rear, beyond the keeper ear.
        thrust=Part.makeCylinder(.85,42.81,V(9,124.19,52),Y)
        thumb=block(8,124.19,51.05,10,125.75,52.95)
        j.add('Release','43025 • rear captive release',join(thumb,thrust),TEAL,'Signals',
              'Trapped service driver')
        sleeve=Part.makeCylinder(1.4,39.85,V(9,127.15,52),Y)
        j.add('Sleeve','Separate sealed cable-free release guide',
              sleeve.cut(Part.makeCylinder(.98,40.5,V(9,127,52),Y)),
              STEEL,'Signals','Rod guide with captive end stop')
        j.wall(sleeve)
    j.add('Plug','J9107  /  coded tail' if j.tail else 'Micro-Fit  /  S1–10',
          body,GRAPHITE,'Signals','43025-1200' if j.A else '43020-1200')
    if not j.tail:
        j.add('Bundle','Signal pairs to service bundle',
              yzrect(22*n,28*n,117,54,8,17.6),BLUE,'Signals','Laced exit')


def branches(j):
    assert j.unit=='Source1' and j.A
    for k,y,z,net,color in POWER[2:]:
        j.add(k+'Splice',k+'  /  '+net+'  /  through and splice allowance',
              pinx(28,(y,z),2.25,30),color,'Trunk','10 AWG jacket envelope')
    j.add('Trough','Ten signal continuations',yzrect(28,58,117,54,8,17.6),
          BLUE,'Signals','Laced exit')


def latches(j):
    """Two cam-draw cartridges. +Z access to both; the rear of H03 is blind."""
    for i,y in enumerate((3.65,170.35),1):
        dy=1 if i==1 else -1
        def pin(x,z,r,length):
            return Part.makeCylinder(r,length,V(x,y,z))
        def plank(a,b,w,z,h):
            return block(a,y-w/2,z,b,y+w/2,z+h)
        def add(k,title,s,c):
            j.add(k+str(i),('Front' if i==1 else 'Rear')+'  /  '+title,
                  s,c,'Latch','Captured cold-service draw')
        def flange(a,b,z):
            return plank(a,b,6.70,z,2.25)
        if j.A:
            for h in (53,64.75):
                add('Keeper'+str(int(h)), 'keeper ear and backing',
                    flange(4,10.7,h).cut(pin(7.3,h-.1,1.72,3)),TEAL)
            add('Cross','retractable keeper pin',
                join(pin(7.3,53,1.65,14),pin(7.3,67,2.65,.75)),STEEL)
            continue
        for h in (53,64.75):
            add('Jaw'+str(int(h)), 'stationary clevis and backing',
                flange(-17.5,-4,h).cut(pin(-13.3,h-.1,1.85,3)),NAVY)
        # The slider runs in Y between its two shoes. The eccentric roller runs
        # in a transverse slot in the spring shoe, not in a tight round bore.
        tongue=plank(-9.2,10.32,5.18,57.5,5)
        tongue=tongue.cut(pin(7.3,57,1.78,6))
        spring=plank(-11.65,-9.2,4.8,57.5,5)
        c=-13.3-j.g.grip
        # Close the slot with end webs outboard of the required roller travel.
        shoe=plank(-17.65,-11.65,6.25,56,8).cut(plank(c-1.46,c+1.46,5.48,55,10))
        # The M3 extension takes the long approach first. The load-bearing
        # draw cam is a separate operation after that spindle is at datum.
        stud=pinx(-9.2,(y,60),1.5,12.6)
        add('Thread','M3 approach thread envelope',stud,BRASS)
        add('Tongue','captured draw tongue',tongue.cut(stud),STEEL)
        add('Compliance','preload spring pack envelope',spring,BRASS)
        add('Shoe','transverse eccentric slot',shoe,TEAL)
        reach=104 if j.head and i==2 else 67
        angle=radians(8)
        eccentric=Part.makeCylinder(1.36,8.8,V(-13.3-j.g.grip*cos(angle),
                                            y+dy*j.g.grip*sin(angle),55.6))
        axle=join(pin(-13.3,53,1.78,2.6),eccentric,
                  pin(-13.3,64.4,1.78,reach-64.4))
        add('Cam','over-centre cam and spindle',axle,STEEL)
        add('Lock','captive interlock sleeve',
            pin(-13.3,reach,2.92,1.45).cut(pin(-13.3,reach-.1,1.1,3)),GOLD)
        for n,net in enumerate(('DOCK','HEALTH')):
            h=67.2+n*1.48
            add('Monitor'+str(n+1),'isolated '+net+' latch contact',
                plank(-9.42,-4.2,4.1,h,1.12),LIME if n else BLUE)
        if j.head and i==2:
            j.wall(plank(-7.1,-3.9,6.80,52.82,17.35))
            j.wall(pin(-13.3,98.7,1.95,6))


def carrier_reserve():
    data={}
    def add(unit,family,key,title,s,color):
        data['CS_'+key]=Piece(unit,family,'CS_'+key,title,color,s)
    carrier(add)
    return data
