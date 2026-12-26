"""Build R1 Control from the frozen C inputs. KiCad 9.0.2 / Debian library."""
from common import *
import tempfile,shutil,types
import pcbnew as k
B=P/'control'
sys.path[:0]=[str(P/'limits'),str(B)]
import revision as rev
import build,schematic,components3d
C=OUT/'Control'
C.mkdir(exist_ok=True,parents=True)
s,cards,old=build.extract()
rev.prepare(s,old)
orig=set(s)
groups={}
heights={}
def add(r,v,lib,nets,x,y,angle=0,h=1.,names=None,types={},rear=False):
    assert r not in s,r
    s[r]=(v,lib,pins(names,nets,types),x,y,angle,'R1')
    groups.setdefault(group,[]).append(r);old[r]=r;heights[r]=h
    if rear:rev.rear[r]={'height':h}
def cap(i,n,x,y,a=0,v='100n X7R',g='PGND',lib=C0402,rear=False):
    add('C'+str(i),v,lib,[n,g],x,y,a,.7 if lib==C0402 else 1.05 if lib==C0603 else 1.45,rear=rear)
def res(i,n,x,y,a=0,v='47k',g='PGND',rear=False):
    add('R'+str(i),v,R0402,[n,g],x,y,a,.65,rear=rear)
def pad(ref,n,x,y,a=0,rear=False):
    add(ref,n,WIRE,n,x,y,a,0,rear=rear)
def alter(ref,pin,kind=None,n=None):
    t=s[ref][2];p=str(pin);fn,net,k=t[p];t[p]=fn,n or net,kind or k
mut(s,'R501',lambda v,f,*t:('WSK25125L000DEA 1W HOLD','WireHands:WSK2512_T119_R1',*t))
for i in [1202,1203]:mut(s,'TP'+str(i),lambda v,f,*t:(v,WIRE,*t))
for ref in ['TP1208','TP1210']:alter(ref,1,'passive')
# TIM1 hardware compare pins instead of a DAC. These are inactive/request-only.
group='33   /   U701   •   Local controller and clock'
maprows=rows(ROOT/'l32/electrical/firmware_map.csv')
change={6:'NC',10:'POST_ADC',17:'SET_ADC',18:'WD_KICK',22:'BR_ADC',42:'CMD_PWM',43:'PACK_PWM',52:'AUX_ARM',53:'RUN_ARM',55:'ENROLLED',62:'FRONT_REQ'}
names=[p['Pad'] for p in maprows]
signals=[change.get(i,p['Signal']) for i,p in enumerate(maprows,1)]
# Keep ADC return local to the PGND domain. The remote analog command returns via J677 only.
signals[26]='PGND'
types={i:'bidirectional' for i in range(1,65)}
types.update({i:'power_in' for i in [1,15,16,27,28,29,31,32,47,48,63,64]})
types.update({i:'input' for i in [2,3,4,5,8,9,10,11,12,13,14,17,20,22,23,25,26,36,38,39,45,51,56,57,58,59,60,61]})
add('U701','STM32G474RET6','Package_QFP:LQFP-64_10x10mm_P0.5mm',signals,37.05,34.05,0,1.6,names,types)
add('X701','ASE-16.000MHZ-LC-T','Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm','V3V3 PGND OSC_IN V3V3',27.6,29,0,1.3,'OE GND OUT VDD',{3:'output'})
cap(711,'V3V3',29,26)
res(701,'BOOT0',39,24.9,v='10k')
res(702,'NRST',28.2,31.8,g='V3V3',v='10k')
cap(701,'NRST',28.2,33.15)
for i,x,y,a in [(702,33.5,25.9,0),(703,29.65,38.6,90),(704,40.5,42.2,0),(705,45.25,30.8,90)]:
    cap(i,'V3V3',x,y,a)
cap(706,'V3V3',36.4,25.6,v='4u7 10V',lib=C0603)
add('FB701','BLM18AG601SN1D','Inductor_SMD:L_0603_1608Metric','V3V3 VDDA',33.1,43,0,1.)
for i,x,y,v in [(707,35.5,42.2,'100n'),(708,35.5,43.45,'1u'),(709,38,42.2,'100n'),(710,38,43.45,'1u')]:
    cap(i,'VDDA',x,y,v=v)
