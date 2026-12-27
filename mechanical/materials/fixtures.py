"""Optional hardware studies for the occupied #55 frame. No change to fitted circuits."""
from dataclasses import replace
from math import pi,cos,sin,radians,hypot
from assemble import V,Part,App,apply,bounds,positive,pose,Piece
from jointparts import (block,join,pinx,annulus,STEEL,NAVY,TEAL,ARCTIC,ROSE,GOLD,
                        GRAPHITE,RED,BLUE,VIOLET,BRASS)
from loom import X,Y,Z
import carrier as ca

SLOT='Head/JB_Insert'
BASE='S98603'


def panel(x,u,y,z,d,h,r):
    return ca.soften(block(x,y-d/2,z-h/2,u,y+d/2,z+h/2),X,r)


def proxy(unit,k,q,title,color,stock,family):
    assert q.isValid() and q.Solids,k
    return Piece(unit,family,k,title,color,q,stock)


def sense(stock,gap=0.):
    """A separate contact on the first occupied slot. No shared follower.

    The seated strike is fixed in the station frame. Translate *all* head
    parts together for the withdrawal test. Bare pressure contacts remain
    inside the moving shoe, and the mounting relief is behind both seals.
    """
    assert 0<=gap<=12
    head_support=stock[SLOT]
    a={}
    def add(k,q,title,c,grade):
        p=proxy('Head',BASE+k,q,title,c,grade,'Independent station-one contact')
        a[p.uid]=p
    x,y,z=-10,75.6,32.
    r=min(.90,gap)
    tip=min(.20,r)
    pocket=panel(-7.1,-.88,y,z,6.50,7.50,.65)
    frame=head_support.shape.cut(pocket)
    assert frame.isValid() and len(frame.Solids)==1
    a[SLOT]=replace(head_support,shape=frame,title='B pressure insert with S98603 bore')
    body=panel(x,-1.06,y,z,6,7,.40)
    aperture=block(-9.50,73.15,29.0,-2.18,78.05,35.0)
    skin=body.cut(aperture).cut(pinx(-3,(y,z),1.23,2.1))
    # A bonded collar bears against the rear edge of the insert. Do not
    # transfer the plunger force through the potting around the terminals.
    bezel=panel(-7.85,-7.,y,z,7.8,8.8,1.15).cut(body)
    add('Bezel',bezel,'Rear shoulder • independent retention',NAVY,'PEEK')
    fill=panel(-7,-1.06,y,z,6.50,7.50,.65).cut(body)
    add('Bond',fill,'Metered 0.25 peripheral adhesive space',TEAL,'Epoxy')
    for j,yp in enumerate((74.05,77.15),1):
        sleeve=annulus(-8.30,(yp,z),.235,.45,1.88)
        add('Barrel'+str(j),sleeve,'Spring barrel '+str(j),GOLD,'Au')
        contact=join(pinx(-7.60+tip,(yp,z),.22,1.41),
                     pinx(-6.22+tip,(yp,z),.34,.27))
        add('Tip'+str(j),contact,'Recessed gold switch point '+str(j),GOLD,'Au')
        # Leave toward -Z in this narrow window between the K2501 body
        # and the B insert. The two collars must be separately sealed.
        lead=join(block(-9.25,yp-.40,29.0,-8.30,yp+.40,z+.20),
                  block(-9.25,yp-.40,23.80,-8.45,yp+.40,29.2))
        skin=skin.cut(block(-9.25,yp-.40,28.4,-8.45,yp+.40,29.2))
        add('Exit'+str(j),lead,'Insulated S98603.'+str(j)+' termination and side exit',
            ARCTIC,'Harness')
    for j,zz in enumerate((30.05,33.95),1):
        q=annulus(-9.5,(y,zz),.42,.67,3.75+r)
        add('Return'+str(j),q,'Return spring allowance '+str(j),STEEL,'17-7')
    shoe=block(-5.75+r,73.7,29.23,-4.68+r,77.5,34.77)
    stem=pinx(-4.75+r,(y,z),.70,4.75)
    add('Nose',join(shoe,stem),'Insulated plunger • 0.90 full travel',TEAL,'PEEK')
    add('Bridge',block(-5.95+r,73.50,31.55,-5.75+r,77.70,32.45),
        'Internal floating bridge, no conductor through the seal',GOLD,'Au')
    add('Seal',annulus(-2.18,(y,z),.70,1.23,1.12),
        'Wiper and rear seal budget',ROSE,'VMQ')
    add('Box',skin,'Insulated switch shell and protected cable outlets',BLUE,'PEEK')
    for i in range(3):
        uid='Source'+str(i+1)
        cx=i*86
        # Each source carries the same integral, electrically dry boss.
        p=proxy(uid,BASE+'Strike',panel(cx,cx+1,75.60,32.,5.,6.,.50),
                'Moulded A strike, identical at every station',ARCTIC,'PEEK','Insulated targets')
        a[p.uid]=p
    return a


