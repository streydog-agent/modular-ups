"""I1 force, bias and interconnect design. Import only the pinned studies."""
from catalog import *
A='AUX_R';G='PGND';B='BUS_RET';H='HEAD_RET';V='HEAD_3V3';S='SAFE3'
def bulk(v,a,b):
    # Deliberately separate every charged section.
    part('C',str(v)+'u 25V',[a,b],{4700:'ECA1EHG472',2200:'ECA1EHG222'}[v],'NHG-A case and ripple study. Check lifecycle, effective ESR and alternate.','POS NEG',
         'https://industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/ABA0000C1215.pdf',2.7)
    res('10k',a,b,role='Unpowered decay only. No release by timer.')
    port('TP',[a,b],'Shrouded residual test pair')
def head():
    group('Collector','H03 and S01 / metered distribution')
    port('J106','SRC_SUM BUS_RET AUX12 AUX_R CANH CANL RUN_A_P RUN_A_N RUN_B_P RUN_B_N HEALTH_F_A HEALTH_R DOCK_F_A DOCK_R - -',
         'Cold blind mate. Harness owns housing, contacts and terminations.',
         numbers='P1 P2 P3 P4 S1 S2 S3 S4 S5 S6 S7 S8 S9 S10 S11 S12')
    fuse('F2101','SRC_SUM','SUM_HI','Bidirectional collector')
    for i,(a,b,name) in enumerate([('SUM_HI','BUS48','SUM'),('BUS48','LOAD_BUS','LOAD'),('RUN_SW','RUN_IN','AUX')]):
        small=i==2
        part('R2501' if small else 'R'+str(2101+i),'5m 4T' if small else '0.2m 4T',
             [a,name+'_EP',b,name+'_EN'],'WSK25125L000DEA' if small else '',
             'Force and element taps distinct. Verify terminal orientation and thermal fit.','I_P E_P I_N E_N',
             'https://www.vishay.com/docs/30108/wsk.pdf' if small else '')
        for side in 'PN':
            fuse('F',name+'_E'+side,name+'_K'+side,'Kelvin fuse at element. Verify amplifier series error')
    for i in range(2):
        fuse('F'+str(5201+i),'BUS48','BUS_'+'ST'[i],'Independent divider takeoff')
    for i,p in enumerate(['SRC_SUM SUM_HI BUS48 BUS_RET','LOAD_P LOAD_N INV48_P INV48_N','RUN_IN BUS_RET']):
        port('TP',p,'Separate fused, guarded test access needed, no common fixture return')
    for r,p in [('J2120','SUM_KN SUM_KP'),('J2121','LOAD_KN LOAD_KP'),('J2122','AUX_KN AUX_KP'),('J2104','BUS_S BUS_T'),('J2105','BUS_OK SUM_OK BUS_RET')]:
        port(r,p,'Supervisor solder lands')
    fuse('F2501','BUS48','RUN_F','48 V run converter including inrush')
    block('K2501','NO feed','RUN_F RUN_SW FEED_DRIVE FEED_MIRROR BUS_RET','Independent switched run feed and auxiliary mirror')
    block('K2101','2 NO poles','LOAD_BUS LOAD_P BUS_RET LOAD_N LOAD_DRIVE LOAD_P_FB LOAD_N_FB','Two force poles, separate mirror proofs')
    fuse('F2401','LOAD_P','INV_FEED','Inverter branch DC')
    block('K2401','Safety NO','INV_FEED INV_A OPEN_B CUT_B_FB','Independent second series DC disconnect')
    cut('INV_A','INV_B','CUT12_A',B,'FAST_A','FA')
    cut('INV_B','INV_C','CUT12_B',B,'FAST_B','FB')
    block('K2402','Precharge NO','INV_C INV_R INV_PRE_DRIVE INV_PRE_FB','Precharge remains downstream of both fast cuts')
    res('100R pulse','INV_R','INV48_P','R2401',role='Inverter only. Size from capacitance and continuous fault.')
    block('K2403','Main NO','INV_C INV48_P INV_MAIN_DRIVE INV_MAIN_FB','Positive open proof, interlock with K2402')
    part('W2401','Paired return','LOAD_N INV48_N','Harness','Harness owner counts conductor and two lug ends',kind='BOUNDARY')
    port('J401','INV48_P INV48_N','Interlocked covered DC pair')
    # Separate battery side and head returns. A/B gate rails must not share an unproved common cause.
    group('HeadBias','S05 / isolated normal and protected service feeds')
    port('J2500','RUN_IN BUS_RET AUX_R RUN12','Carrier separate wire lands J9001..J9004')
    group('Carrier','S05 / isolated quarter brick and open enable')
    part('U2501','iQE48017A120V-001-R','RUN_IN EN_Q_N BUS_RET AUX_R AUX_R - RUN12 RUN12','iQE48017A120V-001-R',
         'Negative logic. No remote sense leads. Both sense pins joined at power terminals.',
         'VIN_P EN_N VIN_N OUT_N SNS_N TRIM SNS_P OUT_P','https://www.emea.lambda.tdk.com/uk/KB/iqe-datasheet.pdf',89)
    omit('EN_Q_N',B,'Inhibit at negative logic control. Never bridge.','R2504')
    for i,net in enumerate(['RUN_IN',B,A,'RUN12']):
        port('J'+str(9001+i),[net],'S05 carrier wire land')
    group('HeadBias','S05 / isolated normal and protected service feeds')
    port('J2501','SERVICE_P SERVICE_N','Only separately authorized, floating, current-limited service fixture')
    fuse('F2503','SERVICE_P','SERVICE_F','Cold feed protection at origin')
    block('K2502','Cold service','SERVICE_F COLD12 SERVICE_N AUX_R COLD_MIRROR SERVICE_LOCK','Two-pole positively isolated start. No battery starter.')
    for tag in ('RUN','COLD'):
        # Single reverse-blocking element per path cannot guarantee isolation under a short.
        part('D','OR diode',[ 'AUX12',tag+'12'],'STPS20L45D','45 V Schottky, check heat, current, reverse leakage and voltage budget','K A',
             'https://www.st.com/resource/en/datasheet/stps20l45.pdf',1.65)
    block('U2502','Transfer guard','RUN12 COLD12 AUX12 AUX_R COLD_MIRROR FEED_MIRROR SERVICE_LOCK RUN_PROOF FEED_OK FEED_EN FEED_DRIVE HEAD_RET BUS_RET',
          'Independent monitored transfer, priority by cold-feed removal. Requires active current proof and isolated barrier.')
    fuse('F2502','AUX12','HEAD_F','Head branch')
    tee('HEAD_F','HOLD12',A,'750R 0.1%')
    for i in range(6):bulk(4700,'HOLD12',A)
    for out,ret in [('HEAD_5V',H),('RUN5_A','RUN_R_A'),('RUN5_B','RUN_R_B'),('BUS_5V',B)]:
        iso('HOLD12',A,out,ret)
    buck('HOLD12','CAN_HEAD',A)
    for j,n in [('J2204','HEAD_5V HEAD_RET'),('J2101','BUS_5V BUS_RET'),('J2209','CAN_HEAD CANH CANL AUX_R'),
                ('J2607','RUN5_A RUN_A_N RUN_A_P RUN_R_A'),('J2608','RUN5_B RUN_B_N RUN_B_P RUN_R_B')]:
        port(j,n,'Supervisor R0')
    fuse('F3801','HOLD12','CLK_F','S18')
    part('D3801','SS34','CLK_DC CLK_F','SS34','Clock reverse block','K A','https://www.vishay.com/docs/88751/ss32.pdf',.25)
    iso('CLK_DC',A,'CLK_RAW','CLK_R_ISO',5,'U3802')
    part('U3803','Switch','CLK_RAW CLK_R_ISO CLK_RAW CLK_FLT_N CLK_SET CLK5_ISO','TPS2553DBVR','Active high, clock current limit. Externally latch fault.',
         'IN GND EN FLT_N ILIM OUT',ti('tps2553'),.75)
    res('100k','CLK_SET','CLK_R_ISO');res('10k','CLK_FLT_N','CLK_RAW','R3802')
    cap('1u','CLK5_ISO','CLK_R_ISO');opto('CLK_FLT_N','CLK_R_ISO','CLK_LINE_OK',V,H,'1k')
    port('J3805','CLK5_ISO CLK_R_ISO','ClockHead protected floating input')
    port('J3801','CLK5_ISO CLK_A CLK_B CLK_R_ISO','ClockHead sidecar toward first station')
    port('J2205','HEAD_3V3 HEAD_RET CLK_RST','Supervisor to ClockHead J3804')
    port('J3804','HEAD_3V3 HEAD_RET CLK_RST','ClockHead logic input, pin 1 renamed CLK3_H')
    iso('HOLD12',A,'BR12',B,12)
    buck('BR12','BR5',B)
    iso('HOLD12',A,'MON_RAW','MON_RET',12)
    fuse('F','MON_RAW','MON_PLUS','J405 retained monitor only')
    port('J405','MON_PLUS MON_RET','Separate from J404 pairs and coil power')
