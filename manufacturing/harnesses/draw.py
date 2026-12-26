"""A3 vector drawings. Logical circuit aliases never stand for cavity locations."""
from stock import *
from collections import defaultdict
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import landscape,A3
for name,path in [('R','DejaVuSans'),('B','DejaVuSans-Bold'),('M','DejaVuSansMono')]:
    fonts.registerFont(TTFont(name,'/usr/share/fonts/truetype/dejavu/'+path+'.ttf'))
L,H=landscape(A3)
c=Canvas(str(D/'Harness.pdf'),pagesize=(L,H),invariant=1,pageCompression=1)
c.setTitle('H01–08  /  Compact harness review drawings  /  HOLD')
c.setAuthor('Modular UPS engineering')
NAV='102D43';TEAL='00746D';BLUE='005C9C';ORANGE='AF4A13';RED='AF2B36';PUR='6A419B'
INK='213749';MUT='466476';GRAY='D3DFE6';PALE='F0F5F7';WHITE='FFFFFF';MINT='DAF1EE';CREAM='FEF0E7'
def col(v):return HexColor('#'+v)
def label(x,y,s,size=11,f='R',ink=INK,limit=None,center=False):
    s=str(s)
    w=fonts.stringWidth(s,f,size)
    if limit and w>limit:
        size=size*limit/w;w=limit
    if center:x-=w/2
    assert size>=7.5 and x+w<=L-18 and y<=H-8 and x>=18,(s,w,x,y,size)
    c.setFont(f,size);c.setFillColor(col(ink));c.drawString(x,H-y,s)
def box(x,y,w,h,fill=WHITE,stroke=GRAY,width=.8):
    c.setStrokeColor(col(stroke or fill));c.setFillColor(col(fill));c.setLineWidth(width)
    c.rect(x,H-y-h,w,h,fill=1,stroke=bool(stroke))
def line(pts,clr=MUT,lw=1,dash=False):
    c.setLineWidth(lw);c.setStrokeColor(col(clr));c.setDash([5,3] if dash else [])
    p=c.beginPath();p.moveTo(pts[0][0],H-pts[0][1])
    for x,y in pts[1:]:p.lineTo(x,H-y)
    c.drawPath(p);c.setDash([])
def dot(x,y,r,fill,stroke=WHITE,lw=1):
    c.setFillColor(col(fill));c.setStrokeColor(col(stroke));c.setLineWidth(lw)
    c.circle(x,H-y,r,stroke=1,fill=1)
def poly(pts,fill,stroke):
    p=c.beginPath();p.moveTo(pts[0][0],H-pts[0][1])
    for x,y in pts[1:]:p.lineTo(x,H-y)
    p.close();c.setFillColor(col(fill));c.setStrokeColor(col(stroke));c.setLineWidth(1)
    c.drawPath(p,fill=1,stroke=1)
def page(title,meta,source):
    n=c.getPageNumber()
    c.bookmarkPage('S'+str(n));c.addOutlineEntry(title,'S'+str(n))
    box(0,0,L,77,NAV,None)
    label(35,25,'M O D U L A R   U P S     /     H A R N E S S   E N G I N E E R I N G       •       '+meta,10,'B','9AEBE0')
    label(34,60,title,23,'B',WHITE,890)
    label(955,29,'HOLD    /    DESIGN REVIEW',13,'B','FFCAAD')
    label(955,55,'W01 • H–'+str(n).zfill(2)+'  /  A3  •  mm  •  NTS',10,'B',WHITE,200)
    line([(34,797),(1157,797)],GRAY)
    label(34,818,'Basis    '+source,10,'R',MUT,700)
    label(773,818,'NO ORDER   /   NO FABRICATION   /   NO POWER',11,'B',RED,383)
def sub(x,y,title):
    label(x,y,title,13,'B',TEAL)
def para(x,y,width,s,size=11,ink=INK,gap=16):
    lines=['']
    for w in s.split():
        new=lines[-1]+' '+w if lines[-1] else w
        if fonts.stringWidth(new,'R',size)>width:lines.append(w)
        else:lines[-1]=new
    for i,z in enumerate(lines):label(x,y+i*gap,z,size,'R',ink,width)
    return y+gap*len(lines)
def note(x,y,w,title,s,height=78,warning=False):
    box(x,y,w,height,CREAM if warning else PALE,None)
    label(x+14,y+21,title,11,'B',ORANGE if warning else TEAL,w-28)
    assert para(x+14,y+40,w-28,s,10.5,gap=15)<=y+height+6,(title,w,height)
def table(x,y,widths,head,body,h=24,size=10):
    w=sum(widths)
    assert x+w<1161 and y+(len(body)+1)*h<=791,(x,w,y+(len(body)+1)*h)
    for i,row in enumerate([head]+body):
        top=y+i*h
        box(x,top,w,h,NAV if not i else PALE if i%2 else WHITE,None)
        left=x
        for dx,s in zip(widths,row,strict=True):
            accent=RED if str(s).startswith('OPEN') else INK
            label(left+7,top+.5*h+.34*size,s,size,'B' if not i or left==x else 'R',WHITE if not i else accent,dx-13)
            left+=dx
    line([(x,y+h*(len(body)+1)),(x+w,y+h*(len(body)+1))],GRAY)
def chain(x,y,w,words,ink=TEAL):
    d=w/len(words);gap=15
    line([(x+6,y+15),(x+w-6,y+15)],ink,1.6)
    for i,t in enumerate(words):
        box(x+d*i,y,d-gap,30,WHITE,ink,1.1)
        label(x+d*(i+.5)-gap/2,y+19,t,10.2,'B',ink,d-gap-10,True)
        if i+1<len(words):
            tx=x+d*(i+1)-2
            line([(tx-4,y+11),(tx,y+15),(tx-4,y+19)],ink,1.3)
