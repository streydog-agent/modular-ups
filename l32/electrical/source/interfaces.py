"""L3.2 interface sheets and mating tables. No physical pinout is inferred for the dock."""
from pathlib import Path
import csv

OUT = Path(__file__).resolve().parents[1] / 'fixtures'
POLES = ('P','N')
TAPS = ('K','J','V','TH','TL')
DOCK = dict(zip(['P'+str(i) for i in range(1,5)] + ['S'+str(i) for i in range(1,13)],
                'SRC_SUM BUS_RET AUX12 AUX_R CANH CANL RUN_A_P RUN_A_N RUN_B_P RUN_B_N HEALTH_F HEALTH_R DOCK_F DOCK_R NC NC'.split()))
AC = 'AC_PERMIT_A AC_PERMIT_B AC_K_FB1 AC_K_FB2 AC_PROOF LIMIT_OK VARIANT_ID CONTACTOR_ID LIMIT_CMD LIMIT_ECHO DEAD_OUTPUT AC_RESET'.split()
WT = {'K':'Sense jaw / 2 x 4.99k', 'J':'Force jaw upstream / 2 x 4.99k',
      'V':'Sense jaw / 2 x 10.0k', 'TH':'Insulated bead high / 4.99k', 'TL':'Insulated bead return / 4.99k'}
DZONE = ['main DC','main DC','safety AUX','safety AUX','CAN / AUX_R','CAN / AUX_R',
         'isolated RUN A','isolated RUN A','isolated RUN B','isolated RUN B','floating HEALTH','floating HEALTH',
         'floating DOCK','floating DOCK','reserved','reserved']

def keyed(names, nets):
    return {str(i):(k,n) for i,(k,n) in enumerate(zip(names,nets,strict=True),1)}

def dockpins(j):
    # Distinguish forward loop segments and loaded power runs even in the single-module drawing.
    pins = {}
    for p,fn in DOCK.items():
        n = fn
        if fn=='NC' or (j=='J107' and p not in ('S1','S2','S7','S8','S9','S10')):
            n = None
        elif p in ('S7','S9'):
            n = fn+('_A' if j in ('J106','J105A') else '_B')
        elif p.startswith('P'):
            n = fn+('_B' if j=='J105B' else '')
        pins[p]=(fn,n)
    return pins

def terminal(new):
    s = new('H01','Kelvin terminal harness','Two single-post clamps. Keep force and sense jaws insulated off-post. Protect all taps in the pod.')
    for side,part,base in [('P','BU-111-2',100),('N','BU-111-0',120)]:
        p = '_'+side
        s.group('Positive jaw / red' if side=='P' else 'Negative jaw / black')
        fn = 'JAW'+p
        sn = 'SENSE'+p
        s.part('X'+str(base+1),part,keyed(['FORCE','SENSE'],[fn,sn]),status='SELECTED')
        s.note('Separate metals. One post closes the measurement path.')
        for i,lead in enumerate(TAPS[:3]):
            n=lead+p
            v='10.0k 0.5W' if lead=='V' else '4.99k 0.5W'
            s.two('R'+str(base+1+2*i),v, fn if lead=='J' else sn, n+'_MID')
            s.two('R'+str(base+2+2*i),v,n+'_MID',n+'_PORT')
        s.note('Tap J at force metal before cable, crimp and any fuse.')
        s.note('Twist K with J. Route V leads together from split.')
    s.group('Insulated bead circuits')
    for i,side in enumerate(POLES):
        p='_'+side
        s.part('RT'+str(101+i),'NTCLE413E2103F106A',keyed(['TH','TL'],['BTH'+p,'BTL'+p]),status='SELECTED')
        for k,lead in enumerate(('TH','TL')):
            s.two('R'+str(141+2*i+k),'4.99k 0.1% 0.5W','B'+lead+p,lead+p+'_PORT')
        s.note(f'Jaw {side}  /  10k at 25 C. Keep both leads off all metal.')
    s.note('Twist TH with TL. Leave hinge slack and protect the exit.')
    s.note('Bond to sensing jaw. Verify fit through 25 mm jaw travel.')
    s.group('Shrouded module end')
    s.two('F101','F_SRC / DC TBD','JAW_P','PORT_P')
    # Electrical wire, explicit because the force tap is ahead of the cable.
    s.part('W101','Black force lead','JAW_N PORT_N')
    s.part('J101','Force / key F',keyed(['P','N'],['PORT_P','PORT_N']))
    for i,side in enumerate(POLES):
        s.part('J'+str(102+i),'Signal / key '+side,keyed(TAPS,[k+'_'+side+'_PORT' for k in TAPS]))
    s.note('F101 belongs at the red jaw. DC breaking duty open.')
    s.note('Force lead seed 12 AWG, 1 m max per pole. Verify fit.')
    s.note('M08 interrupts both poles and every signal separately.')
    s.note('V01 / inspect grip, isolation, strain relief and polarity.')

