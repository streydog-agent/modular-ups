"""Dimensioned A3 review drawings. Vector paths from sections.py and CUT DXFs."""
from pathlib import Path
from math import atan2,cos,sin,radians,pi
import csv,json,sys
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from datum import L,D,H,SHELF,TRAY,HERE,rows
from locks import LOCK_Y
import spines

INK='102D43'
LIGHT='EDF3F4'
STEEL='607D87'
HAIR='A2B7BA'
WARM='BD501F'
PAPER='FFFFFF'
TEAL='087A75'
LIME='C6EBDE'
SAND='F9E3CA'
BLUE='D9E6ED'
RED='BD302C'
SOFT='E1EAED'
TITLES=['Packed kit and limits','Pan development','Carrying cassette','Carry locks and lid hardware',
        'Handwells and tools','Lower tray and loading','Lead tray and restraints','Stock clips and protected cable',
        'Deployment reference']
for n,post in [('Body',''),('Strong','-Bold')]:
    pdfmetrics.registerFont(TTFont(n,'/usr/share/fonts/truetype/dejavu/DejaVuSans'+post+'.ttf'))
INKS={}


def tint(c,q=.30):
    return ''.join('%02X'%round(255.*(1.-q)+q*int(c[i:i+2],16)) for i in (0,2,4))


def colour(c):
    if c not in INKS:
        INKS[c]=HexColor('#'+c)
    return INKS[c]


