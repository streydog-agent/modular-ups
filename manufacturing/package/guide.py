"""Draw the six-page PK01 guide directly from the K01 renders and R1 pad data."""
import csv, io, subprocess
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit, ImageReader

root=Path(__file__).resolve().parents[2]
for f,font in {'R':'open-sans/OpenSans-Regular','S':'open-sans/OpenSans-Semibold','B':'open-sans/OpenSans-Bold','M':'dejavu/DejaVuSansMono'}.items():
    pdfmetrics.registerFont(TTFont(f,'/usr/share/fonts/truetype/'+font+'.ttf'))
W,H=A4
L=37
U=W-2*L
navy='#122E3A'; ink='#193945'; slate='#486471'; shade='#EAF1F1'; teal='#006B6A'; aqua='#84DECB'; gold='#F2A658'
red='#A13B1A'; warm='#FEEDDF'; line='#C9D8DA'; white='#FFFFFF'
c=canvas.Canvas(str(root/'START-HERE.pdf'),pagesize=A4, pageCompression=1,invariant=True)
c.setTitle('Modular UPS | PK01 compact design review')
c.setAuthor('Modular UPS · Release engineering')
c.setSubject('HOLD · Scope, quantities, assembly evidence and unresolved safety decisions')
def box(x,y,w,h,color):
    c.setFillColor(colors.HexColor(color));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def rule(y,x=L,w=U):
    box(x,y,w,.65,line)
def tx(x,y,s,z=10,font='R',color=ink,align='l',maxw=None):
    c.setFillColor(colors.HexColor(color));c.setFont(font,z)
    width=pdfmetrics.stringWidth(s,font,z)
    if maxw is not None: assert width<=maxw+0.1,(s,width,maxw)
    assert 0<=y<=H-4 and (x+width if align=='l' else x)<=W-4,(x,y,s)
    (c.drawString if align=='l' else c.drawRightString)(x,H-y,s)
def para(x,y,s,w,z=10.1,lead=14.7,limit=None,col=ink,font='R'):
    rows=simpleSplit(s,font,z,w)
    for i,t in enumerate(rows):tx(x,y+i*lead,t,z,font,col,maxw=w)
    end=y+(len(rows)-1)*lead
    assert limit is None or end<limit,(end,limit,s)
    return end
def image(name,x,y,w):
    f=root/'compact-kit/views'/(name+'.png')
    a,b=ImageReader(str(f)).getSize()
    h=w*b/a
    data=subprocess.check_output(['convert',str(f),'-strip','-quality','91','jpeg:-'])
    c.drawImage(ImageReader(io.BytesIO(data)),x,H-y-h,w,h)
    return y+h
def title(i,category,s,sub):
    c.bookmarkPage(str(i));c.addOutlineEntry(s,str(i))
    box(0,0,W,6,teal)
    tx(L,31,'MODULAR UPS     /     PK01     /     '+category.upper(),9,'B',teal)
    tx(W-L,31,'ENGINEERING HOLD',9,'B',red,'r')
    rule(43)
    tx(L,82,s,26,'B',navy,maxw=U)
    para(L,106,sub,U,11,15,130,slate)
def footer(i,source):
    rule(785)
    tx(L,802,source,8.3,'M',slate,maxw=U-35)
    tx(L,820,'DESK REVIEW ONLY     /     NO ORDER, BUILD, PROGRAMMING, CONNECTION OR POWER',8,'B',red)
    tx(W-L,819,f'{i:02d} / 06',9,'M',navy,'r')
    c.showPage()
def tag(x,y,t):
    tx(x,y,t,9,'B',teal)
def warn(y,h,t,s):
    box(L,y,U,h,warm);box(L,y,3,h,red)
    tx(L+14,y+20,t,11,'B',red)
    para(L+14,y+38,s,U-30,10,14,y+h-5)
def section(y,t,s,stop):
    tx(L,y,t,13,'B',navy)
    para(L,y+19,s,U,10.2,15,stop)
