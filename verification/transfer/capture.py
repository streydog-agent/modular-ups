"""Capture and replay the two T4 selector sheets without touching another revision.

The root and the other sheet definitions remain native KiCad sources. Inputs
here are the root port order, referenced source URLs and this design. A replay
compares both complete native sheets and their library, part and pin entries.
"""
import argparse
import csv
import io
from pathlib import Path
import re
import uuid

HERE=Path(__file__).resolve().parent
P=HERE.parents[1]/'electronics'/'distribution'/'SharedHead'
proj='SharedHead'
pruuid='aa94dbf5-2f2e-598b-bbd9-bd092cde1336'
outputs={}


def read(path):
    with path.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))


def uid(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'modular-ups/transfer/T4/'+s))
def serial(n=1):
    serial.i+=n
    return uid('item-'+str(serial.i))
serial.i=0
def num(d):return f'{d:.5f}'.rstrip('0').rstrip('.') if d else '0'
def xy(x,y):return num(x)+' '+num(y)
def eff(size=1.3,just='',bold=False,color='',hide=False):
    return '(effects(font(size '+xy(size,size)+')'+('(bold yes)' if bold else '')+('(color '+color+' 1)' if color else '')+')'+('(justify '+just+')' if just else '')+('(hide yes)' if hide else '')+')'
def prop(k,v,x,y,size=1.3,bold=False,hide=False):
    return f'(property "{k}" "{v}"(at {xy(x,y)} 0){eff(size,bold=bold,hide=hide)})'
def wire(x1,y1,x2,y2):
    return f'(wire(pts(xy {xy(x1,y1)})(xy {xy(x2,y2)}))(stroke(width 0)(type default))(uuid "{serial()}"))'
def label(name,x,y,side=1,hi=False,identity=None):
    key='hierarchical_label' if hi else 'label'
    return f'({key} "{name}"'+('(shape passive)' if hi else '')+f'(at {xy(x,y)} {0 if side==1 else 180})'+eff(1.62,'left' if side==1 else 'right')+f'(uuid "{identity or serial()}"))'
def txt(s,x,y,size=1.94,bold=False,color='30 51 77'):
    return f'(text "{s}"(exclude_from_sim no)(at {xy(x,y)} 0){eff(size,"left",bold,color)}(uuid "{serial()}"))'
def rule(x,y,w,th=.45,color='11 105 112'):
    return f'(polyline(pts(xy {xy(x,y)})(xy {xy(x+w,y)}))(stroke(width {num(th)})(type default)(color {color} 1))(fill(type none))(uuid "{serial()}"))'
plist={};lib={};url={r['Source']:r['URL'] for r in read(HERE/'Data.csv')}
def graphline(*pts,width=.22):
    return '(polyline(pts'+''.join(f'(xy {xy(*p)})' for p in pts)+')(stroke(width '+num(width)+')(type default))(fill(type none)))'
def box(x,y):
    return '(rectangle(start '+xy(-x,y)+')(end '+xy(x,-y)+')(stroke(width 0.23)(type default))(fill(type background)))'
def pinsym(name,ref,pins,length=3.81):
    """pins are number, label, kind, x, y, rotation."""
    return '(symbol "'+name+'_1_1"\n'+''.join(f' (pin {k} line(at {xy(x,y)} {d})(length {num(le)})(name "{v}"{eff(1.42)})(number "{n}"{eff(1.24)}))\n' for n,v,k,x,y,d,le in pins)+')'
def symbol(name,ref,mpn,foot,ds,typ,names,width=14):
    width=1.27*round(width/1.27)
    pp=[]
    head=ref[0]
    hide=typ in ['R','C','F','D','SCH']
    prefix='(pin_names '+('(hide yes)' if hide else '(offset 0.75)')+')'+('(pin_numbers(hide yes))' if typ in ['R','C','F'] else '')+'(exclude_from_sim no)(in_bom yes)(on_board yes)'
    if typ in ['R','C','F','D','SCH']:
        end=3.81 if typ!='C' else 1.016
        g=3.81
        xx=7.62
        pp=[('1',names[0][0],'passive',-xx,0,0,xx-end),('2',names[1][0],'passive',xx,0,180,xx-end)]
        graphic=box(end,1.27)
        if typ=='F':graphic+=graphline((-end,0),(end,0))
        if typ=='C':graphic=graphline((-end,2.54),(-end,-2.54),width=.4)+graphline((end,2.54),(end,-2.54),width=.4)
        if typ=='D':graphic=graphline((-end,0),(-2.54,0))+graphline((2.54,0),(end,0))+graphline((-2.54,-2.1),(-2.54,2.1),(2.54,0),(-2.54,-2.1))+graphline((2.54,-2.1),(2.54,2.1))
        if typ=='SCH':graphic=graphline((-end,0),(-2.54,0))+graphline((2.54,0),(end,0))+graphline((-2.54,-2.1),(-2.54,2.1),(2.54,0),(-2.54,-2.1))+graphline((2.54,-2.1),(2.54,2.1))+graphline((1.8,-2.1),(2.54,-2.1))+graphline((2.54,2.1),(3.3,2.1))
        ht=4.06
    elif typ=='SW':
        pp=[('1','COM','passive',-10.16,0,0,5.08),('2','NC','passive',10.16,2.54,180,5.08),('3','NO','passive',10.16,-2.54,180,5.08)]
        graphic=graphline((-5.08,0),(5.08,2.54),width=.35)+graphline((4.5,-2.54),(5.08,-2.54),width=.45)
        ht=6.5
        prefix=prefix.replace('(pin_names (offset 0.75))','(pin_names (hide yes))')
    elif typ in ['FET','FET8']:
        pp=[(str(i),'S','passive',-11.43,0,0,3.81) for i in [1,2,3]]
        pp.append(('4','G','input',0,-10.16,90,3.81))
        pp.extend((str(i),'D','passive',11.43,0,180,3.81) for i in ([5] if typ=='FET' else [5,6,7,8]))
        graphic=graphline((-7.62,0),(-3.81,0),(-3.81,-2.54))+graphline((7.62,0),(3.81,0),(3.81,-2.54))
        for a in (-3.81,0,3.81):
            graphic+=graphline((a-1.25,-2.54),(a+1.25,-2.54),width=.38)
        graphic+=graphline((-5.08,-3.81),(5.08,-3.81),width=.32)+graphline((0,-3.81),(0,-6.35))
        graphic+=graphline((-3.81,0),(-3.81,3.81),(3.81,3.81),(3.81,0),width=.20)
        graphic+=graphline((-1.27,5.08),(-1.27,2.54),(1.27,3.81),(-1.27,5.08))+graphline((1.27,2.54),(1.27,5.08))
        ht=8.0
        prefix=prefix.replace('(pin_names (offset 0.75))','(pin_names (hide yes))')
    elif typ=='J':
        pp=[('1','P','passive',-12.7,3.81,0,5.08),('2','N','passive',-12.7,-3.81,0,5.08)]
        graphic=box(7.62,6.35)
        ht=9
    elif typ=='K':
        pp=[('1','P1','passive',-12.7,3.81,0,5.08),('2','P2','passive',12.7,3.81,180,5.08),
            ('3','N1','passive',-12.7,-3.81,0,5.08),('4','N2','passive',12.7,-3.81,180,5.08)]
        prefix=prefix.replace('(pin_names (offset 0.75))','(pin_names (hide yes))')
        graphic=''
        for y in (3.81,-3.81):
            graphic+=graphline((-7.62,y),(-5.08,y),(4.2,y+2.54),width=.35)+graphline((5.08,y),(7.62,y),width=.35)
        for y in (-2.1,.0,2.1,4.2):graphic+=graphline((0,y),(0,y+1),width=.16)
        ht=9
    else:
        half=(len(names)+1)//2
        h=1.905*half+.635
        ht=h+3
        for i,(v,k) in enumerate(names):
            side=i<half
            ix=i if side else len(names)-i-1
            pp.append((str(i+1),v,k,(-1 if side else 1)*(width+3.81),1.905*(half-1)-3.81*ix,0 if side else 180,3.81))
        graphic=box(width,h)
        if typ=='ISO':
            for i in range(-6,7):graphic+=graphline((0,i*2.2-.6),(0,i*2.2+.6),width=.16)
    properties=prop('Reference',head,0,ht,1.42,True)+prop('Value',mpn,0,-ht,1.25)
    properties+=prop('Footprint',foot,0,0,hide=True)+prop('Datasheet',ds,0,0,hide=True)
    body=prefix+properties+'\n(symbol "'+name+'_0_1" '+graphic+')\n'+pinsym(name,ref,pp)+')'
    return body,pp,ht
