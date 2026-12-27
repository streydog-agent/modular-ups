"""OV1 dual independent voltage vetoes, DC pickup interlocks and Kelvin protection.

Suffixes 00–49 and 50–99 form distinct channels. X symbols name
existing off-sheet pins in other projects. See Assembly/Handoff.csv for ECOs.
"""
import argparse
from capture import Item, Sheet, pins, uid, sync, read, rows
from head import P, HEAD, G, V, TI

PID = uid('head-ov-child')
PORTS = (V, G, 'RESET_EDGE', 'CUT5_A', 'CUT12_A', 'CUT_A_OK', 'CUT5_B',
         'CUT12_B', 'CUT_B_OK', 'ARM_A', 'ARM_B', 'SAFE_ARM_A', 'SAFE_ARM_B', 'SYS12')
GLOBAL = ('LOAD_KP','LOAD_KN')
ADI = 'https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6993.pdf'


def create():
    s = Sheet('SharedHead','HeadOV','/'+HEAD+'/'+PID,
              'Independent bus ceiling and timed inverter pickup', 'OV1',
              paper='A0',ports=PORTS,globals_=GLOBAL)
    s.text(19,20,'H E A D     /     #59    +    #13    +    #51',2.2,True,'11 99 104')
    s.text(19,33,'Two-channel hardware veto and load connection',4.0,True)
    s.text(645,21,'Parallel vetoes • 3.3 V state • independent protected CUT5 / CUT12 • common P2 only at head star',2.35)
    s.text(645,33,'HOLD     /     Controller and actuator RFQs remain     /     0 J     /     Do not fit R90001 or R90006',2.5,True,'163 58 32')
    for ch,side in enumerate('AB'):
        start=50+ch*363
        def name(n):
            return n if n in (*PORTS,*GLOBAL,'-','INV_PRE','INV_MAIN','INV_PRE_FB','INV_MAIN_FB',
                               'PRE_TO_H','MAIN_TO_H','PRE_A','PRE_B','MAIN_A','MAIN_B') else n+'_'+side
        def ref(k,i):
            return k+str(98800+ch*50+i if i<50 else 98900+ch*50+i-50)
        def pos(cell,offset=0):
            # 12-column slots at 96 mm. Each IC has a local capacitor below.
            tier=cell//12
            bias=(21.5,71.5,121.5,171.5,229.5,297.5)[tier]
            return 66+96*(cell%12),start+bias+offset
        def item(cell,k,i,v,mpn,pkg,fn,labels,nets,src='',style='',io=((),()),y=0,kind='BUY'):
            wires=[name(n) for n in nets.split()]
            obj=Item(ref(k,i),v,mpn,pkg,fn,pins(labels,wires,*io),src,kind=kind,layout=style)
            s.part(*pos(cell,y),obj,width=12.7)
        def r(cell,i,v,mpn,a,b,fn='Bias or default',pkg='0603',y=0):
            item(cell,'R',i,v,mpn,pkg,fn,'1 2',a+' '+b,style='R',y=y)
        def pull(cell,i,w,y=17,ohm='47k'):
            r(cell,i,ohm,{'47k':'CRCW060347K0FKEA','10k':'CRCW060310K0FKEA'}[ohm],w,G,
              'Fail low at input or driver','0603',y)
        def cap(cell,i,w,v='100n',mpn='C0603C104K5RACTU',pkg='0603',y=22):
            item(cell,'C',i,v,mpn,pkg,'Local bypass or reference stability','1 2',w+' '+G,style='C',y=y)
        def ic(cell,i,v,pkg,fn,labels,nets,src,rail=V,ins=(),outs=()):
            item(cell,'U',i,v,v,pkg,fn,labels,nets,
                 TI.format(src) if '/' not in src else src,io=(ins,outs))
            cap(cell,i,rail,y=31 if pkg=='BQA-14' else 19)
        def amp(cell,i,fn,o,a,b,v='OPA388IDBVR',rail='CUT5'):
            ic(cell,i,v,'SOT23-5',fn,'OUT GND IN+ IN- V+',
               ' '.join([o,G,a,b,rail]),v.split('IDB')[0].lower().replace('3201a','3201'),
               rail,(3,4),(1,))
        def gate(cell,i,q,a,b,c=V):
            ic(cell,i,'SN74LVC1G11DCKR','SC70-6','All three inputs required','A GND B Y VCC C',
               ' '.join([a,G,b,q,V,c]),'sn74lvc1g11',V,(1,3,6),(4,))
        def triple(cell,i,group):
            (q,a,b,c),(r,d,e,f),(t,g,h,j)=group
            ic(cell,i,'SN74LVC11ABQAR','BQA-14','Three independent AND functions on one die',
               '1A 1B 2A 2B 2C 2Y GND 3Y 3A 3B 3C 1Y 1C VCC EP',
               ' '.join([a,b,d,e,f,r,G,t,g,h,j,q,c,V,'-']),
               'sn74lvc11a',V,(1,2,3,4,5,9,10,11,13),(6,8,12))
        def quad(cell,i,group):
            (q,a,b),(r,c,d),(t,e,f),(w,g,h)=group
            ic(cell,i,'SN74LVC32ABQAR','BQA-14','Four independent OR functions on one die',
               '1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC EP',
               ' '.join([a,b,q,c,d,r,G,t,e,f,w,g,h,V,'-']),
               'sn74lvc32a',V,(1,2,4,5,9,10,12,13),(3,6,8,11))
        def ff(cell,i,fn,q,nq,clk,data,clr=V,pre=V):
            ic(cell,i,'SN74LVC1G74DCUR','VSSOP-8',fn,'CLK D Q_N GND Q CLR_N PRE_N VCC',
               ' '.join([clk,data,nq,G,q,clr,pre,V]),'sn74lvc1g74',V,(1,2,6,7),(3,5))
        def pg(cell,i,reset,mr,sense,ct='-'):
            # Open drain, including two supervisors and two optocouplers at PG.
            ic(cell,i,'TPS3808G01DBVR','SOT23-6','Active-low veto or positive dwell',
               'RESET_N GND MR_N CT SENSE VDD',' '.join([reset,G,mr,ct,sense,V]),
               'tps3808',V,(3,5))
        def tier(k,title):
            s.band(18,start+(0,50,100,150,200,276)[k],1152,title)
        def alias(cell,i,title,names,wire):
            item(cell,'X',i,title,'EXISTING','Pin view','See Assembly/Handoff.csv',
                 names,wire,kind='ALIAS')
        zz='TLV3201AIDBVR'
        arm='ARM_'+side
        good='CUT_'+side+'_OK'
        tier(0,side+'1    Bank Kelvin     ·     48.769 V nominal     ·     high-pole tap after F2101 and R2101     ·     gain 16 around local REF')
        alias(0,0,'Collector    /    cold pins','BANK INV_C INV48_P FAST',
              'BANK PRE_H PRE_L F'+side+'EN')
        r(1,0,'5k76','RC2512FR-075K76L','BANK','TOP1','Protected lead at bank stud','2512')
        r(2,1,'1M','TNPW12061M00BEEA','TOP1','TOP2','Board series leg. Ratio selection','1206')
        r(3,2,'845k','TNPW12068453BEEA','TOP2','TAP','Select final ratio after assembly','1206')
        r(4,3,'100k','PLT0805Z1003LST1','TAP',G,'Return at Kelvin star','0805')
        amp(5,0,'Bank error ×16','OV_ERR','TAP','OV_FB')
        r(6,4,'150k','TNPW08051503BEEA','OV_ERR','OV_FB','Gain set','0805')
        r(6,5,'10k','TNPW08051002BEEA','OV_FB','REF','Gain return','0805',17)
        amp(7,1,'Assert low at ceiling','BELOW','REF','OV_ERR',zz)
        ic(8,2,'REF5025EIDR','SOIC-8','Local voltage reference','EN VIN TEMP GND NR OUT NC DNC',
           'CUT5 CUT5 - '+G+' - REF - -','ref50','CUT5',(1,),(6,))
        cap(9,40,'CUT5','2u2','GRM21BR71C225KA12L','0805',0)
        cap(9,41,'REF','4u7','GRM21BR71A475KA73L','0805',17)
        r(10,6,'10k','CRCW060310K0FKEA','REF',G,'Reference discharge')
        r(10,7,'2k2','CRCW06032K20FKEA','CUT5',G,'Bias discharge. Verify off injection','0603',17)
        pull(11,8,'BELOW',0)
        pull(11,9,good,17,'10k')
        tier(1,side+'2    Veto     ·     both monitored rails and good pilot required     ·     independent asynchronous preset, manual reset only')
        pg(12,3,'PG',good,'S5')
        pg(13,4,'PG',good,'S12')
        for j,(net,upper,part) in enumerate([('5','100k','TNPW06031003BEEA'),('12','249k','TNPW06032493BEEA')]):
            r(14+j,10+2*j,upper,part,'CUT'+net,'S'+net,'Supervisor top')
            r(14+j,11+2*j,'10k','TNPW06031002BEEA','S'+net,G,'Supervisor bottom','0603',17)
        r(16,14,'10k','CRCW060310K0FKEA',V,'PG','Wired veto pull-up')
        pull(16,15,'SAFE_ARM')
        gate(17,5,'TRIP_N','BELOW','PG','SESSION')
        ff(18,6,'Preset high. Accept reset only from all-open state',
           'OV_TRIP','OV_FREE','RESET_EDGE','BUSY',pre='TRIP_N')
        gate(19,7,'SAFE_ARM','CROSS','TRIP_N','OV_FREE')
        r(20,16,'100R','RC0603FR-07100RL','OV_TRIP','GATE','Independent disable')
        pull(20,17,'GATE')
        item(21,'Q',0,'2N7002K-7','2N7002K-7','SOT23-3','Clamp LTC7001 input. DNP feed',
             'G S D','GATE '+G+' F'+side+'EN',
             'https://www.diodes.com/assets/Datasheets/2N7002K.pdf')
        # Floating LEDs oppose one another. No current shunt tap to logic return.
        for j in range(2):
            item(22+j,'U',38+j,'LTV-817S','LTV-817S','Gullwing-4','Shunt overvoltage veto. Verify CTR',
                 'A K E C',('SH LOAD_KN ' if j==0 else 'LOAD_KN SH ')+G+' PG',
                 'https://www.liteon.com/',style='ISO')
        r(22,18,'1k5','RC1206FR-071K5L','LOAD_KP','SH_M','Isolated LED limit','1206',18)
        r(23,19,'1k5','RC1206FR-071K5L','SH_M','SH','Isolated LED limit','1206',18)
        tier(2,side+'3    Differential pickup     ·     two matched 24.8 k leads per channel     ·     guarded 12 V input and reference buffer')
        for j,sign in enumerate('HL'):
            r(24+j,20+2*j,'12k4','TNPW120612K4BEEA','PRE_'+sign,'MID_'+sign,
              'First limiter at contact. Match lead pairs','1206')
            r(24+j,21+2*j,'12k4','TNPW120612K4BEEA','MID_'+sign,'V_'+sign,
              'Second limiter at contact. Match lead pairs','1206',17)
        ic(26,8,'INA149AIDR','SOIC-8','High common mode differential. Screen installed pair',
           'REFB IN- IN+ V- REFA OUT V+ NC','BUF V_L V_H '+G+' BUF DIFF CUT12 -',
           'ina149','CUT12',(1,2,3,5),(6,))
        amp(27,9,'Local REFA and REFB follower. Same supply as INA149',
            'BUF','BR','BUF','OPA191IDBVR','CUT12')
        r(28,24,'22k','RC0603FR-0722KL','REF','BR','Limit injection into lost CUT12')
        r(28,25,'100k','PLT0805Z1003LST1','DIFF','IN_NEG','Inverting gain and surge limit','0805',17)
        r(29,26,'1M','TNPW12061M00BEEA','AMP','IN_NEG','Gain ×10 target','1206')
        r(29,27,'1k','PLT0805Z1001LST1','REF','IN_POS','Center 1.25 V','0805',17)
        r(30,28,'21k','PLT0805Z2102LST1','IN_POS',G,'Select within installed error','0805')
        r(30,53,'22k','RC0603FR-0722KL','CUT12',G,'Suppress lost-supply backfeed','0603',17)
        amp(31,10,'1.25 V minus ten times scaled differential','AMP','IN_POS','IN_NEG')
        for j,limit in enumerate(('LO','HI')):
            mm=[('20k','PLT0805Z2002LST1'),('5k76','PLT0805Z5761LST1')]
            r(32+2*j,29+2*j,*mm[j],'REF',limit,'Window top','0805')
            r(32+2*j,30+2*j,*mm[1-j],limit,G,'Window bottom','0805',17)
            amp(33+2*j,11+j,'Inside residual window',limit+'_OK',
                'AMP' if not j else limit,limit if not j else 'AMP',zz)
        tier(3,side+'4    Hardware pickup permission     ·     continuous in-window dwell after PRE mirror     ·     non-retriggerable deadline')
        gate(36,13,'BAND','LO_OK','HI_OK','INV_PRE_FB')
        pg(37,14,'DWELL','BAND',V,'TIME')
        r(38,33,'100k','CRCW0603100KFKEA',V,'TIME','Select 180 to 420 ms')
        r(38,34,'10k','CRCW060310K0FKEA',V,'DWELL','Open drain readout','0603',17)
        ic(39,15,'LTC6993HS6-1#TRPBF','TSOT23-6','Non-retriggerable positive deadline',
           'TRIG GND SET DIV V+ OUT','INV_PRE '+G+' SET DIV '+V+' WINDOW',ADI,V,(1,),(6,))
        r(40,35,'78k7','TNPW06037872BEEA','SET',G,'Timing resistor. Select installed value')
        r(41,36,'1M','TNPW12061M00BEEA',V,'DIV','DIVCODE 7','1206')
        r(41,37,'887k','TNPW12068873BEEA','DIV',G,'DIVCODE 7','1206',17)
        ic(42,42,'TPS3808G33DBVR','SOT23-6','Clear permissions on control brownout',
           'RESET_N GND MR_N CT SENSE VDD','PG '+G+' '+V+' - '+V+' '+V,'tps3808',V,(3,5))
        for k,(trigger,out) in enumerate([('WINDOW','USE_CLK'),('INV_MAIN','ASK_CLK')]):
            # Delay rising clock until the parallel order checks settle.
            mid=out+'_RC'
            r(43+k,50+k,'3k3','RC0603FR-073K3L',trigger,mid,'Positive grant skew only')
            cap(43+k,54+k,mid,'1n C0G','C0603C102J5GACTU','0603',17)
        ic(45,43,'SN74LVC2G17DCKR','SC70-6','Schmitt clocks on two requests',
           '1A GND 2A 2Y VCC 1Y','USE_CLK_RC '+G+' ASK_CLK_RC ASK_CLK '+V+' USE_CLK',
           'sn74lvc2g17',V,(1,3),(4,6))
        ic(46,45,'SN74LVC2G04DCKR','SC70-6','Mirror asserted before request',
           '1A GND 2A 2Y VCC 1Y','INV_PRE_FB '+G+' INV_MAIN_FB MAIN_OPEN '+V+' PRE_OPEN',
           'sn74lvc2g04',V,(1,3),(4,6))
        ff(47,18,'Fresh K2403 only. Retain through loss for veto',
           'SEALED','UNSEALED','INV_MAIN_FB','PICK_K','OV_FREE')
        tier(4,side+'5    Same-lane logic only     ·     abort on dropped request, expired timer or failed seal     ·     keep the hard latches separate')
        ic(48,16,'SN74LVC74ABQAR','BQA-14','Consume one positive deadline and one main request',
           '1CLR_N 1D 1CLK 1PRE_N 1Q 1Q_N GND 2Q_N 2Q 2PRE_N 2CLK 2D 2CLR_N VCC EP',
           ' '.join(['OV_FREE',V,'USE_CLK',V,'USED','UNUSED',G,'IDLE','ASKED',V,'ASK_CLK',V,'OV_FREE',V,'-']),
           'sn74lvc74a',V,(1,2,3,4,10,11,12,13),(5,6,8,9))
        triple(49,19,[('EARLY','INV_PRE','WINDOW','CROSS'),('QUAL','EARLY','DWELL','BAND'),
                      ('ENTRY','QUAL','INV_MAIN','USED')])
        triple(50,22,[('PICK_K','ENTRY','SAFE_ARM','ASKED'),('HOLD_K','BOTH','SEALED',V),
                      ('CHARGING','ORDER','EARLY',V)])
        quad(51,24,[('ORDER','IDLE','ENTRY'),('LIVE','HOLD_K','CHARGING'),
                    ('OK_USE','UNUSED','LIVE'),('OK_PICK','ORDER','HOLD_K')])
        triple(52,29,[('RULE','OK_USE','OK_PICK','VALID'),('PRE','CHARGING','SAFE_ARM','TURN_ON'),
                      ('MAIN','DRIVE','SAFE_ARM','ASKED')])
        quad(53,31,[('DRIVE','HOLD_K','PICK_K'),('PRE_ORDER','PRE_OPEN','USED'),
                    ('MAIN_ORDER','MAIN_OPEN','ASKED'),('HELD','UNSEALED','BOTH')])
        quad(54,33,[('ACTIVE','INV_PRE','INV_MAIN'),('PULLED','INV_PRE_FB','INV_MAIN_FB'),
                    ('PENDING','ACTIVE','PULLED'),('BUSY0','PENDING',arm)])
        triple(55,49,[('BOTH','INV_MAIN','INV_MAIN_FB','CROSS'),('VALID','PRE_ORDER','MAIN_ORDER','HELD'),
                      ('TURN_ON','UNSEALED','USED',V)])
        # The hard gate and arm-seen history stay outside the pickup logic packages.
        quad(56,27,[('ARM_LIVE','NO_RUN','CROSS'),('BUSY1','BUSY0','HOST'),
                    ('BUSY','BUSY1','GUARDIAN'),('-',G,G)])
        gate(57,46,'CROSS',arm,'HOST','GUARDIAN')
        ff(58,47,'A dropped raw grant consumes the reset edge',
           '-','NO_RUN','CROSS',V,'OV_FREE')
        r(57,49,'47k','CRCW060347K0FKEA','HOST',G,'Detached host default','0603',34)
        r(58,52,'47k','CRCW060347K0FKEA','GUARDIAN',G,'Detached actuator default','0603',34)
        out='MAIN' if ch else 'PRE'
        gate(59,37,out+'_TO_H',out+'_A',out+'_B')
        tier(5,side+'6    Require released commands, open mirrors and low raw arm at reset     ·     X symbols are harness pin views')
        pull(60,38,'PRE',0)
        pull(60,39,'MAIN')
        pull(61,40,'INV_PRE',0)
        pull(61,41,'INV_MAIN')
        pull(62,42,'INV_PRE_FB',0)
        pull(62,43,'INV_MAIN_FB')
        pull(63,44,'LO_OK',0)
        pull(63,45,'HI_OK')
        pull(64,46,arm,0)
        pull(64,47,'RESET_EDGE')
        pull(65,48,out+'_TO_H',0,'10k')
        gate(66,28,'SESSION','ARM_LIVE','RULE')
        alias(67,3,'Existing driver boundaries','HARD SAFE ACT12','HOST GUARDIAN ACT12')
        item(68,'F',0,'1 A','0451001.MRL','Nano2','Separate unheld actuator branch. Verify DC clearing',
             'IN OUT','SYS12 ACT_F',style='F')
        item(68,'D',1,'SS24-13-F','SS24-13-F','SMB','Block actuator backfeed. Verify hot reverse',
             'K A','ACT12 ACT_F','https://www.diodes.com/assets/Datasheets/ds13015.pdf',style='D',y=17)
        if not ch:
            alias(69,1,'Panel    /    J3112','P5 P6','INV_PRE INV_MAIN')
            alias(70,2,'Guardian    /    U90065','P12 P13 P14 P15',
                  'INV_PRE_FB INV_MAIN_FB PRE_TO_H MAIN_TO_H')
            item(71,'D',0,'SMCJ10CA','SMCJ10CA-E3/57T','SMC','Bidirectional clamp after F90003 and F90004',
                 'P N','LOAD_KP LOAD_KN','https://www.vishay.com/docs/88394/smcj.pdf')
        else:
            s.text(890,start+295,'No unprotected lead before the two series resistors.',2.05)
            s.text(890,start+305,'Expose no charge source at the brake hold node.',2.05)
            s.text(890,start+315,'BQA exposed pads use isolated solder lands.',2.05)
        s.text(19,start+334,'ACT12_A feeds U90065.3 and ACT12_B feeds U90066.5. Verify true mirror polarity, timing and driver behavior on the actual actuator. Keep K2401 and both DC blocks independent of K2402 and K2403.',2.12)
        s.text(19,start+344,'An asserted latch inhibits RUN and DC. An unpowered clamp alone cannot remove an external high. Require positive drive loss at the final inputs. No fast credit for optical fault reporting.',2.12)
        s.text(19,start+354,'Component values are fit candidates. Match both high-side pairs and trim each ceiling. Retest each proof after physical bias loss. The timer and residual never authorize AC.',2.12)
    s.text(19,782,'HOLD    /    The physical contactor actuator and AC absence proof remain open. Test real current extinction separately from a command edge.',2.45,True,'163 58 32')
    return s