def finish():c.showPage()
C={p['ID']:p for p in rows(D/'Cuts.csv')}
spans=rows(D/'Connections.csv')
kit=rows(K/'Deployed.csv')
seams=rows(R/'studies/dock-interface/Continuity.csv')
tails=rows(D/'Tail.csv')
inv=rows(R/'studies/inverter-interface/Common.csv')
def overall():
    page('Three sources, one head and the 450 W appliance','01     /     INDEX AND ENERGY PATHS','K01 deployed datums   •   I1 compact N3   •   W01 route keys   •   Connections.csv')
    sub(34,107,'Deployed station order     /     +X toward coded tail')
    for i,(x,w,tag,description,ends) in enumerate([(34,151,'H06','450 W appliance','J401 / 404 / 405'),(212,156,'H03','Head','J106'),
        (395,175,'S01','Power + Control','J105A         J105B'),(597,175,'S02','Power + Control','J105A         J105B'),
        (799,175,'S03','Power + Control','J105A         J105B'),(1001,156,'H04','Coded tail','J107')]):
        box(x,135,w,110,MINT if i in (2,3,4) else PALE,GRAY)
        label(x+12,162,tag,16,'B',NAV)
        label(x+12,183,description,11,'B',TEAL)
        label(x+12,229,ends,10,'M',MUT)
        if i:
            clr=BLUE if i==1 else ORANGE
            line([(x-27,191),(x,191)],clr,4)
            label(x-13,128,('−80','0','86','172','258')[i-1],10,'B',clr,34,True)
        if i in (2,3,4):
            for j,color in enumerate([RED,NAV]):
                xx=x+50+75*j
                line([(xx,245),(xx,280)],color,2)
                dot(xx,289,10,color)
                label(xx,292,'PN'[j],9,'B',WHITE,16,True)
            label(x+w/2,318,'H01   /   '+tag,10,'B',MUT,110,True)
    para(34,269,322,'Each station has a separate pair of isolated-jaw clips. Batteries are external. H02 owns the two trunk faces on each station. H05 is the internal source wiring.')
    para(1001,269,150,'Blind force wells. End codes on two loops, CAN and clock only.',10.5)
    sub(34,358,'Station force path     /     repeat at S01, S02 and S03')
    chain(34,373,1136,['P jaw','local fuse','J101.1','U90096','K8101 +','K90008 +','R8400','BAT_RAW'],ORANGE)
    chain(34,414,1136,['N jaw','J101.2','U90097','K8101 −','K90008 −','PGND','K90011','J104.2 → P2'],BLUE)
    chain(34,455,1136,['J553','R502','Q90007/8','K501','F501','J104.1','F1101','Q90009/10','P1'],ORANGE)
    para(34,506,1118,'R8400 precedes every BAT_RAW load. K90011 isolates the return before J104.2. Do not restore the historic PGND link. Inverter AC, PE and local battery rails never enter the dock.')
    table(34,552,[85,245,210],['Sheet','Content','Record'],[
        ['02','Six-clamp harness sections','Pod.csv + Fanouts.csv'],['03','Dock views and translation','DM-02 + PortMap.csv'],
        ['04','Contacts, clock and end codes','Loops.csv + Tail.csv'],['05','SH-LF-02 and pickups','W01 Interfaces.csv'],
        ['06','Power-to-Control loom','SignalBends.csv + Cuts.csv'],['07','Insulated force links','W01 Vertices.csv'],
        ['08','Head and isolated supply','I1 + Copper.csv'],['09','Appliance boundary','Common.csv + Tooling.csv']],25)
    note(594,552,563,'10    /    Acceptance and release limits','The only executed checks are digital. No fixture, wire, contact, termination, crimp, rating or assembly operation is authorized. All five R1 inhibits stay open.',86,True)
    note(594,654,563,'11–33    /    Compact spans       •       34    /    Optional CAN tap',f'{len(spans)} design rows. Span labels are unique. Consult Ends.csv for both labels, Tests.csv for fixture obligations and PortMap.csv for the remaining unplaced interfaces. A span can be a mating alias, a protected node or an incomplete physical path.',113)
    finish()
