"""Typeset the adjudication, underlying calculations and independent reports."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor as C
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
import csv,os,math,subprocess
from collect import rows
os.chdir(Path(__file__).resolve().parents[1])
Path('build').mkdir(exist_ok=True)
for key,name in [('r','open-sans/OpenSans-Regular'),('b','open-sans/OpenSans-Bold'),('h','open-sans/OpenSans-ExtraBold'),('m','dejavu/DejaVuSansMono')]:
    fm.registerFont(TTFont(key,'/usr/share/fonts/truetype/'+name+'.ttf'))
ink='#102F42';teal='#006D70';body='#314D5C';red='#9B351E';lite='#E7F3F2';rose='#FCEBE3';line='#C0D0D5';white='#FFFFFF';gray='#F2F6F7';sun='#E68D39'
W=1120;H=800
c=Canvas('L3_TDR.pdf',pagesize=(W,H),pageCompression=1)
c.setTitle('L3.01   /   Preliminary technical design review')
c.setAuthor('L3 review chair · AI-assisted engineering study')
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
    if not Path(fp).exists():
        subprocess.run(['convert','../chain/review/'+n+'.png','-sampling-factor','4:4:4','-quality','94',fp],check=True)
    c.drawImage(fp,x,H-y-h,w,h,preserveAspectRatio=True,anchor='c')
def page(i,title,section):
    c.bookmarkPage('P'+str(i));c.addOutlineEntry(title,'P'+str(i))
    rect(0,0,10,H,ink);rect(0,0,10,116,teal)
    tag(42,35,'L3.01     /     TECHNICAL DESIGN REVIEW     +     PRELIMINARY')
    txt(1078,35,section.upper()+'    /    '+str(i).zfill(2)+'   OF   18',11,'m',body,True)
    ln(42,48,1078,48);fit(42,91,title,1036,33,'h')
    ln(42,756,1078,756)
    txt(42,779,'2607cd4    /    L3 MECHANICAL STUDY    +    REV D.01 ELECTRICAL REFERENCE    /    AI REVIEW',10,'b',body)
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
votes=rows('decisions/Votes.csv');findings=rows('decisions/Findings.csv');act=rows('decisions/Actions.csv')
assert len(votes)==18 and sum(r['Decision']=='HOLD' for r in votes)==15 and len(act)==15 and len(findings)==36
assert sum(r['Priority']=='P0' for r in findings)==25
page(1,'Keep the modular concept. Hold the design freeze.','Decision')
para(42,127,1025,'The chain and removable inverter are worth keeping. The 450 W case occupies 19.835 L in CAD, but the red leads intersect themselves inside it. The safety circuits and cooling paths also need verification.',16,22)
art('Exploded',42,181,1036,423)
for i,(v,t) in enumerate([('18 reviewers','Two independent AI roles per discipline'),('15 hold  /  3 conditional','Zero votes for an unconditional freeze'),('36 findings','25 P0 issues and 11 P1 issues'),('15 actions','All open, with proposed owners')]):
    highlight(42+261*i,622,253,v,t)
txt(42,730,'Proceed with analysis, CAD changes and inert mock-ups. Keep board transfer, energized testing and performance claims on hold.',14,'b',ink)
c.showPage()
page(2,'What the review changes','Chair disposition')
tag(42,128,'KEEP')
point(42,162,487,'One supervisor and a repeatable source','Retain the physical order of inverter, controller, 1–16 source positions and coded end cap. The location of each dock can change. Its power role and safety requirements remain distinct.',97)
point(42,295,487,'A dedicated inverter dock with power off','Use one inverter at a time. Both inverter alternatives share three mechanical mating datums. No connector family, protection circuit or 1,500 W operating point has been qualified.',103)
point(42,429,487,'The 20 L target for the compact kit','Retain the target for the 450 W assembly, including all leads, guards, protective covers and carry hardware. The larger module spans 520 mm, longer than the 516.9 mm diagonal of the Jackery comparison box. Separate upgrade transport needs explicit acceptance.',135)
tag(572,128,'CHANGE BEFORE COMMITMENT',red)
point(572,162,506,'Reopen the packing claim','The earlier zero-overlap result only covered distinct CAD features. A new check of separate sections of the same cable fails. Fix the route and the contact load paths before accepting the packed envelope.',103)
point(572,295,506,'Set the service and accessory scope','Adopt cold service as a proposed restriction. V25, V26, V31 and V38 still inherit live-exchange expectations. Keep S03 locked out pending redesign or approved removal. S05 and the limiter still need isolated power.',105)
point(572,429,506,'Replace nameplate claims with conditional limits','Limit output by available sources, protection, cooling and transient response. Check both watts and volt-amperes. The example three-source 300 W setting can miss recovery. Treat it as a hypothesis for validation.',115)
ln(42,575,1078,575)
tag(42,603,'WHAT WAS TESTED')
block(42,616,1025,98,'Two original KiCad projects passed repeat ERC and net checks. Thirteen numerical tests passed. The 50 aligned joint poses and both inverter checks passed. With a hypothetical ±1.10 mm shift, the dock latch interfered before the guides engaged in both directions. See Dock offset in the register. No hardware was tested. The 38 inherited tests and six L3 checks remain open.',14)
c.showPage()

page(3,'The case is under 20 L in CAD. The red leads cross themselves.','Packing   /   A02–A05')
art('Open',42,109,490,278)
tag(42,410,'PACKED STUDY     /     314 × 282 × 224 mm')
point(42,443,484,'The margin under 20 L is just 165 mL','With unchanged clearances, each source can grow by less than 0.872 mm along the row. Adding 1 mm per source takes the case to 20.024 L. The divider ledges support only 0.2 mm per edge with ±2 mm lateral play.',112)
point(42,575,484,'Restrain the housings directly','The front stops touch the source interfaces. The inverter seat targets can reach the rim 3 mm before the carrier. Add recessed stops and captive dividers, then repeat the volume check with all guards and boots.',92)
rect(550,115,528,260,gray)
tag(566,143,'LOCAL SPACING     /     6.5 mm ASSUMED JACKET DIAMETER')
def sections(cx,y,sep,col,label,val):
    r=46
    for x in (cx-sep*r/6.5,cx+sep*r/6.5):
        c.saveState()
        c.setFillColor(C(col));c.setFillAlpha(.30);c.setStrokeColor(C(col));c.setLineWidth(1.5)
        c.circle(x,H-y,r,fill=1,stroke=1)
        c.restoreState()
        ln(x-3,y,x+3,y,col,1.2);ln(x,y-3,x,y+3,col,1.2)
    c.setFillColor(C(col));c.setFont('b',17);c.drawCentredString(cx,H-y-77,val)
    c.setFillColor(C(ink));c.setFont('b',11);c.drawCentredString(cx,H-y-100,label)
sections(681,221,3.647,red,'ORIGINAL    /    RED LEAD','2.853 mm overlap')
sections(941,221,7.249,teal,'TRIAL    /    RED LEAD','0.749 mm gap')
txt(566,355,'Schematic spacing of the closest checked sections in each route.',11,'r',body)
point(550,410,522,'Why the original check missed it','The model checked pairs of separate objects. Each red lead crossed itself. CON2 sampled a 2.60 mm interference. A FreeCAD minimum-distance check between the entry and late turn found 3.647 mm between centerlines and 113.49 mm³ of shared jacket volume per lead.',122)
point(550,555,522,'A promising route to test','Reversing the rise of the red coil in a test copy gave 0.749 mm minimum sampled-section clearance. Its modeled length changed from 495.67 to 494.64 mm. No collisions appeared among 1,151 distinct-object candidates. The original study files are unchanged.',112)
note(681,'Withdraw the previous packed-fit conclusion. Check the real jacket, bend limits, springback, lid closure and simultaneous reach on inert packs. Supporting data appear in the Cable crossing and Coil option sheets and in decisions/Coil_option_fit.txt.')
c.showPage()
page(4,'Set output from the installed batteries and load step','Power limits   /   A09 + A13')
tag(42,126,'THREE SOURCES    /    EXAMPLE WITH THREE 24 V PACKS')
point(42,158,496,'The steady 300 W setting can miss recovery','An ideal 180 mF bank needs 12.794 J to return from 46 V to 47.52 V. At the 563.904 W input floor, subtract 100 W plus AC power divided by 0.8. The 300 W load leaves 88.904 W to recharge the bank.',113)
rect(42,280,501,154,gray)
for iy,(v,b) in enumerate([(200,59.81),(300,143.90)]):
    y=314+iy*49
    txt(55,y+15,str(v)+' W',13,'b',ink)
    rect(123,y,b*2.15,22,teal if not iy else red)
    txt(130+b*2.15,y+16,'%0.1f ms'%b,13,'b',ink)
ln(338,303,338,399,ink,1.2)
txt(338,420,'100 ms limit',11,'b',ink,True)
point(42,473,500,'The 200 W case is a test candidate','These ideal recharge times assume immediate available power at the stated bounds. A smaller dip or stronger sources could change the conclusion. Verify worst phase, delay, capacitance and load dynamics at every tap.',104)
point(42,605,500,'There is no 450 W limiter step','The current sequence jumps from 300 to 600 W. Changing the inverter alone cannot add the missing step. Require a separate hardware limit and verification.',79)
ln(559,115,559,657)
tag(581,126,'FUTURE INVERTER    /    1,500 W SENSITIVITY')
point(581,158,491,'Source order changes loss coverage','The calculation places two 12 V packs among twelve 24 V packs in all 91 orders. Each trial uses 0.40 mΩ for the head and each paired segment, equal current commands and the stated voltage intervals.',110)
x=581
for n,color in [(20,teal),(67,'#C46A2B'),(4,red)]:
    rect(x,274,493*n/91,39,color)
    x+=493*n/91
for i,(n,col,meaning) in enumerate([(20,teal,'retain 1,500 W after every single omission'),(67,'#AD551A','reach 1,500 W initially and lose it in ≥1 case'),(4,red,'fall short before any omission')]):
    txt(582,343+29*i,str(n),16,'h',col)
    txt(623,343+29*i,meaning,13.7,'r',ink)
point(581,453,492,'This is a count of cases','It does not predict field reliability. The test covers steady operation with a battery absent. It gives no assurance of safe or uninterrupted transfer. Each remaining segment still carries through-current.',104)
point(581,575,492,'Mixed limits can remove the last usable step','With 24, 24 and 12 V packs limited to 10, 8 and 6 A, useful AC falls from 194.89 W to 44.51 or 76.61 W after either 24 V loss. The initial 100 W setting must then drop to zero.',99)
note(681,'Keep output disabled. Recalculate each roster, order, aged path and source loss with uncertainty, rebound and stale commands included. See Chair checks, Source order and Power in the register. The 12 V accessory sockets are disabled in every example.')
c.showPage()
page(5,'Four protection questions to close before release','Safety   /   A06–A12')
for i,(head,num,subtitle,p1,p2) in enumerate([
('01    /    STOP AND BIAS','2 inputs, 1 visible stop net','Can one fault defeat both interruption paths?',
'STOP_A and STOP_B terminate at U2604 in D.01. STOP_N feeds U2605 and U2203. The functional symbols leave independence inside the devices unproved. CAN bias feeds also appear upstream of F8102 and F2502.',
'Trace two independent paths through final interruption. Bound every tap fault, open return and loss of control power. Require manual rearm.'),
('02    /    STORED ENERGY','18.57 V   /   31.0 J','How do we prove each segment is cold?',
'With only a nominal 330 Ω dump, a 180 mF head initially at 51 V retains this energy after 60 s. A local bleed deadline cannot authorize exchange. The present clamps can bypass a lock at the module.',
'Allocate protected sensing and interlocked grips. Require proof across every possible split including rebound, alternate feeds and dead controls.'),
('03    /    CONTINUITY','198.02 mV can pass','Can leakage conceal a broken sense wire?',
'At zero current, an assumed 20 kΩ bridge across an open sense input in parallel with 2 MΩ yields 198.02 mV at 10 µA. The model accepts that value. This is an illustrative two-fault case.',
'Bound contamination and leakage over life. Require distinct detection bands or independent continuity proof. Preserve fixture lockout.'),
('04    /    HEAT AND WEAR','1.10 K/W example limit','What removes heat from a middle source?',
'At 200 W and 88% stage efficiency, 27.27 W of heat consumes a 30 K rise at 1.10 K/W. A worn pole adding 0.40 mΩ at 57.92 A dissipates an extra 1.34 W while total rise is only 198.39 mV before uncertainty.',
'Map conduction, exhaust and independent trips at both poles. Protect through-current joints even when the local converter is off.')]):
    x=42+(i%2)*529;y=116+(i//2)*277
    rect(x,y,506,259,gray)
    tag(x+15,y+24,head)
    fit(x+15,y+61,num,469,24,'h')
    fit(x+15,y+88,subtitle,469,15.4)
    block(x+15,y+102,475,91,p1,13.4)
    block(x+15,y+193,475,61,p2,13.2,teal)
note(681,'These examples expose unverified assumptions. The electrical baseline is a functional reference. Repeat the review against L3 schematics, real parts, layout, measured limits and independently reviewed test plans. See findings SAF1, SAF2, PCB2, TH1 and TH2.')
c.showPage()

page(6,'What can proceed while the freeze is on hold','Review method')
tag(42,130,'HOW THE PANEL WORKED')
block(42,146,496,124,'Eighteen AI subagents reviewed one frozen package in nine pairs. Each had a distinct technical perspective, worked separately and was asked for two traceable findings plus evidence that could change the vote. They share a model family and cannot provide independent human signoff.',14.2)
tag(42,280,'HOW THE CHAIR RULED')
block(42,294,496,124,'One unresolved safety or fit issue can block commitment. The 25 P0 and 11 P1 findings include related observations. Actions A01–A14 group them by the change required. A15 preserves the inherited safety gate. All actions remain open. Ownership is proposed.',14.2)
tag(42,428,'WHAT THE THREE CONDITIONAL VOTES PERMIT')
block(42,445,496,104,'PWR1 and PWR2 support further dispatch and limiter analysis. MFG1 supports studying assembly order and inspection tooling. None supports freezing an interface, promising an output or proceeding to manufacture.',14.2)
tag(42,565,'WHEN TO RECONVENE')
block(42,583,496,89,'Return with a revised scope, toleranced CAD, a physical packing study, real part allocations, updated L3 schematics, bounded power and thermal estimates, and a reviewed closure plan for remaining qualification work.',13.9)
rect(566,115,512,536,gray)
tag(584,143,'PROPOSED SEQUENCE     /     EACH STAGE HAS ITS OWN GATE')
for i,(s,title,bodytext) in enumerate([
('A','Desk review and inert mock-ups','Settle cold service, 120 V scope, accessory lockout and upgrade transport. Rework reach, cable paths, inserts, interlocks and the board floorplan. Reconcile the L3 electrical changes.'),
('B','Parts and isolated fixtures','Obtain controlled drawings, termination and insulation evidence. Resolve the D.01 inhibit and safety questions. Any powered work first requires A15 and a separate authorized test plan.'),
('C','Subsystem evidence','Use simulation first. Establish the installed limit model, startup, interruption, recovery, faults, heat paths and independent trips before considering integrated operation.'),
('D','Integrated qualification','Cover each permitted configuration, source order, environment, wear state and loss. Record uncertainty, raw data and independent approval. Withhold claims outside verified bounds.')]):
    dy=164+i*120
    rect(584,dy,32,32,teal if i==0 else ink)
    txt(594,dy+23,s,15,'h',white)
    fit(630,dy+20,title,424,16,'b')
    block(630,dy+30,424,82,bodytext,13.3)
note(681,'Reading the findings • P0 blocks the affected decision now. P1 requires closure before the named later gate. Pages 7–15 give individual findings, evidence and recommendations. Pages 16–18 assign actions and define closure. The workbook has the complete tables.')
c.showPage()
mapping={z:r['ID'] for r in act for z in r['Findings'].split()}
for i in range(9):
    pair=votes[i*2:i*2+2]
    assert pair[0]['Discipline']==pair[1]['Discipline']
    page(i+7,pair[0]['Discipline'],'Panel   /   '+str(i+1)+' of 9')
    for j,v in enumerate(pair):
        x=42+j*527;w=509
        rect(x,112,w,39,ink)
        fit(x+12,137,v['Reviewer']+'   /   '+v['Lens'],370,14.1,'b',white)
        txt(x+w-12,137,v['Decision'],11.8,'h','#F9C49F' if v['Decision']=='HOLD' else '#97E7DB',True)
        block(x+4,158,w-10,49,v['Reason'],13.3,ink)
        records=[r for r in findings if r['Finding'].split('.')[0]==v['Reviewer']]
        assert len(records)==2
        for k,r in enumerate(records):
            y=218+225*k
            ln(x,y-4,x+w,y-4);col=red if r['Priority']=='P0' else teal
            txt(x+3,y+17,r['Priority'],12.8,'h',col)
            fit(x+34,y+17,r['Issue'],w-36,15.1,'b',ink)
            block(x+4,y+25,w-9,47,r['Consequence'],12.9,ink)
            block(x+4,y+75,w-9,63,r['Evidence'],12.25,body)
            block(x+4,y+140,w-9,56,r['Recommendation and closure'],12.6,teal)
            txt(x+4,y+211,r['Finding']+'     /     '+r['Trace'],10.6,'m',body)
            txt(x+w-5,y+211,'ACTION   '+mapping[r['Finding']],10.5,'b',teal,True)
        rect(x,669,w,75,lite)
        tag(x+11,687,'WHAT WOULD CHANGE THIS VOTE')
        block(x+11,693,w-22,46,v['Counterargument'],12.35,ink)
    c.showPage()
for i,t in enumerate(['Scope, case and source interface','Power paths, shutdown and PCB','Heat, operating limits and release']):
    page(16+i,t,'Action register   /   '+str(i+1)+' of 3')
    rect(42,113,1036,34,ink)
    for x,tx in [(53,'OPEN   /   PROPOSED LEAD'),(239,'REQUIRED CHANGE'),(514,'EXIT EVIDENCE'),(901,'FINDINGS AND TESTS')]:
        txt(x,135,tx,10.7,'b',white)
    for j,a in enumerate(act[i*5:i*5+5]):
        y=147+112*j
        if not j%2:rect(42,y,1036,112,gray)
        ln(42,y,1078,y)
        txt(53,y+24,a['ID'],15,'h',ink)
        txt(102,y+24,a['Priority'],12.5,'h',red if a['Priority']=='P0' else teal)
        fit(53,y+49,a['Lead'],169,13.7,'b')
        block(53,y+56,169,49,a['Hold point'],12.8,teal)
        block(239,y+10,260,96,a['Required change'],13.4,ink)
        block(514,y+10,370,96,a['Exit evidence'],13.1,body)
        block(901,y+10,166,46,a['Findings'],12.5,teal)
        block(901,y+59,166,47,a['Risk and tests'],12.2,body)
    ln(42,707,1078,707)
    txt(42,734,'Track work in the Actions sheet. Attach the evidence revision, record independent signoff and reopen the action if its assumptions change.',12.3,'b',ink)
    c.showPage()
c.save()
