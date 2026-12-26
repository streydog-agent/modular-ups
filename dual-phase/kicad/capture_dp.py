"""Native KiCad 9 DP1 schematic. Reuse R1 guards, U501 units and pin maps."""
from pathlib import Path
import json,os,re,shutil,sys,subprocess
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(os.environ.get('DP_OUT',Path(__file__).resolve().parent)).resolve()
P=ROOT/'consolidation';D=P/'source-integration';Q=ROOT/'studies/shunt-selection/Control'
for src in (Q,D/'Power'):
    shutil.copytree(src,OUT/src.name,ignore=shutil.ignore_patterns('*.kicad_prl','Power.kicad_pcb'),dirs_exist_ok=True)
shutil.copytree(D/'Control/Shapes',OUT/'Control/Shapes',dirs_exist_ok=True)
for suffix in ('kicad_pcb','kicad_sch'):
    f=OUT/'Control'/('Control.'+suffix)
    f.write_text(f.read_text().replace('../../../consolidation/source-integration/Control/Shapes/','Shapes/')
       .replace('R1     /     HOLD','DP1    /     HOLD')
      .replace('CONTROL R1   ','CONTROL DP1  ')
      .replace('Q01 / HOLD','DP1 + Q01 / HOLD')
      .replace('The Kelvin pair goes to Power.', 'J567/566 reach aggregate diagnostics only.')
      .replace('Single command range','Command upstream of R611'))
C=OUT/'Power';os.chdir(C)
project=C/'Power.kicad_pro'
project.write_text(project.read_text().replace('"min_clearance": 0.0','"min_clearance": 0.2').replace('"min_track_width": 0.0','"min_track_width": 0.2'))
shutil.copy(Q/'WireHands.pretty/CSS4J_4026_K_Q01.kicad_mod','WireHands.pretty')
shutil.copy(Q/'Shapes/CSS4J.step','Shapes')
Path('PowerCard.pretty/Power_5x7.kicad_mod').write_text(Path('PowerCard.pretty/Power_5x8.kicad_mod').read_text().replace('Power_5x8','Power_5x7').replace('4.25','3.75').replace('(size 5 8)','(size 5 7)'))
sys.path.insert(0,str(D));sys.path.insert(0,str(P/'power'))
import capture as c
from common import *
# Use frozen R1 guard parts, captures and layout primitives, without running the R1 generators.
OUT=C.parent
r1=(D/'power.py').read_text()
KIND='Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm'
exec(r1[r1.index('s={};groups='):r1.index("code=(B/'capture.py')")].replace('y=439+i','y=665+i').replace('capture.','c.'))
base=(P/'power/capture.py').read_text()
base=base[:base.index('def main():')]
base=base.replace("wire((x,66),(x,77))","wire((x,66),(x,77)) if i!=6 else label('CAP_P',x,77)").replace("for y in [66,99]:","for y in ([66,99] if i<5 else [99]):")
base=base.replace("stock(r,'CSD19536KCS' if fet else", "if fet: switch(r);continue\n        stock(r,")
base=base.replace("'PowerCard:Power_5x8')","'PowerCard:Power_5x7' if i==551 else 'PowerCard:Power_5x8')")
base=base.replace('Boost operation on channel 1. DIR, EN2 and ISETD return to AGND.','Boost both channels. OPT high gives 180°. EN1 and EN2 share one inhibit.')
base=base.replace('Pins 15 and 17 are unused outputs.', '15 and 17 drive phase 2.')
base=base.replace("('passive',(38,49))","('passive',(49,)),('output',(38,))")
base=base.replace('Bootstrap and disabled channel','Channel 1 bootstrap and channel 2 ramp').replace('Channel 2 has no switching devices.', 'See panel 14 for the second driver.')
base=base.replace('RAMP2_H','RAMP2').replace('HB2 is biased from V10_AUX. SW2, CSA2 and CSB2 are grounded. EN2 stays low.','C520 sets the channel 2 high frequency pole. C527 bypasses the shared driver feed.')
base=base.replace("('R571',246,'CSA1'","('R571',246,'A1_K'").replace("('R572',265,'CSB1'","('R572',265,'B1_K'")
base=base.replace('R501 is on Control.', 'R591 senses phase 1.').replace('J579 goes to the inductor side of R501. J580 goes to its input side.','J579 and J580 are aggregate diagnostics only. Both differential inputs require protection.')
base=base.replace('IOUT1 represents inductor current.', 'IOUT1 represents phase 1 only.').replace('Keep CSA1 and CSB1 paired.', 'Pair the two aggregate diagnostics.')
base=base.replace('Current monitor\',','CH1 monitor only\',')
base=base.replace('Q503 and Q502 share SW1. The two dual diodes steer current to the local reservoir and then to R502.','D503 steers BOTH high drains toward the local reservoir. No intentional capacitance at LEG_H. D504 feeds R502.')
base=base.replace("    for no in pins:\n        s+=","    if ref.startswith('L'):\n        s=s.replace('(on_board yes)','(on_board no)')\n    for no in pins:\n        s+=")
exec(compile(base,'R1 drawing helpers','exec'),c.__dict__)
c.libraries={};c.parts={};c.count=c.items=0;c.sch=[]
c.spec={r['ref']:r for r in json.loads((P/'boost/circuit.json').read_text())['parts']}
for i,n in {1:'CSA2_PROT',2:'CSB2_PROT',8:'RAMP2',11:'COMP2',13:'SW2',14:'HB2',15:'HO2',17:'LO2',29:'VCCA_D',38:'IOUT2',43:'EN_PWM',45:'ISETA'}.items():
    c.spec['U501']['pins'][i-1]=n