def clamps():
    page('H01    /    Battery leads and jaw protection','02     /     REPEAT P AND N AT EVERY STATION','Rev D §§04–07   •   L32 harness.py and Jaw.csv   •   Fanouts.csv   •   PodTests.csv')
    sub(34,106,'P clip     /     plan, force arm at −Y     /     mirror both arms for N')
    def pt(u,v):return (52+4.35*u,256-4.35*v)
    for d in [-1,1]:
        p=[(0,3),(3,7.7),(16,12),(23,13),(45,10),(53,10),(62,12.7),(96,24),(98,24),(98,17.9),(65,6.4),(48,.55),(31,4.9),(17,6),(3,6)]
        poly([pt(u,d*v) for u,v in p],'F8DCD7',RED)
        poly([pt(u,d*v) for u,v in [(3,6),(17,6),(17,1.7),(13,3),(11,.55),(9,3),(7,.55),(5,3),(3,1.5)]],'F5BB72',ORANGE)
        x,y=pt(14,11 if d>0 else -6.75)
        box(x,y,74,18,TEAL if d>0 else ORANGE,None)
        label(x+37,y+12,'K  V  NTC' if d>0 else 'J  TAP',9,'B',WHITE,70,True)
    dot(*pt(48,0),44,PALE,NAV)
    dot(*pt(48,0),16,GRAY,NAV)
    line([pt(x,y) for x,y in [(31,9),(53,9),(76,-14),(98,-22)]],TEAL,2,True)
    line([pt(x,y) for x,y in [(17,-4),(48,-5),(76,-14),(98,-22),(107,-22)]],RED,3)
    box(*pt(107,-17),104.4,43.5,NAV)
    label(569,355,'FUSE   /   24',11,'B',WHITE,94,True)
    for u,v,s in [(3,20,'teeth'),(48,20,'pivot   X48'),(95,31,'X98'),(122,2,'P   X131')]:
        x,y=pt(u,v);label(x,y,s,10,'B',MUT,92,True)
    para(35,392,590,'Boot at X107, Y ±22. Red fuse cover to X131, black anchor to X114. Keep a separate jaw-to-fuse conductor. Dashed path requires an 8 mm hinge allowance. A 25 mm opening is an aperture check only.',10.3)
    sub(660,106,'HY6 section     /     candidate 6.50 OD')
    x,y=757,228
    dot(x,y,94,NAV,NAV);dot(x,y,81,WHITE,WHITE);dot(x,y,44,ORANGE,WHITE)
    label(x,y+4,'4 mm²',12,'B',WHITE,73,True)
    for i,pair in enumerate([['K','J'],['V'],['T+','T−']]):
        t=i*2*math.pi/3-math.pi/2
        for j,txt in enumerate(pair):
            d=(j-(len(pair)-1)/2)*17.5
            u,v=x+63*math.cos(t)-d*math.sin(t),y+63*math.sin(t)+d*math.cos(t)
            dot(u,v,8.5,TEAL,WHITE,.5);label(u,v+2.4,txt,7.6,'B',WHITE,14,True)
    para(869,146,279,'4 mm² force core, OD 3.10 maximum. Five 0.09 mm² circuits, OD 0.60 maximum each. T+ and T− represent TH and TL. Use separately twisted K/J and TH/TL. Trial lay 16 mm. Route both V leads together after the split.',11)
    para(869,273,279,'FEP over stranded tinned copper, TPU outer jacket. A 0.45 wall leaves zero radial allowance. Larger trial OD cores need 8.10 OD with twisted pairs.',11,ORANGE)
    para(660,372,488,'Packed R25.679 fails even 4D by 0.321. Require supplier bend and flex data or revise the coil. Do not reduce insulation to close a packing gap.',10.5,RED)
    leads=rows(D/'Fanouts.csv')
    data=[]
    for i,(title,act,conn) in enumerate([('Force','Force tooth only, fused on P','J101.1 / .2'),('K','Sense jaw → 2 × 4k99','1'),('J','Force tooth → 2 × 4k99 before fuse','2'),('V','Sense jaw → 2 × 10k','3'),('TH','NTC high → 4k99 0.1%','4'),('TL','NTC return → 4k99 0.1%','5')]):
        a,b=leads[i],leads[6+i]
        data.append([title,act,conn if not i else 'J102 / J103   pin '+conn,('J101' if not i else 'J90004 / J90005'),a['Core_estimate_mm'],b['Core_estimate_mm']])
    table(34,444,[88,300,190,180,183,181],['Core','Jaw-side protection','P / N alias','I1 boundary','P length trial','N length trial'],data,26,11)
    note(34,647,551,'Reference lengths, excluding both terminations','Jackets 470.643 P and 487.564 N, ±1.5 between CAD shoulders. Core estimates include 30 plug allowance. Add a separate P jumper estimated at 97.825 before the fuse. Fuse, pods, proof, sealed butt transitions and strips remain open.',125)
    note(603,647,553,'Do not bridge jaws','Bond the insulated bead behind the sense teeth. Keep both bite faces clean. Isolate the pivot, mounting and leads. Mark red and black with incompatible keys. Route all five signals through K90009 / K90010 before either floating island. Actual pod fit and flex remain open.',125,True)
    finish()
def dock():
    page('H02    /    Station A and B faces','03     /     MATING AND CABLE VIEWS','DM-02 Continuity.csv   •   K01 deployed J105 and J1801/2 proxies   •   I1 T01–08, T22–25')
    for i,(title,caption) in enumerate([('Look +X    /    +Y right','A mating face  •  B cable side'),('Look −X    /    +Y left','B mating face  •  A cable side')]):
        x=34+372*i
        sub(x,108,title)
        box(x,126,348,235,PALE)
        Y=lambda y:x+(y if not i else 152-y)*2.25
        Z=lambda z:373-z*2.25
        def rect(y0,z0,y1,z1,fill,stroke):
            box(min(Y(y0),Y(y1)),Z(z1),2.25*(y1-y0),2.25*(z1-z0),fill,stroke)
        rect(42,22,132,86,WHITE,MUT)
        rect(56,34,118,74,CREAM,ORANGE)
        for y in [48,126]:dot(Y(y),Z(54),6,MUT)
        rect(17,31,32,50,MINT,TEAL)
        for z in [34.5,38.5,42.5,46.5]:dot(Y(24.5),Z(z),3.2,TEAL)
        label(Y(87),Z(57),'4 + 12',13,'B',ORANGE,128,True)
        label(Y(87),Z(47),'UNMAPPED',10,'B',RED,128,True)
        label(Y(24.5),Z(56),'CLK',9,'B',TEAL,40,True)
        label(x+12,149,'↑ +Z      '+caption,11,'B',MUT,326)
        label(x+12,346,'Y24.5       clock       J105 body 90 × 64       Y87',10,'M',MUT,322)
    note(788,100,369,'A fixed plug   /   J105A and J107','Candidate C10-781650-1000. Station A faces the head. J107 uses only six signal contacts. T09 owns its housing and blind wells.',119)
    note(788,231,369,'B floating socket   /   J105B and J106','Candidate C10-781651-1000. Rear keeper C10-781688-000 pending M4 count, torque and travel. Face blanks must be replaced by qualified flexible seals.',130)
    sub(34,391,'Alias translation     /     fixed ↔ floating by circuit only')
    data=[[p['alias'],p['function'],p['J105A'],p['J105B_J106'],p['J107']] for p in seams[:16]]
    table(34,406,[65,112,160,157,162],['Alias','Circuit','A candidate','B candidate','Tail'],data,21.5,10)
    note(713,406,444,'Series legs at every station','S7 passes both K90013 and K90014. S9 uses the S90015 interlock allocation. S8 and S10 are independent returns. S1/2 are a twisted CAN pair. S3/4 and S5/6 each have an isolated receiver. Leave S11/12 empty and sealed.',126)
    note(713,542,444,'Straight exits only','25 mm² per power barrel and 16 AWG per loaded signal barrel. Two 22 mm backs leave only 9 mm each side of the 12 mm tee. A 10 OD, 5D turn needs 50. Support a straight flex transition and prove connector float at full cable load.',117,True)
    note(713,669,444,'No cavity release','Obtain controlled mating and rear drawings. Compare key, handedness, contacts, insertion depth and latch marks independently. Do not infer a pin pattern from this projection.',103,True)
    finish()
