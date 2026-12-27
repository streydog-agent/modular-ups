"""Cold transport variant. All dimensions in the packed reference frame, mm."""
from dataclasses import replace
from math import pi, sin, cos, radians
from assemble import App, Part, Piece, V, apply, bounds, pose
from jointparts import (block,join,NAVY,TEAL,GOLD,GRAPHITE,ARCTIC,RED,ROSE,
                        BLUE,STEEL,BRASS,VIOLET,LIME)
from loom import X,Y,Z
from case import rounded,frame

SHEET=1.016
ROOF=219+SHEET
WEB=.80
NIP=.12
RADIUS=4.00
CENTER=5.10
WALLTOP=196.
GRIP=(82.,212.)
TOP=ROOF+1.30
LOCS=tuple([(x,y) for x in (27.,113.,201.,287.) for y in (2.85,279.15)]+
           [(x,y) for x in (1.85,312.15) for y in (46.,141.,236.)])
PIVOTS=tuple((x,y) for x in (60.,293.) for y in (130.10,269.90))


def turn(q,c,axis,theta):
    rotation=App.Rotation(axis,theta)
    return apply(q,App.Placement(c-rotation.multVec(c),rotation))


def back(q):
    return Part.makeCompound([q]).mirror(V(0,141,0),Y).childShapes()[0]


def across(q):
    return Part.makeCompound([q]).mirror(V(157,0,0),X).childShapes()[0]


def disk(x,y,z,r,h):
    return Part.makeCylinder(r,h,V(x,y,z))


def ring(x,y,z,r,b,h):
    return disk(x,y,z,r,h).cut(disk(x,y,z-1,b,h+2))


def soften(q,axis,r):
    return q.makeFillet(r,[e for e in q.Edges if abs(abs(e.tangentAt(0).dot(axis))-1)<1e-6])


def band(x,y,z,w,r,t,angle,lower=False):
    """Extrude an exact annular sector across X. Upper angle starts vertical."""
    def point(radius,f):
        a=radians(f*angle)
        return V(x,y+radius*cos(a),z+radius*sin(a))
    o=r+t
    edges=[Part.Arc(point(o,0),point(o,.5),point(o,1)).toShape(),
           Part.makeLine(point(o,1),point(r,1)),
           Part.Arc(point(r,1),point(r,.5),point(r,0)).toShape(),
           Part.makeLine(point(r,0),point(o,0))]
    q=Part.Face(Part.Wire(edges)).extrude(X*w)
    if lower:
        q=turn(q,V(x,y,z),X,180)
    return q


def webbed(angle):
    """One unbroken flexible blank. Clear grip at both ends, even on a table.

    Two outer quarter circles stay matched to the grooves. An equal-length
    rolling crease takes up the vertical web at each end. No elastic stretch.
    """
    assert 0<=angle<=60
    a=radians(angle)
    inner=CENTER-NIP-WEB
    roll=inner+WEB/2
    straight=100.-a*roll
    x0,x1=GRIP
    end=block(x0,NIP,CENTER,x1+20,NIP+WEB,CENTER+straight)
    slot=block(x0+20,-1,CENTER-1,x1,2,CENTER+straight-20)
    inside=[e for e in slot.Edges if abs(e.Length-3)<.00001 and e.CenterOfMass.z>CENTER]
    end=end.cut(slot.makeFillet(8,inside))
    outer=[e for e in end.Edges if abs(e.Length-WEB)<.00001 and e.CenterOfMass.z>CENTER+straight-.01]
    end=end.makeFillet(10,outer)
    parts=[]
    if angle:
        cy=NIP-inner
        end=turn(end,V(0,NIP+WEB/2,CENTER),X,angle)
        end.translate(V(0,roll*(cos(a)-1),roll*sin(a)))
        for x in GRIP:
            bend=band(x,cy,CENTER,20,inner,WEB,angle)
            parts.extend([bend,back(bend)])
    for x in GRIP:
        foot=block(x,CENTER,NIP,x+20,282-CENTER,NIP+WEB)
        bend=band(x,CENTER,CENTER,20,inner,WEB,90,True)
        parts.extend([foot,bend,back(bend)])
    q=join(end,back(end),*parts).removeSplitter()
    assert q.isValid() and len(q.Solids)==1
    centre=V(157,NIP+WEB/2+roll*(cos(a)-1)-(straight-10)*sin(a),
             CENTER+roll*sin(a)+(straight-10)*cos(a))
    return q,centre


