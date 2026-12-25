"""Dimension the precomputed TechDraw paths for the D.01 nominal configuration."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image
import json,csv,os
os.chdir(Path(__file__).parent)
views=json.load(open('build/views.json'))
assert all(float(row['Overall span mm'])==576 for row in csv.DictReader(open('exchange_results.csv')))
assert len(list(csv.DictReader(open('approach_results.csv'))))==30
fonts='/usr/share/fonts/truetype/'
for tag,file in [('r','open-sans/OpenSans-Regular'),('b','open-sans/OpenSans-Bold'),('m','dejavu/DejaVuSansMono'),('h','open-sans/OpenSans-ExtraBold')]:pdfmetrics.registerFont(TTFont(tag,fonts+file+'.ttf'))
W,H=1008,684
c=Canvas('DockReview.pdf',pagesize=(W,H));c.setTitle('48 V   /   D.01   |   Mechanical fit study')
ink='#102F40';teal='#006F79';muted='#425F70';light='#C1D1D5';pale='#EAF3F3';amber='#A64815';orange='#E3742A'
def txt(x,y,a,size=12,f='r',col=ink,align='left'):
    c.setFillColor(HexColor(col));c.setFont(f,size)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,H-y,str(a))
def line(x,y,x1,y1,col=light,l=.8):
    c.setStrokeColor(HexColor(col));c.setLineWidth(l);c.line(x,H-y,x1,H-y1)
def box(x,y,w,h,col=pale):
    c.setFillColor(HexColor(col));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def para(x,y,w,text,size=11.5,leading=16,col=muted):
    row=''
    for b in text.split():
        phrase=(row+' '+b).strip()
        if pdfmetrics.stringWidth(phrase,'r',size)>w:txt(x,y,row,size,'r',col);row=b;y+=leading
        else:row=phrase
    if row:txt(x,y,row,size,'r',col)
    return y
def start(i,title,kicker):
    box(0,0,12,H,ink)
    txt(46,37,'48 V     /     MODULAR POWER     +     MECHANICAL DESIGN',10,'b',teal)
    txt(965,37,f'D.01      /      {kicker.upper()}      /      {i:02d}—04',10,'m',muted,'right')
    line(46,52,965,52)
    txt(46,94,title,29,'h')
    line(46,638,965,638)
    txt(46,661,'REV D     •     COLD FIT STUDY     /     PROVISIONAL DIMENSIONS IN mm',9,'b',muted)
    txt(965,661,'CONCEPT ONLY     /     NO FABRICATION OR ENERGIZATION',9,'b',amber,'right')
def render(n,x,y,w,h):
    im=Image.open(n+'.png');im=im.crop(im.getbbox());im.save('build/'+n+'-crop.png')
    scale=min(w/im.width,h/im.height)
    ww=im.width*scale;hh=im.height*scale
    c.drawImage('build/'+n+'-crop.png',x+(w-ww)/2,H-y-(h+hh)/2,ww,hh,mask='auto')
def view(n,x,y,scale):
    c.setLineWidth(.72);c.setStrokeColor(HexColor(ink));c.setLineJoin(1)
    for pts in views[n]:
        if not pts:continue
        p=c.beginPath()
        for i,(xx,yy) in enumerate(pts):
            (p.moveTo if i==0 else p.lineTo)(x+xx*scale,H-y+yy*scale)
        c.drawPath(p)
def dim(x,y,u,v,val,off=17,vertical=False):
    if vertical:
        xx=x+off;line(x,y,xx,y,teal,.55);line(x,v,xx,v,teal,.55);line(xx,y,xx,v,teal,.65)
        for yy in (y,v):line(xx-3,yy+3,xx+3,yy-3,teal,1.2)
        c.saveState();c.translate(xx-5,H-(y+v)/2);c.rotate(90);txt(0,H,val,10,'m',teal,'center');c.restoreState()
    else:
        yy=y+off;line(x,y,x,yy,teal,.55);line(u,y,u,yy,teal,.55);line(x,yy,u,yy,teal,.65)
        for xx in (x,u):line(xx-3,yy+3,xx+3,yy-3,teal,1.2)
        txt((x+u)/2,yy-5 if off<0 else yy+13,val,10,'m',teal,'center')
def marker(x,y,t):
    txt(x,y,t,10,'b',teal)
def sect(x,y,w,t,p):
    line(x,y-18,x+w,y-18);txt(x,y,t,13,'b');para(x,y+22,w,p,11.2)
start(1,'Two converters on a shared dock','Assembly')
para(46,121,894,'One supervisor, two instances of a single converter design and a passive coded cap. Only the battery port has a planned exchange function. Changing the dock requires full isolation and discharge.',12.2,18)
box(46,160,618,394,'#EFF3F4')
render('chain',55,172,600,370)
for i,(name,num,desc) in enumerate([('CHAIN LENGTH','576 mm','Two modules with head and cap'),('INSTALLED PITCH','156 mm','144 mm housing + 12 mm seam'),('MODEL CHECK','314 solids','Matched FreeCAD and STEP volumes')]):
    y=187+i*112
    marker(696,y,name);txt(695,y+39,num,30,'h');txt(697,y+60,desc,11,'r',muted)
    if i!=2:line(696,y+80,964,y+80)
box(696,499,269,55,pale);txt(710,521,'No solid overlaps at nominal fit.',11.3,'b',teal);txt(710,540,'Connector interiors remain undefined.',10.7,'r',muted)
marker(46,584,'OPERATOR VIEW    /    HEAD AT LEFT')
para(46,604,910,'Each converter has its own feet, handle, guarded battery entry and rear cooling fins. Orange hardware marks the latch lock, port guard or output cover. Illustrative text and softened edges are rendering overlays.',11.4)
c.showPage()
start(2,'Installed envelope and expansion','General arrangement')
marker(47,132,'01     /     FRONT ELEVATION')
marker(658,132,'02     /     RIGHT FACE OF CONVERTER')
x=62;y=464;k=.93
view('front',x,y,k)
dim(x,y,x+576*k,y,'576 overall',50)
for anchor,w in ((0,216),(228,144),(384,144),(540,36)):
    dim(x+anchor*k,y-k*16,x+(anchor+w)*k,y-k*16,str(w),31)
dim(x+228*k,y-306.7*k,x+384*k,y-306.7*k,'156 pitch',-18)
for anchor,w,n in ((0,216,'HEAD'),(228,144,'01'),(384,144,'02')):
    txt(x+k*(anchor+w/2),y-117*k,n,9,'b',teal,'center')
x=686;y=464
view('B',x,y,k)
dim(x,y-306.7*k,x+260*k,y-306.7*k,'260 shell',-18)
dim(x-31*k,y,x-31*k,y-306.7*k,'306.7 max',-14,True)
dim(x+284*k,y-k*16,x+284*k,y-k*256,'240',13,True)
dim(x-31*k,y,x+284*k,y,'315 module depth',28)
line(46,544,965,544)
for i,(t,v) in enumerate([('HEAD + N × PITCH + CAP','222 + N × 156 + 42 mm'),('16 POSITIONS','2,760 mm installed'),('OVERALL DEPTH','317 mm with stop and fins')]):
    xx=46+i*310;marker(xx,565,t);txt(xx,589,v,15,'b')
txt(46,616,'The 16-position span excludes the internal CAN route, connector bends, service access and installation clearance. Verify trunk length separately.',10.8,'r',muted)
c.showPage()
start(3,'Guide engagement and the dry seam','Mating study')
marker(48,133,'A     /     UPSTREAM PLUG')
marker(356,133,'B     /     DOWNSTREAM RECEPTACLE')
marker(676,133,'B     /     GASKET AND LATCH STUDY')
for x,name in ((83,'A'),(391,'B')):
    y=420;k=.79;view(name,x,y,k)
    dim(x+k*79,y-k*175,x+k*181,y-k*175,'102',-32)
    dim(x+k*181,y-k*97,x+k*181,y-k*175,'78',24,True)
    dim(x,y-16*k,x+130*k,y-16*k,'130',24)
    dim(x-31*k,y,x-31*k,y-136*k,'136',-14,True)
    txt(x+130*k,y-133*k,'ENVELOPE',8,'b',muted,'center')
render('dock',660,143,304,287)
line(46,456,965,456)
for i,(t,p) in enumerate([
('01    Tapered guides','At 22 mm between shoulders the asymmetric pins begin entering the receiving sleeves. The nominal 12 mm stop spacing gives 10 mm engagement. Actual contact sequence awaits supplier views.'),
('02    Replaceable face seal','At 13 mm spacing the 4 mm free seal meets the flat A land. At the stops, two 4.5 mm shoulders leave 3 mm for the seal. Nominal crush is 25%. Verify tolerance, wear, force and drainage.'),
('03    Lock before motion','The two opposing latch bodies reserve space only. Specify separate seating proof and monitored contacts on each latch. The captive lock must prevent opening until cold service is proved.')]):
    x=46+i*310;txt(x,483,t,13,'b');para(x,505,283,p,11.2,16.3)
box(46,594,919,29,pale)
txt(57,613,'The 102 × 78 envelope is provisional. Obtain both mating faces, rear views, pin depth, crimp geometry and signed float limits before cutting a panel.',10.6,'b',teal)
c.showPage()
start(4,'Internal routing and review limits','Section study')
marker(46,131,'H02     /     HOUSING AND HARDWARE HIDDEN')
render('interior',63,150,337,348)
for j,(t,p) in enumerate([
('Through pair and isolated auxiliary','The four colored paths reserve 10 mm jacket diameters across a 90 mm internal span. The white path represents the signal bundle. Final wire diameters, bends, boot lengths and strain relief require crimp samples.'),
('Branch and electronics volume','The shielded tee blocks reserve local protection space above a 116 × 222 × 1.6 mm board envelope. Keep neighbor current off the converter PCB. The rear M05 volume remains reserved in the measurement build.'),
('What the checks establish','The aligned approach had zero positive-volume clashes at ten sampled offsets per seam, including the closed position. Both separate transit covers also cleared their mating faces. The check excludes latch articulation, cable spring force and tolerance extremes.')]):
    sect(448,161+126*j,516,t,p)
box(46,522,919,94,pale)
txt(62,546,'Release holds     /     V27–V38',13,'b',teal)
para(62,568,875,'Confirm cavity mapping on real parts. Qualify both guards, seals and lock dependencies. Measure insertion force, terminal heating, hot aged loop resistance and sensor lag. Repeat continuity and ingress checks after handling trials. The present model supplies no environmental or continuous-power rating.',11.5,16)
c.showPage()
c.save()
