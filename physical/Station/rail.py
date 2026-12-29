"""A/B contact rails, joint clamps, passive coded end and both transit covers.

Each part is built at X0, positive X into A. The station constructor installs
one copy of B and the cap at X126. Never mirror the contact numbering.
"""
from functools import lru_cache
from datums import (STOPS,INWARD,BASE_Z,BOLTS,STUDS,STUD_Z,LOCK_Y,GUIDES,SWITCHES,seats)
from solid import *
from connectors import power,micro,clock,d2f
import mounting


def capture(m,tag,p,holes):
    """Essentra 20180812. Recess and slotted washer stay inside the plate.

    The 4.90 clear span from retainer underside to tapping exceeds the
    nominal 4.50 thread. Both screws must release before lifting the bridge.
    """
    holes.extend((cs(3.60,6.01,p+.025*Z,-2.58*Z),cyl(5.,p-2.55*Z,.55*Z)))
    face=p-.18*Z
    shank=union(cone(5.60,2.30,face,-1.65*Z),
                cyl(2.,face-1.60*Z,-3.95*Z),cyl(3.,face-5.50*Z,-4.50*Z))
    shank=bore(shank,regular(2.,face+.01*Z,-1.05*Z))
    m.add(tag,tag[: -1]+' • captive M3 x 10',shank,STEEL,'303 SS',PURCHASE,
          '20180812',role='lock',origin='Essentra 2642834, 2642835',
          note='Check actual hex and socket depth. 90 degree head, 4.50 threaded length.')
    foot=p-2.40*Z
    retainer=bore(ring(4.90,2.36,foot,.40*Z),
                  block(foot.x-1.10,foot.y-2.50,foot.z-.1,foot.x+1.10,foot.y,foot.z+.5))
    m.add(tag+'Ring','M3 • bridge keeper',retainer,TIN,SS,LASER,
          'ST-U3',role='lock',note='Slide over plain neck. Three pulsed welds inside recess.')


def locks(kind='station',only=''):
    """Two machined bridges located by flat-head bolts, lifted along +Z.

    An inverter uses an extended tongue under the key of the lock switch.
    The transit bridge on A is stored on the two loose covers when deployed.
    """
    m=Model(kind+'lock','Joint locks')
    for idx,y in enumerate(LOCK_Y):
        tag='Front' if idx==0 else 'Rear'
        if only and only!=tag:
            continue
        plates=[block(-9.,y-3.75,83.,9.,y+3.75,85.5)]
        holes=[]
        for side in (-1,1):
            if (side>0 and (kind in ('station','INV','Aguard') or (not idx and kind=='INVguard'))) or (
                    side<0 and kind in ('station','Key')):
                if idx==0:
                    plates.append(block(side*2.3,90.2,83.,side*6.9,104.25,85.5))
                else:
                    plates.append(block(side*8.,155.75,83.,side*22.,167.45,85.5))
            capture(m,tag+('A' if side>0 else 'B'),V(side*5.1,y,85.5),holes)
        if kind in ('INV','INVguard') and idx==0:
            plates.append(block(-62,76.2,83,-9.,94.5,85.5))
            for x in (-34.5,-49.5):
                holes.append(cs(4.5,9.24,V(x,87.5,85.52),-2.56*Z))
        base=union(*plates)
        m.add(tag,tag+' • joint bridge',bore(base,*holes),AL,SS,CUT,
              'B-'+kind+'-'+tag,role='lock')
    return m