def newpage(name,title,subtitle):
    idx=len(pages)+2
    pages[name]={'page':idx,'title':title,'subtitle':subtitle,'parts':[],'notes':[],'ports':[]}
    return name
pages={}
def value(r):
    if r==1000000: return '1M'
    if r>=1000:return f'{r/1e3:g}k'
    return f'{r:g}R'
def note(s,x,y,sz=1.97):pages[page]['notes'].append(txt(s,x,y,sz))
# Coordinates use a repeated 12-column wiring field on two A0 review sheets.
G='START_N'; B='C_RAW5'; H='SYS5'; S='HEAD_RET_SHARED'
mark={}; links=[]; flip=set()
def slot(i):return 64+96*i
def bar(y,i,n,title):
    x=slot(i)-47
    pages[page]['notes'] += [txt(title,x,y,2.52,True,'18 88 106'),rule(x,y+4,n*96-5)]
def line(y,text,i=0,sz=2):note(text,slot(i)-47,y,sz)
def add(ref,mpn,nets,names,role,i,y,pk,src,typ='IC',value='',w=13.97,grade='',numkey=None,foot='',units=1):
    if isinstance(nets,str):nets=nets.split()
    names=[(v.lstrip('!+?*^'),{'!':'output','+':'power_in','*':'power_out','?':'passive','^':'open_collector'}.get(v[0],'input')) for v in names.split()]
    assert len(nets)==len(names),(ref,nets,names)
    assert ref not in plist,ref
    sn='T4_'+re.sub('[^A-Za-z0-9_]','_',mpn)[:29]
    if mpn in ('DNP','OPEN','ATTINY1627-MUR') or ref.startswith('T') or numkey:sn='T4_'+ref
    ds=url.get(src,'')
    body,pp,ht=symbol(sn,ref,mpn,foot,ds,typ,names,w)
    if numkey:
        assert len(numkey)==len(pp)
        b=body.index('(symbol "'+sn+'_1_1"')
        pp=[(str(no),)+v[1:] for v,no in zip(pp,numkey)]
        body=body[:b]+pinsym(sn,ref,pp)+')'
    if sn in lib:assert lib[sn][0]==body,sn
    lib[sn]=body,pp,ht
    plist[ref]=dict(Sheet=page,Ref=ref,Value=value or mpn,Candidate_MPN=mpn,Grade_or_task=pk+(' / '+grade if grade else ''),Status='DNP' if not units else 'HOLD',Role=role,Units_per_head=str(units))
    pages[page]['parts'].append((ref,sn,mpn,foot,ds,nets,slot(i),y,typ))
    mark[ref]=(pk,src,pp,nets)
def U(i,k,n,p,role,x,y,pk,src,typ='IC',w=13.97,**kw):
    return add('U'+str(i),k,n,p,role,x,y,pk,src,typ,w=w,**kw)
def reskey(r):
    if r<1: return 'R'+str(int(r*1000)).zfill(3)
    a,b,s= (1000000,'M',str(r/1000000)) if r>=1000000 else (1000,'K',str(r/1000)) if r>=1000 else (1,'R',str(float(r)))
    return s.replace('.',b).ljust(4,'0')[:4]
