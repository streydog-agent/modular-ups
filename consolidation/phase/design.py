"""Local controller, monitoring and hard-veto parts in physical pin order."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent
parts=[]
def add(ref,val,fp,pins,names,function,group,h,types=None):
    pad=[None if p=='-' else p for p in pins.split()]
    names=names.split()
    assert len(pad)==len(names),(ref,len(pad),len(names))
    if types:
        key={'i':'input','o':'output','s':'power_in','b':'bidirectional','p':'passive','n':'no_connect'}
        types=[key[t] for t in types.replace(' ','')]
    else:types=['passive']*len(pad)
    assert len(types)==len(pad),(ref,len(pad),len(types))
    parts.append(dict(ref=ref,value=val,fp=fp,pins=pad,names=names,function=function,
                      group=group,height=h,types=types))
def r(ref,val,a,b,role,group):
    add('R'+str(ref),val,'Resistor_SMD:R_0402_1005Metric',a+' '+b,'1 2',role,group,.65)
def c(ref,role,group,val='100n X7R 10V',a='V3V3',b='PGND',size='0402_1005'):
    add('C'+str(ref),val,'Capacitor_SMD:C_'+size+'Metric',a+' '+b,'1 2',role,group,.7 if size[0]=='0' and size[1]=='4' else 1.05)

g='phase'
add('U1802','LCMXO2-1200HC-6SG32I','Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm',
    'CK_TDO V3V3 PGND XO_100M CLK_RX V3V3 V3V3 - - - CLK_FB CLK_TX_S CK_PHASE_OK UVLO_D V3V3 CK_SN_N - V3V3 V3V3 CLK_RST_N - PGND CK_DONE V3V3 CK_PROGRAM_N CK_JTAGEN - - CK_TMS CK_TCK V3V3 CK_TDI PGND',
    'PT10C/TDO VCC GND PL9A/PCLK PL9B VCCIO3 VCCIO2 PB4C PB6C PB6D PB9A PB9B PB11A PB11B VCCIO2 PB20C/SN PB20D VCC VCCIO1 PR5D PR5C GND PT17D/DONE VCCIO0 PT15D/PROGRAMN PT15C/JTAGENB PT12D PT12C PT11D/TMS PT11C/TCK VCCIO0 PT10D/TDI EP',
    '100 MHz phase engine',g,.8,'ossii ssbbb ioois ibssi bsbsii bbiisi s')
for k,pin in enumerate([2,6,7,15,18,19,24,31]):
    c(1804 if k==0 else 8300+k,'U1802 pin '+str(pin),g)
c(1805,'FPGA reservoir',g,'4u7 X7R 10V',size='0603_1608')
r(1801,'33R','CLK_TX_S','SYNCIN','Series termination',g)
r(1805,'2k2','CK_PHASE_OK','PGND','Invalid during configuration',g)
g='oscillator'
add('X1801','ASE-100.000MHZ-LC-T','Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm',
    'V3V3 PGND XO_100M V3V3','OE GND CLK VDD','100 MHz oscillator',g,1.3,'isos')
c(8308,'X1801 pin 4',g)
g='service'
for n,signal in enumerate(('CK_TMS','CK_TCK','CK_TDI','CK_TDO'),8310):
    add('TP'+str(n),signal,'TestPoint:TestPoint_Pad_D1.0mm',signal,'1','Cold JTAG',g,0.)
r(8300,'4k7','CK_TCK','PGND','Keep TCK low',g)
r(8301,'1k','CK_JTAGEN','V3V3','JTAG mode',g)
for i,n in enumerate(('CK_PROGRAM_N','CK_DONE','CK_SN_N'),8302):
    r(i,'4k7',n,'V3V3','Configuration pullup',g)
g='reset'
add('U1806','TLV809EA29DCKR','Package_TO_SOT_SMD:SOT-323_SC-70',
    'PGND CLK_RST_N V3V3','GND RESET_N VDD','Local 3.3 V supervisor',g,1.25,'sos')
c(8309,'U1806 pin 3',g)
g='watchdog'
add('U1803','SN74LVC1G123DCUR','WireHands:DCU0008',
    'PGND SYNCIN CLK_RST_N PGND CK_WD_OK WD_C WD_RC V3V3','A B CLR_N GND Q CEXT REXT_CEXT VCC',
    'Independent pulse watchdog',g,1.1,'iiisopps')
r(1804,'18k2 1%','V3V3','WD_RC','Timeout resistor',g)
c(1807,'Timeout capacitor',g,'1n C0G 5%','WD_RC','WD_C')
c(1808,'U1803 pin 8',g)
g='monitor'
six='Package_TO_SOT_SMD:SOT-363_SC-70-6'
add('U1807','SN74LVC2G17DCKR',six,'SYNCOUT PGND NFAULT_D DRIVE_OK V3V3 CLK_FB','1A GND 2A 2Y VCC 1Y',
    '5 V tolerant feedback and fault',g,1.25,'isioso')
c(1806,'U1807 pin 5',g)
r(8305,'100k','NFAULT_D','PGND','Open fault wire veto',g)
g='veto'
add('U1805','SN74LVC2G04DCKR',six,'CLK_OK PGND FAST_PLUS FAST_SAFE V3V3 CLK_BAD','1A GND 2A 2Y VCC 1Y',
    'Clock bad and fast veto',g,1.25,'isioso')
c(1809,'U1805 pin 5',g)
so='Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
add('U507','SN74HCS21PWR',so,'BIAS_OK HARD_OK - POWER_OK FAST_SAFE SAFE_COMB PGND PRE_OK SAFE_COMB CLK_RST_N - ENROLLED CLOCK_CLEAR_N V3V3',
    '1A 1B NC 1C 1D 1Y GND 2Y 2A 2B NC 2C 2D VCC','Independent UVLO permissives',g,1.4,'iiniiosoiiniis')
c(8310,'U507 pin 14',g)
r(8306,'10k','HARD_OK','PGND','Open inhibit',g)
g='memory'
add('U612','SN74HCS74PWR',so,'PRE_OK V3V3 AUX_ARM V3V3 UVLO_D - PGND - PWM_PERMIT V3V3 RUN_ARM V3V3 RUN_OK V3V3',
    '1CLR_N 1D 1CLK 1PRE_N 1Q 1Q_N GND 2Q_N 2Q 2PRE_N 2CLK 2D 2CLR_N VCC','Separate edge armed UVLO and run',g,1.4,'iiiioos ooiiiis')
c(8311,'U612 pin 14',g)
for j,sig,rn in [(8314,'ENROLLED',706),(8315,'AUX_ARM',8307),(8316,'RUN_ARM',8308)]:
    add('TP'+str(j),sig,'WireHands:SolderWirePad_1x01_SMD_1x2mm',sig,'1','External cold proof',g,.1)
    r(rn,'47k' if rn==706 else '10k',sig,'PGND','Inactive if open',g)
g='permission'
add('U617','SN74HCS11PWR',so,'CK_PHASE_OK CK_WD_OK UVLO_D CLK_OK DRIVE_OK RUN_OK PGND PWM_DRV PWM_PERMIT CLK_HELD PWM_REQ CLK_OK CLK_RST_N V3V3',
    '1A 1B 2A 2B 2C 2Y GND 3Y 3A 3B 3C 1Y 1C VCC','Clock proof and PWM veto',g,1.4,'iiiiiosoiiiois')
c(8312,'U617 pin 14',g)
r(1806,'10k','CLK_OK','PGND','Unpowered clock veto',g)
r(704,'47k','PWM_REQ','PGND','Open request veto',g)
add('JP602','DNP OPEN PWM lock','Resistor_SMD:R_0603_1608Metric','PWM_DRV EN_PWM','1 2','Unfitted isolation link',g,.8)
r(8309,'47k','EN_PWM','PGND','Harness open veto',g)
r(8310,'10k','POWER_OK','PGND','Unqualified if open','veto')
r(8311,'10k','V3V3','INPUT_LOSS','Declare input lost if open','veto')
assert len(set(a['ref'] for a in parts))==len(parts)
for p in parts:
    if p['ref'].startswith(('U','X')):
        print(p['ref'], ' '.join(f"{i}={t[0]}" for i,t in enumerate(p['types'],1)))
print(len(parts),'contacts and parts')
(D/'parts.json').write_text(json.dumps(parts,indent=2)+'\n')