for r,n in dict(R571='A1_K',R572='B1_K',R610='ISETA',C601='ISETA',C519='RAMP2',C520='COMP2').items():
    c.spec[r]['pins'][0]=n
c.spec['R570']['pins'][1]='RAMP2'
for r,v in dict(R610='10k 0.1%',C601='220p C0G',R518='76k8 0.1%',R528='61R9 1%',C516='10u X7R 16V',C517='22n 5%',C520='22n 5%').items():
    c.spec[r]['value']=v
def switch(r):
    key='DP:TDSON8_N'
    lib='Transistor_FET:Q_NMOS_GDS'
    c.symbol(lib)
    body=c.libraries.pop(lib).replace(lib,key).replace('Q_NMOS_GDS','TDSON8_N')
    body=body.replace('(number "1"','(number "4"').replace('(number "2"','(number "5"')
    begin=body.index('(pin passive line\n\t\t\t\t(at 2.54 -5.08 90)')
    end=body.index('\n\t\t\t)',begin)+5
    source=body[begin:end]
    body=body[:end]+''.join(source.replace('(number "3"','(number "'+p+'"').replace('(length 2.54)','(length 2.54)(hide yes)') for p in '12')+body[end:]
    c.libraries[key]=body
    c.parts[r]=('BSC035N10NS5ATMA1',key,KIND,{'1':('passive','S'),'2':('passive','S'),'3':('passive','S'),'4':('input','G'),'5':('passive','D')},c.ident('sym/'+r))
c.switch=switch
from capture import note,wire,frame,stock,place,shunt,horizontal,connector,label,dot,flag
note('MODULAR UPS   /   DP1     •     LM5170-Q1     /     TWO-PHASE BOOST',13,15,2.95,True)
note('External reference at J575. Switch timing at SYNCIN and SYNCIN + 180°. Return J581 follows the OPT-high 90° setting.',13,21,1.55)
note('HOLD     /     NO FABRICATION OR POWER',320,15,2.05,True)
note('JP602, R535, R546, R8405 and R8408 must remain open.',320,21,1.55)
c.leg();c.controller();c.support();c.supply();c.analog()
frame(312,284,455,317,'Clock assignment   /   One slot per source')
for i,t in enumerate(['J575 carries the slot from Control. Local phase 2 lags phase 1 by 180°.',
                      'J581 returns SYNCOUT to Control for monitoring. Leave the 10 kΩ strap intact.',
                      'Requalify the 90° return window, lock and loss-of-sync veto before admission.']):
    note(t,316,300+5*i,1.23)
def part(r,v,fp,nets=''):
    if nets:c.spec[r]={'pins':nets.split()}
    stock(r,v,{'R':'Device:R','C':'Device:C','L':'Device:L','J':'Connector_Generic:Conn_01x01','T':'Connector_Generic:Conn_01x01','D':'Device:D_Schottky'}[r[0]],fp)