def bank(pod=False):
    group('Pod' if pod else 'Bank','S11 / fourteen extra cells' if pod else 'S09 / six individual discharges','pod' if pod else 'head')
    v,g,n,k=('POD_BANK','POD_DOCK_N',3600,14) if pod else ('BUS48',B,2100,6)
    prefix='POD' if pod else 'BANK'
    for i in range(1,k+1):
        pos=prefix+str(i); fb=pos+'_FB';tag=str(n+10+i)
        fuse('F'+tag,v,pos,'Separate local can. Verify neighboring feed and each fault direction')
        part('C'+str(n+i),'6800u 80V',[pos,g],'LLS1K682MELB','Positive pin 1. Screen dimensions, drift and ripple.','POS NEG',
             'https://www.nichicon.co.jp/english/products/pdfs/e-lls.pdf',11)
        res('10M',pos,g,'R'+tag,role='Permanent bleed at can. Validate wet leakage and rated voltage.')
        res('1k 5W 1%',pos,pos+'_R','R'+str(n+30+i),role='Continuous replenishment requires thermal qualification')
        block('K'+tag,'NC dump',[pos+'_R',g,prefix+'_RUN',fb],'Independent deenergize-to-bleed path with mirrored auxiliary')
        port('TP',[pos,g,fb],'Guarded individual can voltage and physical mirror test')
    r='R3601' if pod else 'R2103'
    res('100R 50W 1%' if pod else '220R 25W 1%',v,prefix+'_D',r,role='Nominal 1% installed. HSA25220RJ 5% requires screening, excluded here.')
    res('1M',v,g,'R3602' if pod else 'R2104',role='Permanent local bleed, verify voltage rating')
    block('K3601' if pod else 'K2102','Main NC',[prefix+'_D',g,prefix+'_RUN',prefix+'_FB'],'Main discharge independent of can branches')
    block('U',prefix+' proof',[v,g,prefix+'_FB',prefix+'_CTRL',prefix+'_RUN',prefix+'_OK']+[prefix+str(i)+'_FB' for i in range(1,k+1)],
          'Monitor mirrors, NC release, direct voltages, lock and thermal. Must prove no missing can.')
    port('TP',[v,g,prefix+'_FB'],'Direct residual test before and after rebound interval')
    if pod:
        fuse('F3501','BUS48','POD_H','At head end')
        block('K3501','Guarded 2P','POD_H POD_DOCK_P BUS_RET POD_DOCK_N POD_KEY LINK_A LINK_B','Direct proof either side. No powered removal')
        port('J406','POD_DOCK_P POD_DOCK_N POD_AUX POD_RET POD_A_P POD_A_R POD_B_P POD_B_R','Separate expansion carrier only')
        fuse('F3601','POD_DOCK_P','POD_BANK','At pod end')
        block('U3501','Link monitor','HOLD12 AUX_R POD_AUX POD_RET POD_A_P POD_A_R POD_B_P POD_B_R POD_KEY LINK_A LINK_B POD_STATE',
              'Isolated query and independent trip receiver. Direct proofs, fuse monitoring, latch and fail-locked key.')
        block('U3601','Pod monitor','POD_AUX POD_RET POD_A_P POD_A_R POD_B_P POD_B_R POD_OK POD_CTRL POD_BANK POD_DOCK_N',
              'Isolated state response, trip transmitter, separate controller, temperature and custody.')
def brake():
    group('Brake','S01 / independent analog brake monitor')
    # Preserve the reference topology, map supply names and replace *only* the pickup divider.
    records=read('consolidation/controller/boundaries/Nodes.csv')
    for p in read('consolidation/controller/boundaries/Components.csv'):
        r=p['Ref']
        if not r[1:].isdigit() or not 5010<=int(r[1:])<=5023 or r.startswith('J'):continue
        a=[{'V5_BRAKE':'BR5','V12_BRAKE':'BR12'}.get(x['Net'],x['Net']) for x in records if x['Ref']==r]
        if r=='R5016':omit(*a,'Brake drive link remains absent',r);continue
        val={'R5010':'90k9 0.1%','R5011':'94k7 0.1%'}.get(r,p['Value'])
        if r.startswith('F'):fuse(r,*a,'Brake load or sense')
        elif r.startswith('R'):res(val,*a,r,role='Check 0.75 ohm pulse group I2t, response and cooling' if 'pulse' in val else 'I1 pickup network')
        elif r.startswith('C'):cap(val,*a,r)
        else:part(r,val,a,p['MPN'],p['Function'],url=p['Link'],cost=p['Estimate_USD'])
    port('TP','BR_REF BR_SENSE BR_OV BR_GATE BR_SW BUS_RET','Brake trigger differential acquisition')
    block('U','Brake proof','BR12 BR5 BUS_RET BR_REF BR_SENSE BR_SW BR_GATE BR_OV BRAKE_OK BRAKE_B_OK',
          'Independent gate, current, resistor continuity and rail checks with two isolated safe outputs')


