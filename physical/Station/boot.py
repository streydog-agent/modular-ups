"""Battery plug and receptacle. The same local frame is used in the pack tray.

The deployed X,Z centre is (59.50,79.00). Mate along U with the battery
conductors running 15 degrees downhill into the 10 AWG landing channel.
"""
from math import sin,cos,radians,degrees,acos,pi
from datums import BOOT,BOOT_HEIGHT,PITCH_UP,BATTERY,MF_HEIGHT,THERMAL,boot_point
from connectors import power,micro
from solid import *


C=cos(radians(PITCH_UP))
S=sin(radians(PITCH_UP))
U=V(C,0,-S)
W=V(S,0,C)
BASIS=(V(BOOT,0,BOOT_HEIGHT),U,Y,W)
ACTIVE=(4,5,9,10)


class Bend:
    """C1 circular bends between true cylindrical tangents in 3D."""
    def __init__(self,p,t,d,ref):
        self.p=V(p)
        self.t=V(t).normalize()
        self.d=d
        self.tag=ref
        self.shapes=[]
        self.length=0.
        self.rows=[]
        self.row('Start',0.,0.)
    def row(self,op,r,a):
        self.rows.append((self.tag,op,r,round(a,6),
                          *[round(k,6) for k in (*self.p,*self.t)],round(self.length,5)))
    def line(self,length):
        assert length>1.e-6,length
        self.shapes.append(cyl(self.d,self.p,self.t*length))
        self.p=self.p+length*self.t
        self.length+=length
        self.row('Straight',0.,0.)
    def toward(self,side,r,angle):
        assert abs(self.t.dot(side))<1.e-5
        n=self.t.cross(side).normalize()
        axis=self.p+r*side
        wire=Part.Face(Part.Wire(Part.makeCircle(self.d/2,self.p,self.t)))
        self.shapes.append(wire.revolve(axis,n,angle))
        rotation=App.Rotation(n,angle)
        self.t=rotation.multVec(self.t)
        self.p=axis+rotation.multVec(self.p-axis)
        self.length+=r*radians(angle)
        self.row('Bend',r,angle)
    def shift(self,side,r,offset):
        initial=self.t
        a=degrees(acos(1.-offset/(2*r)))
        self.toward(side,r,a)
        self.toward((initial-self.t*cos(radians(a))).normalize(),r,a)
        assert (initial-self.t).Length<1.e-5
    def finish(self,m):
        shape=union(*self.shapes)
        assert len(shape.Solids)==1 and abs(shape.Volume-pi*(self.d/2)**2*self.length)<.001
        m.add(self.tag,self.tag+' • Ø'+str(self.d)+' bend allowance',shape,AMBER,
              'air','reservation',role='exclusion')
        return self.rows


def feeds():
    """Max 4 mm jacket sweep to landing. Harness owns the end preparation."""
    m=Model('Internal','Boot force lead access')
    table=[]
    for i,((y,z),dy,xc,yt) in enumerate(zip(BATTERY,(2.10,-1.40),(114.15,109.80),(43.,35.))):
        r=24.
        f=Bend(boot_point(20.60,y,z),U,4.,'JBAT2.'+str(i+1))
        f.line(1.40)
        f.shift(Y if dy>0 else -Y,r,abs(dy))
        f.line((xc-f.p.x-r*(1.-S))/C)
        f.toward(-W,r,90.-PITCH_UP)
        f.line(f.p.z-11.30-r)
        f.toward(-Y,r,90.)
        f.line(f.p.y-yt)
        table.extend(f.finish(m))
    return m,table


