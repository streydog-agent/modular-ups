#!/usr/bin/python3
"""Offline package verification. Read only neighboring projects."""
from catalog import *
from hashlib import sha256
import sys
inputs=['engineering/GATES.md','references/Battery_Module_Design_RevD.md','consolidation/controller/boundaries/Components.csv','consolidation/controller/boundaries/Nodes.csv','studies/controller-architecture/Ports.csv','studies/controller-architecture/Mating.csv','studies/controller-architecture/Codes.csv','studies/input-protection/Proposed.csv','studies/shunt-interfaces/Terminals.csv','housings/source/Parts.csv','housings/controller/Assembly.FCStd','consolidation/phase/Incidents.csv','consolidation/review/Harness.csv','consolidation/review/ClockSweep.csv','consolidation/head/Sweep.csv','consolidation/aux/Delivery.csv','consolidation/aux/Window.csv','l32/electrical/intended_nets.csv','l32/electrical/Battery_L32-review.csv']
for p in ('head/ClockHead','controller/Supervisor','tail/Tail','source-integration/Power/Power','source-integration/Control/Control'):
    inputs.extend('consolidation/'+p+'.kicad_'+e for e in ['sch','pcb'])
evidence=[(p,sha256((R/p).read_bytes()).hexdigest()) for p in inputs]
if 'snapshot' in sys.argv:write('Inputs.csv','Path SHA256',evidence)
frozen=read('consolidation/interfaces/Inputs.csv')
assert [(x['Path'],x['SHA256']) for x in frozen]==evidence,'Neighbor changed. Review the delta and rebuild.'
pins={q['Ref']+'.'+q['Pin']:q['Net'] for q in read('consolidation/interfaces/Pins.csv')}
rows=[]
for i,contacts in enumerate(['J105A.S7','J105B.S7','J105A.S9','J105B.S9','J105A.P1','J105A.P2','J105A.P3','J105A.P4'],1):
    a='J90006.'+str(i)
    rows.append((a,pins[a],contacts,'series contact leg' if i<=4 else 'tee to through run'))
for a,b in [('K90008.2','R8400.1'),('R8400.3','Q401.2'),('R8400.3','F1401.1'),('R502.3','Q90007.2'),('Q90008.2','K501.1'),
            ('K501.2','F501.1'),('F501.2','J104.1'),('J104.1','F1101.1'),('F1101.2','Q90009.2'),('Q90010.2','J90006.5'),
            ('J554.1','K90011.1'),('K90011.2','J104.2'),('J104.2','J90006.6')]:
    assert pins[a]==pins[b],(a,b)
    rows.append((a,pins[a],b,'force or branch takeoff'))
for pol,ref in enumerate(('P','N')):
    for j,side in enumerate(('P','N')):
        a=('J105A.S'+str(3+2*pol+j))
        net='RUN_'+'AB'[pol]+'_'+side
        endpoint=next(k for k,n in pins.items() if n==net and k.startswith('U'))
        rows.append((a,net,endpoint,'isolated run receiver stub'))
write('Breakout.csv','ID Scope From Net To Constraint Owner Status',[
    ['T%02d'%(n+1),'station',*q,'harness RFQ','HOLD'] for n,q in enumerate(rows)])
for q in read('consolidation/interfaces/Audit.csv'):assert int(q['ERC'])==0 and q['Pin_parity']=='MATCH'
for q in read('consolidation/interfaces/BoardChecks.csv'):assert all(int(q[k])==0 for k in ['ERC','DRC','Unconnected','Parity'])
assert len(read('consolidation/interfaces/Carrier/Clashes.csv'))==0
print('Input witnesses',len(frozen),'Breakouts',len(rows),'Verified. HOLD.')
