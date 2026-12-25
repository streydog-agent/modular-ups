"""Controller pin and interface regression against Rev D, separate from CAD export."""
from pathlib import Path
import csv,json
D=Path(__file__).resolve().parent
parts={p['ref']:p for p in json.loads((D/'circuit.json').read_text())['parts']}
intent=list(csv.DictReader((D.parents[1]/'l32/electrical/intended_nets.csv').open()))
def old(ref):
    rows=[r for r in intent if r['Ref']==ref]
    return sorted(rows,key=lambda r:int(r['Pin']))
def write(file,fields,rows):
    with (D/file).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(rows)
u=parts['U501']
assert u['fp']=='Boost:PHP0048C'
assert len(old('U501'))==len(u['pins'])==len(u['names'])==49
assert {i for i,n in enumerate(u['pins'],1) if n is None}=={3,5,7,15,16,17,21,32}
assert [u['pins'][i-1] for i in (29,42,43,44,46)]==['AGND']*5
assert [u['pins'][i-1] for i in (6,18,19,20,22,23,24,49)]==['HV_LOCAL','PGND','V10_AUX','LO1','HO1','HB1','SW1','PGND']
assert parts['D511']['names']==['K','A'] and parts['D511']['pins']==['HB1','BOOT_R']
assert parts['Q570']['names']==['G','S','D'] and parts['Q570']['pins']==['TRIP_G','AGND','NFAULT_D']
assert parts['R529']['pins']==['AGND','PGND']
assert [p['ref'] for p in parts.values() if p['ref']!='U501' and set(p['pins'])=={'PGND','AGND'}]==['R529']
assert 'R523' not in parts and parts['R1802']['pins']==['SYNCIN','AGND']
assert parts['R571']['pins']==['CSA1','CSA_PROT'] and parts['R572']['pins']==['CSB1','CSB_PROT']
assert parts['D512']['pins']==parts['D513']['pins'][::-1]==['CSA_PROT','CSB_PROT']
assert parts['D512']['names']==parts['D513']['names']==['K','A']
for ref,code,footprint in (
    ('D511','DFLS1100Q-7','Diode_SMD:D_PowerDI-123'),
    ('D512','BAT54HT1G','Boost:SOD-323_477L'),
    ('D513','BAT54HT1G','Boost:SOD-323_477L'),
    ('Q570','BSS138W-7-F','Boost:SOT-323_DS30206')):
    assert (parts[ref]['value'],parts[ref]['fp'])==(code,footprint)
assert parts['R573']['pins']==['FAST_TRIP','TRIP_G']
assert parts['R574']['pins']==['TRIP_G','AGND']
assert len(parts)==60
for ref,p in parts.items():
    assert len(p['pins'])==len(p['names'])
    if old(ref) and ref!='U501':
        before=[r['Net'] for r in old(ref)]
        if ref=='D511':before.reverse() # legacy symbol used A=1
        if ref=='R526':
            assert before==['UVLO_D','PGND']
            before[1]='AGND' # UVLO thresholds refer to local AGND per Table 7.1
        assert before==p['pins'],(ref,before,p)
ports=[
('V10_AUX','Control J670, U8103 / U8200','10.5 V ±5%, qualify current and undershoot'),
('PGND','Control J671, PGND','Direct partner of J570, no shared fast switch current'),
('UVLO_D','Control J672, U612.5','Active high 3.3 V only with bias, cutoff and fault proof'),
('EN_PWM','Control J673, JP602 DNP','Active high 3.3 V switching permit, default low'),
('NFAULT_D','Control J674, U1807.3','Raw 5 V only. High impedance 5 V tolerant input with power-off isolation'),
('SYNCIN','Control J675, R1801','Local 100 kHz 250 ns pulse, never connect the rail raw'),
('CMD_A','Control J676, R609','Analog ISETA. R610 and C601 at receiver. Force low on fault'),
('AGND','Control J677, analog return','Kelvin reference only. Remove duplicate M03 NT301 tie'),
('IOUT1','Control J678, R8224 / TP8201','High impedance, clamp off board, no unpowered injection'),
('CSA1','Control J567, R501.3','Inductor side Kelvin pair with J580'),
('CSB1','Control J566, R501.2','LV_FAST side Kelvin pair with J579'),
('SYNCOUT','Control J681, U1807.1','Proof return. 5 V tolerant, preserve R521 signature'),
('FAST_TRIP','Control J682, U8211.1 / U634.1','Active high drives Q570 open drain to pull NFAULT_D low. Prove propagation and sensor faults')]
rows=[]
for i,(net,mate,action) in enumerate(ports,570):
    ref=f'J{i}';assert parts[ref]['pins']==[net]
    rows.append([ref,net,mate,action,'HOLD'])
write('Interfaces.csv',['land','net','intended_other_end','condition','release'],rows)
revisions={1:'PGND',2:'PGND',13:'PGND',14:'V10_AUX',38:'AGND'}
why={1:'Zero differential with 2',2:'Zero differential with 1',8:'Second ramp R570 and C519',11:'Idle compensation C520',13:'Idle switch return',14:'Static bias C527',15:'Unused driver left open',17:'Unused driver left open',38:'Idle monitor per TI Fig 8-26',43:'CH2 disabled'}
rows=[]
for r in old('U501'):
    idx=int(r['Pin'])
    net=u['pins'][idx-1]
    assert r['Function']==u['names'][idx-1]
    assert net==revisions.get(idx,None if r['Net']=='NC' else r['Net'])
    nodes=[a+'.'+str(i) for a,p in parts.items() if a!='U501' for i,n in enumerate(p['pins'],1) if n==net] if net else []
    if idx in (20,22):nodes+=['R512.1' if idx==20 else 'R513.1']
    if net:assert nodes,(idx,net)
    rows.append([idx,r['Function'],r['Net'],net or 'NC',why.get(idx,'No connection' if not net else 'Preserved'),' '.join(nodes),'HOLD'])
write('PinReview.csv',['pin','function','before','now','intent','local_support','release'],rows)
print('49 controller contacts, 13 external single-pad interfaces, 60 parts verified')
