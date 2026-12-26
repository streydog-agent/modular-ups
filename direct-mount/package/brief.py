"""Rebuild the DP2 illustrated review from CSVs and native-project views.

Linux, KiCad 9, Open Sans TTF, Python 3 with reportlab and PyMuPDF.
Page dimensions are points. Run with the output directory as the argument.
"""
import argparse
import csv
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import fitz
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

DP=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('out',type=Path)
parser.add_argument('--cache',type=Path,help='reuse previously generated board plots for layout development')
args=parser.parse_args()
out=args.out.resolve()
out.mkdir(exist_ok=True,parents=True)

def rows(file):
    with (DP/file).open() as f:return list(csv.DictReader(f))

native={r['board']:r for r in rows('kicad/Native.csv')}
for b in native.values():
    assert all(b[k]=='0' for k in ('ERC','DRC','unconnected','parity','refilled_DRC'))
assert native['Power']['offboard']=='0' and native['Power']['footprints']=='166'
heat={float(r['DC_W']):r for r in rows('thermal/Heat.csv') if r['test']=='load' and r['post_V']=='24.0'
      and r['wear']=='clean' and r['ambient_C']=='30.0' and r['recirc_K']=='5.0'}
pt=heat[240]
assert abs(float(pt['floor_C'])-65.57)<.01
assert abs(float(pt['Q502_C'])-101.09)<.01
assert abs(float(pt['CFM'])-5.154)<.001
plate=rows('review/Gauge.csv')
assert len(plate)==16
parts={(r['board'],r['reference']):r for r in rows('kicad/Parts.csv')}
coils='https://www.mouser.com/datasheet/2/597/agp2923-253102.pdf'
cap='https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf'
ti='https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf'
fan='https://products.sanyodenki.com/en/sanace/dc/dc-fan/9GA0412P6G001/'
catalog='https://www.mouser.com/datasheet/2/471/San_Ace_40GA20_E-1282436.pdf'

# Use KiCad views, including local component envelopes, from disposable copies.
tmp=tempfile.TemporaryDirectory()
work=Path(tmp.name)
cache=args.cache.resolve() if args.cache else work
cache.mkdir(exist_ok=True,parents=True)
for board,side in [('Power','top'),('Power','bottom'),('Control','top')]:
    n=board+('-back' if side=='bottom' else '')
    target=cache/(n+'.png')
    if not target.exists():
        dest=work/board
        if not dest.exists():shutil.copytree(DP/'kicad'/board,dest)
        subprocess.run(['kicad-cli','pcb','render','--side',side,'--background','transparent',
                        '--width','1920','--height','1920','-o',target,dest/(board+'.kicad_pcb')],
                        check=True,env=dict(os.environ,HOME=str(work)),stdout=subprocess.DEVNULL)
for name,weight in [('B','Bold'),('M','Semibold'),('R','Regular'),('X','ExtraBold')]:
    pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/open-sans/OpenSans-'+weight+'.ttf'))