def trunk(new):
    s=new('H02','Through bus and protected tees','One module per housing. Permanent paired conductors carry trunk current outside the converter PCB.')
    s.group('A / head side')
    s.part('J1051','J105A / plug',dockpins('J105A'))
    s.note('C10-781650-1000. All P and S labels are aliases.')
    for k,(n,m) in enumerate([('SRC_SUM','TEE_P'),('BUS_RET','TEE_N'),('TEE_P','SRC_SUM_B'),('TEE_N','BUS_RET_B'),('AUX12','AUX12_B'),('AUX_R','AUX_R_B')]):
        s.part('W'+str(1101+k),'Paired Cu / 25 mm2 seed',keyed(['A','B'],[n,m]))
    s.note('Auxiliary tee at A end. No bypass through signal returns.')
    s.note('Use paired insulated junctions. P1 and P2 remain live.')
    s.group('Local branch / J104')
    s.part('J104','Internal branch',keyed(['TAP','PGND'],['BUS_TAP','PGND']))
    s.two('F1101','PV-10A10F / tee hold','BUS_TAP','TEE_P')
    s.part('W1107','Dedicated return','PGND TEE_N')
    s.part('U1101','Tee and branch monitors','TEE_P TEE_N BUS_TAP PGND HV_LOCAL V5 TAP_OK TAP_TRIP')
    s.part('U1102','Crimp window monitors','DOCK_A_P DOCK_A_N DOCK_B_P DOCK_B_N V5 PGND HOT_SEAM')
    for k,p in enumerate(('A_P','A_N','B_P','B_N')):
        s.part('RT'+str(1101+k),'Crimp '+p+' / insulated',keyed(['SENSE','RET'],['DOCK_'+p,'PGND']))
    s.note('TAP_OK follows state windows. Fast loss trips locally.')
    s.note('F_TAP limits bank feed. M05 protects the source end.')
    s.group('B / cap side')
    s.part('J1052','J105B / receptacle',dockpins('J105B'))
    s.note('C10-781651-1000. S11 and S12 always vacant.')
    s.part('K1101','Healthy contact 1','HEALTH_F_A HEALTH_1 HEALTH_DRV_1 FB_H1')
    s.part('K1102','Healthy contact 2','HEALTH_1 HEALTH_2 HEALTH_DRV_2 FB_H2')
    for k,nets in enumerate(('DOCK_F_A DOCK_MID HEALTH_2 HEALTH_MID LATCH_1','DOCK_MID DOCK_F_B HEALTH_MID HEALTH_F_B LATCH_2')):
        s.part('S'+str(1101+k),'Draw latch '+str(k+1),keyed(['A1','A2','B1','B2','PROOF'],nets.split()))
    s.note('A contacts on DOCK. B contacts on HEALTH.')
    s.note('Separate seat proof. Open before seal unload.')
    s.group('Monitored containment')
    s.part('S1103','Independent seat proof','SEAT_B V5')
    s.part('U1103','Seat and lock monitor','SEAT_B LATCH_1 LATCH_2 V5 PGND DOCK_LOCAL_OK')
    s.part('U1104','Positive healthy drives','LOCAL_HEALTH FAULT_N PORT_HEALTH DOCK_LOCAL_OK CAN_BAD HOT_SEAM TAP_TRIP V5 PGND FB_H1 FB_H2 HEALTH_DRV_1 HEALTH_DRV_2 BLEED_VALID START_PROOF')
    s.part('TP1101','Shrouded tee pair','TEE_P TEE_N')
    s.part('TP1102','Shrouded branch pair','BUS_TAP PGND')
    s.note('HEALTH needs all bleeds proved open, even if empty.')
    s.note('Both series returns pass directly to the head.')
    s.note('No CAN termination on M01. Test every contact alone.')
    s.note('Open P1/P2 can leave a local island. See sec. 51.')

    s=new('H03','Head outlet and end proof','Head only. Dual latch contacts precede the first converter. Keep returns separate.')
    s.group('J106 / right face')
    s.part('J106','Head receptacle',dockpins('J106'))
    s.note('B geometry. Lock and seat before any start request.')
    s.group('CAN / one end only')
    s.two('R1201','120R','CANH','CANL')
    s.part('TP1201','Isolated CAN pads','CANH CANL AUX_R')
    s.note('Total passive bus near 60 ohms with H04 present.')
    s.group('Two opposing latches')
    for k,nets in enumerate(('DOCK_F DOCK_HMID HEALTH_F HEALTH_HMID HD_LATCH_1','DOCK_HMID DOCK_F_A HEALTH_HMID HEALTH_F_A HD_LATCH_2')):
        s.part('S'+str(1201+k),'Head draw latch '+str(k+1),keyed(['A1','A2','B1','B2','PROOF'],nets.split()))
    s.part('S1203','Head seat sensor','HEAD_SEAT HEAD_SAFE')
    s.part('U1201','Head lock proof','HEAD_SAFE HEAD_RET HEAD_SEAT HD_LATCH_1 HD_LATCH_2 HEAD_LOCK')
    s.note('Manual service lock stays captive with any feed live.')
    s.group('Head crimp monitors')
    s.part('RT1201','Insulated J106 P1','HEAD_P_TEMP HEAD_RET')
    s.part('RT1202','Insulated J106 P2','HEAD_N_TEMP HEAD_RET')
    s.part('U1202','Raw thermal cutoff','HEAD_SAFE HEAD_RET HEAD_P_TEMP HEAD_N_TEMP HEAD_HOT')
    s.note('Derate total downstream current. Latch on uncertainty.')

    s=new('H04','Coded operating cap','Passive plug. Blank storage covers omit all codes. Remove only with the entire chain isolated and discharged.')
    s.group('J107 / left face')
    s.part('J107','Cap plug / no power',dockpins('J107'))
    s.note('P1 to P4 insulated wells. No RUN jumpers or earth.')
    s.note('Only S1, S2 and S7 through S10 are terminated.')
    s.group('Far-end termination')
    s.two('R1301','120R','CANH','CANL')
    s.part('TP1301','Isolated CAN pads','CANH CANL')
    s.note('Keep test stubs short. End-only termination.')
    s.group('HEALTH / isolation')
    s.two('R1302','2.20k 1%','HEALTH_F_B','HEALTH_R')
    s.note('S06 drives 2 mA. Expect 4.40 V nominal.')
    s.note('Bench window 4.1 to 4.7 V pending error budget.')
    s.group('DOCK / passive')
    s.two('R1303','3.32k 1%','DOCK_F_B','DOCK_R')
    s.note('S06 drives 1 mA. Expect 3.32 V nominal.')
    s.note('Bench window 3.1 to 3.55 V pending error budget.')
    s.note('Codes do not prove power continuity or roster.')