def loops():
    page('H03 and H04    /    End codes and clock','04     /     SERIES BREAKS AND INDEPENDENT RETURNS','Tail.kicad_pcb   •   S18 Leads.csv   •   Loops.csv   •   B0235–B0246')
    sub(34,108,'Compact wiring     /     switches drawn as functional stages')
    for j,(loop,words,back,ink) in enumerate([('HEALTH',['S90003','S90004','J106.S7','S01 · 13/14','S02 · 13/14','S03 · 13/14','J107.S7','J1302.1'],'J1302.2  →  J107.S8  →  continuous S8 through S03, S02, S01  →  J106.S8  →  U90021.16',TEAL),
        ('DOCK',['S90001','S90002','J106.S9','S01 · S15','S02 · S15','S03 · S15','J107.S9','J1303.1'],'J1303.2  →  J107.S10  →  continuous S10 through S03, S02, S01  →  J106.S10  →  U90015.16',BLUE)]):
        y=128+j*88
        label(34,y+20,loop,11,'B',ink)
        chain(111,y,1060,words,ink)
        line([(1097,y+30),(1097,y+54),(112,y+54)],ink,1.2)
        box(133,y+42,875,22,WHITE,None);label(138,y+57,back,11,'B',ink,850)
        label(34,y+57,['2k20','3k32'][j],11,'B',ink)
    note(34,304,1123,'Alias correction required at the tail','13/14 denotes K90013 then K90014. S15 denotes the S90015 allocation. The N3 parent labels HEALTH_F_A and DOCK_F_A apply at the head. Tail.J1302.1 and J1303.1 physically read *_F_B. Rename the last forward legs B0235/36 and B0239/40. Never bridge the six series-only spans.',85,True)
    sub(34,419,'Tail board holes     /     looking +X')
    box(34,438,331,335,PALE)
    for p in rows(R/'consolidation/tail/Leads.csv'):
        x=68+(float(p['Y_mm'])-24.5)*3.6
        y=742-(float(p['Z_mm'])-38.5)*8.5
        dot(x,y,5,TEAL if x<120 else BLUE)
        label(x+10,y+3,p['ref']+'.'+p['pin'],9,'B',MUT)
    label(48,460,'↑ Z     /     Y24.5     •     Y69.5',11,'B',MUT)
    para(47,496,139,'Hole pitch 4.00. Ø0.70 drill. Transition from AWG16 to a supported 0.15 mm² pigtail before the board. Verify barrel and plated hole dimensions.',10.2)
    table(387,438,[101,113,116,118,164,158],['Terminal','Pin 1','Pin 2','Part','Value','Isolated Ω at 1%'],
        [[p['Jack'],p['Pin1'],p['Pin2'],p['Ref'],p['Candidate'],p['Min_ohm']+' – '+p['Max_ohm']] for p in tails],25,10.5)
    sub(387,595,'Clock cassette     /     J3801 → J1801   then   J1802 → next J1801')
    table(387,612,[87,118,77,108,101,109,170],['Axis','Circuit','Z','Jacket','End A','Target','Last J1802 → T08'],
        [[p['alias'],p['function'],str(34.5+4*i),C[k]['Axis_mm'],2.4,C[k]['Target_mm'],['blind','A → J1806.1','B → J1806.2','blind'][i]] for i,p in enumerate(seams[16:]) for k in ['J3801.'+str(i+1)]],23.5,10.2)
    para(387,753,770,'26C front-entry head leads, R4.5. Clock spring insert allowance open. J1803 is the two-way T08 tail cassette. Do not continue clock power or return there. Two CAN end resistors give 60 Ω nominal only when both are fitted.',10.4)
    finish()
def rounded(points):
    """Sample circular fillets in 3D before any orthographic projection."""
    paths=[points[0][:3]]
    for a,b,d in zip(points,points[1:],points[2:]):
        a,b,d,r=a[:3],b[:3],d[:3],b[3]
        u=[(y-x)/math.dist(a,b) for x,y in zip(a,b)]
        v=[(y-x)/math.dist(b,d) for x,y in zip(b,d)]
        alpha=math.acos(sum(x*y for x,y in zip(u,v)))
        n=[(y-x*math.cos(alpha))/math.sin(alpha) for x,y in zip(u,v)]
        q=[x-y*r*math.tan(alpha/2) for x,y in zip(b,u)]
        for i in range(13):
            t=alpha*i/12
            paths.append([x+r*(y*math.sin(t)+z*(1-math.cos(t))) for x,y,z in zip(q,u,n)])
    return paths+[points[-1][:3]]
def routes():
    pts=defaultdict(list)
    for fn in [M/'SignalBends.csv',W/'Vertices.csv']:
        for r in rows(fn):
            pts[r.get('power_land',r.get('part'))].append([float(r[k]) for k in ['x_mm','y_mm','z_mm']]+[float(r.get('R_mm',r.get('bend_radius_mm')))])
    return {k:rounded(v) for k,v in pts.items()}
