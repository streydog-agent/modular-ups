"""Generate four review sheets from the rendered FreeCAD meshes and fit reports."""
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
c=Canvas('review/C3_Design.pdf',pagesize=(1080,755))
c.setTitle('C3 • Three sources in 18.71 litres')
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
    txt(42,37,'C3     /     COMPACT POWER        +        MECHANICAL DESIGN',11,'b',teal)
    txt(1038,37,'48 V     /     '+section.upper()+'     /     0'+str(n)+'—04',11,'m',slate,True)
    ln(42,51,1038,51)
    txt(42,96,t,33,'h')
    ln(42,711,1038,711)
    txt(42,734,'C3.01     •     NOMINAL MODEL DIMENSIONS IN mm     /     EXTERNAL BATTERIES EXCLUDED',9,'b',slate)
    txt(1038,734,'PACKAGING STUDY     /     NO FABRICATION OR POWER',9,'b',amber,True)
def label(x,y,t):txt(x,y,t,10.6,'b',teal)
def image(name,x,y,w,h):
    c.drawImage('review/'+name+'.png',x,755-y-h,width=w,height=h,preserveAspectRatio=True)
def point(x,y,w,t,d):
    txt(x,y,t,16,'b');return para(x,y+25,w,d,13.1,19)
a={}
for name in ['Packed','Deployed']:
    a[name]=list(csv.DictReader(open('review/'+name+'_audit.csv')))
    assert len(a[name])==2 and all(int(r['Source overlaps >1e-5 mm3'])==0 for r in a[name])
assert [int(a[n][0]['Solids']) for n in a]==[524,450]
page(1,'Three sources and a controller in 18.71 litres','Packed')
para(42,128,985,'A common chassis holds the three converter cartridges. A lift-out tray stores all six clamps, three paired leads, the detachable feed and the protected inverter concept. The figures below describe the complete closed case.',14,20)
image('Packed',42,172,490,418);image('Open',548,172,490,418)
label(42,614,'01    /    TRANSPORT CASE    •    FLAT STRAP AND RECESSED CATCHES')
label(548,614,'02    /    LID REMOVED    •    TOP HARNESS SHOWN')
box(42,630,996,65,pale)
for x,v,t in [(57,'314 × 266 × 224 mm','Width × depth × height'),(373,'1.29 L','Below the 20 L goal'),(573,'25.82 L','Jackery Explorer 2000 v2'),(834,'27.55%','Less storage volume')]:
    txt(x,660,v,20,'h');txt(x,681,t,11,'r',slate)
c.showPage()
page(2,'How the layers fit','Stack')
image('Layers',42,115,443,577)
txt(507,140,'Stack from floor to lid',22,'h')
label(507,166,'HEIGHT ALLOCATION     /     224 mm TOTAL')
for i,(amount,t) in enumerate([('6','Base and padding'),('112','Three cartridges, controller and rear cooling fins'),('6','Tray support, divider floor and liner'),('93','Two adjacent storage bays'),('7','Upper clearance and lid, including strap anchors')]):
    y=183+i*30
    box(507,y,522,30,pale if i%2==0 else white);txt(560,y+20,amount,13,'m',teal,True);txt(579,y+20,t,12.5)