def port(new):
    s=new('M08','Port isolation and starter','Interface model. Guard stays locked on lost proof. Starter disabled pending key and source qualification.')
    s.group('Both force leads')
    for i,p in enumerate(POLES):
        s.part('U'+str(8101+i),'DC low range '+p,keyed(['POST','LOAD','I','BIAS','RET'],['PORT_'+p,'PORT_S_'+p,'I_PORT_'+p,'SAFE_12V','PGND']))
    s.part('K8101','K_PORT / 2 NO',keyed(['P_IN','P_OUT','N_IN','N_OUT','COIL','FB_P','FB_N'],
            'PORT_S_P BAT_RAW PORT_S_N PGND PORT_REQ OPEN_P OPEN_N'.split()))
    s.part('U8103','Local bias cutoff','BAT_RAW PGND BIAS_REQ BIAS_OPEN V10_AUX IB_LOCAL')
    s.note('NO contacts. Starter current included before split.')
    s.note('Measure both total currents before and after opening.')
    s.note('Target absolute value plus error <=10 mA for 200 ms.')
    s.group('K_SEN / all ten leads')
    for i,p in enumerate(POLES):
        taps=[t+'_'+p for t in TAPS]
        s.part('K'+str(8102+i),'K_SEN bank '+p,keyed([t+'_IN' for t in TAPS]+['COIL']+[t+'_OUT' for t in TAPS]+['PROOF'],
               [t+'_PORT' for t in taps]+['SEN_REQ']+taps+['SEN_OPEN_'+p]))
    s.part('U8104','All-pole proof','SEN_OPEN_P SEN_OPEN_N SAFE_12V PGND SEN_PROOF')
    s.note('Prove all channels independently. No shared returns.')
    s.note('Symbols represent contact banks. Verify welded paths.')
    s.group('Starter / normally open')
    s.two('F8101','Starter fuse','PORT_S_P','START_F')
    s.part('K8104','K_START / 2 NO',keyed(['P_IN','P_OUT','N_IN','N_OUT','COIL','FB_P','FB_N'],
           'START_F START_IN_P PORT_S_N START_IN_N START_REQ START_FB_P START_FB_N'.split()))
    s.part('U8105','Starter ISO and OR','START_IN_P START_IN_N START_KILL START_FB_P START_FB_N START_SENSE AUX12 AUX_R')
    s.part('S8101','Guarded START / HOLD','START_KEY KEY_LOCK')
    s.part('U8106','Key and 60 s timeout','START_KEY KEY_LOCK KEY_GRIP KEY_DOCK START_KILL START_REQ START_SENSE PORT_S_P PORT_S_N')
    s.note('Profile window, fuse, reverse cutoff and dual FET off.')
    s.note('Diagnostic AUX only. No wake on normal-feed collapse.')
    s.note('A physical key must exclude every other starter.')
    s.group('Keep-alive and access')
    s.two('F8102','Tap fuse','AUX12','TAP_F')
    s.part('U8107','Limit / OR / store / ISO','TAP_F AUX_R SAFE_12V PGND')
    s.part('S8102','Dual grip key / trapped','PORT_LOCKED LOCK_ARM SAFE_12V PGND')
    s.part('U8108','Energy and backfeed','LV_IN LV_FAST LEG_H HV_LOCAL BUS_TAP PGND SAFE_12V ENERGY_SAFE')
    s.part('U8109','Service sequencer / HOLD','SAFE_12V PGND V3V3 PORT_LOCKED DOCK_LOCAL_OK FAULT_N OPEN_P OPEN_N SEN_PROOF BIAS_OPEN ENERGY_SAFE START_PROOF I_PORT_P I_PORT_N IB_LOCAL K_OUT_FB MAIN_FB PRE_FB PROFILE_OK SAFE_OFF PORT_REQ SEN_REQ BIAS_REQ PORT_COLD PORT_HEALTH')
    s.note('SAFE_OFF requires MAIN, PRE and OUT open feedback.')
    s.note('Release denied until all feedback paths reviewed.')
    s.note('Cold service only. M09 holds the grip key until proof.')

