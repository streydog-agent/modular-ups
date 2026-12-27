"""AC1. Generate the inverter variant, connector and instrument schematic.

One optocoupler per driver remains on Guardian. The sources and sinks below
are BOTH on the head. A shared source is a deviation from full pair isolation.
The NC contacts are a run request. They never switch an AC conductor.
"""
from collections import defaultdict
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
EL = HERE.parent
IF = EL/'interfaces'
PRO = IF/'Inverter'
sys.path.insert(0, str(EL/'head'))
from capture import Item, Sheet, uid, pins, rows, read, sync  # noqa: E402

TI = 'https://www.ti.com/lit/ds/symlink/'
MW = 'https://www.meanwell.com/Upload/PDF/NTS-'
SFS = 'https://media.masterelectronics.com/productfiles/mf-ar/mech_eng_sfs.pdf'
PMOS = 'https://www.onsemi.com/pdf/datasheet/bss84-d.pdf'
NMOS = 'https://www.diodes.com/assets/Datasheets/2N7002K.pdf'
PANEL = 'AC_PERMIT_A AC_PERMIT_B AC_K_FB1 AC_K_FB2 AC_PROOF LIMIT_OK VARIANT_ID CONTACTOR_ID LIMIT_CMD LIMIT_ECHO DEAD_OUTPUT AC_RESET'.split()
PAIR = [sig+'_'+pol for sig in PANEL for pol in ('P','R')]
MAP = {
    'OEM 450':(210,130,55), 'Pod':(400,184,70), 'SFS2':(40,13,24),
    'LC1D':(45,86,100), '0603':(1.7,0.95,1), '1206':(3.4,1.8,1.2), '0805':(2.2,1.45,1.4),
    'SOT23':(3.1,3,1.3), 'SOT23-5':(3.1,3,1.5), 'SC70-6':(2.3,2.5,1.2),
    'SMC':(8.2,6.4,2.7), 'TOLL':(11.88,10.58,2.4), 'TO247':(21,16.5,5.7), 'VSSOP-8':(3.3,4.9,1.1), 'TSSOP20':(6.6,6.6,1.2), 'VSSOP8':(3.2,5.2,1.2),
    'electrode':(6,4,.2), 'lever':(14,6,8), 'bond':(20,10,10), 'JST':(8,10,8),
    'VQFN24':(4.2,4.2,1.1), 'QFN10':(2.2,2.2,1), 'Opto':(7.6,10.2,4.8), 'head codec':(22.2,18.45,4.1), 'legacy':(40,30,16),
    'interface':(0,0,0), 'SO8':(5,6.3,1.8),
}
KIT = 'compact'
HEAD = 'head'
POD = 'pod'