def endcode():
    group('Loops','H03 / separate floating window channels')
    for idx,(a,ro,rc,rl,rh) in enumerate([('DOCK','1k93','7k50','221k','182k'),('HEALTH','1k00','4k02','143k','113k')]):
        g=a+'_R';v=a+'12';p=a+'5';f=a+'_F';t=a+'_S';n=5100+20*idx
        iso('HOLD12',A,v,g,12)
        buck(v,p,g)
        part('U'+str(n),'LT3092',[a+'_SET',a+'_O',v],'LT3092IST#PBF','SOT223 tab on OUT. Guard high impedance SET. Verify leakage and stability.',
             'SET OUT IN',adi('lt3092'),3.1)
        res('200k 0.1%',a+'_SET',f)
        res(ro+' 0.1%',a+'_O',f)
        res(rc+' 0.1%',a+'_O',a+'_T')
        block('K'+str(n),'Test NO',[a+'_T',f,a+'_TEST',H],'Floating challenge relay. Verify wetting, off leakage and missing operation.')
        if not idx:res('82k5 0.1%',f,g,role='Parallel burden to keep normal current above 1 mA')
        # 300k split above 100k. Scale open circuit safely with 12V excitation.
        res('150k 0.1%',f,a+'_MID');res('150k 0.1%',a+'_MID',t);res('100k 0.1%',t,g)
        res('2k2',p,a+'_REF')
        part('U','2V5',[a+'_REF',g,g],'LM4040A25IDBZR','Local precision reference','K A NC',ti('lm4040'),1.32)
        for z,r in [('LO',rl),('HI',rh)]:
            res(r+' 0.1%',a+'_REF',a+z);res('100k 0.1%',a+z,g)
        part('U'+str(n+1),'Window',[a+'L',a+'LO',t,g,a+'HI',t,a+'H',p],'TLV3202AIDGKR',
             'DC code monitor. Test both polarities of each leg.','OUT1 IN1N IN1P GND IN2P IN2N OUT2 VCC',ti('tlv3202'),1.8)
        cap('100n',p,g);window(p,g,v,a+'PG','250k 0.1%','320k 0.1%')
        and3(a+'L',a+'H',a+'PG',a+'_Y',p,g)
        opto(a+'_Y',g,a+'_OK',V,H,'750R')
        block('S',a+' pole A',[f,a+'_I'],'Independent actuated dry pole on head latch #1')
        block('S',a+' pole B',[a+'_I',f+'_A'],'Separate head latch #2. Prove opening before separation.')
        port('TP',[f,g,t,a+'LO',a+'HI',a+'_T'],'Guarded floating code test. No instrument ground.')
def panel():
    group('Panel','H03 / controls and positive cold proofs')
    for r in ('J2208','J2601','J3101','J3102','J3111','J3112','J2401'):
        port(r,[x['signal'] for x in read('studies/controller-architecture/Ports.csv') if x['reference']==r],'Supervisor R0')
    block('DS','OLED','HEAD_3V3 HEAD_RET UI_SCL UI_SDA','3V3 I2C lid display, current and lens fit open')
    for i in 'ABC':
        part('D','Indicator',['LED_'+i+'_PAD',H],'','Check fitted board resistors, luminosity and polarity','A K')
    for n in ['KEY_SEL','KEY_NEXT']:
        part('S','NO button',[n,H],'B3F-1000','Dry UI function only','C NO','https://components.omron.com/us-en/products/switches/B3F',.25)
    for i,t in enumerate(['RESET_REQ','START_REQ']):
        block('S'+str(2602+i),'NO manual',[V,t],'Two different manual controls with release and anti-tiedown supervision')
    part('S2601','Stop 2 NC','TEST_A STOP_A TEST_B STOP_B','XA1E-BV3U02R',
         'Positive-opening dual stop. Verify dry circuit wetting, travel and pull-up conditions.','NC1 RT1 NC2 RT2','https://us.idec.com/idec-us/en/USD/p/XA1E-BV3U02R',36)
    for sig in ['HOT_OK','LOCK_OK','KEY_OK','SEAT_OK','BLANK_A','BLANK_B']:
        block('S','Dry proof',[V,sig],'Positive closure only for proved '+sig,scope='compact' if sig.startswith('BLANK') else 'head')
    block('U','Profile interlock','HEAD_3V3 HEAD_RET BLANK_A BLANK_B POD_STATE SEAT_OK LOCK_OK ID1 ID2 PROFILE_OK BANK_OK BANK_CTRL',
          'Require 2 distinct blank proofs plus exact measured compact ID. Expansion uses different hardware population and pod evidence.')
    block('U','Test sequencer','HEAD_RET HEAD_5V DOCK_TEST HEALTH_TEST DOCK_OK HEALTH_OK RUN_FB_A RUN_FB_B WITNESS_A WITNESS_B',
          'External independent clock, lane tests, return pulse-width and contact count. Fail both witnesses on stale proof.')
def guardian():
    group('Guardian','S06 / external reset and pickup memory')
    for j,a in enumerate('AB'):
        ready='XFER_'+a; inv='READY_'+a;ok='CLEAR_'+a;pickup='PICK_'+a; safe='SAFE_'+a
        # Never infer transfer from command. Independent elements across each DC path.
        block('U','Lane '+a,[V,H,'STOP_'+a,'WITNESS_'+a,'EDM_'+a,'RUN_PROOF','CLK_LINE_OK','BRAKE_OK' if j==0 else 'BRAKE_B_OK',
             'BUS_OK','SUM_OK','TEMP_'+a,'VLINE_'+a,'POLES_'+a,'FIELD_OK_'+a,ready,inv,'KEY_OK','SEAT_OK','LOCK_OK','INV_PROOF','PROFILE_OK'],
             'RFQ independent timed pole, transfer and line guardian. Each XFER and READY must use separate energize-to-prove measurements and loss detection.')
        and3('FIELD_OK_'+a,'DOCK_OK','HEALTH_OK','BASE_'+a,V,H)
        and3(ready,inv,'BASE_'+a,ok,V,H)
        for node in [ready,inv,'FIELD_OK_'+a,'EDM_'+a]:res('10k',node,H)
        # This DFF samples independent open proof on physical reset. Start cannot set it.
        pickup_history(a,ok,'GUARD_'+a)
        latch('RESET_REQ','EDM_'+a,'GUARD_'+a,'ARM_'+a,V,H)
        latch('START_REQ','ARM_'+a,'GUARD_'+a,safe,V,H)
        # Separate physical pickup consent is required AFTER measured transfer.
        # Loss of readiness clears this hold directly, independently of the R0 mux.
        latch('CONSENT_'+a,safe,ok,pickup,V,H)
        and3('CUT_'+a,pickup,ok,'HP_'+a,V,H)
        and3('PERMIT_'+a,pickup,ok,'LP_'+a,V,H)
        block('S','Consent '+a,[V,'CONSENT_'+a],'Separate post-transfer manual consent edge. No automatic restart.')
        res('10k','CONSENT_'+a,H)
        # Selector is absent pending independent confirmation. No actual drive in this design.
        omit('HP_'+a,'HP_DRV_'+a,'No DC actuation')
        omit('LP_'+a,'LP_DRV_'+a,'No AC actuation')
        for tar in ('HP_DRV_','LP_DRV_'):res('10k',tar+a,H)
        iso('HOLD12',A,'CUT12_'+a,B,12)
        buck('CUT12_'+a,'CUT5_'+a,B)
        part('U','Isolated cut',[V,'HP_DRV_'+a,V,H,B,'FAST_'+a,'-','CUT5_'+a],
             'ISO7710FDR','F grade fails low when primary unavailable. Independent current feedback required.',
             'VCC1 IN VCC1 GND1 GND2 OUT NC VCC2',ti('iso7710'),2.15)
        res('10k','FAST_'+a,B)
        cap('100n',V,H);cap('100n','CUT5_'+a,B)
        res('470R','LP_DRV_'+a,'PER_LED_'+a)
        part('U','AC request',['PER_LED_'+a,H,'AC_PERMIT_'+a+'_R','AC_PERMIT_'+a+'_P'],'LTV-817S',
             'Secondary monitored excitation required, no interruption time credit.','A K E C','https://www.liteon.com/',.55)
        # Explicit second proof path holds even if a local R0 multiplexer stays high.
        block('U','Monitor '+a,[V,H,ok,'BASE_'+a,pickup,'CUT_'+a,'PERMIT_'+a,'FIELD_'+a,'POLES_'+a,'TEMP_'+a,'VLINE_'+a],
              'Latch independent discrepancy to FIELD. Include dual-pole open, weld, DC line and fast path current measurements.')
    block('U','S04 drive','FAST_A FAST_B BR12 BUS_RET LOAD_DRIVE OPEN_B INV_PRE_DRIVE INV_MAIN_DRIVE LOAD_P_FB LOAD_N_FB CUT_B_FB INV_PRE_FB INV_MAIN_FB INV_PRE INV_MAIN HEAD_RET INV_OK FEED_OK INV48_P INV48_N',
          'DC precharge residual and timer, two isolated commands, NO coil drivers and mirror feedback. No shared coil bypass.')
    block('U','Dump monitor','HEAD_RET DUMP_OFF BANK_CTRL BANK_RUN BR12 BUS_RET BANK_OK','Independent bank dump supervision. Retained hold must not feed release coils.')