class Sheet:
    def __init__(self,target,sections):
        self.c=Canvas(str(target),pagesize=(420*mm,297*mm),invariant=True,pageCompression=1)
        self.c.setAuthor('Modular UPS mechanical design')
        self.c.setTitle('Distributed 450  /  Case, retention and stock leads  /  HOLD')
        self.sections=sections
        self.n=0

    def line(self,x,y,a,b,c=INK,w=.26,dash=False):
        self.c.setStrokeColor(colour(c))
        self.c.setLineWidth(w)
        if dash:
            self.c.setDash(1.6,1.15)
        self.c.line(x,y,a,b)
        if dash:
            self.c.setDash()

    def paint(self,edge,fill,w):
        self.c.setLineWidth(w)
        if fill:
            self.c.setFillColor(colour(fill))
        if edge:
            self.c.setStrokeColor(colour(edge))

    def box(self,x,y,dx,dy,edge=INK,fill=None,w=.26,r=0.):
        self.paint(edge,fill,w)
        self.c.roundRect(x,y,dx,dy,r,stroke=bool(edge),fill=bool(fill))

    def dot(self,x,y,r,edge=INK,fill=None,w=.25):
        self.paint(edge,fill,w)
        self.c.circle(x,y,r,stroke=bool(edge),fill=bool(fill))

    def path(self,paths,edge=INK,fill=None,w=.25,close=True):
        self.paint(edge,fill,w)
        p=self.c.beginPath()
        for points in paths:
            p.moveTo(*points[0])
            for q in points[1:]:
                p.lineTo(*q)
            if close:
                p.close()
        self.c.drawPath(p,stroke=bool(edge),fill=bool(fill),fillMode=0)

    def txt(self,x,y,s,size=3.,c=INK,bold=False,align='left',maxw=0.):
        name='Strong' if bold else 'Body'
        t=str(s)
        width=pdfmetrics.stringWidth(t,name,size)
        if maxw and width>maxw:
            size*=maxw/width
            width=maxw
            assert size>=2.23,(self.n,t,size)
        self.c.setFillColor(colour(c))
        self.c.setFont(name,size)
        if align=='center':
            x-=width/2.
        elif align=='right':
            x-=width
        assert 10.<x and x+width<410. and 5.<y<292.,(self.n,t,x,y,width)
        self.c.drawString(x,y,t)

    def para(self,x,y,width,text,size=3.05,c=INK):
        line=''
        for word in text.split():
            s=(line+' '+word).strip()
            if pdfmetrics.stringWidth(s,'Body',size)>width:
                self.txt(x,y,line,size,c)
                y-=size*1.53
                line=word
            else:
                line=s
        if line:
            self.txt(x,y,line,size,c)
            y-=size*1.53
        return y

    def note(self,x,y,width,head,text,*,warn=False):
        self.txt(x,y,head,3.45,WARM if warn else TEAL,True)
        return self.para(x,y-6.15,width,text)-5.

    def table(self,x,y,cols,records,head=True,rh=7.45,size=2.90):
        w=sum(cols)
        for i,row in enumerate(records):
            h=head and i==0
            if h or i%2==0:
                self.box(x,y-rh,w,rh,None,INK if h else LIGHT)
            x0=x
            for width,val in zip(cols,row,strict=True):
                self.txt(x0+2.,y-.5*rh-size*.34,val,size,PAPER if h else INK,h,maxw=width-3.4)
                x0+=width
            y-=rh
        self.line(x,y,x+w,y,HAIR,.22)
        return y

    def tip(self,x,y,angle,c=TEAL,a=1.7):
        self.path([[(x,y),*( (x+a*cos(angle+da),y+a*sin(angle+da)) for da in (-.26,.26))]],None,c)

    def dh(self,x,a,y,datum,text):
        if a<x:
            x,a=a,x
        k=1. if y>datum else -1.
        for p in (x,a):
            self.line(p,datum,p,y+k*1.8,HAIR,.18)
        self.line(x,y,a,y,TEAL,.19)
        self.tip(x,y,0.)
        self.tip(a,y,pi)
        self.txt((x+a)/2.,y+1.45,text,2.90,TEAL,True,'center')

    def dv(self,y,b,x,datum,text):
        if b<y:
            y,b=b,y
        k=1. if x>datum else -1.
        for p in (y,b):
            self.line(datum,p,x+k*1.8,p,HAIR,.18)
        self.line(x,y,x,b,TEAL,.19)
        self.tip(x,y,pi/2)
        self.tip(x,b,-pi/2)
        self.c.saveState()
        self.c.translate(x-1.7,(y+b)/2.)
        self.c.rotate(90)
        self.c.setFont('Strong',2.90)
        self.c.setFillColor(colour(TEAL))
        self.c.drawCentredString(0.,0.,text)
        self.c.restoreState()

    def label(self,x,y,text):
        self.txt(x,y,text,2.95,STEEL,True)

    def arrow(self,x,y,a,b,u,v,text):
        self.line(x,y,a,b,TEAL,.22)
        self.line(a,b,u,v,TEAL,.22)
        self.tip(x,y,atan2(b-y,a-x))
        self.txt(u+1.4 if u>a else u-1.4,v-1.,text,2.84,TEAL,True,'left' if u>a else 'right')

    def start(self,strap):
        if self.n:
            self.c.showPage()
        self.n+=1
        self.c.scale(mm,mm)
        self.c.setLineJoin(1)
        self.c.setLineCap(1)
        self.txt(16.,284.,'DISTRIBUTED  450     /     CARRY CASE     /     MECHANICAL REVIEW',3.,TEAL,True)
        self.txt(16.,271.5,TITLES[self.n-1],7.85,INK,True)
        self.txt(16.,263.0,strap,3.12,STEEL)
        self.txt(404.,282.,'CK–%02d'%self.n,6.1,INK,True,'right')
        self.txt(404.,272.,'A3     /     mm     /     NTS',3.1,STEEL,True,'right')
        self.txt(404.,263.,'HOLD     /     NO BUILD',3.25,WARM,True,'right')
        self.line(16.,257.8,404.,257.8,INK,.42)
        self.line(16.,17.4,404.,17.4,HAIR,.28)
        self.txt(16.,10.1,'MODULAR UPS     /     3 STATIONS     /     1 INVERTER',2.85,INK,True)
        self.txt(211.,10.1,'Do not scale   •   Nominal dimensions   •   Use controlled CAD and registers',2.85,STEEL,False,'center')
        self.txt(404.,10.1,'HOLD      %02d  /  %02d'%(self.n,len(TITLES)),2.85,WARM,True,'right')
        self.c.bookmarkPage('CK'+str(self.n))
        self.c.addOutlineEntry('CK–%02d    '%self.n+TITLES[self.n-1],'CK'+str(self.n))

    def cad(self,key,x,y,s,ox=0.,oy=0.,w=.23):
        for ref,c,paths in self.sections[key]:
            geo=[[(x+s*(a-ox),y+s*(b-oy)) for a,b in line] for line in paths]
            self.path(geo,INK,tint(c,.55),w)

    def dxf(self,key,x,y,s):
        lines=(HERE/'Flats'/(key+'.dxf')).read_text().splitlines()
        pairs=[(int(k),v.strip()) for k,v in zip(lines[::2],lines[1::2])]
        i=pairs.index((2,'ENTITIES'))+1
        while pairs[i][1]!='ENDSEC':
            t=pairs[i][1]
            j=i+1
            while pairs[j][0]!=0:
                j+=1
            tags=dict(pairs[i+1:j])
            X=x+s*float(tags[10])
            Y=y+s*float(tags[20])
            self.paint(INK,None,.36)
            if t=='LINE':
                self.line(X,Y,x+s*float(tags[11]),y+s*float(tags[21]),INK,.36)
            else:
                r=s*float(tags[40])
                if t=='ARC':
                    a=float(tags[50])
                    b=float(tags[51])
                    self.c.arc(X-r,Y-r,X+r,Y+r,a,(b-a)%360.)
                else:
                    self.dot(X,Y,r,w=.32)
            i=j

    def general(self):
        self.start('Closed transport envelope   /   front edge at Y0   /   Z0 on the pan underside before the outer stiffener')
        s=.425
        x,y=35.,94.
        self.box(x,y,L*s,D*s,None,LIGHT,r=2.4*s)
        for a,b in ((67.35,48.85),(235.35,257.85)):
            self.box(x+s*a,y+s*b,121.3*s,48.3*s,None,PAPER,r=4.65*s)
            self.txt(x+s*(a+60.65),y+s*(b+20.),'GRIP',3.2,STEEL,True,'center')
        self.dxf('CK-Roof',x,y,s)
        for a in (15.96,L-15.96):
            for b in LOCK_Y:
                self.dot(x+a*s,y+b*s,1.1,TEAL,LIME)
        self.line(x,y+s*208.60,x+s*L,y+s*208.60,HAIR,.28,True)
        self.label(x+7.,y+s*208.6+3.4,'PARTITION BELOW')
        self.dh(x,x+L*s,y-8.,y,'424')
        self.dv(y,y+D*s,x-9.,x,'355')
        self.dv(y+48.85*s,y+97.15*s,x+5.+L*s,x+188.65*s,'48.30')
        self.dh(x+235.35*s,x+356.65*s,y+325.*s,y+306.15*s,'121.30')
        self.label(x,249.5,'PLAN   /   CK-ROOF')
        k=24.
        self.box(x,k+1.60*s,L*s,123.8*s,INK,LIGHT,.35)
        self.box(x+3.*s,k,(L-6.)*s,1.5*s,INK,STEEL)
        self.box(x,k+125.4*s,L*s,1.20*s,INK,INK)
        for z in (89.95,90.95):
            self.line(x+2.,k+(z+1.6)*s,x+L*s-2.,k+(z+1.6)*s,STEEL,.19,True)
        self.dv(k,k+126.6*s,x-9.,x,'126.60')
        self.label(x+6.,k+8.,'FRONT   /   X →')
        self.txt(x+L*s-6.,k+8.,'Z −1.60 … +125.00',2.85,STEEL,True,'right')
        self.label(242.,249.5,'OUTSIDE LIMITS   /   COMPLETELY LOADED')
        y=self.table(242.,244.,[39.,27.,26.,30.,40.],[
            ['Condition','X','Y','Z','Litres'],['Rigid CAD','424','355','126.60','19.055832'],
            ['Combined max.','427','358','129.60','19.8114336'],['Reject','427','358','131.00','20.025446']])
        y=self.note(242.,y-9.,161.,'Gauge the complete kit',
                    'Use the same axes for all exterior hardware and surface excursions. Measure without closing force. Add uncertainty and drift on every axis. Require all three limits and less than 20 L. See Outside.csv.')
        y=self.table(242.,y-2.,[45.,55.,62.],[
             ['Feature','X centres','Y centres'],['Grip windows','128   /   296','73   /   282'],
             ['Lid screw, left','6.50','8.80   /   339.80'],['Lid screw, right','417.50','15.20   /   346.20'],
             ['Inhibit rods','15.96   /   408.04','12   /   119.50   /   235.50   /   343']])
        y=self.note(242.,y-9.,161.,'Top cover  •  1.20  5052-H32',
             'Corner R2.40. Each grip opening is 121.30 × 48.30 with R4.65 corners. Drill four Ø2.90 pilots and sink 90° to Ø5.76 on the outer face. Weld eight Ø2.40 rods under the cover, ending at Z106.80. Check clearance before finish.')
        y=self.note(242.,y,161.,'Included in transit',
             'Three stations, three fitted cable pairs with protected positive leads, the inverter and dock, restraints, all covers, five service tools and the closed case. Dry gauge stands and external batteries are excluded.')
        self.note(242.,y,161.,'Inspection only',
             'Verify fitted masses, sag, permanent set and worn closure condition. Inspect both handwells and all positive lock inhibits before any handling qualification.',warn=True)

    def development(self):
        self.start('CK-Pan   /   5052-H32   /   thickness 1.20   /   four bends up from the inside face   /   dimensions to the neutral development')
        s=.329
        x,y=33.,37.
        W,H0=667.202478,598.202478
        a=124.001239
        self.box(x+s*a,y+s*a,s*419.2,s*350.2,None,LIGHT)
        self.dxf('CK-Pan',x,y,s)
        for row in rows(HERE/'Bends.csv')[:4]:
            n=int(row['Mark'])
            z=s*float(row['Centre_mm'])
            lo=s*float(row['From_mm'])
            hi=s*float(row['To_mm'])
            if row['ConstantAxis']=='X':
                self.line(x+z,y+lo,x+z,y+hi,TEAL,.4,True)
                self.txt(x+z-5.,y+lo+8.,'B'+str(n),3.,TEAL,True,'right')
            else:
                self.line(x+lo,y+z,x+hi,y+z,TEAL,.4,True)
                self.txt(x+lo+6.,y+z+3.,'B'+str(n),3.,TEAL,True)
        self.dh(x,x+W*s,y-8.,y+a*s-1.,'667.202')
        self.dv(y,y+H0*s,x-10.,x+a*s-1.,'598.202')
        self.dh(x+s*a,x+s*(a+419.2),y+H0*s+7.,y+H0*s,'419.20 floor tangents')
        self.txt(x+s*W/2.,y+s*H0/2.+1.,'FLOOR   /   INSIDE',4.2,INK,True,'center')
        self.txt(x+s*W/2.,y+s*H0/2.-7.,'419.20 × 350.20 between tangents',3.2,STEEL,False,'center')
        self.txt(x+s*W/2.,y+10.,'FRONT   /   Y0',3.1,STEEL,True,'center')
        self.label(267.,248.,'BEND REGISTER   /   ORIGIN LOWER LEFT')
        content=[['Edge','Axis','Centre','Start','Finish']]
        for r in rows(HERE/'Bends.csv')[:4]:
            content.append(['B'+r['Mark']+'  '+r['Edge'],r['ConstantAxis'],*[f'{float(r[k]):.3f}' for k in ('Centre_mm','From_mm','To_mm')]])
        y=self.table(267.,242.,[32.,17.,30.,29.,29.],content)
        y=self.note(267.,y-9.,136.,'Four bends at 90°',
                'Inside R1.20 and outside R2.40. Trial K 0.38 gives 2.60124 allowance per bend. The bend marks identify edges. Confirm sequence, segmented tooling and clearance on a coupon before setting the blank.')
        y=self.note(267.,y,136.,'Corners and pilots',
                'Front and rear walls extend over side ends. Leave 0.12 at each vertical joint. Four R0.80 reliefs open at floor tangents. Tack alternately in a gauge, close corners continuously, dress and inspect for cracks.')
        y=self.note(267.,y,136.,'Collars   /   both sides',
                'Precut eight Ø7.50 pilots at Z110.25. Centres from front at 12, 119.50, 235.50 and 343. Fit Ø13 × 1.20 inside collars. Match finish Ø8.50 after joining. Verify X-face planes.')
        y=self.note(267.,y,136.,'Partition and stiffener',
                'Set the 1.00 divider at Y208.10 to 209.10 and weld before bonding. Top Z89.15. Centre the 418 × 349 × 1.50 outside plate on a cured 0.10 film. Bond to qualified surfaces only.')
        self.note(267.,y,136.,'Cut data',
                'Use Flats/CK-Pan.dxf in millimetres. Compensate tooling and weld shrinkage in the process. Bend lines, secondary work and annotations are separate.',warn=True)

    def frame(self):
        self.start('CK-Shelf   /   1.00 diaphragm and 2.00 webs   /   plan in the assembled case frame   /   X0, Y0 at the outside front left')
        s=.490
        x,y=34.,57.
        self.box(x+3.5*s,y+2.75*s,417.*s,349.5*s,INK,LIGHT,.34,1.50*s)
        for i,a,b,h,height in spines.rib_lines():
            self.box(x+(a-1.)*s,y+b*s,2.*s,(h-b)*s,None,STEEL)
        for b in (3.,118.5,234.5,350.):
            self.box(x+19.5*s,y+b*s,385.*s,2.*s,None,INK)
        for a in (3.5,404.5):
            for b in LOCK_Y:
                self.box(x+a*s,y+(b-7.5)*s,16.*s,15.*s,INK,SAND)
        for a,b in ((68.,49.5),(236.,258.5)):
            self.box(x+a*s,y+b*s,120.*s,47.*s,TEAL,LIME,.4,4.*s)
            self.box(x+(a+2.)*s,y+(b+3.)*s,116.*s,42.*s,TEAL,PAPER,.22,2.*s)
            self.txt(x+(a+60.)*s,y+(b+19.0)*s,'HANDWELL',3.,TEAL,True,'center')
        self.dv(y+2.75*s,y+(D-2.75)*s,x-8.,x+3.5*s,'349.50')
        self.dh(x+3.5*s,x+(L-3.5)*s,y+363.*s,y+352.25*s,'417.00')
        for b in (119.5,235.5):
            self.txt(x+52.*s,y+s*b+3.,f'Y {b}',2.75,INK,True,'center')
        self.label(x,249.,'FRAME   /   2 RIMS, 2 RAILS, 36 RIBS, 8 RECEIVERS')
        u=26.
        self.box(x+19.5*s,u,385.*s,31.*s,INK,LIGHT)
        for a in (3.5,404.5):
            self.box(x+a*s,u,16.*s,32.8*s,INK,SAND)
        self.box(x+3.5*s,u-s,417.*s,s,INK,INK)
        self.dv(u,u+31.*s,x-8.,x+19.5*s,'31')
        self.txt(x+L*s/2.,u+6.,'LONGITUDINAL   /   Z90.95 … 121.95',2.95,INK,True,'center')
        self.dh(x+19.5*s,x+(L-19.5)*s,u+31.*s+7.,u+31.*s,'385')
        self.label(258.,249.,'CROSS RIBS   /   NOMINAL X CENTRES')
        y=self.table(258.,243.,[65.,33.,48.],[
           ['Front and middle X','Height','Front run'],['24.50','11.00','113.50'],['78, 141, 158','11.00','44.50 + 22.00'],
           ['222, 267','8.80','113.50'],['307, 356','5.80','113.50'],['388, 398','3.90','113.50']])
        y=self.note(258.,y-8.,145.,'Rib origins',
             'Front Y5 to 118.50. Break three ribs at Y49.50 to 96.50 for the front well. Middle Y120.50 to 234.50, unbroken 114. Rear ribs replicate the front at X′ = 424 − X and Y′ = 355 − Y. Start all at Z90.95.')
        y=self.note(258.,y,145.,'Rim development',
             'Two strips 405.671 × 31 × 2. Inside R2 and outside R4 at both returns. Bend 90° up about X12.1677 and X393.5031 in the flat. Formed outside span 385 with two 14 returns. Front rail starts Y3. Rear rotates 180°.')
        y=self.note(258.,y,145.,'Assembly datums',
             'Sheet lower left (3.50, 2.75), underside Z89.95. Corners R1.50. Inner rail centres Y119.50 and Y235.50. Hold the rails square between the two 16-wide receivers. Align the handwell walls with the broken rib ends.')
        self.note(258.,y,145.,'Control after joining',
             'Check shelf outline, button pitch, loaded rise, free release and the diaphragm bond after finishing. Use the liner shapes in Flats.csv and fit lifting surfaces in a common gauge.',warn=True)

    def hardware(self):
        self.start('Sections through a corner receiver   /   X measured inward from outside wall   /   local Y0 on shoulder axis   /   opposite face rotates 180°')
        s=4.33
        z=62.
        def Y(k):
            return z+(k-89.95)*s
        for x,key,title in ((32.,'lock','A   /   SHOULDER AXIS, Y0'),(158.,'cap','B   /   LID BOLT, Y−3.20')):
            self.label(x,248.5,title)
            self.cad(key,x,z,s,0.,89.95)
            self.line(x-2.,Y(110.5),x+24.*s,Y(110.5),STEEL,.18,True)
            self.dh(x+3.50*s,x+19.50*s,z-9.,z,'16.00')
            self.dv(z+s,Y(123.75),x-8.,x,'32.80')
        x=32.
        self.dh(x,x+15.96*s,Y(125.)+10.,Y(125.),'15.96')
        self.line(x+s*15.96,Y(105.6),x+s*15.96,Y(125.5),STEEL,.17,True)
        self.dv(Y(106.80),Y(123.80),x+22.5*s,x+17.2*s,'17.00')
        self.arrow(x+6.5*s,Y(110.5),x+6.5*s,Y(102.5),x+8.*s,Y(102.5),'Ø3.30')
        self.arrow(x+13.*s,Y(109.0),x+13.*s,Y(99.),x+14.*s,Y(99.),'M5 × 0.50')
        x=158.
        self.dh(x,x+6.5*s,Y(125.)+10.,Y(125.),'6.50')
        self.line(x+6.5*s,Y(113.00),x+6.5*s,Y(126.),STEEL,.17,True)
        self.arrow(x+8.8*s,Y(123.1),x+11.5*s,Y(121.),x+15.*s,Y(121.),'KEEPER')
        self.dv(Y(115.95),Y(124.95),x+22.5*s,x+8.*s,'9.00')
        self.txt(32.,40.,'MATCHED ASSEMBLY   /   8 SIDE LOCKS  +  4 CAPTIVE TOP SCREWS',3.,TEAL,True)
        self.para(32.,33.7,228.,'The shoulder rises 0.25 relative to the Ø8.50 wall seat under upward load. Fit the threaded axes in a common gauge. Threads shown at major diameter. Do not use the 0.556 N·m ramp estimate as an assembly torque.')
        x=282.
        self.label(x,249.,'GOVERNING DIMENSIONS')
        y=self.table(x,243.5,[43.,79.],[
            ['Receiver','6061-T6   /   16 × 15 × 32.80'],['Body limits','X3.50 … 19.50     Y±7.50'],
            ['Thread axis','Y0   Z110.50   to X18.25'],
            ['Pilot pocket','Ø10.45 from face to X7.00'],
            ['Stop dowel','Ø1.40   X8.50   Y2.48'],
            ['Stop bore','Z102.50 … 123.75'],
            ['Inhibit socket','Ø2.90   Z105.90 … 123.75'],
            ['M2.5 on corners','X6.50   Y−3.20   to Z115.60'],
            ['Keeper pocket','Ø5.55 to Z122.65'],
            ['Shank clearance','Ø2.95 to Z119.20']])
        y=self.note(x,y-8.,121.,'CK-Lock-M5   /   17-4 H1150',
            'Ø4.60 to Ø8 over X0.10 to 1.20. Shoulder ends X2.40. Ø10 flange ends X3.60. Neck to X9.55, then thread to X14.50. Recess 3 AF to X2.60. Add the Ø1.40 × 20.30 capture dowel after the screw.')
        y=self.note(x,y,121.,'Closure and keeper',
            'M2.5 × 9 flush, 1.50 AF. Reduce neck to Ø1.85 between Z119.10 and 123.40. Ø5.20 retainer, 0.55 rim at Ø4.50 ID and 0.25 lip at Ø2.03 ID. Qualify captive forming and fixing beneath the skin.')
        self.note(x,y,121.,'Release gauges',
            'Cover screw withdraws 3.60 and remains captive. Lift the cover before moving each barrel inward 3.10, or 6.2 turns. Check retraction and inhibit fit in all eight seats.',warn=True)

    def tools(self):
        self.start('Two opposing wells   /   top-view aperture in CK–01   /   service tools stay within the closed case   /   grip and tool gauges are cold checks')
        self.label(24.,249.,'Y–Z SECTION   /   FRONT HANDWELL AT LOCAL X124')
        x,y,s=26.,135.,2.52
        X=lambda a:x+(a-35.)*s
        Y=lambda b:y+(b-89.95)*s
        self.cad('well',x,y,s,35.,89.95)
        self.dh(X(44.85),X(93.15),Y(125.)+8.,Y(125.),'48.30')
        self.dh(X(45.50),X(92.50),y-8.,y,'47')
        self.dv(Y(90.95),Y(122.75),X(39.50),X(45.5),'31.80')
        self.dv(Y(113.75),Y(122.75),X(97.5),X(92.5),'9')
        self.box(X(49.),Y(91.55),38.*s,22.*s,TEAL,LIME,.28,r=2.10)
        self.box(X(65.),Y(109.),22.*s,16.*s,None,LIME)
        self.line(X(65.),Y(113.55),X(65.),Y(125.0),TEAL,.28)
        self.line(X(87.),Y(113.55),X(87.),Y(125.0),TEAL,.28)
        self.txt(X(68.),Y(102.),'104 × 22 DRY GAUGE',3.05,TEAL,True,'center')
        self.arrow(X(60.),Y(114.40),X(62.),Y(108.),X(67.),Y(108.),'R4.30')
        self.label(230.,249.,'SERVICE TOOL RACK   /   SECTION Z13')
        x,y,s=234.,120.,1.63
        self.cad('tools',x,y,s,12.,232.)
        self.dh(x,x+59.*s,y+68.*s+7.,y+68.*s,'59')
        self.dv(y,y+68.*s,x-8.,x,'68')
        self.box(x,y+25.*s,39.*s,7.*s,TEAL,None,.34)
        for n,v in enumerate((8.5,22.5,34.)):
            self.dot(x+v*s,y+15.5*s,3.,TEAL,PAPER)
            self.txt(x+v*s,y+15.5*s-1.,str(n+1),2.8,TEAL,True,'center')
        self.txt(341.,222.,'Y232 … 300',3.1,TEAL,True)
        self.txt(341.,215.5,'X12 … 71',3.1,TEAL,True)
        self.txt(341.,209.,'Z1.70 … 15.30',3.1,TEAL,True)
        self.note(341.,197.,61.,'Shared kit',
            '1   Release wedge\n  2   Double-end driver\n  3   Short 2.00 AF L key'.replace('\n','   /   '))
        self.note(341.,168.,61.,'Four flexible tabs',
            'Die-cut VMQ 0.90. Seat at Y257 to 264. Bond only on the lands. Keep all three pairs of lips free to deflect.')
        y=self.note(24.,111.,174.,'CK-Grip   /   machine from 6061-T6',
            'Outside 120 × 47 with R4 corners. Through pocket 116 × 42, R2, 2 from each X end, 3 from the front and 2 from the rear. Machine the 9-deep lip from the open floor. Its reach from the inside front is 13.50. Preserve the 3-wide continuous root.')
        y=self.note(24.,y,174.,'Grip position and short hex keys',
            'Front well lower left (68, 49.50). Rear (236, 258.50), rotated 180°. Finger pad 0.25 on Z90.95. Clip 3 AF into the front cheek and 1.5 AF into the rear. Each L key has 27.50 and 17.50 straight runs joined by a 90° R4 centre bend.')
        self.note(24.,y,174.,'Access limit',
            'Pull each key inward off three jaws, yaw below the grip lip, then lift. A straight pull up fouls. Four-finger clearance is 0.20 to the lip and 0.35 to the pad. The 24 gauge snags. Check actual hands before crediting grip access.',warn=True)
        y=self.table(221.,110.,[59.,44.,77.],[
            ['Dielectric rack','Bottom Z','Local limits in case axes'],
            ['Wedge recess','4.70','X15.70 … 25.30    Y235.70 … 276.20'],
            ['Driver recess','4.70','X29.70 … 39.60    Y235.70 … 294.30'],
            ['Finger opening','4.70','X12 … 42    Y265 … 273'],
            ['2 AF key recess','11.80','X44.50 … 68    Y240.50 … 274'],
            ['Key finger slot','8.50','X42.50 … 55    Y243 … 250']])
        y=self.note(221.,y-8.,180.,'Tool restraint and removal',
            'Set the block on the floor liner. Top Z14.40 with R2 outside corners. Fit the four tabs from X12, 24.35, 38.65 and 46.75 in the order above the tools. Exact key recess and tool shapes are in the packed CAD.')
        self.note(221.,y,180.,'Retention proof',
            'Check blade clearances, tab tear force, clip retention, tool extraction and repeated wear. No tool may become loose inside a loaded case.',warn=True)

    def register(self):
        self.start('Packed lower well   /   sole contacts, tray seats and removable webbing   /   all bearing coordinates refer to fitted metal')
        s=.49
        x,y=34.,53.
        X=lambda a:x+s*a
        Y=lambda b:y+s*b
        self.label(x,249.,'CONTACT PLAN   /   BASE IN CASE AXES')
        self.box(x,y,L*s,D*s,INK,LIGHT)
        for j in range(3):
            self.box(X(16.30+126.*j),Y(4.05),126.*s,203.25*s,HAIR,PAPER)
            self.txt(X(79.30+126.*j),Y(101.),'S0'+str(j+1),3.1,STEEL,True,'center')
        self.box(X(75.9),Y(210.),343.70*s,141.50*s,HAIR,PAPER)
        self.box(X(12.),Y(232.),59.*s,68.*s,TEAL,LIME)
        self.txt(X(41.5),Y(263.),'TOOLS',2.7,TEAL,True,'center')
        self.box(x,Y(208.1),L*s,s,None,INK)
        for r in rows(HERE/'Lift.csv'):
            a,b,c,d=[float(r[k]) for k in ('X0','Y0','X1','Y1')]
            self.box(X(a),Y(b),(c-a)*s,(d-b)*s,None,'CEE8EC')
        for r in rows(HERE/'Lands.csv'):
            a,b,w,h=[float(r[k]) for k in ('CaseX','CaseY','SizeX','SizeY')]
            top=r['Contact']=='Upper'
            if not top:
                self.box(X(a-w/2.),Y(b-h/2.),w*s,h*s,STEEL,BLUE,.2)
        for r in rows(HERE/'Lands.csv'):
            a,b,w,h=[float(r[k]) for k in ('CaseX','CaseY','SizeX','SizeY')]
            if r['Contact']!='Upper':
                continue
            self.box(X(a-w/2.),Y(b-h/2.),w*s,h*s,TEAL,SAND,.24)
            if r['PinSeat']!='Flat':
                self.dot(X(a),Y(b),1.,TEAL,PAPER)
            if r['Owner']!='Station':
                self.txt(X(a)+(6. if b>330. else 0.),Y(b)+(-1. if b>330. else 4.),r['Ref'].replace('OEM','O').replace('Dock','D'),2.78,INK,True,'center')
        self.dh(x,X(L),Y(D)+8.,Y(D),'424')
        self.dv(y,Y(D),x-8.,x,'355')
        self.dv(y,Y(208.1),X(L)+7.,X(L),'208.10')
        self.box(x,40.,5.,3.,TEAL,SAND)
        self.txt(x+7.,40.,'Upper seat',2.8)
        self.box(x+38.,40.,5.,3.,STEEL,BLUE)
        self.txt(x+45.,40.,'Sole contact',2.8)
        self.box(x+79.,40.,5.,3.,None,'CEE8EC')
        self.txt(x+86.,40.,'Lift web',2.8)
        self.dot(x+123.,41.5,1.25,TEAL,PAPER)
        self.txt(x+126.,40.,'Locator',2.8)
        self.txt(x,28.5,'Lands.csv   /   20 upper pads, 18 sole pads and 4 locators',3.,STEEL,True)
        x=264.
        self.label(x,249.,'PRELOAD BY CONTACT   /   N')
        y=self.table(x,243.,[57.,26.,26.,31.],[
            ['Interface','Target','Range','Axial trial'],
            ['Station top, 12','17','14–20','50'],['Station foot, 12','17','14–20','75'],
            ['OEM top, 4','24','22–26','50'],['OEM skids, 2','48','44–52','130'],
            ['Dock top, 4','18','16–20','65'],['Dock sole, 4','18','16–20','100']])
        y=self.note(x,y-8.,139.,'Assembly axes',
            'Translate the packed row by (16.30, 3.70, 1.90) and the load by (407.90, 151, 2). Set all shoulders at fitted height. Select free thickness at each contact using BearingFit.csv. Total reference preload is 372 N on each face.')
        y=self.note(x,y,139.,'Upper pins',
            'At O1, O4, D1 and D2 use Ø3.80 with 2.20 below the pressure face. The last 0.20 tapers to Ø3.10. Gauge Ø4.20 holes, 3.50 deep, with full 5.60 slots at O4 and D2. Leave at least 0.25 to the bottom after travel.')
        y=self.note(x,y,139.,'Loading textiles',
            'Use 0.20 dielectric web, R0.25 inside folds. Pair two runs beneath each payload. Join ends to the two crossbars of that group. Layout, widths and neutral cuts in Lift.csv. Treat handle laps and grip access as trial features.')
        self.note(x,y,139.,'Handling limits',
            'Keep strips clear of controls and cable exits. Support both sections independently while seating or lifting. Prove grip, stability, joints and sag before relying on the textiles. The 100 N Base2 sensitivity exceeds the narrow-strip stress screen. Establish actual service limits. See Supports.md.',warn=True)

    def lane(self):
        self.start('One lane in its local frame   /   dry horizontal section through the force leads   /   three identical stations and lead pairs')
        x,y,s=26.,134.,.88
        X=lambda a:x+a*s
        Y=lambda b:y+b*s
        self.box(x,y,416.*s,116.*s,HAIR,LIGHT,.28)
        for r in rows(HERE/'SeatJobs.csv'):
            a,b,u,v=[float(r[k]) for k in ('X0','Y0','X1','Y1')]
            if r['Instance'].endswith('Band') or r['Instance']=='Cap':
                continue
            self.box(X(a),Y(b),(u-a)*s,(v-b)*s,HAIR,LIME,.19)
        self.cad('lane',x,y,s,w=.17)
        for r in rows(HERE/'SeatJobs.csv'):
            if r['Instance'].endswith('Band'):
                a,b,u,v=[float(r[k]) for k in ('X0','Y0','X1','Y1')]
                self.box(X(a),Y(b),(u-a)*s,(v-b)*s,TEAL,None,.29)
        self.dh(x,X(416.),Y(126.),Y(116.),'416   /   LOCAL INDEX SPAN')
        self.dv(y,Y(116.),x-8.,x,'116')
        self.txt(X(132.),Y(78.),'P  /  COVERED F101',3.0,RED,True)
        self.txt(X(121.),Y(40.),'N  /  DIRECT',3.0,INK,True)
        self.arrow(X(236.),Y(105.),X(239.),Y(85.),X(248.),Y(85.),'BARREL SEAT')
        self.arrow(X(132.),Y(104.),X(115.),Y(90.),X(94.),Y(90.),'SPLICE')
        self.arrow(X(58.),Y(13.),X(68.),Y(40.),X(85.),Y(40.),'Ø6.80')
        self.txt(26.,126.,'Pale green areas locate the supports below section. Green outlines identify the three removable keeper spans.',2.93,STEEL)
        y=self.table(18.,115.,[38.,39.,39.,46.],[
            ['Lane origin','X','Y','Orientation'],['S01','4','4','+X, +Y'],['S02','4','120','+X, +Y'],['S03','420','351','−X, −Y']])
        y=self.note(18.,y-9.,161.,'Seat locations',
            'All three lane origins lie at Z91.20. Install the 32 restraints of SeatJobs.csv per lane. Trim specified underside slots from the low-X corner before fitting. Relieve narrow edge trims in the mould or during fitting. Verify rib clearance on the joined shelf.')
        self.note(18.,y,161.,'Highest installed feature',
            'Keeper tops are 30.75 above the lane origin. Static clearance to the lid is 1.85. Allow 0.75 tray rise, 0.65 lid sag and 0.30 fitted error. Verify the remaining 0.15 under load.',warn=True)
        y=self.table(193.,115.,[54.,41.,40.,76.],[
            ['Twin push seat','X','Y','Bore centre spacing'],['Entry pair','60.00','9.20','7.60'],['Rear pair','60.00','101.05','8.10'],
            ['Return bend','14.075','55.00','7.85   /   axis +Y'],['Boot pair','132.00','25.50','9.00']])
        y=self.note(193.,y-9.,210.,'Snap and keeper details',
             'Twin seats have Ø7.10 bores, 4.80 chord and 5.60 push throats centred on Z18. The Ø12.10 body seat at X236.061 retains the stationary barrel. Leave the fuse knob, strain reliefs and sensor wires free. The keeper web is 9.00 wide by 0.80 with R2.40 bends.')
        self.note(193.,y,210.,'Dry release',
             'Shift the keyhole eye by 7.50 to release the Ø6.20 head through Ø6.70. The Ø3.90 stem rests in the Ø4.30 end behind a 3.40 throat. Verify ±3.00 axial travel of each covered clamp and a 0.30 reserve at the end stops.')

    def cable(self):
        self.start('W101 positive breakout   /   one covered holder per positive cable   /   use purchased parts at the installation dimensions')
        x,y,s=25.,208.,1.63
        X=lambda a:x+s*a
        self.cad('inline',x,y,s,w=.21)
        self.dh(X(0.),X(206.),244.,y+13.,'206.00   /   ILLUSTRATED STRAIGHT PROJECTION TO GRIP')
        self.dh(X(32.14),X(77.86),185.,y-7.,'45.72 max.')
        self.dh(X(130.),X(182.8),185.,y-14.3,'52.80 ±2.50')
        self.dh(X(77.86),X(130.),185.,y-7.,'52.14')
        self.dh(X(182.80),X(206.),185.,y-4.5,'23.20 axial')
        for a,label in ((16.,'10 AWG'),(55.,'19164-0077'),(104.,'14 AWG'),(156.,'01500603Z  +  F101'),(198.,'TOOTH_P')):
            self.txt(X(a),231.,label,3.08,INK,True,'center')
        self.txt(25.,174.5,'Moulded holder and cap seats are purchased envelopes. The coupon must confirm termination, temperature, retention, full draw and contact position.',2.90,STEEL)
        self.label(19.,161.,'CUT LIST   /   THREE OF EACH PER KIT')
        records=[['Wire','AWG','Rough','Fitted','Plug strip','Far strip','End']]
        for q in rows(HERE/'Cuts.csv'):
            if q['State']=='Packed':
                records.append([q['Piece'],q['AWG'],q['Rough']+' ±1.5',q['Fitted']+' ±'+q['FittedPlusMinus'],
                                q['PlugStrip'],q['JawStrip'],q['JawPad']])
        y=self.table(19.,155.,[33.,21.,38.,38.,28.,26.,44.],records)
        y=self.note(19.,y-8.,227.,'Polarity and sensor routing',
           'Use JBAT1.1 for W101_F and JBAT1.2 for W102_F. Independent 24 AWG sensor pairs on J110.4 / .5 and J110.9 / .10 terminate at insulated resistor leads. Do not connect the unused opposing brass jaw. See Cuts.csv and Lays.csv for the branches, net names and developed lengths.')
        y=self.note(19.,y,227.,'Positive tail and chafe sleeve',
           'Retain the factory 14 AWG loop ends in the purchased holder. From the fixed half fit 40.264 through the solder tip, including 12 of jacket and 5 stripped inside the grip. Of 23.264 outside the grip, protect 22.064 with Ø5.50 tubing. Keep both ends of the sleeve 0.60 clear. Fit 71.84 at the knob, including 7.14 stripped into the A barrel.')
        self.note(19.,y,227.,'Stock spring clamps',
           'One Mueller BU-111-2 and one BU-111-0 per set. Check 106.68 × 53.34 × 22.35 nominal stock before adding the sensing bed and pull-off cap. Incoming inspection and full-load qualification remain open.',warn=True)
        self.label(262.,161.,'INSULATED SENSOR   /   BOTH CLIPS')
        x,y,s=272.,120.,3.78
        self.cad('bead',x,y,s,67.5,5.7)
        self.dh(x,x+31.50*s,y-7.,y,'31.50')
        self.dv(y,y+6.90*s,x-6.,x,'6.90')
        self.txt(273.,152.,'4.99 kΩ × 2',2.95,TEAL,True)
        self.txt(388.,152.,'NTC',2.95,TEAL,True,'right')
        y=self.note(262.,102.,140.,'Exterior cast bed',
           'Set the insulated bed on the cabled arm from local X67.50 to 99.00, Y5.70 to 12.60. Thickness 4.65. Seat the bead on Y9.15. Use 3.00 covered laps and maintain isolation through the full opening stroke.')
        y=self.note(262.,y,140.,'F101 protection',
           'Retain 0314020.MXP, 20 A ceramic 3AB. The short source segment remains unfused. Protect the long lead and boot from a downstream short. Never treat the holder as a disconnect.')
        self.note(262.,y,140.,'Electrical holds',
           'The 12 A holder selection guidance, actual DC interruption and single-jaw heating need resolution. No rating change follows from this drawing.',warn=True)

    def bench(self):
        from loom import deployed,terminal,POST_Y
        from lead import stock
        self.start('Dry benchmark only   /   six Ø10 post gauges   /   origin at S01   /   station pitch 126   /   empty case and detached guards parked separately')
        x,y,s=31.,43.,.25
        X=lambda a:x+s*(a+540.)
        Y=lambda b:y+s*(b+465.)
        self.label(x,248.,'PLAN   /   REFERENCE ENVELOPES AND CABLE CENTRES')
        self.box(X(-530.),Y(59.),235.*s,142.*s,STEEL,BLUE)
        self.box(X(-502.75),Y(67.),210.*s,126.*s,INK,LIGHT,.28,1.7)
        self.txt(X(-397.),Y(124.),'NTS  /  450 W',3.,INK,True,'center')
        self.box(X(-125.),Y(59.),128.57*s,140.*s,STEEL,BLUE)
        self.txt(X(-63.),Y(124.),'DOCK',3.,INK,True,'center')
        self.line(X(-292.75),Y(148.),X(-125.),Y(148.),STEEL,.3,True)
        self.line(X(-292.75),Y(107.),X(-125.),Y(107.),STEEL,.3,True)
        self.dh(X(-292.75),X(-96.75),Y(246.),Y(200.),'196 travel')
        self.dh(X(0.),X(378.),Y(246.),Y(203.),'378   /   3 × 126')
        self.dv(Y(-380.),Y(0.),X(-510.),X(-198.),'380')
        self.txt(X(-500.),Y(28.),'OEM GFCI FACE',2.75,TEAL,True)
        self.line(X(-502.75),Y(50.),X(-502.75),Y(65.),TEAL,.35)
        self.line(X(-460.),Y(0.),X(390.),Y(0.),HAIR,.18,True)
        for j in range(3):
            self.box(X(126.*j),Y(0.),126.*s,204.*s,INK,LIGHT)
            self.txt(X(126.*j+87.),Y(160.),'S0'+str(j+1),3.,INK,True,'center')
            self.box(X(126.*j+80.),Y(0.),45.*s,45.*s,WARM,SAND,.21)
            self.box(X(-162.50+126.*j),Y(-465.),116.*s,170.*s,STEEL,LIGHT,.28,1.7)
            for i,c in enumerate((RED,INK)):
                path=[(X(a+j*126.),Y(b)) for a,b in self.sections['routes'][i]]
                self.path([path],c,None,1.12,False)
                f=deployed(i,0).frame()
                bx=f.p.x+j*126.
                by=f.p.y
                def Q(k):
                    return X(bx),Y(by-k)
                self.path([[Q(0.),Q((206.,32.)[i])]],c,None,.66,False)
                if i==0:
                    self.box(X(bx-8.75),Y(by-182.8),17.5*s,52.8*s,INK,STEEL,.18,1.)
                    self.box(X(bx-4.29),Y(by-77.86),8.58*s,45.72*s,WARM,SAND,.18)
                g=f.at(stock(i))
                arm=[]
                for u,v in ((1.,22.9),(58.,0.),(96.,-4.70)):
                    p=g.move((u,v,0.))
                    arm.append((X(p.x+126.*j),Y(p.y)))
                self.path([arm],c,None,2.60,False)
                for v in (-22.,22.):
                    p=g.move((1.,v,0.))
                    self.path([[arm[1],(X(p.x+126.*j),Y(p.y))]],c,None,1.7,False)
                self.dot(X(terminal(i,j)),Y(POST_Y),1.25,INK,PAPER,.34)
                self.txt(X(terminal(i,j)),Y(-440.),'+' if not i else '−',4.,c,True,'center')
        self.dh(X(-139.50),X(-69.50),Y(-493.),Y(-465.),'70')
        self.txt(X(240.),Y(-486.),'DRY STANDS   /   EXCLUDED',2.8,STEEL,True,'center')
        self.label(279.,248.,'GAUGE CENTRES   /   Y−380')
        y=self.table(279.,242.,[39.,42.,43.],[
            ['Station','Positive X','Return X'],['S01','−69.50','−139.50'],
            ['S02','56.50','−13.50'],['S03','182.50','112.50']])
        y=self.note(279.,y-8.,124.,'Trial datum',
            'Height Z126. Each 116 × 170 gauge has two smooth Ø10 posts from Z112 to 133. The station port tangent is tilted 15°. Preserve free cable lengths 280 positive and 461 return.')
        y=self.note(279.,y,124.,'Bench arrangement',
            'Separate the empty case. Translate the appliance bed 196 along −X on the same support. Keep the dock at S01. Leave the OEM outlet and ventilation area clear. Use Load/Pack.md for the guard sequence and working space.')
        y=self.note(279.,y,124.,'Inspection features',
            'The amber station corners locate the stop approaches. The dark capsules indicate covered holders. Dashed spans between bed and dock identify the moving cable region. Actual wire shapes and covers are in Deployed.step.gz.')
        self.note(279.,y,124.,'Qualification remains open',
            'These dry gauges demonstrate a nominal pose. Battery geometry, fault current, touch safety, heat and operating clearance require separate verification. No live connection or use is authorized.',warn=True)

    def run(self):
        for view in (self.general,self.development,self.frame,self.hardware,self.tools,
                     self.register,self.lane,self.cable,self.bench):
            print('Sheet',self.n+1,view.__name__,flush=True)
            view()
        assert self.n==len(TITLES)
        self.c.save()


if __name__=='__main__':
    sources=json.loads(Path(sys.argv[1]).read_text(encoding='ascii'))
    Sheet(Path(sys.argv[2]),sources).run()
