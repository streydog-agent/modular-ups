"""End spreaders, flush exterior fasteners, fan cassette and guarded openings."""
from math import sin,cos,radians
from sheet import Plate,Metal
from solid import *
from structure import AL6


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
            top=(37.2 if low else 56.8) if self.front else 85.08
            s=self.s
            y=self.plane+s*3.6
            post=block(x-2.25,y-3.6,4.,x+2.25,y+3.6,top)
            rows=(9.,32.) if low else ((10.,51.) if self.front else (10.,49.,78.))
            for i,z in enumerate(rows):
                p=V(x,self.y,z)
                self.punch(key+' Post',x,z,2.2,4.58)
                post=bore(post,cyl(2.,p+1.4*s*Y,5.4*s*Y))
                m.add(key+'Face'+str(i),key+' • face M2',
                      screw(2.,p+.04*s*Y,6.*s*Y,flat=True,head=4.,hexsize=1.25),
                      STEEL,SS,PURCHASE,'DIN 7991 M2 x 6')
            rows=(16.,25.) if low else ((19.,42.) if self.front else (19.,42.,68.))
            side=1 if j==0 else -1
            for i,z in enumerate(rows):
                p=V(1. if j==0 else 125.,y,z)
                frame=tray if z<56.8 else lid
                if frame is None:
                    continue
                frame.drill(key+' side','wall',p,side*X,2.2,4.58)
                post=bore(post,cs(2.,2.54,p+1.19*side*X,4.7*side*X))
                m.add(key+'Side'+str(i),key+' • side M2',
                      screw(2.,p+.04*side*X,5.*side*X,flat=True,head=4.,hexsize=1.25),
                      STEEL,SS,PURCHASE,'DIN 7991 M2 x 5')
            m.add(key+'Post',key+' • edge rail',post,AL,AL6,CUT,'ST-'+key+'Post')
    def inlet(self):
        # No side perforations into comb or battery wiring. All openings face
        # forward. Keep the pressure drop visible as a qualification item.
        for z in (37.,42.6,48.2,53.8):
            self.slot(34.2,77.8,z,3.9)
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
            self.punch('Fan',64.+a,27.+b,3.5,6.10)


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
