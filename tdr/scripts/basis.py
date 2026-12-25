"""Rebuild trace links, dimensional inventory and sensitivity screens. Run from the repo root."""
from pathlib import Path
import csv,math
b=Path('tdr/brief')
def get(file):
    with open(file,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def emit(name,fields,rows):
    with open(b/(name+'.csv'),'w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(fields.split('|'))
        for row in rows:w.writerow([round(x,6) if type(x)==float else x for x in row])
req=get(b/'Requirements.csv')
fmea=get(b/'FMEA.csv')
tests=get('verification/traceability.csv')
assert len(tests)==38 and all(i['Hardware status']=='OPEN' for i in tests)
def link(rows,t):
    return ' '.join(r['ID'] for r in rows if t in r['Verify'].split())
phase={'B':[1,2,3,4,22,27,28,29,36,38],'D':[15,16,17,19,25,26,30,31,34,35,37]}
rows=[]
for r in tests:
    i=r['ID'];p=next((q for q,z in phase.items() if int(i[1:]) in z),'C')
    assert link(req,i),i
    rows.append([i,p,link(req,i),link(fmea,i),r['Topic'],r['Sheets'],r['Stimulus if separate'],r['Test and required evidence'],r['Issue IDs'],'OPEN'])
for r in get(b/'L3_tests.csv'):
    i=r['ID'];rows.append([i,r['Phase'],link(req,i),link(fmea,i),r['Owner'],r['Links'],r['Method'],r['Acceptance evidence'],'L3','OPEN'])
emit('Verification','ID|Phase|Requirements|FMEA|Topic or lead|Sheets or related|Method|Acceptance and evidence|D.01 issues|State',rows)
pop=get('electrical/population.csv')
assert len(pop)==449
sizes={}
for r in get(b/'BOM.csv'):
    for key in r['Element or reference'].split():
        if key[0].isalpha() and key[1:].isnumeric():sizes[key]=r['ID']
def mult(s):return 0 if s=='FX01' else 3 if s.startswith('M') or s in ['H01','H02'] else 1
emit('Reference_BOM','Sheet|Ref|D.01 value|Maturity|Design|Fixture|Occurrences|Physical crosswalk|Purchase',
     ([r['Sheet'],r['Ref'],r['Value'],r['Status'],r['Schematic'],r['Instrument'],mult(r['Sheet']),sizes.get(r['Ref'],'TBD'),'No'] for r in pop))
def geom():
    for state in ('Packed','Deployed','Upgrade'):
        for r in get('chain/review/'+state+'_inventory.csv'):
            yield [state,r['Group'],r['Description'],r['Solids']]+[float(r[x+'max'])-float(r[x+'min']) for x in 'XYZ']
emit('Envelope','State|Group|Feature|Solids|X mm|Y mm|Z mm',geom())
def thermal():
    for output in [150,200,225]:
        for eta in [.85,.88,.92,.95]:
            loss=output*(1/eta-1)
            yield ['Local DC',output,eta,loss,30/loss,loss*1.10,'Study efficiency, ΔT 30 K, path 1.10 K/W']
    for output in [200,300,450,1500]:
        for eta in [.80,.91]:
            loss=output*(1/eta-1)
            yield ['AC conversion',output,eta,loss,30/loss, '', 'Sensitivity only. 80% system allowance and 91% illustrative inverter']
emit('Heat','Path|Output W|Efficiency|Loss W|30 K max K/W|Rise at 1.10 K/W|Basis',thermal())
emit('Joint','Through A|One pole mΩ|One pole loss W|Drop mV|30 K max K/W',
     ([i,r,i*i*r/1000,i*r,30000/(i*i*r)] for i in [14.48087,42.93478,62.750435,64,70] for r in [.1,.35,1]))
emit('Energy','C mF|V initial|V final|Net W|Usable J|Ideal time ms|Condition',
     ([cap,v,u,w,.5*cap/1000*abs(v*v-u*u),.5*cap*abs(v*v-u*u)/w,n] for cap in (120,180) for v,u,w,n in [(48,46,1975,'Load step'),(47.52,46,1975,'Low mean'),(48.9,49.8,2944,'Rejection with 200 mV rise reserved'),(48,50,2944,'Ideal rejection'),(46,48,220,'Recovery')]))
print('Trace',len(rows),'items. Independent checks',len(pop),'baseline refs')