group='34   /   Analog readback, boot and isolated fixture boundary'
for i,n in enumerate(['SWDIO','SWCLK','NRST','V3V3','PGND']):pad('TP'+str(7301+i),n,45.9,33.8+i*1.85,90)
# Resistive tee keeps MCU sample/hold charge out of the trip comparators. Verify ADC injection.
for i,(n,out,x,y) in enumerate([('POST_AVG','POST_ADC',29,35),('PACK_SET','SET_ADC',27.9,39),('BR_I','BR_ADC',28.1,41.8)]):
    res(721+i,n,x,y,g=out,v='22k 0.1%' if i==2 else '10k 0.1%')
    cap(721+i,out,x,y+1.25,v='1n C0G')
res(724,'BR_ADC',30.45,43.7,v='22k 0.1%')
res(725,'FDCAN_TX',42,25.5,g='V3V3',v='10k')
res(703,'FRONT_REQ',44.75,26)
res(708,'DIAG_P',30.55,41.65)
res(709,'DIAG_N',44.8,28)
group='35   /   U711 U712   •   One-way readback only'
# SN74LVC244A PW. Hard inputs are read-only. Unused channels tied low with outputs open.
for i,(xs,inputs) in enumerate([(31,['FAULT_N','PORT_LOCKED','SAFE_OFF','MAIN_FB','PRE_FB','K_OUT_FB','PGND','PGND']),
                                (41.6,['FRONT_OK','PROOF_OK','RUN_OK','PERMIT','HARD_OK','PGND','PGND','PGND'])]):
    a,b,c,d,e,f,g,h=inputs
    def mon(n):return 'MON_'+n if n!='PGND' else 'NC'
    add('U'+str(711+i),'SN74LVC244APWR','Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',
        ['PGND',a,mon(h),b,mon(g),c,mon(f),d,mon(e),'PGND',e,mon(d),f,mon(c),g,mon(b),h,mon(a),'PGND','V3V3'],
        xs,48.5,0,1.4,'OE1_N A1 Y8 A2 Y7 A3 Y6 A4 Y5 GND A5 Y4 A6 Y3 A7 Y2 A8 Y1 OE2_N VCC',
        {**{j:'input' for j in (1,2,4,6,8,11,13,15,17,19)},**{j:'output' for j in (3,5,7,9,12,14,16,18)},10:'power_in',20:'power_in'})
    cap(730+i,'V3V3',xs+4.8,45.8,90)
group='36   /   Isolated CAN FD tap   •   no termination'
add('U707','ISO1042DWVR','Package_SO:SOIC-8_7.5x5.85mm_P1.27mm','V3V3 FDCAN_TX FDCAN_RX PGND AUX_R CANL CANH CAN_5V',11.8,100.1,180,2.7,'VCC1 TXD RXD GND1 GND2 CANL CANH VCC2',{1:'power_in',2:'input',3:'output',4:'power_in',5:'power_in',6:'bidirectional',7:'bidirectional',8:'power_in'})
cap(732,'V3V3',19.45,101.6,90,lib=C0603)
cap(733,'CAN_5V',4.0,100.0,-90,g='AUX_R',lib=C0603,rear=True)
for i,n in enumerate(['AUX_R','CANL','CANH','CAN_5V']):pad('J'+str(7401+i),n,1.85,97+i*2.25,90)
group='37   /   Retained 10.5 V input   •   V5 and V3V3 conversion'
# Two independent AP63200 adjustable synchronous bucks. VIN must be protected upstream.
for i,(net,y,rt,L) in enumerate([('V5',5.8,'52k3 0.1%','10u'),('V3V3',17.1,'31k2 0.1%','6u8')]):
    sw='SW_'+net;fb='FB_'+net;bt='BST_'+net
    add('U'+str(702+i),'AP63200WU-7','Package_TO_SOT_SMD:TSOT-23-6',[fb,'RET10','RET10','PGND',sw,bt],
        58,y,0,1.1,'FB EN IN GND SW BST',{1:'input',2:'input',3:'power_in',4:'power_in',5:'output'})
    cap(740+i*10,'RET10',57.9,y+2.8,lib=C0805,v='10u 25V')
    cap(741+i*10,bt,60.8,y-3.3,g=sw,lib=C0603)
    add('L'+str(702+i),L+' SRN4018','Inductor_SMD:L_Bourns-SRN4018',[sw,net],63.2,y,0,1.8)
    for j in range(2):cap(742+i*10+j,net,67.25,y-1.95+3.9*j,90,lib=C0805,v='22u 10V')
    res(740+2*i,net,56.3,y-2.85,g=fb,v=rt)
    res(741+2*i,fb,54.35,y-1.4,90,v='10k0 0.1%')
    pad('J'+str(7451+i*2),'RET10',54.4,y+1.6,90)
    pad('J'+str(7452+i*2),'PGND',54.4,y+3.65,90)