paths=routes()
def plot(x,y,scale,axes,wide,high,parts,refs):
    ab='xyz';i,j=(ab.index(u) for u in axes)
    x0,y0=x+23,y+high*scale+11
    w=wide*scale;h=high*scale
    def view(a):return (x0+a[i]*scale,y0-a[j]*scale)
    box(x0,y0-h,w,h,'F8FBFC')
    for n in range(0,int(wide)+1,20):
        u=x0+n*scale
        line([(u,y0-h),(u,y0)],GRAY,.35)
        label(u,y0+14,n,8,'M',MUT,18,True)
    for n in range(20,int(high)+1,20):
        v=y0-n*scale
        line([(x0,v),(x0+w,v)],GRAY,.35)
        label(x0-22,v+3,n,8,'M',MUT)
    label(x0+w-12,y0+14,axes[0].upper(),9,'B',NAV)
    label(x0-20,y0-h-3,axes[1].upper(),9,'B',NAV)
    for key,tag in refs.items():
        row=next(r for r in kit if r['unit']=='Source1' and r['key']==key)
        a,b=[view([float(row[t+d]) for t in ab]) for d in '01']
        box(a[0],b[1],b[0]-a[0],a[1]-b[1],'DCE4E8','94AAB4',.5)
        if tag:label((a[0]+b[0])/2,(a[1]+b[1])/2+3,tag,9,'B',MUT,60,True)
    for k,clr in parts.items():
        pts=list(map(view,paths[k]))
        line(pts,clr,1.65)
        dot(*pts[0],2.5,WHITE,clr,.9)
        dot(*pts[-1],2.5,clr,clr,.9)
def shunts():
    page('H05    /    SH-LF-02 and Control pickups','05     /     ALL EIGHT SHUNT EXITS','SH-LF-02.svg   •   W01 Interfaces.csv and Vertices.csv   •   native R1 lands   •   I1 Breakout.csv')
    sub(34,110,'Plan     /     W01 paths and frame footprints')
    clr={'W01':BLUE,'W02':PUR,'W03':TEAL,'W04':ORANGE,'A01':RED,'A02':RED,'A03':RED}
    plot(34,130,3.45,'xy',86,170,clr,{'MECH_Boards':'R8400','MECH_Boards001':'R502'})
    for i,(k,co) in enumerate(list(clr.items())[:5]):
        x=50+68*i
        line([(x,757),(x+13,757)],co,2.4);label(x+18,760,k if i<4 else 'A01–3',9,'B',MUT)
    sub(393,110,'Frame contracts     /     4 mm original departures retained')
    ends=rows(W/'Interfaces.csv')
    data=[[p['port'],p['pin'],p['contact'],p['net'],p['route'],' / '.join(p[n] for n in ['x1','y1','z1']),p['opposite']] for p in ends[:8]]
    table(393,127,[78,92,71,108,68,189,158],['Port','Frame','Finger','Net','Route','Exit X / Y / Z','Other end'],data,24.2,10)
    sub(393,378,'Pickup joints     /     base 0.60 × 1.20 on R1 pads 1 × 2')
    table(393,393,[93,71,106,177,92,91,134],['PCB pad','Side','Path','Base X / Y / Z','Axis','Target','Opposite'],
        [[p['port'],p['contact'],p['pin']+' / '+p['route'],' / '.join(p[k] for k in ['x0','y0','z0']),p0['Axis_mm'],p0['Target_mm'],p['opposite']] for p in ends[8:] for p0 in [C[p['route']]]],24,10)
    note(393,605,764,'W01–04   /   R6 minimum, continuous pigtails with one 1.20 terminal overlap','Include the 4 mm departures and 1% dress. W01/02 terminate at rear Control. W03/04 terminate on front. Separate the force and sense paths at the element. Inspect the loose frames first, J8401 before A01 and all pickups before closing the dock and floor.',85)
    note(393,699,764,'*    Unplaced endpoint','A01–03 stop at Y40. U90108 and its protected branches have no placement. M01, M02 and M04 are partial force links. A length is a study quantity only. Require qualified supported transitions at both frames.',80,True)
    finish()
def ribbon():
    page('H05    /    Power and Control interconnect','06     /     13 LEADS, 26 JOINTS AND SEVEN RESTRAINTS','M01 SignalPaths.csv and SignalBends.csv   •   W01 Retained.csv   •   I1 B0001–13')
    sub(34,110,'Looking +Y    /    Power above Control')
    refs={r['key']:'' for r in kit if r['unit']=='Source1' and r['title'].startswith('SR') and r['deck']=='Harness'}
    paths0=rows(M/'SignalPaths.csv')
    palette=[ORANGE,ORANGE,TEAL,TEAL,TEAL,TEAL,BLUE,BLUE,BLUE,PUR,PUR,RED,RED]
    plot(34,134,4.65,'xz',86,96,{p['power_land']:palette[i] for i,p in enumerate(paths0)},refs)
    for i,txt in enumerate(['Bias pair','Logic','Analog','Kelvin','Proof / trip']):
        x=45+i*82
        line([(x,626),(x+12,626)],palette[[0,2,6,9,11][i]],2.4)
        label(x+15,629,txt,8.6,'B',MUT,65)
    data=[]
    for p in paths0:
        k=p['power_land'];r=C[k]
        data.append([k,p['destination'],p['net'],r['Axis_mm'],r['EndA_mm'],r['EndB_mm'],r['Extra_mm'],r['Target_mm']])
    table(490,105,[83,87,98,91,66,66,88,87],['Power A','Control B','Circuit','Axis','End A','End B','Dress','Target'],data,25,10)
    note(490,471,666,'30S   /   AWG30 stranded tinned copper, FEP, 0.60 OD, R1.8 axis','Lengths ±0.50 include both proposed overlaps and 1% dress. In this table A is Power. I1 spans run in the opposite direction. Do not infer terminal identity from the order of the allowances. Establish the strip window and reject exposed conductor outside the joint.',91)
    note(490,574,666,'R501   /   separate polarity check','Physical .2 → J566 → J580 is CSB1. Physical .3 → J567 → J579 is CSA1. Never interchange the pair or pick up on force tabs. R501 fails the 2 W requirement. Keep JP602, R535, R546, R8405 and R8408 open.',87,True)
    note(34,676,1122,'SR1–7    /    retained M01 features in gray','Power edge, Control edge, Kelvin joints, Kelvin return, bias comb, midspan web and Kelvin tie. Limit relative cable closure to 0.15, case closure to 0.45 and land registration error to 0.15. Residual at each limiting feature is 0.05. Verify tolerance, support material, strain transfer and slack by measurement. The cable clearances do not qualify solder access.',98)
    finish()