N='#10323B';G='#006E66';M='#405965';B='#244D68';I='#A6401F';WHITE='#FFFFFF'
SEA='#7AE4CC';LIGHT='#ECF5F3';RULE='#C5D7D7';PEACH='#FFECE0';DIM='#BAD1D5'
W,H=900,620
pdf=out/'DP2-Review.pdf'
c=Canvas(str(pdf),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('DP2 | Direct-mount LM5170-Q1 source for the modular UPS')
c.setAuthor('Modular UPS engineering review')
c.setSubject('Three 100 kHz source modules with fixed slots. Electrical and mechanical review only.')
def width(t,s,f):return pdfmetrics.stringWidth(t,f,s)
def txt(x,y,t,s=12,f='R',co=N,align='left'):
    t=str(t)
    w=width(t,s,f)
    x=x if align=='left' else x-w if align=='right' else x-w/2
    assert x>=0 and x+w<=W+1 and 0<y<H,(x,y,t)
    c.setFont(f,s)
    c.setFillColor(HexColor(co));c.drawString(x,H-y,t)
    return x+w
def para(x,y,t,w=360,s=12,lead=17,co=M,f='R'):
    line=''
    for word in t.split():
        if width((line+' '+word).strip(),s,f)>w and line:
            txt(x,y,line,s,f,co);y+=lead;line=''
        line=(line+' '+word).strip()
    txt(x,y,line,s,f,co)
    return y
def rect(x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def line(x,y,X,Y,color=RULE,d=0.7,dash=None):
    c.saveState();c.setStrokeColor(HexColor(color));c.setLineWidth(d)
    if dash:c.setDash(dash)
    c.line(x,H-y,X,H-Y);c.restoreState()
def dot(x,y,r,color,edge=None):
    c.setFillColor(HexColor(color))
    if edge:c.setStrokeColor(HexColor(edge));c.setLineWidth(1.2)
    c.circle(x,H-y,r,fill=1,stroke=edge is not None)
def tag(x,y,t,co=G):
    return txt(x,y,t,10.3,'B',co)
def link(x,y,t,url,s=11.8,f='M'):
    edge=txt(x,y,t,s,f,G)
    c.linkURL(url,(x,H-y-4,edge,H-y+s+1),relative=0,thickness=0)
    line(x,y+2.4,edge,y+2.4,G,.5)
def img(key,x,y,w,h,board=False):
    im=ImageReader(str((cache if board else DP/'mechanical/views')/(key+'.png')))
    # Fit the alpha extent inside the plot rectangle, keeping the original raster intact.
    iw,ih=im.getSize()
    left=top=0;bw=iw;bh=ih
    if board:
        left,top,R,D=im._image.getchannel('A').getbbox()
        bw=R-left;bh=D-top
    scale=min(w/bw,h/bh)
    xx=x+(w-bw*scale)/2;yy=y+(h-bh*scale)/2
    c.drawImage(im,xx-left*scale,H-yy-(ih-top)*scale,iw*scale,ih*scale,mask='auto')
    return xx,yy,bw*scale,bh*scale
def chapter(id,title):
    c.bookmarkPage('p'+str(id))
    c.addOutlineEntry(title,'p'+str(id),level=0,closed=False)
def start(id,section,title):
    chapter(id,title)
    tag(40,32,'DP2    /    MODULAR UPS');txt(860,32,section,10.3,'B',M,'right')
    line(40,44,860,44)
    txt(40,86,title,28,'B')
def end(id,source):
    line(40,576,860,576)
    txt(40,599,'HOLD    /    OFFLINE REVIEW',9.3,'B',I)
    txt(212,599,source,9.3,'M',M)
    txt(860,599,f'{id:02}    /    11',9.3,'B',N,'right')
    c.showPage()
def block(x,y,title,body,w=360,s=12,lead=17,co=N):
    txt(x,y,title,14,'B',co)
    return para(x,y+22,body,w,s,lead)
def badge(x,y,t,bg=N):
    dot(x,y,8.6,bg,WHITE)
    txt(x,y+3.45,t,9.3,'B',WHITE,'center')

# 1. Direct attachment.
chapter(1,'Direct-mount power stage')
rect(0,0,W,H,N)
img('Mount',347,51,553,511)
txt(34,42,'DP2     /     MODULAR UPS',11.2,'B',SEA)
txt(34,116,'Direct-mount',36,'B',WHITE)
txt(34,161,'inductors',36,'B',WHITE)
txt(34,203,'LM5170-Q1   /   two phases',17,'M',WHITE)
line(34,230,309,230,'#547780')
txt(34,273,'2 × 10 µH',26,'B',SEA)
txt(34,298,'Coilcraft AGP2923-103KL',13.1,'M',WHITE)
para(34,336,'Both windings connect directly to the Power board. The expanded board keeps the existing Control interface and 86 mm module pitch.',277,12.8,18.4,DIM)
txt(34,452,'68 × 85 mm',23,'B',WHITE)
txt(34,475,'Overall Power board envelope',11.7,'M',DIM)
txt(34,517,'KiCad 9     /     FreeCAD 1.0',11,'M',DIM)
txt(365,542,'Underside of Power with the two coil supports hidden.',11.2,'M',N)
rect(0,579,W,41,'#08232B')
txt(34,605,'HOLD',11.5,'X','#FFC5A1')
txt(96,605,'Nominal fit verified in CAD. At 450 W AC, 24 V posts and 35 °C intake, the modeled floor reaches 64.59 °C.',11.8,'M',WHITE)
c.showPage()

# 2. KiCad projections. The rear is mirrored and the Power datum is v = -29.
start(2,'01    /    KICAD 9','Two extensions make room for the windings')
para(40,114,'Each 17 × 29 mm extension carries an overvoltage channel. The center opening clears the relay and loom. Laminate area grows 25.9% from 3,808 to 4,794 mm². The bridge row moves 5 mm toward the front.',816,12.2,17)
for i,(n,x,w,label,detail) in enumerate([('Power',40,263,'POWER   /   FRONT','68 × 85 mm'),
                                  ('Power-back',327,263,'POWER   /   REAR','Mirrored'),
                                  ('Control',628,232,'CONTROL   /   FRONT','70 × 106 mm')]):
    tag(x,164,label);txt(x+w,164,detail,10.1,'M',M,'right')
    b='Control' if n=='Control' else 'Power'
    xx,yy,ww,hh=img(n,x,176,w,277,True)
    def mark(ref,label,shift=0):
        r=parts[b,ref]
        fx=float(r['u_mm'])/(70 if b=='Control' else 68)
        fy=(float(r['v_mm'])+(0 if b=='Control' else 29))/(106 if b=='Control' else 85)
        px=xx+ww*((1-fx) if n.endswith('back') else fx)+shift
        badge(px,yy+hh*fy,label)
    if i==0:
        for k in ('U7801','U7811'):mark(k,'1')
        for k in ('R591','R592'):mark(k,'2')
        for k in ('Q503','Q603'):mark(k,'3',4.35*ww/68)
    if i==1:
        for k,j in [('U501','4'),('L501','5'),('L502','6'),('C502','7')]:mark(k,j)
    if i==2:
        for k,j in [('U1801','8'),('R501','9'),('J562','10')]:mark(k,j)
    for j,t in enumerate([['1   Overvoltage channels A and B','2   R591 and R592 phase shunts','3   Two half bridges'],
                          ['4   U501 dual-channel controller','5 / 6   L501 and L502 on the rear','7   C502 straight-lead capacitor'],
                          ['8   Isolated clock receiver','9   R501 aggregate shunt','10   J562 common feed to Power']][i]):
        txt(x,475+j*16,t,10.9,'M')
line(40,523,860,523)
txt(40,548,'Power',11.7,'B',G)
txt(88,548,'166 footprints, 947 tracks, 284 vias',11.2,'M')
txt(328,548,'Control',11.7,'B',G)
txt(382,548,'Unchanged from DP1',11.2,'M')
txt(628,548,'Six copper layers per board',11.2,'M')
end(2,'kicad/   Native.csv, Parts.csv, drawings/Power-Mounting.pdf     ·     Views at different scales')

# 3. Conductors and supports.
start(3,'02    /    MECHANICAL INTEGRATION','The board carries current and the arches carry weight')
img('Exploded',40,111,395,371)
tag(40,505,'L501 AND L502    /    EXPLODED INSPECTION')
para(40,528,'The straight-lead C502 shares the rear face. Each coil has two blades and four separate support pins.',393,11.6,16)
block(465,131,'Four plated connections replace four links','Power J589 feeds R591 and R592. Each shunt now runs to pin 1 on its own winding. Pin 2 returns directly to its switch node. J551, J590, J591 and J592 are gone.',393,11.9,17)
for i,t in enumerate(['R591    /    L501    /    SW1    /    Q503 and Q502','R592    /    L502    /    SW2    /    Q603 and Q602']):
    y=224+i*34
    rect(465,y,395,30,LIGHT);txt(476,y+20,t,11.9,'B',G)
block(465,326,'A separate load path for each 37 g winding','An aluminum arch supports a 15 × 24 mm dielectric bed. Two bonded feet transfer load and heat to the floor. Match arch height to the measured body and seat. The 30 g trial applies 10.89 N to each winding.',393,11.9,17)
block(465,452,'Retention remains unproven','The 0.80 mm bed needs controlled compression. Qualify bond strength, vibration, inversion, ferrite loading and solder strain. Do not rely on the leads to carry the assembly.',393,11.9,17)
end(3,'mechanical/   Source.FCStd, Supports.csv, Hardware.csv     ·     kicad/   PhasePaths.csv')

# 4. Finished openings and fixture proposal.
start(4,'03    /    REGISTRATION','The blade corners set the insertion tolerance')
img('Nest',40,109,382,269)
tag(40,398,'BENCH NEST    /    BOARD LIFTED FOR INSPECTION')
para(40,421,'The 1.70 mm GO plate and the board use the same two pilots in separate trials. Nine sampled heights clear in each descent. Only 0.003 mm remains in the plate under the guided tolerance model.',386,11.8,16.6)
link(40,526,'Coilcraft 932-2',coils,11.2,'B')
txt(145,526,'defines the component-side pattern.',11,'M',M)
txt(40,547,'Rounded slot ends require process approval.',10.6,'M',M)
tag(456,128,'FINISHED OPENINGS    /    FRONT PROJECTION')
# Translate KiCad coordinates into the artwork. The gauge shares this XY datum.
rect(456,143,404,147,LIGHT)
for x,t in [(546,'C502'),(667,'L501'),(782,'L502')]:txt(x,166,t,11.1,'B',G,'center')
for r in rows('kicad/Mounts.csv'):
    if r['part'] not in ('C502','L501','L502'):continue
    x=459+float(r['u_mm'])*5.52;y=230+(float(r['v_mm'])-41.75)*5.52
    w,h=[float(r[k])*5.52 for k in ('aperture_u_mm','aperture_v_mm')]
    if r['bore'].startswith('PTH'):
        c.setFillColor(HexColor('#CC7844'))
        c.roundRect(x-w/2-3.2,H-y-h/2-3.2,w+6.4,h+6.4,(w+6.4)/2,fill=1,stroke=0)
    c.setFillColor(HexColor(N));c.roundRect(x-w/2,H-y-h/2,w,h,w/2,fill=1,stroke=0)
for i,items in enumerate([['Opening, mm','Board','GO plate'],['4 plated slots','1.54 × 4.83','1.33 × 4.62'],
                        ['8 unplated supports','Ø2.24','Ø2.03'],['2 reservoir leads','Ø1.40','Ø1.19']]):
    for j,(x,t) in enumerate(zip([456,715,853],items)):
        txt(x,316+25*i,t,11.2,'B' if i==0 else 'M',G if i==0 else N,'left' if not j else 'right')
    line(456,324+25*i,860,324+25*i)
block(456,435,'Control translation and rotation together','With ±0.05 mm per axis and ±0.25° yaw, the low board opening retains 0.053 mm after pattern and transfer errors. At ±0.15 mm and 1° the large-blade trial interferes by 0.127 mm even though the posts clear.',401,11.8,16.8)
end(4,'review/   Gauge.FCStd, Insertion.csv, Guide.csv     ·     mechanical/   Nest.FCStd, Transfer.csv')

# 5. Clearance and restraint.
start(5,'04    /    CLEARANCES','Nominal fit leaves little room for motion')
img('Station',40,105,374,333)
tag(40,460,'SEATED STATION    /    FRAME AND ROOF HIDDEN')
para(40,482,'C502 stands beside L501 and L502 with its leads up and vent down. The modeled vent path clears the floor by 19 mm. KEMET approval is needed. All 62 alternate poses hit other parts.',380,11.6,16.5)
link(40,552,'KEMET APL90 mounting guidance',cap,10.7,'B')
tag(452,125,'DISPLACEMENT TRIALS    /    MILLIMETERS')
trials=[('Interface','Initial','Deduct','Left'),
        ('Winding to winding','2.030','0.900','1.130'),
        ('L502 to shelf','0.515','0.450','0.065'),
        ('M06 return to wall or shoe','0.500','0.450','0.050'),
        ('J589 jacket to Control','0.500','0.450','0.050'),
        ('T1 metal to C527.2','0.548','0.550','-0.002')]
for j,entry in enumerate(trials):
    y=154+27*j
    if j==5:rect(452,y-19,408,27,PEACH)
    for k,(x,t) in enumerate(zip((457,712,786,855),entry)):
        txt(x,y,t,11.2,'B' if j in (0,5) else 'M',I if j==5 else M if j==0 else N,'left' if k==0 else 'right')
    line(452,y+8,860,y+8)
para(452,318,'The final row includes 0.10 mm of solder growth. Limiting motion to 0.20 mm instead of 0.45 leaves 0.248 mm. A physical stop and edge insulation still need validation.',403,11.6,16.5)
block(452,395,'Two more stacks require control','Only 0.160 mm separates the winding body from rear copper. Combining 0.10 mm of solder buildup and 0.10 mm less seating height causes 0.040 mm interference.',404,11.6,16.3)
para(452,493,'C502 leads at 9 or 11 mm pitch miss the nominal holes. The selected 9.92 to 10.08 mm pitch trial leaves 0.050 mm with a 1.35 mm bore and 0.060 mm registration error.',406,11.6,16.3)
end(5,'review/   Installed.csv, Metal.csv, Joints.csv, Capacitor.csv     ·     mechanical/   Clearances.csv')

# 6. Installed cooling paths.
start(6,'05    /    COOLING HARDWARE','Four ceramic pickups conduct heat to the roof')
img('Cooling',40,107,402,347)
tag(40,477,'POWER    /    COOLING STACK SEPARATED')
para(40,501,'The stepped copper cap collects heat from the four switch tops and aluminum nitride tiles. A second copper shoe wraps around the board to reach the underside of both low-side drains.',401,11.4,16.2)
block(475,132,'Front face','Two tiles cover SW1 and SW2. Two more cover the shared high-side drain. Each 0.50 mm tile sits above a 0.175 mm dielectric bond, with another 0.10 mm bond to the copper pickup.',383,11.8,17)
block(475,254,'Rear face','Each low-side field has twelve 0.35 mm vias requiring copper fill and caps. A 0.450 mm dielectric separates the rear mask from the shoe. The Q502 pickup also overlaps 0.171 mm² of HB2 and 0.086 mm² of PGND under the mask.',383,11.8,17)
block(475,377,'Insulation remains a release condition','Keep metal edges away from exposed joints. Verify flatness, pressure, bond thickness, dielectric withstand and electrical coupling after thermal cycling. Solder mask alone cannot provide the required insulation.',383,11.8,17)
line(475,487,860,487)
para(475,510,'The 1.60 mm stack already includes six 70 µm copper layers and both 10 µm masks. Counting those layers twice would understate the modeled temperature.',385,11.3,16.2,G,'M')
end(6,'mechanical/   ThermalStack.csv     ·     thermal/   Interfaces.csv, Switch.csv     ·     review/   Dielectric.csv')

# 7. Pressure curves and the modeled fan working point.
start(7,'06    /    FORCED AIR','The fan clears the flow target by just 0.154 CFM')
para(40,116,'The model pairs the 12 V fan curve with the sealed duct and 35 fins. Their intersection gives 5.154 cubic feet per minute of useful flow at 188 Pa. The minimum screening value is 5 CFM. Actual airflow remains unmeasured.',817,12.1,17)
series=rows('thermal/Pressure.csv')
x0,y0=77,426
def fx(x):return x0+float(x)*51.5
def fy(y):return y0-float(y)*.57
for y in range(0,401,100):
    line(x0,fy(y),fx(8),fy(y));txt(x0-11,fy(y)+4,y,10.3,'M',M,'right')
for x in range(9):
    txt(fx(x),y0+18,x,10.3,'M',M,'center')
txt(40,172,'Pressure, Pa',10.7,'B',M)
txt(282,466,'Useful airflow, CFM',11,'M',M,'center')
for field,co in [('fan12_Pa',G),('duct_Pa',I)]:
    points=[(fx(r['CFM']),fy(r[field])) for r in series if float(r['CFM'])<=8]
    for a,b in zip(points,points[1:]):line(*a,*b,co,2.3)
line(fx(5.154),fy(187.7),fx(5.154),y0,N,1,[3,3])
dot(fx(5.154),fy(187.7),5.4,N,WHITE)
txt(94,232,'12 V fan',11,'B',G)
txt(392,233,'Duct',11,'B',I)
txt(396,317,'5.154 CFM',11.4,'B')
txt(396,332,'188 Pa',10.6,'M',M)
tag(536,171,'USEFUL FLOW UNDER STRESS')
for j,(t,v) in enumerate([('Installed trial',5.154),('Fin and frame variation',4.814),('Low supply at 10.2 V',4.422),
                            ('Half the inlet area',4.707),('Combined restrictions',2.805)]):
    y=202+29*j
    txt(536,y,t,11.4,'M')
    rect(692,y-9,v*21.8,9,G if j==0 else I)
    txt(860,y,'%.3f'%v,11,'B',G if j==0 else I,'right')
line(801,183,801,329,N,1,[2,2])
block(536,370,'Fan speed cannot prove through-flow','The 34 channels have 1.585 mm nominal gaps. Fin movement, dust, supply sag or a leaking seal can push flow below the target. Require independent flow sensing and a retained shutdown path.',322,11.5,16.5)
para(40,503,'The 1.05 mm frame gap falls to 0.10 mm with a tall fan and housing motion. Match the inlet seal to the measured gap and check compression around its perimeter.',446,11.5,16.3)
link(536,516,'Sanyo Denki 9GA0412P6G001',fan,11.3,'B')
link(536,542,'San Ace pressure curves, p. 27',catalog,11.1)
end(7,'thermal/   Pressure.csv, Flow.csv, AirLimits.csv     ·     review/   Pressure.csv     ·     mechanical/   Inlet.csv')

# 8. Use the local floor, including both winding supports, for the strict body screen.
start(8,'07    /    TEMPERATURE LIMITS','The floor below the windings exceeds 60 °C')
para(40,115,'Steady model at a 24 V post with clean contacts, 30 °C room air and 5 K recirculation. The high-loss trial assigns all switching loss to the low-side devices. The floor mid-plane estimates the local exterior hot spot.',816,12.1,17)
cols=[44,240,338,437,536,637,747,853]
heads=['Trial per source','DC watts','Q502','L501','Body','Roof','Floor','Rise']
for j,(x,t) in enumerate(zip(cols,heads)):
    txt(x,172,t,11.1,'B',M,'left' if j==0 else 'right')
line(40,183,860,183)
for i,(p,t) in enumerate([(95.637167,'100 W AC + reserve'),(150.0,'Comparison'),(226.4705,'450 W AC shared'),(240.0,'Station target'),(251.633889,'450 W AC + reserve')]):
    row=heat[p];y=207+30*i
    if p==240:rect(40,y-21,820,30,LIGHT)
    txt(44,y,t,11.4,'B' if p==240 else 'M')
    txt(240,y,f'{p:.2f}',11.4,'M',N,'right')
    values=[float(row[k]) for k in ('Q502_C','L501_C','body_C','roof_C','floor_C')]
    values+=[values[-1]-35]
    for j,(x,v,limit) in enumerate(zip(cols[2:],values,[122,97,60,60,60,30])):
        txt(x,y,f'{v:.2f}'+(' K' if j==5 else ' °C'),11.2,'B' if v>limit or p==240 else 'M',I if v>limit else N,'right')
    line(40,y+9,860,y+9)
txt(40,357,'AC cases divide demand across three stations. Rise refers to the local floor above the actual 35 °C inlet.',10.7,'M',M)
block(40,400,'The 240 W DC trial fails both case tests','A 58.16 W station heat load produces 64.11 °C at the body and 65.57 °C at the floor. The floor rises 30.57 K against a 30 K limit. Even with zero recirculation it reaches 60.57 °C.',386,11.7,16.8)
block(464,400,'450 W AC still misses at this inlet','At 226.47 W DC per source, the floor reaches 64.59 °C. The model allows only 0.41 K inlet warming at 30 °C room temperature, before manufacturing or sensor margin.',394,11.7,16.8)
rect(40,498,820,60,PEACH)
para(54,521,'Adverse interfaces raise Q502 to 125.18 °C and L501 to 120.54 °C at 240 W. Moving all switching loss to the upper switches gives 122.64 °C in a separate trial, above the 122 °C sensor-adjusted threshold.',788,11.6,17,I,'M')
end(8,'thermal/   Heat.csv, FloorRequired.csv, FloorIntercept.csv, Windings.csv     ·     review/   HeatCheck.csv')

# 9. Strict floor check for both battery voltages.
start(9,'08    /    COOLING MARGIN','The installed fan falls short at both post voltages')
img('Duct',40,106,364,333)
tag(40,461,'ROOF    /    EXPLODED INSPECTION')
para(40,484,'The green seal separates the inlet from the discharge. Orange volumes reserve space for flow sensors. Measure fresh flow and exhaust pickup with all three stations installed and the guards in place.',360,11.7,16.7)
tag(427,128,'CLEAN CONTACTS    /    35 °C INTAKE')
limits={(float(r['post_V']),float(r['DC_W'])):r for r in rows('thermal/FloorRequired.csv') if r['wear']=='clean'}
for x,t in zip([430,548,642,752,856],['Post','DC watts','Floor','CFM needed','Duct loss']):
    txt(x,157,t,10.8,'B',M,'left' if x==430 else 'right')
line(427,168,860,168)
for j,(v,p) in enumerate([(24,226.4705),(28,226.4705),(24,240),(28,240)]):
    r=limits[v,p]
    vals=[str(v)+' V', f'{p:.2f}', '%.2f °C'%float(r['hotter_case_plus5_C']), '%.2f'%float(r['Q_for_35_CFM']), '%.0f Pa'%float(r['system_Pa'])]
    y=189+28*j
    if j==2:rect(427,y-19,433,27,LIGHT)
    for k,(x,t) in enumerate(zip([430,548,642,752,856],vals)):
        txt(x,y,t,11.3,'B' if k==2 or j==2 else 'M',I if k==2 else N,'left' if k==0 else 'right')
    line(427,y+8,860,y+8)
para(427,303,'Floor temperatures use 5.154 CFM. The final two columns extrapolate the flow and duct pressure needed to hold 60 °C with motor heat fixed.',430,11.4,16.4)
block(427,387,'At 12.35 CFM the fan supplies only 72 Pa','The 24 V, 240 W trial would require 923 Pa. Air power alone would reach 5.38 W, nearly twice the fan’s 2.76 W electrical input. Improving heat rejection or reducing load is necessary.',430,11.7,16.8)
block(427,487,'Contact wear erases the remaining margin','Even with a 30 °C intake, sharing the 450 W AC load raises the local floor to 64.40 °C at 24 V or 61.80 °C at 28 V with worn contacts. These estimates carry no operating approval.',430,11.7,16.8)
end(9,'thermal/   FloorRequired.csv, Passages.csv, AirLimits.csv     ·     mechanical/   Inlet.csv')

# 10. K01 integration.
start(10,'09    /    THREE-SOURCE KIT','The expanded card keeps the 86 mm station pitch')
img('Packed',40,109,396,348)
img('Deployed',462,109,398,348)
tag(40,481,'PACKED    /    TOP TRAY, LID AND CLIPS HIDDEN')
tag(462,481,'DEPLOYED    /    DRY CARRIER AND THREE STATIONS')
para(40,504,'The 314 × 282 × 224 mm case is 19.835 L nominal. Independent upper tolerances reach 20.069 L. Batteries, spares and unplaced electronics remain outside this fit claim.',397,11.7,17)
para(462,504,'The three source positions retain two PCBs each. The head, tail, 450 W AC carrier and six leads remain in their existing positions. These views hide selected parts.',393,11.7,17)
end(10,'mechanical/   Packed.FCStd, Deployed.FCStd, PackedAudit.csv, DeployedAudit.csv')

# 11. Six-phase launch schedule and scope of checks.
start(11,'10    /    VERIFICATION','Six fixed phase positions stay with the three modules')
para(40,115,'The head broadcasts one isolated 100 kHz reference. Both U501 channels share a request and start 180° apart. The 90° SYNCOUT return goes to the local monitor. It cannot prove that either bridge actually switches.',813,12.1,17)
for x,t,co in [(43,'CH1 / SYNCIN',G),(179,'CH2',B),(260,'SYNCOUT monitor',I)]:
    dot(x+3,163,4.1,co);txt(x+14,167,t,10.4,'B',co)
txt(860,167,'One period   /   1,000 ticks of 10 ns',10.4,'M',M,'right')
def pos(t):return 178+t*.65
for j in range(7):
    x=pos(j*1000/6)
    line(x,184,x,304,RULE,.8,[2,3])
    txt(x,320,str(60*j)+'°',10.1,'M',M,'center')
for i,(a,b,d) in enumerate([(0,500,250),(333,833,583),(667,167,917)]):
    y=205+44*i
    txt(40,y+3,'Source '+str(i+1),12,'B')
    line(pos(0),y,pos(1000),y,'#9AAFB4',1.1)
    for t,v in [(a,G),(b,B),(d,I)]:
        x=pos(t)
        dot(x,y,5.5,v,WHITE)
        txt(x,y-10,str(t),10.5,'B',v,'center')
line(40,335,860,335)
block(40,363,'Native checks','Zero reported ERC, DRC, unconnected or parity issues. The zone refill and extra rule checks also passed. The 13 inter-board signal connections retain their original lands. The phase replay covered 136 launch profiles and 18 simulated incidents.',388,11.5,16.1)
block(467,363,'Protection and shutdown','A cold vacancy leaves its two slots empty. A lost winding, clock failure or live loss requires a latched stop. Verify the common return, R580 continuity, independent phase currents, overvoltage response and fault interruption.',390,11.5,16.1)
link(40,480,'TI LM5170-Q1 data sheet',ti,10.8,'B')
txt(468,480,'Keep JP602, R535, R546, R8405 and R8408 open.',10.8,'B',I)
rect(40,499,820,59,PEACH)
txt(54,523,'No build, programming, battery connection or energized operation is approved.',12.8,'B',I)
txt(54,544,'See direct-mount/README.md in the combined archive for project paths and offline verification.',11.3,'M',N)
end(11,'review/   Faults.csv, Harness.csv, timing.sh     ·     kicad/   Native.csv')
c.save()
with fitz.open(pdf) as doc:
    assert len(doc)==11 and len(doc.get_toc())==11
    expected={coils,cap,fan,catalog,ti}
    actual={link['uri'] for p in doc for link in p.get_links()}
    assert actual==expected
    doc[0].get_pixmap(matrix=fitz.Matrix(2,2)).save(out/'DP2-Source.png')
    print(pdf,len(doc),'pages',len(expected),'unique source URLs')
