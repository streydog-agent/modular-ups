"""Dimensioned vector review sheets. ReportLab base in points, drawing dimensions in mm."""
from pathlib import Path
from math import sqrt,pi
import csv,textwrap
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape,A3
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
D=Path(__file__).resolve().parent
for nm,face in [('R','Regular'),('B','Bold')]:
    pm.registerFont(TTFont(nm,'/usr/share/fonts/truetype/open-sans/OpenSans-'+face+'.ttf'))
def read(k):
    with (D/(k+'.csv')).open() as f:return list(csv.DictReader(f))
W,H=landscape(A3)
c=canvas.Canvas(str(D/'Drawings.pdf'),pagesize=(W,H),invariant=True)
c.setTitle('Custom parts  /  CP-L501 and CP-TAB  /  C01 review')
c.setAuthor('Modular UPS  /  Component engineering')
c.setSubject('C01 component definition, inspection, supplier requests and HOLD conditions')
dark='#17334A';lead='#395266';ocean='#006E70';light='#E6F2F1';orange='#BE561F';peach='#FCEEDB';white='#FFFFFF';gray='#E5EBEE';ferrite='#A8BFCC';amber='#E89949';bond='#9ACDC2'
def col(a):return HexColor(a)
def txt(x,y,s,size=11,style='R',ink=dark,align='L',limit=None):
    s=str(s)
    if limit:assert pm.stringWidth(s,style,size)<=limit,(s,limit,pm.stringWidth(s,style,size))
    c.setFont(style,size);c.setFillColor(col(ink))
    {'L':c.drawString,'C':c.drawCentredString,'R':c.drawRightString}[align](x,y,s)
def line(a,b,ink=lead,l=.8,dash=False):
    c.setLineWidth(l);c.setStrokeColor(col(ink))
    if dash:c.setDash([4,3])
    c.line(*a,*b);c.setDash([])
def rect(x,y,w,h,fill=None,ink=dark,l=.8,r=0):
    c.setFillColor(col(fill or white));c.setStrokeColor(col(ink or white));c.setLineWidth(l)
    c.roundRect(x,y,w,h,r,stroke=int(ink is not None),fill=int(fill is not None))
def circle(x,y,r,fill,ink=dark):
    c.setFillColor(col(fill));c.setStrokeColor(col(ink));c.setLineWidth(.8);c.circle(x,y,r,stroke=1,fill=1)
def path(a,ink,l=1):
    for s,t in zip(a,a[1:]):line(s,t,ink,l)
def dim(a,b,t,sz=10):
    vert=a[0]==b[0]
    c.saveState();c.translate(*a)
    if vert:c.rotate(90)
    length=(b[1]-a[1]) if vert else (b[0]-a[0])
    assert length>0
    line((0,0),(length,0),ocean)
    for x in (0,length):
        line((x,-5),(x,5),ocean)
        for d in (-1,1):line((x,0),(x+(5 if x==0 else -5),2*d),ocean)
    txt(length/2,4,t,sz,'B',ocean,'C');c.restoreState()
def tag(x,y,t,ink=ocean):
    txt(x,y,t,11,'B',ink)
def note(x,y,w,key,text):
    tag(x,y,key)
    y-=19
    for s in simpleSplit(text,'R',11.3,w):
        txt(x,y,s,11.3);y-=16
    return y-12
def column(x,y,w,rows):
    for k,t in rows:y=note(x,y,w,k,t)
    assert y>44,(y,k)
def table(x,y,widths,rows,h=27,size=10.5):
    yy=y
    for i,row in enumerate(rows):
        rect(x,yy-h,sum(widths),h,dark if not i else (light if i%2 else '#F4F7FA'),None)
        xx=x
        for cell,w in zip(row,widths,strict=True):
            txt(xx+7,yy-h/2-4,cell,size,'B' if not i else 'R',white if not i else dark,limit=w-10)
            xx+=w
        yy-=h
    return yy
