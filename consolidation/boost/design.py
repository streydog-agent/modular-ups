"""Single active channel. Export electrical capture for KiCad and physical routing."""
from pathlib import Path
import json,csv
here=Path(__file__).resolve().parent
legacy=list(csv.DictReader((here.parents[1]/'l32/electrical/intended_nets.csv').open()))
parts=[]
def p(ref,value,pins,fp,role,group,names=None):
    parts.append(dict(ref=ref,value=value,pins=pins.split() if isinstance(pins,str) else pins,
                      fp=fp,names=names or ['1','2'],function=role,group=group))
def r(ref,v,a,b='AGND',role='Programming',group='Setpoints',size='0603_1608'):
    p('R'+str(ref),v,[a,b],'Resistor_SMD:R_'+size+'Metric',role,group)
def c(ref,v,a,b='AGND',role='Bypass',group='Supply',size='0603_1608'):
    p('C'+str(ref),v,[a,b],'Capacitor_SMD:C_'+size+'Metric',role,group)
old=[list(row.values()) for row in legacy if list(row.values())[1]=='U501']
assert len(old)==49
pin=[None if row[4]=='NC' else row[4] for row in old]
for idx,name in {1:'PGND',2:'PGND',8:'RAMP2_H',11:'COMP2_H',13:'PGND',14:'V10_AUX',38:'AGND'}.items():pin[idx-1]=name
p('U501','LM5170QPHPRQ1',pin,'Boost:PHP0048C','Boost current controller','Controller',[row[3] for row in old])
c(510,'4u7 X7R 25V','V10_AUX','PGND','Driver reservoir',size='1206_3216')
c(518,'100n X7R 25V','V10_AUX','PGND','Driver HF bypass')
r(510,'24R9 1%','V10_AUX','VCCA_D','Analog supply feed','Supply')
c(511,'2u2 X7R 25V','VCCA_D',size='0805_2012')
r(511,'3R3','V10_AUX','BOOT_R','Bootstrap charge','Supply','0805_2012')
p('D511','DFLS1100Q-7','HB1 BOOT_R','Diode_SMD:D_PowerDI-123','Bootstrap rectifier','Supply',['K','A'])
c(512,'470n X7R 25V','HB1','SW1','High side bootstrap',size='0805_2012')
r(529,'0R','AGND','PGND','Local reference star','Supply')
for i,value,net,fn in [(516,'40k2 0.1%','OSC_D','Free run'),(517,'39k2 1%','DT_D','Dead time'),(518,'68k1 0.1%','IPK','Peak current'),(519,'68k1 0.1%','OVPA','HV protection'),(520,'34k8 0.1%','OVPB','LV divider'),(521,'10k','SYNCOUT','Disable breaker check'),(522,'20k','BRKS','Breaker parked'),(526,'10k','UVLO_D','Master off at reset')]:
    r(i,value,net,role=fn)
r(524,'20k','BRKG','BRKS','Breaker termination')
r(525,'95k3 1%','VINX','RAMP1','CH1 feedforward','Loop')
c(513,'1n C0G','RAMP1','AGND','CH1 ramp','Loop')
c(514,'22n X7R','SS_D','AGND','Soft start','Loop')
r(528,'536R 1%','COMP1','COMP_X','Compensation zero','Loop')
c(516,'4u7 X7R 16V','COMP_X','AGND','Integrator','Loop','1206_3216')
c(517,'3n3 C0G','COMP1','AGND','HF pole','Loop')
r(570,'95k3 1%','VINX','RAMP2_H','Idle CH2 bias','Channel 2')
c(519,'1n C0G','RAMP2_H','AGND','Idle CH2 ramp','Channel 2')
c(520,'100n X7R','COMP2_H','AGND','Idle CH2 compensation','Channel 2')
r(527,'9k09 0.1%','IOUT1',role='IOUT transimpedance',group='Sense')
c(515,'10n X7R','IOUT1','AGND','IOUT smoothing','Sense')
for i,node in [(571,'CSA'),(572,'CSB')]:
    r(i,'1R 0.1%',node+'1',node+'_PROT','Kelvin filter','Sense')
c(521,'100n X7R','CSA_PROT','CSB_PROT','Shunt compensation','Sense')
r(607,'10k','EN_PWM','PGND',role='EN1 off if open',group='Commands')
r(610,'10k','CMD_A',role='ISETA low if open',group='Commands')
c(601,'10n X7R','CMD_A','AGND','Command filter','Commands')
r(1802,'10k','SYNCIN',role='Clock pulldown',group='Commands')
c(522,'100p C0G 100V','CSA_PROT','AGND','CSA CM bypass','Sense')
c(523,'100p C0G 100V','CSB_PROT','AGND','CSB CM bypass','Sense')
c(524,'10n X7R 100V','HV_LOCAL','PGND','VIN bypass')
c(525,'22p C0G','OVPA','AGND','HV sense bypass','Setpoints')
c(526,'22p C0G','OVPB','AGND','LV sense bypass','Setpoints')
c(527,'100n X7R 25V','V10_AUX','PGND','HB2 local bypass','Channel 2')
for idx,n in [(512,'CSA_PROT CSB_PROT'),(513,'CSB_PROT CSA_PROT')]:
    p('D'+str(idx),'BAT54HT1G',n,'Boost:SOD-323_477L','Differential limiter','Sense',['K','A'])
p('Q570','BSS138W-7-F','TRIP_G AGND NFAULT_D','Boost:SOT-323_DS30206','Forced shutdown','Commands',['G','S','D'])
r(573,'100R','FAST_TRIP','TRIP_G','Gate damping','Commands')
r(574,'47k','TRIP_G','AGND','Gate bleed','Commands')
for i,net in enumerate(['V10_AUX','PGND','UVLO_D','EN_PWM','NFAULT_D','SYNCIN','CMD_A','AGND','IOUT1','CSA1','CSB1','SYNCOUT','FAST_TRIP'],570):
    p('J'+str(i),net,[net],'WireHands:SolderWirePad_1x01_SMD_1x2mm',net+' interface','Interface',['1'])
assert len(set(e['ref'] for e in parts))==len(parts)
(here/'circuit.json').write_text(json.dumps({'parts':parts},indent=2)+'\n')
print(len(parts))