def rc(r,g):
    if g=='P':
        import math
        p=math.floor(math.log10(r))-2
        assert p>=0 and r<=775000 and r%10**p==0,(r,p)
        return ('PLT'+('0603' if r<=130000 else '0805' if r<=260000 else '1206')+'Z'+str(int(r//10**p))+str(p)+'LST1')
    if g in ('T','G'):return 'TNPW'+('0603' if g=='T' else '1206')+reskey(r)+'BEEA'
    return 'CRCW'+('0402' if g=='S' else '0603' if g=='L' else '1206' if g=='X' else '2512')+reskey(r)+('FKEG' if g=='W' else 'FKED' if g=='S' else 'FKEA')
def R(n,v,a,b,x,y,g='L',role='Bias or logic level',val=''):
    if g=='L' and v<=47000 and n not in [91112,91218,91385,91386,91387] and not ('Gate isolation' in role):g='S'
    pk= '0402' if g=='S' else '0603' if g in ['L','T'] or (g=='P' and v<=130000) else '0805' if g=='P' and v<=260000 else '2512' if g=='W' else '1206'
    grade={'S':'1%','P':'0.01% 5 ppm/K','T':'0.1% 25 ppm/K','G':'0.1% 25 ppm/K','L':'1%','X':'1% 0.25 W','W':'1% 1 W'}[g]
    add('R'+str(n),rc(v,g),[a,b],'?1 ?2',role,x,y,pk,'PLT' if g=='P' else 'TNPW' if g in 'TG' else 'CL','R',val or value(v),grade=grade)
def nobridge(num,a,b,x,y,role):
    add('R'+str(num),'DNP',[a,b],'?1 ?2',role,x,y,'Open lands','DNP','R','DNP / inhibit',units=0)
def C(i,v,a,b,x,y,role='Local decoupling'):
    caps={'100n':('C0603C104K5RACTU','0603','c1','100n / 50V'),
          '1u50':('C1206C105K5RACTU','1206','c1','1u / 50V'),
          '2u250':('C1206C225K5RACTU','1206','c1','2u2 / 50V'),
          '4u7':('C1206C475K3RACTU','1206','c1','4u7 / 25V'),
          '10u16':('C1206C106K4RACTU','1206','c1','10u / 16V'),
          '220n100':('C1206C224K1RACTU','1206','c1','220n / 100V'),
          '100n100':('C1206C104K1RACTU','1206','c1','100n / 100V'),
          '1u100':('C1210C105K1RACTU','1210','c1','1u / 100V'),
          '1u':('CGA3E1X7R1E105K080AC','0603','c2','1u / 25V'),
          '10u':('CGA5L1X7R1C106K160AC','1206','c2','10u / 16V'),
          '220n':('C0805C224K5RACTU','0805','c1','220n / 50V'),
          '2u2':('C0805C225K4RACTU','0805','c1','2u2 / 16V'),
          '22n':('C1206C223J5GACTU','1206','c0','22n / C0G 50V'),
          '10n':('C1206C103J5GACTU','1206','c0','10n / C0G 50V'),
          '1n':('C0805C102J1GACTU','0805','c0','1n / C0G 100V'),
          '100p':('C0603C101J1GACTU','0603','c0','100p / C0G 100V')}
    k,p,s,val=caps[v]
    add('C'+str(i),k,[a,b],'?1 ?2',role,x,y,p,s,'C',val)
def D(i,a,k,x,y,role='Unidirectional proof current'):
    # BAV99 pins 1 A1, 3 K1/A2 and 2 K2. Shunt the unused second junction.
    add('D'+str(i),'BAV99LT1G',[a,k,k],'?A1 ?K2 ?K1_A2',role,x,y,'SOT-23','bav99','IC','BAV99',w=8.89)
def M(i,g,s,d,x,y,role='Open drain',p=False):
    add('Q'+str(i),'BSS84-G' if p else '2N7002LT1G',[g,s,d],'G ?S ?D',role,x,y,'SOT-23','bss84' if p else 'MM2','IC',w=8.89)
def ctrl(i,t,data,x,y,role):
    high,low=(B,G) if page=='ColdSwitch' else (H,S)
    logic={'08':[(1,2,3),(4,5,6),(9,10,8),(12,13,11)],'11':[(1,2,13,12),(3,4,5,6),(9,10,11,8)],'21':[(1,2,4,5,6),(9,10,12,13,8)],'14':[(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)],'74':[(1,2,3,4,5,6),(13,12,11,10,9,8)],'02':[(2,3,1),(5,6,4),(8,9,10),(11,12,13)]}
    logic['32']=logic['08']
    names=['?NC']*14;sigs=['-']*14
    names[6]='+GND';sigs[6]=low;names[13]='+VCC';sigs[13]=high
    groups=[s.split() for s in data.split(';')]
    assert len(groups)<=len(logic[t])
    for k,indices in enumerate(logic[t],1):
        ns=['CLRn','D','CLK','PREn','!Q','!Qn'] if t=='74' else list('ABCD'[:len(indices)-1])+['!Y']
        group=groups[k-1] if k<=len(groups) else [low]*(len(indices)-1)+['-']
        assert len(group)==len(indices),(i,group,indices)
        for m,p in enumerate(indices):
            names[p-1]=ns[m]+str(k);sigs[p-1]=group[m]
    tinybody=t in ('02','14','08','74','32')
    if tinybody:
        sigs.append(low);names.append('?PAD')
    U(i,'SN74HCS'+t+('BQAR' if tinybody else 'PWR'),sigs,' '.join(names),role,x,y,'WQFN-14+EP' if tinybody else 'TSSOP-14','sn74hcs'+t,w=11.43)
    C(i,'100n',high,low,x,y+27)
def tiny(i,nets,x,y,role):
    high,low=(B,G) if page=='ColdSwitch' else (H,S)
    names='PA2 PA3 +GND +VDD PA4 PA5 PA6 PA7 PB7 PB6 PB5 PB4 PB3 PB2 PB1 PB0 PC0 PC1 PC2 PC3 PC4 PC5 ?PA0_UPDI PA1 ?EP'.split()
    for j,v in enumerate(nets.split()):
        if v.startswith('!'):names[j]='!'+names[j]
        if v=='-' and not names[j].startswith('?'):names[j]='?'+names[j]
    U(i,'ATTINY1627-MUR',nets.replace('!',''),' '.join(names),role,x,y,'VQFN-24+EP','tiny')
    C(i,'100n',high,low,x,y+40)
def timer(i,v,trigger,out,x,y):
    U(i,'LTC6993HS6-1#TRPBF',[trigger,S,'SET'+str(i),'DIV'+str(i),H,out],'TRIG +GND ?SET DIV +VCC !OUT','Non-retriggerable limit from the locked break edge',x,y,'TSOT-23-6','LTC6993',w=10.16)
    C(i,'100n',H,S,x,y+18)
    R(i,v,'SET'+str(i),S,x+1,y-14,'T','Program one-shot')
    R(i+1,715000,H,'DIV'+str(i),x+1,y+2,'G','DIV code 4')
    R(i+2,280000,'DIV'+str(i),S,x+1,y+18,'G','DIV code 4')
def branch(n,p,a,b):
    ap=p+'PLUS_SS';an=p+'MINUS_SS'; pre=p+'_PRE'
    def fet(j,s,d,k,x,rev=False):
        ref='Q'+str(n+j)
        add(ref,'BSC035N10NS5ATMA1',[s,s,s,k,d],'?S ?S ?S G ?D','Opposed N-channel switch' if j<5 else 'Timed precharge bypass',x,109,'PG-TDSON-8','BSC','FET','BSC035N10NS5')
        if rev:flip.add(ref)
    fet(1,ap,a,p+'PG1',3,True);fet(2,ap,pre,p+'PG2',4)
    fet(6,'VIN_PRI',pre,p+'_BYPASS',6,True)
    fet(3,an,b,p+'NG1',8,True);fet(4,an,'PRI_RET',p+'NG2',9)
    links.extend([(f'Q{n+i}.1',f'Q{n+i+1}.1') for i in [1,3]])
    for q,node,ret,x in [(9,p+'_BYPASS','VIN_PRI',6),(10,p+'PG1',ap,3),(11,p+'NG1',an,8),(13,p+'PG2',ap,4),(14,p+'NG2',an,9)]:
        R(n+q,220000 if p=='R' and q==9 else 47000,node,ret,x,132,'L','Source-referenced passive turnoff')
    add('R'+str(n+6),'LTO100F12R00JTE3' if p=='C' else 'LTO100F3R300FTE3',[pre,'VIN_PRI'],'?1 ?2','Series energy absorption pending installed pulse and temperature proof',5,109,'TO-247','LTO','R','12 Ω / 5%' if p=='C' else '3.3 Ω / 1%')
    if p=='R':R(n+16,100000,a,S,5,132,'X','Output bleed and proof load')
    bar(78,3,4,'02    Positive pair and staged resistive path')
    bar(78,8,2,'03    Floating return pole')
    line(147,'Source to source. Each gate has a discharge resistor. The primary return is never bonded to the shared return.',3)
def driver(n,k,s,lo,hi,x,y):
    p=k[0];active=p+'_PAIR' if k[-1]!='B' else p+'_SHUNT'
    r=k+'D'; b=k[-1]=='B'
    ce={'CP':'C_POR','CN':'CE_N','CB':'CE_B'}.get(k,hi)
    U(n,'TPSI3120DVXR' if b else 'TPSI3123DVXR',[active,ce,lo,hi,p+'PG',k+'A',k+'B',lo,s,k+'RESP',k+'M2',k+'M1',k+'5',s,k+'17',r],
       'EN CE +VSSP +VDDP ^PGOOD ^ALM1 ^ALM2 +VSSP ?VSSS ?RESP ALM2_CMP ALM1_CMP *VDDM ?VSSS *VDDH !VDRV',
       'Gate, local energy and returned measurements. VSSS goes only to the switch source.',x,y,'SO-MOD-16','tpsi3100','ISO',w=15.24)
    C(n,'2u2',hi,lo,x+1,y-11)
    C(n+1,'2u250' if k=='RB' else '1u50',k+'17',k+'5',x+1,y+6,'Floating upper drive reservoir')
    C(n+2,'10u16' if k=='RB' else '4u7',k+'5',s,x+1,y+23,'Floating lower drive reservoir')
    R(n,499000,k+'RESP',s,x,y+32,'G','Set returned alarm timing')
    R(n+1,4700,hi,k+'A',x+2,y-11)
    R(n+2,4700,hi,k+'B',x+2,y+6)
def pair(n,p,a,b):
    high,low=(B,G) if p=='C' else (H,S)
    y=190
    for side,d1,d2,i,x in [('P',a,p+'_PRE',n,0),('N',b,'PRI_RET',n+20,6)]:
        s=p+('PLUS_SS' if side=='P' else 'MINUS_SS')
        k=p+side
        driver(i,k,s,low,high,x,y)
        R(i+3,4.7,k+'D',k+'G1',x+3,y-11,'L','Gate isolation')
        R(i+4,4.7,k+'D',k+'G2',x+3,y+6,'L','Gate isolation')
        M(i,k+'D',k+'CAP',k+'PROBE',x+4,y,'Pulse reservoir only when driver returns low',True)
        R(i+5,2200,k+'5',k+'CAP',x+5,y-11,'L','Limit VDDM auxiliary draw')
        C(i+3,'2u2',k+'CAP',s,x+5,y+6,'Floating off-test reservoir')
        for j,d in enumerate((d1,d2)):
            yy=239+28*j;t=str(j+1)
            R(i+6+4*j,22,k+'PROBE',k+'D'+t,x,yy,'L','Charge the drain above its own source to test the channel')
            R(i+7+4*j,22000,k+'5',k+'D'+t,x+1,yy,'L','Maintain a test current in the conducting state')
            D(i+j,k+'D'+t,d,x+2,yy)
            R(i+8+4*j,22000,k+'D'+t,k+'M'+t,x+3,yy,'L','Divide drain witness')
            R(i+9+4*j,33000,k+'M'+t,s,x+4,yy,'L','Return to midpoint')
            links.append((f'R{i+8+4*j}.2',f'R{i+9+4*j}.1'))
        line(289,'Two independent anodes must rise. A conducting channel holds its own anode low.',x)
    bar(161,0,6,'04    Positive gate and off-state test')
    bar(161,6,6,'05    Return gate and off-state test')
    bar(305,0,6,'06    Timed shunt with separate high-drop and high-gate indications')
    k=p+'B';i=n+40
    driver(i,k,'VIN_PRI',low,high,0,333)
    R(i+3,10 if p=='C' else 27000,k+'D',p+'_BYPASS',3,322,'L','Gate stopper' if p=='C' else 'Turn-on shaping. Measure current overshoot.')
    R(i+4,330000,p+'_BYPASS',k+'M2',4,322,'G','Gate measurement')
    R(i+5,10000,k+'M2','VIN_PRI',5,322,'T','Gate measurement')
    R(i+6,4020,p+'_PRE',k+'LIM',3,341,'X','Limit high differential')
    R(i+7,4020,k+'LIM',k+'M1',4,341,'X','Limit high differential')
    R(i+8,1000000,k+'5',k+'M1',5,341,'L','Advance 310 mV threshold')
    for j in range(2):
        add('D'+str(i+j),'BAV99LT1G',[k+'M1' if j==0 else k+'L2',k+'L2' if j==0 else 'VIN_PRI','-'],'?A1 ?K2 ?K1_A2','Four series junctions clamp bypass comparator',3+j,364,'SOT-23','bav99','IC','BAV99',w=8.89)
    R(i+9,4700,high,p+'PG',2,356)
    if p=='R':
        C(i+3,'22n','R_BYPASS','VIN_PRI',2,372,'Gate ramp. Require measured current slope through limit acquisition.')
        D(i+2,p+'_BYPASS','RB_RETURN',5,361,'Fast bypass gate discharge')
        R(i+10,47,'RB_RETURN',k+'D',5,378,'X','Discharge current limit')
    line(386,'Pin 6 low means high drop. Pin 7 low means high gate. Power-good is mandatory.',0)


def lin(i,a,g,s,x,y):
    add('Q'+str(i),'IPB020N10N5LFATMA1',[g,a,s],'G ?D_TAB ?S','Linear-rated pass FET. Tab is live drain. Verify pulsed SOA at measured case.',x,y,'D2PAK-3','inf6','IC','IPB020N10N5LF',w=10.16)
def measure(i,a,b,k,x,y):
    high,low=(B,G) if page=='ColdSwitch' else (H,S)
    R(i,4.7,a,k+'IP',x,y-11,'G','Kelvin pickup at shunt')
    R(i+1,4.7,b,k+'IN',x,y+10,'G','Kelvin pickup at shunt')
    for j,(u,v) in enumerate([(k+'IP',k+'IN'),(k+'IN',k+'IP')]):
        add('D'+str(i+j),'MURS120T3G',[u,v],'?A ?K','Opposed differential fault clamp',x+1,y-11+j*21,'SMB','MURS','D','MURS120')
    U(i,'INA241A3IDDFR',[k+'IN',low,low,low,k+'AMP',high,high,k+'IP'],'IN- +GND REF2 +NC !OUT +VS REF1 IN+','50 V/V signed current, midpoint at half supply. Pin 4 grounded.',x+2,y,'SOT-23-8','ina241a',w=11.43)
    C(i,'100n',high,low,x+2,y+20)
def opto(i,g,hi,lo,c,e,x,y):
    R(i,510,hi,'LED'+str(i),x,y,'L','Phototransistor bias')
    M(i,g,lo,'SINK'+str(i),x+1,y,'Low-side LED switch')
    U(i,'VO617A-4',['LED'+str(i),'SINK'+str(i),e,c],'?A ?K ?E ?C','Isolated contact only. Keep both transistor leads inside destination.',x+2,y,'DIP-4','VO617','ISO',w=10.16)
def reset(i,high,low,p,x,y):
    U(i,'TLV809EA46DBZR',[low,p,high],'+GND !RESETn +VDD','4.63 V hardware veto, nominal 200 ms release delay',x,y,'SOT-23-3','tlv809e',w=10.16)
    C(i,'100n',high,low,x,y+16)
page=newpage('ColdSwitch','First position    /    qualified cold input','24–29.2 V H key only. A local linear bias starts after the hot-swap stage. No common clock, shared supply or bus required for admission.')
bar(78,0,3,'01    Controlled entry from the moving pair')
add('R91101','WSL25125L600DEA',['START_P','HOT_SENSE'],'?1 ?2','5.6 mΩ at pads. Two independent Kelvin pickups. Require ±1% installed.',1,109,'2512','WSL','R','5m6 / 0.5%')
C(91102,'220n100','START_P',G,0,109,'Only directly attached raw capacitor at the head')
add('D91101','SMCJ33A-E3/57T',[G,'START_P'],'?A ?K','Interruption clamp. Key and upstream reverse barrier remain mandatory.',0,132,'SMC','SMCJ','D','SMCJ33A')
lin(91109,'HOT_SENSE','HOT_GATE','COLD_IN',2,109)
R(91112,4700000,'HOT_GATE','COLD_IN',2,132,'L','Backup gate return after controller loss')
branch(91100,'C','COLD_IN',G)
bar(78,10,2,'01a    Latched fault')
U(91101,'LM5069MM-1/NOPB',['HOT_SENSE','START_P','HOT_UV','HOT_OV',G,'HOT_TIME','HOT_PWR','HOT_PG','COLD_IN','HOT_GATE'],'SENSE VIN UVLO OVLO +GND ?TIMER ?PWR ^PGD OUT !GATE','Latched hot-swap protection, private to starter side',10,109,'VSSOP-10','lm5069')
R(91102,27400,'HOT_PWR',G,11,98,'T','Set pass power','27k4')
C(91101,'22n','HOT_TIME',G,11,116,'Insertion and fault time')
R(91105,10000,B,'HOT_PG',11,134)
line(147,'PGD returns only to C_RAW5.',10)
pair(91300,'C','COLD_IN',G)
bar(305,6,6,'07    Input window and private start-up bias')
for j,(z,b,net,t) in enumerate([(91103,27400,'HOT_UV','27k4'),(91107,124000,'HOT_OV','124k')]):
    R(z,b,'START_P',net,6,322+19*j,'T','Controller window',t)
    R(z+1,10000,net,G,7,322+19*j,'T','Controller window','10k0')
    links.append((f'R{z}.2',f'R{z+1}.1'))
R(91117,100,'LDO_AN','LINEAR_IN',8,322,'W','Dissipation split and input charge limit')
C(91117,'1u100','LINEAR_IN',G,8,341)
D(91117,B,'LINEAR_IN',8,365,'Limit reverse LDO stress during drop')
U(91102,'TPS7A1650DRBR',[B,'-','-',G,'LIN_EN','-','-','LINEAR_IN',G],'*OUT ?DNC ^PG +GND EN ?NC ?DELAY IN +PAD','Local linear protection bias only. Exports no supply.',9,333,'VSON-8+EP','tps7a16')
C(91118,'10u',B,G,9,361)
R(91118,100000,'LINEAR_IN','LIN_EN',10,322)
R(91119,100000,'LIN_EN',G,10,341)
R(91120,2200,B,G,10,360,'L','Bleed control bias')
reset(91103,B,G,'C_POR',11,333)
add('D91118','BAV199LT1G',['COLD_IN','LDO_AN','LDO_AN'],'?A1 ?K2 ?K1_A2','Low leakage isolation of the held raw bias from the released dock.',7,364,'SOT-23','BA1','IC','BAV199',w=8.89)
add('Q91120','DN2540N8-G',[G,'START_P','DEPL'],'G ?D_TAB ?S','Self-biased discharge when the dock is open. A short must be contained.',6,364,'SOT-89','DN9','IC','DN2540',w=8.89)
add('R91121','NFR25H0001800JR500',['DEPL',G],'?1 ?2','Self-biased current feedback. Fusible grade for DN2540 short. Qualify complete failure waveform.',11,365,'Axial NFR25H','NFR','R','180R / fusible')
line(384,'No START_N to shared return connection. Keep local hold-up, pull-ups and gates on this side of the barrier.',6)
bar(400,0,6,'08    Detect cold current before making the run path')
measure(91380,'START_P','HOT_SENSE','C',0,434)
R(91382,10000,B,'CI_H',3,420,'P','Zero boundary')
R(91383,432,'CI_H','CI_L',3,438,'P','±52.9 mV window about half bias')
R(91384,10000,'CI_L',G,3,456,'P','Zero boundary')
U(91381,'TLV9022DDFR',['C_ZERO','CI_L','CAMP',G,'CI_H','CAMP','C_ZERO',B],'^OUT1 IN1- IN1+ +GND IN2+ IN2- ^OUT2 +VCC','Independent current window. Includes live bias. Neither contact nor pole proof.',4,434,'SOT-23-8','tlv9024',w=11.43)
C(91381,'100n',B,G,4,456)
R(91385,4700,B,'C_ZERO',5,420)
R(91386,100000,'COLD_IN','C_INADC',5,438,'T','Input sample, high ratio for loss of bias')
R(91387,750,'C_INADC',G,5,456,'T','Limit unpowered pin')
line(477,'Independently remove permission on either current polarity. Recheck residual bias before accepting the zero window.',0)
bar(400,6,6,'09    Forced-guided mirror and passive interrogation of the run pair')
R(91388,1500,'COLD_IN','MIRROR_HI',6,420,'W','Wet K2501 NC only while cold')
R(91389,680,'RUN_OPEN',G,6,438,'W','Pilot return to raw negative')
M(91380,'RUN_OPEN',G,'NO_PILOT',7,430,'Low means NC link present')
R(91390,10000,B,'NO_PILOT',7,456)
R(91391,10,'PULSE_I',G,8,420,'X','Reflected current sample')
R(91392,10,B,'PULSE_V',8,438,'X','Pulse feed impedance')
C(91382,'10u',B,G,8,456,'Short test pulse buffer')
for j,k in enumerate('PN'):
    idx=91390+j;p='TP'+k; q=9+1.65*j
    M(idx,'SHOT_'+k,'PULSE_I',p+'LO',q,430,'Software-bounded excitation of one probe')
    R(91393+j,47000,'SHOT_'+k,G,q,456)
    add('T'+str(idx),'78601/9C',['PULSE_V',p+'LO',p+'HI','R'+('PLUS_SS' if k=='P' else 'MINUS_SS')],
        '?PRI_DOT ?PRI_END ?SEC_DOT ?SEC_END','One short pulse from raw bias only, no supply on the far side.',q,499,'DIL-4','far3606555','ISO','78601/9C',w=12.7,numkey=[1,3,6,4])
    D(idx,p+'LO','PULSE_V',q,524,'Magnetizing reset')
    R(91395+j,220,p+'HI','R'+('PLUS_SS' if k=='P' else 'MINUS_SS'),q,545,'L','Witness burden')
    for z,d in enumerate([('RUN_IN','R_PRE'),(S,'PRI_RET')][j]):
        D(91394+2*j+z,p+'HI',d,q,567+24*z,'Report either short through the transformer')
line(472,'K2501 uses 11–14 and 21–22 only.',6)
line(485,'Require a low pilot before the cold edge.',6)
line(498,'Read zero, burden, zero on each pulse.',6)
line(511,'Dots at pins 1 and 6. Neither winding',6)
line(524,'provides power to a run-side controller.',6)
bar(496,0,6,'10    Independent loss-of-command clear and no re-entry')
ctrl(91360,'02','CPA CPB CPOFF;CNA CNB CNOFF;C_PAIR C_SHUNT C_FREE;NO_PILOT C_LOCK C_START',0,527,'Both switches per pole tested separately. NC pilot admits only a first edge.')
ctrl(91361,'21','C_POR HOT_PG CPG C_KEEP C_HEALTH;CPA CPB CNA CNB C_ON',1,527,'Hardware loss clear and four returned on tests')
ctrl(91362,'74','C_ALLOW C_START FIRE C_RAW5 C_Q NO_C;C_ALLOW C_Q BOOST C_RAW5 C_SHUNT -',2,527,'Edge admission and late bypass latch. Both clear on lock.')
ctrl(91363,'08','C_HEALTH FREE_LOCK C_EAR;C_EAR PRE_CONT C_ALLOW;C_FREE CBB GATES_LOW;C_HEALTH GATES_LOW C_IDLE',3,527,'No bypass without pair. Coupled loss clear.')
ctrl(91364,'14','C_LOCK FREE_LOCK;CBB BY_G;DELAY_N NEG_N;NEG_N CE_N;DELAY_B NEG_B;NEG_B CE_B',4,527,'Invert lock and gate confirmation. Stagger cold-side wake-up only.')
ctrl(91365,'21','C_ON BY_G CBA C_HEALTH GATE_OK;GATE_OK C_SHUNT C_Q CNV_REQ C_LIVE',5,527,'Allow negative remote after proof only')
ctrl(91366,'21','C_IDLE CPOFF C_ZERO C_LOCK OPEN_P;C_IDLE CNOFF C_ZERO C_LOCK OPEN_N',0,594,'Active locked witness from either pole, requires bias and cold zero')
nobridge(91199,'C_Q','C_PAIR',1,578,'Physical inhibit before cold pole drivers')
R(91198,47000,'C_PAIR',G,1,597)
for j,key in enumerate(['C_KEEP','FIRE','BOOST','CNV_REQ','C_LOCK']):
    R(91360+j,47000,key,G,2+j%3,578+19*(j//3))
ctrl(91367,'32','NO_C C_EARLY ARM_TIME;C_SHUNT C_ZERO CHARGED;ARM_TIME CHARGED PRE_CONT',5,593,'Cold stall expiry independent of CPU. After pickup require low current until bypass.')
bar(546,6,3,'10b    Early charge timeout')
U(91368,'LTC6993HS6-1#TRPBF',['C_KEEP',G,'C_SET','C_DIV',B,'C_EARLY'],'TRIG +GND ?SET DIV +VCC !OUT','Only 65.536 ms to near-zero after the admission edge',6,576,'TSOT-23-6','LTC6993',w=10.16)
C(91368,'100n',B,G,6,598)
R(91350,100000,'C_SET',G,7,562,'T','Set 2 µs base')
R(91351,649000,B,'C_DIV',7,580,'G','DIV code 5')
R(91352,340000,'C_DIV',G,7,598,'G','DIV code 5')
line(617,'Gate latches clear on lock or a stalled charge.',1)
line(617,'Maintain the witness during lock.',6)
for j,(a,b) in enumerate([('C_POR','DELAY_N'),('CE_N','DELAY_B')]):
    R(91353+j,47000,a,b,8,561+34*j,'L','Stagger high-current driver power-up')
    C(91353+j,'1u',b,G,8,578+34*j,'Delayed gate-bias wake. PGOOD still required for all three.')
bar(637,0,6,'11    Cold sequencer and isolated negative-enable sink')
tiny(91370,'PULSE_I C_INADC START_N C_RAW5 C_ZERO NO_PILOT CPG HOT_PG C_ON CBA CBB C_LIVE C_LOCK C_Q CPOFF CNOFF !SHOT_P !SHOT_N !FIRE !BOOST !C_KEEP !CNV_REQ - C_POR START_N',0,681,'Manual-cycle-only cold startup timing and live test pulses')
opto(91371,'C_LIVE',B,G,'EN_DRIVE_N','PRI_RET',1,670)
opto(91372,'C_LIVE',B,G,'SRC_N',S,1,701)
line(733,'The first contact drives only the floating primary remote. The second can bootstrap the RUN12 launch guard.',0)
line(746,'Allow overlap with the run contact before starting the break. A standby system never powers C_RAW5.',0)
bar(637,6,6,'12    Isolated status • positive proof and negative proof sent separately')
U(91373,'ISO6741FDWR',[B,G,'C_LIVE','OPEN_P','OPEN_N','C_LOCK',B,G,S,H,'LOCK_COLD','N_PROOF','COLD_OPEN','COLD_READY',S,H],
    '+VCC1 +GND1 INA INB INC !OUTD EN1 +GND1 +GND2 EN2 IND !OUTC !OUTB !OUTA +GND2 +VCC2','Default-low channels. No positive proof when either supply is absent. Lock is return channel D.',6,681,'SOIC-16-WB','iso6740','ISO',w=15.24)
C(91373,'100n',B,G,7,659)
C(91374,'100n',H,S,7,681)
for j,key in enumerate(['COLD_OPEN','N_PROOF','COLD_READY']):
    R(91375+j,22000,key,S,8,659+19*j)
line(662,'COLD_OPEN carries the positive-pole witness.',9)
line(676,'N_PROOF is a separate mandatory input.',9)
line(690,'A disabled output cannot grant the transfer.',9)
line(704,'After release use a new station report.',9)
line(733,'The same interface carries LOCK_COLD back. A missing low-side supply leaves both gates disabled by local reset.',6)
line(746,'R2504 remains absent on the carrier. Check #49 freshness, X9672 evidence and positive reset before any release.',6)


page=newpage('CarrierFeed','Carrier feed    /    held primary and run path','Pre-arm the independent relay behind two open poles. Start the bounded overlap, latch the cold lock, collect two fresh off proofs and only then admit BUS48.')
bar(78,0,3,'01    Collector and independent feed')
add('F2101','OPEN',['BUS48','SUM_HI'],'?1 ?2','Upstream main collector fuse. #60 coordinates the DC fault rating.',0,99,'#60 upstream','OPEN','F','Collector fuse')
add('R2101','OPEN',['SUM_HI','SUM_KP','BUS48_HEAD','SUM_KN'],'?A ?KA ?B ?KB','Collector Kelvin ports to #60. Remain on P2 side.',0,127,'#60 upstream','OPEN','IC','0m2 / 4T',w=8.89)
add('F2501','0324015.MXP',['BUS48_HEAD','RUN_F'],'?1 ?2','Supplementary branch fuse. Confirm module recommendation, let-through and selectivity.',1,99,'Axial 3AB','fuse','F','15 A / 125 Vdc')
add('K2501','50.12.9.012.5000',['RUN_F','-','RUN_SW','RUN12','COIL_N','-','RUN_OPEN','MIRROR_HI'],
    '?C1 ?NC1 ?NO1 ?A1 ?A2 ?NO2 ?NC2 ?C2','Force-guided. Only use 11–14 power and 21–22 pilot. Break DC only after electronic cut.',
    1,127,'Finder 50.12 THT','far2791276','ISO','1 NO + 1 NC',w=10.16,numkey=['11','12','14','A1','A2','24','22','21'])
add('R2501','CSS4J-4026K-2L00F',['RUN_SW','AUX_KP','RUN_DS','AUX_KN'],'?A ?KA ?B ?KB','Kelvin shunt. Local A and B force lands, two independent sense paths.',2,99,'4026-4T','CSS42','IC','2m / 4T',w=8.89)
lin(91209,'RUN_DS','R_LIMIT','RUN_IN',2,127)
branch(91200,'R','RUN_IN',S)
bar(78,10,2,'03a    Physical enable break')
nobridge(2504,'EN_Q_N','EN_DRIVE_N',10,99,'Single existing open link on the Cincon carrier')
U(91001,'CQB100W8-36S12N',['VIN_PRI','EN_Q_N','PRI_RET',S,S,'-','RUN12','RUN12'],'VIN+ ON_OFF VIN- *VOUT- ?SENSE- ?TRIM ?SENSE+ *VOUT+','Single 9–75 V negative-enable SYS12 module. Alias of U2501.',10,127,'Quarter brick','cin','ISO',w=13.97,foot='Carrier:CQB100W8')
R(91002,7500,'VIN_PRI','PRI_RET',11,99,'W','Primary bank bleed. Verify before service.','7k5')
R(91003,3300,'RUN12',S,11,121,'X','Secondary bank bleed','3k3')
pair(91400,'R','RUN_IN',S)
bar(305,6,6,'07    Permanently connected banks and controlled remote')
add('C91001','EEU-FS1K181',['VIN_PRI','PRI_RET'],'?POS ?NEG','Four A–D in parallel. 470–1000 µF installed envelope including module.',6,322,'Ø10×20 radial','FS','IC','4 × 180u 80V',w=10.16,units=4)
add('C91003','EEU-FS1E122',['RUN12',S],'?POS ?NEG','Two A–B in parallel. Isolate other hold stores.',7,322,'Ø10×20 radial','FS','IC','2 × 1200u 25V',w=10.16,units=2)
C(91002,'100n100','VIN_PRI','PRI_RET',6,346)
C(91004,'100n','RUN12',S,7,346)
opto(91230,'HOLD_RUN',H,S,'EN_DRIVE_N','PRI_RET',8,326)
M(91231,'HOLD_RUN',S,'SRC_N',8,354,'OR with the cold status contact')
R(91231,22000,'RUN12','SRC_N',9,354)
M(91232,'SRC_N','RUN12','SRC12',10,354,'Cold bootstrap before SYS5',True)
R(91232,27000,'SRC12','SOURCE_OK',11,333)
R(91233,10000,'SOURCE_OK',S,11,354)
line(384,'No OR stage on the output. Both optical contacts may sink pin 2 during overlap, but no selector permits parallel input sources.',6)
bar(400,0,6,'08    Hardware series limiter remains active during bypass')
U(91011,'LTC4286AUK#PBF',
    'RUN_IN - R_DRV AUX_KN AUX_KN AUX_KP AUX_KP RUN_SW RUN_SW RUN_SW HS_V HEAD_RET_SHARED HS_V HEAD_RET_SHARED HS_D HEAD_RET_SHARED HEAD_RET_SHARED - HEAD_RET_SHARED OC_TIME HEAD_RET_SHARED - HS_V HEAD_RET_SHARED HS_V HEAD_RET_SHARED HS_D HS_D - HEAD_RET_SHARED HEAD_RET_SHARED HEAD_RET_SHARED - HEAD_RET_SHARED HEAD_RET_SHARED SW_SAFE FEED_N R_FB FOLDBACK HEAD_RET_SHARED',
    'SOURCE ?DNC !GATE ADC- SENSE- SENSE+ ADC+ CFIG1 CFIG2 VIN UV OV *INTVCC +GND *DVCC ADR0 ADR1 ?NC CFIG3 ?TMR CFIG4 ?DNC EN CFIG5 ISET CFIG6 SCL SDAI ^SDAO ?GPIO8 ?GPIO7 GPIO6 ?GPIO5 ?GPIO4 ?GPIO3 ^GPIO2 ^GPIO1 FB ?VDSFB +PAD',
    '20 mV current setting. No serial writes or retry link. Pre-arm before lock. Independent #60 guard remains required.',0,456,'QFN-39+EP','LTC3',w=15.24)
C(91201,'100n100','RUN_SW',S,1,422)
C(91202,'1u','HS_V',S,1,441)
C(91203,'1u','HS_D',S,1,460)
C(91204,'22n','OC_TIME',S,1,479,'Current trip interval')
R(91217,10,'R_DRV','R_LIMIT',2,422,'L','Gate stopper')
R(91218,4700000,'R_LIMIT','RUN_IN',2,441,'L','Backup gate return')
R(91219,365000,'RUN_IN','FOLDBACK',2,460,'G','LTC4286 48 V foldback')
R(91220,154000,'RUN_IN','R_FB',2,479,'T','Power-good pickup threshold')
R(91221,10000,'R_FB',S,2,498,'T','Power-good pickup threshold')
R(91222,4700,H,'FEED_N',1,498)
M(91221,'FEED_COIL',S,'COIL_N',3,425,'Independent relay low-side gate')
add('D91221','MURS120T3G',['COIL_N','RUN12'],'?A ?K','Relay flyback. Check release time under clamp.',3,450,'SMB','MURS','D','MURS120')
R(91223,47000,'FEED_COIL',S,3,473)
R(91224,4700,H,'SW_SAFE',3,496)
for j,k in enumerate('PN'):
    R(91225+j,4.7,'SUM_K'+k,'SUM_G'+k,4,422+19*j,'G','Collector Kelvin protection at pickup. #60 shielded meter pad.')
    add('D'+str(91225+j),'MURS120T3G',['SUM_G'+k,'SUM_G'+'NP'[j]],'?A ?K','Opposed pickup clamp. Meter lands at protected ends.',5,422+19*j,'SMB','MURS','D','MURS120')
R(91227,100000,'RUN_SW',S,4,466,'X','Discharge contact output')
R(91228,47000,'LOCK_COLD',S,4,485)
reset(91222,H,S,'R_POR',5,465)
line(512,'The 21–22 mirror returns only to the raw test side. Coil and 11–14 use the run side. Clamp release time remains a test.',0)
bar(400,6,6,'09    Isolated full primary voltage versus BUS48 at the shunt output')
U(91240,'AMC3330DWER',['PRI_ISO','PRI_RET','PRI_ISO','-','PRI_LDO','PRI_DIV','PRI_RET','PRI_RET',S,'V_N','V_P',H,'ISO_LD','DIAG_OK',S,'ISO_LD'],
    '*DCDC_V ?DCDC_G +HLDO_IN ?NC *HLDO_OUT INP INN ?HGND ?GND !OUTN !OUTP +VDD *LDO ^DIAGn ?DGND +DCDC_IN',
    'Isolated primary voltage. No load on converter other than its own interface.',6,445,'SOIC-16-WB','amc3330','ISO',w=17.78)
for j,(v,a,b) in enumerate([('1u','PRI_ISO','PRI_RET'),('1n','PRI_ISO','PRI_RET'),('100n','PRI_LDO','PRI_RET'),('1n','PRI_LDO','PRI_RET'),('100n','ISO_LD',S),('1n',H,S),('1u',H,S)]):
    C(91240+j,v,a,b,7+j//4,422+18*(j%4),'Isolated sensor bypass. Keep both ends local.')
R(91240,4700,H,'DIAG_OK',8,476)
for j,(a,m,b) in enumerate([('VIN_PRI','PRI_DIV','PRI_RET'),('BUS48_HEAD','BUS_DIV',S)]):
    R(91241+2*j,200000,a,m,9+j,422,'P','201 to 1 even when unpowered')
    R(91242+2*j,1000,m,b,9+j,441,'P','Local reference')
U(91241,'OPA2388IDGKR',['BUS_X8','BUS_FB','BUS_DIV',S,'SUM_POS','SUM_NEG','DV_RAW',H],'!OUTA -INA +IN_A +GND IN_B -INB !OUTB +VCC'.replace('+IN_A','IN_A'),'Scaled bus and isolated difference. Calibrate before use.',11,433,'VSSOP-8','opa2388',w=11.43)
C(91247,'100n',H,S,11,465)
R(91245,10000,'BUS_FB',S,9,461,'P','Gain eight')
R(91246,70000,'BUS_X8','BUS_FB',10,461,'P','Gain eight nominal. Select R91246 against equal voltage before the temperature sweep.')
# (AN+ - AN-) = 2 VIN_PRI/201, DELTA = 0.1 SYS5 + 48 (VBUS - VIN_PRI)/201
for j,(v,a,b) in enumerate([(2000,'V_N','SUM_POS'),(8000,'BUS_X8','SUM_POS'),(480000,H,'SUM_POS'),(53300,'SUM_POS',S),
                             (2000,'V_P','SUM_NEG'),(8000,'SUM_NEG',S),(48000,'DV_RAW','SUM_NEG')]):
    R(91247+j,v,a,b,6+j%4,497+18*(j//4),'P','Precision summing bridge')
R(91254,1000,'DV_RAW','DELTA',10,514,'T','Filter receiver noise and switching spikes before qualification')
C(91248,'100n','DELTA',S,11,514,'Verify 60 to 140 microseconds at all operating corners')
bar(533,0,6,'10    Signed run current and independent hardware veto')
measure(91260,'AUX_KP','AUX_KN','R',0,571)
U(91261,'TLV9024PWR',['SW_SAFE','SW_SAFE',H,'I_MIN','RAMP','RAMP','I_MAX','DELTA','COARSE_V','DELTA','FINE_V',S,'FINE','COARSE'],
    '^OUT2 ^OUT1 +VCC A- A+ B- B+ C- C+ D- D+ +GND ^OUT4 ^OUT3','Reverse and excess current clear the arm latch. Coarse drop permits bypass. Fine drop qualifies final loaded proof.',3,571,'TSSOP-14','tlv9024',w=11.43)
C(91261,'100n',H,S,3,596)
for j,(k,v,u) in enumerate([('I_MIN',10400,10000),('I_MAX',3570,10000),('COARSE_V',10000,18700),('FINE_V',73200,10000)]):
    R(91262+j*2,v,H,k,4,551+17*j,'T','Ratio against live bias')
    R(91263+j*2,u,k,S,5,551+17*j,'T','Ratio against live bias')
for j,k in enumerate(['COARSE','FINE']):
    R(91270+j,10000,H,k,j,605)
bar(533,6,6,'11    Startup request and hard limits')
timer(91280,210000,'R_ARM','WINDOW',6,569)
timer(91283,124000,'LOCK_COLD','STEP_TIME',8,569)
U(91286,'SN74AHCT14PWR',['CLK_PROOF','CLK_N','CLK_N','CLK_OK','XFER_REQ','REQ_N',S,'REQ_OK','REQ_N','FRAME_N','M1_CLEAR','FRESH','FRAME_N',H],
    'A1 !Y1 A2 !Y2 A3 !Y3 +GND !Y4 A4 !Y5 A5 !Y6 A6 +VCC','3.3 V host inputs to 5 V Schmitt logic. Default refusal.',10,570,'TSSOP-14','sn74ahct14',w=11.43)
C(91286,'100n',H,S,10,597)
for j,k in enumerate(['CLK_PROOF','XFER_REQ','M1_CLEAR']):
    R(91286+j,47000,k,S,11,551+19*j)
line(610,'Start the long overlap first. The short guard starts at lock and expires unless the bypass is proved.',6)
bar(627,0,12,'12    Fail-low sequencing • independent clear, locked handover and supervised release')
ctrl(91460,'02','RPA RPB RPOFF;RNA RNB RNOFF;COLD_OPEN N_PROOF PRE_LOW;RBB RBB RB_ON',0,656,'Two live off proofs and stuck-high veto')
ctrl(91461,'21','RPOFF RNOFF RBA RBB NO_LOAD;NO_LOAD COLD_READY PRE_LOW FEED_ON PRE_OK',1,656,'Make the relay and verify LTC power-good before break')
ctrl(91462,'21','R_POR CLK_OK REQ_OK R_KEEP HOST_OK;HOST_OK RPG SW_SAFE DIAG_OK R_SAFE',2,656,'Asynchronous loss of run authority')
ctrl(91463,'74','ARM_CLEAR PRE_OK ARM_EDGE SYS5 R_ARM -;R_POR SYS5 CUT_EDGE SYS5 LOCK_COLD -',3,656,'Arm edge and persistent cold lock. Only loss of SYS5 reset clears lock.')
ctrl(91464,'08','K_CMD R_SAFE FEED_COIL;CUT_CMD R_ARM CUT_EDGE;COLD_OPEN N_PROOF OPEN_TRUE;TIME_OK R_ARM HOLD_RUN',4,656,'Relay pilot and qualified witnesses')
ctrl(91465,'32','WINDOW R_VALID_INT TIME_OK;STEP_TIME R_BYP PHASE_OK;OPEN_TRUE R_VALID_INT PROVEN;NOT_SEEN PROVEN CONTINUE',5,656,'Only the completed transfer substitutes for live pole proofs')
ctrl(91466,'21','HOLD_RUN PROVEN PHASE_OK LOCK_COLD R_DRIVE;R_PAIR COARSE BY_CMD PROVEN R_SHUNT',6,656,'Hardwired make and timed bypass')
ctrl(91467,'21','RPA RPB RNA RNB R_ON;R_ON R_BYP FINE R_PAIR PATH_OK',7,656,'Both conducting poles, low loaded drop and actual bypass')
ctrl(91468,'74','VALID_CLR SYS5 CONFIRM SYS5 R_VALID_INT -;R_POR SYS5 R_DRIVE SYS5 - NOT_SEEN',8,656,'Fresh qualified front, loss of a required proof is final')
ctrl(91469,'08','RBA RB_ON R_BYP;CONTINUE R_SAFE ARM_CLEAR;HOLD_RUN PATH_OK VALID_CLR;TRAIN_CMD R_VALID_INT H_HEAD_TRAIN',9,656,'Veto re-entry and gate the station heartbeat')
ctrl(91470,'14','FEED_N FEED_ON;R_VALID_INT VALID_N;VALID_N RUN_VALID',10,656,'Power-good sense and buffered 5 V validity. Ioff host receivers required.')
nobridge(91299,'R_DRIVE','R_PAIR',11,650,'Independent run-pair inhibit')
R(91298,47000,'R_PAIR',S,11,670)
bar(697,0,6,'13    Session control and release report')
tiny(91480,'BUS_X8 ADC_DV HEAD_RET_SHARED SYS5 RAMP R_SAFE COLD_READY !TRAIN_CMD CLK_OK REQ_OK FRESH LOCK_COLD WINDOW OPEN_TRUE R_ON RBA !K_CMD !ARM_EDGE !CUT_CMD !R_KEEP !BY_CMD !CONFIRM - R_VALID_INT HEAD_RET_SHARED',0,734,'State supervision only. Hardware gates and timeouts act independently.')
for j,key in enumerate(['K_CMD','ARM_EDGE','CUT_CMD','R_KEEP','BY_CMD','CONFIRM','TRAIN_CMD','H_HEAD_TRAIN']):
    R(91480+j,47000,key,S,1+j%3,713+18*(j//3))
R(91488,10000,'DELTA','ADC_DV',4,713,'L','Limit residual C91248 current if the ADC supply collapses')
R(91489,20000,'RUN_VALID',S,4,731)
line(767,'H_HEAD_TRAIN requires hard RUN_VALID. Pin 8 toggles only in the verified state. Lost M1_CLEAR after release is terminal.',1)
bar(697,6,6,'14    Cold release and fault scope')
line(714,'Never use a static COLD_OPEN or missing power as clearance. During release the 5 V station witness must take over.',6)
line(728,'U93002 is responsible for rejecting stale reports, invalid station identity and a second press even after RUN_VALID.',6)
line(742,'Excess current, an expired window or either proof lost before takeover clears the run arm. No retry while held.',6)
line(756,'The release report qualifies AC separately. Keep the lock and one synchronization reference alive through transfer.',6)
line(770,'Separate verification still required for loaded timing, current overshoot, the bus controller and actual interruption.',6)

def part(ref,sn,mpn,foot,ds,net,x,y,typ):
    rec=plist[ref]
    dnp='yes' if rec['Status']=='DNP' else 'no'
    _,pp,ht=lib[sn]
    x=s(x)
    y=s(y-pp[0][4])+pp[0][4]
    labels=[]
    flipped=ref in flip
    a=f'(symbol(lib_id "SharedHead:{sn}")(at {xy(x,y)} 0)(unit 1)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp {dnp})(uuid "{uid(ref)}")'
    if flipped:a=a.replace('(unit 1)', '(mirror y)(unit 1)')
    a+=prop('Reference',ref,x,y-ht,1.78,True)
    a+=prop('Value',rec['Value'],x,y+ht if not typ.startswith('FET') else y-ht-3.55,1.51)
    for k,v in [('Footprint',foot),('Datasheet',ds),('Status',rec['Status']),('MPN',mpn),('Package',mark[ref][0]),('Function',rec['Role'])]:
        a+=prop(k,v,x,y,hide=True)
    seen={}
    for (n,func,kind,dx,dy,dr,ln),sig in zip(pp,net):
        a+=f'(pin "{n}"(uuid "{uid(ref+"."+n)}"))'
        if (dx,dy) in seen:
            assert seen[dx,dy]==sig
            continue
        seen[dx,dy]=sig
        if flipped:
            dx=-dx
            if dr!=90:dr=180-dr
        xx,yy=x+dx,y-dy
        if ref+'.'+n in linked:
            join[ref+'.'+n]=(xx,yy,sig);continue
        if sig=='-':
            labels.append(f'(no_connect(at {xy(xx,yy)})(uuid "{serial()}"))')
        elif dr==90:
            labels += [wire(xx,yy,xx,yy+2.54),wire(xx,yy+2.54,xx+2.54,yy+2.54),label(sig,xx+2.54,yy+2.54,1)]
        else:
            side=1 if dr==180 else -1
            xb=xx+side*3.81
            # New EP label keeps all existing unrelated UUIDs stable.
            ep=uid(ref+'.EP') if mpn=='ATTINY1627-MUR' and n=='25' else None
            labels += [wire(xx,yy,xb,yy),label(sig,xb,yy,side,identity=ep)]
    a+=f'(instances(project "{proj}"(path "{newpath[name]}"(reference "{ref}")(unit 1)))))'
    return '\n'.join([a,*labels])
def s(x):return round(x/1.27)*1.27
def gl(name,x,y,side=-1):
    return '(global_label "'+name+'" (shape passive)(at '+xy(x,y)+f' {180 if side<0 else 0})'+eff(1.5,'right' if side<0 else 'left')+f'(uuid "{serial()}"))'
pid={'ColdSwitch':'8b29fb1d-f685-5dbd-aa1d-f0b4cf9fffd6','CarrierFeed':'f65f72b6-c120-5f76-beb2-cc83315dc572'}
sid={'ColdSwitch':'965a5aa6-eb6a-571f-b78b-a547cf11dffc','CarrierFeed':'55208a78-6e70-519e-bd14-dd63774ddb1d'}
newpath={key:'/'+pruuid+'/'+val for key,val in pid.items()}
cross={'MIRROR_HI','RPLUS_SS','RMINUS_SS','RUN_IN','R_PRE','N_PROOF','SRC_N','EN_DRIVE_N'}
extra={'R_VALID_INT','H_HEAD_TRAIN'}

root=(P/'SharedHead.kicad_sch').read_text(encoding='utf8').splitlines()
ports={}
for name in pid:
    sheet,=[x for x in root if x.startswith('(sheet ') and '"'+name+'"' in x]
    ports[name]=re.findall(r'\(pin "([^"]+)" passive',sheet)
    assert pid[name] in sheet and ports[name]
# Reserve the root port identifiers introduced with the original capture.
serial.i+=12
linked={p for pair in links for p in pair}
for name,d in pages.items():
    title=d['title']
    a=[f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{sid[name]}")(paper "A0")(title_block(title "{title}")(rev "T4")(company "Modular UPS   /   HOLD")(comment 1 "Design review only. No fabrication, assembly or power."))','(lib_symbols']
    a+=['(symbol "SharedHead:'+n+'"'+lib[n][0] for n in sorted({part[1] for part in d['parts']})]+[')']
    a+=[txt('M O D U L A R     U P S      /      T W O   P O L E    T R A N S F E R      /      # 7 9',17,18,2.05,True,'13 110 112'),txt(title,17,30,4.3,True),txt(d['subtitle'],17,40,2.3),txt('T 4      /      C A N D I D A T E      /      N O   P O W E R',971,19,2.1,True,'160 54 18'),rule(17,46,1150)]
    for k,net in enumerate(ports[name]):
        xx=s(60+88*(k%13)); yy=s(54+10.16*(k//13))
        a.extend([label(net,xx,yy,-1,True) if net in ports[name] else gl(net,xx,yy),wire(xx,yy,xx+5.08,yy),label(net,xx+5.08,yy,1)])
    a+=d['notes']
    join={}
    for pd in d['parts']:
        art=part(*pd)
        if pd[0]=='R91487':
            token='H_HEAD_TRAIN'
            art=art.replace('(label "'+token+'"','(global_label "'+token+'" (shape passive)')
        a.append(art)
    for left,right in links:
        if left not in join:continue
        x,y,net=join[left];xx,yy,n2=join[right]; assert n2==net,(left,right)
        if abs(y-yy)>.001:
            a.append(wire(x,y,x,yy));y=yy
        assert abs(xx-x)>10
        a.append(wire(x,y,xx,yy))
        xx=s(min(x,xx)+3.81)
        a.append(label(net,xx,y).replace('(justify left)','(justify left bottom)'))
    a+=[rule(17,786,1150),txt('HOLD      /      0 units    ·    0 J      /      Keep R2504, R91199 and R91299 absent.     See SharedHead and verification/transfer for unresolved limits and tests.',17,800,2.35,True,'160 54 18')]
    for net in sorted(cross|extra):
        a=[z.replace('(label "'+net+'"','(global_label "'+net+'" (shape passive)') for z in a]
    a+=['(embedded_fonts no))']

    outputs[name+'.kicad_sch']='\n'.join(a)+'\n'
# Keep unrelated child symbols, including the independently owned witness.
original=(P/'SharedHead.kicad_sym').read_text(encoding='utf8')
prefix,_,rear=original.partition('(symbol "T4_')
assert rear and '(symbol "T_' in rear
suffix=rear[rear.index('(symbol "T_'):]
outputs['SharedHead.kicad_sym']=prefix+'\n'.join(
    '(symbol "'+sn+'"'+lib[sn][0] for sn in sorted(lib))+'\n'+suffix


def csv_text(items):
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(items)
    return f.getvalue()


old=read(P/'Parts.csv')
# Preserve existing order of all sheets outside T4, including root aliases.
new=[]
done=set()
for row in old:
    sheet=row['Sheet']
    if sheet not in pages:
        new.append(row)
    elif sheet not in done:
        done.add(sheet)
        new.extend(r for r in plist.values() if r['Sheet']==sheet)
assert done==pages.keys()
outputs['Parts.csv']=csv_text(new)
pinmap=[]
for ref,(pk,src,pp,nets) in mark.items():
    item=plist[ref]
    sheet=item['Sheet']; order=[]
    for j,((num,*_),sig)in enumerate(zip(pp,nets),1):
        order.append(('' if num==str(j) else num+'=')+('NC' if sig=='-' else (sig if sig in cross|extra else ('/' if sig in ports[sheet] else '/'+sheet+'/')+sig)))
    pinmap.append(dict(Sheet=sheet,Ref=ref,Pin_order=' '.join(order),MPN=item['Candidate_MPN'],Package=pk,Source=src))

outputs['TransferPins.csv']=csv_text(pinmap)


if __name__=='__main__':
    if not __debug__: raise SystemExit('Enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,body in outputs.items():
        path=P/name
        if args.write:
            path.write_bytes(body.encode('utf8'))
        elif path.read_bytes()!=body.encode('utf8'):
            raise SystemExit(f'{path.name} differs. Reconcile the native and generated sources.')
    print(f'T4 selector capture, {len(pinmap)} references across {len(pages)} pages. HOLD.')