def head(no,doc,title,desc):
    rect(0,H-12,W,12,ocean,None)
    txt(40,798,'MODULAR UPS     /     COMPONENT ENGINEERING      •      '+doc,12,'B',ocean)
    txt(40,752,title,28,'B')
    txt(40,727,desc,12,'R',lead)
    rect(985,755,161,46,peach,None)
    txt(1065,783,'REVIEW  /  HOLD',13,'B',orange,'C')
    txt(1065,766,'C01     •     '+str(no)+' of 7',11,'B',orange,'C')
    line((40,708),(1146,708),dark,1.3)
    line((40,48),(1146,48),lead)
    txt(40,26,'CP   /   C01       •       mm throughout       •       Do not scale       •       Geometry.csv and Axis.csv control nominal stations',10,'B',lead)
    txt(1146,26,'No fabrication, order, assembly or powered work authorized',10,'B',orange,'R')
def finish():c.showPage()
def plot(x0,y0,s,base1=0,base2=0):
    def p(x,y):return (x0+s*(x-base1),y0+s*(y-base2))
    def b(x,y,w,h,color,r=0,ink=dark):
        rect(*p(x,y),w*s,h*s,color,ink,.85,r*s)
    return p,b
def ferr(b):
    for z in [17.4,63.7]:b(11.5,z,55,8.9,ferrite)
    for x in [11.5,57.8]:
        for z in [26.3,45]:b(x,z,8.7,18.7,ferrite)
    for z in [26.3,60.145]:b(30.45,z,17.1,3.555,ferrite)
    for i in range(5):
        b(30.45,29.855+7.4*i,17.1,.69,peach)
        if i<4:b(30.45,30.545+7.4*i,17.1,6.71,ferrite)
def turns(b,p,s):
    b(28.85,28,20.3,34,light)
    for z in (27,62):b(25,z,28,1,bond)
    for k in range(11):
        b(28.1,29.8+k*2.5,21.8,2,peach,.24)
    for k in range(12):b(26.6,32+k*2.30,24.8,2,amber,.35)
    b(46,29.8,15.5,2,amber)
    b(16.5,32,11,2,amber)
def plates(b):
    for z in [16.2,72.8]:b(11,z,56,1,ocean)
def exits(b):
    b(55.8,16.8,9.5,16,light)
    b(11,30.5,11.2,37,light);b(10.6,62.4,0.9,5.1,light)
    b(10,63.4,8.2,3.2,amber)
    b(15,31.4,3.2,35.2,amber)
    b(18.2,32,3.3,2,amber)
    b(60.4,17.6,3.2,14.2,amber)
    b(56.5,29.8,7.1,2,amber)
    b(60.4,17.6,3.2,2.4,orange)