def bars():
    page('H05    /    Force-link routing','07     /     CLOSED AND PARTIAL METAL PATHS','M01 Links.csv   •   W01 Vertices.csv, Features.csv, Lengths.csv and Clearances.csv')
    sub(34,110,'Plan     /     gray frame projections')
    data=[p for p in rows(W/'Lengths.csv') if p['part'].startswith('M')]
    palette=[ORANGE,ORANGE,TEAL,TEAL,RED,BLUE,BLUE,PUR,ORANGE,BLUE]
    plot(34,130,3.45,'xy',86,170,{p['part']:palette[i] for i,p in enumerate(data)},{'MECH_Boards':'R8400','MECH_Boards001':'R502'})
    for i,txt in enumerate(['raw','output','SW','return','L_IN']):
        x=46+66*i;line([(x,757),(x+10,757)],palette[[0,2,4,5,7][i]],2.3)
        label(x+14,760,txt,8.5,'B',MUT)
    sub(393,110,'Extensions     /     developed axis only, * endpoint missing')
    table(393,126,[70,95,92,136,72,75,102,122],['ID','Net','Start','End','Blank','Axis R','Axis mm','100 °C mΩ'],
          [[p['part'],p['net'],p['start'],p['end'],C[p['part']]['Section'],p['radius_mm'],C[p['part']]['Target_mm'],p['R100_mOhm']] for p in data],23.5,10.2)
    sub(393,417,'Y100 departures     /     Z95.5     /     tangent to extension')
    table(393,435,[95,121,125,124,128,171],['Exit','PCB','Exit X','Axis mm','Core mm²','Continue with'],
        [['L'+p['reference'][1:],p['reference'],p['exit_x_mm'],p['centerline_mm'],p['web_section_mm2'],['M05','M06','M03','M07'][i]] for i,p in enumerate(rows(M/'Links.csv'))],22.5,10.4)
    note(393,566,764,'B32 and B50    /    tinned annealed copper and film, ±0.15 trial for finished axis','B32 core 3.2 × 0.3 within 3.6 × 0.6. B50 core 5 × 0.6 within 5.4 × 1. Form in the thin plane. Profile wide turns in the blank. Define joint steps, corner webs, tooling and springback before developing flat patterns. No splice allowance is available at Y100.',94)
    note(393,675,764,'Clearance failure     /     0.190 at M08 to Control','Recover ≥0.31018 more normal clearance for a 0.45 trial stack and 0.05 residual. M06 obstructs J7403/4 probe access. Check before installation. M06 also dissipates 0.751 W at a 12 A trial before contacts. Reassess heat and loop inductance.',99,True)
    finish()
def head():
    page('H03    /    Head collector, bank and carrier','08     /     FUNCTIONAL POWER PATHS','I1 Collector and HeadBias   •   S05 Carrier/Installed.step   •   HC, HX, BK, KS and KF schedules')
    sub(34,107,'Main chain     /     repeated nodes require a protected bus and dedicated branches')
    for i,(tag,seq) in enumerate([('SUM',['J106.P1','F2101','R2101','BUS48','R2102','K2101 +','F2401','K2401']),
        ('FEED',['K2401.2','Q90001/2','Q90003/4','INV_C','K2403','J401.1']),
        ('PRE',['INV_C','K2402','R2401','J401.1']),
        ('RETURN',['J106.P2','K2101 −','W2401','J401.2']),
        ('BIAS',['BUS48','F2501','K2501','R2501','J2500.1','J9001']),
        ('BANK ×6',['BUS48','F2111–16','C2101–06','BUS_RET'])]):
        y=125+40*i
        label(34,y+19,tag,11,'B',NAV)
        chain(123,y,1050,seq,BLUE if i==3 else TEAL if i>3 else ORANGE)
    para(34,389,1115,'Each capacitor has a dedicated fuse, R2111–16 static path and R2131–36 plus K2111–16 controlled branch to BUS_RET. Corresponding suffixes stay together. Do not stack terminals or move protection across a branch point.')
    sub(34,440,'S05 carrier     /     wire exits at Y32.25…43.00')
    data=[]
    for i in range(4):
        p=next(r for r in kit if r['unit']=='Head' and r['key']=='I1_Wire'+str(i+1))
        data.append(['Wire'+str(i+1),str((float(p['x0'])+float(p['x1']))/2),'J900'+str(i+1)+'.1','J2500.'+str(i+1),['RUN_IN','BUS_RET','AUX_R','RUN12'][i]])
    table(34,459,[95,96,120,112,122],['K01','Center X','Carrier','Bias','Net'],data,27,10.5)
    sub(602,440,'Kelvin pairs     /     fuses at pickup, separate fingers')
    table(602,459,[113,141,156,145],['Element','Sense pins','Fuses + / −','Supervisor + / −'],
         [[ref,'.2 +     /     .4 −',f'F9000{2*i+1} / 0{2*i+2}',f'J212{i}.2 / .1'] for i,ref in enumerate(['R2101','R2102','R2501'])],27,10.5)
    para(602,588,548,'Prove fuse-induced offset and lead imbalance. No clip-on splice at the force bar.',10.5)
    note(34,625,545,'Front-entry clock','Supervisor J2205.1/.2/.3 → ClockHead J3804.1/.2/.3. ClockHead CLK3_H is the HEAD_3V3 alias on pin 1. J3805.1/.2 use CLK5_ISO and CLK_R_ISO. These are floating clock rails. Leave AUX_R, BUS_RET and HEAD_RET separate.',136)
    note(602,625,555,'Unplaced branches','Reserve protected J106.P3 AUX12 and P4 AUX_R. The carrier uses input positive, input return, output return, output positive in that order. Match by printed identifiers. No inference from jacket color. Inlet, bank and cut hardware need physical placement, insulation and service barriers.',136,True)
    finish()