def table(y,heads,rows,xs,h,z=10):
    box(L,y,U,24,navy)
    for x,t in zip(xs,heads):tx(L+x,y+16,t,8.5,'B',white)
    y+=24
    for row in rows:
        for j,(x,s) in enumerate(zip(xs,row)):
            w=([*xs,U][j+1]-x)-6
            para(L+x,y+16,s,w,z,13,y+h-2,teal if j==0 else ink,'B' if not j else 'R')
        y+=h;rule(y)
    return y
def number(x,y,n,t,s,w,end):
    box(x,y-13,21,20,teal);tx(x+5,y+1,n,9,'M',white)
    tx(x+29,y+1,t,11.3,'B',navy,maxw=w-29)
    para(x+29,y+20,s,w-29,10,14.5,end)
# 01
c.bookmarkPage('1');c.addOutlineEntry('Compact review', '1')
box(0,0,W,171,navy);box(0,0,W,6,aqua)
tx(L,35,'DESIGN REVIEW     /     PK01     /     COMPACT SYSTEM',9,'B',aqua)
tx(W-L,35,'HOLD     /     0 UNITS     /     0 J',9,'B',gold,'r')
tx(L,92,'Modular UPS',42,'B',white)
tx(L,123,'Three battery sources, one controller and a removable inverter',14,'S',white)
tx(L,148,'48 V chain concept    /    86 mm station pitch    /    two boards per source',10.5,'R',aqua)
image('Row',0,171,W)
tx(L,429,'K01     /     450 W class carrier, controller, stations S01 to S03 and coded tail. Leads hidden.',9,'S',slate)
warn(450,72,'The compact design is incomplete.','Use this package to review the design on paper. No purchase, fabrication, assembly, programming, battery connection or powered test is authorized. No physical result or independent signature is supplied.')
for j,(n,t) in enumerate([('10 boards','6 routed designs'),('20.069 L','Adverse case size'),('$32,365','Product estimate, USD')]):
    x=L+j*178
    tx(x,565,n,21,'B',navy)
    tx(x,585,t,10,'S',slate)
rule(604)
tx(L,631,'Open index.html from the extracted folder',14,'B',navy)
para(L,652,'Select a review topic, trace a component in the board atlas or look up an assembly sheet and test record. Keep the folders together. Use the full edition for native sources and the complete audit.',U,10.3,15,698)
tx(L,696,'If local files are blocked, use the loopback instructions in CANDIDATE.txt.',9.6,'S',teal)
for i,(name,p) in enumerate([('Board map','2'),('Packed kit','3'),('Costs','4'),('Test records','5'),('Blockers','6')]):
    x=L+i*105.8
    box(x,715,98,37,shade);tx(x+8,738,p,11,'B',teal);tx(x+24,738,name,9,'S',navy)
    c.linkRect('',p,(x,H-752,x+98,H-715),relative=0,thickness=0)
footer(1,'index.html  /  BUILD_PACKAGE.md  /  engineering/Signoff.csv')
# 02
title(2,'Electronics','Which boards belong together?','Each battery has a separate 48 V boost stage. The head coordinates fixed phase slots. The coded tail occupies the far end. The inverter is a separate assembly.')
image('Station',L,146,204)
scale=3.47;x=297;y=146
box(x,y,68*scale,56*scale,navy)
with (root/'manufacturing/pcba/HOLD/Power/Pads.csv').open() as f:
    for q in csv.DictReader(f):
        if 'B' not in q['copper_face']:continue
        xx=x+(68-float(q['u_mm']))*scale;yy=y+float(q['v_mm'])*scale
        color=gold if q['ref'] in ('C502','U501') else aqua
        c.setFillColor(colors.HexColor(color));c.circle(xx,H-yy,min(float(q['dx_mm']),float(q['dy_mm']))*scale*.37,fill=1,stroke=0)
for ref,xx,yy in [('U501',109,45),('C502',182,146)]:
    box(x+xx-3,y+yy-10,30,13,navy)
    tx(x+xx,y+yy,ref,8,'B',gold)
