#!/usr/bin/python3
"""AABB reservations only. No addition to the occupied CAD database."""
from catalog import *
from collections import Counter
from math import pi
import re
def envelope(row):
    r,m,q,x=[row[k] for k in ('Ref','MPN','Kind','Description')]
    tag=re.match('[A-Z]+',r)[0]
    name=x.split(' / ')[0]
    if q in ('PORT','BOUNDARY','DNP'):return 'other owner, land or DNP',0,0,0,'excluded'
    if tag=='INT':return 'integration labour and carrier',0,0,0,'separate uplift'
    for stem,caption,length,width,height,kind in (
        ('NTS-450','compact appliance',210,130,55,'external'),
        ('NTS-1700','expansion appliance',400,184,70,'external'),
        ('LLS1K682','can and snap ends',56.5,31.5,31.5,'reserved'),
        ('SCW03','DIP plus leads',31.8,20.3,16.01,'candidate'),
        ('UWS-','1/16 plus leads',33.02,22.86,13.74,'candidate'),
        ('ECA1EHG472','retained reservoir',16,16,31.5,'candidate'),
        ('ECA1EHG222','retained reservoir',12.5,12.5,25,'candidate'),
        ('iQE','1/4 plus leads',58.29,37.21,15.623,'carrier'),
        ('I1-60','laminate',60,42,1.6,'carrier'),
        ('I1-BR','support bounding box',66,5.5,16,'carrier'),
        ('RFQ-FILM','insulating bridge',8,16,.25,'carrier'),
        ('RFQ-RESTRAINT','2 grip zones',38,5,4,'estimate'),
        ('G7SA','relay allowance',42,14,25,'estimate'),
        ('LC1D','contactor allowance',45,86,100,'estimate')):
        if m.startswith(stem):return caption,length,width,height,kind
    if tag=='R':
        if '4T' in name:g=('shunt and taps',20,12,6)
        elif '25W' in name or '50W' in name or 'pulse' in name or name=='22R':g=('pulse, no heatsink',50,20,16)
        elif '5W' in name:g=('power resistor',26,10,10)
        elif '1W' in name:g=('preload or bleed',8,4,3)
        elif 'HV' in name:g=('HV series',6,3,2)
        else:g=('resistor',2,1,1)
    elif tag=='C':g=('MLCC',3.5,2.8,2.8) if name.startswith(('10u','22u')) else ('small capacitor',2.3,1.5,1.5)
    elif tag=='F':g=('protected takeoff and holder',32,10,12)
    elif tag=='K':
        if name in ('Main NO','Guarded 2P','2 NO poles','Backup 2P','Safety NO','K_MAIN','K_PORT','Return NO','Branch NO','NO feed','Cold service'):
            g=('DC contactor incl witness',35,28,30)
        else:g=('relay and mirror',20,10,12)
    elif tag=='Q':g=('power switch tab',11,5,21) if '100' in name else ('small switch',3,3,1.5)
    elif tag=='U':
        if q=='RFQ':
            if name in ('Current limit','AC monitor','Coil supply','Head codec','Limiter engine','Peak cutoff'):g=('hazardous isolation block',40,30,16)
            elif name.startswith(('Dead','Proof scan','Lane','Monitor','Branch proof','Front sequencer','History','Settings proof')):g=('independent proof block',26,20,7)
            else:g=('unresolved function',15,10,5)
        elif m.startswith(('ISO','ISOW','UCC','ADS','LTC','LM749','LT309')):g=('precision or power IC',13,11,3)
        else:g=('small IC',5,5,2)
    elif tag=='D':g=('power diode',11,5,21) if ('OR' in name or 'TVS' in name) else ('indicator or diode',4,3,2)
    else:
        g={'J':('outlet',40,40,30),'DS':('display',38,30,10),'S':('control or contact',15,15,20),'X':('clock',4,3,2),
           'L':('buck inductor',7,7,5),'RD':('dump body',15,12,5),'RT':('insulated sensor',6,5,4),'FB':('ferrite',2,1,1)}[tag]
    return *g,'estimate'
