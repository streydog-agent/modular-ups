"""Rebuild the DP1 illustrated review from CSVs and native-project views.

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

offers=rows('magnetics/Offers.csv')
cost=rows('magnetics/Cost.csv')
sources={r['id']:r['url'] for r in rows('magnetics/Sources.csv')}
trials=[r for r in rows('analysis/Waveforms.csv') if r['vin_V']=='24' and r['probe']=='trial']
native={r['board']:r for r in rows('kicad/Native.csv')}
for b in native.values():
    assert all(b[k]=='0' for k in ('ERC','DRC','unconnected','parity','refilled_DRC'))
assert [r['nom_uH'] for r in trials]==['4.7','10','15']
assert [r['line_USD'] for r in cost[:3]]==['50.34','57.30','50.34']
pick=[r for r in cost if r['basis']=='DP1']
assert [r['line_USD'] for r in pick]==['57.30','25.56','16.04']
assert [r['MPN'] for r in cost[:3]]==['AGP2923-472KL','AGP2923-103KL','AGP2923-153KL']
ti='https://www.ti.com/lit/ds/symlink/lm5170-q1.pdf'

def offer(r):
    return next(o['source'] for o in offers if o['MPN']==r['MPN'] and o['SKU']==r['SKU'])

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
N='#102C3A';G='#006D67';M='#405965';B='#244D68';I='#A6401F';WHITE='#FFFFFF'
SEA='#75E2CA';LIGHT='#ECF5F3';RULE='#C5D7D7';PEACH='#FFECE0';DIM='#BAD1D5'
W,H=900,620
pdf=out/'DP1-Review.pdf'
c=Canvas(str(pdf),pagesize=(W,H),invariant=1,pageCompression=1)
c.setTitle('DP1 | Dual-phase LM5170-Q1 source for the modular UPS')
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
    tag(40,32,'DP1    /    MODULAR UPS');txt(860,32,section,10.3,'B',M,'right')
    line(40,44,860,44)
    txt(40,86,title,28,'B')
def end(id,source):
    line(40,576,860,576)
    txt(40,599,'HOLD    /    OFFLINE REVIEW',9.3,'B',I)
    txt(212,599,source,9.3,'M',M)
    txt(860,599,f'{id:02}    /    09',9.3,'B',N,'right')
    c.showPage()
def block(x,y,title,body,w=360,s=12,lead=17,co=N):
    txt(x,y,title,14,'B',co)
    return para(x,y+22,body,w,s,lead)
def arrow(x,y,X,Y):
    line(x,y,X,Y,G,1.3)
    line(X-6,Y-3,X,Y,G,1.3);line(X-6,Y+3,X,Y,G,1.3)

# 1. Cover
chapter(1,'Dual-phase source module')
rect(0,0,W,H,N)
img('Station',361,55,539,470)
txt(35,43,'DP1    /    MODULAR UPS',11,'B',SEA)
txt(35,120,'Dual-phase',39,'B',WHITE)
txt(35,168,'LM5170-Q1',39,'B',WHITE)
txt(35,208,'Three sources, six phases',20,'M',WHITE)
line(35,239,324,239,'#4F727C')
txt(35,278,'2 × 10 µH',27,'B',SEA)
txt(35,301,'Coilcraft AGP2923-103KL per source',12.8,'M',WHITE)
para(35,343,'Two 100 kHz channels share a current request. Each removable source keeps its Power and Control boards and a fixed clock slot.',285,13,19,DIM)
txt(35,455,'$57.30',24,'B',WHITE)
txt(35,478,'Six inductors across the three sources',11.7,'M',DIM)
txt(35,499,'US catalog prices  /  26 Dec 2026',10.5,'M',DIM)
txt(362,548,'FreeCAD source cutaway. Covers and selected hardware hidden.',10,'M',DIM)
rect(0,565,W,55,'#091F2A')
txt(35,598,'HOLD',12,'X','#FFBB91')
txt(99,598,'450 W AC is a design target. No operating point, fabrication or powered work is approved.',11.8,'M',WHITE)
c.showPage()

# 2. Pricing
start(2,'01    /    SELECTION AND COST','The 10 µH pair costs $2.32 more per source')
para(40,116,'Mouser US via ECIA TrustedParts on 26 December 2026. All three use the AGP2923 body and a maximum 2.60 mΩ DC resistance at 25 °C. Underlined part numbers open the catalog records.',813,12.3,18)
positions=[50,201,286,397,518,631,741,845]
labels=['Coilcraft part','L','Stock','Each','Pair','Six','10% drop','30% drop']
for j,(x,t) in enumerate(zip(positions,labels)):txt(x,167,t,10.7,'B',M,'left' if j==0 else 'right')
line(40,178,860,178)
for i,r in enumerate(cost[:3]):
    y=201+35*i
    if i==1:rect(40,y-23,820,35,LIGHT)
    link(50,y,r['MPN'],offer(r),11.7,'B' if i==1 else 'M')
    for x,t in zip(positions[1:],[trials[i]['nom_uH']+' µH',format(int(r['stock']),','),'$'+r['unit_USD'],
               f"${float(r['unit_USD'])*2:.2f}",'$'+r['line_USD'],['63','30','20.5'][i]+' A',['72','37','24.5'][i]+' A']):
        txt(x,y,t,12,'B' if i==1 else 'M',G if i==1 else N,'right')
    line(40,y+12,860,y+12)
link(40,304,'Coilcraft 932',sources['A'],10.4)
txt(114,304,'lists these inductance reductions at 25 °C. The drop currents do not establish a hot operating limit.',10.4,'R',M)
txt(40,349,'Three priced lines for one kit',17,'B')
seg=[float(r['line_USD']) for r in pick];xx=40
for z,v,color in zip(('Coils','MOSFETs','Shunts'),seg,(G,B,'#A84C25')):
    w=480*v/sum(seg)
    rect(xx,366,w,30,color);txt(xx+w/2,386,'$%.2f'%v,11.4,'B',WHITE,'center');xx+=w
for i,r in enumerate(pick):
    y=423+29*i
    link(40,y,r['MPN'],offer(r),11.3)
    txt(188,y,r['vendor'],11.5,'M')
    txt(268,y,['6 × $9.55','12 × $2.13','10 × $1.604'][i],11.5,'M')
    txt(520,y,['Inductors','Bridge MOSFETs','5 mΩ shunts'][i],11.5,'M',M,'right')
line(40,495,520,495)
txt(40,522,'Partial subtotal',13,'B')
txt(520,522,'$98.90',17,'B',G,'right')
txt(40,546,'Excludes boards, other parts, mounting, labor, shipping and taxes.',10.8,'M',M)
block(555,349,'One spare saves $5.65','Nine shunts cost $21.69. Ten at the next break cost $16.04. The kit needs three per source.',300,11.8,17)
block(555,434,'Supplier questions remain','Confirm the 5 mΩ factory option, lot and terminal rating. Listings and Bourns revisions disagree on 3 W versus 4 W. Confirm off-board inductor mounting and hot bias behavior with Coilcraft.',302,11.8,17)
link(555,551,'Bourns CSS4J',sources['R'],10.6)
link(660,551,'Infineon BSC035N10NS5',sources['F'],10.6)
end(2,'magnetics/   Offers.csv, Cost.csv, Sources.csv, Windings.csv')

# 3. Waveform screen
start(3,'02    /    POWER STAGE','Why the lowest ripple loses the comparison')
para(40,115,'One source at 24 V stage input and a 49.75 V switching span. The 240 W comparison uses 88% efficiency to set an 11.364 A input demand. Each phase switches at 100 kHz and carries half the mean current.',820,12.3,18)
colors=[I,G,B]
for col in range(2):
    x=68+col*423;y=313;gw=352;gh=122
    txt(x-28,168,['One winding','Sum of both windings'][col],13.8,'B')
    txt(x+gw,168,'Current, A',10.5,'M',M,'right')
    for amp in range(0,21,5):
        yy=y-gh*amp/20
        line(x,yy,x+gw,yy);txt(x-9,yy+3,str(amp),9.5,'M',M,'right')
    for t in range(0,11,2):
        xx=x+t*gw/10
        txt(xx,y+16,str(t),9.5,'M',M,'center')
    txt(x+gw/2,346,'Time in one period, µs',10.6,'M',M,'center')
    for i,r in enumerate(trials):
        on,off,lo,pk=[float(r[k]) for k in ('on1_us','off1_us','min1_A','peak_A')]
        def current(t):
            u=t%10
            return lo+(pk-lo)*max(0,min(u/on,1-(u-on)/off))
        times=sorted(set([0,10,on,on+off,5,(5+on)%10,(5+on+off)%10]))
        prev=None
        for t in times:
            a=current(t)+(current(t+5) if col else 0)
            pt=(x+t*gw/10,y-gh*a/20)
            if prev:line(*prev,*pt,colors[i],2.3 if i==1 else 1.7)
            prev=pt
xs=[57,152,233,316,400,495]
for j,(x,t) in enumerate(zip(xs,['Marked','Trial L','Mode','Peak A','RMS A','Sum A pp'])):
    txt(x,380,t,10.2,'B',M,'left' if j==0 else 'right')
line(40,389,507,389)
for i,r in enumerate(trials):
    y=409+27*i
    dot(46,y-4,4,colors[i])
    txt(57,y,r['nom_uH']+' µH',11.2,'B',colors[i])
    for x,t in zip(xs[1:],[r['eff_uH']+' µH',r['leg1']]+['%.3f'%float(r[k]) for k in ('peak_A','rms_leg_max_A','pp_LV_A')]):
        txt(x,y,t,11.2,'B' if i==1 else 'M',N,'right')
    line(40,y+9,507,y+9)
para(40,495,'Trial L uses nominal L × 0.90 for tolerance × 0.90 for bias. Peak and RMS refer to each winding. In discontinuous mode (DCM), the winding idles at zero. At 15 µH it conducts continuously (CCM).',462,11.4,16)
block(537,380,'Current limiting changes the choice','At 4.7 µH the peak exceeds the 14.015 A early clipping estimate. The 15 µH part loses 30% of its inductance at 24.5 A, below the 27 A transient study point.',323,11.6,16)
para(537,475,'The 10 µH trial cuts ripple by 81.5% versus 4.7 µH. R518 at 76.8 kΩ falls inside its modeled 74.64 to 88.35 kΩ window. A 10% drop in the 30 A bias point would erase the 3 A margin.',323,11.6,16,G,'M')
end(3,'analysis/   Waveforms.csv, Corners.csv, Transfer.csv, Loop.csv')

# 4. Native project guide. Reference markers follow the footprint centres.
start(4,'03    /    KICAD 9    /    VIEWS AT DIFFERENT SCALES','One Control board and one Power board per source')
boards=[('Control',40,195,'Control   /   front','70 × 106 mm'),
        ('Power',275,274,'Power   /   front','68 × 56 mm'),
        ('Power-back',585,274,'Power   /   rear','Mirrored')]
parts={(r['board'],r['reference']):r for r in rows('kicad/Parts.csv')}
for n,x,w,title,detail in boards:
    tag(x,121,title.upper());txt(x+w,121,detail,10.1,'M',M,'right')
    b='Control' if n=='Control' else 'Power'
    xx,yy,ww,hh=img(n,x,136,w,270,True)
    def mark(key,id,dx=0,dy=0):
        r=parts[b,key]
        fx=float(r['u_mm'])/(70 if b=='Control' else 68)
        fy=float(r['v_mm'])/(106 if b=='Control' else 56)
        px=xx+ww*((1-fx) if n.endswith('back') else fx)+dx;py=yy+hh*fy+dy
        dot(px,py,8.5,N,WHITE);txt(px,py+3.3,id,9.3,'B',WHITE,'center')
    if n=='Control':mark('U1801','1');mark('R501','2');mark('J562','3')
    if n=='Power':mark('R591','4');mark('R592','5');mark('Q503','6',17);mark('Q603','7',17)
    if n=='Power-back':mark('U501','8');mark('J589','9');mark('J591','10');mark('J592','11')
for b,x,rows_ in [('Control',40,['1   U1801 isolated clock RX','2   R501 total current','3   J562 feed to Power']),
                 ('Power',275,['4 / 5   R591 and R592 phase shunts','6   Q503 high and Q502 low on SW1','7   Q603 high and Q602 low on SW2']),
                 ('Power',585,['8   U501 dual-channel LM5170-Q1','9   J589 input before the split','10 / 11   J591 and J592 to L501 and L502'])]:
    for j,t in enumerate(rows_):txt(x,431+17*j,t,10.9,'M')
line(40,483,860,483)
for k,x in [('Control',40),('Power',317)]:
    b=native[k]
    txt(x,506,k+'   /   six copper layers',12.5,'B')
    txt(x,528,'{:,} footprints, {:,} tracks, {:,} vias'.format(*(int(b[q]) for q in ('footprints','tracks','vias'))),11.4,'M',M)
txt(585,506,'ERC, DRC and parity',12.5,'B')
para(585,528,'Zero reported issues at project settings, including after refilling copper zones.',272,11.3,16)
txt(40,555,'Extra rules flag 30 filter mismatches and two holes in C502’s courtyard. No fasteners through D503 or D504.',10.1,'R',M)
end(4,'kicad/   Native.csv, Parts.csv, Pins.csv, drawings/      package/   Warnings.csv')

# 5. Mechanical integration
start(5,'04    /    FREECAD 1.0','Four separate conductors connect the two coils')
img('Exploded',40,110,363,325)
tag(40,456,'L501 AND L502    /    EXPLODED VIEW')
para(40,480,'Each 37 g inductor sits on a dielectric bed and an aluminum pedestal. PEEK stays and a terminal yoke support the body. The coils need no additional PCB.',364,11.8,17)
tag(434,129,'CONTROL TO POWER')
txt(434,155,'R501    /    J562    /    J589',16,'B')
para(434,177,'R501 measures the total before the split. J589 is the common feed. Each phase then has its own Kelvin shunt and switch node.',415,11.8,17)
for i,(shunt,feed,coil,ret,sw) in enumerate([('R591','J591','L501','J551','SW1'),('R592','J592','L502','J590','SW2')]):
    y=247+55*i
    rect(433,y-23,427,41,LIGHT)
    for k,t in enumerate((shunt,feed,coil,ret,sw)):
        xx=470+88*k
        txt(xx,y+2,t,12.5,'B',G if k==2 else N,'center')
        if k!=4:arrow(xx+28,y-2,xx+58,y-2)
block(434,363,'Formed copper and joint access','The four 3.2 × 0.30 mm strips need insulation, retention and joint qualification. The common feed adds a fifth strip. The closed assembly blocks straight probe access to all ten terminations.',416,11.8,17)
block(434,468,'Nominal fit leaves little movement','A 0.45 mm shift can hit M06 and exceed a blade slot by 0.06 mm. At maximum width only 0.015 mm remains per side. The 0.20 mm bed compression allowance falls short of 0.51 mm height variation.',416,11.8,17)
end(5,'mechanical/   Source.FCStd, Formed.csv, Access.csv, Stacks.csv, Adverse.csv')

# 6. Fixed slot timing
start(6,'05    /    SYNCHRONIZATION','Each physical source keeps its two phase slots')
para(40,115,'The head distributes one isolated 100 kHz reference. Each station delays its own SYNCIN pulse. U501 sets its second channel 180° later. The 90° SYNCOUT return serves only the local monitor. Tick 167 wraps from 1,167.',818,12.3,18)
for x,t,co in [(43,'CH1 / SYNCIN',G),(179,'CH2',B),(260,'SYNCOUT monitor',I)]:
    dot(x+3,163,4.1,co);txt(x+14,167,t,10.4,'B',co)
txt(860,167,'One 10 µs cycle   /   1,000 ticks of 10 ns',10.4,'M',M,'right')
def pos(t):return 178+t*.65
for j in range(7):
    x=pos(j*1000/6)
    line(x,184,x,331,RULE,.8,[2,3])
    txt(x,350,str(60*j)+'°',10.6,'M',M,'center')
for i,(a,b,d) in enumerate([(0,500,250),(333,833,583),(667,167,917)]):
    y=205+54*i
    txt(40,y+3,'Source '+str(i+1),12,'B')
    line(pos(0),y,pos(1000),y,'#9AAFB4',1.2)
    for t,v,label in [(a,G,'CH1'),(b,B,'CH2'),(d,I,'FB')]:
        x=pos(t)
        dot(x,y,6,v,WHITE)
        txt(x,y-11,str(t),10.8,'B',v,'center')
    if i==1:txt(40,y+19,'Cold vacancy removes both',9.3,'M',I)
line(40,370,860,370)
block(40,400,'A vacancy leaves a gap','With source 2 cold and isolated, ticks 333 and 833 remain empty. The through-line and physical identities must remain valid. Live loss, a missing board or a leg fault requires a latched stop.',385,11.8,17)
block(463,400,'Clock return cannot prove conversion','A forged return and a reversed pair can pass the model. Both switching nodes, gates and signed winding currents need independent observation. Keep EN1 and EN2 low while clocks change.',393,11.8,17)
para(40,508,'The three-source spacing estimate falls from 1.667 µs to 1.281 µs after relative timing error. This is a rising-edge interval. It gives no gate dead-time guarantee.',385,11.5,16,G,'M')
link(463,510,'TI LM5170-Q1, Table 8-1',ti,11.5,'B')
para(463,532,'OPT ties to VCCA_D. The model discards 64 launches, then requires 16 consecutive valid returns.',393,11.4,16)
end(6,'sync/   Timing.svg, Phases.csv, Vacancies.csv, Witness.csv')

# 7. Three source kit
start(7,'06    /    KIT INTEGRATION','Three identical modules fit the nominal case model')
img('Packed',40,109,396,348)
img('Deployed',462,109,398,348)
tag(40,481,'PACKED    /    TOP TRAY, LID HIDDEN')
tag(462,481,'DEPLOYED    /    DRY CARRIER AND THREE STATIONS')
para(40,504,'The nominal 314 × 282 × 224 mm case is 19.835 L. Independent upper tolerances reach 20.069 L, above the 20 L target. Batteries and spares are separate.',392,11.8,17)
para(462,504,'Three stations at 86 mm pitch retain two PCBs each. The 1,964 installation envelopes left unplaced in K01 remain unresolved. Views hide selected parts for clarity.',393,11.8,17)
end(7,'mechanical/   Packed.FCStd, Deployed.FCStd, Case.csv, *Audit.csv')

# 8. Hardware limits
start(8,'07    /    THERMAL AND COPPER REVIEW','The installed cooling path fails the thermal model')
img('C02',40,107,360,271)
tag(40,400,'C02    /    EXPERIMENTAL COOLING ASSEMBLY')
para(40,423,'The exploded view shows a separate trial cap over the Power board. It replaces the installed upper bridge in a prototype model only. No tested thermal result is available.',357,11.8,17)
para(40,508,'The model puts 4.896 W into each low switch, including the full switching loss allowance. Temperatures depend on the assumed roof and interface properties.',365,11.2,16,M)
tag(434,124,'Q502 JUNCTION TEMPERATURE    /    125 °C TARGET')
thermal=rows('mechanical/Bridge.csv')
for j,(variant,test,label) in enumerate([('installed','screen','Installed, 60 °C roof'),('CoolingTrial','screen','Trial, 60 °C roof'),
                                         ('CoolingTrial','hot','Trial, 70 °C roof'),('CoolingTrial','adverse','Trial, adverse at 70 °C')]):
    t=float(next(r['Q502_C'] for r in thermal if r['cap']==variant and r['case']==test))
    y=163+37*j
    txt(434,y,label,10.7,'M',M)
    rect(584,y-10,t*1.27,11,I if t>125 else G)
    txt(857,y,'%.1f °C'%t,11.4,'B',I if t>125 else G,'right')
line(584+125*1.27,139,584+125*1.27,282,N,1.1,[3,2])
line(434,296,860,296)
block(434,326,'Copper resistance exceeds the allowance','At 100 °C, strips plus partial low-side paths reach 4.703 and 4.062 mΩ against 4 mΩ per leg. A separate return model diverts 1.130 A through J571 and J671. An open main strap could overload this bias wire.',418,11.8,17)
block(434,451,'Command range depends on contact wear','At 24 V and 240 W DC, adding PCB paths, the main return and 100 µΩ per joint raises the clean boost estimate from 11.463 to 11.518 A. Worn contacts require 11.886 A. That exceeds the 11.680 A nominal command range.',418,11.8,17)
end(8,'mechanical/   Bridge.csv, C02.FCStd      review/   Balance.csv, Sheets.csv')

# 9. Release review
start(9,'08    /    ENGINEERING DISPOSITION','450 W AC remains a design target')
para(40,116,'The board checks and assembly models support a design review. The following electrical limits block release even if the represented geometry fits. Every value below is a calculation or an assumed threshold.',817,12.2,18)
for i,(left,right,source) in enumerate([
    ('Current extinction','A single 32 V short starting at 20 A with 8.1 µH and 1 µF reaches the 27 A study point in 1.151 µs. No end-to-end shutdown proof meets it. Clock supervision cannot interrupt a shorted switch.','Failure.csv, Arrest.csv'),
    ('Local overvoltage','With two 27 A peaks and 2 µs delay the model reaches 51.734 V. Opening R580 can isolate C502 and raise the estimate to 69.534 V. Prove feeder integrity, dump energy and independent shutdown.','Loss.csv, Reservoir.csv'),
    ('Aggregate pickup','At three 24 V posts, 450 W with reserve needs 12.021 A per source. The modeled total current exceeds the early trip threshold by 7.20 mV at the sense input. A favorable 28 V example cannot establish general capability.','Equal.csv, Transfer.csv'),
    ('Stability and loss','The input impedance ratio reaches 10.83, above the decoupling test threshold of 1. Confirm stability through discontinuous operation, converter loading and removal. Measure shunt error and winding loss.','Loop.csv, Sampled.csv')]):
    y=157+79*i
    line(40,y,860,y)
    txt(40,y+25,left,13.6,'B')
    txt(40,y+46,source,9.7,'M',M)
    para(248,y+24,right,606,11.7,16.4)
rect(40,480,820,78,PEACH)
txt(55,503,'Keep JP602, R535, R546, R8405 and R8408 open.',13.3,'B',I)
txt(55,524,'No ordering, assembly, firmware programming, battery connection or energized operation.',11.8,'M',N)
txt(55,544,'Open dual-phase/README.md for project paths, evidence and offline verification commands.',11.5,'M',N)
end(9,'analysis/   Electrical models and assumptions      review/   Independent checks')
c.save()

with fitz.open(pdf) as doc:
    assert len(doc)==9 and len(doc.get_toc())==9
    expected={offer(r) for r in cost[:3]+pick}|{sources[i] for i in ('A','F','R')}|{ti}
    actual={link['uri'] for p in doc for link in p.get_links()}
    assert actual==expected
    doc[0].get_pixmap(matrix=fitz.Matrix(2,2)).save(out/'DP1-Source.png')
    print(pdf,len(doc),'pages',len(expected),'unique source URLs')