for r,src,n in [('R612','R512',''),('R613','R513',''),('R614','R514',''),('R615','R515',''),('D602','D502','')]:
    part(r,('100 V clamp / HOLD' if r[0]=='D' else '2R2' if r in ('R612','R613') else '10k'),('Diode_SMD:D_SMB' if r[0]=='D' else 'Resistor_SMD:R_0805_2012Metric'))
for r,src,n in [('R621','R511',''),('C612','C512',''),('D611','D511',''),('R628','R528',''),('C616','C516',''),
                ('R627','R527','IOUT2 AGND'),('C615','C515','IOUT2 AGND'),('R671','R571',''),('R672','R572',''),
                ('C621','C521',''),('C622','C522','CSA2_PROT AGND'),('C623','C523','CSB2_PROT AGND'),('D612','D512',''),('D613','D513','')]:
    part(r,c.spec[src]['value'],c.spec[src]['fp'],n)
part('R611','9k53 0.1%',R0603)
for r,n in [('J589','L_IN'),('J590','SW2'),('J591','L1_IN'),('J592','L2_IN')]:
    part(r,n,'PowerCard:Power_5x8' if r=='J589' else 'PowerCard:Power_5x7')
for r,n in [('TP579','CSA1'),('TP580','CSB1'),('TP638','IOUT2')]:part(r,n,WIRE)
frame(12,323,157,430,'12   /   Second synchronous leg','Q603 and Q602 meet at SW2. D503 and D504 remain common.')
for i,y in enumerate((352,384)):
    line,g,rtn=('HO2','GH2','SW2') if not i else ('LO2','GL2','PGND')
    switch('Q'+str(603-i))
    place('Q'+str(603-i),85,y,dx=5,dy=-5)
    place('R'+str(613-i),55,y,90,0,-5,'center')
    place('R'+str(615-i),67,y+6)
    wire((42,y),(52,y));label(line,42,y,True)
    wire((58,y),(67,y),(81,y));dot(67,y);label(g,72,y)
    wire((67,y),(67,y+3));wire((67,y+9),(67,y+12),(87,y+12))
    dot(87,y+12);wire((87,y+4),(87,y+12))
    note('U501.'+str(15+2*i),18,y)
wire((87,348),(87,344));label('LEG_H',87,344)
wire((87,364),(87,380));wire((87,364),(110,364),(110,381));label('SW2',96,364)
place('D602',110,384,270,4,-1);wire((110,387),(110,396));
wire((87,396),(110,396));label('PGND',93,396)
connector('J590',28,409,'SW2')
note('L502.2 to J590. D502 and D602 still require clamp and surge qualification.',17,421)
frame(162,323,307,430,'13   /   Local phase shunts and external magnetics','R501 and U8210 remain upstream on Control. Coils are supported off-board.')
connector('J589',186,348,'L_IN');note('From Control J562   •   after the independent total shunt',207,348)
for i in (1,2):
    r='R59'+str(i);l='L50'+str(i)
    stock(r,'CSS4J-4026K-5L00F','Device:R_Shunt','WireHands:CSS4J_4026_K_Q01')
    x=187+70*(i-1)
    place(r,x,370,0,-4,-1,'right')
    wire((x,366),(x,360));label('L_IN',x,360)
    for y,n in [(368,'B'),(372,'A')]:
        wire((x+3,y),(x+10,y));label(n+str(i)+'_K',x+10,y)
    wire((x,374),(x,379),(x,386));dot(x,379)
    p='L'+str(i)+'_IN';wire((x,379),(x+17,379));label(p,x+4,379)
    connector('J59'+str(i),x+25,379,p)
    part(l,'AGP2923-103KL 10uH','');place(l,x,389)
    wire((x,392),(x,399));label('SW'+str(i),x,399)
