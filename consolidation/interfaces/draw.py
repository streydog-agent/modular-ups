#!/usr/bin/python3
"""I1 service-facing views and partition index. Dimensions in mm."""
from catalog import *
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor as color
c=canvas.Canvas(str(D/'Interfaces.pdf'),pagesize=(1080,720),invariant=True)
c.setTitle('I1   /   Communication and disconnect interfaces   /   HOLD')
navy='#122c42';blue='#176888';teal='#006e62';green='#e0f2ed';gray='#486175';red='#923522';pink='#feece4';light='#e9f1f7';white='#ffffff'
def box(x,y,w,h,fill=white,stroke=navy):
    c.setStrokeColor(color(stroke));c.setFillColor(color(fill));c.rect(x,y,w,h,stroke=1,fill=1)
def txt(x,y,t,z=12,col=navy,b=False,center=False):
    c.setFillColor(color(col));c.setFont('Helvetica-Bold' if b else 'Helvetica',z)
    (c.drawCentredString if center else c.drawString)(x,y,t)
def center(x,y,t,z=12,col=navy,b=False):txt(x,y,t,z,col,b,True)
def line(x,y,u,v,col=gray):
    c.setStrokeColor(color(col));c.line(x,y,u,v)
def dot(x,y,col=teal,r=4):
    c.setFillColor(color(col));c.circle(x,y,r,stroke=0,fill=1)
def dim(x,y,w,text):
    line(x,y,x+w,y)
    for a in (x,x+w):line(a,y-5,a,y+5)
    center(x+w/2,y+6,text,11,blue,True)
def header(no,title,subtitle):
    txt(38,677,'INTERFACES     /     I1     /     OFFLINE REVIEW',12,teal,True)
    txt(38,636,title,27,navy,True);txt(38,612,subtitle,13,gray)
    line(38,595,1042,595)
    line(38,52,1042,52)
    txt(38,27,'HOLD     /     NO FABRICATION, TEST, POWER OR RELEASE',12,red,True)
    txt(656,27,'All dimensions in mm. Do not scale.',12,gray);txt(985,27,'0%d   /   04'%no,12,teal,True)
def note(x,y,title,lines,shade=teal):
    txt(x,y,title,14,shade,True)
    for j,t in enumerate(lines):txt(x,y-20*(j+1),t,12)
def pipeline(y,label,fields):
    txt(38,y+17,label,12,teal,True)
    for i,data in enumerate(fields):
        x=171+175*i
        if i:line(x-19,y+20,x,y+20)
        name,caption=data
        box(x,y,156,44,pink if 'OPEN' in caption else light,gray)
        center(x+78,y+26,name,12,navy,True)
        center(x+78,y+9,caption,10,gray)
header(1,'System isolation and metering','Map of functions and return domains. Each line shows a separate path. Numbered pins and unswitched tees are in Pins and Bindings.')
pipeline(500,'BATTERY', [('Fused posts','signed zero on P and N'),('K8101 + backup','two poles each'),('R8400','all local loads counted'),('M04','JP401   OPEN'),('Power + Control','Q_ISO drive   OPEN')])
pipeline(426,'SOURCE', [('J553 / R502','OUT_AN to OUT_K'),('Local pair + K501','LOC enable   OPEN'),('F501 + F1101','both branch ends'),('Tee pair','TAP enable   OPEN'),('P1 / P2','PGND via K_R only')])
pipeline(352,'HEAD', [('J106 + F2101','R2101 sum shunt'),('BUS48','six separate can fuses'),('R2102 + K2101','both poles / monitors'),('F2401 + K2401','independent break'),('Fast A then B','both enables   OPEN')])
pipeline(278,'APPLIANCE', [('K2402 + R2401','parallel K2403'),('J401 / NTS','operational NC remote'),('K1 then K2','open both conductors'),('Limiter + meter','separate monitor power'),('Guarded outlet','FG / PE local only')])
pipeline(204,'HOUSEKEEPING', [('BUS48 / F2501','K2501 + R2501'),('U2501 isolator','R2504   OPEN'),('OR + cold key','separate service fuse'),('P3 / P4','AUX12 and AUX_R'),('Isolated tees','no shield returns')])
note(38,154,'Independent restraints',['Trip either lane on stale, lost, ambiguous or displaced proof.','Discharge each isolated store. Keep both seats trapped on bias loss.'])
note(570,154,'Physical implementation still open',['Only the S05 carrier adds routed copper here. RFQ blocks require','independent review of clearance, ratings, timing and actual contacts.'],red)
c.showPage()
header(2,'S05   /   retained supply carrier','KiCad origin at (100, 50). Top view uses u right, v down. Rear is a horizontal mirror. The 12 mm exclusion applies on both copper layers.')
for k,x in enumerate((58,571)):
    top=528;scale=7.4
    txt(x,565,('COMPONENT VIEW','REAR WIRE VIEW')[k],13,teal,True)
    dim(x,536,60*scale,'60')
    box(x,top-42*scale,60*scale,42*scale,light)
    box(x+24*scale,top-42*scale,12*scale,42*scale,green,teal)
    center(x+30*scale,top-18*scale,'12',14,teal,True)
    center(x+30*scale,top-21*scale,'KEEP CLEAR',10,teal,True)
    for p in read('consolidation/interfaces/Carrier/Pads.csv'):
        r=p['Ref'];u=float(p['u_mm']);v=float(p['v_mm']);x1=x+(60-u if k else u)*scale;y=top-v*scale
        if r=='U2501':
            dot(x1,y,teal,7);center(x1,y-3,p['Pin'],9,white,True)
        if r.startswith('J'):
            box(x1-11.84,y-22.2,23.68,44.4,pink if u<20 else green)
            center(x1,y-35,r,10,navy,True);center(x1,y-3,{'11.0':'48+','17.0':'48-','43.0':'12-','49.0':'12+'}[str(u)],10)
        if r=='R2504':dot(x1,y,red,4)
    center(x+30*scale,top-38*scale,'42 high   /   R2504 open',12,red,True)