tx(L,358,'S01    /    K01 source cutaway',9,'S',slate)
tx(x,358,'Power R1    /    rear pad centers, reflected',9,'S',slate)
tx(L,381,'Amber marks the LM5170-Q1 at (43, 12) mm in front coordinates and the two reservoir leads.',9.3,'R',ink)
table(400,['DESIGN','COUNT','REVISION','FITS / CARD','ROLE'],[
('Power','3','R1','102','Boost stage and C502'),
('Control','3','R1','245','Trips, phase timing and MCU'),
('Supervisor','1','R0','191','Central interlocks and sensing'),
('ClockHead','1','S18-front','12','Isolated master reference'),
('Carrier','1','I1','1','Inhibited auxiliary supply'),
('Tail','1','L3.2','4','Combined termination')],[8,106,167,250,341],25)
section(605,'Check the fitted population before reading the plots','The ten cards have 1,249 fits including U2501. Keep five links open on each Control, ten on Supervisor and R2504 on Carrier. Add three JP401 barriers and one Brake R5016 to those 26 omissions. Also exclude 30 further I1 links and the U90067 serial option. See both omission registers.',680)
warn(693,70,'Read the review corrections before the purchasing or assembly files.','Use the R1 pair only. Omit all links in Omissions.csv and AdditionalDNP.csv under manufacturing/package. Keep Q01, R2 and earlier Control C layouts separate.')
footer(2,'compact-atlas/index.html  /  manufacturing/pcba/HOLD/Power/Pads.csv')
# 03
title(3,'Mechanical','What travels in the case?','Three source housings, head, tail, covers, restraints, the 450 W class dock and carrier, six protected clamps and three paired leads. Batteries travel separately.')
image('Deployed',L,148,251)
image('Lower',307,148,117);image('Open',433,148,117)
tag(307,265,'LOWER DECK');tag(433,265,'UPPER TRAY')
para(307,288,'The row and tail sit beside the rotated head. The dry carrier and coiled leads occupy the tray above. Each pair has its own layer.',244,10.2,15,347)
para(307,360,'The packed model opens with the lid and clips hidden. Their geometry remains in the closed envelope.',244,10.2,15,400)
tx(L,414,'K01    /    Deployed geometry with three clamp pairs. No battery or electrical connection.',9,'S',slate)
table(434,['K01 CASE','OUTER DIMENSIONS','VOLUME','AGAINST 20 L'],[
('Nominal','314 × 282 × 224 mm','19.835 L','165 mL below'),
('High build','314.8 × 282.9 × 225.35 mm','20.069 L','69 mL above')],[8,114,310,397],27)
section(542,'The packed model still omits electrical functions','Both poses contain 3,459 occurrences. The nominal interference screen covers only represented geometry. It excludes 1,964 unplaced component envelopes. The harness schedule still has 98 unallocated bus interfaces and 123 guarded-access obligations.',616)
section(634,'Keep the expansion outside this case','The 1,500 W class study replaces the compact appliance with a separately transported inverter and a 14-can extension. The longer chain is an analytical example. No length or power setting is admitted.',686)
warn(696,68,'FM01 is a separate fit experiment.','Its revised case and loose storage study do not establish an operating installation. Require space for insulated connections, retaining parts, service motion and cooling before repeating the loaded gauge.')
footer(3,'compact-kit/Assembly.pdf  /  compact-kit/ECN.csv  /  studies/kit-tolerances/')
# 04
title(4,'Purchasing','Reconstruct one estimate','P01 models a prototype budget in US dollars. All 808 compact lines lack quotes. The proposed quantities are for reconciliation only. Authorized quantities are zero.')
table(143,['SCENARIO','LINES','PRODUCT USD','REVIEW BOUNDARY'],[
('Compact kit','808','$32,365.03','Three sources and common equipment'),
('Single source','472','$7,753.09','No head, chain or appliance'),
('R0 instrument','36','$260.15','Bare Supervisor and 191 fits'),
('Service pool','15','$123.56','Mechanical spares only')],[8,119,184,281],27)
tx(L,306,'Where the compact estimate comes from',13,'B',navy)
for i,(name,v) in enumerate([('Unresolved I1 interfaces',14841.8),('Harnesses and clamps',6459.5),('Mechanical items',6184.24),('Other I1 functions',1786.4),('Bare PCBs and placements',2373.09),('Three C01 reactors',720)]):
    y=334+i*21
    tx(L,y,name,9.8,'S')
    box(190,y-8,246,8,shade);box(190,y-8,246*v/14841.8,8,teal)
    tx(W-L,y,'$'+format(v,',.2f'),9.9,'M',navy,'r')