group='38   /   Rail windows and fast hardware veto'
for i,(rail,x,rt,rb) in enumerate([('V5',24,'110k','120k'),('V3V3',32.8,'69k8','76k8')]):
    uv='UV_'+rail;ov='OV_'+rail
    add('U'+str(704+10*i),'TPS3700DDCR',SOT6,['RAILS_OK','PGND',uv,ov,'V3V3','RAILS_OK'],x,98,0,1.1,
        'OUTA GND INA+ INB- VDD OUTB',{1:'open_collector',2:'power_in',3:'input',4:'input',5:'power_in',6:'open_collector'})
    cap(760+i,'V3V3',x+2.9,97.9,90)
    for j,(node,v) in enumerate([(uv,rt),(ov,rb)]):
        a=x-1.4+2.8*j
        res(760+4*i+2*j,rail,a,101.4,0,v+' 0.1%',node)
        res(761+4*i+2*j,node,a,102.9,0,'10k0 0.1%')
# AND each fresh edge proof with independent external interlock (which must be fail low)
res(768,'RAILS_OK',34.1,95.2,g='V3V3',v='10k')
res(769,'EXT_OK',37.6,95.2,v='10k')
res(770,'RET_OK',40.6,95.2,v='10k')
add('U611','SN74HCS21PWR','Package_SO:TSSOP-14_4.4x5mm_P0.65mm',
    'EXT_OK WD_ALIVE NC CMD_ALIVE POWER_OK HARD_OK PGND POWER_OK RAILS_OK CLK_RST_N NC RET_OK RAILS_OK V3V3',41.9,99.8,0,1.4,
    'A1 B1 NC C1 D1 Y1 GND Y2 A2 B2 NC C2 D2 VCC',{6:'output',8:'output',14:'power_in',7:'power_in'})
cap(762,'V3V3',46.7,98.2,90)
for i in [1304,1207]:alter('TP'+str(i),1,'passive')
group='39   /   Watchdogs   •   rising transitions mandatory'
for i,(x,sig,n,v) in enumerate([(4.4,'WD_KICK','WD','30k1'),(12.7,'CMD_FRESH','CMD','18k2')]):
    add('U'+str(604+i),'SN74LVC1G123DCUR','WireHands:DCU0008',
        ['PGND',sig,'CLK_RST_N','PGND',n+'_ALIVE',n+'_EXT',n+'_TIM','V3V3'],x,20.75,0,1.1,
        'A B CLR_N GND Q CEXT REXT VCC',{1:'input',2:'input',3:'input',4:'power_in',5:'output',8:'power_in'},True)
    cap(770+i*3,'V3V3',x-3.05,20.7,90,rear=True)
    cap(771+i*3,n+'_EXT',x-1.7,23.15,v='100n stable',g=n+'_TIM',lib=C0603,rear=True)
    res(771+i*3,n+'_TIM',x-1.8,18.4,v=v+' 0.1%',g='V3V3',rear=True)
    res(772+i*3,sig,x+2,18.4,rear=True)
for i,n in enumerate(['PULSE_P','PULSE_N','CS_N_P','CS_N_N']):
    res(780+i,n,(21.8+i*2.4 if i<2 else 17+(i-2)*2.4),25.1,g='PGND' if i<2 else 'V3V3',v='47k' if i<2 else '10k')
group='40   /   Acquisition boundaries   •   logic side only'
# Supply no exposed harness live potential at the MCU. Each ADC/instrument interface is still required.
for j,row in enumerate([['SCLK_P','DOUT_P','DIN_P','CS_N_P','DRDY_P','DIAG_P','PULSE_P','PGND'],
                        ['SCLK_N','DOUT_N','DIN_N','CS_N_N','DRDY_N','DIAG_N','PULSE_N','PGND'],
                        ['VPOST_A_IN','VRAW_A_IN','VPROT_A','VLV_A','VHV_A','VBUS_A','T_AMB','PGND']]):
    if j==2:group='41   /   Buffered analog boundary   •   no raw jaw connections'
    for i,n in enumerate(row):
        pad('J'+str(7501+j*10+i),n,1.65+1.9*i+(2 if i>=2 else 0),15.55+3.36*j)
