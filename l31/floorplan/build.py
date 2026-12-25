"""Standalone KiCad 9 drawing study. Uses only user drawing layers."""
import csv,os,re,subprocess
from collections import Counter
from pathlib import Path
import pcbnew as p
os.chdir(Path(__file__).resolve().parent)
b=p.BOARD()
b.GetDesignSettings().SetBoardThickness(p.FromMM(1.2))
print(p.GetBuildVersion())
edge,ink,data,warn=p.Dwgs_User,p.Cmts_User,p.Eco1_User,p.Eco2_User
vis=(edge,ink,data,warn)
V=lambda x,y:p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def group(n):
    global grp
    grp=p.PCB_GROUP(b);grp.SetName(n);b.Add(grp)
def add(s,l):
    s.SetLayer(l);b.Add(s);grp.AddItem(s)
def line(x,y,a,d,l=edge,t=.16):
    s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(V(x,y));s.SetEnd(V(a,d));s.SetWidth(p.FromMM(t));add(s,l)
def box(x,y,w,h,l=edge,t=.15):
    s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_RECT);s.SetStart(V(x,y));s.SetEnd(V(x+w,y+h));s.SetWidth(p.FromMM(t));add(s,l)
def text(x,y,msg,h=1.15,l=ink,center=False):
    s=p.PCB_TEXT(b);s.SetText(msg);s.SetTextSize(V(h*.90,h));s.SetTextThickness(p.FromMM(h*.14))
    if not center:s.SetHorizJustify(p.GR_TEXT_H_ALIGN_LEFT)
    s.SetTextPos(V(x,y));add(s,l)
def tab(x,y,width,title):
    text(x,y,title,1.38,edge);line(x,y+2.5,x+width,y+2.5,edge,.25)
def paragraph(x,y,lines):
    for i,t in enumerate(lines):text(x,y+i*4.3,t,1.12)
rows=list(csv.DictReader(open('../electrical/population.csv')))
scope={r['Ref']:r for r in rows if r['Sheet'] in ('M02P','M02N','M03','M05','M11','M10') and r['Schematic']=='review'}
placed={};areas={};rects={}
def start(card,x,y,w,h):
    global dx,dy,name
    dx=x;dy=y;name=card;areas[name]=(w,h);rects[name]=[]
    group(card);box(x,y,w,h,edge,.25)
def place(ref,x,y,w,h,height,src='placeholder',bridge=False):
    assert ref in scope and ref not in placed,ref
    assert x>=0 and y>=0 and x+w<=areas[name][0] and y+h<=areas[name][1],ref
    for other,u,v,a,d in rects[name]:
        assert x+w<=u or u+a<=x or y+h<=v or v+d<=y,(ref,other)
    if name.startswith('M02') and not bridge:
        assert x+w<=14 or x>=18,ref
    rects[name].append([ref,x,y,w,h])
    placed[ref]=[name,x,y,w,h,height,src]
    color=warn if src=='placeholder' else data
    box(dx+x,dy+y,w,h,color,.11 if src=='placeholder' else .23)
    text(dx+x+w*.5,dy+y+h*.5,ref,min(h*.45,(w-.2)/len(ref),1.3),ink,True)
