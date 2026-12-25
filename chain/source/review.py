"""Generate six review sheets from the rendered FreeCAD meshes and fit reports."""
import csv,os
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as C
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
os.chdir(Path(__file__).resolve().parents[1])
for k,v in [('r','open-sans/OpenSans-Regular'),('b','open-sans/OpenSans-Bold'),('h','open-sans/OpenSans-ExtraBold'),('m','dejavu/DejaVuSansMono')]:
    fm.registerFont(TTFont(k,'/usr/share/fonts/truetype/'+v+'.ttf'))
navy='#122F40';teal='#006B75';slate='#43606C';gray='#B8CBCD';pale='#E8F3F1';amber='#9E4215';white='#FFFFFF';orange='#F68D35'
c=Canvas('review/L3_Design.pdf',pagesize=(1080,755))
c.setAuthor('L3 mechanical review')
c.setTitle('L3 • Expandable 48 V system')
def txt(x,y,t,s=13,f='r',color=navy,right=False):
    c.setFillColor(C(color));c.setFont(f,s)
    (c.drawRightString if right else c.drawString)(x,755-y,t)
def para(x,y,w,t,s=13,l=18.5,color=slate):
    for a in simpleSplit(t,'r',s,w):txt(x,y,a,s,'r',color);y+=l
    return y
def box(x,y,w,h,color):
    c.setFillColor(C(color));c.rect(x,755-y-h,w,h,stroke=0,fill=1)
def ln(x,y,a,b,col=gray,width=.9):
    c.setStrokeColor(C(col));c.setLineWidth(width);c.line(x,755-y,a,755-b)
def page(n,t,section):
    c.bookmarkPage(section);c.addOutlineEntry(section,section)
    box(0,0,11,755,navy)
    txt(42,37,'L3     /     COMPACT POWER        +        MECHANICAL DESIGN',11,'b',teal)
    txt(1038,37,'48 V     /     '+section.upper()+'     /     0'+str(n)+'—06',11,'m',slate,True)
    ln(42,51,1038,51)
    txt(42,96,t,33,'h')
    ln(42,711,1038,711)
    txt(42,734,'L3.01     •     NOMINAL MODEL DIMENSIONS IN mm     /     EXTERNAL BATTERIES EXCLUDED',9,'b',slate)
    txt(1038,734,'PACKAGING STUDY     /     NO FABRICATION OR POWER',9,'b',amber,True)
def label(x,y,t):txt(x,y,t,10.6,'b',teal)
def image(name,x,y,w,h):
    # Keep the lossless PNGs separately and use high-quality print copies in the PDF.
    from subprocess import run
    fp=Path('build')/(name+'.jpg')
    src=Path('review')/(name+'.png')
    if not fp.exists() or fp.stat().st_mtime<src.stat().st_mtime:
        run(['convert',str(src),'-sampling-factor','4:4:4','-quality','94',str(fp)],check=True)
    c.drawImage(str(fp),x,755-y-h,width=w,height=h,preserveAspectRatio=True)
def point(x,y,w,t,d):
    txt(x,y,t,16,'b');return para(x,y+25,w,d,13.1,19)
Path('build').mkdir(exist_ok=True)
def table(x,y,widths,rows,h=30):
    for i,row in enumerate(rows):
        box(x,y,sum(widths),h,navy if i==0 else (pale if i%2 else white))
        left=x
        for j,(w,t) in enumerate(zip(widths,row)):
            f='b' if i==0 or not j else 'r'
            s=11.7
            assert fm.stringWidth(t,f,s)<w-10,(t,w)
            txt(left+8,y+h/2+4,t,s,f,white if i==0 else navy)
            left+=w
        y+=h

page(1,'One controller, two ways to expand','Modularity')
para(42,127,987,'Choose one inverter at the left. Extend the chain at the right by adding identical source modules before the coded end cap. Each enclosure stands on its own feet. The view below separates the joints for inspection.',14,20)
image('Exploded',42,167,996,407)
for x,h,d,w in [(42,'01   /   Inverter','Separate keyed DC and control face. The AC outlet stays on the inverter.',241),
                (300,'02   /   Controller','One supervisor remains in place when either side changes.',210),
                (531,'03   /   Sources','Each converter adds 86 mm and one independent battery input.',257),
                (809,'04   /   End cap','Move the coded cap to the new last source after isolation.',229)]:
    point(x,604,w,h,d)