def inverter():
    page('H06    /    Appliance interface','09     /     INDEPENDENT PAIRS AND LOCAL SHUTDOWN','I1 Inverter + Meter   •   inverter-interface/Common.csv   •   B0035–62, IF, RC and AC schedules')
    sub(34,107,'Head J404 ↔ inverter J404     /     all 24 positions are logical aliases')
    sig=[r for r in inv if r['Ref']=='J404']
    def end(n,side):
        return next(r['To'] for r in spans if r['Span'].startswith(f'IF{n:02}-') and r['From'].startswith(side))
    data=[]
    for i in range(12):
        a,b=sig[2*i:2*i+2];n=2*i+1
        data.append([f'{n} / {n+1}',a['Net'],b['Net'],end(n,'Head')+' / '+end(n+1,'Head'),end(n,'Inverter')+' / '+end(n+1,'Inverter'),a['Function'],a['Flow']])
    table(34,125,[78,150,150,189,190,152,214],['P / R','Positive','Return','Head circuit','Appliance circuit','Role','Direction'],data,25.5,10.2)
    table(34,480,[108,120,155,162],['Link','Pin 1','Pin 2','Use'],
        [['J401','INV48_P','INV48_N','protected DC'],['J402','RC1','RC2','local NC only'],['J405','MON_PLUS','MON_RET','isolated monitor'],
        ['J403','absent','absent','expansion status'],['J406','locked blank','locked blank','H07 expansion']],27,10.5)
    note(598,480,559,'Cabinet view unavailable    /    supplier drawing required','J401 and J405 use dedicated returns. J404 uses twelve complete pairs. Key all three interfaces differently and keep behind independently proved shutters. No local frame bond, AC or PE through this interface. J402 cable loss can request operation. Its normally closed relay cannot serve as sole isolation.',162,True)
    note(34,666,1123,'AC05–17    /    qualified electrical design required','I1 records both K90002 and K90004 cuts and local monitoring. J90001 frame and PE interfaces require site-specific review. Do not assume a neutral, bond or PE arrangement. Keep the appliance disconnected. Require verified suffix, breaker and protection coordination, lugs, torques, spacings, outlet construction, chassis bonding, residual-current protection and shock testing.',112,True)
    finish()
def tests():
    page('H08    /    Acceptance record and stop conditions','10     /     OFFLINE CHECKS ONLY','Tests.csv   •   PodTests.csv   •   Challenges.csv   •   Tooling.csv   •   engineering/GATES.md')
    sub(34,110,'Draft fixture index     /     segregated passive articles, all instruments and limits subject to approval')
    data=[['FX-H01','H01 wire breakout and loose clip','16 × 16 identity with FX-H05. Then test protected jaw nodes by PodTests.csv.'],
          ['FX-H02','Station face and trunk simulator','Compare both directions and blind wells. Challenge S7 and S9 contacts one at a time.'],
          ['FX-H03','Head and carrier breakout','Identify four S05 lands. Verify bank taps, protected Kelvin polarity and return isolation.'],
          ['FX-H04','Standalone end cap','Measure four isolated code pairs. Check all other combinations open before mating.'],
          ['FX-H05','Preclosure source jig','Bare links only. Check 13 lead pairs and force / Kelvin segregation before attaching boards.'],
          ['FX-H06','Separated appliance connector coupon','Only passive isolated harness tests. Local AC and PE require separate qualified procedure.']]
    table(34,127,[113,315,695],['Fixture','Boundary','Required observation'],data,31,11)
    sub(34,379,'Proposed disposition rules')
    table(34,397,[205,918],['Review','Guard against false acceptance'],[
        ['Simple isolated wire','Only without intended impedance. Corrected reading plus uncertainty below 1 Ω. Open to every other circuit and case.'],
        ['Isolation','Reject any unintended continuity. Numeric leakage, test voltage and insulation class remain open. Never test through electronics.'],
        ['Force and contacts','Four-terminal resistance. Subtract fixture and bulk wire at measured temperature. Require approved contact and thermal budgets.'],
        ['Series loops','All intended contacts closed must reach the tail. Each contact open must independently interrupt the forward path.'],
        ['Polarity and pairing','Reject open, crossed K/J, swapped Kelvin, forced plug rotation, missing code, shared return or any alternate shield path.'],
        ['Stop','Any unknown, missing proof, uncalibrated channel, partial mate, damage, failed key or conflict keeps the assembly quarantined.']],26.5,10.8)
    note(34,608,546,'Digital checks','Synthetic faults challenge the expected identity matrix, series breaks and selected return isolation. They do not test workmanship or electrical safety. Never energize a rail or use a real battery, inverter, capacitor bank or connected board for these checks.',116)
    note(599,608,558,'No crimp, torque or pull release','Supplier drawings, approved dies, settings, strip windows, pull minima and lug torques are absent. Use Tooling.csv for missing records. Require independent inspection and signed authorization before any physical activity.',116,True)
    label(34,766,'Article / lot ____________________     Fixture ____________________     Calibration ____________________     Date ____________________     Review ____________________',11,'M',MUT,1120)
    finish()
