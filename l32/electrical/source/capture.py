"""Rebuild the L3.2 native KiCad 9 hierarchy and its local library from sheet definitions."""
from pathlib import Path
import sys, collections, csv, json, re, uuid, os
os.chdir(Path(__file__).resolve().parents[1])
inst='--instrument' in sys.argv
upgrade='--upgrade' in sys.argv
K=Path('instrument' if inst else 'upgrade' if upgrade else 'kicad')
K.mkdir(exist_ok=True)
def omit(n,r,status,fixture,big=False):
    if n=='S11' and not big:return True
    if fixture and n in {'M12','M13','M14','S18','M18'}:return True
    if status=='DNP' or n=='S03' or r in ('U2106','U2204','J490','F401','K8104','U8105','F8101','S8101','U8106','S3201','S3202'):return True
    if not fixture:return n=='FX01'
    if n in ('H01','H02','H03','H04','M05','S01','S02','S03','S04','S05','S06','S07','S08','S09','S10','M09','M10','M11'):return True
    if n=='M08' and r not in ('K8102','K8103','U8104','U8109','S8102'):return True
    return r in ('U404','K401','K402','Q401','Q402','R414','F401','J490')

L=Path('libraries')
PROJ='Instrument_L32' if inst else 'Upgrade_L32' if upgrade else 'Battery_L32'
def uid(x):return str(uuid.uuid5(uuid.NAMESPACE_URL,'L32/'+str(x)))
def q(x):return json.dumps(str(x),ensure_ascii=False)
def m(n):return f'{n*1.27:.4f}'.rstrip('0').rstrip('.')
def xy(x,y):return m(x)+' '+m(y)
def fx(size=1.27,j='',hide=False,b=False):
    return f'(effects (font (size {size} {size})'+(' (bold yes)' if b else '')+')'+(f' (justify {j})' if j else '')+(' (hide yes)' if hide else '')+')'
def prop(k,v,x=0,y=0,hide=False,size=1.27,j=''):
    return f'(property {q(k)} {q(v)} (at {xy(x,y)} 0) {fx(size,j,hide)})'
def norm(d):
    if isinstance(d,str):d={str(i+1):(s,s) for i,s in enumerate(d.split())}
    return {str(k):v for k,v in d.items()}