def ac():
    group('Inverter','S04 and S08 / removable guarded appliance')
    for typ,model in [('compact','NTS-450-148US'),('pod','NTS-1700-148US')]:
        part('INV',model,'INV48_P INV48_N RC1 RC2 LINE_RAW_L LINE_RAW_N FG',model,'Factory US outlet captive inside dry protected bay.',
             'DC_P DC_N RC1 RC2 L N FG',mw('-'.join(model.split('-')[:2])),scope=typ)
    port('J402','RC1 RC2','Local operational inhibit at inverter')
    port('J403','NTS_RX NTS_TX NTS_RET','Expansion only. Compact has no assumed serial interface.')
    part('U','RS232 option','NTS_RX NTS_TX NTS_RET','DNP','Unqualified isolated expansion only',kind='DNP')
    port('J','CASE_FG PE_LOCAL','Open local protective earth and case bonding connection')
    block('K','RC short NC','RC1 RC2 MON_PLUS RC_RUN','Remote contact at inverter. Severed leads can request run.')
    p=[x['Net'] for x in read('l32/electrical/intended_nets.csv') if x['Ref']=='J404']
    port('J404',p,'12 separate isolated signal and return pairs')
    block('U','Head codec',p[4:]+' HEAD_3V3 HEAD_RET LIMIT_CMD LIMIT_ECHO INV_PROOF ID1 ID2'.split(),
          '10 independently isolated pairs including dual IDs and echo. Do not common the pair returns.')
    block('U','AC monitor',p+' MON_PLUS MON_RET LINE_RAW_L LINE_RAW_N SW_L SW_N OUT_L OUT_N IN_RTN AC_METER_OK FAST_PEAK K1_FB K2_FB K1_DO K2_DO RC_RUN'.split(),
          'Independent W, VA, crest, frequency and line monitors, local reset and hardware trip. Coil energy segregated from retained monitor supply.')
    block('U','Current limit','SW_L SW_N OUT_L AC_RET IN_RTN','Trip line and load independently, verify no backfeed or shock exposure')
    for j in (1,2):
        tag='K'+str(j)
        src=['LINE_RAW_L','LINE_RAW_N'] if j==1 else ['K1_L','K1_N']
        dst=['K1_L','K1_N'] if j==1 else ['SW_L','SW_N']
        for typ,model in [('compact','G7SA-3A1B DC12'),('pod','LC1D18JD')]:
            part('K',model,[src[0],dst[0],src[1],dst[1],tag+'_DO','COIL_R',tag+'_FB','FB_RET'+str(j)],model,
                 'Functional pole view. Verify force-guided contact assignment, AC-1 duty, shock, continuous coil and release timing.',
                 'L_IN L_OUT N_IN N_OUT COIL_P COIL_N NC_FB NC_R',
                 'https://components.omron.com/us-en/products/relays/G7SA' if typ=='compact' else 'https://www.se.com/us/en/product/LC1D18JD/',scope=typ)
    block('U','Coil supply','INV48_P INV48_N COIL_R K1_DO K2_DO FB_RET1 FB_RET2',
          'Local isolated switched coil power and independent safety cutouts. J405 is not a coil source.')
    block('J','Guarded outlet','OUT_L OUT_N FG','Single dry 120 V outlet. No earth switching. Local shock protection and bonding open.')
    block('U','FG bond','FG CASE_FG PE_LOCAL','Site-specific dedicated protective bond. No P2, P4, signal or shield tie.')


def inv(a,b,v=S,g=G):
    part('U','Invert',['-',a,g,b,v],'SN74LVC1G04DBVR','5 V tolerant. Trip output falls on high fault.','NC A GND Y VCC',ti('sn74lvc1g04'),.16)
    cap('100n',v,g)
def pickup_history(a,ok,armed):
    # Async set memory when picked. Only an independent cold reset edge clears history.
    q='PICK_'+a
    inv(q,q+'N',V,H)
    part('U','History',['COLD_'+a,H,'NEW_'+a,H,'-',V,q+'N',V],'SN74LVC1G74DCUR',
         'PRE dominates until pickup falls, valid clock captures zero. Inverted Q is new cycle.',
         'CLK D Q_N GND Q CLR_N PRE_N VCC',ti('sn74lvc1g74'),.35)
    cap('100n',V,H)
    part('U','OR',['NEW_'+a,ok,H,'KEEP_'+a,V],'SN74LVC1G32DBVR',
         'After first pickup readiness is mandatory. No automatic re-arm.','A B GND Y VCC',ti('sn74lvc1g32'),.2)
    cap('100n',V,H)
    and3('KEEP_'+a,'BASE_'+a,'TIEDOWN_'+a,armed,V,H)
    block('U','Release '+a,[V,H,'COLD_'+a,'TIEDOWN_'+a,'EDM_'+a,'RESET_REQ','START_REQ','CONSENT_'+a],
          'Separate cold service release and anti-tiedown timing. Cold pulse only after open, dead, prior releases. Refuse simultaneous edges.')