def update(write=False):
    a=create()
    sync(P/'HeadOV.kicad_sch',a.schematic(),write)
    lib=P/'SharedHead.kicad_sym'
    start,marker,tail=lib.read_text().partition('(symbol "IO1_')
    assert marker and tail
    sync(lib,start.partition('(symbol "OV1_')[0]+a.library()+marker+tail,write)
    old=read(P/'Parts.csv')
    parts=[list(x.values()) for x in old if x['Sheet'] not in ('HeadOV','HeadIO')]
    pinout=[]
    for u in a.items.values():
        parts.append(['HeadOV',u.ref,u.value,u.mpn,u.package,'HOLD',u.role,u.count])
        node=[]
        for num,_,wire,_ in u.pin:
            label=('NC' if wire=='-' else wire if wire in GLOBAL else '/'+wire
                   if wire in PORTS else '/HeadOV/'+wire)
            node.append(num+'='+label)
        pinout.append([u.ref,u.kind,' '.join(node),u.mpn,u.package,u.source])
    parts += [list(x.values()) for x in old if x['Sheet']=='HeadIO']
    sync(P/'Parts.csv',rows(list(old[0]),parts),write)
    sync(P/'OverPins.csv',rows('Ref Kind Pin_order MPN Package Source'.split(),pinout),write)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    update(parser.parse_args().write)