def build():
    a = Sheet('Inverter','Inverter','/'+uid('Inverter'),
              '450 W OEM outlet / cold dock and observation trial','AC1',paper='A0')
    meta = {}

    def add(x,y,ref,val,mpn,pk,role,names,nets,typ='',src='',kind='BUY',scope=KIT,location='AC',
            ids=(),price='',w=14):
        n = 0 if kind in ('ALIAS','PORT','DNP') else 1
        i = Item(ref,val,mpn,pk,role,pins(names,nets,ids=ids),src,
                 kind=='DNP',kind,n,typ)
        a.part(x,y,i,width=w)
        meta[ref] = (scope,location,price)

    def port(x,y,ref,short,role,names,nets,scope=HEAD,location='AC',kind='PORT',w=14):
        add(x,y,ref,short,'interface','interface',role,names,nets,kind=kind,
            scope=scope,location=location,w=w)

    def alias(x,y,ref,val,nets,where):
        port(x,y,ref,val,where,['P'+str(i+1) for i in range(len(nets.split()))],nets,
             location=where,kind='ALIAS')

    def r(x,y,num,val,p,n,reason,location='AC',mpn=None,pk='0603'):
        add(x,y,'R'+str(num),val,mpn or 'RC0603FR-07'+val+'L',pk,reason,'1 2',p+' '+n,
            'R',location=location,kind='RFQ' if (mpn or '').startswith('RFQ-') else 'BUY')

    def c(x,y,num,val,mpn,p,n,reason,pk='0603',location='AC'):
        add(x,y,'C'+str(num),val,mpn,pk,reason,'1 2',p+' '+n,'C',location=location)

    def bypass(x,y,num,supply='FIELD_3V3',g='MON_RET',location='AC'):
        c(x,y,num,'100n','GRM188R71H104KA93D',supply,g,'Local HF bypass',location=location)

    a.band(17,17,798,'01    COMPACT   /   unmodified protected receptacle     •     single admitted plug behind dry shutter     •     no AC on dock')
    a.text(17,28,'Cold service only. Dock, latch and verify plug restraint BEFORE applying any DC. A broken J402 wire can start the load during precharge.',2.1,True)
    add(70,60,'INV90001','NTS-450-148GFCI','NTS-450-148GFCI','OEM 450',
        'Unmodified. 120 V 60 Hz DIP 1,2 ON, 3,4 OFF. Verify exact order, ground and face.',
        'DC+ DC- RC1 RC2 L N FG','INV48_P INV48_N RC1 RC2 OEM_L OEM_N FG',
        src=MW+'450/NTS-450-SPEC.PDF',price='165.37')
    port(166,55,'J90002','OEM face only','Integral factory GFCI face. Zero added copper. Blank second outlet.',
         'L N FG','OEM_L OEM_N FG',KIT)
    port(166,86,'J90001','Site bond','No switched PE. Resolve bond and neutral under exact installation.',
         'CASE PE','CASE_FG PE_LOCAL')
    add(270,55,'U90072','Frame stud','RFQ-BOND','bond','PE first and last. Do not connect signal, P2 or P4.',
        'OEM CASE PE','FG CASE_FG PE_LOCAL',kind='RFQ',scope=HEAD)
    port(270,86,'J402','XHP-2','Local remote. SXH-001T terminals. Fit both NO-POWER shorts at inlet.',
         'RC1 RC2','RC1 RC2',KIT)
    alias(69,91,'X98701','Collector J401','INV48_P INV48_N','Boundary only')
    a.text(325,45,'Short BOTH channels in parallel at the connector.',1.8,True)
    a.text(325,54,'RC open = RUN. Never use as a protective stop.')
    a.text(325,65,'K1 and K2 monitor the RC armatures only.')
    a.text(325,74,'The factory L and N have no external contacts.')
    a.text(325,85,'No monitored AC separation. No dead proof.',1.9,True,'158 42 31')
    port(538,61,'J404','12 dedicated pairs','P1/P2 switched on both poles. Isolated transfer of data, no RC or AC return.',
         ['P'+str(i+1) for i in range(24)],PAIR,KIT,'Dock',w=12)
    add(681,60,'U90068','Supervised decoder','RFQ-U','head codec',
        'Ten pair interfaces. Distinct floating stimuli. Challenge IDs and mirrors. No assertion with either proof open.',
        ['P'+str(i) for i in range(5,25)]+['3V3','GND','CMD','ECHO','INV_OK','ID1','ID2','FIELD','LIMIT','DEAD','MIRROR'],
        PAIR[4:]+'HEAD_3V3 HEAD_RET LIMIT_CMD LIMIT_ECHO INV_PROOF ID1 ID2 FIELD_RX LIMIT_RX DEAD_RX COIL_FB'.split(),
        'ISO',kind='RFQ',location='Head')
    alias(790,48,'X98702','Supervisor','HEAD_3V3 HEAD_RET LIMIT_CMD LIMIT_ECHO INV_PROOF ID1 ID2 FIELD_RX LIMIT_RX DEAD_RX COIL_FB','Decoder boundary')
    a.text(748,74,'11/12 and 21/22 open on cartridge.',1.5,True,'158 42 31')
    a.text(748,82,'No limiter or dead permissive.',1.5,True,'158 42 31')
    a.text(748,90,'Refuse all positive commands.',1.5,True,'158 42 31')

    a.band(17,108,798,'02    RC   /   interrupted source and return on HEAD     •     J404 through dock     •     guided NC shunts on CARTRIDGE')
    for k,side in enumerate(('A','B')):
        y = 149+82*k
        idx = k+1
        coil = 'AC_PERMIT_'+side
        fb = 'AC_K_FB'+str(idx)
        p,n = coil+'_P',coil+'_R'
        gp,gn='RC_OPTO_'+side+'_C','RC_OPTO_'+side+'_E'
        pos = 'RC_FUSED_'+side
        supply = 'COIL12_SW'
        tail = 'COIL_RTN_'+side
        alias(66,y-3,'X9870'+str(idx+2),'Guardian U'+str(90045+18*k),gp+' '+gn,'Existing LTV-817S collector then emitter')
        alias(66,y+18,'X9870'+str(idx+4),'U94007 / return',supply+' '+tail,'U94007.4. Separate returns to U94008.2')
        add(159,y-18,'F'+str(98701+k),'125mA fast','0467.125NRHF','0603',
            'Source fuse trial. Check cold R, hot pickup, reverse feed, interruption and I²t.',
            '1 2',supply+' '+pos,'F',location='Head')
        r(159,y,'9870'+str(1+2*k),'10K',pos,gp,'Default high gate','Head')
        r(159,y+18,'9870'+str(2+2*k),'10K',gn,tail,'Default low gate','Head')
        add(252,y-12,'Q'+str(98701+2*k),'BSS84-G','BSS84-G','SOT23','High-side pole. Body diode toward fused feed.',
            'G S D',gp+' '+pos+' '+p,src=PMOS,location='Head')
        add(252,y+15,'Q'+str(98702+2*k),'2N7002K-7','2N7002K-7','SOT23','Low-side pole. Body diode out from return.',
            'G S D',gn+' '+tail+' '+n,src=NMOS,location='Head')
        add(363,y-1,'D'+str(98701+k),'SMCJ15CA','SMCJ15CA-E3/57T','SMC',
            'Bidirectional clamp right at coil. Verify energy, release, temperature and dock transients.',
            '1 2',p+' '+n,src='https://www.vishay.com/docs/88394/smcj.pdf')
        nc,no='NC_'+side,'NO_'+side
        add(472,y,'K'+str(90002+2*k),'SFS2-DC12V','SFS2-DC12V','SFS2',
            'RC inhibit only. Pins 3/4 and 5/6 NC, 7/8 and 9/10 NO. No mains.',
            'A+ A- NC NC NC NC NO NO NO NO',[p,n,'RC1','RC2',fb+'_P',nc,fb+'_P',no,'-','-'],
            'ISO',SFS,price='15.08')
        r(579,y-11,98705+2*k,'2K21',nc,fb+'_R','Released NC code')
        r(579,y+11,98706+2*k,'1K',no,fb+'_R','Pulled NO code')
    r(714,136,98709,'3K32','VARIANT_ID_P','VARIANT_ID_R','OEM-450 keyed ID, require selected challenge')
    r(714,157,98710,'6K81','CONTACTOR_ID_P','CONTACTOR_ID_R','Incompatible with strict AC switching. Forced rejection.')
    add(716,188,'S98701','Reset','RFQ-NO','lever','Dry local manual reset. Cannot clear active trip.',
        '1 2','AC_RESET_P MAN_RST','NO',kind='RFQ')
    r(716,209,98711,'1K5','MAN_RST','AC_RESET_R','Reset loop current code')
    a.text(650,229,'Dry RC contacts and isolated command optos.',1.7)
    a.text(650,239,'Both energized drivers ultimately share SYS12.',1.7)
    a.text(650,249,'Do not credit galvanic isolation from A to B.',1.7,True,'158 42 31')
    a.text(19,267,'Each switched output uses a dedicated return wire. No borrowed P2, monitor, frame or data terminal. Mated-only excitation. Verify contact wetting and mirror challenge.',1.9)

    a.band(17,279,798,'03    FIELD PROBES   /   no conductive tap     •     registered plug and insulated collar required     •     observation only')
    add(69,314,'U98701','TPS22919DCKR','TPS22919DCKR','SC70-6',
        'Head-side post-transfer guarded monitor feed. No switched coil load permitted.',
        'IN GND ON NC QOD OUT','HEAD_3V3 HEAD_RET OBS_EN - MON_RAW MON_RAW',src=TI+'tps22919.pdf',location='Head')
    r(69,343,98712,'47K','OBS_EN','HEAD_RET','Hold disabled at boot','Head')
    c(69,365,98701,'1u','GRM21BR71E105KA99L','HEAD_3V3','HEAD_RET','Switch input','0805','Head')
    alias(69,392,'X98707','F90007 / J405','OBS_EN MON_RAW MON_PLUS MON_RET','Head enable and guarded monitor pair')
    a.text(18,414,'Rear interconnect changed to 3V3.',1.6,True)
    a.text(18,422,'Never mate with old 12 V dock.',1.6,True,'158 42 31')
    for k,s in enumerate(('L','N')):
        y=306+62*k
        i = 'E_'+s
        out='EF_'+s
        add(162,y,'E'+str(98701+k),'6 x 4 insulated','RFQ-ELECTRODE','electrode',
            'Insulated plate outside plug. No safety credit from field absence.',
            'S',i,kind='RFQ')
        r(166,y+18,98713+k,'1G',i,out,'Clean, guarded high Z feedback',
          mpn='RFQ-1G',pk='1206')
        c(166,y+36,98702+k,'20p C0G','C0603C200J5GACTU',i,out,'Charge feedback')
        add(361,y,'U'+str(98704+k),'DRV5055A1QDBZR','DRV5055A1QDBZR','SOT23',
            'Current field probe at registered plug. Validate alignment and external cancellation.',
            'VCC OUT GND','FIELD_3V3 H_'+s+' MON_RET',src=TI+'drv5055.pdf')
        bypass(361,y+22,98706+k)
        r(457,y,98717+k,'47R','EF_'+s,'AIN_V'+('P' if k==0 else 'N'),'Symmetric ADC isolation')
        r(457,y+19,98719+k,'47R','H_'+s,'AIN_I'+('P' if k==0 else 'N'),'Symmetric ADC isolation')
    r(262,303,98715,'10K','FIELD_3V3','E_BIAS','Midpoint upper')
    r(262,322,98716,'10K','E_BIAS','MON_RET','Midpoint lower')
    c(262,341,98704,'1u','GRM21BR71E105KA99L','E_BIAS','MON_RET','Midpoint bypass','0805')
    add(263,373,'U98703','OPA2320AIDGKR','OPA2320AIDGKR','VSSOP8','Twin inverting charge receivers.',
        'OUTA INA- INA+ V- INB+ INB- OUTB V+','EF_L E_L E_BIAS MON_RET E_BIAS E_N EF_N FIELD_3V3',
        src=TI+'opa320.pdf')
    bypass(263,401,98705)
    for x,j,letter in [(361,8,'V'),(457,9,'I')]:
        c(x,414,98700+j,'1n C0G','C0603C102J5GACTU','AIN_'+letter+'P','AIN_'+letter+'N','Differential ADC filter')
    add(557,338,'U98706','ADS131M02IPWR','ADS131M02IPWR','TSSOP20','Simultaneous V/I capture. Check internal reference and CRC.',
        'AVDD AGND 0+ 0- 1- 1+ NC NC NC NC RESET CS DRDY SCLK DOUT DIN CLKIN CAP DGND DVDD',
        'FIELD_3V3 MON_RET AIN_VP AIN_VN AIN_IN AIN_IP - - - - OBS_RST_N OBS_CS_N OBS_RDY_N OBS_SCK OBS_DO OBS_DI OBS_CLK OBS_CAP MON_RET FIELD_3V3',
        src=TI+'ads131m02.pdf')
    for y,ref in [(379,98710),(398,98711)]:
        c(557,y,ref,'1u','GRM21BR71E105KA99L','FIELD_3V3','MON_RET','ADS131M02 supply local','0805')
    c(557,416,98712,'220n','GRM188R71H224KA88D','OBS_CAP','MON_RET','ADC internal regulator bypass')
    add(700,336,'U90069','ATTINY1627-MUR','ATTINY1627-MUR','VQFN24',
        'Local observer. CLKOUT from divided 16 MHz. SPI mode 1. No grant output or serial control of RC.',
        'PA2 PA3 GND VDD PA4 PA5 PA6 PA7 PB7 PB6 PB5 PB4 PB3 PB2 PB1 PB0 PC0 PC1 PC2 PC3 PC4 PC5 UPDI PA1 EP',
        'OBS_DO OBS_SCK MON_RET FIELD_3V3 OBS_CS_N OBS_RDY_N OBS_RST_N CMD_N - - OBS_CLK - - FIELD_LED DRAIN_B_EN ECHO_LED - - - - - - - OBS_DI MON_RET',
        src='https://ww1.microchip.com/downloads/aemDocuments/documents/MCU08/ProductDocuments/DataSheets/ATtiny1624-26-27-DataSheet-DS40002234B.pdf')
    bypass(771,372,98715)
    c(691,375,98713,'4u7','GRM21BR71A475KA73L','FIELD_3V3','MON_RET','Cartridge input bulk','0805')
    r(691,395,98721,'10K','FIELD_3V3','MON_RET','Open J405 local decay')
    a.text(622,413,'Cancellation, insertion or alignment faults can hide a LIVE outlet.',1.8,True,'158 42 31')
    a.text(622,422,'Prove absent voltage independently before cold service. No LED proof.',1.7)

    a.band(17,441,798,'04    EXCLUDED   /   expansion pod study only     •     no shared receptacle, key or power allocation')
    add(71,480,'INV90002','NTS-1700-148US','NTS-1700-148US','Pod',
        'Expansion-only appliance. Strict AC external protection remains open.',
        'DC+ DC- RC1 RC2 L N FG','POD13_DC_P POD13_DC_N POD13_RC1 POD13_RC2 POD13_L POD13_N POD13_FG',
        src=MW+'1700/NTS-1700-SPEC.PDF',scope=POD,location='Pod')
    for k in range(2):
        l,n = (('POD13_L','POD13_N'),('POD13_KL','POD13_KN'))[k]
        q,t = (('POD13_KL','POD13_KN'),('POD13_SWL','POD13_SWN'))[k]
        add(180+110*k,480,'K'+str(90003+2*k),'LC1D18JD','LC1D18JD','LC1D',
            'Pod functional view only. Resolve exact poles, coil, trip and readback.',
            'L1 L2 N1 N2 A+ A- FB1 FB2',[l,q,n,t,'POD13_K'+str(k+1),'POD13_RET','POD13_FB'+str(k+1),'POD13_R'+str(k+1)],
            src='https://www.se.com/us/en/product/LC1D18JD/',scope=POD,location='Pod')
    add(410,480,'U90071','Old supply / OMIT','RFQ-U','legacy',
        'Base register only. Retired by Assembly overlay. Never part of AC1 compact.',
        'P N RTN K1 K2 R1 R2','POD13_DC_P POD13_DC_N POD13_RET POD13_K1 POD13_K2 POD13_R1 POD13_R2',
        kind='RFQ',scope=HEAD,location='Omit')
    port(523,468,'J403','Expansion only','Isolated RS232 on expansion if verified. No compact serial connection.',
         'RX TX REF','NTS_RX NTS_TX NTS_RET',POD,'Pod')
    add(523,500,'U90067','DNP','DNP','interface','Never a compact authority.',
        'RX TX REF','NTS_RX NTS_TX NTS_RET',kind='DNP',scope=POD,location='Pod')
    alias(628,479,'X98708','Pod boundary','POD13_RC1 POD13_RC2 POD13_FG POD13_SWL POD13_SWN POD13_FB1 POD13_FB2','Expansion only')
    a.text(698,465,'Strict AC contacts still required by §42.',1.8,True)
    a.text(698,475,'No AC1 waiver has been granted.',1.8)
    a.text(698,485,'0 J     •     no build or energized work',1.8,True,'158 42 31')
    a.text(17,515,'OBSERVE    /    HEAD ONLY',1.9,True,'11 99 104')
    alias(73,540,'X98709','U91000 / U92009 / U94005','XFER_OK METER_OK MON_OK','Post-transfer only')
    add(170,539,'U98702','SN74LVC1G11DCKR','SN74LVC1G11DCKR','SC70-6',
        'Post-transfer observation remains requested during an AC trip. No control power via data.',
        'A GND B Y VCC C','XFER_OK HEAD_RET METER_OK OBS_EN HEAD_3V3 MON_OK',
        src=TI+'sn74lvc1g11.pdf',location='Head')
    for j,signal in enumerate(('XFER_OK','METER_OK','MON_OK')):
        r(257+77*j,538,98722+j,'47K',signal,'HEAD_RET','Assert only with active source','Head')
    bypass(486,538,98714,'HEAD_3V3','HEAD_RET','Head')
    a.text(544,536,'3V3 guarded, key incompatible with I1.',1.8,True)
    a.text(544,544,'A dark monitor means assume live.',1.8,True,'158 42 31')
    a.text(18,559,'AC1 scope     /     U90071 is an old base-register exception. Apply the compact population overlay. X987xx repeat off-page terminals and add no components.',2)
    a.text(18,569,'DC conductors     /     Collector K2401, Q90001–04, K2402 precharge and K2403 main remain upstream. Depleting DC never certifies the AC side dead.',2)
    a.text(18,579,'Safety review     /     see electronics/dock for the fail-closed profile test, energy bounds, charging sequence, connector coding and exact supplier conditions.',2)

    a.band(832,17,330,'05    PROTECTED OBSERVER   /   keyed AC1 cartridge')
    a.text(833,29,'J405 alternate geometry. Legacy 12 V faces insulated. Never hot plug.',1.9,True)
    a.text(833,39,'Monitor power may vanish. Mechanical retention must survive a dark monitor.',1.8)
    add(890,77,'U98707','TPS259470LRPWR','TPS259470LRPWR','QFN10',
        'Independent voltage window and reverse block. Reject the wrong supply. Prove pulse response.',
        'EN OVLO AUX FLT IN OUT DVDT GND ILM ITIMER',
        'FIELD_UV FIELD_OV - - MON_PLUS FIELD_3V3 FIELD_DV MON_RET FIELD_ILIM -',
        src=TI+'tps25947.pdf')
    for j,(tag,top) in enumerate([('UV','14K7'),('OV','18K7')]):
        net='FIELD_'+tag
        r(998,62+j*31,98725+2*j,top,'MON_PLUS',net,'Input window 0.1% ratio',
          mpn='RT0603BRD07'+top+'L')
        r(1104,62+j*31,98726+2*j,'10K',net,'MON_RET','Input window 0.1% ratio',
          mpn='RT0603BRD0710KL')
    r(889,118,98729,'6K65','FIELD_ILIM','MON_RET','0.5 A nominal secondary limit only')
    c(998,118,98716,'1n C0G','C0603C102J5GACTU','FIELD_DV','MON_RET','Meter turn-on slew')
    c(1104,118,98717,'1u','GRM21BR71E105KA99L','MON_PLUS','MON_RET','Input surge study','0805')
    r(889,141,98730,'10K','MON_PLUS','MON_RET','Upstream discharge')
    r(998,141,98731,'10K','OBS_CS_N','FIELD_3V3','Hold ADC deselected')
    r(1104,141,98732,'10K','OBS_RST_N','MON_RET','Hold ADC reset until initialized')
    a.text(833,161,'TPS259470 alone cannot certify a wrong-live mate. Require the missing-position barrier,',1.8)
    a.text(833,170,'hard key, independent window tests, backfeed check and both control IDs before applying DC.',1.8)
    a.band(832,188,330,'06    OPTICAL LOOPS   /   supervised zero setting only')
    for j,(code,signal) in enumerate([('AC_PROOF','FIELD_LED'),('LIMIT_ECHO','ECHO_LED')]):
        y=219+j*60
        plus='OBS_L'+str(j)
        r(889,y,98733+2*j,'270R','FIELD_3V3',plus,'LED current screen')
        add(1001,y,'U'+str(98708+j),'LTV-817S','LTV-817S','Opto',
            'Open-collector response to separate head challenge. Verify CTR and propagation.',
            'A K E C',[plus,signal,code+'_R',code+'_P'],'ISO',src='https://www.liteon.com/')
        r(1103,y,98734+2*j,'47K',signal,'FIELD_3V3','Default off at high impedance')
        a.text(835,y+21,code+'     /     active low drive from the field observer, floating collector at the head.',1.8)
    add(890,337,'U98710','LTV-817S','LTV-817S','Opto','Isolated zero-only challenge. No DC command authority.',
        'A K E C','LIMIT_CMD_P LIMIT_CMD_R MON_RET CMD_N','ISO',src='https://www.liteon.com/')
    r(997,337,98737,'10K','FIELD_3V3','CMD_N','Command defaults inactive')
    a.text(834,367,'Pulse timing, CTR, freshness, edge direction, two ID windows and exact wire order require',1.8)
    a.text(834,376,'independent tests. No static word, healthy processor or apparent missing line proves dead.',1.8)
    a.text(835,399,'AC1 is an observer. The field ends of J404 pins 11, 12, 21 and 22 are sealed open.',1.97,True,'158 42 31')
    a.text(835,412,'Mechanical and electrical isolation may still be required under §42 after any #19 review.',1.87,True)

    a.band(832,442,330,'07    DOCK DRAIN   /   two independent NC paths at J401')
    a.text(833,457,'The field MCU cannot hold both drains open. Each resistor must survive full replenishment.',1.8)
    a.text(833,469,'Series contacts A and B on DC do not imply immediate outlet extinction.',1.8)
    add(889,500,'U98711','SN74LVC1G123DCUR','SN74LVC1G123DCUR','VSSOP-8',
        'Falling edge challenge. Validate timing, static states and boot. Hardware timeout independent of MCU.',
        'A B CLR GND Q C RC VCC','CMD_N FIELD_3V3 FIELD_3V3 MON_RET DRAIN_A_EN DRAIN_C DRAIN_RC FIELD_3V3',
        src=TI+'sn74lvc1g123.pdf')
    r(993,491,98738,'100K','FIELD_3V3','DRAIN_RC','Monostable timing')
    c(993,512,98718,'100n','GRM188R71H104KA93D','DRAIN_C','DRAIN_RC','Monostable timing')
    bypass(1104,491,98719)
    r(1104,512,98739,'47K','DRAIN_B_EN','MON_RET','Drain B closed without intentional MCU assertion')
    for j,side in enumerate(('A','B')):
        d='DRAIN_'+side
        y=553+j*57
        r(885,y,98740+j,'270R',d+'_EN',d+'_LED','PhotoMOS LED current')
        add(997,y,'U'+str(98712+j),'AQY410EHAX','AQY410EHAX','Opto',
            'Form B PhotoMOS closed with LED off. Prove independent discharge and open during full precharge.',
            'A K OUT OUT',d+'_LED MON_RET INV48_N '+d+'_R','ISO',
            'https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8522/semi_eng_ge1b_aqy41_e.pdf',
            location='DC',price='3.59')
        r(1104,y,98742+j,'910R','INV48_P',d+'_R','Guarded hot case and independent path',
          'DC',mpn='LTO100F910R0FTE3',pk='TO247')
        a.text(834,y+23,
               'A     /     challenge edge timeout. Ill-defined start is not a close proof.' if not j else
               'B     /     valid frames and fresh challenge required. HOLD build never releases B.',1.8)
    a.text(833,659,'Independent series interruption is ahead of both precharge and main. Bleeders remain on',1.8)
    a.text(833,670,'the inverter side of the blind mate and must tolerate one switch stuck. Prove no live cord.',1.8)
    a.text(833,690,'No unguarded reset, no grid connection, no pass-through and no direct electrical tap.',2,True)
    a.text(833,711,'HOLD   /   0 J',3,True,'158 42 31')

    a.band(17,598,798,'08    HEAD DC   /   replace Collector Q90001 through Q90004 with two independent back-to-back banks')
    a.text(17,612,'F2401 → K2401 → INV_A → bank A → INV_B → bank B → INV_C → precharge or bypass → INV48_P. Common sources. Tab is drain. Do not fit old devices.',1.9)
    for j in range(8):
        x=63+99*j
        gate='F'+('A' if j<4 else 'B')
        source=gate+'SS'
        drain=('INV_A','INV_B','INV_B','INV_C')[j//2]
        pin=gate+'_G'+str(j%4+1)
        add(x,645,'Q'+str(98705+j),'IPT015N10N5','IPT015N10N5ATMA1','TOLL',
            'Tab terminal 9. Gates separately damped. Verify hot sharing, driver headroom and bidirectional SOA.',
            'G S S S S S S S TAB',[pin]+[source]*7+[drain],
            src='https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipt015n10n5-datasheet-en.pdf',
            location='Head',price='6.67')
        r(x,673,98744+j,'2R2',gate+'G',pin,'Local gate damping, pulse rating open','Head')
    for j,d in enumerate(('A','B')):
        g='F'+d
        alias(74+352*j,708,'X987'+str(10+j),'Collector U9000'+str(1+j),g+'G '+g+'SS '+g+'BST','Gate pump and common source')
        c(173+352*j,709,98720+j,'2u2','GRM31CR71E225KA88L',g+'BST',g+'SS','Additional bootstrap. Require effective combined C.','1206','Head')
    alias(718,707,'X98712','Collector protected cut','INV_A INV_B INV_C','Positive feed downstream of K2401')
    a.text(17,744,'No gate permission links fitted. Static charge pump capacity, bias-loss duration, transient suppressor energy, reverse polarity, selectivity, break duties and thermal tests remain open.',1.91)
    a.text(17,758,'X987xx terminal aliases reference the existing Collector and SharedHead channels. Head switches remain on the pack side of the removable J401 pair. No hot extraction.',1.91)
    a.text(17,777,'Assembly overlay required. Keep both normally open DC cuts and the independent hard shutdown. A commanded decline is not a substitute for short-circuit protection.',2,True)
    return a,meta


def native(a,write):
    sync(PRO/'Inverter.kicad_sch',a.schematic(root=True),write)
    lib='(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")\n'+a.library()+')\n'
    sync(PRO/'Inverter.kicad_sym',lib,write)
    config=json.loads((PRO/'Inverter.kicad_pro').read_text(encoding='utf-8'))
    config['sheets']=[[uid('Inverter'),'Inverter']]
    sync(PRO/'Inverter.kicad_pro',json.dumps(config,indent=2)+'\n',write)
    # U90045 and U90063 remain on the HEAD. Their collectors never source a coil.
    page=IF/'Guardian/Guardian.kicad_sch'
    txt=page.read_text(encoding='utf-8')
    for side in ('A','B'):
        for old,new in [('P','C'),('R','E')]:
            txt=txt.replace('AC_PERMIT_'+side+'_'+old,'RC_OPTO_'+side+'_'+new)
    sync(page,txt,write)


def tables(a,meta,write):
    def load(file):
        return read(IF/(file+'.csv'))

    def emit(file,records):
        cols=list(records[0])
        sync(IF/(file+'.csv'),rows(cols,([r[c] for c in cols] for r in records)),write)

    def fields(file,records):
        keys=list(load(file)[0])
        return [dict(zip(keys,record,strict=True)) for record in records]

    def replace(file,key,records):
        before=load(file)
        new=[]
        inserted=False
        for r in before:
            if r[key]=='Inverter' and r.get('Ref','')!='INT9708':
                if not inserted:
                    new.extend(fields(file,records))
                    inserted=True
                continue
            new.append(r)
        assert inserted
        return new

    records=[]
    components=[]
    envelopes=[]
    terminals=[]
    handoff=[]
    install=[]
    for ref,i in a.items.items():
        scope,loc,price=meta[ref]
        if i.kind=='ALIAS':
            continue
        n=int(i.count and scope!=POD)
        pod=int(i.count and scope!=KIT)
        hold='HOLD'
        components.append([ref,'Inverter',i.mpn,i.value+' / '+i.role,n,pod,0,0,price,i.source,hold,i.kind])
        x,y,z=MAP[i.package]
        shape='external' if ref.startswith('INV') else ('estimate' if i.count else 'excluded')
        size=round(x*y*z/1000,6)
        envelopes.append([ref,'Inverter',i.kind,i.mpn,i.package,shape,x,y,z,size,n,pod,0,i.role,hold])
        place=0 if loc=='Omit' else n
        install.append([ref,loc,scope,i.kind,i.mpn,i.package,place,x,y,z,price,i.role,'HOLD'])
        for num,name,net,_ in i.pin:
            terminals.append(['Inverter',ref,num,name,net,scope,i.kind,hold])
            if i.kind=='PORT':
                handoff.append([ref+'.'+num,'Inverter','internal',net,i.role,
                                'AC1 / '+loc,hold])
    sync(HERE/'Hardware.csv',rows('Ref Location Scope Kind MPN Package Install L_mm W_mm H_mm Price_each_USD Function Status'.split(),install),write)
    parts=replace('Parts','Assembly',components)
    env=replace('Envelopes','Assembly',envelopes)
    rawpins=replace('Pins','Assembly',terminals)
    for r in rawpins:
        if r['Ref'] in ('U90045','U90063') and r['Pin'] in ('3','4'):
            side='A' if r['Ref']=='U90045' else 'B'
            r['Net']='RC_OPTO_'+side+('_C' if r['Pin']=='4' else '_E')
    emit('Parts',parts)
    emit('Pins',rawpins)
    emit('Envelopes',env)
    emit('Handoff',replace('Handoff','Partition',handoff))
    # Reconstruct the endpoints of the affected partitions from their pins,
    # retaining original ordering and cross-sheet classifications elsewhere.
    old={r['Signal']:r for r in load('Signals')}
    nets=defaultdict(list)
    for r in rawpins:
        if r['Net']!='-':
            nets[r['Net']].append(r['Ref']+'.'+r['Pin'])
    affected={r['Net'] for r in rawpins if r['Assembly']=='Inverter'}
    affected.add('INV_PRE_MID')
    sig=[]
    for net in sorted(set(nets)|set(old)):
        if net in affected:
            sig.append(dict(Signal=net,Local_scope='head',Pin_count=len(nets[net]),
                            Endpoints=' '.join(nets[net]),Connection='LOCAL_NET'))
        elif net in old:
            if net not in nets:
                continue
            # A removed I1-only endpoint may have been the last Inverter user
            # of a surviving interface. Never retain the vanished endpoint.
            orig=old[net]
            keep=set(nets[net])
            gone={'K90001','K90002','K90003','K90004','K90005','U90068','U90069',
                  'U90070','U90071','J90002','INV90001','INV90002'}
            endpoints=[e for e in orig['Endpoints'].split() if e.split('.')[0] not in gone or e in keep]
            if endpoints!=orig['Endpoints'].split():
                orig.update(Pin_count=len(endpoints),Endpoints=' '.join(endpoints))
            sig.append(orig)
    emit('Signals',sig)
    # A listed symbol can have explicit no-connect pins. Count wired nodes only.
    emit('Audit',replace('Audit','Page',[
        ['Inverter',len(a.items),sum(t[2]!='-' for i in a.items.values() for t in i.pin),0,'MATCH','HOLD']]))
    pcs=[r for r in parts if r['Assembly']=='Inverter']
    def count(key,filter_fn=lambda item:True):
        return sum(int(r[key]) for r in pcs if filter_fn(r))
    emit('Assemblies',replace('Assemblies','ID',[[
        'Inverter','S04 and S08 / AC1 integral GFCI trial','head',
        count('Compact_qty'),count('Expansion_qty'),0,0,
        count('Compact_qty',lambda r:r['Kind']=='RFQ'),
        count('Compact_qty',lambda r:not r['Estimate_USD']),
        'Base incl U90071. Apply compact overlay. See electronics/dock.','HOLD']]))
    boxes=[r for r in env if r['Assembly']=='Inverter' and int(r['Compact_qty'])]
    def volume(geom,rfq=False):
        return sum(float(r['Unit_box_cm3']) for r in boxes if r['Geometry']==geom and (not rfq or r['Kind']=='RFQ'))
    vol=volume('estimate')
    emit('PartitionFit',replace('PartitionFit','Assembly',[[
        'Inverter','compact head or appliance',0.0,round(vol,3),round(volume('estimate',True),3),
        0.0,0.0,volume('external'),round(vol*.35,3),round(vol*1.35,3),1,'HOLD']]))


def generate(write=False):
    a,meta=build()
    native(a,write)
    tables(a,meta,write)
    return a,meta


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true',help='Regenerate schematic and interface registers')
    args=parser.parse_args()
    a,meta=generate(args.write)
    print('AC1:',len(a.items),'symbols including off-page aliases. HOLD.')