def station_bias():
    group('Tee','M08 / three independent protected tees','station')
    for i,(rail,lim) in enumerate([('TAP12','1k65 0.1%'),('OVA12','3k32 0.1%'),('OVB12','3k32 0.1%')]):
        fuse('F','AUX12',rail+'_F','P3 protected tee at takeoff')
        tee(rail+'_F',rail,A,lim)
        if i:bulk(2200,rail,A)
        else:
            for j in range(3):bulk(4700,rail,A)
    # 9 to 36 V, no minimum load. Negative logic intentionally held enabled for safety logic.
    part('U8107','12V retained','TAP12 AUX_R AUX_R PGND PGND - RET10 RET10','UWS-12/4.5-Q12N-C',
         'Positive and negative sense bonded only at output terminals. Fuse compatibility and startup open.',
         'VIN EN_N IN_R OUT_R SNS_N TRIM SNS_P VOUT','https://www.murata.com/-/media/webrenewal/products/power/datasheet/uws-q12.ashx',49)
    cap('10u','TAP12',A);cap('22u','RET10',G)
    buck('TAP12','CAN_5V',A)
    buck('RET10','SAFE5',G)
    part('U','3V3 safety','SAFE5 PGND SAFE5 - SAFE3','TPS7A2033PDBVR','Separate from local MCU logic supply. Check dissipation.',
         'IN GND EN NC OUT',ti('tps7a20'),.38)
    cap('1u','SAFE5',G);cap('1u',S,G)
    window(S,G,'RET10','RET_PG','253k 0.1%','316k 0.1%')
    for i,a in enumerate('AB'):
        v='OVP5_'+a
        iso('OV'+a+'12',A,v,G)
        window(S,G,v,'OVPG_'+a,'107k 0.1%','121k 0.1%')
        # An open OVP wire must fail high. Pull to the remote monitor's own live rail.
        res('4k7',v,'OVP_'+a);inv('OVP_'+a,'OVN_'+a)
        for j,n in enumerate([v,G,'OVP_'+a,'CLR_'+a+'_N']):port('J'+str(7801+i*10+j),[n],'Power R1')
    and3('RET_PG','OVPG_A','OVPG_B','RET_OK',S,G)
    for j,n in enumerate(['RET10',G,'HV_LOCAL','DUMP_D']):port('J'+str(7821+j),[n],'Power R1')
    for j,n in enumerate(['CAP_P',G,'CAP_P',G]):port('J'+str(7825+j),[n],'Power R1')
    block('K','CAP_P NC','CAP_P CAN_BLEED DISCHG_CTRL CAN_BLEED_FB','Independent side of R580, cannot depend on HV_LOCAL')
    res('10k 1W 1%','CAN_BLEED',G,role='C502 direct fail-safe branch')
    for i in [1,2]:
        res('3R 35W','HV_LOCAL','DUMP_D','RD780'+str(i),'PWR263S-35-3R00J','Power R1 independent dump pulse. Verify thermal stack, precise suffix and SOA.')
    for j,n in enumerate([A,'CANL','CANH','CAN_5V']):port('J'+str(7401+j),[n],'Control R1')
    for j,n in enumerate(['RET10',G,'RET10',G]):port('J'+str(7451+j),[n],'Control R1')
    port('J1801','CLK5_ISO CLK_A CLK_B CLK_R_ISO','Control R1 sidecar input')
    port('J1802','CLK5_ISO CLK_A CLK_B CLK_R_ISO','Control R1 sidecar output')
    port('TP','TAP12 OVA12 OVB12 AUX_R','Check local rails across both conductors')
def source_front():
    group('Front','M04 / independent port and precharge','station')
    port('J568','LV_FAST','Control R1')
    port('J','LEG_H','Power copper only. Requires guarded tap ECO. No unprotected access.')
    block('U','Diagnostics','SAFE3 PGND PULL_P PULL_N NO_TEST ZERO_A ZERO_B','Negative and positive voltage-lead tests, return verification and off-state injection veto')
    values={x['Ref']:x['Value'] for x in read('l32/electrical/Battery_L32-review.csv')}
    legacy('studies/input-protection/Proposed.csv','M04',values)
    port('J101','PORT_P PORT_N','To harness red fused and black force poles')
    for pol in 'PN':
        block('U','Zero channel',['PORT_'+pol,'PORT_S_'+pol,'CURRENT_'+pol,'RET10',G],
              'Both poles, independent bidirectional DC low range, no return over signal leads')
    block('K8101','K_PORT','PORT_S_P PORT_G_P PORT_S_N PORT_G_N PORT_REQ OPEN_P OPEN_N','Two poles with independent actual feedback')
    block('K','Backup 2P','PORT_G_P RAW_IN PORT_G_N PGND PORT2_REQ OPEN_P2 OPEN_N2','Secondary disconnect upstream of every battery tap')
    for ref,nets in [('R8400','RAW_IN POST_KP BAT_RAW POST_KN'),('R502','OUT_AN OUT_KP OUT_K OUT_KN')]:
        part(ref,'2m 4T',nets,'SH-LF-02','Counted mounted WSK25122L000DEA in housings/source/Parts.csv. Do not order twice.',
             'I2 E2 I1 E1',kind='BOUNDARY')
    for i,n in [(1202,'OUT_KN'),(1203,'OUT_KP'),(8401,'POST_KP'),(8402,'POST_KN')]:
        port('TP'+str(i),[n],'Control R1 Kelvin wire')
    for i,n in [(553,'OUT_AN'),(554,G),(560,'BOOST_IN'),(561,G)]:
        port('J'+str(i),[n],'Power R1' if i<560 else 'Control R1')
    omit('FRONT_HW','EN_FRONT','Failsafe front permission')
    block('U','Front sequencer','SAFE3 SAFE5 PGND PRE_REQ MAIN_REQ PRE_OK PRE_FAIL RELAY_CUT BLEED_REQ BLEED_VALID MAIN_FB PRE_FB FRONT_REQ FRONT_HW FRONT_OK EXT_OK RUN_B_OK INPUT_LOSS',
          'Hardware timing, precharge closure, failure latch and independent coil veto')
def legacy(path,sheet,values):
    nodes=defaultdict(list)
    for z in read(path):
        if z['Sheet']==sheet:nodes[z['Ref']].append(z)
    for r,rows in nodes.items():
        a=[{'V5':'SAFE5','V3V3':S,'AGND':G,'PROFILE_OK':'LOCAL_ID_OK','VDDA':S,'NC':'-','V10_AUX':'COIL12'}.get(x['Net'],x['Net']) for x in rows]
        names=[x['Function'].replace('+','P').replace('-','N') for x in rows]
        t=values[r]
        if r in ['NT301','U306','F401','J490','J390'] or r in ['R324','R325','R326','U314']:continue
        if r.startswith('TP'):port(r,a,'Guarded independent test points',names);continue
        if r=='JP401':omit(*a,'Converter force barrier',r);continue
        if r in ('Q401','Q402'):
            part(r,'100V N',[a[2],a[0],a[1]],'CSD19536KCS','TO220 package mapping replaces functional D/S/G','G D S',ti('csd19536kcs'),4)
        elif r=='U401':
            part(r,'Breaker',a,'LM74930QRGERQ1','RGE. Verify pad 25 RTN isolation, timer and fault behavior.',names,ti('lm74930-q1'),4.1)
        elif r=='U307':
            part(r,'CSA',a,'INA241A4IDDFR','Independent post-breaker signed current crosscheck. DDF pin map.',names,ti('ina241a'),2.8)
        elif sheet.startswith('M02') and r.startswith('U') and r[-1] in '12369':
            h=a[1] if r[-1]=='2' else ''
            if r[-1]=='1':part(r,'isoPower',a,'ISOW7741DFMR','ISOW7741 DFM. Keep jaw and station grounds apart.',names,ti('isow7741'),11.4)
            if r[-1]=='2':
                x,v,g,y,sv,sg=a
                part(r,'DRDY',[v,x,v,g,sg,y,'-',sv],'ISO7710DR','Fail high return. Check startup and open line.',
                     'VCC1 IN VCC1 GND1 GND2 OUT NC VCC2',ti('iso7710'),2.15)
                cap('100n',v,g);cap('100n',sv,sg)
            if r[-1]=='3':part(r,'ADC',a,'ADS1220IPWR','PW package. Internal reference, clock tied low.',names,ti('ads1220'),4.2)
            if r[-1]=='6':
                x,y,fb,v,g=a
                part(r,'NTC buffer',[y,g,x,fb,v],'TLV9001IDBVR','Gain one','OUT GND IN_P IN_N VCC',ti('tlv9001'),.42)
                cap('100n',v,g)
            if r[-1]=='9':part(r,'Temp OK',[a[0],a[1],a[3],a[2]],'LTV-817S','Check CTR at both rail corners','A K E C','https://www.liteon.com/',.55)
        elif r in ['U302','U303']:
            part(r,'Difference',[a[2],a[4],a[0],a[1],a[3]],'TLV9001IDBVR','Validate bias/offset versus calibration budget.','OUT GND IN_P IN_N VCC',ti('tlv9001'),.42)
            cap('100n',S,G)
        elif r=='R401':part(r,'1m 4T',a,'','At least 1W, <=50ppm/K. Verify element-only contacts.',names)
        elif r.startswith('R'):
            res('470R' if t=='LED limit TBD' else t,*a,r,role=t+' / verify rating and drift')
        elif r.startswith('FB'):part(r,'Ferrite',a,'BLM18AG601SN1D','Check current, ripple and startup. No inter-island ties.',cost=.10)
        elif r.startswith('C'):cap(t,*a,r)
        elif r.startswith('D'):part(r,'Clamp',a,'','Require individual low-leakage diode. Verify unpowered fault current.',names)
        else:block(r,t[:18],a,t,names)
