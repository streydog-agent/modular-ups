#!/usr/bin/python3
"""Off-board component and contact schedule. No PCB, purchase or fitted power devices."""
import capture as sch
import design as d
from pathlib import Path
import csv,os,subprocess,xml.etree.ElementTree as ET,json,tempfile
D=d.ROOT/'boundaries';D.mkdir(exist_ok=True)
L=d.ROOT.parents[1]/'l32/electrical'
logical=list(csv.DictReader((L/'intended_nets.csv').open()))
def nets(ref):
    return [r['Net'] for r in logical if r['Ref']==ref]
def add(ref,value,pins,role='',mpn='',doc='',price='',dnp=False):
    d.add(ref,value,mpn or 'UNSELECTED','',(0,0),pins,role or value,doc,price,0,dnp)
def harness(ref,signals,label='Guarded instrument boundary',drives=()):
    if isinstance(signals,str):signals=signals.split()
    add(ref,'Interface',[f'{i}:{s}:{"d" if s in drives else "p"}' for i,s in enumerate(signals,1)],label,'terminal schedule')
def catalog():
    d.parts.clear();d.group='01   Distribution and sensing'
    harness('J5001','SRC_SUM BUS_RET','J106 P1 P2. No upstream tap',('BUS_RET',))
    add('F2101','DC interrupt','SRC_SUM SUM_HI')
    add('R2101','0.2 mOhm','IN:SUM_HI KP:SUM_KP OUT:BUS48 KN:SUM_KN','Four-terminal source shunt, nominal 0.98 W at 70 A')
    add('R2102','0.2 mOhm','IN:BUS48 KP:LOAD_KP OUT:LOAD_BUS KN:LOAD_KN','Four-terminal load shunt')
    add('F2501','Run fuse','BUS48 RUN_F')
    add('K2501','NO feed','RUN_F RUN_SW FEED_DRIVE BUS_RET FEED_MIRROR','Independent switched run feed and proof')
    add('R2501','5 mOhm','IN:RUN_SW KP:AUX_KP OUT:RUN_IN KN:AUX_KN','Metered AUX feed after cutoff before isolated regulator')
    harness('J5002','RUN_IN BUS_RET FEED_DRIVE FEED_MIRROR','S05 primary feed and independent control')
    for i,net in enumerate('BUS_S BUS_T'.split()):add('F'+str(5201+i),'Sense fuse',['BUS48',net],'Near positive takeoff / check voltage burden')
    for n in ['2120','2121','2122','2104','2105']:
        pins=[r['signal'] for r in csv.DictReader((d.ARCH/'Ports.csv').open()) if r['reference']=='J'+n]
        harness('J'+n,pins,'Supervisor.'+'J'+n)
    harness('J5003','BUS_OK SUM_OK BUS_RET','Fast supervisor inhibits to branch logic, fail-low, isolated downstream')
    add('K2101','NO two poles','P_IN:LOAD_BUS P_OUT:LOAD_P N_IN:BUS_RET N_OUT:LOAD_N GATE:LOAD_DRIVE PROOF:LOAD_FB',
        'Two-pole force separation and independent feedback. Gate driver and fast cutoff open')
    add('F2401','Inverter DC fuse','LOAD_P INV_FEED_P')
    add('K2401','NO safety','INV_FEED_P INV_CUT CUT_B_DRIVE INV_CUT_FB')
    add('K2402','NO precharge','INV_CUT INV_RES PRE_DRIVE INV_PRE_FB')
    add('R2401','100R study','INV_RES INV48_P','Pulse limit pending measured inverter capacitance')
    add('K2403','NO main','INV_CUT INV48_P MAIN_DRIVE INV_MAIN_FB')
    add('W2401','Paired return','LOAD_N INV48_N')
    harness('J401',nets('J401'),'Removable NTS DC input only')
    harness('J5004','LOAD_DRIVE LOAD_FB CUT_B_DRIVE INV_CUT_FB PRE_DRIVE INV_PRE_FB MAIN_DRIVE INV_MAIN_FB','S04 isolated drivers, dual inhibit and mirror proof, design pending')
    harness('J5005','SRC_SUM SUM_HI BUS48 BUS_RET LOAD_P LOAD_N INV48_P INV48_N','Shrouded dead checks / never tie references')
    d.group='02   Compact bank and discharge'
    for i in range(6):
        bank='BANK_'+str(i+1);n=2111+i
        add('F'+str(n),'DC fuse',['BUS48',bank],'One per can / check bidirectional fault interruption')
        add('C'+str(2101+i),'6800u 80V',[bank,'BUS_RET'],'Nichicon LLS / pin 1 positive / horizontal restraint required',
            'LLS1K682MELB','https://www.nichicon.co.jp/english/products/pdfs/e-lls.pdf',11)
        add('R'+str(n),'10M',[bank,'BUS_RET'],'Local permanent bleed / verify rating and surface leakage')
        mid='OPEN_'+str(i+1)
        add('R'+str(n+20),'1k 5W',[bank,mid],'Per-can discharge, 2.76 W initial at 52.5 V')
        add('K'+str(n),'NC dump',[mid,'BUS_RET','DUMP_DRV','FB_'+str(i+1)],'Fail-engaged isolated branch discharge and mirror contact')
    add('R2104','1M permanent','BUS48 BUS_RET')
    add('R2103','220R 25W','BUS48 DUMP_RES','Main bank dump per bank-state sweep / revisit 330R legacy',
        'HSA25220RJ','https://www.te.com/en/product-1625971-1.html',5.5)
    add('K2102','NC main dump','DUMP_RES BUS_RET DUMP_DRV DUMP_FB')
    harness('J5006','DUMP_DRV DUMP_FB FB_1 FB_2 FB_3 FB_4 FB_5 FB_6','Isolated drive, independent open proof and branch mirrors')
    harness('J5007','BANK_1 BANK_2 BANK_3 BANK_4 BANK_5 BANK_6 BUS_RET','Per-island shrouded voltage checks')
    d.group='03   Independent brake trigger'
    harness('J5010','V5_BRAKE V12_BRAKE BUS_RET','Retained safety converter, independently guarded',('V5_BRAKE','V12_BRAKE'))
    add('F5010','Brake fuse','BUS48 BRAKE_F')
    add('F5011','Sense fuse','BUS48 BR_PICK')
    add('R5010','95k3 0.1%','BR_PICK BR_MID')
    add('R5011','97k6 0.1%','BR_MID BR_SENSE')
    add('R5012','10k 0.1%','BR_SENSE BUS_RET')
    add('R5013','2k2','V5_BRAKE BR_REF')
    add('U5010','2.5V 0.1%','K:BR_REF A:BUS_RET AUX:BUS_RET','Independent local reference','LM4040A25IDBZR',d.ti('lm4040'),1.32)
    add('U5011','TLV3201','OUT:BR_OV:o GND:BUS_RET:s IN+:BR_SENSE:i IN-:BR_REF:i VCC:V5_BRAKE:s','50.725 V nominal pickup / no hysteresis qualification',
        'TLV3201AIDBVR',d.ti('tlv3201'),1.05)
    add('C5011','100n','V5_BRAKE BUS_RET')
    add('U5012','UCC27511','VDD:V12_BRAKE:s OUTH:BR_HI:o OUTL:BR_LO:o GND:BUS_RET:s IN-:BUS_RET:i IN+:BR_OV:i',
        'Split gate resistors / undervoltage and startup test required','UCC27511DBVR',d.ti('ucc27511'),1.18)
    add('C5012','100n','V12_BRAKE BUS_RET');add('C5013','1u','V12_BRAKE BUS_RET')
    add('R5014','4R7','BR_HI BR_DRV');add('R5015','2R2','BR_LO BR_DRV')
    add('R5016','OPEN','BR_DRV BR_GATE','DNP brake gate barrier',dnp=True)
    add('R5017','10k','BR_GATE BUS_RET','Fail-off gate bias')
    add('Q5010','100 V NMOS','G:BR_GATE:i D:BR_SW S:BUS_RET','TO-220 drain tab / check SOA, overshoot and tab isolation',
        'IPP023N10N5','https://www.infineon.com/part/IPP023N10N5',4.2)
    for n in range(4):add('R'+str(5020+n),'3R pulse','BRAKE_F BR_SW','Independent pulse element / adiabatic and repetition limits open')
    harness('J5011','BR_OV BR_SW BR_REF BUS_RET','Hardware trip and drain feedback to independent brake monitor')
    d.group='04   Isolated end codes'
    for j,(a,r,lo,hi) in enumerate([('DOCK','68R1','221k','182k'),('HEALTH','34R0','143k','113k')]):
        n=5100+j*20; v='V5_'+a; u='V6_'+a; g=a+'_R'; f=a+'_F';t=a+'_S';l=a+'_LO';h=a+'_HI';q=a+'_SET'
        harness('J'+str(n),[u,v,g],'Independent floating excitation and 5 V reference',(u,v,g))
        harness('J'+str(n+1),[f,g],a+' goes through separate latch contacts en route to J106')
        add('U'+str(n),'LM334','R:'+q+' VN:'+f+' VN:'+f+' VP:'+u+':s NC:- VN:'+f+' VN:'+f+' NC:-','Floating current excitation, room temperature screen only','LM334M/NOPB',d.ti('lm334'),1.5)
        add('R'+str(n),r,[q,f],'Temperature proportional sense resistor, calibration required')
        add('R'+str(n+1),'270R' if not j else '137R',[q,a+'_T'])
        add('K'+str(n),'NO challenge',[a+'_T',f],'Dry isolated proof contact / no time masking')
        add('R'+str(n+2),'1M',[f,t]);add('R'+str(n+3),'1M',[t,g])
        for i,(z,val) in enumerate([(l,lo),(h,hi)]):
            add('R'+str(n+4+2*i),val,[v,z]);add('R'+str(n+5+2*i),'100k',[z,g])
        add('U'+str(n+1),'TLV3202',f'OUT1:{a}_L:o IN1-:{l}:i IN1+:{t}:i GND:{g}:s IN2+:{h}:i IN2-:{t}:i OUT2:{a}_H:o VCC:{v}:s',
            'Floating low and high windows','TLV3202AIDGKR',d.ti('tlv3202'),1.8)
        add('C'+str(n),'100n',[v,g])
        add('U'+str(n+2),'AND3',f'A:{a}_L:i GND:{g}:s B:{a}_H:i Y:{a}_Y:o VCC:{v}:s C:{v}:i','Both comparator legs valid','SN74LVC1G11DBVR',d.ti('sn74lvc1g11'),.24)
        add('C'+str(n+1),'100n',[v,g]);add('R'+str(n+8),'750R',[a+'_Y',a+'_LED'])
        add('U'+str(n+3),'Optocoupler',f'A:{a}_LED K:{g} E:{a}_OK C:HEAD_3V3','Emitter sources a terminated proof, verify CTR and timing','LTV-817S','https://www.liteon.com/',.55)
    d.group='05   Contact isolation and stop'
    harness('J5012','HEAD_3V3 HEAD_RET DOCK_OK HEALTH_OK TEST_A STOP_A TEST_B STOP_B RESET_REQ START_REQ','Supervisor J3101 J3102 J2601')
    add('S2601','NC dual stop','A1:TEST_A A2:STOP_A B1:TEST_B B2:STOP_B','Separate mechanically positive opening channels')
    add('S2602','NO reset','HEAD_3V3 RESET_REQ');add('S2603','NO start','HEAD_3V3 START_REQ')
    harness('J5013','PERMIT_A PERMIT_B CUT_A CUT_B HEAD_RET','Supervisor J3111 J3112 inhibited outputs')
    for j,a in enumerate('AB'):
        for k,nm in enumerate(['PERMIT_','CUT_']):
            n=5300+j*10+k
            add('R'+str(n),'470R',[nm+a,'LED_'+nm+a])
            prefix='AC_PERMIT_'+a if k==0 else 'ISO_CUT_'+a
            add('U'+str(n),'Optocoupler',f'A:LED_{nm+a} K:HEAD_RET E:{prefix}_R C:{prefix}_P',
                'Isolated signal only / secondary independent monitor and limiter must source test current',
                'LTV-817S','https://www.liteon.com/',.55)
    harness('J5014','ISO_CUT_A_P ISO_CUT_A_R ISO_CUT_B_P ISO_CUT_B_R','To independent cutoff latches / no coil drive')
    harness('J404',nets('J404'),'AC module coded isolated control pairs only')
    harness('J5015',nets('J404')[4:],'S04 isolated monitor codec unresolved. Distinct return for every pair')
    harness('J405',nets('J405'),'Isolated AC monitor supply')
    harness('J5016',nets('J405'),'From isolated secondary, protected before J405')
    d.group='06   Power tree and optional link'
    harness('J5017','AUX12 AUX_R','H03 P3 P4 / independently supplied for cold diagnosis')
    add('F2502','Aux fuse','AUX12 HEAD_F')
    harness('J5018','HEAD_F AUX_R','S05 limited protected tee / external retained converters')
    add('F3801','Clock fuse','HEAD_F CLK_F')
    add('D3801','SS34','K:CLK_DC A:CLK_F','Unidirectional input seed / reverse short review','SS34','https://www.vishay.com/docs/88751/ss32.pdf',.25)
    add('U3802','TMR 3-1211','VIN:CLK_DC RET:AUX_R ISO:CLK_RAW ISO_R:CLK_R_ISO',
        'Functional ports only. Confirm manufacturer pin numbers and dynamic demand','TMR 3-1211','https://www.tracopower.com/products/tmr3.pdf',14)
    harness('J5019','CLK_RAW CLK_R_ISO CLK5_ISO','S18 staged current limit and trip monitor required')
    harness('J3805','CLK5_ISO CLK_R_ISO','Directly to ClockHead J3805.1/.2, separately floating')
    add('F3501','Pod fuse','BUS48 POD_PLUS','Expansion only',dnp=True)
    add('K3501','NO pod link','P:POD_PLUS P_OUT:POD_DOCK_P R:BUS_RET R_OUT:POD_DOCK_N ARM:POD_ARM PROOF:LINK_AB','Expansion only / independent hot status',dnp=True)
    harness('J406',nets('J406'),'Cold-only optional dock. Insulating keyed blank for compact.')
    harness('J5020',nets('J406')[2:]+['POD_ARM','LINK_AB'],'S10 isolated power control and guarded segment proofs')
    add('F3601','Pod-end fuse','POD_DOCK_P POD_BANK','Expansion only',dnp=True)
    add('K3601','NC pod dump','POD_BANK POD_DUMP','Expansion only',dnp=True)
    add('R3601','100R 50W','POD_DUMP POD_DOCK_N','Expansion only',dnp=True)
    harness('J5021','POD_BANK POD_DOCK_N','S11 fourteen separate cells in optional bank')