def rebate(x):
    # Liner and plate receive a channel of constant underlying bend radius.
    blade=block(x-.55,0,-.2,x+20.55,141.1,1.10)
    corner=block(x-.55,0,1.10,x+20.55,CENTER,CENTER)
    tool=Part.makeCylinder(RADIUS,22,V(x-1.,CENTER,CENTER),X)
    front=blade.fuse(corner.cut(tool)).removeSplitter()
    return front.fuse(back(front)).removeSplitter()


def edge(w,z,h):
    # Exact offset around the lower tub. w is measured from outside.
    return rounded(w,1+w,z,314-2*w,280-2*w,h,11-w)


def hoop(outer,inner,z,h):
    return edge(outer,z,h).cut(edge(inner,z-1,h+2))


def tub():
    outside=hoop(0,SHEET,4,WALLTOP-4)
    for x in GRIP:
        outside=outside.cut(rebate(x))
    # Two long U-shaped flanges with four true R11 corners. Side seams
    # have a real 0.40 filled butt gap in front of their lap straps.
    front=outside.common(block(-2,0,3,316,17.80,WALLTOP+1))
    side=outside.common(block(-2,18.2,3,6,263.8,WALLTOP+1))
    seams=[]
    for k in (18,264):
        seam=block(0,k-.20,4,SHEET,k+.20,WALLTOP)
        seams.extend([seam,across(seam)])
    return front,side,Part.makeCompound(seams)