note(58,180,'Back lands 3.2 x 6.0, no paste',['Top u = 11, 17, 43, 49. All v = 6. Pin 1 at (4.6, 13.38).','Separate 48 and 12 V pairs. Jacket OD 2.0, R6.5 assumption.','Rear tails end at Y43, Z93.5. Grips and continuation unresolved.'])
note(571,180,'Controller coordinates',['X = -70.5 + u, Z = 86 - v. Board underside at Y32.25.','66 x 2 x 16 PEEK bridge and central 8 x 3.5 x 16 web.','Film 0.25. No copper or vias under web. Wall bonds unqualified.'])
c.showPage()
header(3,'S18   /   front clock termination','Viewed from component side and from the opposite face. Rear view is an orientation check only. All nine joints move to the front.')
for j,x in enumerate((45,562)):
    top=514;s=6.0
    txt(x,565,('FRONT     /     u INCREASES RIGHT','MIRROR     /     u INCREASES LEFT')[j],13,teal,True)
    dim(x,top+9,77*s,'77')
    box(x,top-40*s,77*s,40*s,light)
    for q in read('studies/head-choice/Leads.csv'):
        u=float(q['Mirrored_u' if j else 'Face_u']);v=float(q['Face_v'])
        px=x+s*u;py=top-s*v
        box(px-4.8,py-9,9.6,18,green,teal)
        tag=q['Pin']+'   '+q['Net']
        txt(px+11 if u<38 else px-85,py-3,tag,10,navy,True)
    for ref,u,v in [('J3801',72,31),('J3804',5,26),('J3805',66.3,2)]:
        center(x+s*(77-u if j else u),top-s*v,ref,11,blue,True)
    center(x+38.5*s,top-36*s,'40 high   /   4 pitch   /   lands 1.6 x 3.0',12,teal,True)
note(45,233,'Alternative A   /   reject installed rear',['0.7 wire holes behind laminate. 0.10 rear gap.','Solder and crimp allowances fail even before insulation.','J3805 u = 65.0 installed, 66.3 on the proposed front.','Keep receiver pins and 120 ohm termination unchanged.'],red)
note(562,233,'Alternative B   /   front study only',['Pocket 42 x 79, origin (-52, 45), depth 1.6. Floor stock 2.4.','X = -51 + v, Y = 46 + u, Z = 10.7 at copper datum.','J3801 goes to first source. J3804 goes to J2205. J3805 to CLK5.','Side inserts and wire grips have no proven tolerance margin.'])
c.showPage()
header(4,'Common guarded inverter face','Looking from the head toward the closed module, +Y to the right and +Z up. Module plane X = 0, installed X = -80. No cavity release.')
for i,x in enumerate((50,560)):
    s=3;top=553
    txt(x,565,('INVERTER FACE','HEAD MATE   /   MIRROR')[i],13,teal,True)
    box(x,top-264,462,264,light)
    for mid,w,h,label in [(42,18,38,'A'),(80,48,48,'SHUTTER'),(118,18,38,'B')]:
        u=154-mid if i else mid
        box(x+(u-w/2)*s,top-(88-48+h/2)*s,w*s,h*s,green if mid==80 else white,teal)
        center(x+u*s,top-120,label,12,teal,True)
        center(x+u*s,top-137,str(w)+' x '+str(h),10)
        center(x+u*s,top-215,'Y '+str(mid),11,gray)
    center(x+231,top-247,'Z48 centerline    /    schematic crop of mating region',11)
for y,name,dc,body,ac,sec in [(227,'Compact',26,210,64,'133 x 91'),(161,'Expansion',40,400,80,'200 x 109')]:
    txt(50,y+15,name,12,teal,True);start=145
    for n,cap,fill in [(ac,'AC',light),(body,'BODY',white),(dc,'DC',green)]:
        box(start,y,n*1.23,40,fill);center(start+.615*n,y+23,cap,10);center(start+.615*n,y+8,str(n),10);start+=n*1.23
    txt(805,y+14,'Total '+str(ac+body+dc)+' x '+sec,13,navy,True)
txt(50,118,'Four supports compact, six expansion. DC bay faces head. Guard all lugs, retain separate monitor pair and monitor both latch seats.',12)
txt(50,92,'J406 remains shuttered with a two-channel blank on compact. Expansion requires the separate 14-can pod. No AC, FG or PE on the chain.',12,red,True)
c.showPage();c.save()
