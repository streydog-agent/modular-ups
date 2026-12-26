"""Index installed kit geometry by upstream role. This is not an order list."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,sys
D=Path(__file__).resolve().parent
R=D.parent
sys.path.insert(0,str(R/'manufacturing/mechanical'))
import bom
def write(name,header,data):
    with open(D/(name+'.csv'),'w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(data)
def rows(p):
    with open(p) as f:return list(csv.DictReader(f))
def build():
    owners={(u,k):part for part,u,k in bom.occurrences('Packed')}
    shapes=rows(D/'Packed.csv')
    result=[];boards=[];groups=Counter();count=Counter()
    for p in shapes:
        u=p['unit'];key=p['key'];deck=p['deck'];label=p['title']
        part=owners.get((u,key),'')
        pcb=''
        if u.startswith('Source') and key in ('MECH_Control','MECH_Power'):pcb=deck+' R1'
        if u=='Head':
            pcb={'MECH_Supervisor':'Supervisor R0','MECH_S021':'ClockHead front ECO','I1_Carrier':'PCB2501 with S05 carrier'}.get(key,'')
        if u=='Tail' and key=='Item020':pcb='Combined Tail'
        if pcb:boards.append([u,deck,key,pcb,'project copy','HOLD'])
        if part:role,owner='order occurrence','Mechanical'
        elif deck in ('Control','Power','Supervisor','S18','Board'):
            role,owner='board or fitted study','PCBA'
        elif u.startswith('Harness'):role,owner='H01 geometry','Harness'
        elif deck in ('W01','Harness','Trunk','Wiring'):
            role,owner='route or endpoint allowance','Harness and I1'
        elif deck=='Connector':
            if (u=='Tail' and key in ('Item001','Item002','Item003')):role,owner='T08 integral feature','Mechanical'
            elif u=='Tail':role,owner='T09 geometry with H04 terminations','Mechanical and Harness'
            else:role,owner='dock and clock interfaces','Harness'
        elif deck=='Interfaces':
            if label.startswith('L501'):role,owner='inductor proxy CP-L501','Custom'
            else:role,owner='electrical reserve','I1 and Harness'
        elif deck=='Fan':
            role,owner='fan proxy or M14 interface','Mechanical and I1'
        elif deck=='I1':role,owner='PCB2501 assembly and bridge','I1'
        elif deck=='Bank':role,owner='C2101 to C2106 sleeves or S01 allocation','I1'
        elif deck in ('Panel','Shutter','Distribution','Reserved'):
            role,owner='functional proxy or reservation','I1 and Harness'
        elif u=='Inverter':
            n=int(key[1:])
            if n in (161,164,167,170):role,owner='A03 screw head','Mechanical'
            elif 172<=n<=204 or 212<=n<=214:role,owner='INV90001 appliance proxy','I1'
            elif 208<=n<=211 or 217<=n<=229:role,owner='A06 or A08 integral envelope','Mechanical and Harness'
            else:role,owner='outlet and status geometry','I1'
        else:raise ValueError((u,key,deck))
        result.append([u,key,deck,role,owner,part,'HOLD'])
        count[role]+=1;groups[owner,role]+=int(p['solids'])
    assert len(boards)==10 and len(owners)==599
    write('Roles','unit key deck scope reconcile_with order_id status',result)
    write('RoleTotals','owner scope occurrences solids status',
           [[o,r,count[r],n,'HOLD'] for (o,r),n in sorted(groups.items())])
    write('BoardMap','unit deck key design role status',boards)
    print('Mapped',len(result),'roles,',len(boards),'design copies')
if __name__=='__main__':build()