ln(507,333,1029,333)
point(507,366,510,'Front bay   /   300 × 115 × 93 mm','Three layers each hold one red and one black BU-111 clamp, two coiled leads, one fuse cover and one guarded connector. Thin sheets separate the layers. Each clamp occupies a nominal 107 × 53 × 22 mm envelope.')
point(507,491,510,'Rear bay   /   300 × 133 × 93 mm','The 210 × 130 × 55 mm inverter sits alongside the AC protection allowance. The detached power and control cable folds back over the inverter. The two bays share the same height.')
box(507,599,522,83,pale)
para(520,622,495,'The exploded view omits the tub and tray walls for clarity. In the packed FreeCAD file, set Review cell B2 to 45 mm to lift the groups. Restore 0 mm for the checked position.',12.6,18)
c.showPage()
page(3,'Deployed with the batteries disconnected','Deployed')
image('Deployed',42,122,652,569)
label(720,141,'DISPLAY FOOTPRINT  /  CLAMPS EXTENDED')
txt(720,180,'901 × 908 mm',27,'h')
para(720,209,309,'The tallest part is 112 mm. Leave additional space for batteries, airflow, strain relief and working access. Keep the AC equipment dry and separated from battery gases.')
ln(720,310,1038,310)
point(720,341,310,'Three independent inputs','Each plug groups force and sensing connections. The two leads per source are about 495 mm each from clamp exit to plug, including the boot or fuse cover. Actual usable reach will be shorter.')
point(720,490,310,'One external AC unit','The 48 V inverter and AC guard stay outside the chassis. The feed contains 443 mm of flexible cable between two 34 mm boots. No AC conductors enter the converter bays.')
box(720,615,318,74,pale)
para(732,636,294,'Show configuration only. Use the transport case exclusively for isolated, discharged equipment.',12.3,17)
c.showPage()
page(4,'What the model proves and what remains open','Fit limits')
image('DC',42,120,497,332)
label(42,474,'DC ASSEMBLY   /   300 × 250 × 112 mm')
para(42,500,485,'Three 70 mm wide source cartridges plug into a shared backplane. The stop, protected low-voltage outlets and supervisor occupy the right bay and rear gallery. Cooling fins face up and back. Service requires cold isolation.')
para(42,600,489,'This compact architecture replaces the freestanding Rev D chain and coded cap. The original electrical project stays unchanged. A new interlock and protection design is required for the shared chassis.',12.6,18.5)
label(564,137,'01   /   DIGITAL CHECKS')
para(564,165,468,'Both files reopened in FreeCAD and STEP with matching dimensions and solid counts. Exact intersection checks found zero positive-volume overlaps above 0.00001 mm³ in either nominal pose.')
for i,(n,v,w) in enumerate([('Packed','524 solids','839 candidate pairs'),('Deployed','450 solids','127 candidate pairs')]):
    box(564,242+i*29,474,28,pale);txt(574,261+i*29,n,12,'b');txt(689,261+i*29,v,12);txt(823,261+i*29,w,12)
label(564,329,'02   /   FIRST PHYSICAL CHECKS')
para(564,355,470,'The 6.5 mm cable model reaches a 25.7 mm bend radius at an exit. A 7.5 mm jacket bent at 60 mm could grow the case to 20.05 L before rerouting. Measure a finished harness under springback and confirm the 1.2 mm nominal separator clearance.')
para(564,460,470,'The AC protection shell has at most 0.437 L before walls. Check contactors, breaker, shock protection, limiter and outlet depth. An 80 mm wide pod alone would take the case to 19.66 L.')
label(564,548,'03   /   ELECTRICAL RELEASE HOLD')
para(564,575,469,'The NTS-450-148 is a 120 V packaging candidate. The 450 W nameplate sets no system rating. With outlets off, the Rev D example gives a 200 W AC setting for 24/24/12 V and 300 W for three 24 V packs. Verify the new bus, thermal limits, restart and isolation independently.')
c.showPage();c.save()
# The comparison print uses two details of the closed and open case at the left.
from subprocess import run
Path('build').mkdir(exist_ok=True)
c=Canvas('build/comparison.pdf',pagesize=(1110,755))
c.setTitle('C3    /    Storage and deployment')
box(0,0,1110,755,white)
box(0,0,1110,5,teal)
txt(20,43,'Packed',26,'h')
txt(371,43,'18.71 L',25,'b',teal,True)
txt(388,43,'Deployed',26,'h')
txt(1090,40,'THREE MODULES   /   CONTROLLER   /   INVERTER',13,'b',teal,True)
txt(20,69,'314 × 266 × 224 mm',17,'r',slate)
txt(388,69,'901 × 908 mm with leads extended as shown',17,'r',slate)
image('Packed',20,87,351,301)
image('Open',20,398,351,301)
image('Deployed',388,87,702,612)
for y,t,w in [(118,'Case closed',116),(429,'Tray exposed',130)]:
    box(20,y-31,w,31,navy)
    txt(32,y-10,t,15,'b',white)
txt(20,732,'C3   /   FreeCAD packaging study',15,'b',teal)
txt(1090,732,'External batteries excluded   •   Views at different scales',14,'r',slate,True)
c.showPage();c.save()
run(['pdftoppm','-r','126','-singlefile','-png','build/comparison.pdf','review/C3_comparison'],check=True)
