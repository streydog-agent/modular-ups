"""Capture the HeadIO child only. SharedHead parent is native and checked separately."""
import argparse
from pathlib import Path
from capture import Item, Sheet, uid, pins, read, rows, sync

HERE = Path(__file__).resolve().parent
P = HERE.parent/'distribution/SharedHead'
HEAD = 'aa94dbf5-2f2e-598b-bbd9-bd092cde1336'
PID = uid('head-child')
G = 'HEAD_RET_SHARED'
V = 'CTRL_3V3'
M = 'METER_3V3'
TAPS = ('H_POST_RX COLD_READY COLD_OPEN N_PROOF LOCK_COLD RUN_VALID CLK_PROOF DC_VALID '
        'CUT_A_OK ARM_A EDM_A CUT_B_OK ARM_B EDM_B H_HEAD_TRAIN SEAT_CH').split()
PORTS = [V,G,M,'MON_5V','METER_OK','H_CLEAR_RX','XFER_REQ','M1_CLEAR','CAN_RX','CAN_TX',
         *[n for n in TAPS[:-1] if n not in ('N_PROOF','H_HEAD_TRAIN')]]
TI = 'https://www.ti.com/lit/ds/symlink/{}.pdf'


def create():
    a = Sheet('SharedHead','HeadIO','/'+HEAD+'/'+PID,'First slot, transfer witnesses and load meter',
              'IO1',ports=PORTS,globals_=('N_PROOF','H_HEAD_TRAIN','LOAD_KP','LOAD_KN'))
    s = a.text
    def ic(x,y,ref,mpn,pkg,fn,names,nets,src,ins=(),outs=(),width=14):
        a.part(x,y,Item(ref,mpn,mpn,pkg,fn,pins(names,nets,ins,outs),TI.format(src)),width)
    def alias(x,y,ref,title,fn,names,nets,ids=None,width=14):
        a.part(x,y,Item(ref,title,'EXISTING','Pin view',fn,pins(names,nets,ids=ids or ()),kind='ALIAS'),width)
    def r(x,y,index,value,mpn,net1,net2,role,package='0603'):
        a.part(x,y,Item('R986'+str(index).zfill(2),value,mpn,package,role,pins('1 2',[net1,net2]),layout='R'))
    def c(x,y,index,net,ret=G,value='100n',mpn='C0603C104K5RACTU',pkg='0603'):
        a.part(x,y,Item('C986'+str(index).zfill(2),value,mpn,pkg,'Local bypass' if net in
                         (V,M,'MON_5V') else 'Filter or reference stability',
                         pins('1 2',[net,ret]),layout='C'))
    s(18,18,'H E A D     /     #59      +      #50',2.0,True,'11 99 104')
    s(18,29,'First-slot witness and metrology',4.0,True)
    s(380,21,'IO1    /    REVIEW ONLY    /    NO START OR CONNECT',2.25,True,'163 58 32')
    s(380,30,'X symbols show existing terminals. Move nets on the next Supervisor spin.',1.85)
    a.band(18,41,557,'01     Read-only, simultaneous challenge capture      ·      3.3 V supply, inputs to 5.5 V')
    # Parallel D0..7 order is physical H..A. Read QH before the first rising edge.
    for bank in range(2):
        x = 69+bank*106
        bits = ['IN'+str(bank*8+i).zfill(2) for i in range(8)]
        ic(x,79,f'U9860{bank}','SN74LV165APWR','TSSOP-16','Input-only witness register',
           'LD_N CLK E F G H QH_N GND QH SER A B C D INH VCC',
           ['SNAP_N','SHIFT',bits[3],bits[2],bits[1],bits[0],'-',G,
            'STATE' if not bank else 'CASCADE','CASCADE' if not bank else G,
            bits[7],bits[6],bits[5],bits[4],G,V],'sn74lv165a',
           [1,2,3,4,5,6,10,11,12,13,14,15],[7,9])
        c(x,112,bank,V)
    alias(288,78,'X98602','U2202  /  STM32G474RE','Reassigned pins. PA8 / PA9 default low via T4.',
          'PC15 PF1 PA8 PA9 PA10 PA11 PA12 PA15 PB6 PB7',
          'STATE SNAP_N XFER_REQ M1_CLEAR H_CLEAR_RX CAN_RX CAN_TX SHIFT UI_SCL UI_SDA',
          [4,6,42,43,44,45,46,51,59,60])
    alias(288,112,'X98605','U2201  /  ISO1042','Logic-side view, pin 8 also at P2',
          'VCC1 GND1 TXD RXD GND1',[V,G,'CAN_TX','CAN_RX',G],[1,2,3,5,8])
    ic(395,75,'U98604','PCA9536DGKR','VSSOP-8','Relocate only panel LED outputs. No safety state',
       'P0 P1 P2 GND P3 SCL SDA VCC',['L_A','L_B','L_C',G,'-','UI_SCL','UI_SDA',V],
       'pca9536')
    alias(395,105,'X98606','R2222 … R2224','Keep panel series resistors, reconnect their inputs',
          'R2222.1 R2223.1 R2224.1','L_A L_B L_C')
    c(395,122,4,V)
    a.part(514,63,Item('S98603','S01    /    NO','RFQ-S01','Head insert',
           'Dry independent first-seat challenge, cam RFQ',pins('COM NO',['SEAT_D','SEAT_CH']),
           layout='NO',kind='RFQ'))
    r(514,126,35,'1k','RC0603FR-071KL','SHIFT','SEAT_D','Branch protection at PA15')
    r(514,79,32,'10k','CRCW060310K0FKEA','SHIFT',G,'Reset default')
    r(514,95,33,'10k','CRCW060310K0FKEA','SNAP_N',G,'Reset default')
    r(514,111,34,'47k','CRCW060347K0FKEA','STATE',G,'Broken data reads low')
    s(18,125,'Read STATE before shifting.  QH first.  IN00 to IN15.  Require two coherent scans every millisecond.',1.7)
    for i,net in enumerate(TAPS):
        x,y = 51+(i%4)*140,142+(i//4)*13
        inlet = 'IN'+str(i).zfill(2)
        r(x,y,i,'1k','RC0402FR-071KL',net,inlet,'Probe series isolation only','0402')
        r(x+64,y,16+i,'22k','RC0402FR-0722KL',inlet,G,'Default low at input','0402')
    s(18,193,'Challenge S98603 both low and high while SNAP_N is low. Reject disagreement, a missing seat, clock slip, stale frames or an open witness.',1.88)
    s(18,200,'H_CLEAR_RX is hardware USART1. Keep the 5 V logic on the isolated station side. Direct cuts and independent timing vetoes remain outside this scan.',1.88)
    a.band(18,214,557,'02     Meter ECO     ·     CH0 and CH2 unity-gain Sallen–Key filters     ·     existing guarded secondary return only')
    alias(64,243,'X98610','Fused input taps','J2104 and J2121 existing four-wire path',
          'J2104.1 J2121.2 J2121.1','BUS_S LOAD_KP LOAD_KN')
    r(161,235,40,'95k3','PLT0805Z9532LST1','BUS_S','DIV_A','Replace R2150, 0.01%','0805')
    r(161,252,41,'95k3','PLT0805Z9532LST1','DIV_A','DIV_B','Replace R2151, 0.01%','0805')
    r(243,235,42,'10k','PLT0805Z1002LST1','DIV_B',G,'Replace R2152, 0.01%','0805')
    r(243,252,43,'9k53','TNPW06039531BEEA','DIV_B','V_LP','Sallen-Key second arm')
    ic(65,292,'U98611','INA241A5IDGKR','VSSOP-8','Replace U2121. 200 V/V at 0.2 mΩ',
       'IN- GND REF2 NC OUT VS REF1 IN+',['LOAD_KN',G,G,G,'I_LOAD',M,'REF3','LOAD_KP'],
       'ina241a',[1,3,7,8],[5])
    # C2121 is already beside U2121. Keep and transfer it with the new part.
    r(161,281,44,'9k53','TNPW06039531BEEA','I_LOAD','I_MID','Current arm, 9501.35 ohms nominal pair')
    r(161,298,45,'3M16','CRCW06033M16FKEA','I_LOAD','I_MID','Parallel trim')
    r(243,281,46,'9k53','TNPW06039531BEEA','I_MID','I_LP','Sallen-Key second arm')
    ic(421,268,'U98612','OPA2388IDGKR','VSSOP-8','Unity gain CH0 and CH2',
       'OUTA INA- INA+ V- INB+ INB- OUTB V+',['CH0','CH0','V_LP',G,'I_LP','CH2','CH2',M],
       'opa2388',[2,3,5,6],[1,7])
    c(421,293,12,M)
    for i,(mid,lp,out) in enumerate([('DIV_B','V_LP','CH0'),('I_MID','I_LP','CH2')]):
        c(330,235+i*46,13+i*2,mid,out,'12n C0G','C1206C123J5GACTU','1206')
        c(330,252+i*46,14+i*2,lp,G,'5n6 C0G','C1206C562J5GACTU','1206')
    for j,key in enumerate(('CH0','CH2')):
        after = 'FS'+key[-1]
        r(151+92*j,311,50+j,'47R','RC0603FR-0747RL',key,after,'ADC charge reservoir')
        c(331+83*j,311,19+j,after,G,'1n C0G','C0603C102J5GACTU')
    alias(524,267,'X98614','U2103  /  MCP3204','Pin view. C2103 remains local. CH1 and 3 stay direct',
          'CH0 CH1 CH2 CH3 NC NC DGND CS_N DIN DOUT CLK AGND VREF VDD',
          ['FS0','I_SRC','FS2','I_AUX','-','-',G,'SEL_N','DIN','DOUT','CLK',G,'REF3',M])
    alias(524,305,'X98615','Existing paths','U2101 SPI isolator, U2120 and U2122',
          'I_SRC I_AUX SEL_N DIN DOUT CLK','I_SRC I_AUX SEL_N DIN DOUT CLK')
    a.band(18,319,385,'03     3 V reference     ·     auxiliary 5 V feed at the monitor pass switch')
    ic(67,350,'U98613','REF5030EIDR','SOIC-8','Three-volt load reference. Require sequenced good',
       'EN VIN TEMP GND NR OUT NC DNC',['REF_EN','MON_5V','-',G,'-','REF3','-','-'],
       'ref50',[1],[6])
    r(162,342,47,'1k','RC0603FR-071KL','METER_OK','REF_EN','Isolate enable')
    r(162,359,48,'10k','CRCW060310K0FKEA','REF_EN',G,'Fail low. Prove low despite EN source current')
    r(162,376,49,'3k3','CRCW06033K30FKEA','REF3',G,'Reference discharge')
    c(258,342,17,'MON_5V',G,'2u2','GRM21BR71C225KA12L','0805')
    c(258,359,18,'REF3',G,'4u7','GRM21BR71A475KA73L','0805')
    s(302,339,'Remove C2150. Keep C2121, load shunt and fused Kelvin pair.',1.8)
    s(302,347,'Verify REF3 decay, 3.3 V loss, backfeed and ADC headroom.',1.8)
    s(302,355,'Keep U2120 and U2122 REF1 on the guarded 3.3 V rail.',1.8)
    s(302,363,'Do not change the independent U2104 trip divider.',1.8)
    s(18,392,'HOLD    /    Guarded monitor tap, controlled discharge, aperture timing, calibration, PCB, placement and thermal proof open.',1.9,True,'163 58 32')
    return a


def update(write=False):
    a = create()
    sync(P/'HeadIO.kicad_sch',a.schematic(),write)
    lib = P/'SharedHead.kicad_sym'
    prefix,marker,tail = lib.read_text().partition('(symbol "T4_')
    assert marker and tail
    prefix = prefix.partition('(symbol "IO1_')[0]
    sync(lib,prefix+a.library()+marker+tail,write)
    old = read(P/'Parts.csv')
    parts = [list(u.values()) for u in old if u['Sheet']!='HeadIO']
    pinref = []
    for item in a.items.values():
        parts.append(['HeadIO',item.ref,item.value,item.mpn,item.package,'HOLD',item.role,item.count])
        mapped = []
        for num,pname,net,mode in item.pin:
            target = ('NC' if net=='-' else net if net in a.globals else '/'+net
                      if net in PORTS else '/HeadIO/'+net)
            mapped.append(num+'='+target)
        pinref.append([item.ref,item.kind,' '.join(mapped),item.mpn,item.package,item.source])
    sync(P/'Parts.csv',rows(list(old[0]),parts),write)
    sync(P/'HeadPins.csv',rows('Ref Kind Pin_order MPN Package Source'.split(),pinref),write)


if __name__=='__main__':
    opt = argparse.ArgumentParser(description=__doc__)
    opt.add_argument('--write',action='store_true')
    update(opt.parse_args().write)