group='42   /   Independent proof and permission interface   •   basic logic levels'
for j,row in enumerate([['FAULT_N','PORT_LOCKED','SAFE_OFF','MAIN_FB','PRE_FB','K_OUT_FB','FRONT_OK','PROOF_OK'],
                        ['PERMIT','FRONT_REQ','EXT_OK','RET_OK','BRANCH_TRIP','INPUT_LOSS','BR_CLEAR','PGND']]):
    for i,n in enumerate(row):pad('J'+str(7601+j*10+i),n,26+i*2.75,99.5+3.5*j,rear=True)
# R1-specific capture fields. Power sources are intermediate switch outputs and passive LC filters.
for ref in ['L702','L703','FB701']:alter(ref,2,'power_out')
for ref in ['J7451','J7404','J7401']:alter(ref,1,'power_out')
for r in [s for s in s if s.startswith('J75') or s.startswith('J76')]:
    if s[r][2]['1'][1] in 'FAULT_N PORT_LOCKED SAFE_OFF MAIN_FB PRE_FB K_OUT_FB FRONT_OK PROOF_OK PERMIT DRDY_P DRDY_N DOUT_N DOUT_P VRAW_A_IN VPROT_A VLV_A VPOST_A_IN VHV_A VBUS_A T_AMB'.split():
        alter(r,1,'output')