head(1,'CP-L501    /    01','Reactor assembly and mounting datums','One inductor per station. Model replaces the gapped E55 envelope only. Use Source1 deployed coordinates before instance translations.')
p,b=plot(106,215,7.1,10,16)
tag(50,677,'A    /    FRONT ELEVATION     •     +Z up, +X right, looking toward rear')
ferr(b);turns(b,p,7.1);plates(b);exits(b)
b(10,9,58,7,gray,1.3)
txt(*p(39,11.8),'S27   /   existing PEEK support',11,'B',dark,'C')
line(p(39,17.4),p(39,74.9),ocean,.6,True)
dim(p(10,76.5),p(68,76.5),'58.00 envelope')
dim(p(5,16),p(5,74),'58.00 maximum')
dim(p(10,5.5),p(67,5.5),'57.00 nominal occupied')
txt(*p(15.85,64.5),'T2',10,'B',dark,'C')
circle(*p(62,22),4.8,ocean)
txt(*p(57.8,20.7),'T1',10,'B',dark,'C')
txt(58,116,'A   Z16.00 seat     /     B   X10.00 switch end     /     C   Y132.60 input face',10,'B',ocean)
txt(58,91,'Guard faces shown transparent. Insulation and bond lines per sheets 2–4.',10)
tag(577,677,'B    /    TOP PLAN     •     +Y up, +X right')
p,b=plot(620,444,6.35,10,132.6)
b(10,132.6,58,31,None,1.3,ocean);b(11,137.6,56,21,ocean)
b(25,132.9,28,30.4,light,2.5);b(11,137.6,56,21,ocean)
b(11,133,11.2,4.5,bond);b(10.6,134,.9,7.8,bond);b(55.8,132.8,9.5,4.7,bond)
b(60.4,132.6,3.2,1.1,orange);b(10,134.4,.9,6.4,amber)
dim(p(72,132.6),p(72,163.6),'31 max')
txt(*p(39,147.5),'L2    56 × 21 × 1',11,'B',white,'C')
txt(620,420,'Nominal solids occupy X10–67, Y132.60–163.30, Z16–73.80.',11)
column(577,375,555,[
('Critical interfaces','T1 at X62 Z18.80, normal −Y, receives W01 F562A from Control J562.1. T2 at Y139.10 Z65, normal −X, receives W01 M05 from Power J551.1. Mark T1 with a permanent dot. No metal fastener through the coil.'),
('Support and load path','One 55 × 20.8 × 0.20 A5 cured bed to S27. Key the body in a nonmagnetic jig from A/B/C until the bond is accepted. Gauge both feet and the terminal attitude independently of the wire joints. No harness load through W1.'),
('Volume and control','After cure, retain the entire R1 reservation including R1.30 rounded edges. L2 clears the nearest C502 collars by 2.95 nominal and W01 M04 by 1.05. Freeze tooling only after stack review. Use station coordinates for in-process inspection at 20 ±2 °C.')])
finish()
head(2,'CP-L501    /    02','Section through the centre post','Two matched TDK B66335G0000X187 N87 blanks. The centre post is segmented and shimmed. No intentional return-leg gap.')
tag(52,673,'C    /    XZ SECTION AT Y148.10')
p,b=plot(100,228,7.0,11.5,17.4);ferr(b)
dim(p(11.5,76),p(66.5,76),'55.00 ±0.10')
dim(p(6.8,17.4),p(6.8,72.6),'55.20 ±0.06')
dim(p(20.2,23.5),p(57.8,23.5),'37.60 ±0.06')
dim(p(30.45,13),p(47.55,13),'17.10')
dim(p(71,26.3),p(71,63.7),'37.40 window')
for i in range(4):
    txt(*p(39,33.4+i*7.4),'P'+str(i+1),11,'B',dark,'C')