rule(457)
section(482,'What the subtotal leaves out','Known portions of setup, conversion and consumables add $6,508.55. Tools, fixtures, references, spares, freight, tax and qualification require separate estimates. Eighteen support lines have no price. C501 and M3501 have only a combined $69 reserve outside the product.',558)
tx(L,578,'Desk example    /    one reservoir at station S02',13,'B',navy)
for j,(name,s) in enumerate([('01   LOOK UP','Find P.Power.C502 in Allocation.csv. The hand placement belongs to Power R1.'),('02   COUNT','Match Cat.APL90A821LH080 in Order.csv. One per station gives three. Exclude C503.'),('03   TRACE','BT01 row 100 points to A09 on page 16. Review polarity, forming, vent and R580.')]):
    yy=599+j*51;box(L,yy,3,36,teal);tx(L+10,yy+13,name,9,'B',teal)
    para(142,yy+13,s,408,10,14,yy+36)
tx(L,763,'The 14 draft supplier packets split the master list. Never add their quantities a second time.',10,'S',red)
footer(4,'manufacturing/purchasing/   Order.csv  /  Allocation.csv  /  SupportTotals.csv')
# 05
title(5,'Verification','Follow the record through BT01','The illustrated manual has 20 assembly sheets and 45 proposed test cards. Its 138 route entries are a desk rehearsal. Each physical gate requires a separate decision.')
table(140,['ROWS','DECISION','WHAT THE REVIEWER SHOULD FIND'],[
('001-002','G01-02  /  Inert','IE01 replica scope, fixture limits and empty loaded-gauge records. No inert authority.'),
('003-019','G03-05  /  Lot','An exact first-lot decision, dry receipt, segregated loose coupons and separate instrument mask.'),
('020-050','G06-07  /  Source','Fresh populations for interlock and limited emulator reviews. No instrument conversion.'),
('051-060','G08-09  /  Fault','Dedicated containment article, then independent replication decision T24.'),
('061-117','G03-04  /  Kit','New lot. Review A01-20 on all three stations, the head, tail, dock, packout and earlier proofs.'),
('118-127','G10-11  /  Chain','Emulator roster, loss and safe-stop evidence, including phase, order and stale commands.'),
('128-134','G12-14  /  AC','Separate site, each battery and compact appliance decisions. G15 and T40-41 are expansion only.'),
('135-138','G16-17  /  Handoff','Endurance records, change reconciliation and witnessed as-built evidence at #77.')],[8,88,225],41,9.5)
section(522,'Find the acceptance record','Look up a sequence in Route.csv. Match the card to Steps.csv or Tests.csv and the gate to Fixtures.csv. Check limits, measurement uncertainty, independent witness and custody. Each trial needs its own Runs.csv entry and TraceIndex.csv copy outside the archive.',598)
section(613,'Keep the image roles separate','U701 and U2202 have inhibited diagnostics on synthetic data. U1802 has fixed-low logic only. Device identities, readback and calibration records are unfilled. There is no switching image or approved programming step.',686)
warn(695,70,'Stop at the first missing decision.','Do not use a meter, fixture, probe or programmer on hardware. A dark indicator, open latch or stop request cannot prove isolation. Any unknown retained energy requires guarded custody.')
footer(5,'manufacturing/build-test/   Bench.pdf  /  Route.csv  /  Tests.csv  /  forms/')
# 06
title(6,'Decision record','Why the release is on hold','Resolve the following design failures before relying on the assembly sequence. The full register assigns corrective owners and required evidence for 18 concerns.')
for j,(name,s) in enumerate([
('Contain a broken reservoir path','An open R580 can strand charge at CAP_P and remove C502 from the local bus. A no-sink calculation reaches 84.039 V before edge effects. The real waveform and independent dump remain unproved.'),
('Restore protection and prove the limits','R1 lacks C501 input bulk. The single 1 W R501 is below the 2 W requirement. Q01 changes the layout. Neither the alternate shunt nor the assumed current windows establish a pack limit.'),
('Recheck the two-board R2 alternative','With one open unit and a 2 µs cutoff, the assumed crest is 52.340 V initially and 52.746 V at the aged corner against a 52.5 V ceiling. All ten proposed input capacitors conflict with J105B.'),
('Finish the installation','I1 still needs physical hosts, isolation, dock contacts and wiring. K01 lacks the M3501 key cover. The modeled 73.9 to 76.9 W safety demand exceeds the 60 W trial allocation. Verify trip paths and actual cooling.'),
('Qualify the complete chain','Three 240 W goals yield at most 436 W AC before line losses in the trial budget. The 450 W nameplate supplies no setting. Lost feedback, a source or a latch requires shutdown and fresh cold enrollment.')]):
    number(L,155+j*88,f'{j+1:02d}',name,s,U,155+(j+1)*88-7)
