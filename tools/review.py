"""Combine a short engineering briefing with the mechanical and harness reviews."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as C
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from PIL import Image
import fitz, os, csv, io, math
os.chdir(Path(__file__).resolve().parents[1])
for k,v in [('r','open-sans/OpenSans-Regular'),('b','open-sans/OpenSans-Bold'),('h','open-sans/OpenSans-ExtraBold'),('m','dejavu/DejaVuSansMono')]:
    fm.registerFont(TTFont(k,'/usr/share/fonts/truetype/'+v+'.ttf'))
navy='#102F40';teal='#007D81';slate='#415F73';gray='#B6CAD0';pale='#E9F3F2';amber='#AC4615';white='#FFFFFF'
temp=io.BytesIO()
c=Canvas(temp,pagesize=(1008,684))
def txt(x,y,t,s=13,f='r',color=navy,right=False):
    c.setFillColor(C(color));c.setFont(f,s)
    (c.drawRightString if right else c.drawString)(x,684-y,t)
def para(x,y,w,t,s=13,l=18,color=slate):
    for a in simpleSplit(t,'r',s,w):txt(x,y,a,s,'r',color);y+=l
    return y
def box(x,y,w,h,color):
    c.setFillColor(C(color));c.rect(x,684-y-h,w,h,stroke=0,fill=1)
def ln(x,y,a,b,col=gray,width=.9):
    c.setStrokeColor(C(col));c.setLineWidth(width);c.line(x,684-y,a,684-b)
def start(n,title,section):
    box(0,0,12,684,navy)
    txt(46,36,'48 V     /     MODULAR POWER      +      ENGINEERING REVIEW',10,'b',teal)
    txt(964,36,'D.01      /      '+section+'      /      0'+str(n)+'—03',10,'m',slate,True)
    ln(46,51,964,51);txt(46,94,title,29,'h')
    ln(46,641,964,641)
    txt(46,662,'REV D     •     FIRST DESIGN REVIEW     /     KI CAD 9.0.2     +     FREECAD 1.0'.replace('KI CAD','KICAD'),9,'b',slate)
    txt(964,662,'ENGINEERING HOLD     /     NO FABRICATION OR POWER',9,'b',amber,True)
def label(x,y,t):txt(x,y,t,10,'b',teal)
def table(x,y,widths,head,data,h=30):
    w=sum(widths)
    for i,row in enumerate([head]+data):
        box(x,y,w,h,navy if i==0 else pale if i%2 else white)
        xx=x
        for j,(a,d) in enumerate(zip(row,widths)):
            sz=10 if i==0 else 11.6
            f='b' if j==0 or not i else 'r'
            assert fm.stringWidth(a,f,sz)<d-13,(a,d)
            txt(xx+9,y+h*.63,a,sz,f,white if i==0 else navy)
            xx+=d
        y+=h
    ln(x,y,x+w,y)
start(1,'Modular battery system','DESIGN RECORD')
para(46,123,898,'One reusable converter per standalone battery feeds a supervised 48 V bus. The first design package covers measurement, protection interfaces and unpowered dock fit. The 1,500 W combined output remains a qualification target.',14,20)
# A cropped model illustration accompanies the interface index.
img='mechanical/interior.png'
c.drawImage(img,46,684-467,width=487,height=298,preserveAspectRatio=True,mask='auto')
label(555,185,'01   /   NATIVE ELECTRICAL DESIGN')
txt(555,216,'20 schematic pages per variant',21,'h')
para(555,241,392,'Open Battery_D for the design hierarchy or Instrument_D for the fixture population. Start at M01. Both variants keep the source, boost and PWM links open.')
ln(555,303,960,303)
label(555,331,'02   /   MECHANICAL STUDY')
txt(555,362,'Two linked converter instances',21,'h')
para(555,387,393,'The head and coded cap complete a 576 mm assembly. The FreeCAD model exposes pitch and joint dimensions. Connector envelopes await controlled supplier drawings.')
label(46,487,'FREECAD   /   MODULE SECTION WITH RESERVED EQUIPMENT VOLUMES')
box(46,510,918,102,pale)
for x,v,k,d in [(62,'449','design references','Physical and logical symbols'),(290,'1,931','pin identities checked','Both exported netlists agree'),(525,'314','solids on STEP re-import','Nominal geometry only'),(750,'38','open qualifications','No hardware tests passed')]:
    txt(x,549,v,26,'h',teal if x!=750 else amber);txt(x,574,k,13,'b');txt(x,594,d,11,'r',slate)
c.showPage()
start(2,'The fixture leaves both enables grounded','ELECTRICAL')
para(46,122,910,'The test selector can substitute two proofs. It cannot produce Q_ISO_OK from the missing boost stage. Keep issue 03 open and the front end inhibited until an independent review resolves the missing proof.',14,20)
label(46,184,'01   /   MEASUREMENT PATH     •     NAMES FOLLOW THE KICAD HIERARCHY')
for i,(a,b,d) in enumerate([('FX01','Isolated stimuli','H01 omitted'),('M08','Sense contacts','All ten leads'),('M02P / N','Two floating ADCs','Independent DRDY'),('M07','Sample validation','Two SPI ports'),('M06','Hard inhibit','50–60 ms timers')]):
    x=46+i*188
    if i:ln(x-24,248,x,248,teal,2)
    box(x,200,165,92,pale);txt(x+12,223,a,11,'b',teal);txt(x+12,249,b,13,'b');txt(x+12,273,d,11,'r',slate)
label(46,328,'02   /   PHYSICAL SEPARATION SPECIFIED IN THE INSTRUMENT VARIANT')
table(46,342,[165,210,264,279],['BOUNDARY','DRIVER SIDE','SEPARATION','LOAD SIDE'],[
 ['LV supply','LV_IN','JP401 absent','BOOST_IN isolated from LV_IN'],
 ['Source enable','FRONT_DRV','JP601 absent','R8926 grounds EN_FRONT'],
 ['PWM enable','PWM_DRV','JP602 absent','R8925 grounds EN_PWM'],
 ['Proof substitution','J8905 keyed inputs','PATH and OUT only','R608 biases Q_ISO_OK low']],29)
label(46,525,'03   /   CONDITIONS FOR THE NEXT REVIEW')
para(46,550,424,'Resolve inactive-rail injection, signed shunt limits and ADC timing. Verify that the last possible proof renewal still permits inhibition within 100 ms of a persistent open.')
para(517,550,442,'Choose fail-safe proof buffers and confirm startup pin states. Approve only an energy-limited fixture with verified isolation, aborts and remote shutdown. Keep every battery disconnected.')
c.showPage()
start(3,'Timing and wiring limit the design','ANALYSIS')
para(46,123,910,'The two screens below use the reference assumptions in §§11, 40 and 49. They identify measurements that can change the hardware design before parts are selected.',14,19)
label(46,179,'01   /   PRECHARGE     •     32 V,  22 Ω,  200 mF')
txt(46,213,'A 3 mA drain exceeds the timeout',20,'h')
data=list(csv.DictReader(open('analysis/precharge.csv')))
for i,row in enumerate(data[:4]):
    x=115;y=245+i*33;v=float(row['earliest_after_hold_s'])
    txt(46,y+11,row['leak_mA']+' mA',11,'b')
    box(x,y,310,13,pale);box(x,y,v*9,13,teal if v<32 else amber);txt(483,y+11,f'{v:.2f} s',11,'m',navy,True)
ln(403,235,403,365,amber,1.4);txt(403,380,'32 s limit',10,'b',amber,True)
para(46,414,430,'After 22 s the ideal residual is 216 mV. Bypass requires at most 88.01 mV indicated for 100 ms with the assumed margin. The bars include that hold and zero realized offset. A timer alone cannot prove convergence.')
label(524,179,'02   /   FOURTEEN SOURCES     •     STRONGEST FIRST')
txt(524,213,'Joint losses can force derating',20,'h')
rows=[r for r in csv.DictReader(open('analysis/order_summary.csv')) if r['order']=='H'*12+'LL']
table(524,237,[93,107,111,129],['LOOP','RISE','USEFUL','ONE LOSS¹'],[[r['loop_mohm']+' mΩ',f"{float(r['original_rise_mV']):.1f} mV",f"{float(r['useful_W']):,.0f} W",f"{float(r['lowest_single_loss_W']):,.0f} W"] for r in rows],34)
para(524,370,439,'¹ Lowest useful power after one source leaves. Rise uses the initial upper currents with 0.40 mΩ head resistance. Useful power includes uniform current reduction for the 200 mV ceiling, before real uncertainty margins.',12.6,18)
para(524,465,440,'The 0.50 mΩ case requires reducing the command from 9.0 to 7.3 A per source in this model.',12.6,18)
box(46,522,918,95,pale);label(62,546,'MECHANICAL IMPLICATION    /    MEASURE THE COMPLETE HOT LOOP')
para(62,571,865,'If each pole uses 156 mm of 25 mm² copper, the copper alone contributes 0.215 mΩ at 17.2 nΩ·m. A 0.35 mΩ segment budget leaves 0.135 mΩ for joints, extra length, heat and aging. Pitch is only a sensitivity input. Measure the routed path.',12.7,18)
c.showPage();c.save()
pdf=fitz.open(stream=temp.getvalue(),filetype='pdf')
for path in ['mechanical/DockReview.pdf','electrical/fixtures/Harness_review.pdf']:
    with fitz.open(path) as sec:pdf.insert_pdf(sec)
pdf.set_toc([[1,'Review and release holds',1],[2,'Fixture isolation',2],[2,'Precharge and conductor budgets',3],[1,'Mechanical fit study',4],[2,'Assembly dimensions',5],[2,'Mating sequence',6],[2,'Equipment volumes',7],[1,'Harness and dock',8],[2,'Dock assignments',9],[2,'Pilot circuits',10],[2,'Output variants',11]])
pdf.set_metadata({'title':'Rev D.01 • Modular 48 V battery system • Engineering review'})
pdf.save('documentation/Design_review.pdf',deflate=True,garbage=4)

