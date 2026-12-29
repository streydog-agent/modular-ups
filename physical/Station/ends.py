"""End spreaders, flush exterior fasteners, fan cassette and guarded openings."""
from math import sin,cos,radians
from sheet import Plate,Metal
from solid import *
from structure import AL6
from jackets import FAN


class End(Plate):
    def __init__(self,front):
        self.front=front
        self.s=1 if front else -1
        self.y=.7 if front else 203.3
        self.plane=self.y+1.5*self.s
        self.key='Front' if front else 'Back'
        # +Z through plate, +Y up. Front uses reversed transverse X.
        if front:
            outline=[(1.,.6),(125.,.6),(125.,37.5),(80.,37.5),(80.,56.8),(1.,56.8)]
        else:
            outline=[(1.,.6),(125.,.6),(125.,85.1),(1.,85.1)]
        profile=prism([(-self.s*x,z,0.) for x,z in outline],1.5*Z)
        super().__init__(Metal(thickness=1.5),(0,self.y,0),-self.s*X,Z,self.s*Y,profile)
    def punch(self,tag,x,z,d,cs=0.):
        self.drill(tag,-self.s*x,z,d,cs)
    def slot(self,x0,x1,z,h,r=None):
        left=min(-self.s*x0,-self.s*x1)
        self.window(roundrect(left,z-h/2,-.1,x1-x0,h,self.t+.2,r or h/2-.02))
    def corners(self,m,tray,lid=None):
        for j,x in enumerate((4.45,121.55)):
            key=self.key+('L' if j==0 else 'R')
            low=self.front and j==1
            top=(37.5 if low else 56.8) if self.front else 85.08
            s=self.s
            y=self.plane+s*3.6
            post=block(x-2.25,y-3.6,4.,x+2.25,y+3.6,top)
            if not self.front:
                # Keep the R1.50 hood bend free even with a little form error.
                edge=2.20 if not j else 123.80
                sign=1. if not j else -1.
                relief=prism([(edge-.1*sign,y-3.7,83.15),(edge+2.05*sign,y-3.7,85.30),
                              (edge-.1*sign,y-3.7,85.30)],7.4*Y)
                post=bore(post,relief)
            rows=(9.,32.) if low else ((10.,51.) if self.front else (10.,49.,78.))
            for i,z in enumerate(rows):
                p=V(x,self.y,z)
                self.punch(key+' Post',x,z,2.25,4.484)
                post=bore(post,cyl(2.,p+1.4*s*Y,5.4*s*Y))
                m.add(key+'Face'+str(i),key+' • face M2',
                      screw(2.,p+.04*s*Y,6.*s*Y,flat=True,head=4.,hexsize=1.30),
                      STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
            rows=(16.,25.) if low else ((19.,42.) if self.front else (19.,42.,68.))
            side=1 if j==0 else -1
            for i,z in enumerate(rows):
                p=V(1. if j==0 else 125.,y,z)
                frame=tray if z<56.8 else lid
                if frame is None:
                    continue
                frame.drill(key+' side','wall',p,side*X,3.,4.484)
                post=bore(post,cs(2.,2.54,p+1.19*side*X,4.7*side*X))
                m.add(key+'Side'+str(i),key+' • side M2',
                      screw(2.,p+.04*side*X,5.*side*X,flat=True,head=4.,hexsize=1.30),
                      STEEL,SS,PURCHASE,'DIN 7991 M2 x 5')
            m.add(key+'Post',key+' • edge rail',post,AL,AL6,CUT,'ST-'+key+'Post')
    def inlet(self):
        # No side perforations into comb or battery wiring. All openings face
        # forward. Keep the pressure drop visible as a qualification item.
        for z in (37.,42.6,48.2,53.8):
            self.slot(34.2,72.20,z,3.9)
        for z in (4.6,10.2,15.8,21.4,27.,32.6):
            self.slot(105.,118.,z,3.9)
        for z in (5.,10.6,16.2,21.8,27.,32.6):
            self.slot(36.,43.5,z,3.9)
    def fan(self,m):
        # Maximum transverse opening 39. Outer shoulders remove blade access
        # and clear all four countersunk fan mounting points.
        for i in range(-3,4):
            z=i*5.35
            span=min(19.5,28.3-abs(z)-1.85)
            self.slot(64.-span,64.+span,27.+z,3.90)
        m.merge(blower(),basis=(V(64.,201.8,27.),X,Z,-Y))
        for i,(a,b) in enumerate(((-16.,-16.),(16.,16.),(16.,-16.),(-16.,16.))):
            self.punch('Fan',64.+a,27.+b,3.5,5.984)


def vane():
    def part(rad,az,z,half):
        a=radians(az)
        return V(rad*cos(a),rad*sin(a),z+half)
    profiles=[]
    for radius,t,lo,hi in ((9.1,3.,5.9,15.6),(13.,-3.,6.,15.9),(18.25,-17.,6.5,16.2)):
        edge=[part(radius,t-17,lo,-.30),
              part(radius,t+17,hi,-.30),part(radius,t+17,hi,.30),
              part(radius,t-17,lo,.30)]
        profiles.append(Part.makePolygon(edge+[edge[0]]))
    return Part.makeLoft(profiles,True,True)


def blower():
    """9GA0412P6G001. Local +Z suction, flat W0 exhaust under grille."""
    m=Model('B1401','Cooling')
    housing=union(roundrect(-20.,-20.,0.,40.,40.,4.,3.9),
                  roundrect(-20.,-20.,16.,40.,40.,4.,3.9),
                  cyl(39.2,(0,0,3.97),12.06*Z))
    housing=bore(housing,cyl(37.9,(0,0,-.1),20.2*Z))
    hub=cyl(21.,(0.,0.,.45),3.2*Z)
    arms=[]
    for i,t in enumerate((12.,84.,156.,228.,300.)):
        bar=block(8.,-4.5,.7,19.15,-3.,3.15)
        bar.rotate(O,Z,t)
        arms.append(bar)
    housing=union(housing,hub,*arms)
    housing=bore(housing,block(14.,-9.75,2.95,21.,-3.45,4.7))
    for i,(a,b) in enumerate(((-16.,-16.),(16.,16.),(16.,-16.),(-16.,16.))):
        housing=bore(housing,cyl(3.50,(a,b,-.1),20.2*Z))
        m.add('FanBolt'+str(i),'Exhaust • M3 short flush',
              screw(3.,V(a,b,-1.46),8.*Z,flat=True,head=5.5,hexsize=1.8),
              STEEL,SS,PURCHASE,'M3 x 8 90° d5.5')
        nut=regular(5.5,V(a,b,4.),2.4*Z,phase=(15. if a*b>0 else -15.))
        nut=bore(nut,cyl(3.,(a,b,3.9),2.6*Z))
        m.add('FanNut'+str(i),'Exhaust • M3 nut',nut,STEEL,SS,PURCHASE,'DIN 934 M3')
    m.add('B1401','B1401 • 40 x 40 x 20 axial',housing,BLACK,'UL fan resin',
          PURCHASE,'9GA0412P6G001',origin='San Ace 40GA p29')
    rotor=cyl(20.8,(0,0,4.1),13.3*Z)
    blade=vane()
    blades=[]
    for angle in range(0,360,45):
        b=blade.copy()
        b.rotate(O,Z,angle)
        blades.append(b)
    m.add('B1401Impeller','B1401 • rotor allowance',union(rotor,*blades),
          '414D58','UL fan resin',PURCHASE,'Included with B1401',
          note='Rotor and vanes are clearance geometry. Do not infer flow from CAD.')
    return m


def ends(m,tray,lid=None):
    front,rear=End(True),End(False)
    front.corners(m,tray,lid)
    rear.corners(m,tray,lid)
    front.inlet()
    rear.fan(m)
    return front,rear


def probe(m):
    # 3.8 x 6.0 x 3.0 maximum with the vendor tail pitch. The wire owner
    # starts at the shoulder and accounts for retained length to a splice.
    n=roundrect(61.37,5.,46.5,3.80,6.,3.,1.35)
    # At both off-centre exits the corner radius alone would leave .063825.
    n=union(n,*[cyl(.82,(x,9.9,48.),1.1*Y) for x in (62.,64.54)])
    m.add('RT1401','Inlet • insulated 10k NTC',n,BLACK,'epoxy',PURCHASE,
          'NTCLE100E3103JB0',origin='Vishay 29049 p2')
    fork=[]
    for x in (59.32,66.02):
        fork.append(block(x,2.20,41.75,x+1.20,10.80,54.8))
        for sign,level in ((-1,42.60),(1,53.80)):
            path=[(.40,level+sign*2.40),(.70,level+sign*2.40),
                  (.70,level+sign*1.7),(2.4,level+sign*1.7),
                  (2.40,level-sign*.75),(.35,level-sign*.75)]
            fork.append(prism([(x,y,z) for y,z in path],1.2*X))
    for z in (45.25,49.5):
        fork.append(block(60.4,8.3,z,66.2,10.8,z+1.25))
    for x in (60.52,65.17):
        fork.append(block(x,8.65,46.,x+.85,10.8,50.))
    # Axial lips retain the bead independently of wire stiffness.
    fork.append(block(60.4,4.15,47.45,66.2,5.00,48.55))
    for x in (60.52,65.17):
        fork.append(block(x,10.80,45.90,x+.85,11.85,50.00))
    fork.append(block(61.0,11.,47.10,65.80,11.85,48.90))
    fork[-1]=bore(fork[-1],*[cyl(.95,(x,10.95,48.),1.*Y) for x in (62.,64.54)])
    clip=union(*fork)
    assert len(clip.Solids)==1
    m.add('InletClip','Inlet • four-point insulated clip',clip,
          ACCENT,'PA66 V-0','mould','ST-NTC-clip',
          note='Retain behind front grille. Characterise clip bias and self-heating.')


def fan_relief(m,plate):
    core=block(85.,194.50,12.8,90.,201.80,27.65)
    # A common flat pressure land avoids 0.10 webs between four grooves.
    grooves=[block(84.8,198.-FAN/2,17.55,90.2,198.+FAN/2,23.05)]
    split=block(84.5,194.4,12.5,90.5,198.,28.)
    frame=bore(core,*grooves)
    a=frame.common(split)
    b=bore(frame,split)
    for i,z in enumerate((15.25,25.20)):
        p=V(87.5,203.3,z)
        plate.punch('Fan exit M2',87.5,z,2.25,4.484)
        a=bore(a,cyl(2.,p-5.2*Y,-3.8*Y))
        b=bore(b,cyl(2.25,p-1.4*Y,-4.*Y))
        m.add('FanClipBolt'+str(i),'Fan • relief M2',
              screw(2.,p-.04*Y,-8.*Y,flat=True,head=4.,hexsize=1.30),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 8')
    m.add('FanClipA','Blower • compressible pressure jaw',a,SKIRT,GF,CUT,'ST-Fan-a')
    m.add('FanClipB','Blower • lead support',b,ACCENT,'silicone V-0','mould','ST-Fan-b',
          note='Match relief height to the four integral jackets after measurement.')
