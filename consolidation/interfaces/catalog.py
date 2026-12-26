"""I1 external electrical partitions. No executable or fitted permission."""
from pathlib import Path
import csv
from collections import defaultdict
D=Path(__file__).resolve().parent
R=D.parents[1]
def read(p):
    with (R/p).open() as f:return list(csv.DictReader(f))
def write(path,columns,rows):
    with (D/path).open('w',encoding='utf8') as f:
        out=csv.writer(f,lineterminator='\n');out.writerow(columns.split());out.writerows(rows)
def ti(name):return 'https://www.ti.com/lit/ds/symlink/'+name+'.pdf'
def mw(name):return 'https://www.meanwell.com/Upload/PDF/'+name+'/'+name+'-SPEC.PDF'
def adi(name):return 'https://www.analog.com/media/en/technical-documentation/data-sheets/'+name+'.pdf'
P={}; seq=defaultdict(lambda:90000)
assemblies={}
def group(id_,title,scope='head'):
    global page
    page=id_
    assemblies[page]=(title,scope)
def part(ref,value,nets,mpn='',role='',names='',url='',cost='',kind='BUY',scope='',numbers=''):
    if ref.isalpha():
        seq[ref]+=1;ref+=str(seq[ref])
    assert ref not in P,ref
    a=nets.split() if isinstance(nets,str) else list(nets)
    if not names:names=['P'+str(i+1) for i in range(len(a))]
    if isinstance(names,str):names=names.split()
    if not numbers:numbers=[str(i+1) for i in range(len(a))]
    if isinstance(numbers,str):numbers=numbers.split()
    assert len(names)==len(a)==len(numbers),(ref,value,a,names,numbers)
    scope=scope or assemblies[page][1]
    qty={'head':(1,1,0,0),'pod':(0,1,0,0),'compact':(1,0,0,0),'station':(3,14,0,1),
         'jaw':(3,14,0,1),'instrument':(0,0,1,0),'never':(0,0,0,0)}[scope]
    if kind in ['DNP','PORT','EXCLUDED','BOUNDARY']:qty=(0,0,0,0)
    if not mpn and kind=='BUY':kind='RFQ'
    P[ref]=dict(ref=ref,page=page,value=value,pins=list(zip(numbers,names,a)),mpn=mpn or 'OPEN',
                role=role or value,url=url,cost=cost,kind=kind,qty=qty,scope=scope)
    return ref
def port(r,n,role='',names='',numbers=''):
    return part(r,'Boundary',n,'interface',role,names,kind='PORT',numbers=numbers)
def block(r,label,n,role='',names='',scope=''):
    return part(r,label,n,'RFQ-'+r,role,names,kind='RFQ',scope=scope)
def res(v,a,b,r='R',mpn='',role='',cost='',scope=''):
    # Precision values include total error allowance. Individual TCR selection open.
    if not mpn and v in ('10k','47k','100k','1k','470R','100R','2k2','4k7','750R','1M','10M','2R2','10R'):
        mpn='RC0603FR-07'+v.replace('k','K')+'L';cost=.02
    if not mpn and v in ('10k 0.1%','10k0 0.1%','100k 0.1%','200k 0.1%','150k 0.1%','750k 0.1%','75k0 0.1%','107k 0.1%','121k 0.1%','316k 0.1%','3k32 0.1%','1k65 0.1%','1k00 0.1%','20.0k 0.1%','221k 0.1%','182k 0.1%','143k 0.1%','113k 0.1%','82k5 0.1%','105k 0.1%','499k 0.1%','68k1 0.1%','137k 0.1%'):
        value=v.split()[0].replace('k00','k').replace('k0','k').replace('20.0','20').upper()
        mpn='RT0603BRD07'+value+'L';cost=.12
    return part(r,v,[a,b],mpn,role or '0603 signal unless explicit rating. Check installed error.',cost=cost,scope=scope)
def cap(v,a,b,r='C'):
    mpn={'10n':'GRM188R71H103KA01D','100p C0G':'GRM1885C1H101JA01D','1n':'GRM188R71H102KA01D','100n':'GRM188R71H104KA93D','1u':'GRM21BR71E105KA99L','10u':'GRM31CR71E106KA12L','22u':'GRM32ER71E226KE15L'}
    return part(r,v,[a,b],mpn.get(v,''),'Effective capacitance and HF loop at installation required',cost=.12 if v in mpn else '')
def omit(a,b,role,r='R'):
    return part(r,'OPEN',[a,b],'DNP',role,kind='DNP')
def fuse(ref,a,b,role):
    return part(ref,'DC fuse',[a,b],'',role+' / selectivity, breaking capacity, pulse test and holder unresolved')
def and3(a,b,c,y,v,g):
    part('U','AND3',[a,g,b,y,v,c],'SN74LVC1G11DBVR','positive proofs','A GND B Y VCC C',ti('sn74lvc1g11'),.24)
    cap('100n',v,g)
def latch(clock,data,ok,y,v,g):
    part('U','DFF',[clock,data,'-',g,y,ok,v,v],'SN74LVC1G74DCUR',
         'Dominant clear. No asynchronous preset. Clock rising only.','CLK D Q_N GND Q CLR_N PRE_N VCC',ti('sn74lvc1g74'),.35)
    cap('100n',v,g)
