"""Typeset the adjudication, underlying calculations and independent reports."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as C
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
import csv,os,math,subprocess
def rows(f):return list(csv.DictReader(open(f)))
os.chdir(Path(__file__).resolve().parents[1])
Path('build').mkdir(exist_ok=True)
for key,name in [('r','open-sans/OpenSans-Regular'),('b','open-sans/OpenSans-Bold'),('h','open-sans/OpenSans-ExtraBold'),('m','dejavu/DejaVuSansMono')]:
    fm.registerFont(TTFont(key,'/usr/share/fonts/truetype/'+name+'.ttf'))
ink='#102F42';teal='#006D70';body='#314D5C';red='#9B351E';lite='#E7F3F2';rose='#FCEBE3';line='#C0D0D5';white='#FFFFFF';gray='#F2F6F7';sun='#E68D39'
W=1120;H=800
c=Canvas('L31_Review.pdf',pagesize=(W,H),pageCompression=1)
c.setTitle('L3.1   /   Design implementation and verification')
c.setAuthor('L3.1 • Engineering study')
def rect(x,y,w,h,col):
    c.setFillColor(C(col));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def ln(x,y,a,b,col=line,t=.8):
    c.setStrokeColor(C(col));c.setLineWidth(t);c.line(x,H-y,a,H-b)
def txt(x,y,t,s=13,f='r',color=ink,right=False):
    c.setFont(f,s);c.setFillColor(C(color));(c.drawRightString if right else c.drawString)(x,H-y,str(t))
def fit(x,y,t,w,s=15,f='b',col=ink):
    sz=min(s,s*w/max(1,fm.stringWidth(t,f,s)));txt(x,y,t,sz,f,col)
def para(x,y,w,t,s=13,l=18.5,col=body,f='r'):
    for seg in simpleSplit(t,f,s,w):
        if fm.stringWidth(seg,f,s)>w+.5:fit(x,y,seg,w,s,f,col)
        else:txt(x,y,seg,s,f,col)
        y+=l
    return y
def block(x,y,w,h,t,s=13.2,col=body):
    while True:
        n=len(simpleSplit(t,'r',s,w))
        if n*1.36*s<=h:break
        s-=.25
    if s<10:print('Check text size',s,t[:22])
    return para(x,y+s,w,t,s,s*1.36,col)
def tag(x,y,t,col=teal):
    txt(x,y,t,11,'b',col)
def art(n,x,y,w,h):
    fp='build/'+n+'.jpg'
    if not Path(fp).exists() or Path(fp).stat().st_mtime < Path("mechanical/review/"+n+".png").stat().st_mtime:
        subprocess.run(['convert','mechanical/review/'+n+'.png','-sampling-factor','4:4:4','-quality','94',fp],check=True)
    c.drawImage(fp,x,H-y-h,w,h,preserveAspectRatio=True,anchor='c')
def page(i,title,section):
    c.bookmarkPage('P'+str(i));c.addOutlineEntry(title,'P'+str(i))
    rect(0,0,10,H,ink);rect(0,0,10,116,teal)
    tag(42,35,'L3.1     /     MODULAR POWER     +     ENGINEERING REVIEW')
    txt(1078,35,section.upper()+'    /    '+str(i).zfill(2)+'   OF   08',11,'m',body,True)
    ln(42,48,1078,48);fit(42,91,title,1036,33,'h')
    ln(42,756,1078,756)
    txt(42,779,'L3.1    /    FREECAD 1.0    +    KICAD 9    /    DESIGN STUDY    /    EXTERNAL BATTERIES EXCLUDED',10,'b',body)
    txt(1078,779,'HOLD    /    NO FABRICATION OR POWER RELEASE',10,'b',red,True)
def note(y,t):
    rect(42,y,1036,61,lite);block(57,y+10,1002,44,t,13,ink)
def point(x,y,w,t,d,h=80):
    fit(x,y,t,w,17,'b')
    block(x,y+9,w,h,d,14)
def highlight(x,y,w,val,name):
    rect(x,y,w,74,lite)
    txt(x+14,y+34,val,24,'h',ink)
    txt(x+14,y+57,name,11,'b',teal)
def metric(row):
    for i,(v,t) in enumerate(row):highlight(42+i*261,570,253,v,t)
def slabs(y,arr,hh=108):
    for i,(title,cont) in enumerate(arr):point(42+i*527,y,507,title,cont,hh)
page(1,'One controller, a repeatable chain and two AC options','System')
block(42,114,1036,51,'The three-source kit stays under 20 L in CAD. The expansion interface keeps its 86 mm pitch, and the larger inverter now carries an extra capacitor bank. The review still blocks fabrication and powered tests.',15.4)
art('Exploded',42,173,1036,380)
metric([('19.835 L','Nominal 450 W kit outside volume'),('1–16 positions','One source type, one coded cap'),('3 variants','KiCad design, upgrade and fixture'),('0 W','Authorized appliance output')])
note(675,'Use the offline 3D viewer to switch inverters, change the source count, separate joints and inspect the tray or banks. Inverter figures describe equipment classes. Available power depends on installed sources, dynamic limits, heat and independent protection.')
c.showPage()
page(2,'The revised pack clears the cable crossing','Packing')
for i,(name,t) in enumerate([('Packed','01     /     CLOSED'),('Open','02     /     UPPER TRAY'),('Lower','03     /     LOWER ROW')]):
    art(name,42+350*i,127,336,282)
    tag(42+350*i,435,t)
slabs(475,[('314 × 282 × 224 mm outside','Three latched converters, a coded cap and the covered controller occupy the base. Four foot pockets per housing direct restraint loads away from the connectors. The removable upper tray carries the inverter and three pairs of guarded clamps.'),('Three independently supported harnesses','The red coil changes height in the opposite direction. Clearance between checked sections of a single cable rose from −2.853 to +0.749 mm. A 6.65 mm jacket with ±0.15 mm path error leaves 0.299 mm. Five columns locate each shelf.')],130)
note(675,'Control total loaded dimensions, including buckles and webbing, to 314.6 × 282.6 × 224.6 mm or less. This proposed gauge gives 19.968 L, only 32 mL below the target. At +0.8 mm on every dimension the box exceeds 20 L. Require an inert packing trial.')
c.showPage()
page(3,'Both inverters fit the same controller','Configuration')
art('Deployed',42,112,493,444)
art('Large',563,120,515,210)
art('Expansion',563,358,515,112)
tag(42,582,'COMPACT     /     664 mm DRY ROW')
block(42,593,486,72,'The separate reach model uses three 166 × 130 mm dummy footprints with 200 mm-high targets. All six cables reach the proposed positions together at their packed lengths.',13.5)
tag(563,495,'UPGRADE     /     884 mm DRY ROW')
block(563,509,514,82,'The larger module replaces the compact one. A rear bay holds fourteen additional cans. The revised 520 × 282 × 109 mm assembly needs separate transport.',14)
tag(563,607,'EXPANSION     /     1,830 mm AT FOURTEEN STATIONS')
block(563,619,515,47,'The installed row is 106 + 86N mm plus the selected inverter width. Allow extra space for guards, exhaust, cables and service.',13)
note(675,'The left view shows leads disconnected on a bench. The separate L31_Reach model targets specific elevated positions. Real pack shape, terminal access, hazardous gas separation and dry AC clearances remain open. Only isolated, discharged reconfiguration is in scope.')
c.showPage()
page(4,'The source dock now guides before the shroud enters','Interfaces')
art('Dock',42,123,536,350)
point(605,149,469,'How the faces align','Two tapered guides enter at 3.25 mm remaining travel. The straight lands enter at 1.75 mm, ahead of the plug nose at 1.50 mm. The parked bar now clears the receiver.',100)
point(605,288,469,'What the motion test covers','The joint cleared all 80 sampled poses with prescribed recentering. At a rigid ±1.10 mm offset the guides still interfere. Validate real float, insertion force, wear and positive rejection with a fully wired sample.',114)
tag(605,443,'50 ADDITIONAL NOMINAL APPROACH POSES CHECKED')
slabs(521,[('A fixture for two stations','The inert 332 × 218 × 120 mm digital coupon includes two sources, a coded end and covers. Its spreadsheet opens the joint for inspection. The 128-position schedule distinguishes the coded cap from the full plug.'),('Recovery after a fault','Use a separate carrier for an isolated, detached unit with both faces guarded. The optional 126 × 198 × 130 mm concept adds 3.243 L outside the normal kit. Inspect contacting faces at 80 cycles and retire by 100, including cover use.')],125)
note(675,'A 25 mm gauge clears the open jaw in the motion study. The flex path still changes by about 6.47 mm. A closed keeper and axial brake reserve space for locking. Validate full travel and sensing on a real clamp before accepting any attachment.')
c.showPage()
page(5,'Extra energy storage travels with the larger inverter','Electrical fit')
art('Banks',42,121,559,315)
tag(42,460,'CUTAWAY     /     CONTROLLER BANK AND UPGRADE POD')
point(42,505,544,'A real component replaces the generic bank','The 80 V Nichicon LLS1K682MELB trial part needs up to 31.5 mm in diameter and 52 mm of body length. Six horizontal cans fit a notched carrier in the head. Fourteen upright cans fit behind the larger inverter. The drawing omits shielding and support volumes for visibility.',135)
rect(615,122,463,523,gray)
tag(635,151,'CAPACITANCE     /     mF')
for x,t in [(634,'Parameter'),(862,'Compact'),(973,'Upgrade')]:txt(x,188,t,13,'b')
for i,(param,v1,v2) in enumerate([('Cans', '6','6 + 14'),('Nominal','40.8','136'),('Initial low','32.64','108.8'),('Initial high','48.96','163.2'),('Proposed total','32–50','120–160')]):
    y=225+37*i;ln(634,y-23,1059,y-23)
    txt(634,y,param,13);txt(862,y,v1,13,'b',teal);txt(973,y,v2,13,'b',teal)
point(635,433,410,'A new interface needs review','J405 supplies the AC monitor before J401 closes. J406 is the separate, protected bank connection. The compact configuration requires a proven blank. Cold isolation, segment discharge, connector mapping, thermal protection and assembly identity all need independent validation.',182)
note(675,'The compact bank departs from the original 120–180 mF requirement. Apply the proposed windows to total effective storage, including distributed capacitance. Part tolerances alone can disqualify an upgrade bank. The 180 mF reachable startup limit is separate.')
c.showPage()
page(6,'A longer control delay can push the bus below 46 V','Simulation')
tag(42,128,'LOWEST BUS VOLTAGE    /    48 PHASES PER POINT    /    COMPACT BANK AT 32 mF')
sx=lambda ms:92+(ms-1)*63
sy=lambda v:525-(v-44)*95
for v in range(44,49):
    y=sy(v);txt(77,y+5,str(v),12,'m',body,True);ln(92,y,676,y,red if v==46 else line,1.4 if v==46 else .7)
for ms in (1,3,5,10):txt(sx(ms)-6,548,str(ms),12,'m',ink)
for load,col in [(100,teal),(200,'#2266A2'),(300,red)]:
    vals=[(sx(float(t['Delay ms'])),sy(float(t['Worst V']))) for t in rows('analysis/Steps.csv') if t['Bank']=='Compact' and float(t['mF'])==32 and int(t['AC W'])==load]
    assert len(vals)==4
    for p,q in zip(vals,vals[1:]):ln(*p,*q,col,2.7)
    for x,y in vals:
        c.setFillColor(C(col));c.circle(x,H-y,4.7,stroke=0,fill=1)
    txt(x+11,y+4,str(load)+' W',11.5,'b',col)
txt(92,577,'Response delay (ms)',13,'b',ink)
block(42,598,672,65,'Source capacity 563.904 W after the selected delay. Initial voltage 47.52 V. The calculation uses an unbuffered 60 Hz load and a loss estimate for the capacitor bank. Lines connect simulated cases.',13)
point(749,157,329,'300 W has little margin','At 3 ms the worst phase reaches 46.081 V. At 5 ms, 19 of 48 phases drop below 46 V. Keep 200 W as a candidate for validation. Even that case fails at 10 ms.',146)
point(749,327,329,'Check the 1,500 W option','With 120 mF at 3 ms, 20 of 48 phases fall short. At 48.48 V mean the calculated ripple can reach 48.918 V and cross brake pickup.',129)
point(749,498,329,'Rejection can be faster','From 48.9 V to 49.8 V, the 32 mF bank has only 1.42 J. At 2,944 W residual, this gives 483 µs before other losses of margin.',129)
note(675,'These are conditional screens. Further testing must bound total latency, the installed waveform, phase, surge, cutoff, residual power and temperatures. A passing sample cannot establish a safe output. See analysis/Steps.csv, Ripple.csv and Rejection.csv.')
c.showPage()
page(7,'Three KiCad designs share one source circuit','Safety and control')
for j,(name,desc) in enumerate([('Battery_L31','Compact  /  keyed blank'),('Upgrade_L31','Larger inverter  /  bank pod'),('Instrument_L31','Isolated fixture  /  inhibited')]):
    row=next(r for r in rows('electrical/verification/interfaces.csv') if r['KiCad project']==name)
    x=42+349*j
    rect(x,117,338,112,lite)
    txt(x+14,148,name,19,'h')
    txt(x+14,175,desc,13.2,'b',teal)
    txt(x+14,205,row['References']+' references     /     '+row['DNP']+' omitted     /     ERC clear',12.6,'r',body)
slabs(275,[('Two stop channels','Separate hardwired paths reach the two RUN transmitters, DC interruptions and AC permissions. Shared diagnostics remain. CAN bias now has branch protection. Prove trip timing, mirror integrity, alternate returns and common failures.'),('Proof before release','Loss of a sensor, stale data, a missing key or an uncertain discharge keeps the chain locked. A second set of continuity tests challenges a contaminated clamp. The model rejects the 20 kΩ leakage example that the original challenge accepted.')],134)
slabs(452,[('A second review changed the circuit','The first revision omitted direct pod status and loaded the bus with all measurement dividers. The revised J406 includes an auxiliary pair, status pair and separate trip pair beside DC. Each remote can has a direct proof requirement. Mechanical contact fit remains open.'),('Higher resistance saves current but costs speed','Moving each tap divider from 200 kΩ to 2 MΩ cuts the modeled 16-station load from 5.42 mA to 0.54 mA. Permanent bleeds raise the upgrade total to 0.672 mA. Only 328 µA remain for other loads. A 100 pF node can consume the entire 10 µs protection budget. Recheck leakage and timing together.')],163)
note(675,'ERC and exported netlists check logical connections. The separate KiCad space study contains drawing geometry only. Of 203 selected references, 152 have trial boxes and 51 lack space allocations. Native projects remain excluded from board transfer.')
c.showPage()
page(8,'What the next design gate requires','Disposition')
tag(42,127,'POWER SCHEDULING     /     91 SOURCE ORDERS')
for j,(n,title,col) in enumerate([(87,'Initially reach 1,500 W',teal),(20,'Recover after every single omission',ink),(6,'Retain capacity at old survivor commands',red)]):
    yy=158+j*74
    txt(42,yy+13,str(n),18,'h',col)
    txt(93,yy+11,title,13.8,'b')
    rect(93,yy+24,418,11,gray);rect(93,yy+24,418*n/91,11,col)
block(42,386,486,112,'Twelve 24 V and two 12 V examples at 0.40 mΩ per head and segment. In all 1,274 adverse overlaps the path can exceed 200 mV if commands rise before the lost contribution decays. Lock out increases until decay is proved.',14)
point(42,535,485,'The enclosure still needs a thermal test','At 200 W per stage and 88% efficiency, the three-node model gives a 29 K middle-case rise with good spreading and 54 K in still air. Temperature probes now cover both head poles. Prove lag and shutdown under through-current.',120)
rect(558,119,520,531,gray)
tag(575,150,'RECONVENE AFTER THE FOLLOWING WORK')
for j,(title,content) in enumerate([
('01    /    Validate an inert pack','Use the actual cable, dividers, connectors, carrier and boots. Test closure, flex, post reach, guide forces, shock loads and the loaded gauge.'),
('02    /    Bound startup and shutdown','Select the isolated supplies and switching parts. Demonstrate total leakage and proof timing. Review every weld, fuse and separated energy store.'),
('03    /    Complete physical allocation','Resolve unplaced electronics, terminal routes, insulation spacing, control barriers, cooling and J406 signal separation. Recheck total volume after changes.'),
('04    /    Obtain independent release','All 38 Rev D tests and six additional L3 checks remain open. Agree the changed requirements and complete separate safety review before powered work.')]):
    point(575,187+j*116,481,title,content,91)
note(675,'Milestone 4 has review exports, BOMs, maps and calculations. Milestone 5 has offline tests, a digital dock coupon and an inspection plan. Physical qualification remains outstanding. See review/Actions.csv for owners, evidence and remaining obligations.')
c.showPage()
c.save()