def installation(stock,detail,packed):
    out=stock.copy()
    for k,p in detail.items():
        if packed:
            transform=pose(p.unit,True).multiply(pose(p.unit,False).inverse())
            p=replace(p,shape=apply(p.shape,transform))
        assert k==SLOT or k not in out,k
        out[k]=p
    return out


def blind(stock):
    """A storage cap cannot assert the dedicated station-one switch."""
    k='CoverB/JA_Insert'
    p=stock[k]
    # The cap faces -Y when packed. Pick up 0.85 behind its blind face.
    tool=Part.makeCylinder(2.25,1.05,V(223.4,262.8,38.),Y)
    q=p.shape.cut(tool)
    assert q.isValid() and q.Volume<p.shape.Volume-10 and len(q.Solids)==1
    return replace(p,title='Recessed guard • S98603 remains free',shape=q)


class Damping:
    """Two pairs on the same existing bus tabs. Direct dielectrics and stampings.

    All dimensions are assembly maxima or fixture allowances. The capacitor
    must be reflowed onto the split tabs *before* the axial pressure clips.
    The individual test pickups stay on the device side of the tie.
    """
    def __init__(self,parts):
        self.parts=parts.copy()
        self.active=set()
        self.removed={}
        self.touch=[]
        self.place()
    def drop(self,k):
        self.removed[k]=self.parts.pop(k)
    def add(self,k,q,t,c,code):
        assert k not in self.parts
        self.parts[k]=proxy('Source1',k,q,t,c,code,'Optional 80 V insert')
        self.active.add(k)

    def place(self):
        for hv in (False,True):
            for i,x in enumerate((62.,73.5) if hv else (61.5,73.5),1):
                k=('LocalC' if hv else 'Boost')+str(i)
                for end in ('','Wrap','Valve'):
                    self.drop(k+end)
                self.one(k,hv,x)
        self.plates()
    def one(self,k,hv,x):
        z=79.80 if hv else 31.60
        face=123.5 if hv else 68.65
        s=-1 if hv else 1
        def cylinder(d,t0,t1):
            return Part.makeCylinder(d/2,t1-t0,V(x,face+s*t0,z),Y*s)
        def box(x0,x1,t0,t1,z0,z1):
            y0,y1=sorted((face+s*t0,face+s*t1))
            return block(x+x0,y0,z+z0,x+x1,y1,z+z1)
        # The 12.8 ±0.5 vibration variant also has a 0.30 terminal
        # allowance. A 3.50-deep platform gauge is independent of the can.
        square=box(-5.25,5.25,.30,3.5,-5.25,5.25)
        body=join(square,cylinder(10.5,3.3,13.6))
        shell=join(box(-5.40,5.40,.30,3.5,-5.40,5.40),cylinder(11.10,3.3,13.6))
        # Three exposed terminal areas per polarity. Only the centre tab
        # is treated as functional. The flanking electrodes get isolated
        # coupons until the supplier defines the copper and paste layout.
        withhold=[]
        for sign,end in ((1,'P'),(-1,'N')):
            tag=k+end
            z0,z1=sorted((2.25*sign,5.60*sign))
            metal=box(-.75,.75,0,.30,z0,z1)
            self.add(tag+'Tab',metal,end+' solder tail max H1.50',GOLD,'Au')
            lo,hi=sorted((1.30*sign,5.95*sign))
            pad=box(-1.00,1.00,-.45,0,lo,hi)
            self.add(tag+'Land',pad,end+' split C11000 reflow shoe',BRASS,'Cu')
            self.touch.extend([(tag+'Tab',k),(tag+'Tab',tag+'Land')])
            for j,c in enumerate((-1.68,1.68),1):
                ledge=box(c-.51,c+.51,-.42,.30,lo,hi)
                self.add(tag+'Aid'+str(j),ledge,'Optional stabilizer and isolated pad',
                         ARCTIC,'Insulated copper')
            reach=(124.55-face if hv else face-67.50)
            pin=Part.makeCylinder(.425,reach-.45,V(x,face-s*.45,(79.45 if hv else z)+sign*2.5),-s*Y)
            self.add(tag+'Stem',pin,'Weld root to existing protected post',GOLD,'Cu')
            self.touch.extend([(tag+'Land',tag+'Stem'),(tag+'Stem',tag)])
            withhold.extend([box(-1.0,1.0,-.46,.3,lo,hi),
                             box(-2.20,-1.16,-.46,.3,lo,hi),
                             box(1.16,2.20,-.46,.3,lo,hi)])
        support=box(-2.50,2.50,-.45,.30,-5.95,5.95).cut(withhold)
        self.add(k+'Islands',support,'Six isolated cups on molded carrier',TEAL,'PEEK')
        self.add(k,body,'Maximum case and square base',BLUE,'GYC1K560MCW1GS')
        self.add(k+'Wrap',shell.cut(body),'Independent insulation under existing clamp',TEAL,'PEEK')
        length=3.8 if hv else 4.5
        self.add(k+'Valve',cylinder(11.1,13.6,13.6+length),
                 'Valve passage • keep empty',ARCTIC,'Keep empty')
        self.touch.extend([(k,k+'Wrap'),(k+'Wrap','LocalBridge' if hv else k+'Band')])

    def plates(self):
        for k in ('LocalBridge','LocalHV_LOCAL','LocalPGND','LocalLiner'):
            self.drop(k)
        # Shift the clamp centre by 0.35 to clear the protected terminal
        # deck. Keep the existing posts at Z76.95 / 81.95. Narrow both
        # upper lands to leave the resistor row and M03 clear.
        bridge=block(56.3,113.1,73.30,80.,119.10,85.90)
        for i,x in enumerate((62.,73.5),1):
            bridge=bridge.cut(Part.makeCylinder(5.55,7,V(x,112.9,79.80),Y))
            k='LocalC'+str(i)+'N'
            ext=Part.makeCylinder(.425,.22,V(x,127.78,76.95),Y)
            post=join(self.parts[k].shape,ext)
            self.drop(k)
            self.add(k,post,'Extended return landing',GOLD,'Cu')
        self.add('LocalBridge',bridge,'Outer C11000 isolation bracket',TEAL,'PEEK')
        mould=block(60.30,126.60,75.40,74.60,128.80,86.30)
        for side,y,z,x1,x2,u,v in (
                ('HV_LOCAL',127.10,81.95,68.35,70.55,126.80,128.90),
                ('PGND',128.30,76.95,62.10,63.90,128.40,130.05)):
            q=join(block(60.8,y-.30,z-1.10,74.35,y+.30,z+1.10),
                   block(61,y-.30,z+1.10,70.55,y+.30,86.5),
                   block(x1,y-.30,86.5,x2,y+.30,87.05),
                   block(x1,u,87.05,x2,v,88.90))
            self.add('Local'+side,q,side+' • protected split-pair tab',BRASS,'Cu')
            mould=mould.cut(q)
            for i,x in enumerate((62.,73.5),1):
                mould=mould.cut(Part.makeCylinder(.5,2.7,V(x,126.4,z),Y))
                endpoint='LocalC'+str(i)+('P' if side=='HV_LOCAL' else 'N')
                self.touch.extend([(endpoint,'Local'+side),
                                   (endpoint,endpoint+'Dry'),(endpoint,endpoint+'Drain')])
        self.add('LocalLiner',mould,'0.60 interplate separation',TEAL,'PEEK')