for i in range(5):txt(*p(49.8,29.75+i*7.4),'G'+str(i+1),9,'B',orange)
for i,z in enumerate([20.3,67.5]):txt(*p(39,z),'E'+str(i+1),12,'B',dark,'C')
txt(60,162,'5 × 0.690 ±0.015 cured gaps    /    7.40 basic pitch',11,'B',ocean)
txt(60,141,'First gap centre Z30.20. Four post blocks 6.710 nominal.',10.5)
txt(60,121,'Origin X39 Y148.10. Match-grind stubs to 3.555 nominal.',10.5)
txt(60,101,'Butt both returns at Z45.00. Control total post stack independently.',10.5)
tag(588,673,'D    /    B1 FORMER, PLAN FROM ABOVE')
p,b=plot(630,442,6.1,25,132.9)
b(25,132.9,28,30.4,bond,2.5)
b(28.85,136.05,20.3,24.1,white,2.15)
b(30.05,137.25,17.9,21.7,light,.5)
txt(*p(39,149.3),'17.90 × 21.70',10,'B',dark,'C')
txt(*p(39,146.7),'R0.50 bore',10,'B',dark,'C')
dim(p(25,129.5),p(53,129.5),'28.00')
dim(p(21.7,132.9),p(21.7,163.3),'30.40')
column(840,630,304,[
('B1   /   PEEK 450G, natural','Centre X39 Y148.10. Single piece sleeve 20.30 × 24.10 R2.15. Z27 to 63. Two 1.00 flanges at Z27 and Z62. Outside R2.50. ±0.04, deburr R0.10. No conductive filler.'),
('Incoming ferrite selection','Grind to 20.80 ±0.04 depth, centre width 17.10 ±0.03, returns 8.70 nominal. Sort before cutting. Reject undersize stock. Check bore with actual post.')])
column(588,367,552,[
('Match grind and gap procedure','Diamond cut the centre legs only, salvage two blocks per blank and lap faces. Hold roughness Ra ≤0.8 µm. Parallel within 0.01 across face. Use 0.650 ±0.005 G11 spacers with filled insulating epoxy split evenly between faces. Grind ferrite to the measured stack, never force the core shut.'),
('Magnetic acceptance takes precedence','Keep effective contact area ≥351 mm² at the centre. Limit total dry return seam to 0.015, with no chips or adhesive on mating faces. Characterize AL over 10–30 N axial fixture load and after bonding. Require 133.47–147.52 nH/turn² at 25 °C. If a new shim or turn count is needed, stop and revise the design.'),
('Witness','Map G1–G5 before closure, record individual spacers, pressure and final dimensions. Bond the outer sidewalls across seams with a nonconductive fillet ≤0.25 into free space. Do not mill away a return leg.')])
finish()
head(3,'CP-L501    /    03','Winding path, insulation and polarity','22 continuous turns clockwise viewed from +Z. Inner layer climbs from the dotted T1 end. Outer layer returns to T2.')
tag(52,672,'E    /    TANGENT PLAN     •     +X right, +Y up')
p,b=plot(143,334,9.55,23,132.6)
for a,d,r,color in [(12.4,14.30,4.40,amber),(11.8,13.70,3.80,white),(11.7,13.6,3.70,light),(10.9,12.80,2.90,amber),(10.30,12.2,2.30,white),(10.15,12.05,2.15,bond),(8.95,10.85,.5,white)]:
    b(39-a,148.1-d,a*2,d*2,color,r)