def sensing():
    values={x['Ref']:x['Value'] for x in read('l32/electrical/Battery_L32-review.csv')}
    for j,pol in enumerate('PN'):
        group('Jaw'+pol,'M02'+pol+' / isolated clamp acquisition','jaw')
        legacy('l32/electrical/intended_nets.csv','M02'+pol,values)
        inp=['SCLK','DOUT','DIN','CS_N','DRDY','DIAG','PULSE']
        for i,s in enumerate([n+'_'+pol for n in inp]+[G]):
            port('J'+str(7501+10*j+i),[s],'Control R1')
        f=[n+'_'+pol for n in ['K','J','V','TH','TL']]
        port('J',['SEN_'+n for n in f],'H01 protected clamp pigtail. No excitation with contacts open')
        block('K','5 sense poles',['SEN_'+n for n in f]+f+['SEN_REQ','SEN_OPEN_'+pol],
              'Individually proved low EMF sense contacts, including thermistor return')
        block('U','Jaw timer',['TEMP_OK_'+pol,'DIAG_'+pol,'PULSE_'+pol,'FRESH_'+pol,S,G],
              'Separate hardware 50 to 60 ms frame timer and challenge response. Prove rising and falling edges.')
    group('Raw','M03 / profile, raw and auxiliary readback','station')
    legacy('l32/electrical/intended_nets.csv','M03',values)
    block('U','Isolated tee','TEE_P TEE_N VTEE_A SAFE3 PGND','Isolated tee measurement. Never return across K_R.')
    for j,n in enumerate(['VPOST_A_IN','VRAW_A_IN','VPROT_A','VLV_A','VHV_A','VBUS_A','T_AMB',G]):
        port('J'+str(7521+j),[n],'Control R1. Buffered low voltage only')


def station_guard():
    group('Station','M06 and M13 / direct inhibit and sticky history','station')
    for first,nodes in [(7601,'FAULT_N PORT_LOCKED SAFE_OFF MAIN_FB PRE_FB K_OUT_FB FRONT_OK PROOF_OK'),
                        (7611,'PERMIT FRONT_REQ EXT_OK RET_OK BRANCH_TRIP INPUT_LOSS BR_CLEAR PGND')]:
        for i,n in enumerate(nodes.split()):port('J'+str(first+i),[n],'Control R1')
    for i,n in [(8403,'PACK_PWM'),(8404,'POST_AVG'),(8405,'PACK_SET'),(1216,'PACK_OC'),(1304,'HARD_OK'),
                (1305,'CLK_OK'),(1309,'FAST_TRIP'),(1312,'FAST_PLUS'),(1351,'PWM_REQ'),(1207,'POWER_OK')]:
        port('TP'+str(i),[n],'Control R1. Probe needs dedicated wire/strain review.')
    for n in ('FAST_TRIP','PACK_OC','BRANCH_TRIP','INPUT_LOSS','FAST_PLUS','PRE_FAIL'):
        res('10k',S,n);inv(n,n+'_N')
    block('U','Settings proof','SAFE3 PGND PACK_PWM POST_AVG PACK_SET PACK_OC POST_KP POST_KN IBAT_FAST LOCAL_ID_OK PROFILE_LIM LOCAL_PROFILE PACK_VALID',
          'Independent physical profile, signed hardware setting, session, age and peak supervision. Never software-only.')
    and3('FRESH_P','FRESH_N','PACK_VALID','PROOF_OK',S,G)
    and3('FAST_TRIP_N','FAST_PLUS_N','BRANCH_TRIP_N','STOP_PASS',S,G)
    and3('PACK_OC_N','INPUT_LOSS_N','PRE_FAIL_N','SOURCE_PASS',S,G)
    for a in 'AB':
        node='CHAN_'+a
        block('U','Decoder '+a,['RUN_'+a+'_P','RUN_'+a+'_N',S,G,'RUN_'+a+'_OK','PLL_'+a],
              'Isolated differential receiver with independent high and low duration proof, local reference and watchdog')
        and3('RUN_'+a+'_OK','PLL_'+a,'OVN_'+a,node,S,G)
        and3('RET_OK','SOURCE_PASS',node,'ARM_PASS_'+a,S,G)
        and3('STOP_PASS','ARM_PASS_'+a,'CLOCK_WD_'+a,'LATCH_OK_'+a,S,G)
        latch('LOCAL_ARM_'+a,'TESTED_'+a,'LATCH_OK_'+a,'HELD_'+a,S,G)
        block('U','History '+a,[S,G,'CLK_OK','TESTED_'+a,'LOCAL_ARM_'+a,'CLOCK_WD_'+a,'FRESH_'+('P' if a=='A' else 'N'),'HELD_'+a,
               'ZERO_'+a,'PORT_LOCKED','POWER_OK','PORT_HEALTH','VETO_'+a],
               'External clock loss detector independent of PWM_REQ. Reset only under dead proof and manual release. Manual arm clocks tested state.')
    and3('HELD_A','VETO_A','PROOF_OK','ALLOW_A',S,G)
    and3('HELD_B','VETO_B','POWER_OK','ALLOW_B',S,G)
    and3('ALLOW_A','ALLOW_B','PATH_PROOF','EXT_OK',S,G)
    and3('ALLOW_A','EXT_OK','HARD_OK','PERMIT',S,G)
    omit('PERMIT','PWM_REQ','No PWM request from external consent')
    res('10k','PWM_REQ',G)
    and3('ZERO_A','ZERO_B','SAFE_OFF','ALL_DEAD',S,G)
    and3('ALL_DEAD','RESET_LOCAL','NO_TEST','RESET_SAFE',S,G)
    omit('RESET_SAFE','BR_CLEAR','No overcurrent latch reset request')
    res('10k','BR_CLEAR',G)
    for a in 'AB':
        # Guard open-drain clears behind their own physically absent link.
        part('Q','N-FET',['RESET_SAFE',G,'CLR_DRV_'+a],'BSS138W-7-F','Independent pull-down, positive control.','G S D',
             'https://www.diodes.com/assets/Datasheets/BSS138W.pdf',.12)
        omit('CLR_DRV_'+a,'CLR_'+a+'_N','No OVP latch reset')
    port('TP','LOCAL_ARM_A LOCAL_ARM_B ALL_DEAD RESET_SAFE SAFE3 PGND','Independent reset timing test')