GUIDES=((42.,18.5,2.5,.95),(111.50,77.,2.,-.95))
BIAS=((76.,67.8),(84.,67.8))


def keyed(src,packed):
    """Mutually exclusive #59 variant. Old monitor field must be disconnected.

    Offset the bores in both guide inserts in opposite directions. The
    cabinet and shutter coordinates stay fixed. New and old guides cannot
    be simultaneously re-centered. Mechanical interlocking before extension
    and the cavity order are provisional.
    """
    active={}
    def direct(k,t,q,code=None):
        p=src[k]
        if packed:
            q=apply(q,pose(p.unit,True).multiply(pose(p.unit,False).inverse()))
        assert q.isValid() and q.Solids,k
        active[k]=replace(p,title=t,shape=q,part=code if code else p.part)
    def remove(k,holes):
        p=src[k]
        q=p.shape
        if packed:
            tr=pose(p.unit,True).multiply(pose(p.unit,False).inverse())
            holes=[apply(s,tr) for s in holes]
        t=q.cut(holes)
        assert t.isValid() and t.Volume<q.Volume and len(t.Solids)==len(q.Solids),k
        active[k]=replace(p,title='AC1 pocket • '+p.title,shape=t)
    tools=[]
    for i,(center,z,r,dy) in enumerate(GUIDES,1):
        y=center+dy
        start=-87.7 if packed else -82.40
        end=join(pinx(start,(y,z),r,5.95),
                 Part.makeCone(r,r-1.2,1.50,V(start+5.95,y,z),X))
        direct('Inverter/DC_Guide'+str(i),'AC1 retractable keyed pilot',end)
        for u,h,x,clearance,key in (('Inverter',2.9,-83.,.15,'Eye'),('Head',6.85,-79.9,.19,'Socket')):
            body=pinx(x,(center,z),r+1.8,h).cut(pinx(x-.10,(y,z),r+clearance,h+.20))
            direct(u+'/DC_'+key+str(i),'AC1 hard key • offset sleeve',body,'PEEK')
        tools.append(pinx(-88.2,(y,z),r+.15,6))
    remove('Inverter/K215',tools)
    for u,x,v in (('Head',-78,-76),('Inverter',-83,-80)):
        direct(u+'/DC_Monitor','Old 12 V field blank • molded dielectric',
               block(x,74,13,v,86,20),'PEEK')
    # The original monitor backing stays isolated behind the blank.
    # Abandon its vias. No duplicate 12 V spring or pad remains.
    for i,(y,z) in enumerate(BIAS,1):
        label=('3V3 guard' if i==1 else 'Separate return')+' • passive until full seat'
        pin=join(pinx(-80,(y,z),.45,.5),pinx(-79.5,(y,z),.77,3.5),
                 pinx(-76,(y,z),1,.5))
        pad=join(pinx(-83,(y,z),.7,2.3),pinx(-80.7,(y,z),1.25,.7))
        direct('Head/DC_J405.'+str(i),label,pin,'P70-1020045R')
        direct('Inverter/DC_J405.'+str(i),label,pad,'Au')
    remove('Head/DC_Carrier',[pinx(-79,v,1.03,4) for v in BIAS])
    remove('Head/MECH_Frame021',[pinx(-77,v,1.03,1.65) for v in BIAS])
    remove('Inverter/DC_Carrier',[pinx(-84,v,1.27,5) for v in BIAS])
    return active