txt(*p(39,149.2),'B1 bore',12,'B',dark,'C')
txt(*p(39,146.6),'+Z toward reader',10,'R',lead,'C')
line(p(61.5,135.3),p(45,135.3),orange,2)
line(p(33,133.8),p(16.5,133.8),orange,2)
path([p(52,135.9),p(50,135.3),p(52,134.7)],orange,2)
path([p(23,134.4),p(21,133.8),p(23,133.2)],orange,2)
circle(*p(61.5,135.30),4,ocean);txt(*p(60.4,137.0),'T1',11,'B',ocean,'C')
txt(*p(17.4,135.7),'T2',11,'B',orange,'C')
dim(p(26.6,130.0),p(51.4,130.0),'24.80 outer axis')
dim(p(21.9,133.8),p(21.9,162.4),'28.60 outer axis')
tag(53,276,'F    /    REAR JOG     •     XZ, one rising step')
p,b=plot(121,153,18,30,30.8)
path([p(31,30.8),p(33.4,30.8),p(44.6,33.3),p(47,33.3)],orange,3)
dim(p(33.4,28.8),p(44.6,28.8),'11.20 run')
dim(p(49,30.8),p(49,33.3),'2.50')
txt(55,226,'R7 tangent bends at both ramp intersections. Reverse at layer 2.',10.5)
txt(55,78,'Centreline sketch. Axis.csv controls the rounded three-dimensional path.',10.5)
table(553,668,[112,142,144,192],[['Feature','Inner L1','Outer L2','Tolerance or process'],['Turns','11 up','11 down','No splice'],['First Z','30.80','58.30','±0.05'],['Pitch','+2.50','−2.30','±0.03, no buildup'],['Half X / Y','10.90 / 12.80','12.40 / 14.30','±0.03 to centreline'],['XY bend R','2.90','4.40','Centreline ±0.03'],['Exit XYZ','61.5 / 135.3 / 30.8','16.5 / 133.8 / 33.0','Pre-weld, locate ±0.05']],26)
column(553,448,584,[
('Square corners on model W1, radiused corners on stock','Soft annealed ETP copper, 2.00 ±0.02 axial by 1.20 ±0.02 radial. Corner R0.15 ±0.05. Enamel class 180, dual polyesterimide / polyamide-imide. Finished maximum 2.10 × 1.30. Require 155 °C compatible system certification. Reject edge cracks, pinholes or turn displacement.'),
('Layer crossover','On the front straight at Z58.30 transition from X45 Y135.30 to X33 Y133.80 with R8 tangents. Travel toward −X. Rear jog points X33.40 and X44.60. One cut length 2,130.19 nominal after trim. Allow process grip outside the trim. No joint within 22 turns.'),
('Insulation and winding controls','Install I1 polyimide film 0.10 between layers Z32.20–56.90. I2 outer jacket 0.15 at Z34.30–59.80. Butt seams on opposite sides. Edge tape and sleeve both tails to weld windows. Maintain 0.10 free to unrelated enamel between turns after cure. Coupon the first turn, R7 jog, crown and both welds.'),
('Inspect before insertion','Trial 8–12 N back tension, nonmetallic tooling and supported start. Photograph each layer with index and polarity. Reject spreading above 30.4 overall depth or any change in topology. Witness bend, strip and varnish compatibility before tooling approval.')])
finish()
head(4,'CP-L501    /    04','Terminal blocks, insulating guards and joints','C10100 copper, H02 temper, machined from solid. Finished profiles ±0.03. Datum faces T1 and T2 located within ±0.05 after bonding.')
tag(52,675,'G    /    T2 SWITCH TERMINAL, FRONT AND PLAN')
p,b=plot(78,340,8,10,31.4)
b(11,30.5,11.2,37,light);b(10.6,62.4,0.9,5.1,light)
b(15,31.4,3.2,35.2,amber);b(18.2,32,3.3,2,amber);b(10,63.4,5,3.2,amber)
dim(p(6,31.4),p(6,66.6),'35.20')
dim(p(10,27.4),p(18.2,27.4),'8.20')
txt(104,471,'T2',10,'B',dark,'C')
p,b=plot(261,454,13,10,134.4)
b(10.6,134,0.9,7.8,light);b(10,134.4,8.2,1,amber);b(10,135.4,.90,5.40,amber)
dim(p(10,143),p(18.2,143),'8.20')
dim(p(20.4,134.4),p(20.4,140.8),'6.40')
line(p(10,137.5),p(10,140.7),orange,3)
txt(256,420,'Switch boss width 0.90',10.5,'B',ocean)
txt(256,400,'X10 contacts M05 only.',10.5)
tag(490,675,'H    /    T1 INPUT TERMINAL, FRONT')
p,b=plot(521,385,13,55.8,16.8)
b(55.8,16.8,9.5,16,light)
b(60.4,17.6,3.2,14.2,amber);b(56.5,29.8,3.9,2,amber);b(60.4,17.6,3.2,2.4,orange)
dim(p(56.5,35.1),p(63.6,35.1),'7.10')
dim(p(67,17.6),p(67,31.8),'14.20')
dim(p(60.4,14.5),p(63.6,14.5),'3.20')
txt(487,323,'Input boss projects 1.10 from web.',10.5)
txt(487,303,'Expose 3.20 × 2.40 to F562A only.',10.5)
tag(759,675,'J    /    STOCK AND FINISHED LIMITS')
column(759,642,380,[
('T1   /   L_IN','X60.40–63.60, Y133.70–134.70, Z17.60–31.80. Add top ear to X56.50 at Z29.80–31.80. Boss to Y132.60 from Z17.60 to 20.00. Weld to W1 at Y134.70.'),
('T2   /   SW1','X15–18.20, Y134.40–135.40, Z31.40–66.60. Ear to X21.50 at Z32–34. Head to X10 at Z63.40–66.60. Extend first 0.90 in X to Y140.80. Weld to W1 at Y134.40.'),
('Finish','Deburr R0.10 maximum. Silver 3–5 µm on external joint faces only, subject to weld compatibility. Bare clean copper at winding laps. Seal all exposed metal after inspection except the mating windows. No sharp edge beneath insulation.')])
column(52,253,510,[
('F1 / F2   •   insulating exit castings','Class F, flame-retardant, low-shrink filled electrical epoxy. Net volumes follow STEP. Use a compliant sleeve over the enamel transition. Keep voids, conductive filler and flash off joint windows. A1/A2 are 0.20 ±0.03 bond pads to the ferrite front. F2 side return X10.60–11.50 Y134–141.80 Z62.40–67.50. Require ≥0.50 solid from T2 to E2.'),
('Internal lap','Strip 5.00 ±0.10 of copper on each finished end. Support both sides during ultrasonic welding. Require ≥4.5 overlap and ≥80% joined area of the 5 × 2 face by sectioned coupon. Keep all strain off the winding.')])
column(609,253,532,[
('External handoff   /   #70','F562A presents 3.2 × 2.4. Match the 3.2 × 0.3 M05 strip to T2 with supported end welding before closing access. No extra joint or protrusion past the reserved face. Require process coupons, isolated tool access, strain relief, retained cover, ≤0.10 mΩ per joint at 20 °C and hot proof.'),
('Stop condition','The nominal M08 gap to T1 is occupied by F562A. The 0.35 joint allowance has −0.10 residual under the 0.45 trial. Control clearance is also short. Do not force a joint, thin a dielectric or shift the core to make it fit.')])
finish()
head(5,'CP-TAB    /    01','TO-220 tab-up lead forming and inspection','Factory inserts only, excluded from installed stock. Confirm shoulder support, plating strain, springback and solderability with each component supplier.')
tag(53,672,'K    /    SECTION NORMAL TO X THROUGH EACH PIN')
p,b=plot(124,433,24,0,-2)
b(-2,-4.175,1.3,1.60,gray);b(.7,-4.175,1.3,1.60,gray)
b(6.3,-1.775,4.25,4.70,ferrite)
b(6.3,2.925,4.25,1,bond)
b(6.3,3.925,4.25,.40,gray)
# Centreline of Q form from finished tip, station Z88 to Z93.075.
line(p(0,-5.075),p(0,-1.6),orange,11.28)
c.setLineWidth(11.28);c.setStrokeColor(col(orange))
c.arc(*p(0,-3.2),*p(3.2,0),startAng=90,extent=90)
line(p(1.6,0),p(6.3,0),orange,11.28)
dim(p(0,5.1),p(6.3,5.1),'6.30 ±0.05')
dim(p(-2.9,-5.075),p(-2.9,0),'5.075 Q')
txt(*p(8.35,1.0),'Q body',10,'B',dark,'C')
txt(*p(8.35,3.3),'S26',10,'B',dark,'C')
txt(*p(1.85,-1.3),'R1.60 neutral',10,'B',ocean)
txt(*p(3.1,-3.5),'Power laminate',10,'B',lead)
txt(58,320,'Q section shown. Tab Z96.00, face of S05 Z97.00.',10.5)
tag(52,282,'L    /    RECEIVING GAUGE, VIEW FROM +Z')
p,b=plot(87,106,12,-10,-6)
b(-10,-6,20,12,gray)
for x in [-2.54,0,2.54]:circle(*p(x,0),12*.61,white)
dim(p(-10,-8),p(10,-8),'20.00')
dim(p(12,-6),p(12,6),'12.00')
txt(385,200,'3 holes on Y0',11,'B',ocean)
txt(385,178,'X0, ±2.54',11)
txt(385,156,'Thickness 1.60',11)
txt(385,134,'Q Ø1.11  /  D Ø1.22',11)
table(543,667,[192,193,214],[['Dimension','Q502, Q503','D503, D504'],['Body','CSD19536KCS','STPS30100ST'],['Pin 2 X','17.50 / 33.50','49.50 / 65.50'],['Maximum section','0.90 × 0.47','0.88 × 0.70'],['Centre Z, loaded','93.075','93.090'],['Anvil inside radius','1.365','1.250'],['Shoulder clearance','0.80','0.77'],['Developed length','10.688','10.703'],['Remaining radial gap','0.087 nominal screen','0.033 nominal screen']],26)
column(543,405,593,[
('Datum transfer','Row Y131.35. Pin 1 to +X by 2.54 and pin 3 to −X by 2.54. Body face Y137.65. Finished tip Z88.00 ±0.10. Never use the offset mount hole as a tab bolt or forming stop. Confirm net, tab and body orientation against TO220.csv.'),
('FormTools.step   /   local origin on pin 2 neutral axes','Two stations 28 apart. Lower die 14 wide, front at Y=t/2, top at Z=−t/2 and 5.50 deep. Back at Y2.20. Radius the upper front edge per table. Flat upper follower Y1.65–2.20, height 2.00, underside at Z=t/2. Set actual gap on measured lead. Use polished hardened tool steel, Ra ≤0.2 µm, profile ±0.01. Recheck R1.60 ±0.03 on the sample.'),
('Gauge after springback','Gauges in the model are separate pieces, Y14 centreline. Lapped hardened steel. Bores +0/−0.003, position within 0.005. Burr-free entry only. This screens pitch. Require CMM offsets ≤0.05 radial to nominal, finished bore 1.40 ±0.05 and board location error ≤0.03. Reject cracks, plating loss or forced insertion.')])
finish()
head(6,'CP-COOL    /    01','Duct, sensors and heat transfer','Source deck in the K01 frame. S05, S10–15 and S26 belong to M01. Fan purchase belongs to K01. Sensor bodies remain proposed changes to I1.')
tag(52,674,'M    /    PLAN, S13 REMOVED')
p,b=plot(98,102,3.37,4,7)
b(4,7,78,160,gray,1.0)
for j in range(15):b(7.3+5*j,68,1.4,92,lead)
for x in (7.3,77.3):b(x,13,1.4,55,ocean)
b(8.7,13,68.6,1.4,ocean)
b(9.5,17.5,40,40,light,2)
circle(*p(29.5,37.5),58,white)
txt(*p(29.5,39.5),'B1401',11,'B',ocean,'C');txt(*p(29.5,34.5),'intake',10,'R',lead,'C')
for y in (27,44):b(60,y,8,8,amber)
for x,y in [(13.5,21.5),(45.5,21.5),(13.5,53.5),(45.5,53.5)]:circle(*p(x,y),5,ocean)
for x in [19,39,59]:
    path([p(x,163),p(x,169)],ocean,1.6)
    path([p(x-1,167),p(x,169),p(x+1,167)],ocean,1.6)