def alt(r):return re.sub(r'^([A-Z]+)2',r'\g<1>9',r)
S={}
class Sheet:
    def __init__(self,key,title,note):
        self.key=key;self.title=title;self.note0=note;self.groups=[];self.parts=[];self.nets=collections.Counter();S[key]=self
    def group(self,title):
        self.g=[];self.groups.append((title,self.g))
    def note(self,t):self.g.append(('note',t,1.4))
    def part(self,ref,value,pins,status='HOLD',kind='block'):
        if ref=='U3201':value='NTS-1700-148' if upgrade else 'NTS-450-148'
        pins=norm(pins)
        for p in pins.values():
            if p[1]: self.nets[p[1]]+=1
        a=(ref,value,pins,status,kind)
        self.parts.append(a);self.g.append(('part',a,((len(pins)+1)//2+3 if kind=='block' else 4)))
    def two(self,ref,value,a,b,status='HOLD'):
        typ=re.match('[A-Za-z]+',ref)[0]
        self.part(ref,value,{'1':('A' if typ=='D' else '1',a),'2':('K' if typ=='D' else '2',b)},status,typ)
from measurement import build
build(Sheet)
from interfaces import build as other
other(Sheet)
from changes import apply
apply(S,Sheet)
sys.path[:0]=['../protection','../clock']
import guard,clock_sheets,trip
class GuardSheet(Sheet):
    def part(self,ref,value,pins,*args,**kw):
        if ref=="U534":
            assert pins["3"][1]=="RESET_REQ_M"
            pins["3"]=("CLK1","BR_CLEAR")
        super().part(ref,value,pins,*args,**kw)
guard.build(GuardSheet)
clock_sheets.build(Sheet)
trip.build(Sheet)
sides={'M02P':{'AIN_POS':'K_P','AIN_NEG':'J_P'},'M02N':{'AIN_POS':'J_N','AIN_NEG':'K_N'}}
for name,mp in sides.items():
    for n in 'TH TL CS_N SCLK DIN DOUT DRDY TEMP_OK'.split():mp[n]=n+'_'+name[-1]
order='H01 M08 M02P M02N M03 M04 M06 M07 FX01 M05 H02 H03 H04 S01 S02 S03 S04 S05 S06 S07 S08 S09 S10 M09 M10 M11 M12 M13 M14 S18 M18 S11'.split()
def model(name):return S['M02' if name in sides else name]
names=[n for n in order if n in S or n in sides]+[n for n in S if n not in order+['M02']]
def ext(name,n):
    if name in sides:return sides[name].get(n,n if n in ('V3V3','V5','PGND') else name+'_'+n)
    return n
allnets=collections.defaultdict(set);refs={};bom=[];conn=[]
for name in names:
    s=model(name)
    for n in s.nets:allnets[ext(name,n)].add(name)
    for ref,val,pins,status,kind in s.parts:
        r=alt(ref) if name=='M02N' else ref
        assert r not in refs,(r,name,refs.get(r))
        refs[r]=name
        bom.append((name,r,'NTS-450-148 or NTS-1700-148' if r=='U3201' else val,status,*('omit' if omit(name,r,status,v,big) else 'review' for v,big in [(False,False),(True,False),(False,True)]),'NO'))
        for pn,(alias,n,*_) in pins.items():conn.append((name,r,pn,alias,ext(name,n) if n else 'NC'))
ports={name:sorted([n for n in model(name).nets if len(allnets[ext(name,n)])>1]) for name in names}
for name in names:
    print(name,len(ports[name]),'isolated labels:',*[n for n,c in model(name).nets.items() if c==1 and n not in ports[name]])
assert ports['M02P']==ports['M02N']
for fn,head,body in [('population','Sheet Ref Value Status Schematic Instrument Upgrade Orderable',bom),('intended_nets','Sheet Ref Pin Function Net',conn)]:
    with open(''+fn+'.csv','w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(head.split());w.writerows(body)
def stroke(w=0):return f'(stroke (width {w}) (type default))'
def rect(l,t,r,b,fill='none',w=.254):
    return f'(rectangle (start {xy(l,t)})(end {xy(r,b)}){stroke(w)}(fill(type {fill})))'
def line(pts,w=.254,fill='none'):
    return '(polyline (pts '+' '.join(f'(xy {xy(x,y)})' for x,y in pts)+f'){stroke(w)}(fill(type {fill})))'
def libpart(a):
    ref,val,pins,status,kind=a
    code='D_'+ref
    prefix=re.match('[A-Za-z]+',ref)[0]
    n=(len(pins)+1)//2
    h=3*(n-1)+4
    wid=min(28,max(12,round(max(len(p[0]) for p in pins.values())*1.05)+3))
    box=kind=='block'
    pos={}
    if box:
        art=rect(-wid,2,wid,2-h,'background')
        for i,pin in enumerate(pins):pos[pin]=(-wid-4 if i<n else wid+4,-(i%n)*3,4)
    else:
        pos={'1':(-6,0,3),'2':(6,0,3)}
        art=rect(-3,1,3,-1,'none')
        if kind=='C':art=line([(-3,0),(-.5,0)])+line([(.5,0),(3,0)])+''.join(line([(a,-1.45),(a,1.45)],.48) for a in (-.5,.5))
        if kind=='D':art=line([(-3,0),(3,0)])+line([(-1.4,1.45),(1.4,0),(-1.4,-1.45),(-1.4,1.45)])+line([(1.4,-1.45),(1.4,1.45)])
        if kind=='F':art+=line([(-3,0),(3,0)])
        if kind=='L':art=line([(-3,0),(-2,1),(-1,0),(0,1),(1,0),(2,1),(3,0)])
    top=4 if box else 2.4
    st=f'(symbol "L32:{code}" '+('(pin_names(offset 0.762))' if box else '(pin_numbers(hide yes))(pin_names(hide yes))')
    st+='(exclude_from_sim no)(in_bom yes)(on_board no)'+prop('Reference',prefix,0,top)+prop('Value','NTS assembly' if ref=='U3201' else val,0,-h if box else -top)+prop('Footprint','',hide=True)+prop('Datasheet','',hide=True)+prop('Status',status,hide=True)
    st+=f'(symbol "{code}_0_1" {art})(symbol "{code}_1_1" '
    for pin,(nm,net,*typ) in pins.items():
        x,y,l=pos[pin]; t=typ[0] if typ else 'passive'
        st+=f'(pin {t} line (at {xy(x,y)} {0 if x<0 else 180})(length {m(l)})(name {q(nm)} {fx(1.05)})(number {q(pin)} {fx(.94)}))'
    return code,st+'))',pos
lib={};rootid=uid('M01')
def sid(n):return uid('sheet/'+n)
class Page:
    def __init__(self,key,sz,title,note,symbols):
        self.key=key;self.i=0;self.seen=set()
        self.rows=[f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{uid(key)}")(paper "{sz}")(title_block(title {q(key+" / "+title)})(rev "L3.2")(company "48 V   /   Engineering review")(comment 1 "DESIGN STUDY    -    NO FABRICATION OR POWER"))(lib_symbols {symbols})']
        self.txt(14,16,key+'   /   '+title,2.65,True);self.txt(14,20,note,1.43)
    def u(self):self.i+=1;return f'(uuid "{uid(self.key+"/"+str(self.i))}")'
    def txt(self,x,y,t,z=1.35,b=False):
        self.rows.append(f'(text {q(t)}(exclude_from_sim no)(at {xy(x,y)} 0){fx(z,"left",b)}{self.u()})')
    def wire(self,x,y,X,Y):
        self.rows.append(f'(wire(pts(xy {xy(x,y)})(xy {xy(X,Y)})){stroke()}{self.u()})')
    def rule(self,x,y,w):
        self.rows.append(f'(polyline(pts(xy {xy(x,y)})(xy {xy(x+w,y)}))(stroke(width 0.4)(type default)(color 36 111 124 1))(fill(type none)){self.u()})')
    def stub(self,x,y,d,n,hier=False):
        if n==None:
            self.rows.append(f'(no_connect(at {xy(x,y)}){self.u()})');return
        X=x+d*4
        self.rows.append(f'(wire(pts(xy {xy(x,y)})(xy {xy(X,y)})){stroke()}{self.u()})')
        k='hierarchical_label' if hier and n not in self.seen else 'label'
        t='(shape bidirectional)' if k!='label' else ''
        self.seen.add(n)
        self.rows.append(f'({k} {q(n)}{t}(at {xy(X,y)} {180 if d<0 else 0}){fx(1.14,"right" if d<0 else "left")}{self.u()})')
    def save(self):
        tail='(sheet_instances(path "/"(page "1")))' if self.key=='M01' else ''
        (K/(PROJ if self.key=='M01' else self.key)).with_suffix('.kicad_sch').write_text('\n'.join(self.rows)+tail+'(embedded_fonts no))\n')
def size(w,h):
    for s,W,H in [('A4',233,165),('A3',330,233),('A2',467,330),('A1',662,467),('A0',936,662)]:
        if w<W-18 and h<H-46:return s,W,H
    raise ValueError((w,h))
for key,s in S.items():
    N=[name for name in names if model(name)==s]
    symbols={}
    for a in s.parts:
        code,st,pos=libpart(a)
        lib[code]=st;symbols[code]=pos
    heights=[sum(r[2]*3 for r in g) for _,g in s.groups]
    # Use two banks of two groups for small interface pages.
    double=(len(heights)==4 and sum(max(heights[j:j+2]) for j in (0,2))<=141)
    if double:sz,W,H='A3',330,233
    else:sz,W,H=size(len(heights)*105,31+max(heights))
    page=Page(key,sz,s.title,('INSTRUMENT    /    ' if inst else 'UPGRADE    /    ' if upgrade else 'COMPACT    /    ')+s.note0,'\n'.join(lib[c] for c in symbols))
    pitch=(W-24)//(2 if double else len(heights))
    for i,(title,g) in enumerate(s.groups):
        delta=round(max(heights[:2])+15) if double and i>=2 else 0
        x=int(12+((i%2 if double else i)+.5)*pitch);y=32+delta
        page.txt(x-pitch//2+3,26+delta,f'{i+1:02}     {title}',1.8,True)
        page.rule(x-pitch//2+3,28+delta,pitch-7)
        prev={}
        for mode,a,rows in g:
            if mode=='note':prev={};page.txt(x-pitch//2+3,y,a,1.24);y+=rows*3;continue
            ref,val,pins,status,kind=a;code='D_'+ref;box=kind=='block'
            pos=symbols[code];base=round(y+4)
            line0=f'(symbol(lib_id "L32:{code}")(at {xy(x,base)} 0)(unit 1)(exclude_from_sim no)(in_bom yes)(on_board no)(dnp {"yes" if omit(key,ref,status,inst,upgrade) else "no"}){page.u()}'
            line0+=prop('Reference',ref,x,base-(3.6 if box else 2.35))+prop('Value',val,x,base+(-min(t[1] for t in pos.values())+3.6 if box else 2.35))+prop('Status',status,x,base,True)
            for pn in pins:line0+=f'(pin "{pn}"{page.u()})'
            line0+=f'(instances(project "{PROJ}"'
            for name in N:line0+=f'(path "/{rootid}/{sid(name)}"(reference "{alt(ref) if name=="M02N" else ref}")(unit 1))'
            page.rows.append(line0+')))')
            nextprev={}
            for pn,(dx,dy,l) in pos.items():
                n=pins[pn][1];d=1 if dx>0 else -1
                # Link adjacent common rails on passive strings with a native wire.
                if not box and (dx,n) in prev:
                    page.wire(x+dx,base,x+dx+d*4,base)
                    last,count=prev[(dx,n)]
                    page.wire(x+dx+d*4,last,x+dx+d*4,base)
                    if count>0:page.rows.append(f'(junction(at {xy(x+dx+d*4,last)})(diameter 0)(color 0 0 0 0){page.u()})')
                else:page.stub(x+dx,base-dy,d,n,n in ports[N[0]])
                if not box:nextprev[(dx,n)]=(base,prev.get((dx,n),(None,-1))[1]+1)
            prev=nextprev
            y+=rows*3
    page.save()
# Each child port is local to the root instance. No global power symbols.
colcount=4
cols=[[] for _ in range(colcount)]
def height(name):return ((len(ports[name])+1)//2)*3+16
for i,n in enumerate(names):min(cols,key=lambda c:sum(map(height,c))).append(n)
sz,W,H=size(colcount*107,29+max(sum(map(height,c)) for c in cols))
p=Page('M01',sz,'Modular 48 V system    /    '+('Instrument only   -   no power' if inst else 'Upgrade  / one source template' if upgrade else 'Compact  / one source template'),'One station per repeated cell. S03 and field starter omitted. M12 branch limits, M13 latch, M14 cooling, S18 master and M18 local clock. No power or board transfer.','')
for i,col in enumerate(cols):
    x=int(12+(i+.5)*(W-24)/colcount);y=33
    for n in col:
        s=model(n);pins=ports[n];mid=(len(pins)+1)//2;ht=mid*3+5
        l=x-24;r=x+24
        row=f'(sheet(at {xy(l,y)})(size {xy(48,ht)})(exclude_from_sim no)(in_bom yes)(on_board no)(dnp no)(stroke(width 0.3)(type default))(fill(color 0 0 0 0.0000))(uuid "{sid(n)}")'
        row+=prop('Sheetname',n+' - '+s.title.replace('/','-'),l,y-2.5,False,1.4,'left')+prop('Sheetfile',s.key+'.kicad_sch',l,y+ht+2,False,1.15,'left')
        for j,pin in enumerate(pins):
            X=l if j<mid else r;Y=y+4+(j%mid)*3
            row+=f'(pin {q(pin)} bidirectional(at {xy(X,Y)} {180 if j<mid else 0}){fx(1.12,"left" if j<mid else "right")}{p.u()})'
            p.stub(X,Y,-1 if j<mid else 1,ext(n,pin))
        p.rows.append(row+f'(instances(project "{PROJ}"(path "/{rootid}"(page "{names.index(n)+2}")))))')
        y+=height(n)
p.save()
(L/'L32.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+'\n'.join(lib.values()).replace('"L32:D_','"D_')+')')
(K/'sym-lib-table').write_text('(sym_lib_table(version 7)(lib(name "L32")(type "KiCad")(uri "\u0024{KIPRJMOD}/../libraries/L32.kicad_sym")(options "")(descr "L3.2 review symbols")))')
project=json.load(open('/usr/share/kicad/template/kicad.kicad_pro'))
project['meta']['filename']=PROJ+'.kicad_pro'
project['sheets']=[[rootid,'M01']]+[[sid(n),n] for n in names]
classes={'Trunk':['SRC_SUM','BUS_RET','BUS48','TEE_P','SRC_SUM_B','BUS_RET_B'],'SafetyAux':['AUX12','AUX_R','SAFE_12V'],'Source':['PORT_P','PORT_N','BAT_RAW','PROT','LV_IN','BOOST_IN','LV_FAST','HV_LOCAL','BUS_TAP','PGND'],'Kelvin':['K_P','K_N','J_P','J_N','V_P','V_N','SNS_HI','SNS_LO'],'ClockPair':['CLK_A','CLK_B','CLK5_ISO','CLK_R_ISO'],'IsolatedLink':['CANH','CANL','RUN_A_P','RUN_A_N','RUN_B_P','RUN_B_N','HEALTH_R','DOCK_R']}
project['net_settings']={'meta':{'version':4},'classes':[{'name':c,'priority':i} for i,c in enumerate([*classes,'Default'])],'netclass_patterns':[{'netclass':c,'pattern':'/'+n} for c,nets in classes.items() for n in nets]}
(K/(PROJ+'.kicad_pro')).write_text(json.dumps(project,indent=2))
print(len(names)+1,'pages,',len(refs),'references')