def evaluate():
    rows=read('consolidation/interfaces/Parts.csv')
    details=[];totals=defaultdict(Counter);sums=Counter()
    for p in rows:
        caption,l,w,h,kind=envelope(p)
        size=l*w*h
        # One head or one source station in a compact configuration.
        count=int(p['Single_qty']) or int(p['Compact_qty'])
        part=p['Assembly']
        rfq=p['Kind']=='RFQ'
        totals[part][kind]+=size*count
        if rfq:totals[part]['rfq']+=size*count
        if kind=='separate uplift':
            totals[part]['work']+=count
        if rfq:sums['rfq']+=int(p['Compact_qty'])
        details.append([p['Ref'],part,p['Kind'],p['MPN'],caption,kind,l,w,h,round(size/1000,4),p['Compact_qty'],p['Expansion_qty'],p['Single_qty'],p['Description'],'HOLD'])
    write('Envelopes.csv','Ref Assembly Kind MPN Function Geometry L_mm W_mm H_mm Unit_box_cm3 Compact_qty Expansion_qty Single_qty Role Status',details)
    vols=[]
    for a,q in totals.items():
        off=q['estimate']+q['candidate']
        uplift=off*.35
        basis='one station' if any(p['Assembly']==a and int(p['Single_qty']) for p in rows) else 'compact head or appliance'
        if a=='Pod':basis='absent compact'
        vols.append([a,basis,*[round(v/1000,3) for v in (q['candidate'],q['estimate'],q['rfq'],q['reserved'],q['carrier'],q['external'],uplift,off+uplift)],q['work'],'HOLD'])
    write('PartitionFit.csv','Assembly Basis Candidate_cm3 Estimate_cm3 RFQ_subset_cm3 Reserved_cm3 Carrier_cm3 External_cm3 Uplift_cm3 Unplaced_cm3 Integration_lines Status',vols)
    assert sums['rfq']==607
    head=read('housings/controller/Inventory.csv')
    source=read('housings/source/Inventory.csv')
    packed=[]
    for who,areas,pages,labels in (
        ('M04 M08',source,'Tee Front Disconnect SourceZero','MECH_Reserved'),
        ('M06 M07',source,'Station','MECH_Reserved001'),
        ('M02 M03',source,'JawP JawN Raw','MECH_Reserved003'),
        ('M14',source,'Cooling',''),
        ('head shared',head,'HeadBias Loops Panel Guardian Collector Bank Brake HeadZero','MECH_Reserved MECH_Reserved001 MECH_Reserved002 MECH_Reserved004 MECH_Reserved005 MECH_Reserved006 MECH_Reserved007 MECH_Bank019 MECH_Bank020 MECH_Bank021')):
        av=sum(float(x['volume_mm3']) for x in areas if x['object'] in labels.split())
        core=sum(totals[a]['candidate'] for a in pages.split())
        allbox=sum(totals[a]['estimate']+totals[a]['candidate'] for a in pages.split())
        roundvol=sum(float(x[6])*float(x[7])*float(x[8])*(pi/4 if x[3].startswith('ECA') else 1) for x in details if x[1] in pages.split() and x[5]=='candidate')
        packed.append([who,pages,*[round(v/1000,3) for v in (av,core,roundvol,allbox,allbox*1.35,allbox*1.35-av)],'body deficit' if roundvol>av else 'unresolved','HOLD'])
    write('Packing.csv','Zone Partitions Reserved_cm3 Candidate_box_cm3 Round_can_screen_cm3 All_box_cm3 Installed_sensitivity_cm3 Shortfall_cm3 Evidence Release',packed)
    print('Physical envelopes',len(details),'rows,',sums['rfq'],'RFQ units')
    for row in packed:print(*row)
if __name__=='__main__':evaluate()