dim(p(-2,68),p(-2,160),'92.00 length')
dim(p(7.3,-.2),p(78.7,-.2),'71.40 fin stack')
tag(413,668,'N    /    REFERENCE PROBE TIPS     •     Ø3 × 10 at the coordinates below')
table(413,645,[86,103,191,83,266],[['Site','I1 input','Base XYZ','Axis','Disposition'],['RT1401','ROOF','37 / 162 / 95.30','+X','S05, between tabs and rear rail'],['RT1402','COIL','24.05 / 143.10 / 45','+Y','I2 outer wrap, no trapped lead'],['RT1403','K','33.40 / 79 / 61.80','+Y','K501 body allowance only'],['RT1404','CAN','34 / 133.30 / 82','+X','S23, clear of vent and collars'],['RT1405','AMB','24.50 / 37.50 / 110.85','+X','Rejected, overlaps intake grille']],26)
column(413,457,721,[
('Sensors   /   I1 U90147 pins 5–9, local PGND return','Proposed NTCLE413E2103F106A with 1 m twin leads trimmed to approved routes. The 10 mm body extends beyond the 6 mm I1 estimate. Trial flexible dielectric attachment 0.20 ±0.03. Verify insulation, terminal retention, thermal lag, lead proof and delivered temperature. No rigid encapsulation. Route RT1405 to an approved upstream intake revision.'),
('Duct   /   air enters from above, discharges to +Y','Fifteen 1.40 × 9 fins at 5 pitch. Fourteen 3.60 passages. Verify the 40 × 40 × 20 frame at X9.50 Y17.50 Z90.70, corner restraint, blade clearance and differential airflow. Orange marks the two nominal flow zones. Require actual U90146 sensing geometry and independent blocked-channel tests, including a normal tach signal.'),
('S26 dielectric   /   one per tab','15 × 25, nominal free thickness 1.27, seated 1.00. Check each footprint for full tab insulation with no cut, pinhole or conductive bridge. At least 120 mm² effective thermal imprint per tab for the 2.78 K/W bulk sensitivity at k=3. Verify actual pressure and contact losses. Do not clamp through the leads.'),
('Thermal veto   /   independent and retained','At the clean 24 V study point, 5 CFM predicts 64.64 °C body against 60 °C. Even 7 CFM leaves only 0.52 K at an assumed h=70. Verify under adjacent load, hot inlet, dirty passages, sag and fan loss. An unidentified temperature or missing sensor blocks admission.')])
finish()
head(7,'CP-L501    /    05','Supplier response and acceptance record','Proposal only. Require the scope-specific independent approval before any fixture, part, tool or measurement work. Record one traveller per serial.')
tag(46,674,'P    /    SUPPLIER AND LOT')
for j,(a,v) in enumerate([('Supplier and site',40),('Lot / serial',336),('Revision / deviations',605),('QA witness / date',887)]):
    txt(v,650,a,10.5,'B',lead);line((v,627),(v+245,627),lead)