def schedules():
    fx={r['Span']:r['Fixture'] for r in rows(D/'Tests.csv')}
    for i in range(0,len(spans),31):
        p=spans[i:i+31]
        page('Pin schedule    /    '+p[0]['Span']+'   through   '+p[-1]['Span'],'APPENDIX     /     COMPACT N3     •     '+str(i+1)+'–'+str(i+len(p))+' OF '+str(len(spans)),'Connections.csv and Ends.csv   •   read Detail before interpreting any row   •   scope units are station-specific')
        label(34,107,'Span/A and Span/B are end markers. A logical row is a circuit obligation. Series-only rows prohibit a direct wire. Empty cut cells have no cut definition.',11,'R',MUT,1123)
        table(34,126,[129,155,222,226,123,98,81,89],['Span','Circuit','From   /   A','To   /   B','Class','Evidence','Cut ID','Fixture'],
            [[r[k] for k in ['Span','Circuit','From','To','Class','Evidence','Cut_ID']]+[fx.get(r['Span'],'—')] for r in p],20.4,10.3)
        finish()
def alt():
    page('C01    /    Optional CAN tap inside J105A','ALTERNATE     /     OUTSIDE THE ACTIVE KIT AND STOCK COUNTS','Tap.csv    •    CAN-Alt.FCStd    •    TapFit.csv    •    TapAccess.csv    •    Delay.csv    •    B0131 and B0134 repeat ×3')
    sub(34,110,'Station section     /     looking +Y')
    box(34,129,389,629,PALE)
    def pos(x,z):return (58+x*12,712-z*9.8)
    def frame(x1,x2,z1,z2,clr,stroke):
        a,b=pos(x1,z2)
        box(a,b,(x2-x1)*12,(z2-z1)*9.8,clr,stroke)
    frame(6,28,22,56,WHITE,GRAY)
    frame(4,6,9,56,'C6D3D8',MUT)
    frame(6,28,5,9,'C6D3D8',MUT)
    frame(8,28,14,15.6,'90C9A8',TEAL)
    frame(6.55,12,22,25.65,MINT,TEAL)
    frame(9.25,10.45,12.55,13.95,'F1A158',ORANGE)
    q=defaultdict(list)
    for p in rows(D/'TapVertices.csv'):
        q[p['Part']].append([float(p[k]) for k in ['X','Y','Z','Axis_R_mm']])
    for key,clr in [('TH',BLUE),('SH',ORANGE)]:
        trace=[pos(p[0],p[2]) for p in rounded(q[key])]
        line(trace,clr,2)
        for pt in [trace[0],trace[-1]]:dot(*pt,3,clr,clr)
    label(152,203,'Trunk outlet',10,'B',BLUE)
    label(146,244,'A termination reserve',10,'B',MUT)
    label(154,289,'Through Ø1.8',10,'B',BLUE)
    label(154,307,'R7.2 trial',10,'R',MUT)
    label(156,478,'CT',10,'B',TEAL)
    label(201,509,'Branch Ø0.60',10,'B',ORANGE)
    line([(194,505),pos(7,20.8)],ORANGE)
    label(201,532,'R1.8',10,'R',MUT)
    label(222,570,'Control',9,'B',NAV)
    label(218,616,'Probe before base',10,'B',MUT)
    line([(212,613),pos(9.85,10.5)],MUT)
    label(222,647,'Base',9,'B',NAV)
    para(51,690,352,'Both lines overlap in projection. The incoming contact and internal tee are unresolved. A new rear insert is required. Do not add this geometry to the installed K01 assembly.',10.7,ORANGE)
    sub(447,110,'Relocate the takeoff     /     no change to the Control PCB')
    table(447,129,[84,81,107,91,85,83,89,89],['Signal','PCB','Exit Y','Jacket','CT','Foot','Branch','Spare'],
          [[r[k] for k in ['Net','PCB','Y','Jacket_mm','Takeoff_mm','Foot_mm','Branch_mm','Left_to_30_mm']] for r in rows(D/'Tap.csv')],25,10.5)
    para(447,229,704,'Lower exit X7 Z22. CT occupies X6.55–12, Y122.60–127.35, Z22–25.65. Reserve a 2.55 internal takeoff to each wire and a 2.15 joint path. CT is a protected twin junction concept. It consumes part of MECH_Trunk. The physical crimp layout is unknown.',11)
    sub(447,312,'Timing sensitivity    /    single branch and board trace')
    table(447,330,[82,158,93,90,82,81,123],['Line','Case','Wire mm','PCB mm','Echo ns','pF','% of 2 ns edge'],
          [[r[k] for k in ['Net','Case','Lead_mm','Board_mm','Echo_ns','Stub_pF','Pct_of_2ns_edge']] for r in rows(D/'Delay.csv')],22.3,10.1)
    para(447,557,700,'Assume 150 mm/ns in cable, 140 mm/ns on PCB and 120 Ω differential. Echo is round trip. The 2 ns edge is a sensitivity trial. Include transceiver, receiver, barrier and connectors before setting a limit.',10.8)
    note(447,613,709,'Access and clearance','Ø0.48 × 2.45 straight stem clears the two foot faces before S04. Verify J7403 before M06 with the full Ø0.90 gauge. SH to M06 is 0.85. The through pair has 0.616 clearance. Minimum CT to S18 is 0.55. No allocation for reverse-extraction tools, shields, a real barrel, strain relief or twisting. Validate separately at full tolerance.',136,True)
    finish()

if __name__=='__main__':
    overall();clamps();dock();loops();shunts();ribbon();bars();head();inverter();tests();schedules();alt()
    c.save()
