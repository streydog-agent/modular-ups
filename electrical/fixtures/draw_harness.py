"""Review guide for the logical harness. Integrates with the two generated CSV schedules."""
from pathlib import Path
import csv
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
BASE=Path(__file__).resolve().parent
with open(BASE/'connector_schedule.csv') as f:
    rows={(r['Assembly'],r['Logical_pin']):r for r in csv.DictReader(f)}
with open(BASE/'dock_mating.csv') as f:
    mates=list(csv.DictReader(f))
for nm,path in [('R','open-sans/OpenSans-Regular'),('B','open-sans/OpenSans-Bold'),('M','dejavu/DejaVuSansMono')]:
    fm.registerFont(TTFont(nm,'/usr/share/fonts/truetype/'+path+'.ttf'))
W,H=1000,680
c=Canvas(str(BASE/'Harness_review.pdf'),pagesize=(W,H))
c.setTitle('Rev D    /    Harness and end circuits    /    Design review')
navy='#122E43';slate='#4D6473';mint='#008274';tint='#E6F5F2';ocean='#185A98';gray='#EFF3F6';line='#B9CAD2';white='#FFFFFF';red='#A8351F';amber='#924A05';cream='#FFF4E0'
def txt(x,y,t,size=11,clr=navy,font='R',pos='left',maxw=None):
    if maxw: size=min(size,size*maxw/max(0.001,fm.stringWidth(t,font,size)))
    c.setFont(font,size); c.setFillColor(HexColor(clr))
    {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[pos](x,H-y,t)
def box(x,y,w,h,fill,edge=None,rad=0):
    c.setFillColor(HexColor(fill)); c.setStrokeColor(HexColor(edge or fill)); c.setLineWidth(.8)
    c.roundRect(x,H-y-h,w,h,rad,stroke=bool(edge),fill=1)
def wire(x,y,b,z,clr=navy,lw=1.3):
    c.setStrokeColor(HexColor(clr)); c.setLineWidth(lw); c.line(x,H-y,b,H-z)
def head(num,cat,title,sub):
    box(0,0,W,6,mint)
    txt(38,35,'48 V    /    REV D     +     '+cat,11,mint,'B')
    txt(960,35,'HARNESS REVIEW     /     '+str(num).zfill(2),10,slate,'B','right')
    txt(38,72,title,27,navy,'B')
    txt(38,96,sub,12,slate)
def foot(num,t):
    wire(38,635,962,635,line,.8)
    txt(38,656,t,10,slate)
    txt(962,656,'ENGINEERING HOLD     /     DO NOT BUILD',10,red,'B','right')
    c.showPage()
def hold(y,line1,line2):
    box(38,y,924,51,cream,None,4)
    txt(52,y+19,line1,11.5,amber,'B')
    txt(52,y+38,line2,10.5,navy)
def component(x,y,w,name,clr=navy,bg=white):
    box(x,y-9,w,18,bg,clr,2)
    txt(x+w/2,y+3.5,name,10,clr,'B','center',w-8)
def table(y,cols,header,data,h=26):
    for j,row in enumerate([header]+data):
        top=y+j*h
        box(38,top,924,h,navy if not j else gray if j%2 else white)
        for k,t in enumerate(row):
            st=cols[k]
            txt(st+10,top+h*.65,t,10.5 if not j else 11,white if not j else mint if k==0 else navy,'B' if not j or not k else 'R','left',cols[k+1]-st-20)

head(1,'H01   /   M08   /   M02','Six conductors per terminal','Force and sense jaws contact the same post. They stay electrically separate off the post. Each insulated bead has its own pair.')
for pol in (0,1):
    top=117+pol*224
    color=navy if pol else red
    side='PN'[pol]
    base=100+20*pol
    jp='J'+str(102+pol)
    box(38,top,924,211,gray if pol else '#FCF1EF',None,6)
    txt(54,top+22,('BLACK    /    BU-111-0' if pol else 'RED    /    BU-111-2'),11,color,'B')
    for x,t in [(221,'POD AT JAW'),(412,'MODULE END'),(558,'M08 ISOLATION'),(739,'DESTINATION')]:
        txt(x,top+22,t,10,slate,'B')
    for j,(name,cols) in enumerate([('Force jaw',color),('Sense jaw',ocean),('Bead',mint)]):
        y=top+49+j*54
        box(54,y-9,102,45,white,cols,3)
        txt(105,y+17,name,11,cols,'B','center')
        if j<2: wire(147,y,147,y+27,cols,2.4)
    for r,fn in enumerate(['Force','J','K','V','TH','TL']):
        y=top+49+r*27
        col=[color,ocean,mint][r//2]
        n=0 if r==0 else ['K','J','V','TH','TL'].index(fn)+1
        pin=jp+'.'+str(n) if n else 'J101.'+str(1+pol)
        wire(147 if r<4 else 156,y,720,y,col,2.2 if not r else 1.25)
        if not n:
            if not pol:component(177,y,123,'F101  /  rating TBD',color)
            else:component(177,y,123,'W101   /   return',color)
            txt(334,y-4,'12 AWG*',8.5,slate,'M','center')
        elif r<4:
            for k in range(2):
                rid=base+1+2*(n-1)+k
                component(169+95*k,y,88,'R'+str(rid)+'  '+('10k' if fn=='V' else '4.99k'),col)
        else:
            component(195,y,125,'R'+str(141+2*pol+r-4)+'   4.99k',col)
        component(380,y,133,pin+'   '+(fn if n else side),col)
        component(543,y,137,('K810'+str(2+pol)+' / K_SEN' if n else 'I monitor + K_PORT'),col)
        dest=['PGND' if pol else 'BAT_RAW','AIN0' if pol else 'AIN1','AIN1' if pol else 'AIN0','M03 post voltage','Divider high','Island return'][r]
        if r in (1,2,4,5): dest='M02'+side+'  /  '+dest
        txt(736,y+4,dest,11,col,'B')
hold(569,'* 12 AWG flexible copper is provisional. Limit each force lead to 1 m. K_START branches after current sensing, before K_PORT.',
     'Twist K with J and TH with TL. Pair V_P with V_N at the split. Bond each bead behind the sensing teeth and leave the hinge travel clear.')
foot(1,'§§04–09, 37 and 45    /    Positive jaw uses K minus J. Negative jaw uses J minus K. Check V01–V04 and V13.')

head(2,'H02   /   H03   /   H04','Physical order and dock aliases','Operator view. Each repeated housing presents an A plug on its left and a B receptacle on its right. Only the head and coded cap terminate CAN.')
for i,(x,w,title,left,right) in enumerate([(38,174,'Head','', 'J106'),(260,210,'Module 01','J105A','J105B'),(518,210,'Module 02','J105A','J105B'),(776,186,'Operating cap','J107','')]):
    box(x,121,w,69,navy if i in (0,3) else gray,None,5)
    color=white if i in (0,3) else navy
    txt(x+w/2,144,title,13,color,'B','center')
    txt(x+12,174,left,11,color,'M')
    txt(x+w-12,174,right,11,color,'M','right')
    if i<3:
        wire(x+w,170,x+w+48,170,mint,3)
        txt(x+w+24,155,'B  A',9,mint,'B','center')
txt(38,216,'J1051 denotes J105A. J1052 denotes J105B. All assignments below are logical circuit names.',11,slate)
table(231,[38,151,341,571,754,962],['Aliases','Circuit','Through module','Head','Operating cap'],[
['P1 / P2','SRC_SUM / BUS_RET','Paired 25 mm² and tee','F_HEAD / R_SUM','Insulated blind wells'],
['P3 / P4','AUX12 / AUX_R','Isolated tap and starter OR','Isolated run feed','Insulated blind wells'],
['S1 / S2','CANH / CANL','Continuous twisted pair','120 Ω','120 Ω'],
['S3 / S4','RUN_A_P / RUN_A_N','Isolated receiver tap','2 kHz seed','No bridge'],
['S5 / S6','RUN_B_P / RUN_B_N','Isolated receiver tap','3 kHz seed','No bridge'],
['S7 / S8','HEALTH_F / HEALTH_R','2 proofs + B contacts / return','2 mA source','2.20 kΩ ±1%'],
['S9 / S10','DOCK_F / DOCK_R','A latch contacts / return','1 mA source','3.32 kΩ ±1%'],
['S11 / S12','Reserved','No contacts','No contacts','No contacts']],30)
txt(38,524,'Plug C10-781650-1000     /     Receptacle C10-781651-1000     /     No PE contact. 16 AWG signal contact seed. Verify pilot wetting.',10.8,navy,'B')
txt(38,545,'The 2.4 mm catalog float is unsigned. Confirm travel, mounting side, contact depths, crimp process, cable load and insertion forces.',10.7,slate)
hold(569,'Drawing hold   /   All 48 seam assignments await molded cavity translation and real-pair continuity evidence.',
     'Obtain pin-face, socket-face and both wire-entry views. Never mirror aliases automatically. No dock, cap or converter exchange while energized.')
foot(2,'§§05, 34, 46–48 and 54    /    Amphenol Floating Mate catalog [31], pp. 6–8. See dock_mating.csv for the four-view sign-off fields.')

head(3,'H02   /   H03   /   H04','Power and pilot paths','The power path continues through every module with its battery absent. Current normally flows toward the head. Both poles open at the battery port.')
for x,w,name in [(38,220,'HEAD'),(274,472,'REPEATED MODULE'),(762,200,'NEXT A FACE OR CAP')]:
    box(x,114,w,28,navy)
    txt(x+w/2,133,name,10,white,'B','center')
for y,lab,left,right,col in [(177,'P1','BUS48','P1',red),(284,'P2','BUS_RET','P2',navy)]:
    txt(45,y+4,left,11,col,'B')
    wire(103,y,907,y,col,2.3)
    txt(923,y+4,right,11,col,'B')
    component(220,y,74,'J106 '+lab,col)
    component(314,y,74,'A / '+lab,col)
    component(650,y,74,'B / '+lab,col)
    component(756,y,146,'To next A or blind well',col)
component(109,177,98,'R_SUM + F_HEAD',red)
wire(437,177,437,221,red,2)
component(399,201,76,'F1101',red)
wire(437,221,575,221,red,2)
component(449,221,81,'J104.1',red)
wire(437,284,437,251,navy,2)
wire(437,251,575,251,navy,2)
component(449,251,81,'J104.2',navy)
box(565,207,153,57,gray,navy,4)
txt(641,226,'F501  /  K_OUT',11,red,'B','center')
txt(641,253,'PGND return',11,navy,'B','center')
txt(50,222,'The bank feeds faults through F_HEAD.',11,slate)
txt(50,242,'Each source needs independent interruption.',11,slate)
txt(38,329,'Series contact challenges',17,navy,'B')
txt(38,350,'Only one module is shown. Repeat its forward contact group at every position, including an empty module. Leave both return conductors uninterrupted.',10.8,slate)
for i,(fwd,ret,current,contacts,code,expect,col) in enumerate([('S7','S8','HEALTH  /  2 mA','K1101 + K1102 + two latch B poles','2.20 kΩ','4.40 V',ocean),('S9','S10','DOCK  /  1 mA','Two latch A poles','3.32 kΩ','3.32 V',mint)]):
    y=381+i*91
    box(38,y-10,165,59,gray,col,4)
    txt(120,y+11,current,11,col,'B','center')
    txt(120,y+33,expect+' nominal',11,slate,'R','center')
    wire(203,y,898,y,col,1.6)
    wire(898,y,898,y+39,col,1.6)
    wire(898,y+39,203,y+39,col,1.6)
    component(231,y,158,'Head latch pair '+('B' if not i else 'A'),col)
    component(429,y,289,contacts,col)
    component(771,y,66,fwd+' FWD',col)
    component(771,y+39,66,ret+' RET',col)
    component(854,y+20,88,code,col)
    txt(550,y+32,'Unbroken return',10,slate,'R','center')
hold(569,'A valid code proves neither module count nor power-path continuity.',
    'Challenge contacts separately. Prove each face seated before permission. A lost running loop must remove both RUN channels without waiting for CAN.')
foot(3,'§§34–36, 48, 51 and 55    /    Check each electrical pole separately. The mechanical lock stays captive until cold isolation is proved.')

head(4,'S03   /   S04','Output harness variants','Use only one dry AC assembly at a time. Disconnect and discharge before changing variants. No protective earth or mains passes through J404.')
table(118,[38,169,408,672,962],['Connection','Boundary','Assigned function','Primary check'],[
    ['J301','Accessory input','ACC48_P / ACC48_N','Protected branch from S01'],
    ['J302 / J303','12 V socket A / B','Center positive, shell ACC_RET','Independent limits and feedback'],
    ['J401','Inverter DC feed','INV48_P / INV48_N','Precharge and independent cutoff'],
    ['J402','Remote dry pair','NC short inhibits','Broken lead may command RUN'],
    ['J403','Isolated RS-232','Vendor mapping on hold','Never supply power over telemetry']],25)
txt(38,301,'J404  /  isolated control pairs',16,navy,'B')
txt(38,324,'Odd pin carries the positive signal. The following even pin is its own isolated return. Fail off on missing, stale or inconsistent feedback.',11,slate)
for col in range(2):
    x=38+col*471
    for i in range(6):
        k=i+6*col
        p=2*k+1
        n=rows[('J404',str(p))]['Signal'][:-2]
        e=rows[('J404',str(p+1))]['Signal']
        assert n+'_R'==e
        y=340+i*28
        box(x,y,453,28,gray if i%2==0 else white)
        txt(x+10,y+19,f'{p:02d} / {p+1:02d}',10.5,mint,'B')
        txt(x+91,y+19,n,11,navy,'M')
        txt(x+245,y+19,['First independent permit','Second independent permit','First mirror feedback','Second mirror feedback','AC waveform pulse','Limiter ready','Voltage variant','Contactor assembly ID','Encoded limit request','Measured setting echo','Downstream dead proof','Manual reset request'][k],11,slate)
txt(38,534,'120 V   /   NTS-2200-148 TB candidate                         240 V   /   NTS-2200-248 TB candidate',12,navy,'B')
txt(38,552,'Both options assume 60 Hz. Confirm DC source compatibility, exact suffix and external protective assembly before enabling either variant.',10.6,slate)
hold(569,'No appliance release   /   A remote control or serial response cannot verify absence of AC.',
     'Keep external contactors open until the limiter, voltage, status and isolation proofs agree. An AC trip requires manual reset and a separate fresh arm.')
foot(4,'§§24–27, 42    /    All terminations and conductor sizes remain on hold. See connector_schedule.csv for each logical contact.')
assert len(rows)==115 and len(mates)==48
c.save()