def boost(new):
    s=new('M05','Boost and guarded branch','6 A RMS hardware / 8 A repetitive / 240 W average. M12 independent limits. Selection candidates on hold. Instrument omits stage.')
    s.group('Bank and fast cutoff')
    s.two('C501','470u seed','BOOST_IN','PGND')
    s.part('Q501','Q_ISO / back to back','BOOST_IN LV_FAST ISO_GATE')
    s.two('D501','D_FREE','PGND','LV_FAST')
    s.part('R501','R_CS / 5m Kelvin',keyed(['IN','S_IN','OUT','S_OUT'],['LV_FAST','CSB1','L_IN','CSA1']))
    s.two('L501','68u E55 N87 / 22T','L_IN','SW1')
    s.part('U502','CS clamp / hard cutoff','CSB1 CSA1 ISO_GATE Q_ISO_OK FAST_TRIP K_OUT_FB K_OUT_REQ RELAY_CUT FAULT_N ISO_PROVE V10_AUX PGND')
    s.note('Limit LV_FAST total to 1 uF. Cutoff independent of QL.')
    s.note('Target <=20 A and <=5 us. Requires V18 evidence.')
    s.note('Require K_OUT proof before service enable of Q_ISO.')
    s.group('Switch leg and guard')
    s.part('Q502','CSD19536KCS / low',keyed(['D','G','S'],['SW1','GL','PGND']))
    s.part('Q503','CSD19536KCS / high',keyed(['D','G','S'],['LEG_H','GH','SW1']))
    s.two('D502','SW clamp','PGND','SW1')
    s.two('D503','STPS30100ST / guard','LEG_H','HV_LOCAL')
    for ref in ['C502','C503']:s.two(ref,'UHW2A471MHD 470u','HV_LOCAL','PGND')
    for k in range(504,510):s.two('C'+str(k),'2u2 100V / trial','HV_LOCAL','PGND')
    s.note('Match bulk ripple to 52/48. Require 4u7 net ceramic.')
    s.two('D504','STPS30100ST / OR','HV_LOCAL','OUT_AN')
    s.note('All HV reservoirs after D503. No bypass at LEG_H.')
    s.note('Separate packages and isolated tabs. Check V11.')
    s.group('Controller boundary')
    # U501 and its passive network moved to M11.
    s.note('U501 pin study on M11. No footprint release.')
    s.note('Boost only. DIR and EN2 low. CH2 confirmation open.')
    s.part('U503','Pre-arm proof / HOLD','BOOST_IN LV_FAST LEG_H HV_LOCAL SW1 PGND K_OUT_FB MAIN_FB PRE_FB EN_FRONT EN_PWM ISO_PROVE PATH_OK V5')
    s.part('U504','Trip and dump / HOLD','BOOST_IN LV_FAST LEG_H HV_LOCAL BUS_TAP PGND FAST_TRIP')
    s.note('Prove guard, Q_ISO, freewheel and K_OUT before RUN.')
    s.note('No proof stimulus while any external feed is enabled.')
    s.group('Branch output')
    s.part('R502','WSK2512 / 2m Kelvin',keyed(['IN','S_IN','OUT','S_OUT'],['OUT_AN','OUT_KP','OUT_K','OUT_KN']))
    s.note('Kelvin taps to M12. Sense power at OUT_K.')
    s.note('K501 feedback must use separate proof per M13.')
    s.part('K501','G9EJ class / proof open',keyed(['IN','OUT','COIL','COIL_R'],['OUT_K','OUT_F','K_OUT_DRV','PGND']))
    s.two('F501','PV-10A10F / source hold','OUT_F','BUS_TAP')
    s.note('J104 leads to F_TAP at P1. Prove no backfeed.')
    s.note('Review power path, Kelvin interfaces and SOA before use.')