c.showPage()

page(2,'Three sources and a 450 W inverter in 19.83 L','Travel')
for i,(n,t,d) in enumerate([
    ('Packed','Case closed','314 × 282 × 224 mm includes the lid, padding, covers, strap, all three harnesses and the inverter. External batteries are excluded.'),
    ('Open','Upper tray','The 450 W assembly occupies the rear bay. Three pairs of clamps and coils stack at the front with a thin separator between layers.'),
    ('Lower','Lower compartment','The controller turns sideways. The linked sources keep their coded tail. Plain covers protect both open docks. Teal pads support the tray.')]):
    x=42+336*i
    image(n,x,120,324,272)
    point(x,425,317,t,d)
box(42,545,996,66,pale)
for x,v,t in [(58,'+1.13 L','Change from the fixed C3'),(312,'0.17 L','Margin below 20 L'),(555,'23.2%','Less volume than a Jackery 2000 v2'),(865,'11.90 L','DC group box sum')]:
    txt(x,575,v,20,'h');txt(x,595,t,10.8,'r',slate)
para(42,640,985,'This is a nominal fit. Adding 2 mm of height raises the case to 20.01 L. Check the actual 6.5 mm cable jackets, bend radius, clamp boots, end protection, lid clearance and case deflection with a physical mock-up. The full kit travels only when isolated and discharged.',13.4,19)
c.showPage()

page(3,'Three independent inputs, one continuous row','Deployment')
image('Deployed',42,125,623,560)
label(692,150,'COMPACT CONFIGURATION   /   THREE SOURCES')
txt(692,192,'664 × 284 × 112 mm',24,'h')
para(692,220,340,'With the leads laid out as shown, the system occupies 818 × 912 mm. Actual batteries, ventilation, safe separation and service travel require additional space.')
point(692,344,336,'Harnesses','Each plug routes force and sensing signals. Each lead measures about 495 mm between the plug and clamp exit, including a boot or fuse cover. Actual useful reach is shorter.')
point(692,478,338,'Dry location only','The inverter couples directly through the left face. Qualification must establish airflow, protection and separation from battery gases before use. Rev D requires dry, ventilated AC equipment.')
box(692,604,346,78,pale)
para(703,628,326,'Both 12 V outlets remain locked out. The original accessory converter is wider than the available controller bay in every orientation.',12.2,17)
c.showPage()

page(4,'The same dock accepts either inverter','AC modules')
image('Row',42,125,580,260)
image('Large',42,410,580,227)
label(42,659,'BOTH VIEWS FIT TO WIDTH    /    SEE DIMENSIONS AT RIGHT')
point(650,144,382,'450 W   /   Compact','MEAN WELL NTS-450-148 reference. The 210 × 130 × 55 mm body, DC coupling and protected outlet occupy 300 × 133 × 91 mm. This version travels in the compact case.')
point(650,278,382,'1,500 W   /   Upgrade','The 48 V NTS-1700-148 has a 1,500 W continuous rating at 100–120 V with no nameplate margin. The assembled module occupies 520 × 200 × 109 mm. It requires separate transport. The three-source row grows to 884 mm.')
point(650,451,382,'Common mechanical interface','The two seat targets and the shutter align at the same three datums. The protected DC feed, independent permissions, identity, feedback and limit echo still require connector selection. No AC enters the source chain.')
box(650,603,388,83,pale)
para(663,626,360,'Fit one inverter only. Isolate all sources, lock out and verify discharge before a change. Recheck identity and limits before any future rearm.',12.6,18)
c.showPage()

page(5,'What it takes to reach 1,500 W','Source budget')
image('Expansion',42,117,996,212)
label(42,352,'REV D EXAMPLE   /   14 CONVERTERS   •   12 AT 24 V FOLLOWED BY 2 AT 12 V   •   1,830 mm JOINED   •   HARNESS SETS OMITTED')
table(42,380,[154,102,104,110,120],[
    ('Loaded sources','Useful limit','Small AC','Large AC','Large, N−1'),
    ('2 × 24 V + 1 × 12 V','258 W','200 W','200 W','100 W'),
    ('3 × 24 V','326 W','300 W','300 W','100 W'),
    ('4 × 24 V','461 W','300 W','300 W','300 W'),
    ('6 × 24 V','732 W','300 W','600 W','300 W'),
    ('12 × 24 V','1,500 W','300 W','1,500 W','1,380 W'),
    ('13 × 24 V','1,500 W','300 W','1,500 W','1,500 W'),
    ('12 × 24 V + 2 × 12 V','1,500 W','300 W','1,500 W','1,500 W')],29)