def moving():
    m=Model('Plug','Moving boot')
    contacts(m,True)
    body=block(-22.15,75.4,-17.9,-.15,102.8,5.45)
    tools=[]
    for y,z in BATTERY:
        tools.extend((block(-20.65,y-4.08,-4.45,.1,y+4.08,4.45),
                      cyl(4.55,(-22.35,y,0.),2.1*X)))
    tools.extend([block(-22.35,78.0,-16.9,-5.42,100.2,-8.12),
                  block(-22.35,80.0,-10.,-13.95,98.2,-5.4),
                  block(-5.45,81.045,-16.055,-3.4,97.155,-8.945),
                  block(-5.45,79.155,-14.53,-3.4,99.045,-10.47),
                  block(-3.42,78.0,-16.90,.12,100.2,-7.45),
                  block(-3.0,86.9,-8.90,.20,91.3,-6.50),
                  block(-1.45,87.0,-8.0,.30,91.2,-6.05),
                  cyl(2.84,(-11.55,77.80,1.2),11.8*X),
                  block(-11.65,99.40,-5.6,.1,102.05,1.85)])
    # Bottom access to thermal break-outs. Side runners hold the removable grip.
    outer=prism([(-43.60,75.4,-5.35),(-37.2,75.4,-5.35),
                 (-34.0,75.4,-17.90),(-22.15,75.4,-17.90),
                 (-22.15,75.4,5.45),(-43.60,75.4,5.45)],27.40*Y)
    tools.extend([block(-37.4,79.9,-16.90,-22.1,98.3,4.25),
                  block(-38.,79.,-5.0,-36.,99.2,4.25)])
    for y,z in BATTERY:
        tools.append(cyl(6.8,(-43.65,y,-.715),6.4*X))
    top=union(body,outer)
    lower=block(-44.,75.1,-18.2,-22.50,103.,-.001)
    for i,y in enumerate((78.45,99.75)):
        p=V(-40.65,y,5.45)
        tools.extend([cs(2.25,4.58,p+.02*Z,-5.48*Z),cyl(2.,p-5.40*Z,-4.95*Z)])
        m.add('Screw'+str(i),'Rear • grip screw',screw(2.,p-.04*Z,-10.*Z,
              flat=True,head=4.,hexsize=1.25),STEEL,SS,PURCHASE,'DIN 7991 M2 x 10')
    for i,y in enumerate((78.25,99.95)):
        p=V(-25.,y,-17.9)
        tools.append(cs(2.25,4.58,p-.01*Z,17.98*Z))
        tools.append(cyl(2.,p+17.90*Z,4.8*Z))
        m.add('CableScrew'+str(i),'Front • grip screw',
              screw(2.,p+.04*Z,22.*Z,flat=True,head=4.,hexsize=1.25),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 22')
    top=bore(top,*tools)
    m.add('Cap','Jaw lead breakout • removable clamp',top.common(lower),
          ACCENT,PBT,CUT,'ST-Plug-clamp')
    m.add('Shell','Battery plug • indexed carrier',bore(top,lower),SKIRT,PBT,CUT,
          'ST-Plug-case')
    return m


def contacts(m,plug):
    key='JBAT1' if plug else 'JBAT2'
    for i,(y,z) in enumerate(BATTERY):
        power(m,key+'.'+str(i+1),(0.,y,z),-1 if plug else 1,i==0)
        for j,s in enumerate((-1.,1.)):
            d=-1 if plug else 1
            nib=block(17.85*d,y+s*3.60,-1.08,18.68*d,y+s*4.08,1.08)
            m.add(key+'K'+str(i)+str(j),'PP • keyway retention',nib,ACCENT,
                  'retention compound',FORM,'Boot-nib')
    micro(m,'J110' if plug else 'J102_103',(0.,THERMAL[2],MF_HEIGHT),plug,5,
          ACTIVE,(X,Z,-Y))


def fixed():
    m=Model('Boot','Boot socket')
    contacts(m,False)
    upper=block(.15,75.4,-7.45,22.15,102.8,5.45)
    lower=block(.15,75.4,-17.75,12.65,102.8,-7.40)
    tools=[]
    for y,z in BATTERY:
        tools.extend((block(-.10,y-4.08,-4.45,20.65,y+4.08,4.45),
                      cyl(4.70,(20.6,y,0.),2.*X)))
    # Relief around the panel clip ends and rear harness. Housing is caught
    # on both sides of its moulded back rib. Release plunger crosses the gap
    # between the force shells rather than reaching through a jack opening.
    tools.extend((block(-.1,80.98,-16.42,10.30,97.22,-8.50),
                  block(-.1,78.0,-14.60,1.36,100.2,-10.40),
                  block(10.29,80.98,-16.90,11.05,97.22,-8.10),
                  block(-.1,87.0,-9.40,11.4,91.2,-5.15),
                  block(9.4,88.67,-6.60,11.45,89.53,6.),
                  block(7.0,87.20,3.50,13.7,91.00,6.)))
    for i in ACTIVE:
        row,col=divmod(i-1,5)
        tools.append(cyl(2.14,(10.80,THERMAL[col],-14.+row*3.),2.2*X))
    # First engage captive asymmetric guards, then the PP and Micro-Fit pair.
    base=union(upper,lower,cyl(2.6,(-10.80,77.8,1.2),11.20*X),
               block(-11.,99.6,-5.40,.40,101.85,1.65))
    m.add('Receiver','Battery • guarded inlet',bore(base,*tools),
          SHELL,GF,CUT,'ST-Boot-body')
    stem=block(9.56,88.78,-6.08,11.15,89.42,5.65)
    pad=block(7.15,87.35,5.65,13.55,90.85,6.15)
    m.add('Release','Micro-Fit • insulated lift release',union(stem,pad),
          AMBER,PEEK_BOOT,CUT,'ST-Boot-release',note='Relief between PP housings. Confirm travel.')
    return m


PEEK_BOOT='unfilled PEEK'


def deploy(m,plug,draw=0.):
    p,u,v,w=BASIS
    return m.merge(plug,basis=(p-u*draw,u,v,w),prefix=plug.name+'_')


def breakout():
    """Gauge the protected fanout inside the jaw plug in its local frame."""
    m=Model('Breakout','Moving boot • fan-out reserve')
    table=[]
    for y,z in BATTERY:
        m.add('Force'+str(y),'Force wire • OD 3.46 maximum in bundle',
              cyl(3.46,(-20.60,y,0.),-16.8*X),RED,'air','reservation')
        m.add('Bundle'+str(y),'Finished cable • OD 6.80',
              cyl(6.8,(-37.40,y,-.715),-6.20*X),BLUE,'air','reservation')
    for i,straight in zip(ACTIVE,(5.2,5.2,1.6,1.6)):
        row,col=divmod(i-1,5)
        y,z=THERMAL[col],-14.+3.*row
        target=V(-37.4,BATTERY[row][0]+( .80 if col==3 else -.80),-2.315)
        f=Bend((-13.80,y,z),-X,1.30,'J110.'+str(i))
        f.line(straight)
        delta=V(0.,target.y-y,target.z-z)
        f.shift(delta/delta.Length,8.0,delta.Length)
        f.line(f.p.x-target.x)
        table+=f.finish(m)
    return m,table


def feed_clamp(m,tray):
    """A split step holds uninterrupted conductors across X1011 and X1012."""
    stock=block(106.5,79.25,35.85,122.50,95.0,45.0)
    step=union(block(105.,79.,35.,114.15,89.45,46.),
               block(105.,89.45,35.,109.8,95.1,46.))
    ports=[]
    for i,(x,y) in enumerate(((114.15,86.70),(109.80,92.20))):
        ports.append(cyl(4.90,(x,y,35.75),9.45*Z))
        for j,sgn in enumerate((-1,1)):
            bush=ring(4.90,4.,V(x,y,35.85),9.15*Z).common(
                block(x,y-3.,35.6,x+3.*sgn,y+3.,45.2))
            m.add('Force'+str(i)+'Bush'+str(j),'Battery • matched half liner',bush,
                  ACCENT,'silicone V-0 50A','mould','ST-Bush',note='Gauge 4.00. Match to selected jacket.')
    stock=bore(stock,*ports)
    a=stock.common(step)
    b=bore(stock,step)
    spreader=m.items['Spreader']
    for i,z in enumerate((37.90,43.05)):
        p=V(125.,81.75,z)
        tray.drill('Battery relief M2','wall',p,-X,2.20,4.58)
        spreader.native.drill('Battery relief M2','wall',p-1.30*X,-X,2.25)
        clearance=cyl(2.25,p+.1*X,-12.*X)
        spreader.shape=bore(spreader.shape,clearance)
        m.items['WallBond'].shape=bore(m.items['WallBond'].shape,clearance)
        b=bore(b,clearance)
        a=bore(a,cyl(2.,p-10.80*X,-6.3*X))
        m.add('BootStrap'+str(i),'Board feed • clamp screw',
              screw(2.,p-.04*X,-16.*X,flat=True,head=4.,hexsize=1.25),
              STEEL,SS,PURCHASE,'DIN 7991 M2 x 16')
    spreader.native.shape=spreader.shape
    spreader.native.blank=bore(spreader.native.blank,*spreader.native.punches[-2:])
    for part,shape in (('Pressure',a),('Saddle',b)):
        m.add('Strain'+part,'X1011 / X1012 • '+part,shape,SKIRT,GF,CUT,'ST-'+part)