def head(new):
    s=new('S01','Collection and distribution','Head only. All circuits are functional boundaries. No purchased ratings or SOA approvals.')
    s.group('Bank contribution')
    s.two('F2101','F_HEAD / DC TBD','SRC_SUM','SUM_HI')
    s.part('R2101','R_SUM / 0.20m',keyed(['IN','S_IN','OUT','S_OUT'],['SUM_HI','SUM_KP','BUS48','SUM_KN']))
    s.part('U2101','Source guard / power','SUM_KP SUM_KN BUS48 BUS_RET SRC_SUM I_SRC SOURCE_TRIP')
    s.note('No load or storage ahead of R_SUM. Fuse near bank.')
    s.note('70 A and 3220 W boundary. Schedule <=64 A and 2944 W.')
    s.group('Bulk and brake')
    s.part('J406','Cold pod / mixed',keyed('P N ISO_P ISO_R STATE_P STATE_R TRIP_P TRIP_R'.split(),'POD_DOCK_P POD_DOCK_N POD_AUX POD_RET POD_A_P POD_A_R POD_B_P POD_B_R'.split()))
    s.note('Six fused branches and dump proofs on S09.')
    s.part('U2102','Brake / 0.75R pulse','BUS48 BUS_RET BRAKE_TRIP')
    s.note('32-50 mF compact study. 120-160 mF with upgrade.')
    s.part('U2104','51 V and droop trips','BUS48 BUS_RET V_BUS BUS_TRIP')
    s.note('Brake 48.9 V on and 48.4 V off. Dump independent.')
    s.group('Common disconnect')
    s.part('R2102','R_LOAD / 0.20m',keyed(['IN','S_IN','OUT','S_OUT'],['BUS48','LOAD_KP','LOAD_BUS','LOAD_KN']))
    s.part('U2105','Load and switch trips','LOAD_KP LOAD_KN LOAD_P LOAD_N I_LOAD LOAD_TRIP')
    s.part('K2101','Load / NO','LOAD_BUS LOAD_P BUS_RET LOAD_N LOAD_CUT_A LOAD_FB')
    s.note('S05 feeds directly from the fused bank side.')
    s.group('Protected branches')
    s.part('U2106','Accessory branch','LOAD_P LOAD_N ACC48_P ACC48_N ACC_ENABLE ACC_I ACC_FAULT')
    s.part('U2107','Inverter branch','LOAD_P LOAD_N INV_FEED_P INV_FEED_N INV_TRIP INV_I')
    s.note('Provide DC fusing, interrupt, inrush and metering.')
    s.note('Separate 120 Hz and transient currents per section 41.')

    s=new('S02','Supervision and dispatch','Single outer voltage loop. Enrollment, limits and state transitions are requirements, not running firmware.')
    s.group('Ordered roster / CAN FD')
    s.part('U2201','Isolated head CAN FD','CANH CANL AUX_R CAN_HEAD HEAD_SAFE HEAD_RET H_TX H_RX')
    s.part('U2202','Session v4 / watchdog','H_TX H_RX HEAD_SAFE HEAD_RET ROSTER_OK H_WATCH CAPACITY COMMAND')
    s.note('One 48-byte command / 1 ms. Physical order required.')
    s.note('No positive credit for missing or stale bounds.')
    s.group('Reserve and dispatch')
    s.part('U2203','Dispatch / 48 V loop','I_SRC I_LOAD V_BUS I_AUX CAPACITY COMMAND HEAD_SAFE HEAD_RET RUN_FEED_OK AUX_OK LOAD_FB STOP_N RACK_TRIP DOCK_OK HEALTH LOAD_REQ DUMP_OFF ACC_BUDGET AC_BUDGET TAIL_DONE FEED_OPEN')
    s.note('Enforce installed path rise <=0.20 V and all ceilings.')
    s.note('Loss of one source requires a new reserve calculation.')
    s.group('Accessory policy')
    s.part('U2204','Socket arbiter','ACC_BUDGET ACC_I ACC_ENABLE ACC_OK ACC_FAULT ACC_A_EN ACC_A_OK ACC_A_TRIP ACC_A_I ACC_A_V ACC_B_EN ACC_B_OK ACC_B_TRIP ACC_B_I ACC_B_V RACK_TRIP')
    s.note('Both 12 V outlets and U2204 absent. No budget.')
    s.group('AC policy')
    s.part('U2205','Variant and budget','AC_BUDGET INV_I INV_V INV_TRIP INV_REQ AC_LIMIT RACK_TRIP')
    s.note('Select lower verified W and VA profile with AC open.')

    s=new('S03','Accessory outlets / OMIT','All S03 devices omitted. U2106 and U2204 absent. Both sockets capped. The isolated safety feed remains mandatory.')
    s.group('Protected 48 V feed')
    s.part('J301','Accessory input',keyed(['P','N'],['ACC48_P','ACC48_N']))
    s.part('U2301','ISO 48 to 12 / NO enable','ACC48_P ACC48_N ACC_ENABLE ACC_OK ACC12 ACC_RET')
    s.note('Controlled slew and DC cutoff upstream on S01.')
    s.note('Orion-Tr 48/12-30 candidate. Confirm exact model.')
    for i,p in enumerate(POLES):
        side='AB'[i]
        n='ACC_'+side
        s.group('Socket '+side+' / own fuse')
        s.two('F'+str(2301+i),'DC / TBD','ACC12',n+'_IN')
        s.part('U'+str(2302+i),'Reverse block / ISO I/O',' '.join(n+'_'+t for t in ('IN','EN','OUT','I','V','OK','TRIP'))+' ACC_RET')
        s.part('J'+str(302+i),'Capped socket '+side,keyed(['CENTER','SHELL'],[n+'_OUT','ACC_RET']))
        s.note('10 A and 120 W maxima. Fail low on control loss.')
        s.note('Reverse blocking, latched trip and post-switch proof.')
    s.group('Admission / requirements')
    s.note('Require 20 A and 240 W combined ceilings or lower.')
    s.note('Verify interrupted current and decay before rearming.')
    s.note('A welded switch must isolate the upstream 48 V feed.')
    s.note('Carry no power or return through telemetry.')

    s=new('S04','Dry inverter interface','Both variants use one keyed feed at a time. Hold all permits off until verified. Mains stays external.')
    s.group('DC precharge and cutoff')
    s.part('K2401','Series safety cutout','INV_FEED_P INV_CUT INV_CUT_B INV_CUT_FB')
    s.part('K2402','INV_PRE / NO','INV_CUT INV_RES INV_PRE_OK INV_PRE_FB')
    s.two('R2401','100R example only','INV_RES','INV48_P')
    s.part('K2403','INV_MAIN / NO','INV_CUT INV48_P INV_MAIN_OK INV_MAIN_FB')
    s.part('W2401','Dedicated DC return','INV_FEED_N INV48_N')
    s.part('J401','Inverter DC feed',keyed(['P','N'],['INV48_P','INV48_N']))
    s.part('U2401','DC monitor / residual','INV_CUT INV48_P INV48_N INV_V INV_TAIL')
    s.note('Verify Cin, droop and residual before bypass closure.')
    s.group('Remote and feedback')
    s.part('K2404','NC short = off','NTS_RC1 NTS_RC2 INV_ENABLE')
    s.part('J402','Remote / at NTS',keyed(['RC1','RC2'],['NTS_RC1','NTS_RC2']))
    s.part('J403','RS-232 / logical only',{'RX':('STATUS','NTS_RX'),'TX':('POLL','NTS_TX'),'RTN':('ISO_REF','NTS_RET')},status='INTERFACE')
    s.part('U2402','Isolated telemetry','NTS_RX NTS_TX NTS_RET INV_STATUS HEAD_SAFE HEAD_RET')
    s.note('Remote wire open may start inverter. Require AC proof.')
    s.part('J405','Limiter supply / ISO',keyed(['P','R'],['MON_PLUS','MON_RET']))
    s.note('J405 active before J401. Prove self-test before DC.')
    s.note('Read status at 5 Hz. Latch on loss or invalid ID.')
    s.group('J404 / isolated pairs')
    pinlist=[z+'_'+pol for z in AC for pol in ['P','R']]
    s.part('J404','External AC controls',keyed(pinlist,pinlist))
    s.note('One isolated return per function. No bypass straps.')
    s.note('Prove external limiter, both contacts and dead output.')
    s.group('Trip latch and isolation')
    s.part('U2403','Isolated J404 monitors',' '.join(pinlist[4:])+' AC_LIMIT AC_PROOF AC_READY AC_BAD HEAD_SAFE HEAD_RET ID_MATCH COMPACT_ID UPGRADE_ID')
    s.part('U2404','Trip and sequence','INV_REQ INV_STATUS INV_TAIL INV_I INV_V AC_READY AC_BAD AC_PROOF AC_SAFE_A AC_SAFE_B AC_GATE_A AC_GATE_B MON_PGOOD SEAT_OK INV_TRIP INV_CUT_FB INV_PRE_FB INV_MAIN_FB INV_CUT_OK INV_PRE_OK INV_MAIN_OK INV_ENABLE HEAD_SAFE HEAD_RET')
    s.note('Trip opens both AC permissions and all DC switches.')
    s.note('No automatic restart. Reset requires positive proof.')

    s=new('S05','Isolated auxiliary supply','Diagnostic startup enters P3 and P4 from M08. Normal run feed precedes the appliance switch.')
    s.group('Bank side')
    s.two('F2501','Run fuse','BUS48','RUN_F')
    s.part('K2501','Run isolation / NO','RUN_F RUN_CUT FEED_EN FEED_FB')
    s.part('U2501','Sense / inrush / OVP','RUN_CUT BUS_RET RUN_IN I_AUX FEED_EN')
    s.part('U2509','Independent feed proof','RUN_F RUN_CUT RUN_IN BUS_RET FEED_FB I_AUX HEAD_SAFE HEAD_RET FEED_OPEN')
    s.part('U2511','Transfer / latch','BANK_VALID TAIL_DONE RUN_FEED_OK FEED_OPEN RACK_TRIP HEAD_SAFE HEAD_RET FEED_EN FEED_VALID')
    s.note('Open proof before and during precharge. Refuse weld.')
    s.note('TAIL_DONE only after full HV and every tee proof.')
    s.group('Normal rail')
    s.part('U2502','48 to 12 ISO / OR','RUN_IN BUS_RET AUX12 AUX_R RUN_FEED_OK')
    s.part('U2503','Trunk window','AUX12 AUX_R AUX_OK')
    s.note('Trunk target 10.8 to 13.2 V at every installed node.')
    s.note('Prove reverse blocking and positive starter isolation.')
    s.group('Head hold-up')
    s.two('F2502','Head tap fuse','AUX12','HEAD_F')
    s.part('U2504','Limited tap / ISO','HEAD_F AUX_R HEAD_SAFE HEAD_RET')
    s.part('U2505','Logic hold-up only','HEAD_SAFE HEAD_RET SAFETY_HOLD')
    s.note('Loss of safety power always removes permits.')
    s.group('Power budget')
    s.two('F2505','Pod branch fuse','AUX12','POD_F')
    s.part('U2510','Isolated pod bias / limit','POD_F AUX_R AUX_OK POD_OK UPGRADE_ID POD_AUX POD_RET POD_PWR HEAD_SAFE HEAD_RET')
    s.note('Separate from J405. Blank requires a dead pod feed.')
    s.note('75 W installed target. Validate inrush and full transfer.')
    s.note('Keep empty modules monitored. Refuse stale data.')
    s.note('No automatic starter selection on brownout.')

    s=new('S06','Wired safety and stop','Independent stop chains on S07. Dual coded loops. Stop requires local inspection and deliberate reset.')
    s.group('Head loop decoders')
    s.part('U2601','DOCK 1 mA / ISO','DOCK_F DOCK_R HEAD_LOCK HEAD_SAFE HEAD_RET DOCK_OK DOCK_TEST')
    s.part('U2602','HEALTH 2 mA / ISO','HEALTH_F HEALTH_R HEAD_SAFE HEAD_RET HEALTH H_TEST')
    s.part('U2603','Challenge and cross test','DOCK_TEST H_TEST HEAD_SAFE HEAD_RET LOOPS_OK')
    s.note('Independent current modulation. Reject swapped codes.')
    s.note('DOCK before HEALTH. Validate all series contacts.')
    s.group('Manual stop')
    s.part('S2601','Dual NC / separate loops','TEST_A STOP_A TEST_B STOP_B')
    s.part('S2602','Manual reset','HEAD_SAFE RESET_REQ')
    s.part('U2604','Stop diagnostics only','STOP_A STOP_B HEAD_SAFE HEAD_RET STOP_N')
    s.note('Stop drops permits. Cold isolation remains separate.')
    s.group('Hardware permission')
    s.part('U2605','Set dominant trip','HEAD_SAFE HEAD_RET SAFETY_HOLD STOP_N RESET_REQ H_WATCH DOCK_OK HEALTH LOOPS_OK AUX_OK ROSTER_OK SOURCE_TRIP BUS_TRIP BRAKE_TRIP LOAD_TRIP HEAD_HOT CAN_LOSS DUMP_PROOF BANK_VALID RACK_TRIP RUN_PERMIT KEY_RETURN POD_TRIP_OK FEED_VALID SEAT_OK MON_PGOOD')
    s.part('U2606','Load trip channels','RUN_PERMIT RUN_FEED_OK RACK_TRIP LOAD_REQ MON_PGOOD SEAT_OK HEAD_SAFE HEAD_RET LOAD_PERMIT AC_SAFE_A AC_SAFE_B')
    s.note('Remove RUN, load and AC permissions on any hard trip.')
    s.group('Differential transmitters')
    for k,p in enumerate(('A','B')):
        s.part('U'+str(2607+k),'ISO RUN '+p+' / '+str(k+2)+' kHz','HEAD_SAFE HEAD_RET HARD_'+p+' RACK_TRIP RUN_'+p+'_P RUN_'+p+'_N')
    s.note('Independent clocks. Validate high and low durations.')
    s.note('No cap bridge. Require both received pulse trains.')
    s.note('Fast local trips never wait for timeout or CAN.')

