"""A3 workshop plates and line traveller. Rebuild directly from the inspected schedules."""
import csv
from collections import defaultdict
from hashlib import sha256
import io
from math import cos, sin, pi, ceil, sqrt
from pathlib import Path
import sys
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE=Path(__file__).resolve().parent
OUT=HERE/'Workshop.pdf'
FONTS=Path('/usr/share/fonts/truetype')
for name,path in [('R','noto/NotoSans-Regular.ttf'),('B','noto/NotoSans-Bold.ttf'),
                  ('M','dejavu/DejaVuSansMono.ttf'),('MB','dejavu/DejaVuSansMono-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(FONTS/path)))
I='#102F42'
N='#0C283B'
B='#146E84'
L='#D8E7EA'
G='#536B78'
P='#F1F6F7'
T='#E4F4F0'
W='#FFFFFF'
O='#AF471E'
D='#F6A058'
F='#FFEEE0'
K='#407A60'
C='#FCF2CF'
TOT=17
n=0
BUF=io.BytesIO()
c=Canvas(BUF,pagesize=landscape(A3),invariant=1,pageCompression=1)
c.setTitle('Station loom   /   129 fitted wire pieces   /   Engineering hold')
c.setAuthor('Modular UPS    ·    physical/Harness')
c.setSubject('Installed conductors, forming fixtures, machining and inspection')

def data(name):
    with (HERE/(name+'.csv')).open(newline='',encoding='utf8') as f:
        return list(csv.DictReader(f))

cuts=data('Cuts')
stock={r['ID']:r for r in data('Blanks')}
ends={r['Piece']:r for r in cuts}
wires={r['SKU']:r for r in data('Wire')}
forms=data('Forms')
irons=data('Irons')
seats={r['Pin']:r for r in data('Seats')}
parts=data('Exchange/Parts')
pins={r['Pin']:r for r in data('Pinmap')}
deposits=data('Deposits')
pid={r['Piece']:r['ID'] for r in cuts}
colorcode={'Red':'RD','Black':'BK','White':'WH','Yellow':'YL','Orange':'OR','Blue':'BL','Brown':'BN'}

def col(x):
    return HexColor(x)

def text(x,y,value,size=10.5,font='R',ink=I,align='l',span=None,rot=0):
    value=str(value).replace('−','-')
    missing=[v for v in value if ord(v) not in pdfmetrics.getFont(font).face.charWidths]
    assert not missing, (value,missing)
    width=pdfmetrics.stringWidth(value,font,size)/mm
    if span and width>span:
        size*=span/width
        width=span
    assert size>=6.5,(n,value,size)
    left=x-{'c':.5,'r':1.,'l':0.}[align]*width
    if not rot:
        assert 5<=left and left+width<=415 and 5<=y<=293,(n,value,x,y,width)
    c.saveState()
    c.translate(x*mm,(297-y)*mm)
    c.rotate(rot)
    c.setFont(font,size)
    c.setFillColor(col(ink))
    c.drawString((left-x)*mm,0,value)
    c.restoreState()

def path(points,ink=I,wt=.25,fill=None,close=False,dash=False):
    c.saveState()
    c.setLineWidth(wt*mm)
    c.setStrokeColor(col(ink or W))
    c.setLineJoin(1)
    c.setLineCap(1)
    if dash: c.setDash(3,2)
    q=c.beginPath()
    for j,(x,y) in enumerate(points):
        (q.lineTo if j else q.moveTo)(x*mm,(297-y)*mm)
    if close: q.close()
    if fill: c.setFillColor(col(fill))
    c.drawPath(q,stroke=bool(ink),fill=bool(fill))
    c.restoreState()

def rule(x,y,x2,y2,ink=L,wt=.25,dash=False):
    path([(x,y),(x2,y2)],ink,wt,dash=dash)

def rect(x,y,w,h,fill=None,ink=L,wt=.25):
    path([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],ink,wt,fill,True)

def circle(x,y,r,fill=None,ink=I,wt=.25):
    c.setStrokeColor(col(ink or W))
    c.setFillColor(col(fill or W))
    c.setLineWidth(wt*mm)
    c.circle(x*mm,(297-y)*mm,r*mm,stroke=bool(ink),fill=bool(fill))

def cross(x,y,r=2,ink=B):
    rule(x-r,y,x+r,y,ink,.18)
    rule(x,y-r,x,y+r,ink,.18)

def series(x,y,values,dy=5.4,size=10.7,span=None,ink=I,font='R'):
    for j,v in enumerate(values):
        text(x,y+dy*j,v,size,font,ink,span=span)

def start(title,hint,label):
    global n
    n+=1
    c.bookmarkPage('HL'+str(n))
    c.addOutlineEntry(f'{n:02}   {title}','HL'+str(n))
    text(12,12,'M O D U L A R   U P S     /     S T A T I O N    W I R I N G',9.5,'B',B)
    text(408,12,f'HL   {n:02} / {TOT:02}        {label.upper()}',10,'MB',I,'r')
    text(12,24,title,23,'B',I,span=217)
    text(408,23,hint,11,'R',G,'r',span=170)
    rule(12,29,408,29,B,.45)

def finish(name):
    rule(12,279,408,279,I,.38)
    text(12,286,'HOLD   /   OFFLINE ENGINEERING',10.2,'B',O)
    text(82,286,'No procurement, fabrication, programming or live work',9,'R',I)
    text(209,286,name,9.1,'M',G,span=146)
    text(408,286,f'A3   ·   mm   ·   HL{n:02}',9.4,'MB',I,'r')
    c.showPage()

def sub(x,y,string,w):
    text(x,y,string,12,'B',B,span=w)
    rule(x,y+2.6,x+w,y+2.6,L,.32)

def scale(x,y):
    for j in range(10):
        rect(x+10*j,y,10,1.8,I if j%2==0 else W,I,.16)
    text(x,y+6,'0',8,'M')
    text(x+50,y+6,'50',8,'M',I,'c')
    text(x+100,y+6,'100 mm at 100%',8,'M',I,'r')

def dim(x,y,x2,y2,label,offset,space=1.2):
    v=abs(x-x2)<1.e-6
    assert v or abs(y-y2)<1.e-6
    sign=1 if offset>0 else -1
    a,b=(offset,0) if v else (0,offset)
    for px,py in ((x,y),(x2,y2)):
        rule(px,py,px+a+sign*1.6*v,py+b+sign*1.6*(not v),G,.15)
        rule(px+a-1,py+b+1,px+a+1,py+b-1,G,.25)
    rule(x+a,y+b,x2+a,y2+b,G,.18)
    text(.5*(x+x2)+a-space*v,.5*(y+y2)+b-(not v)*space,label,9,'MB',I,'c',rot=90 if v else 0)

def table(x,y,widths,headers,rows,dy=5.4,size=9.2,high=(),font='M',hdr=8.8):
    w=sum(widths)
    assert x+w<409.001,(n,w)
    rect(x,y,w,dy+.75,I,None)
    pos=x
    for span,h in zip(widths,headers,strict=True):
        text(pos+1.5,y+dy*.70+.6,h,hdr,'B',W,span=span-2.5)
        pos+=span
    for i,row in enumerate(rows):
        top=y+.75+dy*(i+1)
        if i in high or i%2==0:
            rect(x,top,w,dy,F if i in high else P,None)
        pos=x
        for j,(span,value) in enumerate(zip(widths,row,strict=True)):
            text(pos+1.5,top+.5*dy+size*.123,value,size,'MB' if j==0 else font,
                 O if i in high and j==0 else B if j==0 else I,span=span-2.6)
            pos+=span
    bottom=y+dy*(len(rows)+1)+.75
    assert bottom<278,(n,bottom)
    rule(x,bottom,x+w,bottom,B,.2)
    return bottom

def wash(x,y,width,title,lines):
    rect(x,y,width,10.5+5.2*len(lines),T,None)
    text(x+4,y+6,title,11,'B',K,span=width-8)
    series(x+4,y+12,lines,5.2,10,width-8)

def axes(x,y,dx=11,dy=-11):
    rule(x,y,x+dx,y,I,.35)
    rule(x,y,x,y+dy,I,.35)
    text(x+dx+2,y+1,'+X',8.5,'MB')
    text(x-2,y+dy-1,'+Y',8.5,'MB','' or I,'r')

def pts(r):
    p=[float(r[g+'0']) for g in 'XYZ']
    q=[float(r[g+'1']) for g in 'XYZ']
    if not r['R_mm']:
        return [p,q]
    t=[float(r['T'+g+'0']) for g in 'XYZ']
    ctr=[float(r['C'+g]) for g in 'XYZ']
    turn=float(r['Turn_deg'])*pi/180.
    k=ceil(turn*15.)
    out=[p]
    for j in range(1,k):
        phi=turn*j/k
        out.append([o+(a-o)*cos(phi)+float(r['R_mm'])*d*sin(phi) for o,a,d in zip(ctr,p,t)])
    return out+[q]

def family(piece):
    if piece.startswith('B') and piece[1:].isdigit(): return 0
    if int(ends[piece]['AWG'])<=14: return 1
    if piece.startswith(('RH_', 'TH', 'COOL', 'LOCAL_NC','AIR_','MOTOR','PARK','FAULT_N')): return 2
    if piece.startswith(('S','TEST','CLK_','ARF','TX_')) and not piece.startswith(('START','SEAT')): return 3
    return 4

PALETTE=['#65CABE','#F99D53','#ECCE5A','#9AA8FF','#D9E8F2']
DAY=['#008776','#BA4D20','#89620E','#5951A0','#516879']

def traces(project,s=1.,include=lambda r:True,dark=False):
    paths=[]
    last=None
    for r in forms:
        if not include(r): continue
        item=ends[r['Piece']]
        d=float(item['OD_mm'])
        if r['Surface'].startswith('Metal') or r['Surface']=='Takeoff':
            if item['Stock'] in wires: d=25.4*float(wires[item['Stock']]['Cu_in'])
            else: d*=.40
        p=[project(*a) for a in pts(r)]
        key=(r['Piece'],d)
        if last==key:
            paths[-1][1].extend((a[0],a[1]) for a in p[1:])
        else:
            paths.append((sum(a[2] for a in p)/len(p),[(a[0],a[1]) for a in p],d*s,family(r['Piece'])))
        last=key
    for z,points,d,j in sorted(paths):
        path(points,N if dark else W,d+.32)
        path(points,(PALETTE if dark else DAY)[j],d)

def opening():
    start('Station loom and shop sequence','One set in each interchangeable station   ·   S01, S02 and S03','Assembly')
    rect(12,35,244,237,N,None)
    text(19,45,'A   /   INSTALLED CONDUCTOR PATHS',10,'MB','#B5D7DD')
    text(248,45,'AXONOMETRIC',8.4,'M','#B5D7DD','r')
    def show(x,y,z):
        return (25+1.03*(.80*x+.60*y),188+1.03*(.34*x-.45*y-.826*z),.493*x-.658*y+.564*z)
    for j in (range(0,121,20),range(0,201,20)):
        for i in j:
            a,b=((i,0,0),(i,204,0)) if j.stop==121 else ((0,i,0),(126,i,0))
            rule(*show(*a)[:2],*show(*b)[:2],'#214257',.23)
    for a,b in zip(((0,0,0),(126,0,0),(126,204,0),(0,204,0)),
                   ((126,0,0),(126,204,0),(0,204,0),(0,0,0))):
        rule(*show(*a)[:2],*show(*b)[:2],'#59869C',.34)
    traces(show,s=1.02,dark=True)
    for x,y,z,txt in ((0,0,0,'A'),(126,0,0,'B'),(120,204,0,'REAR')):
        p,q,_=show(x,y,z)
        text(p,q+7,txt,9.5,'MB',W,'c')
    for j,(x,desc) in enumerate(((20,'31 board links'),(66,'DC force'),(101,'Heat and air'),(149,'Seam and clock'),(208,'Local I/O'))):
        rule(x,258,x+6,258,PALETTE[j],1.65)
        text(x+9,259,desc,9,'R',W)
    text(20,267,'Colours group circuits. Use HL10–13 for actual wire colours and strips.',9.1,'R','#C7E1E5')
    sub(266,41,'Sequence for an isolated assembly',142)
    entries=[
        ('01','Verify supplier marks, cuts and end labels','HL08–13, 17  /  Check stock and inspect all incoming tails.'),
        ('02','Prepare the detached modules','HL05–09  /  Tool S9400 before dressing any stop wires.'),
        ('03','Form the lower links and raise loose ends','HL02, 04, 14  /  Attach Power toes, park 39 rough ends.'),
        ('04','Lower Control before closing the comb','HL04, 15  /  Form all 31 links. Withdraw the tool after step 31.'),
        ('05','Add field leads in the listed order','HL03, 15  /  Keep free ends off the next tool approach.'),
        ('06','Inspect, seal and support the connections','HL05–09, 16  /  Verify J104 first. Seal both test windows.'),
        ('07','Hand off one complete cassette','Station routing  /  Guided vertical insertion along −Z.')]
    for j,(code,a,b) in enumerate(entries):
        y=53+j*18.9
        text(266,y,code,12.5,'MB',B)
        text(277,y,a,11,'B',I,span=130)
        text(277,y+5.7,b,9.6,'R',G,span=130)
        rule(277,y+10.2,408,y+10.2)
    wash(266,186,142,'One assembly record',[
        '129 pieces  /  107 bulk, 18 thermostat tails, four fan leads.',
        '635 solids  /  already included in Station and Kit.',
        'One separate key per kit. Case owns all detachable leads.',
        'Use the factory inverter GFCI. No external AC harness.'])
    rect(266,222,142,35,F,None)
    text(270,229,'No source connection',11.5,'B',O)
    series(270,235,['The positive stub before F101 is unfused. A disconnected',
                    'battery leaves other stations able to feed P1 and P2.',
                    'Preserve the electrical inhibits and isolate stored energy.',
                    'Use Handoff.md for process limits and qualification.'],5.1,10,133)
    text(266,266,'Harness.FCStd    /    inspection settings B2–B5',10,'MB',B)
    text(266,272,'0 installed    1 paths    2 parked    3 dry parts and fill',9.5,'R')
    finish('Exchange/Parts.csv    /    Forms.csv    /    Handoff.md')

def reference_grid(x,y,w,h,mark=True):
    rect(x,y-h,w,h,None,L,.3)
    for i in range(20,int(w),20):
        rule(x+i,y,x+i,y-h,L,.14)
        if mark:
            text(x+i,y+4,i,7.8,'M',G,'c')
    for i in range(20,int(h),20):
        rule(x,y-i,x+w,y-i,L,.14)
        if mark:
            text(x-1.5,y-i+1,i,7.8,'M',G,'r')

def spread(entries,low,high,pitch):
    positions=[max(q[0],low+i*pitch) for i,q in enumerate(entries)]
    for j in range(1,len(entries)):
        positions[j]=max(positions[j],positions[j-1]+pitch)
    for j in range(len(entries)-1,-1,-1):
        positions[j]=min(positions[j],high)
        high=positions[j]-pitch
    assert min(positions)>low-.01
    return positions

def baseboard():
    start('Board landing and registration plans','Viewed down −Z   /   H numbers follow a cut across both boards','Plans   1:1')
    for x,brd,width in ((22,'Power',100),(162,'Control',70)):
        y=248
        sub(x-5,38,brd+'   /   component side',129)
        reference_grid(x,y,126,204)
        rect(x+18,y-180,width,160,P,B,.28)
        for a in (22,18+width-4):
            for b in (24,176):
                circle(x+a,y-b,1.35,W,G,.2)
                cross(x+a,y-b,2,G)
        rails=[[],[]]
        for r in irons:
            if not r['Pin'].startswith(brd+'.'): continue
            entry=seats[r['Pin']]
            u,v,dx,dy=[float(entry[k]) for k in ('X','Y','SpanX','SpanY')]
            side=int(u>35)
            ink=B if family(r['Piece'])==0 else O
            c.saveState()
            c.setFillColor(col(ink))
            c.roundRect((x+u-dx/2)*mm,(297-y+v-dy/2)*mm,dx*mm,dy*mm,
                        float(entry['CornerR'])*mm,stroke=0,fill=1)
            c.restoreState()
            if r['Piece'].startswith(('RH_','MOTOR')):
                end=y-189 if v>100 else y-12
                sx=x+u+(4 if r['Piece']=='MOTOR_N' else -4 if r['Piece']=='MOTOR' else 0)
                rule(x+u,y-v,sx,end,ink,.16)
                text(sx,end-1 if v>100 else end+4,r['ID'][1:],8.4,'MB',ink,'c')
                continue
            if brd=='Control' and 69<u<80 and v>155:
                text(x+u-2.3,y-v+.7,r['ID'][1:],7.5,'MB',ink,'r')
                continue
            rails[side].append((y-v,u,r['ID'],dx,ink))
        for side,rail in enumerate(rails):
            rail.sort(key=lambda row:(row[0],row[1] if row[0]<150 else -row[1]))
            labels=spread(rail,47,244,2.8)
            for (yy,u,mark,d,ink),ylab in zip(rail,labels,strict=True):
                x0=x+(width+23 if side else 13)
                x1=x+u+(.5*d if side else -.5*d)
                if abs(yy-ylab)<.1:
                    rule(x0,ylab,x1,yy,ink,.135)
                else:
                    path([(x1,yy),(x1+(x0-x1)*.5,yy),(x0,ylab)],ink,.135)
                text(x0+(1 if side else -1),ylab+.8,mark[1:],7.5,'MB',ink,'l' if side else 'r')
        axes(x+4,y-5)
        text(x,260,'X18  Y20   /   '+str(width)+' × 160   /   Z'+('9.20' if brd=='Power' else '52.80'),
             10,'MB',B)
        text(x,267,'Mounts Ø2.70    pitch '+str(width-8)+' × 152    offset 4 × 4',9.4,'M',G)
    sub(300,38,'Locate the board',108)
    series(300,48,['The pale rectangle is the board outline.',
                    'Axes start at the station origin. All 118',
                    'solder lands are at their installed centres.',
                    'Blue 004–034 connect the board pair.',
                    'Copper numbers omit the H prefix.',
                    'Use the same H number at both ends.'],5.5,10.4,108)
    sub(300,89,'Check the land before heating',108)
    series(300,99,['Identify the actual F.Cu and mask edges.',
                    'The board STEP copper sits 0.045 below',
                    'the reference plane used by the loom.',
                    'Use the measured surface for wetting.',
                    'No paste aperture is assigned here.',
                    'See Seats.csv for inset inspection targets.'],5.5,10.4,108)
    wash(300,139,108,'Registration trial',[
        'Start at both mount pairs. Check the far row.',
        'Keep combined outline and placement error',
        'within 0.080 on the inset target. The smallest',
        'remaining nominal edge distance is 0.015.',
        'Reject damaged mask and solder off copper.'])
    sub(300,191,'Keep these positions separate',108)
    series(300,201,['H035 BATN passes over the protected west',
                    'side of J7840. Bond H-POST before closing.',
                    'H036 BATP lands on the exposed east side.',
                    'Identify P2 at J554 and each Kelvin return',
                    'independently before joining the boards.'],5.5,10.4,108)
    scale(300,254)
    text(300,269,'Print at actual size. Verify in both axes.',9.5,'B',O)
    finish('Seats.csv    /    Landings.csv    /    HL14–15')

def route_plan():
    start('Routing by function','True conductor centre lines with nominal envelopes   /   Views down −Z','Plans   1:1')
    tracks=[('Force, fuses and returns',{1}),('Thermal chain and air',{2}),('Seams, interlocks and local I/O',{3,4})]
    for j,(name,groups) in enumerate(tracks):
        x,y=19+132*j,248.
        sub(x-6,38,name,124)
        reference_grid(x,y,126,204)
        rect(x+18,y-180,100,160,None,L,.33)
        path([(x+18,y-20),(x+88,y-20),(x+88,y-180),(x+18,y-180)],'#9EBFC3',.2,None,True,True)
        traces(lambda a,b,z:(x+a,y-b,z),include=lambda r:family(r['Piece']) in groups)
        for item in parts:
            if item['Family'] not in ('Copper','Mould','Tube','Shield','Support'): continue
            k=item['Instance']
            a,b,r,s=[float(item[v+'_mm']) for v in ('X0','Y0','X1','Y1')]
            group=(2 if item['Family']=='Tube' or k.startswith(('Inlet','Fan','RH_')) else
                   4 if k.startswith(('Wet','Rear','Side')) else 1)
            if group not in groups: continue
            if item['Family']=='Tube':
                cross(x+(a+r)/2,y-(b+s)/2,1.9,I)
            else:
                rect(x+a,y-s,r-a,s-b,None,'#192C41',.19)
        axes(x+4,y-5,7,-11)
        text(x-6,261,['P1 at Y119    /    P2 at Y134','Crosses show the nine sleeve centres',
                     'Local I/O grey    /    seam and clock violet'][j],9.4,'B',I,span=124)
        text(x-6,269,['Upper FEC link at Z77.50. Lower exits at Z65.55.',
                     'Keep AIR_T and AIR_N apart. Seal fan tails individually.',
                     'The 31 comb wires are on HL02 and HL04.'][j],9.3,'R',G,span=124)
    finish('Forms.csv    /    Windows.csv    /    Splices.csv')

def former():
    start('Close the upper comb after board placement','Section through H004 at Y55.00   /   X right, Z up','Tooling   3:1')
    sub(12,38,'A   /   B01 and removable former',167)
    x,y,s=22,231,3.
    def zz(z): return y-z*s
    def xx(v): return x+v*s
    for z,board in ((9.2,'Power'),(52.8,'Control')):
        rect(xx(18),zz(z),s*26,1.6*s,P,G,.3)
        text(xx(45),zz(z)+3,board,10,'B',G)
        rule(xx(18),zz(z),xx(23),zz(z),O,.55)
    sample=data('Former')[0]
    r=float(sample['Radius'])
    q=float(sample['CenterZ'])
    pts_die=[(xx(16.8-r),zz(40.)),(xx(16.8),zz(40.))]
    pts_die += [(xx(16.8-r*sin(i*pi/100)),zz(q+r*cos(i*pi/100))) for i in range(51)]
    path(pts_die,B,.34,T,True)
    cross(xx(16.8),zz(q),2.1,B)
    rule(xx(16.8),zz(q),xx(16.8-.707*r),zz(q+.707*r),B,.20)
    text(xx(10.1),zz(42.4),'R11.8523',8,'MB',B,span=19)
    rect(xx(2.2),zz(38),4.2*s,12*s,P,G,.35)
    rule(xx(4.3),zz(38),xx(4.3),44,O,.42,True)
    traces(lambda a,b,z:(xx(a),zz(z),b),s,lambda row:row['Piece']=='B01')
    dim(xx(4.3),zz(22.4477),xx(16.8),zz(22.4477),'12.50',6)
    dim(xx(18),zz(52.8),xx(18),zz(9.2),'43.60',-59)
    path([(xx(4.3),zz(60)),(54,49),(63,49)],O,.21)
    text(66,50,'Park upright to Z71.276 incl. 6.00 trim',10.2,'B',O)
    text(88,64,'Bare axis on H004 at Z53.2610',9.3,'M')
    path([(xx(21.35),zz(53.261)),(86,63)],I,.17)
    series(85,87,['Control F.Cu datum Z52.80','Former top Z52.90','West face X4.9477 on B01'],6,10,90)
    series(57,124,['Comb split on X4.30','Grip Z26.00 to 38.00','Lead pitch 2.80, Y55 to 139'],5.7,10,110)
    rule(xx(6.4),zz(32),54,130,G,.2)
    series(89,170,['Lower bend centre','X16.80   Z22.4477','Cable axis R12.50 both ends'],5.4,10,88)
    rule(xx(16.8),zz(22.4477),86,169,G,.2)
    text(19,222,'Keep both contact planes unloaded.',10.3,'B',I)
    text(19,228,'Station CombL and CombR omitted from tool travel.',9,'R',G)
    sub(185,38,'B   /   Former.step   ·   use once on the assembly bench',223)
    d=data('Former')
    groups=[]
    for row in d:
        if not groups or row['AWG']!=groups[-1][-1]['AWG']:
            groups.append([])
        groups[-1].append(row)
    runs=[]
    for group in groups:
        a,b=group[0],group[-1]
        key=a['Run'] if a==b else a['Run']+'–'+b['Run'][1:]
        runs.append([key,a['AWG'],a['OD_mm'],a['StartY'],b['EndY'],a['WestX'],a['CenterZ'],a['Radius']])
    table(185,46,[32,18,24,26,26,32,32,33],
          ['Band','AWG','Max OD','Start Y','End Y','West X','Centre Z','Tool R'],runs,dy=6.8,size=10.4)
    series(185,117,['Section extends from Z40.00 to the quarter round and ends at X16.80.',
                    'Handle X10.50–16.50, Z41–47, Y140.40–215.00. Index to Y53.60.',
                    'Use one smooth rigid tool with eight bands. Radius equals 12.50 minus half the jacket OD.',
                    'A uniform 26 AWG die intersects the 18 AWG H022 jacket by 2.355 mm³.'],5.8,10.5,223)
    sub(185,149,'C   /   Controlled closing sequence',223)
    for j,(k,line) in enumerate([
        ('1','Leave upper ends unbent for board descent. Hold the verticals on X4.30.'),
        ('2','Trim each tail to its developed length and preform the bare end. Keep the toe free.'),
        ('3','Enter from rear at offset +0.60 X, −0.60 Z. Slide −92 Y. Seat −0.60 X, +0.60 Z.'),
        ('4','Hold each upright below the bend. Wrap toward +X, using the assigned band.'),
        ('5','Verify 31 relaxed toes. Support through Control steps 1–31 on HL15.'),
        ('6','Translate +0.60 X and −0.60 Z together. Withdraw +92 Y before fitting field wires.'),
        ('7','Remove all temporary supports. Fit the split comb without pulling either board.')]):
        y0=161+8.5*j
        text(185,y0,k,10.6,'MB',B)
        text(194,y0,line,10.8,'R',I,span=213)
    wash(185,224,223,'Withdrawal check',[
        'The axial sweep clears the nominal wire solids by 0.2317 minimum. Support the die from the handle.',
        'Hold each translation within ±0.05. Check for drag before withdrawing and stop if any toe moves.',
        'Verify actual jacket, springback, fixture stiffness and mask position on isolated samples.'])
    text(12,245,'Section scale applies to the installed B01 profile only.',9.8,'B',O,span=165)
    series(12,253,['Former dimensions are finished sizes. No prestress is specified.',
                    'Register the parked leads and inspect the two feet separately.'],5.7,10,165)
    text(185,267,'BENCH TOOL ONLY     /     never include in the installed mass or cassette',10.1,'MB',B)
    finish('Former.step    /    Former.csv    /    Parking.csv')

def copper():
    start('Tinned copper details and branch windows','C11000-H02   /   all dimensions after finish   /   per station','Metal parts')
    sub(12,38,'H-TEE   /   opposed channels   ·   2 off   ·   12:1',120)
    x,y,s=33,65,12.
    rect(x,y,3.90*s,4.10*s,C,I,.4)
    for yc,dia in ((y+.20*s,2.94),(y+3.90*s,2.)):
        circle(x+1.95*s,yc,dia*s*.5,W,B,.35)
        cross(x+1.95*s,yc,1.8,B)
        if dia>2.1:
            rect(x+1,y-17,3.90*s-2,16.96,W,None)
        else:
            rect(x+1,y+4.10*s+.04,3.90*s-2,10,W,None)
        text(x+1.95*s+27,yc+1,'Ø'+f'{dia:.2f}',10,'MB',B)
        rule(x+1.95*s+dia*6,yc,x+1.95*s+26,yc,B,.2)
    dim(x,y,x,y+4.1*s,'4.10',-10)
    dim(x,y+4.1*s,x+3.9*s,y+4.1*s,'3.90',15)
    series(94,76,['Bore both','through 6.95','on U.','V1.95','W3.90','W0.20'],6,9.6,36)
    series(12,139,['Bridge 1.23 nominal. Open each channel only after drilling.',
                    'At X60.90–67.85, place P1 on Y119 and P2 on Y134.',
                    '10 AWG axis Z74.00. 14 AWG spur axis Z70.30.'],5.6,9.7,120)
    sub(144,38,'H-TEST   /   J104.1 link   ·   1 off   ·   5:1',149)
    x,y,s=148,60,5.
    rect(x+1.5*s,y,25*s,4.24*s,C,I,.35)
    for u in (1.5,26.5):
        a=x+u*s
        circle(a,y+2.12*s,1.5*s,C,I,.35)
        circle(a,y+2.12*s,1.30*s,P,B,.25)
        circle(a,y+2.12*s,1.02*s,W,I,.25)
        cross(a,y+2.12*s,3,I)
    dim(x+1.5*s,y,x+26.5*s,y,'25.00 centres',-10)
    dim(x,y+4.24*s,x+28*s,y+4.24*s,'28.00',8)
    y=100
    rect(x+1.5*s,y,25*s,.54*s,C,I,.35)
    for u in (1.5,26.5):
        a=x+u*s
        rect(a-1.5*s,y,3*s,4.65*s,C,I,.35)
        rect(a-1.02*s,y,2.04*s,4.65*s,W,B,.22)
        rect(a-1.30*s,y,2.6*s,.4*s,W,B,.22)
    text(x+70,y+10,'Web 4.24 high × 0.54 thick',9.3,'MB',I,'c')
    text(x+70,y+16,'One piece   /   bosses Ø3.00 × 4.65',9.3,'MB',I,'c')
    series(144,133,['Both axes W2.12. Ø2.04 through, counterbore Ø2.60 × 0.40',
                    'from the V0 web face. Preserve the 0.20 radial lip. Feed along +Y.',
                    'Stations X26.50 and X51.50 at Z77.50. Boss starts Y64.35.',
                    '14 AWG tips end Y69.40. Wet Y64.75–69.00.'],5.6,9.7,149)
    sub(306,38,'H-WET   /   1 off   ·   6:1',102)
    x,y,s=322,53,6
    rect(x,y,8*s,11*s,C,I,.35)
    for r in deposits:
        if r['Feature'].startswith('WET') and r['Feature'].endswith('_JoinB'):
            n0=int(r['Feature'][3])
            x0=x+(float(r['Y0'])-34)*s
            y0=y+(74.-float(r['Z1']))*s
            rect(x0,y0,2.35*s,s,T,B,.28)
            text(x0+7,y0+4.1,'H'+str(n0+122),8.5,'MB',B,'c')
    dim(x,y,x+8*s,y,'8.00',-7)
    dim(x,y,x,y+11*s,'11.00',-7)
    series(376,59,['0.60 sheet','on X84.05','to 84.65.','Pads on','west face.','+Y right.','Z up.'],6,9.8,32)
    series(306,130,['Origin Y34 Z63. Lap length 2.35 and width 1.',
                    'H123–126 at Y39.40–41.75 and Z64, 67, 70, 73.',
                    'H127–129 at Y34.25–36.60 and Z64, 67, 70.',
                    'One common. Cover after inspection.'],5.7,9.8,102)
    sub(12,166,'Continuous strands   /   measure along the cut from end A',252)
    tab=[]
    for r in data('Windows'):
        tab.append([pid[r['Piece']],r['Piece'],r['MeasureFrom'],r['Takeoff'],r['Begin_mm'],
                    r['End_mm'],r['Width_mm'],'   /   '.join(r[a+'0'] for a in 'XYZ')])
    table(12,173,[19,20,35,32,25,25,23,73],
          ['ID','Wire','A datum','Window','Start','Finish','Width','Start   X / Y / Z'],tab,6.8,9.5)
    series(12,253,['H104 and H122 lie below the tees for 10.00 from X60.60. Keep H122 continuous at J104.2.',
                    'The six signal taps use opposed 4.00 laps. Test separately before filling RearBranch and SideBranch.',
                    'Use Forms.csv for turn centres, window endpoints and strip bends. Do not nick or cut any through strand.'],
           5.9,10,252)
    wash(274,173,134,'Finish and first-piece checks',[
        'Aim for post-tin bores within ±0.02, axes ±0.02.',
        'Check faces and stock thickness on the finished part.',
        'Inspect both mouths against the measured bare bundle.',
        'No strand shaving, flattening or force fit.',
        'Inspect thin lips, tin coverage, voids and pull transfer.'])
    text(274,221,'Keep both holders detached during soldering.',11,'B',O,span=134)
    series(274,230,['FH501.1 and FH1101.2 use the deep tabs at Z65.55',
                    'wire height. Do not revert to the old Z67 exits.',
                    'J104.1 is between the two fuses. J104.2 is the',
                    'negative branch. Check before closing both seals.',
                    'The test points are internal and inaccessible in service.'],5.8,10.2,134)
    finish('Details.csv    /    Features.csv    /    Windows.csv')

def plastics():
    start('Supports, shield and split bond lands','Local U follows +X except H-AIR-LEFT   /   V follows +Y   /   W follows +Z','Machined parts')
    sub(12,38,'H-FEED   /   top and bottom along V   ·   8:1',153)
    x,y,s=28,61,8.
    we=10.05*s
    rect(x,y,we,2.46*s,T,I,.3)
    rect(x,y+2.46*s,we,2.19*s,P,I,.3)
    for u in (2.45,6.8):
        circle(x+u*s,y+2.46*s,s*3.4544/2,W,I,.35)
        cross(x+u*s,y+2.46*s,3)
    for a,b in ((0,.55),(9.,10.05)): rect(x+s*a,y+s*2.36,s*(b-a),.1*s,D,O,.18)
    dim(x,y,x+we,y,'10.05',-10)
    dim(x,y,x,y+4.65*s,'4.65',-8)
    dim(x+2.45*s,y+2.46*s,x+6.8*s,y+2.46*s,'4.35',25)
    series(114,60,['Top W2.46','Bottom W2.19','Bore Ø3.4544','through V8.00','U2.45, 6.80','on the split.'],6,9.8,50)
    series(12,118,['Two flush recesses under the top. U0–0.55 and 9.00–10.05.',
                    'Depth 0.10 over V8.00. Keep SI 5145 out of the bores.',
                    'Check jacket fit under the hold-down. No grip credit from tangency.'],5.6,9.9,153)
    sub(174,38,'H-AIR   /   inner face   ·   7:1',116)
    x,y,s=190,52,7.
    rect(x,y,7.55*s,9.65*s,T,I,.35)
    rect(x+.45*s,y,6.55*s,9.15*s,W,B,.24)
    rect(x,y+8.1*s,.5*s,1.20*s,W,B,.24)
    rect(x,y,.35*s,7.85*s,D,O,.19)
    rect(x+.65*s,y+9.30*s,6.9*s,.35*s,D,O,.19)
    for a in (5.85,7.25):
        rule(x+a*s,y,x+a*s,y+1.8*s,G,.22,True)
    dim(x,y,x,y+9.65*s,'9.65',-8)
    dim(x,y+9.65*s,x+7.55*s,y+9.65*s,'7.55',7)
    series(248,53,['V right, W up.','Web U0.70.','Shell U2.27.','Mirror in U.','Pocket 1.79','deep from U0.','Entry 1.47.','Orange seats','0.10 deep.'],6,9.4,42)
    sub(297,38,'H-WET-BRIDGE and H-SIDE',111)
    x,y,s=306,51,5
    outline=[(0,0),(5.7,0),(5.7,11.7),(2.2,11.7),(2.2,8.8),(0,8.8)]
    path([(x+a*s,y+b*s) for a,b in outline],I,.35,T,True)
    dim(x,y,x+5.7*s,y,'5.70',-5)
    dim(x,y,x,y+11.7*s,'11.70',-6)
    series(341,53,['Plan U right, V down.','W1.10 throughout.','Notch U2.20 × V2.90','at V8.80.','Scale 5:1.'],6,9.4,64)
    rect(350,88,3.3*5,3.90*5,T,I,.35)
    series(371,91,['H-SIDE','3.30 × 3.90','W16.60'],5.7,9.4,37)
    text(297,120,'H-POST   /   bare FR-4   ·   1 off',10,'B',B,span=111)
    text(297,127,'4.50 U × 6.80 V × 0.40 W, flat and unclad.',9.8,'R',I,span=111)
    sub(12,145,'H-REAR   /   carrier section   ·   4:1',175)
    points=[(0,5.9),(38.55,5.9),(38.55,3.75),(38.15,3.75),
            (38.15,.30),(30.95,.30),(30.95,3.75),(19.65,3.75),
            (19.65,0),(18.90,0),(18.90,3.75),(9.10,3.75),(9.10,0),
            (3.90,0),(3.90,3.75),(2.55,3.75),(2.55,.45),(0,.45)]
    path([(21+4*a,185-4*b) for a,b in points],I,.32,T,True)
    dim(21,161.4,175.2,161.4,'38.55',-7)
    dim(21,161.4,21,185,'5.90',-5)
    series(12,194,['V right, W up. Width U7.60. Top web W3.75 to 5.90.',
                    'Ribs run full width. Preserve the narrow P2 seat and the TH5 gap.'],5.5,10,174)
    table(12,206,[45,41,41,47],['Rib','V start','V end','W bottom'],[
        ['Front','0.00','2.55','0.45'],['P1','3.90','9.10','0.00'],
        ['P2','18.90','19.65','0.00'],['Rear','30.95','38.15','0.30']],6.1,10)
    text(12,249,'PPS-GF40   /   Fortron 1140L4',11,'B',I)
    series(12,257,['Use for all eight rigid supports. Inspect the finished fibres and edges.',
                    'The shield is separate. All dimensions locate the dry profiles.'],5.4,10,174)
    sub(197,145,'H-AIR   /   right and left shell cuts',211)
    shell=[r for r in data('Features') if r['Part']=='H-AIR-RIGHT' and r['Op']!='Stock']
    rows=[[r[k] for k in ('Op','U0','V0','W0','U1','V1','W1','D_mm')] for r in shell]
    table(197,154,[36,25,25,25,25,25,25,25],
          ['Action','U0','V0','W0','U1','V1','W1','Bore Ø'],rows,7.1,10.2)
    series(197,207,['The listed bore endpoints define a vertical drill from the top at W9.65.',
                     'Remove the two open pockets from the web face. Keep the vent open.',
                     'H-AIR-LEFT advances toward −X from X62.92. RIGHT advances toward +X from X63.62.',
                     'Position the web between them at Y12.10 and Z47.05. Fill the four recesses only.'],5.8,10.3,211)
    wash(197,235,211,'Keep the sensing surface bare',[
        'Support only from InletClip via the web. No filler on RT1401, its shoulders or the Ø0.60 arms.',
        'Rebates carry 0.51625 µL per shell and 1.28 µL per feed cap at nominal thickness.',
        'Check adhesion and through-cure on the actual PPS batch before relying on any restraint.'])
    finish('Details.csv    /    Features.csv    /    Bonds.csv')

def fills():
    start('Moulds, beds and test access','Finished coordinates and cavity targets per station   /   axial sections in mm','Process')
    sub(12,38,'A   /   SI 5607   ·   pocket or cylinder before subtracting the conductors',231)
    rows=[]
    for r in deposits:
        if r['Material']!='SI 5607':continue
        k=r['Feature']
        x,y,z,a,b,h=[float(r[c+str(i)]) for i in (0,1) for c in 'XYZ']
        cylinder=k.endswith('_Foot') or k=='NegativeSeal'
        if cylinder:
            spec='D'+f'{a-x:.2f}'
            assert abs((a-x)-(b-y))<.00001
            x,y=(x+a)/2,(y+b)/2
        elif k=='PositiveSeal':
            spec='Link + bosses'
        else:
            spec=f'{a-x:.2f} × {b-y:.2f}'
        rows.append([k,spec,f'{x:.3f}',f'{y:.3f}',f'{z:.2f}',f'{h:.2f}',f"{float(r['Volume_uL']):.2f}"])
    assert len(rows)==20
    table(12,46,[49,48,29,29,22,22,32],['Cavity','X × Y  or  D','X','Y','Z start','Z end','Net µL'],rows,7.0,10.)
    series(12,204,['D gives the cylinder diameter on the listed X,Y axis. Rectangles start at minimum X,Y.',
                    'For PositiveSeal, make the web from X25.80 to 52.20 and Y63.93 to 65.29, full Z in table.',
                    'Add Ø3.67 cylinders at X26.50 / 51.50 and Z77.50, along +Y from Y63.93 to 70.10.',
                    'These are finished boundaries. Net excludes solids, sprues, purge, shrink and handling loss.'],
           5.8,10.2,231)
    wash(12,230,231,'Keep exits and contact areas free',[
        'Place slip joints and jackets on their registered axes. Keep sealant away from grip and solder work.',
        'The twelve vertical feet are on Power only. Use split peel-away edges around each curved heel.',
        'Support each riser to full cure. Confirm neutral rest, insulation and no pad lift after releasing the fixture.'])
    sub(253,38,'B   /   Fill in separate stages',155)
    series(253,48,['1   Preform and fixture. Mask the jacket outside the finished limit.',
                    '2   Check all contacts and lap joints before irreversible filling.',
                    '3   Use a vented split pocket, with removable side cheeks at exits.',
                    '4   Mix A to B 2:1 by volume. Fill from the low corner toward air.',
                    '5   Keep faces open for moisture. Inspect a matching cure witness.',
                    '6   Demould without pulling leads. Reject voids, flash or damage.'],6,10.1,155)
    sub(253,92,'C   /   SI 5145 interface thickness',155)
    beds=data('Bonds')
    table(253,99,[37,28,28,28,34],['Patch','Depth','Short','Long','Area mm²'],
          [[r[k] for k in ('Patch','Depth_mm','Width_mm','Span_mm','Area_mm2')] for r in beds],
          6.8,9.7,high=(1,6))
    series(253,191,['Use Deposits.csv for complete fitted XYZ and metering volumes.',
                    'Add six 0.10 flush lands inside H-AIR and H-FEED per HL06.',
                    'Prepare witness surfaces for each PPS, silicone, laminate and metal.',
                    'No catalogue peel value qualifies these combinations.',
                    'Check the narrow P2 seat and inlet divider under actual preload.'],
           5.7,10.1,155)
    rect(253,226,155,36,F,None)
    text(257,233,'Last access before the positive and negative seals',10.8,'B',O)
    series(257,240,['Both J104 lands close permanently. Keep all sources isolated.',
                    'Record continuity on each side of the links with cartridges absent.',
                    'Verify no cross-connection, then seal and inspect full coverage.',
                    'Never puncture or reuse a seal to probe an installed unit.'],5.2,10,146)
    finish('Deposits.csv    /    Bonds.csv    /    Transfer.csv')

def faces():
    start('Mating faces and contact loading','Look into the mating face. The rear wire-entry view reverses left and right.','Connections')
    def socket(x,y,k):
        r=pins[k]
        tag='—' if r['Contact']=='Empty' else r['ID']
        txt=k.split('.')[1]
        shade=T if tag!='—' else P
        rect(x,y,20.4,11.7,shade,'#A1BBBE',.22)
        text(x+10.2,y+4.4,txt,9.8,'MB',I,'c')
        text(x+10.2,y+9.6,tag,9.5,'MB',B if shade==T else G,'c')
    for j,(entry,clk,label,view,sign) in enumerate([
        ('JA9105','J1801','A   /   seam sockets','Look +X   ·   +Y left',-1),
        ('JB9105','J1802','B   /   seam pins','Look −X   ·   +Y right',1),
        ('J9107','J1803','Cap   /   end sockets','Look +X   ·   +Y left',-1)]):
        x=12+134*j
        sub(x,38,label,127)
        text(x,47,entry+'   ·   '+clk,10,'MB',I)
        text(x+126,47,view,9.4,'R',B,'r')
        # Front projection, +Z up. Positions scale by cavity index for clarity.
        for i in range(6):
            for k in (0,1):
                p=entry+'.S'+str(6*k+6-i)
                socket(x+(31+21*k if sign>0 else 52-21*k),51+12*i,p)
        for i in range(4):
            socket(x+(3 if sign<0 else 80),61+12*i,clk+'.C'+str(4-i))
        for i in (0,1):
            p=1+i if sign>0 else 2-i
            socket(x+(101+21*i if sign<0 else 21*i)-21*(sign<0)+5*(sign>0)-4*(sign>0),
                   128,entry+'.P'+str(p))
        text(x+126,118,'+Z up',9.5,'B',G,'r')
        text(x,146,['P1 red at Y119  /  P2 black at Y134',
                    'Station S11 and S12 occupied on B only',
                    'P1, P2, C1 and C4 stay blind'][j],9.8,'B',B)
    rule(12,152,408,152,B,.35)
    sub(12,161,'Battery inlet   /   JBAT2 and one 43025-1000',149)
    text(12,170,'Look into the station along +U. +W up, +Y left.',10,'B',G)
    for i in range(2):
        socket(43+63*i,176,'JBAT2.'+str(2-i))
    for i in range(5):
        socket(32+i*21,193,'J103.'+str(i+6))
        socket(32+i*21,205,'J102.'+str(i+1))
    series(12,225,['Direction U points 15° downhill from +X into the station.',
                    'H036 red to J7840. H035 black to J7841. Sense returns remain',
                    'individual. Do not bridge P_COM or N_COM at the shell.',
                    'Rows show cavity numbering. Check cavity-one marks and keys.'],5.6,10,149)
    text(12,257,'—    empty cavity or blind station face',10.2,'MB',G)
    text(12,265,'Contact maps are schematic. Pinmap.csv gives fitted axes.',9.8,'R',I)
    sub(170,161,'Termination controls   /   one isolated assembly',238)
    table(170,167,[49,34,33,122],['Contact','Stock','Bare end','Trial condition'],[
        ['261G3-LPBK','6719','5.50','Check 105/30 die with Anderson. 3.70 jacket recess.'],
        ['43030-0002','6712','2.70','Socket. OD 1.10 to 1.143. Use 63901-8800.'],
        ['43031-0002','6712','2.70','Pin. Same selection. Confirm strip and pull on coupons.'],
        ['C1 to C4 cups','6712','2.70','Separate solder cups. Cap C2/C3 have a 6.40 branch end.'],
        ['S9400 screws','6713','6.50','Bare flexible wire. No tinning, ferrule or forced twist.']],
        7.2,10.,font='R')
    series(170,220,['Detach S9400. Insert straight wires on both NC blocks. Drive 11, 12, 21, 22 before dressing.',
                    'Blade 3.85 × 0.75, shaft Ø4.00 for 48, grip Ø20. Follow each tilted axis in Drivers.csv.',
                    'Trial torque 0.8–1.2 N·m subject to the actual block. Preserve the screw witness and pull record.',
                    'Reject an unlatched contact, loose strand, split shell, altered polariser or occupancy in an empty way.'],
           6.2,10.2,238)
    text(170,252,'Cap only   /   R1801 closes the H/L pair. R1802 branches at the Y/Z pair.',10.8,'B',B)
    text(170,261,'Count four cap wires once. Keep clock C1 and C4 isolated from P2 in the fixed harness.',10.4,'R')
    finish('Pinmap.csv    /    Station/KeyHarness.csv    /    Drivers.csv')

def heat():
    start('Temperature chain, sensor and fan lead ends','Body marks and routed strips   /   per station','Thermal wiring')
    sub(12,38,'A   /   Nine thermal laps',205)
    table(12,46,[36,41,20,20,41,47],['Pair','Origin','First','Next','Destination','Axis station'],[
         [k,ends[k+'a']['A'],pid[k+'a'],pid[k+'b'],ends[k+'b']['B'],r['Centre_mm']]
         for r in data('Splices') for k in [r['Route']]],6.8,10.)
    series(12,124,['Axis station measures along the paired route from its first exit. Use Forms.csv for both actual ends.',
                    'Each 4.00 parallel overlap carries a 3.60 central bridge. Keep the strand offsets and tangent.',
                    'Slide the sleeve onto the free end before joining. Recover only after inspection and continuity.'],5.8,10.2,205)
    # Section diagram, scale along the route only.
    x,y=27,159.
    rect(x,y,168,22,T,B,.3)
    rect(x-6,y+6,45,10,P,G,.3)
    rect(x+129,y+6,45,10,P,G,.3)
    path([(x+39,y+11),(x+47,y+8),(x+108,y+8)],O,1.5)
    path([(x+60,y+14),(x+121,y+14),(x+129,y+11)],O,1.5)
    rect(x+62.4,y+9,43.2,4,'#BAD6E0',B,.2)
    dim(x,y,x+168,y,'14.00 maximum installed',-7)
    dim(x+60,y+14,x+108,y+14,'4.00 contact',15)
    text(12,198,'Length scale 12:1   /   transverse spacing illustrative   /   finished OD 2.90 maximum',9.7,'B',B)
    wash(12,207,205,'Cantherm F20A08005ACFA06E   /   normally closed',[
        'Select the ACFA 6-inch leads. At 150 ±10 and a 7 maximum old tip removal, 133 remain.',
        'H116 retains 130.858 including its fresh strip. Reject insufficient length after removing the old tip.',
        'H050 has only 2.100 straight from TS414.2 before R10.30. Hold the exit without stressing the case.',
        'FIT-221-3/32 black trial blank 13.00 ±0.10, centred ±0.10. Inspect both recovered edges.',
        'Trial recovery requires 121 °C. Shield the thermal switch and prove the exit temperature first.'])
    text(12,264,'Never replace a short integral tail with an unlisted splice.',10.8,'B',O)
    sub(228,38,'B   /   RT1401 inlet sensor   ·   Y right, Z up   ·   8:1',180)
    x,y=246.,117.
    rect(x-14,y-7,14,14,P,G,.3)
    pts0=[(x,y),(x+4.50*8,y)]+[(x+36+19.6*sin(t*pi/100),y-19.6*(1.-cos(t*pi/100)))
                                for t in range(1,51)]+[(x+55.6,y-56)]
    rect(x+55.6,y-54.4,5.6,26.8,'#90AFBF',G,.16)
    path(pts0[:-1],O,4.8)
    rect(x+55.6-2.4,y-56,4.8,36.4,O,None)
    rect(x+61.2-2.4384,y-57.6,4.8768,32.,B,None)
    rect(x+61.2-4.57,y-65,9.14,7.4,T,B,.2)
    dim(x,y,x+36,y,'4.50',9.5)
    dim(x+55.6,y-56,x+55.6,y-19.6,'4.55',-12)
    rule(x+36,y-19.6,x+49.86,y-5.74,G,.25)
    text(x+17,y-20,'R2.45',9.7,'MB',I)
    series(321,55,['H002 AIR_T on X62.00','H001 AIR_N on X64.54',
                    'Both exits Y11 at Z48.00.','Bare Ø0.60, retained 12.898.',
                    'Lap to a 4.00 strip on Y18.65.','Wet length 3.35.','Hold lead beside bend.','No potting or shrink on RT1401.'],6.4,10,86)
    series(228,137,['For confirmed copper below Ø0.65 only, Vishay 29222 gives a 340 °C maximum tip,',
                    '30 W maximum, 2 s maximum and at least 6 from the body. Confirm actual metallurgy.',
                    'Keep all flux, adhesive and test probes clear of the bead and both shoulders.'],5.8,10.3,180)
    sub(228,163,'C   /   B1401   ·   San Ace 9GA0412P6G001',180)
    table(228,170,[24,26,36,35,59],['Pin','ID','Colour','Retain','Destination'],[
        [r['A'].split('.')[1],r['ID'],r['Color'],r['Each_mm'],r['B']] for r in cuts
        if r['Stock']=='9GA0412P6G001'],7.,10,high=(2,3))
    series(228,216,['The four leads start at X84, Y198 and Z18.2, 19.6, 21.0, 22.4.',
                    'The split grip is separate from the motor. Do not cut back to the fan wall.',
                    'Leave yellow tach and brown PWM individually insulated. No common or tie.',
                    'FanEnds is a 2.40 × 2.00 × 3.14 blind cover. Check the 0.16 divider at Ø1.24.',
                    'Verify tach, PWM, polarity and the original motor lead colours at intake.'],6.3,10.3,180)
    text(228,258,'Reject any shared exposed end or distorted grip.',10.6,'B',O)
    finish('Splices.csv    /    Sources.csv    /    Station/Sources.csv')

def traveller(start_no,stop_no):
    start(f'Cut, identify and form   /   H{start_no:03}–H{stop_no:03}',
          'One row per station unless marked CAP   /   Record initials only after checking both ends','Cut sheet')
    text(12,37,'Station serial  ____________________     Lot  ____________________     Date  ____________________',10.4,'M')
    text(408,37,'A and B follow developed length. Bare and recess are already in L.',10.2,'B',B,'r')
    widths=[17,34,34,16,12,12,42,22,17,16,42,22,17,16,25,17,23,12]
    rows=[]
    high=[]
    for item in cuts[start_no-1:stop_no]:
        r=stock[item['ID']]
        kind=r['Source']
        sku=item['Stock'] if kind=='Bulk' else 'F20' if kind=='Integral F20' else 'FAN'
        t=[item['ID'],item['Piece'],item['Group'],sku,colorcode[item['Color']],item['AWG']]
        for ab in 'AB':
            t.extend(item[key] for key in (ab,'Method'+ab,'Strip'+ab+'_mm'))
            v=item['Recess'+ab+'_mm']
            t.append(v if float(v) else '—')
        if item['Window']:
            high.append(len(rows))
        t.extend([item['Window'],r['Rough_mm'] if kind=='Bulk' else 'trim',r['Installed_mm'],'___'])
        rows.append(t)
    if stop_no==129:
        for r in data('../Station/KeyHarness'):
            k=r['Net']
            a=stock[k]
            high.append(len(rows))
            rows.append(['CAP',k,k,'6712',colorcode[a['Color']],'24',r['Crimp'],'SOCKET',
                         r['StripCrimp_mm'],'*',r['To'],'PAIR' if r['Branch'] else 'LAP',
                         r['StripEnd_mm'],'*',r['Branch'],a['Rough_mm'],r['NominalCut_mm'],'___'])
    cols=['ID','Mark','Group','Wire','Clr','AWG','End A','Form A','Bare','Rec.','End B','Form B','Bare',
          'Rec.','Tap','Rough','L fitted','OK']
    table(12,43,widths,cols,rows,6.,9.1,high=high,hdr=8.9)
    text(12,261,'Rough stock ±1. Trial form at the actual seats. The second cut removes all surplus. F20 and FAN are integral leads. Keep their body ends.',10,'R',I)
    text(12,267,'BK black    BL blue    BN brown    OR orange    RD red    WH white    YL yellow        /        Rec. = buried jacket        /        L = final tip-to-tip path in mm',9.3,'M',G)
    extra='CAP rows run once per kit. The asterisk uses Station/KeyHarness.csv. Branch ends on R1802 are separate leads.' if stop_no==129 else 'An orange ID flags an unbroken mid-strip. Locate each window from A on HL05. Keep the job label with the tray.'
    text(12,273,extra,9.9,'B',O)
    finish('Cuts.csv    /    Blanks.csv    /    Forms.csv')

def sense(r):
    if r['DirectionIndex']=='0':return 'Z'
    return {1:'+X15',2:'-X15',3:'+Y15',6:'-X+Y15',10:'-X30',11:'+Y30',14:'-X+Y30',
            15:'-X-Y30'}[int(r['DirectionIndex'])]

def at(r):
    return r['Pin'].split('.',1)[1]

def gauge(r):
    return {'1.5':'L','1.0':'M','0.55':'S'}[r['Nose_D']]

def iron_rows(board):
    for r in irons:
        if r['Pin'].startswith(board+'.'):
            yield [r['Step'],r['ID'],r['Piece'],at(r)]+[f"{float(r[c]):.3f}" for c in 'XYZ']+[
                gauge(r),sense(r),'___']

def power():
    start('Power   /   47 solder landings','One station   /   fixture and preform first   /   X, Y and Z locate the conductor crown','Tool order')
    tab=list(iron_rows('Power'))
    assert len(tab)==47
    table(12,36,[16,17,40,32,24,24,24,15,23,14],
          ['Step','ID','Wire','Land','X','Y','Z','Tip','Tilt','OK'],tab,4.86,9.6,
          high=[i for i,r in enumerate(tab) if r[8]!='Z'],hdr=8.5)
    sub(252,40,'Cold tool checks',156)
    series(252,50,['Verify a supported coupon for each gauge and land.',
                    'Z indicates a vertical approach. Read tilt from +Z toward',
                    'the printed signed axis in degrees. Irons.csv gives unit vectors.',
                    'The point is the crown of the bare conductor over the wet foot.',
                    'The tool axis passes half a nose diameter above this point.',
                    'Orange steps require a tilted head. Use the sequence as listed.'],5.4,10,156)
    table(252,87,[33,35,41,47],['Head','Nose OD','Shank OD','Barrel OD'],[
        ['S','0.55','1.40','4.50'],['M','1.00','2.20','5.50'],['L','1.50','3.00','6.50']],6.7,10.4)
    series(252,124,['Gauge from the round nose centre. Nose length 3.00, shank',
                    'to 10.00, heater to 70.00, then Ø18 grip to 420.00.',
                    'The nose is tangent. The check does not establish a thermal',
                    'profile, wetting, solder feed or access for an arbitrary handpiece.'],5.7,10,156)
    sub(252,157,'Restore the checked staging',156)
    series(252,167,['Support the resistor banks externally and the 39 free leads',
                    'upright per Parking.csv. Keep Control and the housing off.',
                    'H036 connects positive. H035 passes above the barrier.',
                    'Inspect J7840, H-POST and the H-FEED faces before bonding.',
                    'Check each end and cover the twelve risers before lowering',
                    'Control. Keep the future crimp ends and boots loose.'],6,10.1,156)
    wash(252,209,156,'Before transfer to Control',[
        'Confirm B19 V12_LOCAL and B20 PGND are 18 AWG.',
        'Keep R415 paired and separate from Kelvin returns.',
        'Only close the upper bends after board descent.',
        'Inspect all lands and test the exposed ends before sealing.'])
    text(252,252,'Serial  ____________________     Inspector  ___________',10,'M')
    text(252,261,'Tip ID  ____________________     Date  ______________',10,'M')
    text(252,270,'Keep the calibration and process records with the job.',9.7,'B',O)
    finish('Irons.csv    /    Seats.csv    /    Parking.csv')

def control():
    start('Control   /   71 solder landings','Steps 1–31 use the former. Remove it before step 32. Gauge details are on HL14.','Tool order')
    tab=list(iron_rows('Control'))
    assert len(tab)==71
    for x,rows in ((12,tab[:36]),(213,tab[36:])):
        table(x,36,[13,15,34,26,20,21,19,12,22,13],
              ['Step','ID','Wire','Land','X','Y','Z','Tip','Tilt','OK'],rows,5.67,9.0,
              high=[i for i,r in enumerate(rows) if r[8]!='Z'],hdr=8.4)
    text(12,254,'Tilt angles follow the HL14 convention. Two signed axes denote the diagonal. The tabulated unit vector controls.',10,'R')
    text(12,262,'After step 47, form H122 W9603 to its finished axis. Then dress H118 TX_Y for step 48. Keep the seven other Power tails upright through step 71.',10.2,'B',O)
    text(12,271,'Serial  ____________________        Tip ID  ____________________        Inspector  ____________________        Date  ____________________',10,'M')
    finish('Irons.csv    /    Seats.csv    /    Drivers.csv')

def inspect():
    start('Inspection and repair record','One isolated station   /   identify the measured article and retain the underlying data','Quality')
    text(12,38,'Serial  ___________________      Batch  ___________________      Instrument IDs  _______________________________      Date  _________________',10.4,'M')
    sub(12,51,'A   /   Before the boards or devices can merge paths',214)
    checks=[
        ('Incoming','Match supplier marks, wire OD, gauge, retained tail length and jacket condition.'),
        ('Cut','Log rough stock, end preparation, window lengths and final end-to-end fit.'),
        ('Crimp','Witness die, conductor height, bellmouth, pull and correct cavity back-out check.'),
        ('Identity','Join every isolated group to its named root. Archive Continuity.csv results.'),
        ('Separation','Check unlike groups. Record both separate parked ends before covering.'),
        ('Power','Verify JBAT2 colours, J7840 / J7841, H-POST and isolated positive body.'),
        ('Trunk','Trace P1 through JA and JB with H104. Trace P2 with H122 and J104.2.'),
        ('Fuse path','Both links absent. Verify FH501.2 to FH1101.1 and separation to the outer tabs.'),
        ('Signals','Verify all 31 paired positions, untied Kelvin returns, S7 interlock and clock ends.'),
        ('Thermal','Identify each switch and both of its leads. Compare the nine lap marks.'),
        ('Stop','Match 11, 12, 21 and 22. Record tool setting and witness position.'),
        ('J104','Retain separate results for positive and negative. Seal only after review.')]
    table(12,59,[33,166,15],['Stage','Acceptance evidence in attached log','By'],
          [[k,v,'___'] for k,v in checks],8.2,9.6,font='R')
    sub(12,180,'B   /   After dressing and assembly',214)
    more=[
        ('Lands','Verify both board sheets. Inspect wetting, mask, polarity and release from fixtures.'),
        ('Support','Measure all six host beds and the two shell joints. Keep temperature surfaces free.'),
        ('Motion','Check the cassette, connector locks, stop and role plungers without pinching wires.'),
        ('Service','Confirm both FEC carrier paths and all external screws. Confirm no seal is pierced.'),
        ('Records','Attach photos, lot, resistance, temperature and fault reports. Record deviations.')]
    table(12,188,[33,166,15],['Stage','Acceptance evidence in attached log','By'],
         [[k,v,'___'] for k,v in more],8.8,9.6,font='R')
    text(12,255,'Inspector  ____________________    Witness  ____________________',10.2,'M')
    text(12,265,'Nonconformance / disposition  _________________________________________',10.2,'M')
    sub(237,51,'C   /   Limits of a continuity check',171)
    series(237,61,['The detached graph has 105 separate copper groups.',
                    'Never apply the all-pairs isolation test to a populated assembly.',
                    'Use separate stage records where a sensor, fan or switch',
                    'already joins two points or hides the original tail.',
                    'Keep the cap separate until its two resistor paths are verified.',
                    'A continuity reading across a seam can conceal a failed P2 path.',
                    'Reject any unintended clock connection to the power return.'],6,10.3,171)
    rect(237,110,171,60,F,None)
    text(241,117,'Keep all energy sources physically isolated.',11,'B',O)
    series(241,125,['Stored charge and adjacent stations may feed an unplugged unit.',
                    'A disconnected lead can still short a battery. FH101 and the',
                    'two output cartridges are protective parts, never switches.',
                    'Keep R31319 and all other electrical omissions in force.',
                    'Do not jumper an interlock to complete these checks.',
                    'Any missing process or protection evidence retains the hold.'],6,10.1,162)
    sub(237,184,'D   /   If a joint needs rework',171)
    series(237,195,['Quarantine the assembly. Record the failed group and lot.',
                    'For approved cold service use the Station removal sequence.',
                    'Inspect both neighboring covers. Support the conductor locally.',
                    'Replace a damaged crimp, seal or integral lead assembly.',
                    'If removal would lever a solder pad, exchange the cassette.',
                    'Repeat all affected continuity, isolation and mechanical checks.',
                    'Retain the earlier failure and the new measurement.'],6.1,10.3,171)
    wash(237,242,171,'Engineering review only',[
        'Use Handoff.md and Inspection.csv for sequence and rejection criteria.',
        'A completed traveller grants no operational or release authority.'])
    finish('Continuity.csv    /    Inspection.csv    /    Handoff.md')

def labels():
    start('Temporary work labels','Cut on the grid. Add the station serial before separating. Remove every label before closure.','Tray labels')
    text(12,37,'One copy per station. Keep the four CAP labels on the single key job only. A and B follow the cut schedule.',10,'B',B)
    entries=list(stock.values())
    assert len(entries)==133
    for j,r in enumerate(entries):
        x=12+49.5*(j%8)
        y=42+13.5*(j//8)
        row=r['ID']
        iscap=r['Source']=='Station key'
        rect(x,y,49.5,13.5,T if iscap else P if j//8%2==0 else W,'#8CA5AC',.13)
        text(x+1.5,y+4.5,row,10.4,'MB',O if iscap else I,span=11.5)
        text(x+14.2,y+4.5,'CAP' if iscap else r['Piece'],9.3,'MB',B,span=22.)
        text(x+47.8,y+4.5,r['AWG']+colorcode[r['Color']],9.1,'MB',G,'r')
        def short(k):
            return r[k].replace('Power.','P/').replace('Control.','C/')
        text(x+1.5,y+8.3,'A '+short('A'),8.1,'M',I,span=29.)
        text(x+1.5,y+12,'B '+short('B'),8.1,'M',I,span=29.)
        text(x+47.8,y+8.3,r['Installed_mm'],8.2,'MB',I,'r')
        text(x+47.8,y+12,'S ______',8.1,'M',G,'r')
    text(265,264,'P/ Power    C/ Control    S station serial',9.2,'MB',B)
    text(265,270,'Use as tray tags only. Keep away from hot or bare ends.',9.2,'R',G)
    finish('Blanks.csv    /    HL10–13')

def document(write=False):
    opening()
    baseboard()
    route_plan()
    former()
    copper()
    plastics()
    fills()
    faces()
    heat()
    for a,b in ((1,34),(35,67),(68,99),(100,129)):
        traveller(a,b)
    power()
    control()
    inspect()
    labels()
    assert n==TOT
    c.save()
    doc=BUF.getvalue()
    if write:
        OUT.write_bytes(doc)
    assert doc==OUT.read_bytes()
    print(n,'A3 plates,',len(doc),'bytes SHA256',sha256(doc).hexdigest())

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--write'])
    document(bool(sys.argv[1:]))