table(40,604,[125,486,299,194],[
['Witness','Proposed method','Acceptance target','Record / attachment'],
['01   Materials','Trace E1/E2, spacers, B1, enamel and temperature class.','N87 match, no change to C01',''],
['02   Form','Before closure inspect datum, gap, return and turn photos.','22 turns, five gaps, T1 dotted',''],
['03   Joints','Microsection representative weld, pull and map four-wire drop.','≥80% lap, ≤0.10 mΩ per weld',''],
['04   DCR','Four-wire T1 to T2, ±1 A reversal, 20 ±1 °C corrected.','≤17.80 mΩ at 20 °C',''],
['05   L0','Demagnetized, 10 kHz, 100 mV RMS, 25 ±2 °C, no DC.','64.60 to 71.40 µH',''],
['06   Bias','Capture v−iR and flux linkage on approved current histories.','Linc 54.4–81.6 µH through 27 A',''],
['07   Dielectric','Tied ends to core and guard foil, separate isolated article.','See Inspection.csv, no breakdown',''],
['08   Ring','Low-energy turn comparison to signed reference waveform.','No collapse or changed polarity',''],
['09   Loss','Calorimetry at 12 A RMS including 2.413 A peak-to-peak.','≤8.0 W total at 100 kHz',''],
['10   Installed','Local 60 °C, critical probes, blocked air and hot recovery.','≤100 °C including uncertainty',''],
['11   Retention','Cured coupon, inertial load, mate and post-cycle reinspection.','No lift, fracture or DCR drift',''],
['12   Disposition','Reject unverified or undocumented test and component changes.','Return for engineering review','']],28,10.9)
column(43,206,514,[('Separate witness populations','Receiving records and supplier methods belong to the part lot. #28 qualifies a separately authorized single station. #35 proves endurance and thermal behaviour of the replicated configuration. A clean receiving sheet cannot qualify either.'),
('Commercial response','Quote one and three finished units independently. Separate fixture costs, lot samples, destructive coupons, yield, lead time, freight and any exception.')])
column(610,206,528,[('Qualification record','Include instrument IDs, calibration expiry, uncertainty, initial conditions, fixture revision, waveform files, probe locations and raw test data. Guard-band all limits. Quarantine any ambiguous result, substituted part or missing trace.'),
('Change control','Return marked drawings, dimensions, materials, winding sequence, process control and failure actions with the quote. No order, build or test follows from this form.')])
finish()
c.save()