class Carry:
    def __init__(self,packed):
        self.parts=packed.copy()
        self.active=set()
        self.removed={}
        self.list=[]
        self.floor()
        self.wall()
        self.cover()
        self.keepers()
        self.pickup()

    def add(self,unit,key,family,name,q,color,stock):
        p=Piece(unit,family,key,name,color,q,stock)
        assert p.uid not in self.parts and q.isValid() and q.Solids,p.uid
        self.parts[p.uid]=p
        self.active.add(p.uid)
        return q

    def drop(self,unit,key,note):
        p=self.parts.pop(unit+'/'+key)
        self.removed[p.uid]=(p,note)
        return p.shape

    def fit(self,uid,name,q,stock):
        p=self.parts[uid]
        assert q.isValid() and len(q.Solids)==1,uid
        self.parts[uid]=replace(p,shape=q,title=name,part=stock)
        self.active.add(uid)

    def floor(self):
        self.drop('Chest','K027','Composite grooved floor')
        for i,(z,h,name,col,grade) in enumerate([
                (0,2.824,'Bottom runner and web seats',GRAPHITE,'FR4'),
                (2.824,.16,'Floor bond',ARCTIC,'Epoxy'),
                (2.984,SHEET,'Cross plate',STEEL,'5052')],1):
            q=edge(0,z,h)
            for x in GRIP:
                q=q.cut(rebate(x))
            self.add('Chest','Floor'+str(i),'Floor',name,q,col,grade)
        # The floor recesses alone do not retain a sling. Continuous
        # underbody anchor overlap leaves the curved transitions free.
        for x in GRIP:
            self.add('Chest','Bed'+str(int(x)),'Grip','Fixed anti-walk bed',
                     block(x+.25,13,.92,x+19.75,269,1.10),TEAL,'Urethane')
        self.add('Chest','Sling','Grip','Two grips on a continuous underbody web',
                 webbed(0)[0],TEAL,'Web')
        # Positive end capture required. A thin strip is a trial for the
        # peelable stow tabs. Pull at the middle of the marked crosspiece.
        for i,x in enumerate((86,216)):
            for j in range(2):
                q=block(x,.92,82,x+12,1.,100)
                self.add('Chest',f'GripCatch{i}{j}','Grip','Reusable dry stow tab',
                         back(q) if j else q,ARCTIC,'PSA')

    def wall(self):
        self.drop('Chest','K028','Split shell, inner laps and upper rail')
        for i in range(66,70):
            self.drop('Chest','K0'+str(i),'No projecting strips')
        for i in range(70,74):
            self.drop('Clips','K0'+str(i),'Four skin-only clips superseded by positive closure')
        self.drop('Chest','K074','Isolation marking on upper face')
        front,side,seams=tub()
        for i,q in enumerate((front,back(front),side,across(side)),1):
            self.add('Chest','Skin'+str(i),'Wall','Brake formed front or rear' if i<3 else 'Flat end',
                     q,STEEL,'5052')
        self.add('Chest','Seams','Wall','Four butt gaps',seams,TEAL,'Epoxy')
        # Bonded coaming below Z196. The hard contact above Z196 gives all
        # bolts a common depth datum. A separate load path reaches the floor.
        rim=hoop(0,3.65,WALLTOP,208-WALLTOP)
        lap=hoop(1.176,3.65,185,11)
        rim=rim.fuse(lap).removeSplitter()
        self.add('Chest','UpperLap','Wall','Upper lap bond line',
                 hoop(1.016,1.176,185,11),TEAL,'Epoxy')
        supports=[]
        # Lap the lower edges and four side seams. A butt joint at the
        # outer floor alone is inadequate for a transport restraint.
        for i,end in enumerate((False,True)):
            for j,rear in enumerate((False,True)):
                def place(q):
                    return across(back(q) if rear else q) if end else back(q) if rear else q
                k=f'{i}{j}'
                self.add('Chest','SeamTab'+k,'Wall','Continuous seam doubler',
                         place(block(1.176,12,4,2.26,24,184.5)),STEEL,'6061')
                self.add('Chest','SeamBed'+k,'Wall','Seam lap bond',
                         place(block(1.016,12,4,1.176,24,184.5)),TEAL,'Epoxy')
            support=block(1.176,24.3,4.16,2.78,257.7,15.5)
            supports.append(across(support) if end else support)
        railbed=join(block(1.016,24.3,4,2.78,257.7,4.16),
                     block(1.016,24.3,4.16,1.176,257.7,15.5))
        for i,q in enumerate(supports):
            self.add('Chest','FootRail'+str(i),'Wall','End bearing rail',q,STEEL,'6061')
            self.add('Chest','FootBed'+str(i),'Wall','End rail lap',
                     across(railbed) if i else railbed,TEAL,'Epoxy')
        # Match the legacy wall interior at the tray mounts. Form the
        # liner behind all bumper and guide blocks without covering them.
        side=block(1.016,12,4,3,270,185)
        for key in sorted(self.parts):
            if key.startswith('Chest/') and self.parts[key].key.startswith(('Seam','Foot')):
                if self.parts[key].shape.BoundBox.XMin<4:
                    side=side.cut(self.parts[key].shape)
        for i,q in enumerate((side,across(side))):
            self.add('Chest','EndLayer'+str(i),'Liner','End insulator including bedding',
                     q,ARCTIC,'FR4')
        # Retain the face at Y3. The textile path rounds into the base
        # below the forward bumper.
        front=block(11,2.016,4,303,3,185)
        for i in range(2):
            self.add('Chest','LongLayer'+str(i),'Liner','Long insulator including bedding',
                     back(front) if i else front,ARCTIC,'FR4')
        for i,(x,y) in enumerate(LOCS):
            rim=rim.cut(disk(x,y,200.3,1.,9))
        self.add('Chest','Collar','Wall','Positive closure rail',rim,GRAPHITE,'6061')

    def pickup(self):
        # An edge recess permits peeling the textile out of its storage
        # position while the case remains on the floor. The independent
        # polymer well closes the wall behind this shallow purchase.
        aperture=soften(block(135,.3,78.8,179,3.1,107.5),Y,3.)
        mould=soften(block(132,3.,76,182,4.40,108.5),Y,3.)
        mould=mould.cut(soften(block(135,.3,78.8,179,3.90,107.5),Y,3.))
        for i in range(2):
            for k in ('Chest/Skin'+str(i+1),'Chest/LongLayer'+str(i)):
                p=self.parts[k]
                q=p.shape.cut(back(aperture) if i else aperture)
                self.fit(k,p.title,q,p.part)
            self.add('Chest','Pickup'+str(i),'Grip','Recess behind flat handle',
                     back(mould) if i else mould,GRAPHITE,'PC')

    def cover(self):
        for i in range(139,155):
            self.drop('Lid','K'+str(i),'Upper frame, stops, captive drives and flat cover')
        top=edge(0,219,SHEET)
        rim=hoop(0,3.65,210,9)
        crush=hoop(.20,3.45,208,2)
        guard=hoop(.08,5.80,ROOF,1.30)
        stops=[]
        for n,(x,y) in enumerate(LOCS,1):
            sx,sy=(4.65,1.78) if n<=8 else (1.78,4.65)
            q=block(x-sx,y-sy,208,x+sx,y+sy,210)
            stops.append(q.cut(disk(x,y,207,1.13,4)))
            crush=crush.cut(block(x-sx-.2,y-sy-.2,207,x+sx+.2,y+sy+.2,211))
            # The thin retainer is inside the upper lip, accessible on
            # the underside of the sheet before bonding the upper frame.
            rim=rim.cut(join(disk(x,y,209,1.15,11),disk(x,y,218.50,1.48,1)))
            top=top.cut(disk(x,y,218,1.13,3))
            guard=guard.cut(disk(x,y,ROOF-.1,2.55,2))
            self.add('Lid',f'Ring{n:02}','Screw','Split hold ring • OD2.90',
                     ring(x,y,218.5,1.45,.855,.45),TEAL,'Retainer')
            self.add('Lid',f'Screw{n:02}','Screw','Captive M2 reduced-shank slot drive',
                     screw(x,y,0),GOLD,'A4')
        self.add('Lid','Stops','Upper rail','Fourteen positive seats',Part.makeCompound(stops),STEEL,'6061')
        self.add('Lid','Seal','Upper rail','Vented rim cushions, captive at stops',crush,TEAL,'HT870')
        self.add('Lid','Lip','Upper rail','Upper reaction rail',rim,GRAPHITE,'6061')
        self.add('Lid','Sheet','Panel','Flat .040 in panel above contents',top,STEEL,'5052')
        self.add('Lid','Guard','Panel','Soft abrasion perimeter and recessed drives',guard,NAVY,'VMQ')
        # Mid rail lands on the long tray partition. Fit before the cap.
        self.add('Lid','Beam','Center support','Underside span break',
                 block(11,122.05,211.6,303,125.95,219),GRAPHITE,'6061')
        self.add('Lid','Buffer','Center support','Seated soft edge',
                 block(11,123.25,210,303,124.75,211.6),TEAL,'HT870')
        for i,x in enumerate((28.,62.,96.,130.,164.,198.,232.,266.)):
            self.add('Lid','Rail'+str(i),'Panel','Raised rubbing strip',
                     rounded(x,19,ROOF,5,244,1.30,2),TEAL,'VMQ')
        # The flat slot key remains inside its sleeve during transport.
        # Rotate it after withdrawal using its broad spade as a thumb paddle.
        sheath=rounded(140,108,ROOF,20,62,.95,1)
        well=block(141.55,106,ROOF+.14,158.45,168.7,ROOF+.76)
        finger=disk(150,108,ROOF+.10,7.50,1)
        self.add('Lid','KeySeat','Driver','Sleeve with thumb access',
                 sheath.cut(well).cut(finger),NAVY,'PC')
        key=join(rounded(142,110,ROOF+.24,16,45,.42,1.2),
                 block(148.8,153,ROOF+.24,151.2,167,ROOF+.66))
        self.add('Lid','Key','Driver','Slotted thumb driver • captive in transit',key,GOLD,'17-7')
        self.add('Lid','Keeper','Driver','Releasable pocket flap with positive snap',
                 block(141.70,107.4,ROOF+.15,158.3,109.8,ROOF+.72),ROSE,'Web')
        self.add('Lid','LipStrap','Driver','Captive end tether at sleeve edge',
                 join(block(140.55,106.4,ROOF+.15,141.7,107.4,ROOF+.72),
                      block(140.55,107.4,ROOF+.15,141.50,108.,ROOF+.72)),TEAL,'Web')
        self.add('Lid','Legend','Panel','DRY ONLY / ISOLATE ALL PACKS',
                 rounded(70,61,ROOF,22,152,.18,2),ARCTIC,'Label')
        self.add('Lid','Index','Panel','LIFT BY BOTH GREEN LOOPS',
                 rounded(205,61,ROOF,22,152,.18,2),ARCTIC,'Label')

    def keepers(self):
        for i in range(96,104):
            self.drop('Tray',f'K{i:03}','Four retained quarter-turn shoes')
        deck=self.parts['Tray/K087'].shape
        pad=self.parts['Tray/K091'].shape
        for i,(x,y) in enumerate(PIVOTS,1):
            deck=deck.cut(join(disk(x,y,119,1.60,5),disk(x,y,119,2.65,1.90)))
            pad=pad.cut(disk(x,y,122,2.9,4))
            base=disk(x,y,123,2.75,9.4).cut(disk(x,y,122,1.60,13))
            self.add('Tray','Bushing'+str(i),'Carrier keeper','Insulated pivot collar',
                     base,GRAPHITE,'PEEK')
            axle=join(disk(x,y,120.15,2.45,.75),disk(x,y,120.85,1.50,15.0),
                      disk(x,y,135.2,2.60,1.0))
            self.add('Tray','Axle'+str(i),'Carrier keeper','Peened shoulder pin',axle,GOLD,'A4')
            self.add('Tray','Dog'+str(i),'Carrier keeper','Swing 90° for carrier lift',
                     dog(x,y,0),NAVY,'PEEK')
            self.add('Tray','Bias'+str(i),'Carrier keeper','Detent spring allowance',
                     ring(x,y,135.,2.5,1.56,.2),STEEL,'17-7')
        self.drop('Tray','K087','Insulated sandwich with recessed pivot seats')
        z=120.
        for n,(t,stock,c) in enumerate(((SHEET,'5052',STEEL),(.08,'Epoxy',ARCTIC),
                                        (.808,'FR4',TEAL),(.08,'Epoxy',ARCTIC),
                                        (SHEET,'5052',STEEL)),1):
            cut=block(2,2,z,312,280,z+t)
            self.add('Tray','K087_'+str(n),'Deck','Bonded lift tray • ply '+str(n),
                     deck.common(cut),c,stock)
            z+=t
        assert abs(z-123.)<1e-6
        self.fit('Tray/K091','Liner behind all pivot collars',pad,'VMQ')


def screw(x,y,rise):
    # 0.20 outside setback and 0.32 below the abrasion strip. The
    # customary full-diameter head would overhang on this narrow lip.
    head=disk(x,y,ROOF,1.65,.98)
    slot=block(x-1.32,y-.26,ROOF+.42,x+1.32,y+.26,ROOF+1.4)
    stem=disk(x,y,ROOF-10.10,.73,10.12)
    thread=disk(x,y,ROOF-18.,1.,7.91)
    q=join(head.cut(slot),stem,thread)
    q.translate(Z*rise)
    return q


def dog(x,y,angle):
    q=rounded(x-2.65,y-2.65,132.4,5.30,10.9,2.60,2.6)
    q=q.cut(disk(x,y,131,1.56,5))
    return turn(q,V(x,y,0),Z,angle+(180 if y>200 else 0))