para(42,643,590,'N−1 is the worst single battery omission after settling. The module remains installed. The figures are conditional calculations with both 12 V sockets disabled. No output is authorized.',12.1,17)
point(655,394,374,'Power depends on the sources','The Rev D settings jump from 300 W to 600 W. A new qualified 450 W step would first fit four 24 V sources in this example. The 1,500 W calculation needs at least 2,194.45 W of bounded bus capacity.')
para(655,538,375,'These figures assume 9 A command eligibility, 0.35 mΩ per paired segment and 0.40 mΩ at the head. Raising segment resistance to 0.50 mΩ drops the 14-source example to a 1,260 W AC setting. Order and temperature matter.',13,19)
c.showPage()

page(6,'Fit checks and engineering limits','Validation')
image('Dock',42,119,484,319)
label(42,459,'TWO IDENTICAL SOURCES AND THE CODED CAP   /   JOINTS OPEN')
para(42,487,472,'Each source reserves a 90 × 64 mm connector face, two latch blocks, asymmetric guides and a 30 mm internal through-wiring space. Confirm real housing, crimp, flexible copper and seal dimensions. Insertion force and wear remain open.')
para(42,600,472,'The controller reserves just 0.292 L for bus storage and metering. The case may have to grow after capacitor selection, heat-flow analysis, fault protection and isolation design.',13,19)
label(554,139,'01    /    NATIVE AND STEP RELOADS')
rows=[('Configuration','Solids','Pairs tested','Overlaps')]
for n in ['Packed','Deployed','Upgrade','Expansion']:
    with open('review/'+n+'_audit.csv') as f:records=list(csv.DictReader(f))
    assert len(records)==2 and all(int(r['Source overlaps >1e-5 mm3'])==0 for r in records)
    r=records[0]
    rows.append((n,r['Solids'],r['Source AABB candidates'],'0'))
table(554,158,[144,92,130,118],rows)
para(554,335,476,'Both formats reopened with matching dimensions and solid counts. The nominal FreeCAD checks tested candidate feature pairs for solid intersections above 0.00001 mm³. Five joint types also cleared ten aligned positions each.',12.8,18.6)
label(554,437,'02    /    BEFORE ANY POWER TEST')
para(554,465,478,'Verify the actual 48 V interface, isolation, inrush, limits, cooling, protective earth, independent disconnects and restart lockout. Both candidate inverters can require 50 ±1 V to restart on a nominally 48 V bus.',13,19)
para(554,571,478,'If dry separation cannot be maintained at the installed location, revise the installation or use a separately qualified remote interface. The carry estimate includes no remote lead. Keep all inputs disconnected during this study.',13,19)
c.showPage();c.save()

# One landscape sheet sized for review in chat.
from subprocess import run
c=Canvas('build/overview.pdf',pagesize=(1160,755))
c.setTitle('L3 • The two inverter options')
box(0,0,1160,755,white)
box(0,0,1160,5,teal)
txt(23,43,'L3    /    Expandable power system',27,'h')
txt(1137,41,'FREECAD    •    THREE-SOURCE CONFIGURATION',13,'b',teal,True)
image('Exploded',23,55,1114,454)
for x,y,t in [(202,131,'01    Swappable inverter'),(556,118,'02    Controller'),(808,214,'03    Source modules'),(1047,296,'04    Coded cap')]:
    txt(x-fm.stringWidth(t,'b',16)/2,81,t,16,'b',navy)
    ln(x,90,x,y,teal,1.25)
    c.setFillColor(C(teal));c.circle(x,755-y,3.5,fill=1,stroke=0)
for x,w,h,n,t1,t2 in [
    (23,214,179,'Packed','Packed  /  19.83 L','450 W kit, batteries excluded'),
    (251,408,183,'Row','450 W module  /  664 mm row','Compact configuration'),
    (673,464,181,'Large','1,500 W module  /  884 mm row','Larger inverter, same controller and sources')]:
    image(n,x,517,w,h)
    txt(x,720,t1,16,'b',teal)
    txt(x,741,t2,13,'r',slate)
c.showPage();c.save()
run(['pdftoppm','-r','124','-singlefile','-png','build/overview.pdf','review/L3_overview'],check=True)