def opto(a,ag,y,v,g,rv='470R'):
    z=y+'_LED'
    res(rv,a,z)
    part('U','Photo NPN',[z,ag,y,v],'LTV-817S','Positive telemetry. Measure CTR, turnoff and power-off paths. No fast trip credit.','A K E C','https://www.liteon.com/',.55)
    res('10k',y,g)
def level(v,sig,y,g):
    # Push-pull input, polarity preserving. Drain output retains a positive signal only while input is high.
    res('10k',sig,g)
    part('U','buffer',[v,sig,g,y,v],'SN74LVC1G126DBVR','5 V tolerant input to 3V3. Check Ioff and pin injection.','OE A GND Y VCC',ti('sn74lvc1g126'),.18)
    res('10k',y,g);cap('100n',v,g)
def window(v,g,rail,y,low,high):
    for leg,val in zip(('L','H'),(low,high)):
        res(val,rail,y+leg);res('10k 0.1%',y+leg,g)
    part('U','Window',[y,g,y+'L',y+'H',v,y],'TPS3700DDCR','Open drain pair. External PG evidence separately required.',
         'OUTA GND INA INB VDD OUTB',ti('tps3700'),.92)
    res('10k',v,y);cap('100n',v,g)
def buck(src,out,g):
    n=out+'_'
    part('U','5V buck',[g,n+'SW',src,n+'FB','-',n+'BST'],'TPS54302DDCR','5.00 V nominal. EN float uses internal pull-up.',
          'GND SW VIN FB EN BOOT',ti('tps54302'),1.12)
    cap('10u',src,g);cap('100n',n+'SW',n+'BST');cap('22u',out,g);cap('22u',out,g)
    part('L','10uH',[n+'SW',out],'SRN6045-100M','Screen peak saturation, EMC and loop response',cost=.8)
    res('74k0 0.1%',out,n+'FB');res('10k0 0.1%',n+'FB',g)
def tee(a,b,g,lim='1k65 0.1%'):
    # One latch-off protected load, reverse blocking. Not a complete trunk breaker.
    n=b+'_'
    part('U','eFuse',[n+'EN',n+'OV','-',n+'FL_N',a,b,n+'DVDT',g,n+'ILM','-'],
         'TPS259470LRPWR','Latch-off protected tee. Test restart after UV and both directions.',
         'EN OVLO AUXOFF FLT_N IN OUT DVDT GND ILM ITIMER',ti('tps25947'),2.60)
    for x,r in [('EN','750k 0.1%'),('OV','105k 0.1%')]:
        res(r,a,n+x);res('100k 0.1%' if x=='EN' else '10k0 0.1%',n+x,g)
    res(lim,n+'ILM',g);res('100R',n+'DVDT',n+'DV');cap('100n',n+'DV',g);cap('1u',a,g);res('47k',g,n+'FL_N')
    port('TP',n+'FL_N '+g,'FLT open-drain, default low. Only a qualified floating 3V3 test pull-up may query.')
def iso(a,g,v,r,volts=5,ref='U'):
    mn='SCW03A-'+('05' if volts==5 else '12')
    part(ref,'ISO '+str(volts)+'V',[g,g,'-','-',v,r,a,a],mn,
          '9–18 V primary, check minimum load, creepage and transients','IN_N IN_N NC NC OUT_P OUT_N IN_P IN_P',
          mw('SCW03'),12,numbers='2 3 9 11 14 16 22 23')
    cap('1u',a,g);cap('1u',v,r)
    res('75R 1W' if volts==5 else '430R 1W',v,r,role='Preload to cover minimum DC load at no demand')
def microiso(a,g,v,r):
    part('U','ISO 5V',[a,g,a,g,'-',g,g,g,r,r,r,r,v,v,r,r],'UCC12050DVER',
         'Isolated 5 V 0.5 W family. Use derated 65 mA screen. Check layout and EMI.',
         'EN GNDP VINP SYNC SYNC_OK NC NC NC GNDS NC NC NC SEL VISO GNDS GNDS',ti('ucc12050'),5.5)
    for h,k in [(a,g),(v,r)]:cap('10u',h,k);cap('100n',h,k)
def driver(src,g,en,gate,ss,tag):
    # DC charge-pump driver. Mandatory check of static external gate loading.
    part('U','HS pump',[src,'-',g,en,g,tag+'DN',tag+'UP',ss,tag+'BST','-',g],
         'LTC7001IMSE#PBF','Check dc gate load, optional external bootstrap path, TS and stored charge.',
         'VCC VCCUV GND INP OVLO TGDN TGUP TS BST NC EP',adi('ltc7001'),6.5)
    cap('1u',src,g);cap('100n',src,g);cap('1u',tag+'BST',ss)
    res('2R2',tag+'DN',gate);res('10R',tag+'UP',gate);res('10k',en,g)
    # Driven ON path is physically absent. Gate bleeder deliberately remains.
    res('1M',gate,ss)
def cut(a,b,src,g,y,tag):
    mid=tag+'SS';gate=tag+'G'
    for node in (a,b):
        part('Q','100 V N',[gate,node,mid],'IPP023N10N5',
             'Common-source back-to-back. Insulate drain tab. Verify SOA, TVS and static gate load.',
             'G D S','https://www.infineon.com/part/IPP023N10N5',4.2)
    omit(y,tag+'EN','Fast electronic interruption study. No gate permit.')
    driver(src,g,tag+'EN',gate,mid,tag)
    part('D','Bidirectional TVS',[a,b],'','Size to parasitic L and peak current including fault clamp. Need <100 V worst case.')
