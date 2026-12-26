"""Render BT01 from the proposal and branch-specific inspection records."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from operations import steps
from protocols import fixtures, tests
from verify import ROOT,HERE,digest,rows,STAGE,require

W,H=A4
INK='#102E43'
TEXT='#19394A'
SOFT='#466172'
SEA='#006D69'
BLUE='#225A82'
RED='#A1341A'
ORANGE='#FD9965'
WHITE='#FFFFFF'
PALE='#EDF4F6'
MINT='#E2F4EE'
PINK='#FCEDE6'
RULE='#C9D9DD'
L=36
WIDTH=W-2*L
for name,file in [('R','Sans'),('B','Sans-Bold'),('M','SansMono'),('C','SansCondensed-Bold')]:
    pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/dejavu/DejaVu'+file+'.ttf'))

book=HERE/'Bench.pdf'
c=Canvas(str(book),pagesize=A4,invariant=1,pageCompression=1)
c.setTitle('Compact UPS  /  BT01 • Assembly and verification review')
c.setAuthor('Modular UPS   /   Manufacturing and test')
def box(x,y,w,h,fill):
    c.setFillColor(HexColor(fill))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def line(x,y,u,v,color=RULE,weight=.7):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(weight)
    c.line(x,H-y,u,H-v)
def txt(x,y,s,n=10,font='R',color=TEXT,maxlen=None,align='L'):
    s=str(s)
    actual=pdfmetrics.stringWidth(s,font,n)
    if maxlen and actual>maxlen:
        n=n*maxlen/actual
        require(n>=7.1, 'small font '+s)
    c.setFont(font,n)
    c.setFillColor(HexColor(color))
    fn={'L':c.drawString,'R':c.drawRightString,'C':c.drawCentredString}[align]
    fn(x,H-y,s)
def para(x,y,s,w,n=10.5,d=15,color=TEXT,font='R'):
    part=''
    for word in s.split():
        test=(part+' '+word).strip()
        if pdfmetrics.stringWidth(test,font,n)>w and part:
            txt(x,y,part,n,font,color,w)
            y+=d
            part=word
        else:
            part=test
    txt(x,y,part,n,font,color,w)
    return y+d
def render(view,x,y,w,h):
    pic=ImageReader(str(ROOT/'compact-kit/views'/f'{view}.png'))
    a,b=pic.getSize()
    scale=min(w/a,h/b)
    a*=scale
    b*=scale
    c.drawImage(pic,x+(w-a)/2,H-y-h+(h-b)/2,a,b,mask='auto')
def start(fam,title,slug):
    page=c.getPageNumber()
    c.bookmarkPage(slug)
    c.addOutlineEntry(title,slug)
    box(0,0,W,33,INK)
    txt(L,21,'K01    /    BT01      +      '+fam.upper(),8.5,'B',WHITE)
    txt(W-L,21,'HOLD    /    NO PHYSICAL WORK',8.2,'B',ORANGE,align='R')
    txt(L,71,title,22,'C',INK,WIDTH)
    line(L,H-39,W-L,H-39)
    txt(L,H-22,'DESIGN REVIEW     /     0 UNITS     /     0 J     /     NO PROGRAMMING',8,'B',RED)
    txt(W-L,H-22,'BT01     /     %02d'%page,9,'M',INK,align='R')
def finish(y=0):
    require(y<805,'overflow page %s at %.2f'%(c.getPageNumber(),y))
    c.showPage()
def flow(x,y,w,words,colors=None,h=28):
    gap=14
    fw=(w-gap*(len(words)-1))/len(words)
    colors=colors or [SEA,INK,BLUE]
    for i,name in enumerate(words):
        a=x+i*(fw+gap)
        box(a,y,fw,h,colors[i%len(colors)])
        txt(a+fw/2,y+h/2+3,name,9,'B',WHITE,fw-8,'C')
        if i<len(words)-1:
            txt(a+fw+gap/2,y+h/2+3,'→',10,'B',SOFT,align='C')
def block(y,title,body):
    txt(L,y,title,12,'B',SEA)
    return para(L,y+18,body,WIDTH,10.6,15)+13

c.bookmarkPage('cover')
c.addOutlineEntry('Bench reference','cover')
box(0,0,W,H,INK)
txt(L,47,'MODULAR UPS      /      COMPACT K01',10,'B',WHITE)
txt(W-L,47,'BT01   •   DESIGN REVIEW',10,'B',ORANGE,align='R')
line(L,64,W-L,64,SOFT)
txt(L,128,'Assembly and',39,'B',WHITE)
txt(L,176,'verification',39,'B',WHITE)
txt(L,216,'Three two-board sources   /   Controller   /   Coded tail',14,'R',WHITE)
txt(L,239,'Removable 450 W class appliance   /   Six guarded leads',14,'R',WHITE)
render('Row',L,280,WIDTH,214)
txt(L,524,'01     RECEIVE & TRACE',10,'B',WHITE)
txt(227,524,'02     BUILD REVIEW',10,'B',WHITE)
txt(409,524,'03     TEST PLANS',10,'B',WHITE)
txt(L,548,'Gate map   pp 2-7',10,'R',WHITE)
txt(227,548,'20 sheets   pp 8-27',10,'R',WHITE)
txt(409,548,'45 cards   pp 28-50',10,'R',WHITE)
box(L,597,WIDTH,150,PINK)
txt(L+16,632,'HOLD   /   Zero units. Zero joules.',19,'C',RED)
para(L+16,660,'No purchasing, fabrication, assembly, hardware programming, connection, testing or energization is approved. These are review drawings and proposed acceptance criteria. Current hardware cannot enter service.',WIDTH-32,11.6,17)
txt(L,786,'R1    /    R0    /    S18 FRONT    /    I1    /    L3.2 TAIL    /    M01 + W01 + K01',9,'B',WHITE)
finish()

start('Orientation','Read the route before opening a bag','route')
y=block(109,'01   Select a single population',
        'Use Route.csv as the compact planning index. Start from the signed #74 file list and a matching independent decision per article. Today the route stops at the first physical decision. Review the rest on paper. A compact estimate never authorizes a replicated lot.')
for i,(gate,label,refs) in enumerate([
    ('G01-02','Nonconductive fit only','#58    •    No continuity'),
    ('G03-04','Each new lot and dry receipt','#25-26    •    A01-A03'),
    ('G05','Discrete passive coupons and isolated metrology','#26    •    T01-08'),
    ('G06','New non-switching protection article','#27    •    T09-14'),
    ('G07-08','Separate conversion and fault decisions','#28-29    •    T15-23'),
    ('G09','Replication review, then new lot gates','#30    •    T24'),
    ('G03-05','Independent compact builder starts at receipt','#77    •    A01-A20'),
    ('G10-11','Emulated chain, then controlled losses','#31-32    •    T25-34'),
    ('G12-14','Site, battery and separate appliance authority','#33    •    T35-39'),
    ('G15','Excluded expansion route only','#34    •    T40-41'),
    ('G16-17','Endurance and as-built review','#35, #77    •    T42-45')]):
    box(L,y,WIDTH,24,PINK if i==9 else (PALE if i%2==0 else WHITE))
    txt(L+6,y+16,gate,9,'B',RED if i==9 else SEA)
    txt(L+69,y+16,label,9.4,'R',INK,279)
    txt(W-L-6,y+16,refs,9,'B',INK,145,'R')
    y+=25
y=block(y+23,'02   Read drawings together',
        'SM and HD are manufacturing/source and controller Assembly.pdf. HW and CP are kit-hardware and custom-parts Drawings.pdf. Harness is harnesses/Harness.pdf. K01 is compact-kit/Assembly.pdf with ECN.csv overrides. PCBA lives under manufacturing/pcba. All dimensions are mm unless shown otherwise.')
y=block(y,'03   Reconcile every ID before capture',
        'Match the item and sample span strip to purchasing/Allocation.csv and harnesses/Connections.csv. Follow the full Receipt and Loom records. Diagram arrows show reading order only. A01-A20 use positions S01-S03. Substitute only the position prefix on repeated spans. Keep supplier and process inspections in their original revision.')
y=block(y,'04   Repeat on change',
        'The forms directory contains blank traveler and test records. Add the full stage-permissions forms. Repeat all affected gates for changes in lot, calibration, wiring, image, article, order, facility or fixture. See pp 51-53 for quarantine, worked checks and a field sheet.')
finish(y)

gate_data=rows(STAGE+'Evidence.csv')
for pi,(a,b) in enumerate(((0,6),(6,12),(12,17))):
    start('Fixture plans   /   %d of 3'%(pi+1),'G%02d-G%02d   Separate entry decisions'%(a+1,b),'gates%d'%pi)
    y=101
    for r,gate in zip(fixtures[a:b],gate_data[a:b]):
        txt(L,y,r['gate']+'    '+r['name'],12,'B',INK)
        txt(W-L,y,'#%d    /    '%r['issue']+gate['prerequisite'],8.5,'B',SEA,255,'R')
        flow(L,y+10,WIDTH,[r['stimulus'],r['article'],r['observer']])
        z=para(L,y+54,'Bounds required   /   '+r['required_bounds'],WIDTH,9.6,12)
        txt(L,z+3,'Witness   /   '+gate['independent_witness'],8.6,'B',SOFT,250)
        txt(W-L,z+3,r['bench'],8.3,'M',SOFT,259,'R')
        line(L,y+88,W-L,y+88)
        y+=109
    if pi==2:
        block(y,'All powered fixtures require a separate signed schematic',
              'Arrows show observation order only. Require independent guards, remote stop, backup isolation, a rated sink and continued locked monitoring. No wiring or port limits are approved. Fixtures.csv supplies the full population and adverse terms per gate.')
    else:
        txt(L,780,'Observation order only    /    Resolve every port limit on p 6 before considering any test.',9,'B',RED)
    finish()

start('Setup','Control the station and instrument domains','setup')
y=106
for head,body in [
    ('Dry preparation   /   TOOL-INS, TOOL-MECH, TOOL-CR',
     'Segregate unverified receipts. Use an ESD-controlled dry bench for discharged electronics, magnification, square Z0 bed, calibrated optical or coordinate gauge, plug and depth gauges, load cell, travel gauge, torque transducer and keyed crimp applicator. Fit independently supported fixtures. Know the emergency stop and exclusion line.'),
    ('Process controls   /   ASSY-PROC, WIRE-PROC, K-AD1 to K-AD4',
     'Verify lot and shelf life for solder, flux, wipes, wire sleeves, edge seals, structural adhesive, thermal film, primer, gaskets and approved locking compound. Log cure environment, surface preparation and witness coupons. Use guarded tooling, extraction, chemical protection, eye protection and applicable handling PPE.'),
    ('Hazardous work   /   independent laboratory only',
     'Before any later trial require trained staff, a safety observer, signed shock and arc assessment, rated PPE and barriers, ventilation, fire and spill response, locked access, remote trip, independent backup cut and a rescue plan. Remove jewelry. Keep loose metal and common service returns out. No solo work or reached-in adjustment.'),
    ('Meter setup   /   TEST-C, TEST-A, TEST-V, TEST-T, TEST-R',
     'Identify each reference, bath, Kelvin standard, isolated differential probe and current transfer. Verify calibration at use temperature, safe isolation under maximum common mode, transfer error, timing, bandwidth and sampling. Correct offsets before and after. No USB ground, earth clip or shield may bridge domains.'),
    ('Bounds   /   one Limit row per point, polarity and event',
     'Require signed voltage, current, slew, pulse, temperature, duration, leakage, dielectric, fault, containment and abort limits at the article. Add every reachable ½CV², ½LI², positive feed integral through backup arrest and arc or recovery term without cancellation. Assess I²t, L/R, SOA and DC breaking separately. Unknown energy blocks work.'),
    ('Capture   /   trace from pretrigger through isolation',
     'Use a common isolated timebase and independent physical onset. Preserve all channels through actual cessation and rebound. Require signed sample rate, alignment, bandwidth and anti-alias budgets. Compare each corrected interval ± expanded uncertainty U with the tighter applicable band. Reject clipped, stale or incomplete traces.')]:
    y=block(y,head,body)
finish(y)

start('Discharge and custody','D1   Stop, isolate and retain control','custody')
flow(L,101,WIDTH,['Trip both lanes','Verify real decay','Lock and reprove'])
y=158
for h,b in [
    ('1   First deviation ends the trial',
     'Use the facility’s independently protected stop. Withdraw both grants and prevent restart. Keep barriers closed and retain independent observation. Escalate a failed cut to the facility emergency plan. Do not touch, unplug, short a store, open a charged joint or attempt to rescue data by defeating an interlock.'),
    ('2   Prove the instruments and cuts',
     'Only the authorized team may use its guarded isolation procedure. Prove known-good references before and after. Remove the proof stimulus for final readings. Verify actual contact state with independent witnesses and currents. No relay command, dark screen, indication or elapsed time establishes discharge.'),
    ('3   Repeat every side, pole and trapped island',
     'Use Custody.csv and Segments.csv for each actual disconnect, separable pole, fuse and case reference. Include LV_IN, BOOST_IN, LV_FAST, LEG_H, HV_LOCAL and CAP_P separately, every tee, each can, auxiliary, appliance link, output and return. Verify no alternate feed from tools, PE, load or communications.'),
    ('4   Keep access blocked until signed proof',
     'At each battery force pole require |I| + U ≤10 mA continuously for ≥200 ms before and again after isolation. This threshold grants no right to unmate. Prove local |V| + U <0.5 V and no rebound over a separately approved interval. Require explicit limits on every other island. An attached battery is always live.'),
    ('5   Retain the failed condition',
     'Keep guards and keys in controlled custody on missing proof or lost monitoring. Keep the article isolated and the work area secured. Preserve the event record, actual hardware, configuration, photographs and original trace. Never defeat a lock to finish the check.'),
    ('R1   Reopen every affected decision',
     'Log diagnosis, owner, corrected revision and retest scope in Deviation.csv. The independent reviewer rechecks the parent gates, numerical limits, current calibration and all dependent evidence. Preserve failures beside the repeat. No automatic restart or promotion. R1 here denotes retest, separate from board revision.')]:
    y=block(y,h,b)
finish(y)

# Reading paths only. The diagrams carry no cavity or terminal manufacturing authority.
schemes={
'DNP':('INHIBITS    /    CHECK BOTH PADS ON EACH OPEN SITE',[
    ('Control R1 ×3','JP602   •   R535   •   R546','R8405   •   R8408'),
    ('Supervisor R0','R2627/28   •   R3120-23','R3220-23'),
    ('Carrier I1','R2504   •   negative logic','Preserve the break'),
    ('External','JP401 open   •   no starter','No accessories')]),
'JIG':('PAD ORDER    /    KICAD ABSOLUTE COORDINATES IN FIRMWARE/KIT',[
    ('U701   /   front','TP7301-05     +Y, 1.85 pitch','SWDIO CLK RST V G'),
    ('U2202   /   front','J2201.1-6     +X, 1.8 pitch','V DIO G CLK RST G'),
    ('U1802   /   rear','TP8310-13     mirror below','TMS TCK TDI TDO'),
    ('No drive','V senses target only','Isolated returns')]),
'LOOM':('FROM    /    TAG BOTH BREAKOUTS    /    TO',[
    ('Control J670.1','S01-B0001    V10_AUX','Power J570.1'),
    ('Head J106.P1','B0121    SRC_SUM','S01 J105A.P1'),
    ('S03 J105B.S7','B0235    HEALTH_F_B','Tail J107.S7'),
    ('Tail J107.S7','B0236    HEALTH_F_B','Tail J1302.1')]),
'JAW':('ONE POLARITY SHOWN    /    P AND N KEEP SEPARATE REFERENCES',[
    ('Force tooth','Red force fuse    CLP0','J101.1'),
    ('J before fuse','Two limiters    CLP2','J90004.2'),
    ('Isolated sense','K and V limited separately','J90004.1 / .3'),
    ('Insulated bead','TH and TL each protected','J90004.4 / .5')]),
'FRAME':('FRONT VIEW    /    A AT LOW X    /    B AT HIGH X',[
    ('J106   /   head B','Pilots before contact faces','S01   /   A'),
    ('S01   /   B','S02    •    independent feet','S03   /   A'),
    ('S03   /   B','Coded termination only','J107   /   tail A'),
    ('Unused A or B','Insulating transport mask','No permits')]),
'SHUNT':('KELVIN PAIRS    /    READ PHYSICAL FINGERS BEFORE SEATING',[
    ('R8400.2    X8502','W01    POST_KP','TP8401   +'),
    ('R8400.4    X8504','W02    POST_KN','TP8402   -'),
    ('R502.2     X8506','W03    OUT_KP','TP1203   +'),
    ('R502.4     X8508','W04    OUT_KN','TP1202   -')]),
'APL':('R580 SPLIT    /    REQUIRE TWO DIRECT VOLTAGE AND DISCHARGE PROOFS',[
    ('D503.2    J7823','HV_LOCAL    ceramics','R580.1'),
    ('R580.4','CAP_P    J7825 / J7827','C502.1   +'),
    ('C502.2   -','PGND','X73    Y142.5'),
    ('Spur open','HV_LOCAL loses bulk','CAP_P can stay live')]),
'LINK':('POWER EXIT    /    VERIFY EMBEDDED CURRENT CUTS',[
    ('J551     L551','M05    SW1','L501    T2'),
    ('J552     L552','M06    PGND','J563'),
    ('J553     L553','M03    OUT_AN','R502.1'),
    ('J554     L554','M07    PGND ends at cut','K90011.1')]),
'COOL':('AIR DIRECTION AND SENSOR COVERAGE    /    INDEPENDENT FLOW PROOF',[
    ('Top inlet   S13','B1401   at X9.5 Y17.5','Discharge +Y'),
    ('S10-12','14 × 3.6 × 9 channels','Check all exits'),
    ('U90146','X60 Y27 / Y44    Z102','U90147 veto'),
    ('Q502 / Q503','Four S26 tab seats','D503 / D504')]),
'BANK':('BANK 1 OF 6    /    PRESERVE INDIVIDUAL FUSE AND BLEEDS',[
    ('J106.P1','F2101 then R2101','BUS48'),
    ('BUS48','F2111    BK1-1 / BK1-2','C2101.1   +'),
    ('C2101.1','R2111 passive bleed','BUS_RET'),
    ('C2101.1','R2131 and K2111','BUS_RET')]),
'HEAD':('SUPERVISOR    /    COMMAND AND TERMINAL SIDES STAY SEPARATE',[
    ('HARD_A / HARD_B','R2627 and R2628 open','RUN_EN_A / B'),
    ('Lane A','R3120 and R3121 open','CUT_A / PERMIT_A'),
    ('Lane B','R3220 and R3221 open','CUT_B / PERMIT_B'),
    ('Additional breaks','R3122/23 and R3222/23','All held open')]),
'INV':('DOCK BOUNDARIES    /    NO AC THROUGH THE ROW',[
    ('J401','Two guarded DC poles','Independent cuts'),
    ('J404','12 isolated pairs','Permits and proof'),
    ('J405','Isolated monitor supply','Monitor only'),
    ('J406','Compact shutter','M3501 missing')])}

captions={
 'Station':('Source cutaway','Power upper deck','Control faces down','W01 formed links','Inspect before S04'),
 'Control':('Head cutaway','Bank at the rear','Supervisor above','S18 floor pocket','Stop on front face'),
 'Tail':('Coded end','Plate T02 removed','Board at the A end','Two clock contacts','Blind force wells'),
 'Deployed':('Dry pose','Inverter at low X','Head then 3 stations','All 6 clips isolated','No battery shown'),
 'Layers':('Lift order','Lid then 5 layers','Four keeper pairs','Inverter and tray','Head before row'),
 'Lower':('From above','Head across rear','Row at Y6 Z6','Tail retained','Three J101 guards'),
 'Open':('Upper tier','Dry carrier aft','One pair per layer','Two drop sheets','Keepers on spine')}
for i,r in enumerate(steps):
    start('Assembly review   /   '+r['scope'],r['id']+'   '+r['title'],r['id'])
    txt(L,97,r['drawing'],10,'B',SEA)
    txt(W-L,97,'G03 + G04     /     KIT AFTER G09',9,'B',RED,align='R')
    v=r['view']
    if v in schemes:
        title,bands=schemes[v]
        box(L,117,WIDTH,190,PALE)
        txt(L+12,138,title,9,'B',INK,WIDTH-24)
        for j,b in enumerate(bands):
            flow(L+12,151+j*36,WIDTH-24,b)
    elif v=='Row':
        render(v,L,110,WIDTH,200)
    else:
        box(L,112,WIDTH,195,PALE)
        render(v,L,112,295,195)
        text=captions[v]
        txt(342,144,text[0],13,'C',INK)
        for j,b in enumerate(text[1:]):
            line(343,156+j*33,W-L-12,156+j*33)
            txt(343,176+j*33,'%02d'%(j+1),9,'M',SEA)
            txt(364,176+j*33,b,10.5,'B',INK,181)
    for j,(title,k) in enumerate([('ITEM IDS','allocation_ids'),('SPANS','span_examples'),('TOOLS','bench')]):
        txt(L,329+j*16,title,8.4,'B',SEA)
        txt(L+66,329+j*16,r[k],9,'M',SOFT,WIDTH-68)
    line(L,374,W-L,374)
    y=401
    for k,key in enumerate(('prepare','position','inspect')):
        box(L,y-13,25,20,INK if k<2 else SEA)
        txt(L+12.5,y+1,'%02d'%(k+1),9,'B',WHITE,align='C')
        y=para(L+36,y,r[key],WIDTH-36,11,16)+17
    require(y<697,'operation overflow '+r['id']+' '+str(y))
    box(L,691,WIDTH,71,PINK)
    txt(L+11,709,'STOP    /    RECORD THE BLOCKER BEFORE CONCEALMENT',8.8,'B',RED)
    z=para(L+11,727,r['stop'],WIDTH-22,9.7,13.2,RED)
    require(z<774,'stop overflow '+r['id'])
    txt(L,784,'TRAVELER    /    '+r['id']+'     •     Serial + position     •     Drawing revision     •     Hidden photo     •     Independent witness',8.1,'B',SOFT,WIDTH)
    finish()

for index in range(0,45,2):
    pair=tests[index:index+2]
    start('Verification   /   proposed limits','   /   '.join(t['id']+'   '+t['title'] for t in pair),'trial'+str(index))
    for j,t in enumerate(pair):
        y=96+351*j
        label=t['gate']+'    /    #'+str(t['issue'])+'    /    '+fixtures[int(t['gate'][1:])-1]['name']
        box(L,y,WIDTH,28,RED if t['gate']=='G15' else INK)
        txt(L+9,y+19,t['id']+'    '+t['title'],11,'C',WHITE,280)
        txt(W-L-9,y+18,label,8.4,'B',WHITE,216,'R')
        y+=46
        for k,title in [('stimulus','Review'),('measure','Observe'),('criterion','Require'),('stop','Stop')]:
            txt(L,y,title,9.4,'B',RED if title=='Stop' else SEA)
            y=para(L+63,y,t[k],WIDTH-63,11.0,15,RED if title=='Stop' else TEXT)+7
        end=96+351*j+303
        require(y<end+3,'test overflow '+t['id']+' '+str(y-end))
        line(L,end-10,W-L,end-10)
        txt(L,end+3,'CASES    '+t['cases'],8,'B',SOFT)
        txt(W-L,end+3,t['basis'],8.3,'M',SOFT,365,'R')
        txt(L,end+21,'HOLD    /    '+t['gate']+' entry pp 3-5     •     Signed bounds p 6     •     D1 + R1 p 7     •     Runs.csv     /     '+t['id']+'     /     TraceIndex.csv',8.3,'B',RED,WIDTH)
    if len(pair)==1:
        y=block(489,'Corrected evidence package   /   #77',
           'Use the actual serial, test ID and trial ID as the evidence key. Store raw data, setup photographs, probe map, limits, decision, uncertainty, calibration, corrected analysis, event and segment records under the original revision. Record each file hash and time reference.')
        y=block(y,'Independent builder and witness',
           'Record every request for help, unplanned tool, substituted part and hidden operation. Compare ordering, receiving, actual labor, assembly, firmware, settings and test exclusions to the candidate. No author intervention can remain undocumented.')
        y=block(y,'Regeneration control',
           'Review the change against every dependency. Rebuild from corrected sources in a disposable checkout. Repeat negative tests, witness affected physical inspections separately and compare both manifests. Preserve the earlier hold, failed trial and all change decisions.')
    finish()
start('Service','Use the failed observation to isolate scope','service')
y=105
for i,(signal,cause,action) in enumerate([
    ('Proof expires','Crossed C/B, old DRDY, reference lift','T06-08   /   both islands'),
    ('Current reads zero','Sense short, missing return or reversed finger','T08, T13, T16'),
    ('Warm start fails','Residual, bypass weld, rail loss, cold shift','T09-11, T14'),
    ('CAP_P disagrees','R580, joint, via or disconnected bleed','T19-23   /   both stores'),
    ('Clock looks valid','Coherent false return, A/B reversal or late gate','T17, T26-27'),
    ('Demand persists','Stale word, limiter, weld or alternate return','T31-34, T39'),
    ('Fan runs, case hot','Blocked passage, lifted pad or lagging sensor','T42-43   /   soakback'),
    ('Case resists lift','Keeper, snagged loom, guard or socket shift','A18-20, T44')]):
    box(L,y,WIDTH,29,PALE if not i%2 else WHITE)
    txt(L+5,y+19,signal,9,'B',INK,108)
    txt(L+122,y+19,cause,9,'R',TEXT,243)
    txt(L+376,y+19,action,8.4,'B',SEA,141)
    y+=30
y=block(y+32,'D1 and custody precede all diagnosis',
     'These are desk hypotheses. Preserve the freeze frame and earlier readings. Keep every guard closed on uncertain energy. No forcing, trial bridging or exploratory probing. Require a signed cold service sequence with separate supports and no attached supply before considering removal.')
y=block(y,'Cold housing review',
     'Source top removal needs four upper F08, support for the roof, releases for its fan and sensors and vertical clearance of at least the 24 mm study before lateral motion. No continuous path is proven. The G02-04 floor bonds can trap conductors. Stop at any unknown release.')
y=block(y,'Head and cycle history',
     'Lift lid, top actuator and witness as a supported group after the approved service releases. Clear the assembly before F06 or J2201 access. Retain S18 with the floor. Track every face through factory and service cycles. Proposed inspection at 80, retirement at 100 or earlier for unknown history or damage. Qualify lead life separately.')
y=block(y,'Return to engineering',
     'Replace disturbed seals, films, thermal pads, approved locking elements and sacrificial restraints under new process records. Recheck all hidden joints, retention and isolation. Repeat consented metrology and every affected stage. Reissue drawings and keep the failed parts traceable.')
finish(y)

start('Worked checks','Read margins on the adverse side','examples')
y=109
for h,b in [
    ('01   Thread schedule   /   Fasteners.csv',
     'F08 tops and bases use M2 × 0.4, nominal engagement 5.2 and 6.2 mm, tapped depth ≥6.50 mm. Bottom stack ≤6.45 mm. F06 M2 engagement 4.4 mm nominal. Review a 1.5 mm hex in Ø3.9 access. A03 M4 × 0.7 engagement 3.5 mm fails. A13 and D21 have no fastening release. No joint has approved torque.'),
    ('02   Reservation logic   /   T29 and T38',
     'For each pack cap boost by its signed post limit after all auxiliaries, user and thermal reductions, tracking and U531 arrest. Independently cap the branch using highest input, upper conversion and lowest tap. Hold prior reservations until proven decay. Recompute all upstream currents and losses after rounding commands down.'),
    ('03   Illustrative power balance   /   no rated watts',
     'Sum lower sustained delivery and subtract worst wiring loss. Deduct signed head and reserve burdens before applying lower inverter efficiency. Even an optimistic 720 W with no line loss, 103 W fixed and 72 W reserve at 80% gives only 436 W. Measured loads must replace assumptions. Check VA, PF, peak and duration independently.'),
    ('04   Timing and custody   /   synthetic example',
     'A measured 993 µs cessation with 10 µs expanded uncertainty has an upper bound of 1003 µs. Reject the 1 ms trial. A 0.48 V rebound plus 0.02 V reaches 0.50 V and fails the strict local criterion. No averaging away excursions. Verify timing, current and voltage concurrently.'),
    ('05   Case volume   /   T44',
     'For loaded upper spans of 314.6 × 282.6 × 224.6 mm, volume is 19.968279 L. Another 0.15 mm on each brings 20.001753 L and fails all three axes. Unrepresented hardware cannot be excluded from the measured kit.'),
    ('06   Acceptance boundary',
     'Unknown electrical, physical, supplier or metrology limits always block evaluation. Use tighter signed requirements in addition to these proposals. Study data, serial placeholders, signatures on another lot or a passing digital check cannot issue approval.')]:
    y=block(y,h,b)
finish(y)
start('Independent record','Single trial witness sheet','blank')
txt(L,97,'BLANK    /    Copy once per trial and attach the machine records. This page grants no permission.',9.2,'B',RED,WIDTH)
y=122
for part in [
    ('Archive hash and revision','Gate, decision and exclusions'),
    ('Lot, article, serial and mask','Card, trial and physical slot'),
    ('Fixture, guards and limits','Instrument, calibration and timebase'),
    ('Initial state, operator and UTC','Independent witness and role'),
    ('Stimulus, fault, duration and aborts',),
    ('Observation channels, polarity and domain',),
    ('Expected interval, actual reading, uncertainty and units',),
    ('Raw file, hash and event timestamps',),
    ('D1 segment ledger, proof and custody',),
    ('Exception, owner, correction and retest',),
    ('Disposition reference and date','Witness record reference')]:
    for j,name in enumerate(part):
        width=(WIDTH+14)/len(part)
        x=L+j*width
        txt(x,y,name,9,'B',SEA,width-17)
        line(x,y+36,x+width-14,y+36)
    y+=60
finish(y)
c.save()
(HERE/'Bench.sha256').write_text(digest(book)+'  Bench.pdf\n')