# Native schematic expansion retains every original cell, extends the page downward.
def expand(put,note,box,line):
    rev_extra(put,note,box,line)
    y0=831
    for title,refs in groups.items():
        # Fill columns using actual symbol heights (U701 needs a complete column to itself).
        cols=[[]];height=0
        for r in refs:
            count=len(s[r][2]);d=14 if count<3 else ((count+1)//2)*5.08+12
            if height+d>196 and cols[-1]:cols.append([]);height=0
            cols[-1].append((r,height+d/2));height+=d
        for i,c in enumerate(cols):
            x=23+colnum[0]%10*114;y=y0+(colnum[0]//10)*234;colnum[0]+=1
            box(x,y,110,229);line(x,y+18,x+110,y+18)
            note(x+4,y+6,title.split('   •')[0][:55] if i==0 else title[:2]+'   /   continued',1.85)
            if '   •' in title and i==0:note(x+4,y+12,title.split('   •')[1][:56],1.52)
            for r,h in c:put(r,x+55,y+23+h)
    assert colnum[0]<=20,colnum
    note(23,1317,'R1     /     HOLD     •     JP602 AND FOUR SELECTION ARMS OPEN     •     NO BATTERY, OUTPUT OR TEST AUTHORITY',3.3)
rev_extra=rev.panels_extra;rev.panels_extra=expand;colnum=[0]
rev.text=lambda t:t.replace('CONTROL B      •      10 A BATTERY INPUT','CONTROL R1      •      CURRENT AND SUPERVISION').replace('Supply symbols denote the external fixture boundary. PGND is common to both rails.','TP1208, TP1210 and TP7304 are sense only. Do not inject the rails.').replace('TP8200 requires a bounded external duty request. Return via AGND.','U701 TIM1_CH1 at TP8200. Check local ground shift against AGND.')
def record():
    labels={6:'Unused, HSE bypass',10:'POST_AVG via 10k / 1n',17:'PACK_SET via 10k / 1n',18:'Watchdog service',22:'BR_I via 22k / 22k and 1n',27:'ADC return PGND',42:'TIM1_CH1 command',43:'TIM1_CH2 pack',44:'Command watchdog',52:'Standby strobe',53:'Run strobe',55:'Cold admission',62:'Front request'}
    pulls={24:'10k up R782',34:'10k up R783',40:'47k down R780',41:'47k down R781',18:'47k down R772',42:'10k down AGND R8220',43:'10k down R8403',44:'47k down R775',46:'10k up R725',52:'10k down R8307',53:'10k down R8308',54:'47k down R704',55:'47k down R706',61:'10k down R701',62:'47k down R703',30:'47k down R708',33:'47k down R709',7:'10k up R702',5:'16MHz HSE bypass X701'}
    write(OUT/'U701.csv','Pin Pad Net Assignment Passive Release',[(i,names[i-1],signals[i-1],labels.get(i,p['Function']),pulls.get(i,'-'),'HOLD') for i,p in enumerate(maprows,1)])
record()
os.chdir(C)
build.HERE=components3d.HERE=C
shutil.copytree(B/'Shapes',C/'Shapes',dirs_exist_ok=True)
if OUT!=D:
    for shape in (D/C.name/'Shapes').glob('R1_*.step'):shutil.copy(shape,C/'Shapes')
build.project(s);kelvin(C/'WireHands.pretty')
exec(compile(replace((B/'schematic.py').read_text(),'(paper "A0")','(paper "User" 1189 1360)'),str(B/'schematic.py'),'exec'),schematic.__dict__)
schematic.write(s,build.uid,revision=rev)
f=C/'Control.kicad_sch'
f.write_text(f.read_text().replace('(rev "C")','(rev "R1")'))
if '--pins' in sys.argv:sys.exit()
# Only the negotiation code for guard and digital signals changes. Keep the established
# clock through line, input copper and the hand-routed phase/analog critical nets.
def addition(zone,trace,via,obstacle,fixed,groups,coords):
    F,B,G,I=k.F_Cu,k.B_Cu,k.In1_Cu,k.In4_Cu
    # V5 spreader on In4 with separate B.Cu drop. V3V3 uses its own In4 throat.
    zone(G,'PGND',[(53,.6),(69.3,.6),(69.3,23.3),(68,24),(54,24),(53,23.3)])
    zone(I,'V5',[(53.1,.7),(69,.7),(69,11.35),(53.1,11.35)])
    zone(I,'V3V3',[(47,23.6),(53.1,23.6),(53.1,11.8),(69,11.8),(69,22.8),(56.8,22.8),(55.75,24.65),(49.1,24.65),(48.3,24.65),(47,24.65)])
    trace("V3V3",(47.2,24.32),(47.2,23.32),I,.25)
    trace("V3V3",(47.2,23.32),(53.65,23.32),I,.25)
    for l in (F,B,G,I,k.In2_Cu,k.In3_Cu):
        zone(l,None,[(0,92.7),(15.9,92.7),(15.9,106),(8.3,106),(8.3,96.2),(0,96.2)])
    def each(n,points,w=.3,l=F):
        for a,b in zip(points,points[1:]):trace(n,a,b,l,w)
    def clear(refs):
        for ref in refs:
            for i,(_,n,_) in s[ref][2].items():
                if n!='NC':groups[n].remove(ref+'.'+i)
    new=set(sum(([f'U{702+j}',f'L{702+j}',f'J{7451+2*j}',f'J{7452+2*j}']+
        [f'C{740+10*j+k}' for k in range(4)]+[f'R{740+2*j+k}' for k in range(2)] for j in range(2)),[]))
    clear(new)
    for j,(rail,y) in enumerate([('V5',5.8),('V3V3',17.1)]):
        def path(n,*p,w=.3,l=F):each(n,[(x,y+dy) for x,dy in p],w,l)
        def hole(n,x,dy):via(n,(x,y+dy))
        sw='SW_'+rail;bt='BST_'+rail;fb='FB_'+rail
        path('RET10',(54.4,1.6),(55.4,1.6),(56.05,.95),(56.8625,.95),(56.8625,0),w=.48)
        path('RET10',(56.8625,.95),(56.95,1.0375),(56.95,2.8),w=.6)
        hole('RET10',55.6,2.8)
        path('RET10',(56.95,2.8),(55.6,2.8),w=.6)
        path('PGND',(54.4,3.65),(54.4,4.65),w=.6)
        hole('PGND',54.4,4.65)
        path('PGND',(59.1375,.95),(59.1375,2.5125),(58.85,2.8),(58.85,4),w=.6)
        hole('PGND',58.85,4)
        path('PGND',(59.1375,1.8),(60,1.8),w=.48)
        hole('PGND',60,1.8)
        path(bt,(59.1375,-.95),(59.1375,-1.7125),(59.625,-3.3),(59.975,-3.3))
        path(sw,(59.1375,0),(61.675,0),(61.675,-3.25),(61.625,-3.3),w=.52)
        path(fb,(56.8625,-.95),(56.81,-1.0025),(56.81,-2.85))
        path(fb,(56.8625,-.95),(55.9,-.95),(55.84,-.89),(54.35,-.89))
        path(rail,(55.79,-2.85),(55.79,-3.5))
        hole(rail,55.79,-3.5)
        path('PGND',(54.35,-1.91),(54.35,-3))
        hole('PGND',54.35,-3)
        path(rail,(64.725,0),(65.9,0),(65.9,2.9),(67.25,2.9),w=.67)
        path(rail,(65.9,0),(65.9,-1),(67.25,-1),w=.67)
        for dy in [-1,2.9]:hole(rail,65.9,dy)
        for dy in [-2.9,1]:
            path('PGND',(67.25,dy),(68.5,dy),w=.65)
            hole('PGND',68.5,dy)
    each('RET10',[(55.6,8.6),(57.4,10.4),(57.4,18.1),(55.6,19.9)],.7,B)
    via('V5',(53.04,8.6));via('V5',(25.9,26.1))
    fixed('V5',[(53.04,8.6),(53.04,23.66),(52.9,23.8),(26.8,23.8),(25.9,24.7),(25.9,26.1)],B,.64)
    obstacle('V5','-',25.9,26.1,0,0,.3,3,1)
    # Physical barrier all layers. No copper from either logic plane below y92.7 here.
    clear(['C733','J7401','J7402','J7403','J7404'])
    for pin,n in enumerate(['AUX_R','CANL','CANH','CAN_5V'],5):
        groups[n].remove('U707.'+str(pin))
    each('AUX_R',[(1.85,97),(3.1,97),(4.295,98.195),(6.475,98.195)])
    each('CANL',[(1.85,99.25),(3.6,99.25),(3.815,99.465),(6.475,99.465)],.22)
    each('CANH',[(1.85,101.5),(2.85,101.5),(3.615,100.735),(6.475,100.735)],.22)
    each('CAN_5V',[(1.85,103.75),(4.95,103.75),(6.475,102.225),(6.475,102.005)])
    # Carry the bypass return underneath only within the isolated island.
    via('AUX_R',(4.6,98.195))
    via('CAN_5V',(4.1,103.75))
    each('AUX_R',[(4.6,98.195),(4,98.795),(4,99.175)],.3,B)
    each('CAN_5V',[(4,100.825),(4,103.65),(4.1,103.75)],.3,B)
    for n in list(groups):
        if not groups[n]:del groups[n]
def install(b):
    oldmodels={f.GetReference():f.Models()[0].m_Filename for f in cards['R1'].GetFootprints() if len(f.Models())}
    for f in b.GetFootprints():
        r=f.GetReference()
        f.Models().clear()
        if r in oldmodels and r not in ('TP1202','TP1203'):
            a=k.FP_3DMODEL();a.m_Filename=oldmodels[r];f.Models().push_back(a)
        elif r in heights and heights[r]>0:
            a=k.FP_3DMODEL();a.m_Filename='${KIPRJMOD}/Shapes/R1_'+f.GetFPIDAsString().split(':')[1]+'.step';f.Models().push_back(a)
cards['R1']=k.LoadBoard(str(P/'limits/Control/Control.kicad_pcb'))
components3d.install=install
with tempfile.TemporaryDirectory() as tmp:
    code=(B/'build.py').read_text().split("if __name__==")[0]
    code=replace(code,'if key in (\'guard\',\'Interlock\')','if key in (\'guard\',\'Interlock\',\'R1\')')
    code=replace(code,'if ref.startswith("U") and ref not in extra:', 'if ref.startswith("U") and ref not in extra and key!="R1":')
    code=replace(code,'if ref in extra:height=extra[ref][\'height\']','if ref in extra:height=extra[ref][\'height\']\n        if ref in heights:height=heights[ref]')
    code=replace(code,"if revision:direct.update(revision.bypass)","if revision:direct.update(revision.bypass)\n    addition(zone,trace,via,obstacle,fixed,groups,coords)")

    code=replace(code,"    silk(59.5,8,'CONTROL',1.65)", "    # REV R1 silk in place of the old title")
    code='\n'.join(line for line in code.splitlines() if not any('silk('+tag in line for tag in ['59.5,','38.5,','21,26,','24,99,','24,102,']))
    code=replace(code,'if revision:revision.legends(silk)','if revision:silk(24,88,"CONTROL R1   /   HOLD",1,True)')
    code=replace(code,"'C / CURRENT'","'R1 / HOLD'")
    code=replace(code,'b.SetCopperLayerCount(4)','b.SetCopperLayerCount(6)')
    code=code.replace('k.In2_Cu','k.In4_Cu')
    code=replace(code,'for layer in [k.F_Cu,k.In1_Cu,k.In4_Cu,k.B_Cu]', 'for layer in [k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu]')
    code=code.replace('zone(z.GetLayer(),','zone(k.In4_Cu if z.GetLayer()==k.In2_Cu else z.GetLayer(),')
    code=code.replace('convert(t.GetEnd()),t.GetLayer(),','convert(t.GetEnd()),k.In4_Cu if t.GetLayer()==k.In2_Cu else t.GetLayer(),')
    a=code.index('    exe=stage');z=code.index('    # REV R1',a)
    code=code[:a]+'    replay(b,jobs,via,trace,net)\n'+code[z:]
    code=replace(code,'    r.check_returncode()','')
    code=replace(code,"    Path('Control.kicad_pcb').write_text(raw)", "    Path('Control.kicad_pcb').write_text(rebuild_stack(raw))")
    def rebuild_stack(raw):
        # Same 280 um outer dielectric spacing. Use 35 um L3/L4 only for signals.
        a=raw.index('(layer "dielectric 2"');z=raw.index('(layer "B.Cu"',a)
        mid=''
        for i,di,mat,cu in [(2,.18,'core',.035),(3,.31,'prepreg',.035),(4,.18,'core',.07),(5,.28,'prepreg',0)]:
            mid+=f'(layer "dielectric {i}" (type "{mat}") (thickness {di}) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))\n'
            if cu:mid+=f'(layer "In{i}.Cu" (type "copper") (thickness {cu}))\n'
        return raw[:a]+mid+raw[z:]
    def replay(b,jobs,via,trace,net):
        import subprocess
        job='\n'.join(jobs)
        digest=hashlib.sha256(job.encode()).hexdigest()
        assert digest=='8ac469ee2d70ec06065af12f760e0ba38c7908f9e0c17f9465a324ded60cdfee',digest
        if '--solve' in sys.argv:
            exe=Path(tmp)/'route'
            subprocess.run(['g++','-std=c++17','-O3',D/'route.cpp','-o',exe],check=True)
            result=subprocess.run([exe],input=job,text=True,stdout=subprocess.PIPE,check=True)
            assert (D/'ControlRoutes.txt').read_text()==result.stdout
        if '--place' in sys.argv:return
        layer=[k.F_Cu,k.B_Cu,k.In2_Cu,k.In3_Cu]
        for row in (D/'ControlRoutes.txt').read_text().splitlines():
            if row=='V3V3 0 352 988 0 353 988':continue # 0.1 mm overshoot
            n,*items=row.split()
            l,x,y,q,u,v=map(int,items)
            if l==q:trace(n,(x/10,y/10),(u/10,v/10),layer[l],.20)
            elif q==1:via(n,(x/10,y/10))
            else:
                t=k.PCB_VIA(b);t.SetPosition(build.pt(x/10,y/10));t.SetWidth(k.F_Cu,600000);t.SetDrill(300000)
                t.SetViaType(k.VIATYPE_BLIND_BURIED)
                t.SetLayerPair(*((k.F_Cu,k.In2_Cu) if l==0 else (k.In3_Cu,k.B_Cu)))
                t.SetNet(net(n));b.Add(t)
    build.replay=replay;build.rebuild_stack=rebuild_stack
    from functools import lru_cache
    cache=lru_cache(None)(k.FootprintLoad)
    build.load=lambda d,n:cache(d,n).Duplicate()
    code=replace(code,'k.FootprintLoad(', 'load(')
    build.addition=addition;build.heights=heights
    build.__dict__['__name__']='build'
    exec(compile(code,str(B/'build.py'),'exec'),build.__dict__)
    os.chdir(C);build.HERE=C
    build.build(s,cards,old,revision=rev)

# Replay first, then recheck the opposite copper for lower-cost extensions. Reload before
# refill to ensure the project stack and same-net zones have been registered by KiCad.
if '--place' not in sys.argv:
    import blind
    pro=C/'Control.kicad_pro';saved=pro.read_bytes()
    board=C/'Control.kicad_pcb'
    b=k.LoadBoard(str(board))
    blind.optimize(b)
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(board),b)
    pro.write_bytes(saved)