def interrupters():
    group('Disconnect','M08 and M13 / both supplies and both poles','station')
    # Independent floating driver for the existing 10k Q_ISO gate. A charge pump alone cannot maintain it.
    iso('TAP12',A,'ISO12','ISO_SRC',12)
    part('U','Isolated driver',[S,'ISO_EN','VETO_ISO',G,'ISO12','ISO_H','ISO_L','ISO_SRC'],
         'UCC5350SBDR','Split drive. IN- level must be limited to VCC1. Gate drive changed from 10.5 V trial.','VCC1 IN_P IN_N GND1 VCC2 OUTH OUTL VEE2',ti('ucc5350'),3.6)
    # Dedicated 3V3 level, active high = veto. Clamp if a wire opens.
    level(S,'OVP_A','VETO_ISO',G)
    part('U','Input monitor','SAFE3 PGND OVPG_A OVPG_B VETO_ISO ISO_REQ PERMIT RET_OK','',
         'Check rail loss cross-inhibit, OFF independent of PWM, no level bypass')
    res('2R2','ISO_H','ISO_GATE');res('2R2','ISO_L','ISO_GATE')
    omit('ISO_REQ','ISO_EN','No gate command');res('10k','ISO_EN',G)
    cap('100n','ISO12','ISO_SRC');cap('1u','ISO12','ISO_SRC');cap('100n',S,G)
    port('J564','ISO_GATE','Control R1');port('J565','ISO_SRC','Control R1')
    # Branch positive and return have dedicated break devices. The tee side is on its own reference.
    cut('OUT_K','LOCAL_SW','RET10',G,'ALLOW_A','LOC')
    block('K501','Branch NO','LOCAL_SW OUT_F K_OUT_DRV K_OUT_FB','Physical opening evidence, no software substitute')
    fuse('F501','OUT_F','BUS_TAP','Source end')
    fuse('F1101','BUS_TAP','TEE_F','Tee end')
    iso('TAP12',A,'TEE12','TEE_N',12)
    buck('TEE12','TEE5','TEE_N')
    part('U','Tee permit',[S,'ALLOW_B',S,G,'TEE_N','TEE_REQ','-','TEE5'],'ISO7710FDR',
        'Backfeed forbidden on either pole','VCC1 IN VCC1 GND1 GND2 OUT NC VCC2',ti('iso7710'),2.15)
    cap('100n',S,G);cap('100n','TEE5','TEE_N')
    cut('TEE_F','TEE_P','TEE12','TEE_N','TEE_REQ','TAP')
    block('K','Return NO','PGND TEE_N RETURN_DRV RETURN_FB','Independent return break and pole witness')
    port('J104','BUS_TAP TEE_N','Branch terminals, force pair, both ends independently protected')
    block('U','Branch proof','TEE_P TEE_N BUS_TAP OUT_F LOCAL_SW OUT_K HV_LOCAL PGND SAFE3 K_OUT_DRV K_OUT_FB RETURN_DRV RETURN_FB PATH_PROOF ALLOW_B VETO_ISO',
          'Isolated, high impedance differentials. Signed currents, contact proof, independent stop, no alternate return.')
    block('K','DC local NC','HV_LOCAL LOCAL_BLEED DISCHG_CTRL DISCHG_FB','Fail-engaged switched discharge')
    res('10k 1W 1%','LOCAL_BLEED',G,role='HV_LOCAL can discharge, qualify continuous and replenished failure')
    for a in 'AB':
        block('U','Dead '+a,['PORT_S_P','PORT_S_N','LV_IN','LV_FAST','LEG_H','HV_LOCAL','BUS_TAP','TEE_P','TEE_N',G,'CURRENT_P','CURRENT_N','RET10','CAP_P','CAN_BLEED_FB',
             'ZERO_'+a,'LZ'+a+'VALID','NO_TEST','OPEN_P','OPEN_N','OPEN_P2','OPEN_N2','DISCHG_FB','RETURN_FB','SEN_OPEN_P','SEN_OPEN_N'],
             'Independently isolated actual voltage and current including separated returns, open stimulus checks, no inferred dead state.')
    block('U','Port guardian','SAFE3 PGND ZERO_A ZERO_B NO_TEST SAFE_OFF PORT_REQ PORT2_REQ PORT_LOCKED PORT_HEALTH FAULT_N SEN_REQ DISCHG_CTRL RESET_LOCAL LOCAL_PROFILE',
          'Hardware release inhibited. Separate empty, inspection and stopped proofs. No battery starter.')
    for i in 'AB':
        block('K','Healthy '+i,['HEALTH_IN' if i=='A' else 'HEALTH_M','HEALTH_M' if i=='A' else 'HEALTH_OUT','PORT_HEALTH','HEALTH_CTRL_'+i],
              'Independent energize-to-prove path, challenge and feedback. Establish containment before RUN.')
        block('U','Health '+i,['PORT_HEALTH','VETO_'+i,'HEALTH_CTRL_'+i,'SAFE3',G,'DOCK_LOCAL'],
              'Stop on local fault, require independently proved safe state, no active conversion needed for stopped health.')
    block('S','Dock NO','DOCK_IN DOCK_OUT DOCK_LOCAL','Independent passive seat and both latch proofs at both faces, fail before power movement')
    port('J','HEALTH_IN HEALTH_OUT DOCK_IN DOCK_OUT TEE_P TEE_N AUX12 AUX_R','Source upstream and downstream cavity assignment in Bindings')
def thermal():
    group('Cooling','M14 / branch protection and independent airflow','station')
    fuse('F1401','BAT_RAW','FAN_F','Protected and metered battery-local power downstream of K8101 and R8400')
    block('K','Bias cutoff','FAN_F FAN_SW PORT_HEALTH BIAS_OPEN','Independent fault cutoff of all post-fed loads')
    part('U','Local 12V','FAN_SW BIAS_ON_N PGND PGND PGND - COIL12 COIL12','UWS-12/4.5-Q12N-C',
         'Protected 10.4 to 31.5 V input. No tie of case metal across domains. Include no-load, stall and startup.',
         'VIN EN_N IN_R OUT_R SNS_N TRIM SNS_P VOUT','https://www.murata.com/-/media/webrenewal/products/power/datasheet/uws-q12.ashx',49)
    part('Q','Bias enable',['BIAS_ALLOW',G,'BIAS_ON_N'],'BSS138W-7-F','NO pull-down to allow local supply.','G S D',cost=.12)
    res('10k','BIAS_ALLOW',G)
    cap('10u','FAN_SW',G);cap('10u','COIL12',G)
    part('B1401','Fan','COIL12 PGND FAN_RPM FAN_PWM','9GA0412P6G001','Fan counted by cooling/housing owner. Verify lead order and speed feedback.',kind='BOUNDARY')
    for i,x in enumerate(['ROOF','COIL','K','CAN','AMB']):
        part('RT'+str(1401+i),'10k NTC',['RT_'+x,G],'','Insulated probes, independent trip path and lead proof')
    block('U','Flow proof','SAFE5 PGND AIRFLOW FLOW_TEST','Two flow positions and separate blockage tests')
    block('U','M14 fail stop','SAFE3 PGND LOCAL_PROFILE TAP_WINDOW RT_ROOF RT_COIL RT_K RT_CAN RT_AMB T_AMB COIL12 FAN_RPM FAN_PWM AIRFLOW FLOW_TEST BIAS_OPEN BIAS_ALLOW CLK_OK INPUT_LOSS START_OK RUN_WIN I_TRIP FAST_BUS_TRIP',
          'Positive cooling, ambient and thermal proof. INPUT_LOSS fails high. Separate tach and flow, no CPU-only protection.')
