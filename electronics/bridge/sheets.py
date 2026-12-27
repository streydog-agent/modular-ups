"""Two-board power ECO for SharedStation. Review symbols, no routing or CAM."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EL = HERE.parent
PROJ = EL/'distribution/SharedStation'
sys.path.insert(0, str(EL/'head'))
from capture import Item, Sheet, pins, uid


ROOT = 'a7b85311-23dd-5642-9afc-9fc2db7b91f5'
G = 'STN_RET_HIGH_CURRENT'
PORTS = {G, 'RET10', 'V10_AUX', 'V5', 'V3V3', 'L_IN', 'LEG_H', 'HV_LOCAL',
         'BOOST_IN', 'F_OVP5_A', 'F_OVP5_B', 'OVP5_A', 'OVP5_B', 'OVP_A', 'OVP_B'}
# Only these four bridge-local names have consumers on the M1 peak sheet.
PICKUPS = {f'{a}{k}_K': f'BR_{a}{k}_K' for a in 'AB' for k in '12'}
SHARED = {*PICKUPS.values(), 'BR_GO_A', 'BR_GO_B', 'BR_EN', 'BR_ISETA', 'BR_SS',
          'BR_COMP1', 'BR_COMP2', 'BR_AGND', 'BR_STOP_1', 'BR_STOP_2', 'BR_LOW_1', 'BR_LOW_2',
          'BR_PK1', 'BR_PK2', 'BR_BREAK_A', 'BR_BREAK_B'}
TI = 'https://www.ti.com/lit/ds/symlink/{}.pdf'
ST = 'https://www.st.com/resource/en/datasheet/{}.pdf'
ADI = 'https://www.analog.com/media/en/technical-documentation/data-sheets/69931234fc.pdf'
C0G = 'https://content.kemet.com/datasheets/KEM_C1003_C0G_SMD.pdf'
X7R = 'https://content.kemet.com/datasheets/KEM_C1002_X7R_SMD.pdf'
KEM = 'https://content.kemet.com/datasheets/KEM_A4121_APL90.pdf'
GYC = 'https://www.nichicon.co.jp/english/series_items/catalog_pdf/e-gyc.pdf'
SMCJ = 'https://www.vishay.com/docs/88394/smcj.pdf'
BSS = 'https://www.diodes.com/assets/Datasheets/BSS138W.pdf'
AGP = 'https://www.coilcraft.com/getmedia/6fe93cdb-fea1-4ec7-9fa6-c6c063686989/agp2923.pdf'
D2TO = 'https://www.vishay.com/docs/51058/d2to35.pdf'
AQY = 'https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqy410ehax'


def path(name):
    return uid('bridge-child-'+name)


class Page(Sheet):
    """Sections carry an explicit placement pitch and board destinations."""
    def __init__(self, name, title, subtitle, ports, paper='A1'):
        assert set(ports) <= PORTS
        super().__init__('SharedStation', name, '/'+ROOT+'/'+path(name),
                         title, 'B1', paper, ports, SHARED)
        self.scope = set(ports)
        self.side = {}
        self.page = paper
        self.position = {}
        self.bands = {}
        self.cols = 8 if paper == 'A1' else 11
        self.dx = 100. if paper == 'A1' else 104.
        self.text(19,19,'S T A T I O N     /     B 1      •      #45    #46    #47    #50',2.1,True,'11 99 104')
        self.text(19,33,title,4.0,True)
        self.text(402,20,subtitle,2.10)
        self.text(402,32,'HOLD     /     Both PCBs require revision     /     Leave JP401 and JP602 open     /     0 J',2.2,True,'153 52 28')

    def section(self, y, caption, spacing=43.):
        self.band(19,y,self.cols*self.dx,caption)
        self.bands[y] = []
        self.base, self.spacing = y, spacing

    def put(self, n, ref, value, mpn, package, role, names, nets, layout='', url='',
            kind='BUY', board='Power', ins=(), outs=(), ids=(), width=12.7, y=0, x=0):
        col, line = n%self.cols, n//self.cols
        a = 19+self.dx*(col+.5)+x
        b = self.base+27+line*self.spacing+y
        assert b < (532 if self.page == 'A1' else 780), (ref,b)
        assert ' ' not in ref and ref not in self.side
        if self.name=='BridgeCore':
            nets = [PICKUPS.get(t,t) for t in (nets.split() if isinstance(nets,str) else nets)]
        o = Item(ref, value, mpn, package, role, pins(names,nets,ins,outs,ids),
                 url, layout=layout, kind=kind)
        self.position[ref] = (a,b)
        self.side[ref] = board
        self.bands[self.base].append(ref)
        self.part(a,b,o,width)

    def r(self, n, key, value, a, b, why='Set operating point', pkg='0603',
          mpn=None, board='Power', url='', **kw):
        ref = 'R'+str(key)
        if mpn is None:
            mpn = 'RC'+pkg+'FR-07'+value.upper()+'L'
        self.put(n,ref,value,mpn,pkg,why,'1 2',[a,b],'R',url,board=board,**kw)

    def c(self, n, key, v, mpn, a, b=G, why='Local bypass', board='Power',
          pkg=None, **kw):
        ref = 'C'+str(key)
        self.put(n,ref,v,mpn,pkg or mpn[1:5],why,'1 2',[a,b],'C',
                 C0G if 'C0G' in v else X7R,board=board,**kw)

    def bypass(self, n, no, net, **kw):
        self.c(n,no,'100n 50V','C0603C104K5RACTU',net,**kw)

    def nfet(self, n, no, gate, drain, source, role, **kw):
        self.put(n,'Q'+str(no),'BSS138W','BSS138W-7-F','SOT-323',role,
                 'G S D',[gate,source,drain],url=BSS,width=8.9,**kw)

    def power(self, n, no, gate, drain, source, role):
        self.put(n,'Q'+str(no),'BSC035N10NS5','BSC035N10NS5ATMA1','TDSON-8',role,
                 'S1 S2 S3 G D',[source,source,source,gate,drain])

    def driver(self,n,no,supply,up,down,veto,request,role):
        self.put(n,'U'+str(no),'UCC27511A','UCC27511ADBVR','DBV-6',role,
                 'VDD OUTH OUTL GND IN- IN+',[supply,up,down,G,veto,request],
                 url=TI.format('ucc27511a'),ins=(5,6),outs=(2,3))

    def alias(self,n,no,value,labels,nets,role,board='Power',**kw):
        self.put(n,'X'+str(no),value,'EXISTING','Interface',role,labels,nets,
                 kind='ALIAS',board=board,**kw)

    def land(self, n, no, name, net, role, force=False, **kw):
        self.put(n,'J'+str(no),name,'COPPER','Force tab' if force else 'Insulated pad',
                 role,'1',[net],kind='PORT',width=5.08,**kw)

    def tail(self, a, b):
        y = 546 if self.page == 'A1' else 790
        self.text(19,y,a,2.2,True)
        self.text(19,y+10,b,2.05,True,'153 52 28')


def guard(side):
    ch = int(side == 'B')
    p = 'OVP5_'+side
    feed = 'F_OVP5_'+side
    fault, go = 'OVP_'+side, 'BR_GO_'+side
    n = 99000+100*ch
    m = 7800+10*ch
    d = 7820+10*ch
    port = 'J'+str(m+1)
    s = Page('BridgeGuard'+side, 'Independent local cutoff and dump   /   '+side,
             f'F{90010+ch} → X{9602+ch} → {port}  •  Separate pickup, source return, launch and one-shot',
             (p,feed,fault,G,'RET10','HV_LOCAL','V3V3','V10_AUX'), 'A0')
    s.section(51,'01    /    Replace X960'+str(2+ch)+' internals at the fused P4 takeoff    •    RTN is private to the eFuse. Bond only pin 17 to the station return.')
    # RHF 24-pin VQFN. Internal negative-voltage protection requires the RTN
    # support components to be isolated from GND, including the exposed pad.
    s.put(0,'U'+str(n),'TPS26601','TPS26601RHFR','RHF-24',
          'X960'+str(2+ch)+' guard. Open MODE for latched electronic breaker',
          'NC NC NC NC NC NC NC IN IN UVLO NC OVP MODE SHDN RTN NC GND IMON ILIM dVdT NC FLT OUT OUT EP',
          ['-']*7+[feed,feed,'UV','-','HIGH','-','-','RTN','-',G,'-','ILIM','RAMP','-','EF_OK',p,p,'RTN'],
          url=TI.format('tps2660'),y=15)
    s.r(1,n,'10k',feed,'UV','High UVLO input. POR applies')
    s.r(2,n+1,'34k8',feed,'HIGH','OV arm',mpn='RT0603BRD0734K8L')
    s.r(3,n+2,'10k','HIGH','RTN','OV arm',mpn='RT0603BRD0710KL')
    s.put(4,'U'+str(n+1),'LM4040-2.5','LM4040A25IDBZR','DBZ-3',
          'Protect OVP input above trip. Float star pin','K A STAR',
          'HIGH RTN -',url=TI.format('lm4040'))
    s.r(5,n+3,'118k','ILIM','RTN','Target 102 mA overload. Qualify tolerance')
    s.c(6,n,'100n 50V','C0603C104K5RACTU','RAMP','RTN','Limit startup slew')
    s.c(7,n+1,'1u 100V','C1206C105K1RACTU',feed,G,'Fused input')
    s.c(8,n+2,'1u 100V','C1206C105K1RACTU',p,G,'Output bypass before reverse block')
    s.r(9,n+4,'47k','VKEEP','EF_OK','Retained pullup, open-drain eFuse flag')
    s.r(10,n+5,'100k',p,G,'Bleed only this feed')

    s.section(140,'02    /    Passive hold only     •     Power at existing '+port+' / J7821     •     Limit turn-on charge and prove retention before every arm')
    for i,(net,dest) in enumerate(((p,'VKEEP'),('RET10','VDR'))):
        suffix = str(i+1)
        c = i*5
        s.put(c,'D'+str(n+i),'DFLS1100Q','DFLS1100Q-7','PowerDI-123',
              'Block return to a dead feeder','K A',['BLOCK'+suffix,net],'D')
        s.r(c+1,n+6+i*3,'120R','BLOCK'+suffix,'IMID'+suffix,'Limit high fault','1206')
        s.r(c+2,n+7+i*3,'120R','IMID'+suffix,dest,'Limit high fault','1206')
        s.c(c+3,n+3+i,'10u 25V','C1206C106K3RACTU',dest)
        s.r(c+4,n+8+i*3,'100k',dest,G,'Passive drain after loss')
    s.c(10,n+5,'10u 25V','C1206C106K3RACTU','VKEEP')
    s.section(190,'03    /    Independent 3.000 V comparison at HV_LOCAL     •     Calibrate the assembled rising crossing and the compensated divider')
    s.r(0,m+1,'178k','HV_LOCAL','MID','First input arm',mpn='RT0603BRD07178KL')
    s.r(1,m+2,'137k','MID','TAP','Second input arm',mpn='RT0603BRD07137KL')
    s.r(2,m+3,'20k','TAP',G,'1:16.75 nominal',mpn='RT0603BRD0720KL')
    s.c(3,m+1,'100p C0G','C0603C101J1GACTU','HV_LOCAL','TAP','Across both input arms')
    s.c(4,m+2,'1n5 C0G','C0603C152J5GACTU','TAP')
    s.c(5,n+6,'68p C0G','C0603C680J5GACTU','TAP',G,'Trim to 1575 pF installed')
    s.put(6,'U'+str(m+2),'REF35300','REF35300QDBVR','DBV-6','Independent datum',
          'GND GND EN VIN NR OUT',[G,G,'VKEEP','VKEEP','-','REF'],url=TI.format('ref35'),outs=(6,))
    s.c(7,m+4,'4u7 25V','C0805C475K3RACTU','VKEEP')
    s.c(8,m+5,'1u 100V','C1206C105K1RACTU','REF')
    s.put(9,'U'+str(m+1),'TLV3201A','TLV3201AIDBVR','DBV-5','Set rising edge on local OV',
          'OUT GND IN+ IN- VCC',['FAST',G,'TAP','REF','VKEEP'],url=TI.format('tlv3201'),ins=(3,4),outs=(1,))
    s.bypass(10,m+3,'VKEEP')

    s.section(240,'04    /    Fast feeder windows. Compare both upstream supplies before stored hold-up. Keep the independent X9617 monitor.')
    s.r(0,n+12,'133k','REF','LO_REF',mpn='RT0603BRD07133KL')
    s.r(1,n+13,'10k','LO_REF',G,mpn='RT0603BRD0710KL')
    s.r(2,n+14,'97k6','REF','HI_REF',mpn='RT0603BRD0797K6L')
    s.r(3,n+15,'10k','HI_REF',G,mpn='RT0603BRD0710KL')
    for i,(net,val,q) in enumerate(((p,'200k','LOG'),('RET10','470k','DRV'))):
        j = 4+3*i
        s.r(j,n+16+2*i,val,net,q,mpn='RT0603BRD07'+val.upper()+'L')
        s.r(j+1,n+17+2*i,'10k',q,G,mpn='RT0603BRD0710KL')
        s.put(j+2,'U'+str(n+2+i),'TLV3202A','TLV3202AIDGKR','VSSOP-8','In-window only if both high',
              '1Y 1- 1+ GND 2+ 2- 2Y VCC',[q+'_UP','LO_REF',q,G,'HI_REF',q,q+'_DN','VKEEP'],
              url=TI.format('tlv3202'),ins=(2,3,5,6),outs=(1,7))
        s.bypass(j+2,n+7+i,'VKEEP',y=21)
    s.put(10,'U'+str(n+4),'TPS3840DL35','TPS3840DL35DBVR','DBV-5','Startup hold and local bias veto',
          'RESET VDD GND MR CT',['SELF_OK','VKEEP',G,'VKEEP','QUAL'],url=TI.format('tps3840'),outs=(1,))
    s.bypass(10,n+9,'VKEEP',y=21)

    s.section(312,'05    /    Positive edge for arm. Both flip-flops clear on loss of local bias. Firing stays latched to power cycle. No remote live clear.')
    s.r(0,n+20,'47k','VKEEP','SELF_OK','Local supervisor open drain')
    s.c(1,n+10,'100n 50V','C0603C104K5RACTU','QUAL',G,'Startup dwell')
    s.put(2,'U'+str(m+3),'SN74HCS21','SN74HCS21PWR','TSSOP-14','Independent supply checks and asynchronous disable',
          '1A 1B NC 1C 1D 1Y GND 2Y 2A 2B NC 2C 2D VCC',
          ['LOG_UP','LOG_DN','-','DRV_UP','DRV_DN','BOTH',G,'SAFE','BOTH','GOOD','-','PRESENT','FRESH','VKEEP'],
          url=TI.format('sn74hcs21'),ins=(1,2,4,5,9,10,12,13),outs=(6,8),y=3)
    s.bypass(2,m+6,'VKEEP',y=35)
    s.put(3,'U'+str(n+5),'SN74HCS21','SN74HCS21PWR','TSSOP-14','Held bias, electronic breaker and local VCC',
          '1A 1B NC 1C 1D 1Y GND 2Y 2A 2B NC 2C 2D VCC',
          ['EF_OK','SELF_OK','-','AUX_UP','AUX_DN','GOOD',G,'PRESENT','PK_OK','BOTH','-','WITNESS','FRESH','VKEEP'],
          url=TI.format('sn74hcs21'),ins=(1,2,4,5,9,10,12,13),outs=(6,8),y=3)
    s.bypass(3,n+11,'VKEEP',y=35)
    s.put(4,'U'+str(m+4),'SN74HCS74','SN74HCS74PWR','TSSOP-14','First arm then independent OV memory',
          '1CLR 1D 1CLK 1PRE 1Q 1nQ GND 2nQ 2Q 2PRE 2CLK 2D 2CLR VCC',
          ['SAFE','VKEEP','EDGE','VKEEP',go,'-',G,'-','FIRED','VKEEP','FAST','VKEEP','SELF_OK','VKEEP'],
          url=TI.format('sn74hcs74'),ins=(1,2,3,4,10,11,12,13),outs=(5,6,8,9),y=3)
    s.bypass(4,m+7,'VKEEP',y=35)
    s.alias(5,n,'ARM '+side,'EDGE OK TEST READY VDD COM',['EDGE','WITNESS','FIRED','SAFE','VKEEP',G],
            '#44 physical release edge, hard health and independent test readback')
    s.r(6,n+21,'10k','EDGE',G,'Edge default low')
    s.r(7,n+22,'10k','WITNESS',G,'Health absent inhibits')
    s.r(8,n+23,'47k',go,G,'Local enable default low')
    s.nfet(9,n,go,fault,G,'Pull down only after arm. Retire three legacy pullups')
    s.r(10,n+24,'10k','V3V3',fault,'Positive trip at X9620, biased on receiver side')

    s.section(393,f'06    /    One 12.08 µs pulse on a first hard overvoltage. R{d+1} 2R2 turn-on, R{d+2} 24R9 turn-off. Require measured 50–200 ns fall at the isolated launch.')
    s.put(0,'U'+str(n+6),'LTC6993-1','LTC6993HS6-1#TRPBF','TSOT-23-6',
          'Non-retriggerable positive pulse. DIV code zero',
          'TRIG GND SET DIV V+ OUT',['FIRED',G,'SET',G,'VKEEP','PULSE'],url=ADI,ins=(1,),outs=(6,))
    s.bypass(0,n+12,'VKEEP',y=22)
    s.r(1,n+25,'604k','SET',G,'12.08 us nominal. Test actual interval')
    s.r(2,d+4,'10k','PULSE',G,'No trigger on floating input')
    s.driver(3,d+1,'VDR','G_H','G_L',G,'PULSE','Single timed dump')
    s.bypass(3,d+1,'VDR',y=22)
    s.c(4,d+2,'4u7 25V','C0805C475K3RACTU','VDR')
    s.r(5,d+1,'2R2','G_H','GATE','Pulse turn-on','0805')
    s.r(6,d+2,'24R9','G_L','GATE','Turn-off 50–200 ns. Require ±1% installed','0805',
        mpn='CRCW080524R9FKEA',url='https://www.vishay.com/doc?20035')
    s.r(7,d+3,'10k','GATE',G,'Passive gate off')
    s.power(8,7801+ch,'GATE','DUMP_D_'+side,G,'Independent dump pass device')
    s.put(9,'D'+str(n+2),'STPS5H100B','STPS5H100B-TR','DPAK',
          'Return dump loop energy on opening. Cathode tab at launch',
          'NC K A',['-','HV_LOCAL','DUMP_D_'+side],url=ST.format('stps5h100'))
    s.put(10,'RD'+str(7801+ch),'3R3 35W','D2TO035C3R300JTE3','TO-263',
          'Single pulse only. Isolate from sink',
          '1 2',['HV_LOCAL','DUMP_D_'+side],'R',D2TO,board='Tee')
    s.section(465,'07    /    Direct physical interfaces   •   Keep three terminal systems separate, including pulse current and Kelvin paths')
    s.land(0,m+1,p,p,'Fused logic pickup')
    s.land(1,m+2,'COM',G,'Independent logic return')
    s.land(2,m+3,fault,fault,'Trip at receiving bias')
    s.land(3,m+4,'EDGE '+side,'EDGE','Replace old negative clear with an independent positive edge')
    s.land(4,d+3,'HOT '+side,'HV_LOCAL','Dedicated launch for the dump resistor',True)
    s.land(5,d+4,'SW '+side,'DUMP_D_'+side,'Dedicated return to this one MOSFET',True)
    if not ch:
        s.land(6,7821,'RET10','RET10','Feed two separate local hold branches')
        s.land(7,7822,'COM',G,'Driver supply return')
    else:
        s.alias(6,n+4,'J7821/2','RET GND',['RET10',G],'Separate branch from the J7821/2 terminals')
    s.alias(8,n+5,'VERIFY '+side,'SELF REF HV SENSE',
            ['SELF_OK','REF','HV_LOCAL','TAP'],'Guarded measurement planes. No live probe header')
    s.text(973,486,'Never share a dump launch or toe.',2.2,True)
    s.text(973,499,'A fired side requires removal of power.',2.00)
    s.text(973,512,'Prove both terminals before any reset.',2.00)
    s.section(532,'08    /    Interlock even if FAST is already high on startup. Check the actual V10_AUX drive rail as well as the independent shot and logic feeds.')
    s.put(0,'U'+str(n+7),'SN74LVC1G02','SN74LVC1G02DCKR','SC70-5','Instant inhibit and retained OV memory',
          'A B GND Y VCC',['FAST','FIRED',G,'FRESH','VKEEP'],url=TI.format('sn74lvc1g02'),ins=(1,2),outs=(4,))
    s.bypass(1,n+13,'VKEEP')
    s.r(2,n+26,'412k','V10_AUX','AUX',mpn='RT0603BRD07412KL')
    s.r(3,n+27,'10k','AUX',G,mpn='RT0603BRD0710KL')
    s.put(4,'U'+str(n+8),'TLV3202A','TLV3202AIDGKR','VSSOP-8','Compare V10_AUX at U501.19',
          '1Y 1- 1+ GND 2+ 2- 2Y VCC',['AUX_UP','LO_REF','AUX',G,'HI_REF','AUX','AUX_DN','VKEEP'],
          url=TI.format('tlv3202'),ins=(2,3,5,6),outs=(1,7))
    s.bypass(5,n+14,'VKEEP')
    stop = 'BR_BREAK_'+side
    s.put(6,'U'+str(n+9),'SN74LVC2G00','SN74LVC2G00DCUR','VSSOP-8',
          'Either fast permit low directly trips both IN- inputs. Inverted result also cancels stored arm.',
          '1A 1B 2Y GND 2A 2B 1Y VCC',['BR_PK1','BR_PK2','PK_OK',G,stop,stop,stop,'VKEEP'],
          url=TI.format('sn74lvc2g00'),ins=(1,2,5,6),outs=(3,7))
    s.bypass(7,n+15,'VKEEP')
    s.text(869,554,'The two contacts at X'+str(n)+' use only their own VKEEP supply.',2.30,True)
    s.text(869,570,'The positive edge samples permission only after READY. Never connect an external voltage.',2.10)
    s.text(19,604,'Service and fault boundary',3.3,True,'11 99 104')
    s.text(19,626,'01    Asserted OVP_'+side+' at X9620 is a veto. Loss of SYS3V3 cannot evidence its state. Hardware also drops '+go+' at both low-side drivers.',2.65)
    s.text(19,646,'02    Keep the #44 EDGE and WITNESS contacts unpopulated and open. Reset demands a proved low command, both trips and a new cold session.',2.65)
    s.text(19,666,'03    Validate at temperature. Test high, open and shorted branches, independent arm failure, stuck clocks and a second event during pulse or retention.',2.65)
    s.text(19,686,'04    X960'+str(2+ch)+' and X961'+str(2+ch)+' on the overview are functional boundaries of this page. They are not additional hardware.',2.65)
    s.text(19,706,'05    Read the component, price and timing records before considering fault exposure. Resolve interrupted-current and stuck-dump containment first.',2.65)
    s.tail('Positive logic until actual loss. The held comparator, shot and driver stay on separate local capacitors after their source is removed.',
           'The RC charge limit, semiconductor ratings and source cutoff need measured proof. No rearm, startup, passive-feed or thermal clearance.')
    return s


def core():
    s = Page('BridgeCore','Two-phase boost   /   active path and compensation',
             'Both U501 phases and Kelvin planes     •     Includes X9632     •     Original enable and programming interlocks remain',
             (G,'L_IN','LEG_H','HV_LOCAL','V10_AUX'), 'A0')
    s.section(51,'01    /    U501 pin-for-pin     •     AGND via R529 only     •     Keep the original bootstrap, sense clamps and input protections')
    chip = ('CSA2 CSB2 NC VINX NC HV NC RAMP2 OVPA UVLO COMP2 SS SW2 HB2 HO2 NC LO2 PGND VCC LO1 '
            'NC HO1 HB1 SW1 OVPB COMP1 nFAULT RAMP1 OPT IPK VCCA NC BRKS BRKG CSB1 CSA1 '
            'IOUT1 IOUT2 EN1 SYNCIN SYNCOUT ISETD EN2 DIR ISETA AGND OSC DT EP')
    nets = (f'CSA2_PROT CSB2_PROT - VINX - HV_LOCAL - RAMP2 OVPA UVLO_D BR_COMP2 BR_SS SW2 HB2 HO2 - LO2 {G} '
            f'V10_AUX LO1 - HO1 HB1 SW1 OVPB BR_COMP1 NFAULT_D RAMP1 VCCA_D IPK VCCA_D - BRKS BRKG '
            'CSB_PROT CSA_PROT IOUT1 IOUT2 BR_EN SYNCIN SYNCOUT BR_AGND BR_EN BR_AGND BR_ISETA BR_AGND OSC_D DT_D '+G)
    s.put(0,'U501','LM5170-Q1','LM5170QPHPRQ1','PHP-48 + EP','Original two-phase controller',
          chip,nets,url=TI.format('lm5170-q1'),y=60,width=16.)
    s.alias(2,99200,'Power • unchanged','VINX RAMP1 RAMP2 OVPA OVPB UVLO nFAULT IPK OSC DT',
            'VINX RAMP1 RAMP2 OVPA OVPB UVLO_D NFAULT_D IPK OSC_D DT_D',
            'U501 original ramp pickup and hardware protections',y=9)
    s.alias(3,99201,'Power • drives','HB1 HB2 VCCA BRKS BRKG IN OUT A B',
            'HB1 HB2 VCCA_D BRKS BRKG SYNCIN SYNCOUT IOUT1 IOUT2',
            'Preserve bootstrap, decoupling and telemetry. One clock only',y=9)
    s.alias(4,99202,'Open JP602','PWM EN SS ISETA','PWM_DRV BR_EN BR_SS BR_ISETA',
            'Enable, soft-start and analog command interfaces. No jumper fitted',y=9)
    s.alias(5,99203,'Control • U617','PWM CMD SENSE','PWM_DRV CMD_CHOP CMD_F',
            'Keep U8221 selector and U618 amplifier. CMD_F to U618 input',board='Control',y=9)
    s.r(6,8221,'3k92','CMD_CHOP','CMD_F','Retain on Control',mpn='RT0603BRD073K92L',board='Control')
    s.c(7,8223,'100n 50V','C0603C104K5RACTU','CMD_F','BR_AGND','Replace 470n. Require effective ±20%',board='Control')
    s.r(8,529,'0R','BR_AGND',G,'Original single analog star',mpn='RC0603JR-070RL')
    s.c(9,514,'22n 50V','C0603C223K5RACTU','BR_SS','BR_AGND','Fresh-low soft start')
    s.c(10,601,'220p C0G','C0603C221J5GACTU','BR_ISETA','BR_AGND','Keep command bypass')
    s.put(2,'D507','STTH8R04G','STTH8R04G-TR','D2PAK','Emergency rectification at independent Q503/Q603 tap',
          'NC K A',['-','HV_LOCAL','LEG_H'],url=ST.format('stth8r04'),y=70)
    s.alias(3,99204,'D503 • existing','A K A','LEG_H HV_LOCAL LEG_H',
            'U501 high leg goes through D503 which stays on the root. A physical open needs its own test',y=70)
    s.text(495,126,'D507 must have independent copper to the high-side drains and the capacitor bank.',2.3,True)
    s.text(495,139,'Qualify current sharing, reverse recovery and the thermal response. Do not infer continued operation on the backup diode.',2.1)
    s.text(495,152,'The driver veto acts at IN−. A disabled IC or an inactive SYNCOUT cannot evidence the actual gates.',2.1)
    s.text(495,165,'JP602 remains open between PWM_DRV and EN_PWM. X symbols cross-reference pins and make no internal connections.',2.1)
    for j in (0,1):
        c, a, h = 500+100*j, 99210+10*j, str(j+1)
        suff = '2' if j else ''
        q, r = 'CSA'+suff+'_PROT','CSB'+suff+'_PROT'
        ka, kb, inp = 'A'+h+'_K', 'B'+h+'_K', 'L'+h+'_IN'
        sw, gate, hi = 'SW'+h,'GL'+suff,'GH'+suff
        comp, cx = 'BR_COMP'+h, 'COMP_X'+suff
        s.section(216+j*224,'0'+str(2+j)+'    /    Phase '+h+
                  '     •     Four-terminal current sense     •     One directly soldered winding     •     Independent physical arrest of low-side conduction')
        s.put(0,'R'+str(591+j),'5m • 4T','CSS4J-4026K-5L00F','4026 Kelvin',
              'Separate high-current lands from the current sense exits',
              'I1 E2 E1 I2',['L_IN',kb,ka,inp])
        for ix,x,y in ((71,ka,q),(72,kb,r)):
            s.r(ix-70,c+ix,'1R',x,y,'Retain Kelvin pair',mpn='RT0603BRD071RL')
        s.c(3,c+21,'100n 50V','C0603C104K5RACTU',q,r,'Retain differential filter. Measure shunt ESL')
        s.put(4,'L'+str(501+j),'10uH direct','AGP2923-103KL','AGP2923',
              'Blades solder to slots, four mechanical pins insulated','1 2',[inp,sw],url=AGP)
        s.power(5,c+2,gate,sw,G,'Low side')
        s.power(6,c+3,hi,'LEG_H',sw,'Synchronous rectifier and freewheel')
        s.put(7,'D'+str(c+2),'SMCJ54A','SMCJ54A-E3/57T','SMC','Replace SMB placeholder. Off-state clamp',
              'K A',[sw,G],'D',SMCJ)
        s.r(8,c+28,'196R',comp,cx,'Loop retune')
        s.c(9,c+16,'330n 50V','C1206C334K5RACTU',cx,'BR_AGND','Loop retune. Screen actual biased capacitance')
        s.c(10,520 if j else 517,'1n C0G','C0603C102J5GACTU',comp,'BR_AGND','Loop HF pole')
        u,v,b='RISE'+h,'FALL'+h,'BR_LOW_'+h
        s.driver(11,a,b,u,v,'BR_STOP_'+h,'LO'+h,'Active veto downstream of LO'+h)
        s.r(12,a,'2R2','V10_AUX',b,'Local bias isolation','0805')
        s.c(13,a,'4u7 25V','C0805C475K3RACTU',b)
        s.bypass(14,a+1,b)
        s.r(15,c+12,'2R2',u,gate,'Move from direct U501 LO to UCC rise','0805')
        s.r(16,a+1,'0R',v,gate,'Fast sink. Prove ringing and overshoot','0805',mpn='RC0805JR-070RL')
        s.r(17,c+14,'10k',gate,G,'Retain low gate default','0805')
        s.r(18,c+13,'2R2','HO'+h,hi,'Keep direct high gate path','0805')
        s.r(19,c+15,'10k',hi,sw,'Keep high gate default','0805')
        s.alias(20,a,'HARD LIMIT '+h,'E1 E2 S G',[ka,kb,G,gate],'#44 own Kelvin path and direct-edge witness')
        s.r(21,a+2,'10k','LO'+h,G,'Hold driver input low on loss of U501')
        s.text(20,345+j*224,'Sense   /   E1 and E2 need independent taps ahead of the 1 Ω filter arms for the fast current pickup. Verify the actual 200 ns cancellation.',2.35)
        s.text(20,360+j*224,'Drivers   /   Preserve the diode emulation setting. Verify both commutations, minimum non-overlap and high-side gate loss with the extra low-side delay.',2.35)
        s.text(20,375+j*224,'Assembly   /   L'+str(501+j)+' uses the original blade positions. No thermal, footprint, clamp or service clearance follows from this schematic.',2.35)
    s.band(19,665,1144,'04    /    Existing interfaces retained under assembly control')
    s.text(20,688,'R518 stays 76.8 kΩ. R516 and R517 retain 40.2 and 39.2 kΩ. U501.42, .44 and .46 share AGND. U501.29 connects only to VCCA_D.',2.4)
    s.text(20,706,'R529 remains the single star. Map BR_AGND to AGND separately on the original Control and Power copper. Keep the original analog handoff.',2.4)
    s.text(20,724,'The high-current return is common through W9601 only. Do not install K90011 or use a switch node as a return.',2.4)
    s.tail('Physical inhibition   /   Keep the no-fit state of all pre-existing enable links. Permit inputs on BridgeHalt must fail low independently.',
           'Verify D507, both TVS sites, driver bias and heat before any gate exposure. The three X9632 power paths remain on the same two station PCBs.')
    return s


def halt():
    s = Page('BridgeHalt','Independent low-side veto and control reset',
             'Active enable requires both guard channels and live fast-current evidence   •   No software override', (G,'V10_AUX'))
    s.section(49,'01    /    Hard peak interlock   •   Unpopulated boundary with a positive, separately supervised permit per phase')
    s.alias(0,99300,'#44 CURRENT','OK1 OK2 COM','BR_PK1 BR_PK2 '+G,
            'Fast default-low permits. Each depends on both phases and signed aggregate. No strap')
    for j in (1,2):
        s.r(j,99300+j,'10k','BR_PK'+str(j),G,'Missing source inhibits')
    s.r(3,99303,'47k','BR_GO_A',G,'Local open defaults low')
    s.r(4,99304,'47k','BR_GO_B',G,'Local open defaults low')
    s.text(552,72,'Both permission paths must drop asynchronously.',2.20,True)
    s.text(552,83,'Hold all isolation and precharge links open.',2.05)
    for j,name in enumerate(('BR_STOP_1','BR_STOP_2','BLOCK')):
        base = 99310+j*10
        label = ('Phase 1 driver IN−', 'Phase 2 driver IN−','Controller shutdown • independent of either IN−') [j]
        s.section(115+70*j,'0'+str(2+j)+'    /    '+label+
                  '    •    Pull high to inhibit. Both independent arm permissions are required to pull down.')
        s.r(0,base,'18k' if j<2 else '4k7',('BR_LOW_'+str(j+1) if j<2 else 'V10_AUX'),name,'Passive inhibit')
        if j < 2:
            s.put(1,'D'+str(base),'BAT54C','BAT54C-7-F','SOT-23','Direct fast veto at receiver, common cathode',
                  'A1 A2 K',['BR_BREAK_A','BR_BREAK_B',name],
                  url='https://www.diodes.com/assets/Datasheets/BAT54_A_C_S.pdf')
            s.r(2,base+1,'680R',name,'RUN_'+str(j),'Diodes override the slow low-state path')
            top = 'RUN_'+str(j)
        else:
            top = name
        s.nfet(3,base,'BR_GO_A',top,'CHAIN_'+str(j),'Require permission A')
        s.nfet(4,base+1,'BR_GO_B','CHAIN_'+str(j),G,'Require permission B')
        if j<2:
            s.text(550,138+70*j,'Both vetoes drive this receiver directly.',2.10)
            s.text(550,148+70*j,'Their independent copies also reset the arm latches.',2.10)
        else:
            s.text(550,138+70*j,'Measure physical reset before any new arm.',2.10)
            s.text(550,148+70*j,'The slow clamps do not set the peak-current delay.',2.10)
    s.section(328,'05    /    Inhibit EN and discharge both analog commands. Separate the heavy clamp gates from the two fast nets.')
    for j,key in enumerate(('BR_EN','BR_ISETA','BR_SS','BR_COMP1','BR_COMP2')):
        s.nfet(j,99340+j,'BLOCK',key,'BR_AGND','Remove drive and suppress stale analog state')
    s.alias(5,99305,'MONITOR','EN ZERO SS','BR_EN BR_ISETA BR_SS','Independent actual-off evidence')
    s.alias(6,99306,'MEMORY','COMP1 COMP2','BR_COMP1 BR_COMP2','Require both storage nodes discharged')
    s.alias(7,99307,'VETO','A B AGND',['BR_STOP_1','BR_STOP_2','BR_AGND'],'Actual IN− checks and reference')
    s.band(19,402,800,'06    /    Failure response')
    s.text(20,426,'Hold PK1 and PK2 low until independent current arrest, both gate polarities and the complete source disconnect are proven.',2.20)
    s.text(20,444,'An open wire or welded low switch invalidates timing. Isolate the input through the separate hard cutoff. Never continue with one gate pair.',2.20)
    s.text(20,462,'Require a fresh release with a low command and low COMP storage. Any fault removes both phases and all contact permissions.',2.20)
    s.text(20,480,'BR_EN is EN_PWM on both U501 inputs. BR_ISETA and BR_SS intercept the real receiver pins. The inactive state of JP602 remains mandatory.',2.20)
    s.tail('Current interlock   /   Demonstrate the entire delay from actual pickup to falling winding current. A good clock cannot prove commutation.',
           'External current protection is unresolved. Stage unavailable, zero admitted commands.')
    return s


def stores():
    s = Page('BridgeStores','Stored energy   /   direct paths and independent drains',
             'One normally closed drain and isolated evidence per group   •   Witness each physical terminal before release',
             (G,'V5','BOOST_IN','HV_LOCAL'), 'A0')
    s.section(51,'01    /    Two independent damping branches. Reach C502 before either post can open. Keep the high-frequency bank directly at HV_LOCAL.')
    for j in range(2):
        s.r(j,580+j,'10m 3W','HV_LOCAL','CAP_P','Separate positive and return launches to APL90 posts',
            '2512',mpn='WSLP2512R0100FEA')
    for j in range(5):
        s.c(j+2,505+j,'2u2 100V','C1210C225K1RACTU','HV_LOCAL',G,'Power ceramic bank')
    s.c(7,524,'10n 100V','C0603C103K1RACTU','HV_LOCAL',G,'Local ceramic')
    for j, (suffix, resistor) in enumerate((('A', 'R90278'), ('B', 'R90297'))):
        s.land(8+j,7825+2*j,'P'+suffix,'CAP_P','Direct post sensing via '+resistor+' in SourceZero',y=-10)
        s.land(8+j,7826+2*j,'N'+suffix,G,'Direct post sensing return '+suffix,y=12)
    s.alias(10,99402,'U90142 • 13','OPEN RTN',['DISCHG_CTRL',G],'Independent precharge release command. No external high until proof')

    # Each group retains its own return landing at the physical terminals.
    # The common ideal node never substitutes for checking a detached pair.
    for j,(cap,k,board,kind,node,label) in enumerate((
        (502,90007,'Power','Tee','CAP_P','Direct to the two APL90 post eyes, independent of R580, R581 and either foil link'),
        (504,90012,'Power','Disconnect','HV_LOCAL','Power ceramic bank on the HV_LOCAL side of R580 and R581'),
        (551,99420,'Control','Control','BOOST_IN','Control ceramic at J560. Ahead of Q561 and Q562'),
        (552,99430,'Control','Control','BOOST_IN','First hybrid at J560. Dedicated probe departures at the tabs'),
        (553,99440,'Control','Control','BOOST_IN','Second hybrid at J560. Verify both terminals even after detachment'),
        (554,99450,'Power','Power','HV_LOCAL','First hybrid at D504.1, before R580 and R581'),
        (555,99460,'Power','Power','HV_LOCAL','Second hybrid at D504.1. Preserve the separate terminal checks'))):
        n = 99400+j*10
        title = f'0{j+2}    /    C{cap}    •    '+label
        s.section(117+68*j,title)
        code = str(cap)
        mid = ('CAN_BLEED','LOCAL_BLEED')[j] if j < 2 else 'MID'+code
        plus,minus = 'AN'+code,'KA'+code
        if cap == 502:
            s.put(0,'C502','820u 80V','APL90A821LH080','LH straight','Upright with rear vent',
                  '+ -',[node,G],url=KEM,board=board)
        elif cap in (504,551):
            s.c(0,cap,'2u2 100V','C1210C225K1RACTU',node,G,'Direct ceramic',board)
        else:
            s.put(0,'C'+code,'56u 80V','GYC1K560MCW1GS','Vibration','One of two direct hybrids',
                  '+ -',[node,G],url=GYC,board=board)
        s.put(1,'K'+str(k),'AQY410EHAX','AQY410EHAX','DIP4 SMD Form B','LED off commands discharge',
              'A K LOAD LOAD',[plus,minus,node,mid],'ISO',AQY,board=kind)
        if node == 'BOOST_IN':
            s.r(2,n,'3k3',mid,'LOW'+code,'Discharge at the terminals','1206',board=kind)
            s.r(3,n+1,'3k3','LOW'+code,G,'Terminal return','1206',board=kind)
        else:
            r = (90169,90203)[j] if j<2 else n
            s.r(2,r,'8k2 1W',mid,G,'Direct at the terminals','2512',mpn='CRCW25128K20FKEG',board=kind)
        s.r(4,n+2,'560R','V5',plus,'Isolated LED feed with current limit at departure',board=board)
        s.nfet(5,n,'DISCHG_CTRL',minus,G,'Open only on a proved external permit',board=board)
        s.r(6,n+3,'100k','DISCHG_CTRL',G,'Open control line restores the drain',board=board)
        for i,(wire,suffix) in enumerate(((node,'P'),(G,'N'),(mid,'M'))):
            s.r(7+i,n+4+i,'47k',wire,suffix+code,'Guarded'+(' midpoint' if i==2 else ' terminal')+
                ' exit. Fit before any service lead','1206',board=board)
        s.alias(10,n+3,'TEST '+code,'POS NEG MID',['P'+code,'N'+code,'M'+code],
                'Sealed guarded departures. No tie to logic or another test port',board=board)
    s.band(19,610,1144,'09    /    Inspect both endpoints. If the network is interrupted, prove every resulting island separately.')
    s.text(19,634,'K90007 and R90169 mount at the molded terminal eyes on the can side. Keep the PA, NA, PB and NB exits insulated all the way to the two independent instruments.',2.4)
    s.text(19,652,'M502 and M504 are analog midpoint observations. Condition and challenge these independently before CAN_BLEED_FB and DISCHG_FB. Neither is a logic signal.',2.4)
    s.text(19,670,'Measure the true post voltage as well as continuity. Prove the LED path and each open and closed contact over temperature, with loss of V5, and with any one detached tab.',2.4)
    s.text(19,688,'An unpowered or open instrument proves nothing. Reject a failed differential lead, hidden return, saturation, a welded contact or any interrupted decay. Never depend on a service probe to drain.',2.4)
    s.text(19,706,'The two small wires from K90007 terminate on Power. The 47 kΩ guard requires a plated takeoff and insulation at the post. The unresolved onward paths are part of the assembly hold.',2.4)
    s.tail('Precharge   /   Release the NC contacts only for a secured session after independent drain proof. A verified cold state must precede any new arm.',
           'The test ports have no exposed copper. Direct proof, independent conditioning, wiring and fault containment remain open. No service clearance.')
    return s


def pages():
    return [core(), halt(), guard('A'), guard('B'), stores()]