rule(596)
tx(L,623,'How to check the full archive',13,'B',navy)
para(L,643,'Compare the independently supplied ZIP digest and extract into a new directory. Read CANDIDATE.txt. From the folder containing index.html, run the following with Python 3.11 or newer.',U,10,14.5,680)
box(L,687,U,33,navy)
tx(L+12,708,'python3 -B manufacturing/package/verify.py --desk',10,'M',aqua)
para(L,742,'The highlights edition omits native designs and the desk audit. Neither edition contains a physical approval. Preserve any mismatch and stop review of the affected copy.',U,10,14.5,775)
footer(6,'reviews/architecture/Concerns.csv  /  studies/power-remedy/  /  manufacturing/package/')
c.save()

# Two original, unaltered FreeCAD renders on one landscape comparison sheet.
W,H=1120,818
L=34
U=W-2*L
c=canvas.Canvas(str(root/'manufacturing/package/Poses.pdf'),pagesize=(W,H),pageCompression=1,invariant=True)
c.setTitle('Modular UPS | K01 transit and deployment')
c.setAuthor('Modular UPS · Release engineering')
box(0,0,W,108,navy);box(0,0,W,5,aqua)
tx(L,34,'MODULAR UPS    /    K01    /    MECHANICAL REVIEW',12,'B',aqua)
tx(W-L,34,'HOLD    /    NO HARDWARE OR POWER AUTHORIZED',12,'B',gold,'r')
tx(L,81,'Three battery sources, one travel case',31,'B',white)
for x,caption in [(L,'01    PACKED   /   UPPER TRAY'),(572,'02    DEPLOYED   /   BATTERIES EXCLUDED')]:
    tx(x,144,caption,13,'B',teal)
image('Open',L,162,514)
image('Deployed',580,162,482)
# Use remaining white space under the shorter tray render for its scale label.
tx(L,631,'314 × 282 × 224 mm at nominal dimensions',13,'S',slate)
tx(L,671,'19.835 L nominal   /   20.069 L at high build',18,'B',navy)
tx(572,671,'Three clamp pairs   /   two PCBs per source',18,'B',navy)
para(L,695,'The removable 450 W class appliance and coiled leads sit above the controller, three source housings and coded tail.',503,13,19,745)
para(572,695,'The 86 mm stations chain to the head and tail. The larger inverter and its additional bank are a separate expansion study.',503,13,19,745)
box(L,751,U,44,warm);box(L,751,4,44,red)
tx(L+16,779,'Fit remains open. The high-side case exceeds 20 L before 1,964 unplaced electrical envelopes are integrated.',13,'B',red)
c.showPage();c.save()