note('Sense pin 2 feeds CSB and pin 3 feeds CSA. Keep the four force straps independent.',166,410)
note('Pin 1 of each coil goes to its own J59x input. Return pin 2 to J551 or J590.',166,417)
note('Each 5 mΩ strip needs a verified transfer function, temperature limit and fit.',166,424)
frame(312,323,455,430,'14   /   Phase 2 bias and compensation','D611 charges the HB2 reservoir. Both ramps take VINX from pin 4.')
wire((331,350),(339,350));label('V10_AUX',331,350,True)
horizontal('R621',342,350);horizontal('D611',364,350)
wire((345,350),(361,350));label('BOOT_R2',349,350)
wire((367,350),(378,350));label('HB2',371,350);flag(378,350)
place('C612',378,359);wire((378,350),(378,356));wire((378,362),(378,368));label('SW2',378,368)
shunt('R627',396,359,9);shunt('C615',413,359,9);connector('TP638',441,356,'IOUT2')
wire((333,388),(344,388),(372,388));label('COMP2',333,388,True);dot(344,388)
wire((344,388),(344,391));place('R628',344,394);wire((344,397),(344,402))
label('COMP_X2',344,400);place('C616',344,405)
wire((344,408),(344,411));label('AGND',344,411);label('COMP2',372,388)
note('C520 in panel 05 is the parallel pole.',385,390)
note('C516 and C616 need at least 5 µF effective.',385,396)
note('TP638 reads only the second channel.',385,402)
note('Verify both current loops at bias and temperature with measured shunt impedance.',316,422)
frame(12,435,157,497,'15   /   Channel 2 feedback','Match both networks. Check polarity and clamp response before any power trial.')
for ref,y,raw,sig in [('R671',460,'A2_K','CSA2_PROT'),('R672',479,'B2_K','CSB2_PROT')]:
    horizontal(ref,37,y);wire((27,y),(34,y));label(raw,27,y,True)
    wire((40,y),(53,y),(71,y),(88,y),(96,y));label(sig,96,y)
    for x in [53,71,88]:dot(x,y)
for x,ref,a in [(53,'C621',0),(71,'D612',270),(88,'D613',90)]:
    place(ref,x,470,a,3,-1,'right' if a==90 else 'left');wire((x,460),(x,467));wire((x,473),(x,479))
for x,ref in [(115,'C622'),(136,'C623')]:shunt(ref,x,470,10)
note('CSA2_PROT and CSB2_PROT connect only to the local filter and U501.',16,490)
frame(162,435,307,497,'16   /   Aggregate command and taps','R609 on Control is still 100 Ω. R610 and C601 in panel 09 terminate ISETA.')
horizontal('R611',194,463);wire((182,463),(191,463));label('CMD_A',182,463,True)
wire((197,463),(210,463));label('ISETA',210,463)
connector('TP579',246,461,'CSA1');connector('TP580',281,461,'CSB1')
note('J579/580 terminate here. No aggregate signal drives the phase loops.',166,477)
note('8 A/V total is nominal at pin 45 with two 5 mΩ shunts. Verify leakage and settling.',166,484)
note('Both EN pins share EN_PWM. The source is held low by the open JP602 chain.',166,491)
frame(312,435,455,497,'17   /   Review holds','No authorization to fit, connect or energize any source.')
for i,line in enumerate(['Check R580 continuity, C502 bias and discharge in the independent OVP proof.',
                         'Verify SW1 and SW2 to their own source returns, including dead time and ringing.',
                         'Qualify pulse arrest with one phase absent, both enabled and asynchronous faults.',
                         'Retest external clock pickup, 90° monitor timing, noise and oscillator slip.',
                         'The two local trips and dump switch below retain their independent rail contracts.']):
    note(line,316,458+7*i)
groups={str(i+18)+title[2:]:refs for i,(title,refs) in enumerate(groups.items())}
extra()
assert not c.parts,c.parts
def join(items):return '\n'.join(items)
Path('DP.kicad_sym').write_text('(kicad_symbol_lib (version 20241209)(generator "kicad_symbol_editor")\n'+c.libraries['DP:TDSON8_N'].replace('"DP:TDSON8_N"','"TDSON8_N"')+')\n')
f=Path('sym-lib-table');f.write_text(f.read_text().rstrip()[:-1]+'  (lib (name "DP")(type "KiCad")(uri "${KIPRJMOD}/DP.kicad_sym")(options "")(descr "TDSON8 power bridge"))\n)\n')
Path('Power.kicad_sch').write_text(f"""(kicad_sch (version 20250114) (generator "eeschema")
(uuid "{c.root}") (paper "User" 600 1065)
(title_block (title "Power   /   LM5170-Q1 dual synchronous boost") (rev "DP1 / HOLD")
(company "Modular UPS    /    source station") (comment 1 "Engineering hold    |    2 x 10 uH, 820 uF 80 V local polymer"))
(lib_symbols
{join(c.libraries.values())})
{join(c.sch)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no))
""")