def build():
    catalog()
    sch.name='Field';os.chdir(D);sch.sheet()
    d.write(D/'Components.csv','Ref MPN Value Function Instrument Compact Expansion Estimate_USD Link Status',
       ((r,p.mpn,p.value,p.role,'omit','omit' if p.dnp or r in ['J406','J5020','J5021'] else 'study',
         'omit' if r=='R5016' else 'study',p.price,p.url,'HOLD') for r,p in d.parts.items()))
    with tempfile.TemporaryDirectory() as tmp:
        report=Path(tmp)/'erc.json';net=Path(tmp)/'net.xml'
        subprocess.run(['kicad-cli','sch','erc','--severity-all','--format','json','-o',str(report),'Field.kicad_sch'],check=True)
        issues=[v for pg in json.loads(report.read_text())['sheets'] for v in pg['violations']]
        for x in issues[:6]:print(x)
        assert not issues
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(net),'Field.kicad_sch'],check=True)
        root=ET.parse(net)
        actual={(n.get('ref'),int(n.get('pin'))):q.get('name').strip('/') for q in root.findall('./nets/net') for n in q.findall('node')}
        expected={(r,i):n for r,p in d.parts.items() for i,(f,n,k) in enumerate(p.pins,1) if n!='-'}
        assert expected=={k:v for k,v in actual.items() if not v.startswith('unconnected-')}
        d.write(D/'Nodes.csv','Ref Pin Net',((r,i,v)for (r,i),v in sorted(actual.items())))
        d.write(D/'Audit.csv','Symbols Pins ERC_violations Population',[[len(d.parts),len(actual),len(issues),'contact study / HOLD']])
    subprocess.run(['kicad-cli','sch','export','pdf','--exclude-pdf-metadata','-o','Field.pdf','Field.kicad_sch'],check=True)
if __name__=='__main__':build()