def build(new):
    for stage in (terminal,trunk,port,boost,head):
        stage(new)

def write_csv(name,columns,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns)
        for row in rows:
            assert len(row)==len(columns),(row,columns)
            w.writerow(row)

def schedules():
    """Use the same pin data as the CAD sheets. Fail closed on a differing assignment."""
    refs={}
    class Audit:
        def __init__(self,key,*_): self.key=key
        def group(self,*_): pass
        def note(self,*_): pass
        def two(self,*_): pass
        def part(self,ref,val,pins,**_):
            if ref.startswith('J'):
                assert ref not in refs
                refs[ref]=(self.key,pins)
    build(Audit)
    from sys import path
    path.insert(0,'../clock')
    from clock_sheets import build as addclock
    addclock(Audit)
    refs.pop('J1804')
    rows=[]; mates=[]
    aliases={'J1051':'J105A','J1052':'J105B'}
    def add(ref,pin,wire,domain,destination,protection,contact='HOLD',housing='HOLD'):
        sheet,opts=refs[ref]
        p=str(pin)
        fn,net=opts[p]
        rows.append([sheet,ref,aliases.get(ref,ref),p,fn,net or 'NC',domain,wire,destination,protection,contact,housing,'HOLD'])
    for i,side in enumerate(POLES):
        add('J101',i+1,'12 AWG flexible Cu seed, 1 m max','battery force',
            'M08 U810'+str(i+1)+' then K8101 / starter DNP',
            'F101 adjacent to red jaw' if not i else 'Paired return, K_PORT negative pole')
        for k,t in enumerate(TAPS):
            pair='K/J' if k<2 else 'V_P/V_N' if k==2 else 'TH/TL'
            add('J'+str(102+i),k+1,'twist '+pair+' / gauge TBD','battery sense '+side,
                'M08 K810'+str(i+2)+' to '+('M03' if t=='V' else 'M02'+side)+' '+t+'_'+side,WT[t])
    for i in range(2):
        add('J104',i+1,'Short paired Cu / size on fault model','main DC',
            ['M05 F501 output to H02 F1101 to P1 tee','M01 PGND via W1107 directly to P2 tee'][i],
            ['F501 source end, F1101 at trunk tee','Rated dedicated return'][i], 'Phoenix 1757019','Phoenix 1757242')
    for ref in ('J106','J1051','J1052','J107'):
        plug=ref in ('J1051','J107')
        housing='C10-781650-1000' if plug else 'C10-781651-1000'
        for i,(pin,fn) in enumerate(DOCK.items()):
            power=pin.startswith('P')
            n=dockpins(aliases.get(ref,ref))[pin][1]
            dest='Reserved / leave empty'
            contact='OMIT'
            wire='None'
            item='No contact'
            if n:
                if power:
                    contact='C10-781685-021' if plug else 'C10-781690-021'
                    wire='25 mm2 flexible Cu (paired)'
                    dest={'J106':['S01 F2101','S01 bank return','S05 U2502 OR','S05 U2502 return'],
                          'J1051':['W1101 to P1 tee','W1102 to P2 tee','W1105 and M08 tap','W1106 and M08 return'],
                          'J1052':['W1103 from P1 tee','W1104 from P2 tee','W1105 from AUX12','W1106 from AUX_R']}[ref][i]
                    item=['F_HEAD / F_TAP / independent cutoffs','No alternate return','Tap fuse + limiter, starter OR','Isolated AUX only'][i]
                else:
                    contact='ZH-795850-161' if plug else 'C10-780107-161'
                    wire='16 AWG, pair S'+str((i-4)//2*2+1)+'/'+str((i-4)//2*2+2)
                    dest={'J106':['S02 U2201 and R1201']*2+['S06 U2607']*2+['S06 U2608']*2+
                            ['S1202 pole B','S06 U2602','S1202 pole A','S06 U2601'],
                          'J1051':['Through + M07 tap']*2+['Through + M06 RUN A']*2+['Through + M06 RUN B']*2+
                            ['K1101','Unbroken to J105B','S1101 pole A','Unbroken to J105B'],
                          'J1052':['Through + M07 tap']*2+['Through + M06 RUN A']*2+['Through + M06 RUN B']*2+
                            ['S1102 pole B','Unbroken to J105A','S1102 pole A','Unbroken to J105A'],
                          'J107':['R1301']*2+['']*4+['R1302']*2+['R1303']*2}[ref][i-4]
                    item=['120 ohm at ends only','No loopback','No loopback','2.20k 1% tail code','3.32k 1% tail code'][(i-4)//2]
            elif ref=='J107' and i<10:
                dest='Blind insulated power wells' if power else 'No RUN bridge or takeoff'
                item='Mated receptacle may be live'
            add(ref,pin,wire,DZONE[i],dest,item,contact,housing)
    for edge,l,r in [('head to first module','J106','J105A'),('module i to i+1','J105B','J105A'),('last module to cap','J105B','J107')]:
        for p,n in DOCK.items():
            open_cap=r=='J107' and not dockpins('J107')[p][1]
            mates.append([edge,l,p,r,p,n,'unpopulated' if n=='NC' else 'insulated end' if open_cap else 'functional mate',
                          'HOLD','HOLD','HOLD','HOLD','OPEN / V27'])
    for k,p in enumerate(('P','N')):
        add('J301',k+1,'Paired / size TBD','main DC','S03 omitted. U2106 to U2301','DC interruption + inrush')
        for i in range(2):
            add('J'+str(302+i),k+1,'Paired / size TBD','accessory secondary','Socket '+'AB'[i]+(' shell' if k else ' center'),
                'Separate fuse, shunt, reverse block, sense')
        add('J401',k+1,'Paired / size TBD','main DC','Inverter module input '+p,'Fused + separate cutout / dedicated return')
        add('J402',k+1,'Pair / size TBD','dry contact','NTS remote RC'+str(k+1),'NC short = off. Open can start.')
    for p in ('RX','TX','RTN'):
        add('J403',p,'Per vendor / HOLD','isolated serial','External NTS serial interface','No control power. Aliases only.')
    for i,n in enumerate(AC):
        for k in (0,1):
            add('J404',2*i+k+1,'Isolated pair '+str(i+1)+' / gauge TBD','J404 isolated '+n,
                'Inverter module '+n+(' return' if k else ' positive'),'Energize to permit, invalid signal inhibits')
    for k,p in enumerate(('P','R')):
        add('J405',k+1,'Isolated pair / gauge TBD','Isolated limiter feed','Dry module monitor '+p,'U2506 after F2504. No power from J401. No shared return.')
    for k,p in enumerate(('P','N')):
        add('J406',k+1,'Dedicated DC pair TBD','BUS48 cold only','Upgrade capacitor pod '+p,'S10 isolated both poles. Compact cover blank.')
    for i,(kind,rule) in enumerate([('Dedicated pod bias','F2505 and U2510 protected isolated DC. No J405 return.'),('Isolated exchange','Coded challenge, phase and direct dead response. No static permission.'),('Isolated stop','Separate pulsed hard trip. Missing or stale removes run.')]):
        for k,side in enumerate(('P','R')):
            add('J406',3+2*i+k,'Paired LV / TBD',kind,'Pod '+kind+' '+side,rule)
    for ref,zone in [('J3801','Head'),('J1801','A'),('J1802','B'),('J1803','Tail')]:
        for i in range(1,5):
            void=ref=='J1803' and i in (1,4)
            add(ref,i,'vacant' if void else ('120 ohm differential pair' if i in (2,3) else 'isolated LV pair'),'Clock only',zone,'Insulating blank' if void else 'Cold mate only. No connection to dock P or S contacts','NC' if void else 'spring / pad study','sealed 15 x 19 sidecar')
    assert len(rows)==sum(len(v[1]) for v in refs.values())==len(set((r[1],r[3]) for r in rows))
    rows.sort(key=lambda r:(r[1],list(refs[r[1]][1]).index(r[3])))
    write_csv('connector_schedule.csv',['Sheet','Reference','Assembly','Logical_pin','Signal','KiCad_net','Domain','Wire','Destination','Protection_or_constraint','Contact_candidate','Housing_candidate','Release'],rows)
    write_csv('dock_mating.csv',['Seam','Socket_assembly','Logical_socket','Pin_assembly','Logical_pin','Function','Population','Socket_molded_face','Socket_molded_rear','Pin_molded_face','Pin_molded_rear','Continuity'],mates)

def audit_connectors():
    """Cross-check drawing data and keep non-field connector aliases in their own table."""
    constraints={
        'J1804':('Local PGND','M18 service pads','Cold provisioning only. Remove service adapter before arming.'),
        'J390': ('local logic / PGND','U306 isolated external reader required','Optional ADC DNP. No backfeed to local rails.'),
        'J490': ('force / PGND','Floating bench load only','Shrouded, F401 on positive. Interrupt and energy review open.'),
        'J790': ('debug isolated','U710 isolated SWD service','No auxiliary supply through debug. Prove return isolation.'),
        'J8901': ('emulator positive','J102 in place of H01','No battery. Positive K/J polarity.'),
        'J8902': ('emulator negative','J103 in place of H01','No battery. Physical ADC swap on negative.'),
        'J8903': ('emulator positive','Positive floating simulator','K0,J0,V0 on source side. T1/T2 for resistor surrogate.'),
        'J8904': ('emulator negative','Negative floating simulator','K0,J0,V0 on source side. T1/T2 for resistor surrogate.'),
        'J8906': ('isolated service feed / PGND','Fixture logic supply only','Separate isolated energy-limited supply. No battery or trunk.'),
        'J8905': ('local logic / PGND','Isolated keyed proof simulator','PATH and OUT fixture only. No Q_ISO_OK substitution.')
    }
    with open(OUT.parent/'intended_nets.csv') as f:
        pins={(r['Ref'],r['Pin']):r for r in csv.DictReader(f) if r['Ref'].startswith('J') and r['Ref'][1:].isdigit()}
    with open(OUT/'connector_schedule.csv') as f:
        for r in csv.DictReader(f):
            n=pins.pop((r['Reference'],r['Logical_pin']))
            assert (n['Sheet'],n['Function'],n['Net'])==(r['Sheet'],r['Signal'],r['KiCad_net']),(n,r)
    assert set(ref for ref,_ in pins)==set(constraints),set(ref for ref,_ in pins)
    rows=[]
    for (ref,pin),r in sorted(pins.items()):
        zone,dest,safety=constraints[ref]
        rows.append([r['Sheet'],ref,pin,r['Function'],r['Net'],zone,'HOLD / engineering interface',dest,safety,'HOLD'])
    write_csv('fixture_ports.csv',['Sheet','Reference','Logical_pin','Signal','KiCad_net','Domain','Wire','Destination','Protection_or_constraint','Release'],rows)
    for i in range(1,6):
        for ref in ['J8901','J8902']:
            assert pins[ref,str(i)]['Function']==TAPS[i-1]
    print(f'Checked all harness contacts and {len(rows)} service aliases against intended_nets.csv')

if __name__=='__main__':
    schedules()
    audit_connectors()