class Rail:
    """Keyed rail. Complementary sliding barriers are locked open by the mate."""
    def __init__(self,face,*,opened=True,gap=0):
        self.face=face
        self.guard=face in ('Aguard','INVguard')
        self.s=INWARD.get(face,-1 if face=='Aguard' else 1)
        self.left=self.s<0
        self.main=face in ('A','B')
        self.cap=face=='Cap'
        self.opened=opened
        self.gap=gap
        self.m=Model(face,face+' rail')
        d=11.7 if self.guard else 7.65
        self.blanks=[self.box(.27,80,59.5,d,168.5,83.)]
        self.cuts=[]
        for y in (82.6,159.45):
            for z in (65.1,78.0):
                self.blanks.append(self.box(0,y-2.25,z-2.1,.6,y+2.25,z+2.1))
        # Locating pilots and the second polarity profile go through these mounts.
    def box(self,d,y,z,r,a,b):
        return block(self.s*d,y,z,self.s*r,a,b)
    def pin(self,d,y,z,dia,depth):
        return cyl(dia,(self.s*d,y,z),self.s*depth*X)
    def add(self,*args,**kwargs):
        self.m.add(*args,**kwargs)
    def build(self):
        self.mount()
        self.index()
        if self.guard:
            self.park()
        else:
            self.pp()
            self.signals()
            self.reference()
            if self.main:
                self.witnesses()
        solid=bore(union(*self.blanks),*self.cuts)
        self.add('Body',self.face+' • indexed carrier',solid,SHELL if self.left else SKIRT,
                 GF,CUT,'Rail-'+self.face)
        return self.m
    def mount(self):
        s=self.s
        if self.main:
            self.cuts.append(cyl(2.,(s*4.60,108.50,83.1),-6.80*Z))
        if not (self.guard or self.cap):
            if self.face=='B':
                self.cuts.append(self.box(6.,79.90,59.,10.,84.25,76.60))
            if self.main:
                self.feet()
            # The separate inverter rail retains its own underside pattern.
            for y in (() if self.main else BOLTS):
                p=V(s*4.8,y,59.5)
                self.cuts.append(cyl(3.62,p-.1*Z,4.85*Z))
                self.add('Boss'+str(y).replace('.','_'),'M2.5 • base bushing',
                         ring(3.6,2.5,p,4.65*Z),BRASS,'knurled brass',TURN,'Base-M25')
        if self.face=='INVguard':
            for y in (136.,154.):
                p=V(8.95,y,59.5)
                self.cuts.append(cyl(3.62,p-.1*Z,4.85*Z))
                self.add('Carry'+str(int(y)),'M2.5 • stowed seat bracket',
                         ring(3.6,2.5,p,4.65*Z),BRASS,'knurled brass',TURN,'Base-M25')
        for y in LOCK_Y:
            p=V(s*5.1,y,83.)
            self.cuts.append(cyl(4.08,p+.1*Z,-8.65*Z))
            bush=bore(ring(4.,3.,p,-8.40*Z),cyl(3.55,p+.1*Z,-4.90*Z))
            self.add('Nut'+str(int(y)),'M3 • bridge bushing',bush,STEEL,
                     '17-4 PH H1150',TURN,'Bridge-M3',note='Face flush. Ø3.55 counterbore, 4.80 deep.')
    def feet(self):
        """Integral hanging lugs, replaceable captive flanged barrel nuts.

        The short sides of the square pocket prevent spin. The flush end of
        the neck limits compression. All eight heads remain accessible from
        outside the open row, clear of the comb and of the rear stop block.
        """
        s=self.s
        for y in STUDS:
            self.blanks.append(self.box(2.2,y-3.05,52.55,7.45,y+3.05,59.6))
            def pad(af,r,t):
                return orient(roundrect(-af/2,-af/2,0.,af,af,t,r),
                              V(s*6.45,y,STUD_Z),Y,s*Z,s*X)
            self.cuts.extend((self.pin(2.1,y,STUD_Z,3.44,4.50),pad(4.60,.55,1.30)))
            nut=union(self.pin(2.2,y,STUD_Z,3.4,4.25),pad(4.50,.60,1.00))
            nut=bore(nut,cs(2.,2.54,V(s*2.19,y,STUD_Z),s*4.46*X))
            self.add('Boss'+str(y).replace('.','_'),'Side mount • captive M2 nut',
                     nut,BRASS,'CW614N','turn + mill','ST-Barrel',
                     note='Register flange against lug. Maximum .04 compression, grade by neck length.')
    def index(self):
        s=self.s
        # B and inverter project the round and diamond pilots.
        for i,(y,z,d) in enumerate(GUIDES):
            name='Guide_'+str(i+1)
            if self.left and not self.guard:
                pin=union(self.pin(5.8,y,z,d,-14.5),
                          cone(d,d-2.,V(8.7,y,z),2.*X))
                self.cuts.append(self.pin(-.2,y,z,d+.02,6.1))
                self.add(name,name+' • pressed alignment pilot',pin,STEEL,
                         '17-4 PH H900',TURN,'Index-'+str(i+1))
            elif not self.left:
                length=11.04
                bore0=self.pin(-.2,y,z,d+.20,length+.2)
                if i:
                    # Second guide relieved along Y to tolerate pitch error.
                    bore0=union(*[self.pin(-.2,y+b,z,d+.2,length+.2)
                                  for b in (-.42,.42)],
                                self.box(-.2,y-.42,z-d/2-.1,length,y+.42,z+d/2+.1))
                self.cuts.append(bore0)
        if not self.left:
            self.cuts.append(self.box(-.15,145.35,59.70,1.35,149.65,83.3))
        # A and cap carry a rectangular *low* index tongue. No bare old
        # insert can assemble through this plate with the tongue installed.
        if not self.left and not self.guard:
            self.blanks.append(self.box(-10.1,89.0,63.,1.,94.,67.5))
        elif self.left:
            self.cuts.append(self.box(-.1,88.68,62.7,10.55,94.32,67.8))
    def park(self):
        # Guard blocks omit every pin, contact and cam. Dust pockets are blind.
        self.cuts.extend([self.box(-.3,110.65,60.4,6.7,142.65,82.6),
                          self.box(-.3,142.50,60.5,4.8,155.3,82.5),
                          self.box(-.3,163.5,64.,1.6,167.5,80.)])
    def pp(self):
        if self.cap:
            self.cuts.append(self.box(-.1,110.65,60.4,6.5,142.65,82.6))
            return
        s=self.s
        ref={'A':'JA9105','B':'JB9105','INV':'J9106'}[self.face]
        self.blanks.append(self.box(7.,113.55,65.1,20.62,139.45,77.9))
        for i,y in enumerate((119.,134.)):
            power(self.m,ref+'.P'+str(i+1),(0.,y,71.5),s,i==0)
            self.cuts.append(self.box(-.25,y-4.51,66.62,21.,y+4.51,76.38))
            # Compliant tie at the closed end of the axial body keyway.
            for j,k in enumerate((-1,1)):
                stop=self.box(17.85,y+k*3.60,70.42,18.68,y+k*4.51,72.58)
                self.add('Nib'+str(i)+str(j),'PP • opposed keyway seat',stop,
                         ACCENT,'retention compound',FORM,'Keyway-nib',
                         note='Post-fill at lock groove. Verify housing resin and pull.')
        # Rear stop is removable on the strain relief side.
        back=self.box(20.62,113.55,65.1,22.82,139.45,77.9)
        back=bore(back,*[self.pin(20.58,y,71.5,5.6,2.4) for y in (119.,134.)])
        lock_y=125.70 if self.face=='A' else 126.50
        for i,z in enumerate((68.4,74.6)):
            p=V(s*22.82,lock_y,z)
            back=bore(back,cs(2.76,5.68,p+s*.02*X,-s*2.34*X))
            self.cuts.append(self.pin(14.4,lock_y,z,2.5,6.6))
            self.add('HeelScrew'+str(i),'PP • rear keeper screw',
                     screw(2.5,p-s*.12*X,-s*8*X,flat=True,head=5.),
                     STEEL,SS,PURCHASE,'DIN 7991 M2.5 x 8')
        if self.face=='A':
            # Keep the loaded sensing film on the PP rib clear of the
            # tolerance stack on the moulded carrier and rear keeper.
            gap=self.box(7.55,128.70,75.35,23.,139.60,79.)
            self.cuts.append(gap)
            # 2.2 mm keeper passes down both sides of the P2 housing.
            self.cuts.append(self.box(10.3,127.40,64.,13.7,128.8,78.0))
            # Keep the TS9415 radius off the return edge of the P2 cradle.
            self.cuts.append(self.box(10.30,139.05,64.,13.70,139.74,78.20))
            back=bore(back,gap)
        self.add('Keeper','PP • jacket clearance and backstop',back,SKIRT,GF,CUT,
                 'Rail-A-back' if self.face=='A' else 'Rail-B-back')
        self.shutters()
    def shutters(self):
        """Two captive horizontal insulating slides with independent pins."""
        s=self.s
        a,b=(111.50,113.85) if self.left else (139.50,141.85)
        y=(a+b)/2
        lo,hi=(a,139.10) if self.left else (114.25,b)
        # Opposite shutter, open position. Leave a solid mid-web between
        # the two slots. Closed sliders strike that web before the contacts.
        # Run the two pockets together at the ends. A separated lip there
        # would leave a 0.03 web. The central lockout web is uninterrupted.
        p,q=(113.87,142.07) if self.left else (111.28,139.45)
        self.cuts.extend([self.box(-.3,p,60.7,5.85,q,66.42),
                          self.box(-.3,p,76.58,5.85,q,82.30),
                          self.box(-.2,a-.12,60.84,4.28,b+.12,82.16)])
        m=V(s*2.48,y,59.7)
        self.cuts.extend([cyl(1.24,m-.4*Z,23.8*Z),cyl(2.10,m-.3*Z,.50*Z),
                          cyl(2.10,m+22.92*Z,.5*Z)])
        pin=union(cyl(1.2,m,23.1*Z),cyl(2.,m-.15*Z,.35*Z),cyl(1.95,m+22.92*Z,.32*Z))
        self.add('ShutterPin','Barrier • headed guide',pin,
                 TIN,SS,TURN,'Slide-pin',note='Upset the top after inserting both blades.')
        for d,name in ((1,'Upper'),(-1,'Lower')):
            z=71.5+d*(5.30 if self.opened else 0.)
            z1=z+d*5.10
            a1=self.box(-5.48,lo,z,-4.60,hi,z1)
            a2=self.box(-4.65,a,z,4.05,b,z1)
            mid=(z+z1)/2
            pad=orient(roundrect(-.60,-1.6,0.,1.2,3.2,.63,.4),
                       V(s*3.65,y,mid),Y,s*Z,s*X)
            fin=bore(union(a1,a2),cyl(1.31,m-.4*Z,23.8*Z),
                     self.pin(-5.6,y,mid,1.1,2.7),pad)
            self.add('Slide'+name,name+' • manual barrier',fin,AMBER,GF,CUT,
                     'Rail-'+('L' if self.left else 'R')+'-slide',
                     role='shutter'+str(d))
            self.add('Brake'+name,name+' • slide drag pad',pad,ACCENT,
                     'silicone V-0 50A','die cut','ST-Drag',role='shutter'+str(d),
                     note='Bond in fin pocket. 0.75 free and 0.63 installed. Grade pull force individually.')
    def signals(self):
        s=self.s
        ref={'A':'JA9105','B':'JB9105','INV':'J9106','Cap':'J9107'}[self.face]
        used=[int(pin.split('.S')[1]) for face,pin,net,*_ in seats()
              if face==self.face and '.S' in pin and net!='NC']
        micro(self.m,ref,(0.,147.5,71.5),self.left,6,used)
        # 43020 shoulders surround an isolated 2.0 mm land.
        cut=self.cuts
        if self.left:
            cut.extend([self.box(-.15,143.,58.8,3.42,152.1,84.5),
                        self.box(5.42,143.,58.8,8.,152.1,84.5),
                        self.box(3.40,143.945,61.895,5.45,151.055,81.105),
                        self.box(3.40,145.47,60.055,5.45,149.53,82.945),
                        self.box(-.1,151.0,68.5,2.65,155.00,74.5)])
        else:
            cut.extend([self.box(-.15,143.0,61.55,8.,151.85,81.45),
                        self.box(-.15,145.25,58.40,1.30,149.75,84.65),
                        self.box(-.15,151.3,68.6,8.,154.8,74.4)])
            self.socket_keeper()
    def socket_keeper(self):
        # Axial restraint on both sides of the moulded rear rib. The one-sided
        # heel stays clear of the lever release window and both signal columns.
        self.blanks.extend([self.box(7.45,139.85,61.65,9.78,143.94,81.35),
                            self.box(7.45,151.12,61.65,9.78,153.0,68.2)])
        self.cuts.append(self.box(7.40,143.46,62.25,10.4,144.3,64.25))
        heel=union(self.box(11.02,139.95,61.7,12.50,151.78,81.3),
                   self.box(9.78,139.95,61.7,11.05,143.22,81.3))
        holes=[]
        for y in (146.,149.):
            for z in (64.,67.,70.,73.,76.,79.):
                holes.append(self.pin(11.0,y,z,2.24,1.65))
        for i,z in enumerate((65.0,78.0)):
            p=V(12.5,141.82,z)
            holes.append(cs(1.84,3.69,p+.01*X,-2.90*X))
            self.cuts.append(self.pin(8.15,141.82,z,1.60,2.3))
            self.add('SignalScrew'+str(i),'Signal • rib keeper screw',
                     screw(1.60,p-.035*X,-4.*X,flat=True,head=3.2,hexsize=.90),
                     STEEL,SS,PURCHASE,'DIN 7991 M1.6 x 4')
        self.add('SignalKeeper','Signal • rib keeper',bore(heel,*holes),
                 SKIRT,GF,CUT,'ST-MF-heel')
    def reference(self):
        s=self.s
        for i,z in enumerate((66.,70.,74.,78.)):
            if self.cap and i in (0,3):
                self.blanks.append(self.pin(0,165.5,z,2.3,.40))
                continue
            key={'A':'J1801','B':'J1802','INV':'JINV1','Cap':'J1803'}[self.face]
            clock(self.m,key+'_C'+str(i+1),self.face,(0.,165.5,z),gap=self.gap)
            self.cuts.extend([self.pin(-.1,165.5,z,2.42,(3.66 if self.left else .75)),
                              self.pin(.2,165.5,z,1.98,8.)])
    def witnesses(self):
        front='S90071' if self.left else 'S90072'
        rear='S9405' if self.left else 'S9404'
        for n,key in enumerate((front,rear)):
            origin,u,w=SWITCHES[key]
            x0,y,z=origin
            x=x0-(126 if self.left else 0)
            d2f(self.m,key,base=((x,y,z),u,w))
            if not n:
                self.cuts.extend([self.box(1.50,90.17,74.6,8.,103.90,83.6),
                                  self.box(3.15,90.17,65.4,8.,103.78,75.)])
            if n==0:
                # Register the rear plate at the switch face. A plain washer
                # bears here while the pressed insert closes from the front.
                gauge=.40 if self.left else .60
                cap=self.box(7.50,90.20,74.6,7.50+gauge,103.90,82.2)
                for i,cy in enumerate((y-3.25,y+3.25)):
                    shaft=self.pin(7.45,cy,z,2.2,.70)
                    cap=bore(cap,shaft)
                    self.cuts.extend(mounting.bolt(self.m,key+str(i),
                        V(self.s*7.50,cy,z),-self.s*X,8.,1.40,bridge=gauge,
                        headroom=False,vent=self.left))
                stock,code=('301 stainless quarter hard','Latch-2') if self.left else (SS,'Latch-1')
                self.add(key+'Cheek','Latch • back cheek',cap,AL,stock,LASER,code)
            else:
                # One-sided bracket. Slide from above before fitting jaw.
                saddle=union(self.box(7.65,150.6,74.4,14.95,163.4,82.90),
                             self.box(14.95,150.6,74.4,21.9,163.4,75),
                             self.box(20.90,150.6,74.4,21.9,163.4,82.2))
                saddle=bore(saddle,self.box(7.50,150.0,74.2,14.32,152.25,83.3),
                            self.box(14.85,150.0,74.2,21.,166.9,75.2),
                            self.box(7.45,163.,76.,14.5,168.5,80.3),
                            self.box(7.40,152.20,74.1,12.08,155.75,83.2),
                            self.box(7.40,158.25,74.1,12.08,162.25,83.2))
                # A mechanical tail joins the two cheeks behind the lever
                # without obstructing the wires at the terminal side.
                saddle=union(saddle,self.box(13.9,163.4,75.4,21.90,164.22,82.15))
                for i,cy in enumerate((y-3.25,y+3.25)):
                    cuts=mounting.bolt(self.m,key+str(i),V(self.s*20.90,cy,z),
                                       -self.s*X,10.,3.00,bridge=1.,headroom=False,thin=True)
                    # The captive shoulder is installed from the outboard side.
                    cuts.append(self.pin(7.,cy,z,3.70,5.10))
                    saddle=bore(saddle,*cuts)
                self.blanks.append(saddle)