group('Title and legend')
text(13,12,'L3.1    /    SOURCE ELECTRONICS',2.5,edge)
text(13,18,'A10   |   Physical allocation study   |   1 : 1 at A4   |   Dimensions in mm',1.23)
text(188,12,'HOLD     /     NO BOARD RELEASE',1.95,warn)
text(188,18,'User graphics only    /    No copper, outline, pads or placed footprints',1.18)
line(13,23,284,23,edge,.35)
tab(13,29,118,'01     Metrology cards    /    +Y components, X-Z view')
for k,(key,x) in enumerate([('M02P',13),('M02N',56),('M03',99)]):
    start(key,x,39,32,62)
    text(x,35,key+'   /   32 x 62',1.24,ink)
    box(x+1.5,39+56,29,4,edge,.12)
    text(x+16,39+58,'Carrier reserve',.86,edge,True)
    if k==2:continue
    def r(n):return re.sub(r'^([A-Z]+)2',r'\g<1>9',n) if k else n
    def put(n,*a,**kw):place(r(n),*a,**kw)
    for t in [14,18]:line(x+t,40,x+t,94,edge,.08)
    put('U201',10.1,3,11.8,12.93,3.55,'TI DFM0020A',True)
    put('U202',10.5,19,11,6,3.,bridge=True)
    put('U209',10.5,28,11,6,3.,bridge=True)
    put('U203',22.6,17.5,7.3,5.1,1.2,'TI PW0016A')
    for j,z in enumerate(('U204','U205','U206','U207','U208')):
        put(z,24.5,24+j*5.1,5.5,4.4,2.)
    for j,z in enumerate(('C201','C202','C203','C204','C205','C206')):
        w=3.2 if j%3==0 else 2.2
        put(z,9.5-w if j<3 else 22.5,8.5+(j%3)*2.4,w,1.5,1.5)
    for j,z in enumerate(('R201','R202','C207','R205','R213')):
        put(z,2.2,3+2.5*j,2.2,1.35,1.2)
    for j,z in enumerate(('R203','R204','C208','FB201')):
        put(z,27.5,4+2.5*j,2.35,1.4,1.2)
    for j,z in enumerate([f'R{i}' for i in range(206,213)]+[f'C{i}' for i in range(209,217)]+['D201','D202']):
        put(z,18.6+2.9*(j%2),34.8+1.8*(j//2),2.35,1.25,1.25)
    for j,z in enumerate(['TP201','TP202']):put(z,18.7+6*j,51,5.4,3.3,1.5)
    text(x+7,39+45,'LOGIC',.95,ink,True)
    text(x+7,39+48,'PGND',.76,ink,True)
    text(x+7,39+52,'4 mm lane >',.75,edge,True)
# M03. All other blocks remain unselected envelope assumptions.
m3=[r for r in scope if scope[r]['Sheet']=='M03']
chips=[r for r in m3 if r.startswith('U')]
for i,r in enumerate(chips):
    args=(6.95,5,1.75,'TI D0008A') if r=='U307' else (6.1,5.5,2.2)
    place(r,1+7.65*(i%4),2+6.6*(i//4),*args)
for i,r in enumerate(['K301','K302','J390']):place(r,1+10*i,29,9,5,3.3)
for i,r in enumerate(['TP301','TP302']):place(r,1+14.6*i,35.5,13,4,2.5)
for i,r in enumerate([r for r in m3 if r not in placed]):
    place(r,1+(i%8)*3.8,41+(i//8)*2.7,3.1,1.8,1.5)
group('Stack and constraints')
tab(144,29,63,'02    Stack    /    Y-Z section')
text(144,35,'7.50 pitch     /     1.20 substrate',1.22)
for j,k in enumerate(['P','N','V']):
    x=147+j*7.5
    box(x-1.5,39,1.5,62,edge,.09)
    box(x,39,1.2,62,ink,.18)
    box(x+1.2,39,3.8 if j<2 else 3.5,62,warn,.12)
    text(x+.6,104,k,.94,ink,True)
paragraph(172,42,['Front 1.50 each','Back 3.80 P and N','Back 3.50 M03','Gap 1.00 nominal','','U201 / U901','3.55 max height','0.25 margin','','No allowance for bow,','solder, adhesive,','carrier drift or vibration.'])
tab(215,29,69,'03    Package screen')
paragraph(215,36,['TI land span or maximum body','U201 / 901    11.80 x 12.93','U203 / 903     7.30 x 5.10','U307              6.95 x 5.00','U501            10.10 x 10.10','','Heavy box = supplier dimensions','Light box = unverified allocation','','All 140 metrology references','have a location hypothesis.','Only five have package evidence.','','No trace or barrier proof.','M10 remains unallocated.'])
group('Power notes')
tab(13,116,118,'04     M05 + M11    /    68 x 27 projection    /    one level')
start('M05+M11',13,125,68,27)
place('U501',1.5,1.5,10.1,10.1,1.2,'TI PHP0048C')
place('L501',42,1.5,24,24,22)
for i,label in enumerate(('C501','C502')):place(label,28.5,1.3+12.5*i,12,11.7,25)
for j,label in enumerate(('Q502','Q503','D503','D504','R501','R502')):
    place(label,13+(j%2)*7.3,1.5+8.1*(j//2),6.7,7.4,3.)
for j,label in enumerate(('Q501','D501')):place(label,1.5,12.8+6.4*j,10.1,5.5,3.5)
group('Study limits')
paragraph(87,126,['L501 trial 24 x 24','C501 / 502 trial 12 x 11.7','Power case sizes open.','','81.4 tall tray available.','Extra tiers need a','thermal and access study.'])
tab(144,116,140,'05    Decision    /    preserve the board-transfer hold')
paragraph(144,125,['The controller and switch region leave no demonstrated space for the complete stage.', 'The assumed rectangles do not include wiring, probe access, service reach, or insulation.', 'A two-level bridge and isolated spreader require new loss, loop and thermal evidence.', '', 'Require independent approval of every return, spacing class, pad map and proof path.', 'Confirm both 10 nF connections within 1 mm at actual pins. Check total command error', 'against 0.10 A at 4 A/V. The 25 mV limit covers all sources of error together.'])
for i,(k,val) in enumerate(rects.items()):
    w,h=areas[k]
    trial=sum(a*d for _,_,_,a,d in val)
    x=13+67*i
    line(x,164,x+61,164,edge,.25)
    text(x,169,k+'   /   '+str(len(val))+' locations',1.27,edge)
    text(x,174,f'{trial:.1f} of {w*h} mm2   |   {100*trial/(w*h):.1f}% occupied',1.02,ink)
line(13,182,284,182,edge,.3)
text(13,188,'L3.1   /   A10    +    L06     /     See allocation.csv and README.md for assumptions and omissions.',1.15)
text(213,188,'NONFABRICATION     /     STUDY ONLY',1.3,warn)
with open('allocation.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(('Sheet','Reference','Schematic value','Study','X mm','Y mm','Width mm','Depth mm','Max or trial height mm','Basis'))
    for ref,r in scope.items():
        w.writerow([r['Sheet'],ref,r['Value']]+placed.get(ref,['','','','','','','UNALLOCATED']))
print(Counter(v[0] for v in placed.values()),'Unallocated',len(scope)-len(placed))
fn='L31_space_study.kicad_pcb'
p.SaveBoard(fn,b)
loaded=p.LoadBoard(fn)
assert not list(loaded.GetFootprints()) and not list(loaded.GetTracks()) and not list(loaded.Zones())
assert all(x.GetLayer() in vis for x in loaded.GetDrawings())
print(len(list(loaded.GetDrawings())),'graphics,',len(list(loaded.Groups())),'groups')
subprocess.run(['kicad-cli','pcb','export','pdf','--mode-single','--layers',','.join(b.GetLayerName(i) for i in vis),'--black-and-white','-o','L31_space_study.pdf',fn],check=True)