def system():
    head();bank();brake();endcode();panel();guardian();ac();ac_meter();bank(True)
    station_bias();source_front();sensing();station_guard();interrupters();thermal();residual();residual(True)


def ac_meter():
    group('Meter','S08 / simultaneous load meter, guarded mains side')
    # Captive AC apparatus only. AC_RET is the live ADC reference and never a signal return.
    buck('MON_PLUS','AUX5_AC','MON_RET')
    v='AC3';g='AC_RET'
    part('U','Measured rail','AUX5_AC MON_RET AUX5_AC MON_RET - MON_RET MON_RET MON_RET AC_RET AC_RET AC_RET AC_RET AC_RET AC3 AC_RET AC_RET',
         'UCC12050DVER','SEL grounded for 3.3 V. Safety insulation and current budget open.',
         'EN GNDP VINP SYNC SYNC_OK NC NC NC GNDS NC NC NC SEL VISO GNDS GNDS',ti('ucc12050'),5.5)
    for a,b in [('AUX5_AC','MON_RET'),(v,g)]:cap('10u',a,b);cap('100n',a,b)
    part('U','Meter ADC','AC3 AC_RET CH0P CH0N CH1N CH1P - - - - AC_RESET_N AC_CS_N AC_RDY_N AC_SCK AC_SDO AC_SDI AC_CLK AC_CAP AC_RET AC3',
         'ADS131M02IPWR','Simultaneous samples of signed V and current. Verify gain, group delay, phase and saturation.',
         'AVDD AGND AIN0P AIN0N AIN1N AIN1P NC NC NC NC RESET_N CS_N DRDY_N SCLK DOUT DIN CLKIN CAP DGND DVDD',ti('ads131m02'),5.8)
    cap('1u',v,g);cap('1u',v,g);cap('220n','AC_CAP',g)
    part('X','8.192 MHz',[v,g,'AC_CLK',v],'ASE-8.192MHZ-LC-T','External clock. Verify RF noise and startup.','OE GND OUT VDD',cost=1.4)
    cap('100n',v,g)
    # Meter current in the second pole. AC_RET remains hazardous even where a local neutral is expected.
    part('R','5m 4T','OUT_N AC_IS_P AC_RET AC_IS_N','','Signed current shunt. >=5 W, fused, rated insulation and fault duty.','I_P E_P I_N E_N')
    fuse('F','OUT_L','AC_VM','AC tap at takeoff. AC rated HRC, never substitute DC only.')
    P[next(reversed(P))].update(value='AC sense fuse',role='Protected line sensing, verify mains fuse and holder')
    for a,b in [('AC_VM','AC_MID1'),('AC_MID1','AC_MID2'),('AC_MID2','AC_MID3'),('AC_MID3','CH0P')]:
        res('249k HV',a,b,role='Surge-rated divider stack. Check working voltage and faults at each element.')
    res('4k99 0.1%','CH0P',g);res('4k99 0.1%','CH0N',g)
    res('100R','AC_IS_P','CH1P');res('100R','AC_IS_N','CH1N')
    cap('1n','CH0P','CH0N');cap('49n9','CH1P','CH1N')
    part('U','SPI isolator','AUX5_AC MON_RET ML_CS ML_CK ML_SDI ML_SDO AUX5_AC MON_RET AC_RET AC3 AC_SDO AC_SDI AC_SCK AC_CS_N AC_RET AC3',
         'ISO7741DWR','Return data on D. Defined supply-loss states required.',
         'VCC1 GND1 INA INB INC OUTD EN1 GND1 GND2 EN2 IND OUTC OUTB OUTA GND2 VCC2',ti('iso7741'),4.8)
    part('U','RDY and reset','AUX5_AC ML_RDY ML_RESET MON_RET AC_RET AC_RESET_N AC_RDY_N AC3','ISO7721DWVR',
         'Signal crossing. Verify power loss and delay before accepting frames.',
         'VCC1 OUTA INB GND1 GND2 OUTB INA VCC2',ti('iso7721'),2.5)
    for j in (1,2):
        cap('100n','AUX5_AC','MON_RET');cap('100n',v,g)
    block('U','Limiter engine','AUX5_AC MON_RET ML_RESET ML_RDY ML_CS ML_CK ML_SDI ML_SDO AC_METER_OK SEL_TEST SEL_READ SEL_FB',
          'Independent processing, CRC, reference, watchdog and line plausibility. No authority without direct fast hardware protection.')
    block('K','One-hot selector','SEL_TEST SEL_READ SEL_FB MON_RET','10 independent physical measured codes. No echo from command word.')
    block('U','Peak cutoff','OUT_L OUT_N AC_RET CH1P CH1N FAST_PEAK',
          'Direct independent AC crest interruption and range checks, isolated feedback to latch, no software dependency')


def residual(local=False):
    """Positive residual veto plus open-wire challenge. Signed proof remains independent."""
    pg='SourceZero' if local else 'HeadZero'
    group(pg,'M08 / local residual veto' if local else 'S09 / individual stored voltage veto','station' if local else 'head')
    g=G if local else B
    islands=['CAP_P','HV_LOCAL','LV_IN','LV_FAST'] if local else ['BANK'+str(j) for j in range(1,7)]+['BUS48','SUM_HI']
    for a in 'AB':
        v=('OVP5_' if local else 'CUT5_')+a
        prefix=('LZ' if local else 'HZ')+a
        ref=prefix+'REF';threshold=prefix+'TH'
        res('2k2',v,ref)
        part('U','2V5',[ref,g,g],'LM4040A25IDBZR','Independent per lane','K A NC',ti('lm4040'),1.32)
        res('137k 0.1%',ref,threshold);res('1k00 0.1%',threshold,g)
        for j,sig in enumerate(islands):
            code=prefix+str(j+1)
            # First resistor at source. Second conductor used for a separate challenge at that tap.
            res('499k 0.1%',sig,code+'M',role='Series burden at origin. Verify working voltage and protected positive stub.')
            res('499k 0.1%',code+'M',code+'S')
            res('68k1 0.1%',code+'S',g)
            # Disconnect bias before final service verification. A broken sense arm must trip at challenge.
            res('3M90 1%',prefix+'TEST',code+'M',role='Test only. Verify forced response above both thresholds and reverse feed.')
            if j%2==1:
                prev=prefix+str(j)
                part('U','Residual',[prev+'Q',prev+'S',threshold,g,threshold,code+'S',code+'Q',v],
                     'TLV3202AIDGKR','Positive voltage veto. Not a bipolar absence-of-voltage meter.',
                     'OUT1 IN1N IN1P GND IN2P IN2N OUT2 VCC',ti('tlv3202'),1.8)
                cap('100n',v,g)
        block('U','Proof scan '+a,[v,g,threshold,prefix+'TEST',prefix+'VALID']+[prefix+str(j+1)+'Q' for j in range(len(islands))],
              'Independent signed check, switched open-wire challenge and rail test. Test low, high and removed. Veto on contradiction.')
        if not local:
            block('U','Custody '+a,[prefix+'VALID',v,g,'POLES_'+a,'BANK_OK','EDM_'+a,V,H],
                  'Isolated dual head dead-state proof. Lock independent of reset and MCU, no automatic release.')
