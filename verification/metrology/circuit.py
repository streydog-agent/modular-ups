"""M1. Separate pulse pickup on the existing station shunts and a latched receiver.

One instance per station. The external permits are still unimplemented dry
interfaces, default low. There is no board or energization authority here.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EL = HERE.parents[1]/'electronics'
sys.path.insert(0,str(EL/'bridge'))
from sheets import Page, G, PROJ, ROOT, TI
from capture import Sheet, uid

KELVIN = {f'{a}{k}_K': f'BR_{a}{k}_K' for a in 'AB' for k in '12'}
LOCAL = {'M_UP','M_DN'}
EXTERNAL = {'BR_PK1','BR_PK2',*KELVIN.values()}
GLOBALS = LOCAL | EXTERNAL
VP, VG = 'L_IN','LOW5'
POWER = 'Power'
CTRL = 'Control'


def path(name):
    return uid('M1.'+name)


class Meter(Page):
    def __init__(self,name,title,subtitle,ports,paper='A1',globals_=GLOBALS):
        Sheet.__init__(self,'SharedStation',name,'/'+ROOT+'/'+path(name),
                       title,'M1',paper,ports,globals_)
        self.scope,self.page = set(ports),paper
        self.side,self.position,self.bands = {},{},{}
        self.cols,self.dx = (8,100.) if paper=='A1' else (11,104.)
        self.text(19,19,'S T A T I O N     /     M 1      •      #44    #45    #46    #48',2.1,True,'11 99 104')
        self.text(19,33,title,4.0,True)
        self.text(402,20,subtitle,2.1)
        self.text(402,32,'HOLD     /     No charged tests     /     Do not install selects or close enables     /     0 J',2.2,True,'153 52 28')

    def precision(self,n,no,value,a,b,why,**kw):
        self.r(n,no,value,a,b,why,mpn='RT0603BRD07'+value.upper()+'L',**kw)

    def logic(self,n,no,a,b,c,out,v,g,why):
        self.put(n,'U'+str(no),'LVC1G11','SN74LVC1G11DCKR','DCK-6',why,
                 'A GND B Y VCC C',[a,g,b,out,v,c],url=TI.format('sn74lvc1g11'),
                 ins=(1,3,6),outs=(4,),width=9.)

    def opamp(self,n,no,a,b,why):
        # DGS-10 only. Both shutdown controls must be driven.
        self.put(n,'U'+str(no),'OPA2836','OPA2836IDGSR','DGS-10',why,
                 'OUT1 IN1- IN1+ VS- PD1 PD2 IN2+ IN2- OUT2 VS+',
                 [a+'_I',a+'_N',a+'_P',VG,VP,VP,
                  b+'_P' if b else 'HALF',b+'_N' if b else 'MID',b+'_I' if b else 'MID',VP],
                 url=TI.format('opa836'),ins=(2,3,5,6,7,8),outs=(1,9))

    def dec(self,n,no):
        self.c(n,no,'100n 50V','C0603C104K5RACTU',VP,VG,'Differential local bypass')


def peak():
    s=Meter('SensePeak','Accelerated phase and aggregate cutoff',
            'Power    /    5 V below the inductor feed    /    Two polarities    /    No command or firmware in the opening path',
            (G,VP,'CSB1','CSA1','V5'),'A0')
    s.section(52,'01    /    Local current tail    •    Switched only after R414 bypass proof    •    No direct capacitor between L_IN and the power return')
    s.put(0,'U98000','LM317A','LM317AEMP/NOPB','DCY-4','Current sink with tab at OUT',
          'ADJ OUT IN TAB',['TAIL','SET',VG,'SET'],url=TI.format('lm317a'))
    s.r(1,98000,'39R2','SET','TAIL','Constant sink. The tab is live')
    s.nfet(2,98000,'BIAS','TAIL',G,'Default off. Verify leakage at maximum temperature')
    s.r(3,98001,'22k','BIAS',G,'Unconnected control inhibits bias')
    s.alias(4,98000,'#14 BIAS','LOCAL NO RET',['V5','BIAS',G],
            'Isolated normally open permission. Close only to own V5 after physical bypass evidence')
    s.put(5,'U98001','ATL431B','ATL431BQDBZR','DBZ-3','V+ to LOW5 shunt, no exported bias',
          'K REF A',[VP,'DIV',VG],url=TI.format('atl431'),width=8.9)
    s.precision(6,98002,'10k',VP,'DIV','Set shunt voltage')
    s.precision(7,98003,'10k','DIV',VG,'Set shunt voltage')
    s.c(8,98001,'10u 25V','C1206C106K3RACTU',VP,VG,'Verify biased capacitance and shunt stability')
    s.put(9,'U98002','TPS3808G50','TPS3808G50DBVR','DBV-6','Undervoltage holds both isolator inputs low',
          'RST_N GND MR_N CT SENSE VDD',['RAIL_OK',VG,VP,'-',VP,VP],url=TI.format('tps3808'))
    s.r(10,98004,'10k','RAIL_OK',VP,'Open drain. CT open selects fixed delay')
    s.section(119,'02    /    Local reference, trim and amplifiers    •    Each E2 pickup is on the positive side of its boost shunt    •    R501 uses separate Control departures')
    s.put(0,'U98003','4.096 V','LM4040A41IDBZR','DBZ-3','Reference shunt. DBZ.3 to anode',
          'K A SUB',['REF4',VG,VG],url=TI.format('lm4040'),width=8.9)
    s.r(1,98005,'562R',VP,'REF4','Feed all five divider legs and reference')
    s.precision(2,98006,'10k','REF4','HALF','Amplifier midpoint divider')
    s.precision(3,98007,'10k','HALF',VG,'Amplifier midpoint divider')
    s.precision(4,98008,'10k','REF4','REV','Common negative threshold')
    s.precision(5,98009,'9k76','REV',VG,'Common negative threshold')
    s.opamp(6,98004,'P1','P2','Independent phase inputs, common package')
    s.opamp(7,98005,'SUM',None,'R501 and low-impedance midpoint')
    for j in range(3):
        s.dec(8+j,98002+(j if not j else j+1))
    for j,(stem,plus,minus,source) in enumerate((
            ('P1','BR_B1_K','BR_A1_K','R591.2 positive and .3 negative    /    X99210.2 and .1'),
            ('P2','BR_B2_K','BR_A2_K','R592.2 positive and .3 negative    /    X99220.2 and .1'),
            ('SUM','CSB1','CSA1','R501.2 via R98050 toward J566 positive and .3 via R98054 toward J567 negative    /    Separate pair from U8210'))):
        k=98010+20*j
        s.section(191+132*j,f'0{3+j}    /    {source}    •    5 mΩ    •    Independent of the LM5170 input RC',52.)
        p=stem+'_'
        for z,(sense,net) in enumerate((('P',plus),('N',minus))):
            arm=p+sense
            if j==2:
                # Equal power resistor at each end of each interboard wire.
                url='https://www.vishay.com/docs/20043/crcwhpe3.pdf'
                for offset,a,b,board in ((0,net,arm+'F',CTRL),(1,arm+'F',arm+'C',POWER)):
                    s.r(4*z+offset,k+4*z+offset,'1k50',a,b,'Select matched power pair at shunt and receiver',
                        '2512','CRCW25121K50FKEGHP',board,url)
                s.precision(11+z,k+10+z,'100R',arm+'C',arm,'Guard between cable clamp and summing junction')
                s.put(17+z,'D'+str(k+1+z),'BAT54S','BAT54S-7-F','SOT-23',
                      'Steer either polarity at the receiver. Verify input current, leakage and rail injection',
                      'A K MID',[VG,VP,arm+'C'],url='https://www.diodes.com/assets/Datasheets/BAT54_A_C_S.pdf')
            else:
                s.precision(4*z,k+4*z,'10R',net,arm+'F','Dedicated differential lead resistor at shunt')
                s.precision(4*z+1,k+4*z+1,'2k49',arm+'F',arm,'Input arm, select matched pair')
            s.precision(4*z+2,k+4*z+2,'6k04' if j==2 else '4k99',arm,VG,'Common-mode arm, select matched pair')
            s.precision(4*z+3,k+4*z+3,'15k' if j==2 else '24k9',arm,'MID' if not z else p+'I','Feedback pair, select for gain and rejection')
        s.c(8,k,'100p C0G 100V' if j==2 else '10n C0G 100V',
            'C0603C101J1GACTU' if j==2 else 'C1206C103J1GACTU',p+'PF',p+'NF',
            'Target 1 nH shunt. Include all clamp, pad and cable capacitance')
        s.put(19 if j==2 else 16,'D'+str(k),'BAT54S','BAT54S-7-F','SOT-23',
              'Inverse parallel pair at receiver ahead of gain arms. Reject hot imbalance',
              'A K MID',[p+'PF',p+'PF',p+'NF'],url='https://www.diodes.com/assets/Datasheets/BAT54_A_C_S.pdf')
        s.precision(9,k+8,'6k98' if j==2 else '4k99','REF4',p+'TRIP','High-side divider, installed trim')
        s.precision(10,k+9,'10k',p+'TRIP',VG if j==2 else p+'ADJ','Low-side divider, installed trim')
        if j!=2:
            s.precision(11,k+10,'68R1',p+'ADJ',VG,'Nominal series trim. Replacement selection requires recalculation')
        for z,(sign,a,b) in enumerate((('UP',p+'TRIP',p+'I'),('DN',p+'I','REV'))):
            ix=(13 if j==2 else 12)+2*z
            s.put(ix,'U'+str(k+z),'TLV3511','TLV3511DCKR','DCK-5','High while inside '+sign+' bound',
                  'OUT V- IN+ IN- V+',[p+sign,VG,a,b,VP],url=TI.format('tlv3512'),
                  ins=(3,4),outs=(1,),width=9.)
            s.dec(ix+1,k+z+1)
        hy=191+132*j+77
        if j==2:
            s.alias(20,98050,'J566 and J567','B A',['SUM_PF','SUM_NF'],'Control departures after both 1k50 resistors',board=CTRL)
            s.alias(21,98051,'J580 and J579','B A',['SUM_PF','SUM_NF'],'Power arrivals ahead of both 1k50 receiver resistors')
        else:
            s.text(687,hy,'Verify installed matching, delay, polarity, clipping and open leads after every substitution.',2.10,True)
            s.text(687,hy+11,'Test both signs at both slope extrema. No comparator can prove its own sense lead.',2.0)
    s.section(593,'06    /    Positive health of every physical input    •    Default-low isolation transfers the two window states to V5 and the power return')
    for z,r in enumerate(('UP','DN')):
        s.logic(2*z,98080+z,'P1_'+r,'P2_'+r,'SUM_'+r,'ALL_'+r,VP,VG,'AND the '+r+' tests')
        s.dec(2*z+1,98080+z)
    s.put(4,'U98082','LVC2G08','SN74LVC2G08DCUR','DCU-8','Gate both signs on local supply',
          '1A 1B 2Y GND 2A 2B 1Y VCC',['ALL_UP','RAIL_OK','DN_OK',VG,'ALL_DN','RAIL_OK','UP_OK',VP],
          url=TI.format('sn74lvc2g08'),ins=(1,2,5,6),outs=(3,7))
    s.dec(5,98082)
    s.put(6,'U98083','ISO7720F','ISO7720FDR','SOIC-8','Level transfer only. No safety isolation across P2',
          'VCC1 INA INB GND1 GND2 OUTB OUTA VCC2',[VP,'UP_OK','DN_OK',VG,G,'M_DN','M_UP','V5'],
          'ISO',TI.format('iso7721'),ins=(2,3),outs=(6,7))
    s.dec(7,98083)
    s.bypass(8,98084,'V5')
    s.text(19,690,'X98000 is a required interface. The control side must be open throughout pilot operation. Loss of bypass proof also clears both receiver permits directly.',2.45,True)
    s.text(19,704,'LOW5 is the local analog return. It follows L_IN. Do not join it to P2, SYS5, a shield, a probe ground, the programming header or a control return.',2.45,True)
    s.text(19,718,'Positive P1 and P2 outputs increase with battery delivery. Positive SUM includes the bias tail. Winding current can circulate while SUM is near zero.',2.25)
    s.text(19,732,'This decision path detects large excursions. The starter and dispatch mean measurements use the original upstream sensors and their own guards.',2.25)
    s.tail('Measure from the actual terminals to both X99300 receivers and both MOSFET gates. Test both directions, asynchronous crossings and common faults.',
           'No blanking interval, restart permission or catalog-only timing credit. Characterize the loaded comparator, isolator and receiver together.')
    return s


def halt():
    s=Meter('SenseHalt','Independent latch and receiver return',
            'Power and Control    /    Existing four-terminal departures    /    Paired inhibits',
            (G,'V5','OUT_KP','OUT_KN','POST_KP','POST_KN'))
    s.section(51,'01    /    Power    •    Pull every exposed permission low    •    Conduct only to the local V5    •    Never source the Q outputs externally')
    for j,v in enumerate(('UP','DN')):
        s.r(j,98100+j,'22k','M_'+v,G,'Missing isolator disables both outputs')
    s.alias(2,98100,'#14 PROOF','V5 OK1 OK2 ARM1 ARM2 RET',
            ['V5','PER1','PER2','ARM1','ARM2',G],
            'Four separate dry inputs. OK maintains power, bias, limits, command, wiring and timing proof')
    for j,n in enumerate(('PER1','PER2','ARM1','ARM2')):
        s.r(j+3,98102+j,'22k',n,G,'Unplugged disables. Independently prove both contacts')
    for j in range(2):
        a=98110+j*10
        k=str(j+1)
        s.section(122+j*79,'0'+str(j+2)+'    /    Positive receiver '+k+'    •    Clear asynchronously on either out-of-range sign or permit loss    •    No rearm after a trip')
        s.logic(0,a,'M_UP','M_DN','PER'+k,'CLR'+k,'V5',G,'Active-low clear')
        s.bypass(1,a,'V5')
        s.put(2,'U'+str(a+1),'LVC1G74','SN74LVC1G74DCUR','DCU-8','New off-state physical test and fresh edge required',
              'CLK D Q_N GND Q CLR_N PRE_N VCC',['ARM'+k,'V5','-',G,'LAT'+k,'CLR'+k,'V5','V5'],
              url=TI.format('sn74lvc1g74'),ins=(1,2,6,7),outs=(5,))
        s.bypass(3,a+1,'V5')
        s.logic(4,a+2,'M_UP','M_DN','LAT'+k,'BR_PK'+k,'V5',G,'Fast bypass of clear latency to both U99009 and U99109')
        s.bypass(5,a+2,'V5')
        s.text(625,154+j*79,'X99300.'+k+'    /    10 kΩ already fitted in B1',1.98,True)
    s.section(284,'04    /    Control    •    Existing external pickups    •    X symbols locate existing pins and make no internal connection')
    for j,(ref,pos,neg,tp,tn,ra,rb,ic) in enumerate((
            ('R8400','POST_KP','POST_KN','TP8401','TP8402','R8401','R8402','U8401'),
            ('R502','OUT_KP','OUT_KN','TP1203','TP1202','R530','R531','U505'))):
        s.alias(j,98130+j,ref+' • WSK','E+ E-',[pos,neg],
                f'{tp} and {tn} then {ra} and {rb} to {ic}.8 and .1 respectively',board=CTRL)
        s.text(244,306+15*j,ref+'    /    '+tp+' through '+ra+' to '+ic+'.8 (+)     •     '+tn+' through '+rb+' to '+ic+'.1 (−)',2.14,True)
    s.section(370,'05    /    Acceptance at the pins    •    Either polarity must clear both U99009 and U99109')
    s.text(19,394,'Prove the direct path from each actual E pair to both receivers. Measure both latches and the source-referenced gate voltages separately.',2.25,True)
    s.text(19,407,'A valid low at the pickup is not a measurement of decaying current. Verify winding peaks, aggregate current, return offset, missing leads and saturation.',2.25)
    s.text(19,420,'The two outputs share sensors, reference, isolation and return. Check independent faults at S4, U501 and U8210. Neither output grants single-fault coverage.',2.25)
    s.text(19,433,'X98100 does not supply an edge generator. Test open, bridged, stale-high and simultaneous contact failures, including powered and unpowered receivers.',2.25)
    s.text(19,446,'Require a cold challenge with the drivers physically inhibited before a fresh arm edge. Keep WITNESS and EDGE separate at both B1 stores.',2.25)
    s.tail('No bridge request, communication state, ADC readback or local temperature can bypass the two wired vetoes.',
           'Both new controls remain open. Keep the original forced discharge, isolation, contact, temperature, reverse and branch trips independent.')
    return s


sys.path.insert(0,str(HERE.parent/'pack-limit'))


def pages():
    from pack import pack_pages
    return [peak(),halt(),*pack_pages()]
