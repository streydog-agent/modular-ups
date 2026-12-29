"""Load build ledger and one-kit trial mass. Excludes duplicate pose records."""
from pathlib import Path
import csv
import io
from collections import defaultdict
import sys

ROOT=Path(__file__).resolve().parent
SIDES=('INV','INVguard','INVlock','INVrear')
HOLD='HOLD'
BASE='LoadAdapter'
FULL='LoadBranch'
OEM='LoadOEM'
BOARD='Inverter/Inverter.step'
OWNER={'LoadStored':FULL,'LoadParking':BASE,'Braces':'Case tools'}
BILL='Part Description Material Operation Qty Unit Instances Detail State'
WEIGHT='Budget Assembly Instance Part Count Method Trial_g State'
NOTE='Class Nominal_g Added_g UpperTrial_g CaseInput_g SpareToTrial_g State'
DIRECT='Load/Exchange/LoadParts.csv'

def load(name):
    with (ROOT/name).open(newline='') as f:return list(csv.DictReader(f))

def store(name,header,rows,edit):
    data=io.StringIO()
    w=csv.writer(data,lineterminator='\n')
    w.writerow(header.split())
    w.writerows(rows)
    path=ROOT/name
    if edit:path.write_text(data.getvalue())
    assert path.read_text()==data.getvalue(),path

def units():
    return [r for r in load('Exchange/LoadParts.csv') if r['Assembly']!='LoadExpanded']

def sale(edit):
    groups=defaultdict(list)
    register=units()
    for item in register:
        k=item['Instance']
        sku=item['Part']
        if sku.startswith('Included with'):continue
        if item['Process']=='cut and terminate':continue
        groups[sku].append(item)
    seen=set()
    def known(items):
        tags=[r['Instance'] for r in items]
        for k in tags:assert k not in seen,k
        seen.update(tags)
        return ' '.join(tags)
    stock={r['Part'] for r in load('Stock.csv')}
    for key,items in sorted(groups.items()):
        u=items[0]
        job=u['Process']
        cause=u['Description']
        source=DIRECT
        quantity=len(items)
        unit='ea'
        if key in stock:
            source='Load/Flats/'+key+'.dxf + Stock, Pierce, Brake'
            if u['Material'] not in ('304 SS','5052-H32','301 1/2 hard'):
                job='route or knife'
        if job=='solder':
            quantity=round(sum(float(r['Volume_mm3']) for r in items),3)
            cause='SAC305 occupied metal in 20 joint envelopes'
            source='Wiring.md'
            unit='mm3'
        elif key in ('LD-32L','LD-32R','LD-42C','LD-126'):
            unit='pair'
        if job=='supplier':
            source='Sources.csv, Hardware.md and Wiring.md'
        yield (key,cause,u['Material'],job,quantity,unit,known(items),source,HOLD)
    # Cable stock is counted at the reel, not by displayed sections.
    runs=load('ControlStock.csv')
    by=defaultdict(list)
    for w in runs:by[(w['Series'],w['Colour'])].append(w)
    def wire(tags):
        hit=[r for r in register if r['Instance'] in tags]
        assert len(hit)==len(tags),(tags,hit)
        return known(hit)
    for (n,c),items in sorted(by.items()):
        yield ('Alpha '+n+' '+c,'Conductors incl. 12 mm trial allowance per piece',
               items[0]['AWG']+' AWG MPPE','cut and terminate',
               sum(int(r['TrialBlank_mm']) for r in items),'mm',
               wire([r['Piece'] for r in items]),'ControlStock.csv',HOLD)
    yield ('Alpha 6718 GN/YL','Permanent PE jumper incl. 12 mm trial allowance',
           '12 AWG MPPE','cut and terminate',706,'mm',wire(['FG']),'AcStock.csv',HOLD)
    yield ('Southwire 550396','Continuous green with L and N cut only at QF',
           '12/3 SJEOOW 65/30 class K','prepare after lay trial',1,'run',
           wire(['OEM_L','OEM_N','LOAD_L','LOAD_N','W90001','Inlet','Outlet','Sleeve1','Sleeve2']),
           'AcStock.csv, 1784.6879 mm at unity lay plus trim',HOLD)
    expected={r['Instance'] for r in register
              if not r['Part'].startswith('Included with') or r['Process']=='cut and terminate'}
    assert seen==expected,(seen-expected,expected-seen)
    yield ('LD-105','Anti-tip service hook','FR4 G10 1.80','route',2,'ea',
           'AntiTip1 AntiTip2','Load/Flats/LD-105.dxf + Exchange/Braces.step',HOLD)
    yield ('C4','Populated 73 × 28 carrier','FR4','PCB',1,'asm','PCB',
           'Inverter/Assembly.csv and Inverter/README.md',HOLD)
    for step in SIDES:
        yield (step,'Station-built joint, charged once to Load','mixed','subassembly',1,'asm',
               step,'Station/BOM.csv QtyLoadDock and Takeoff.csv',HOLD)
    yield ('LD-ADH','Consumables beyond fitted pads. Qualify process before sizing',
           'primer, seal, structural adhesive, weld filler, markers','shop usage',1,
           'set','all','Manufacture.md',HOLD)

def density(m):
    v=m.lower()
    for key,r in [(('302 spring','301 ','17-4','304 ss','steel','alloy','serrated',
                      'zinc plated','tin plated'),7.95),
            (('sac305',),7.38),(('aluminium','5052','6061'),2.70),
            (('brass',),8.55),(('copper','tinned','-plated cu'),8.96),
            (('ceramic',),3.60),(('fr4','fr-4','friction'),1.85),
            (('fep',),2.15),(('pps','glass-filled','pbt-gf'),1.68),
            (('nylon','electrical'),1.48)]:
        if any(t in v for t in key):return r
    return 1.25

def weights():
    lines=units()
    from_wire={r['Piece']:r for r in load('ControlStock.csv')}
    installed=set()
    # Use complete supplier mass where available. Never also count a
    # housing, terminal, foot, cover or screw supplied as part of the device.
    def row(g,method):
        return [owner,asm,name,item,1 if g else 0,method,round(g,4),HOLD]
    for u in lines:
        asm=u['Assembly']
        owner=OWNER.get(asm,asm)
        name=u['Instance']
        item=u['Part']
        cc=float(u['Volume_mm3'])*.001
        kind=u['Material']
        if name=='INV90001':
            yield row(1660.,'US packing entry, NTS-450-SPEC. Treat as estimate only.')
        elif name=='QF90001':
            yield row(244.,'ABB product record')
        elif item=='D4NS-1BF':
            yield row(106.,'Omron D4NS-1CF approx 96 + 10 g trial')
        elif item in ('ZB4BS844','ZB4BZ009','ZBE102'):
            yield row({'ZB4BS844':73.,'ZB4BZ009':6.,'ZBE102':11.}[item],'Schneider net entry')
        elif item in ('Included with body','Included with INV90001','Included with QF90001',
                       'Included with D4NS-1BF','Included with ZBE102','Included with head'):
            yield row(0.,'Within supplier item')
        elif name in ('Inlet','Outlet','Sleeve1','Sleeve2'):
            yield row(183.*cc/(3.14159265359*5.60**2),'SJEOOW 183 kg/km, full jacket section only')
        elif name in ('OEM_L','OEM_N','LOAD_L','LOAD_N','W90001'):
            yield row(cc*3.55,'Insulated 12 AWG core, trial 3.55 g/cm3')
        elif name in from_wire or name=='FG':
            awg=int(from_wire[name]['AWG']) if name!='FG' else 12
            g={10:54.,12:35.,20:5.9,24:2.8}[awg]
            length=float(from_wire[name]['Centreline_mm']) if name!='FG' else 693.0316
            yield row(length*.001*g,'MPPE/Cu trial '+str(g)+' g/m')
        else:
            d=density(kind)
            yield row(d*cc,'Model volume × '+str(d)+' g/cm3')
        installed.add(name)
    assert len(installed)==len(lines)
    yield [BASE,'Inverter','PCB','C4',1,'Trial tally including terminals',24.,HOLD]
    for step in SIDES:
        p=[r for r in load('../Station/Exchange/Parts.csv') if r['Assembly']==step]
        assert p,step
        g=sum(density(r['Material'])*float(r['Volume_mm3'])/1000 for r in p)
        yield [BASE,step,step,step,1,'Station exported volumes, same trial densities',round(g,4),HOLD]
    s=next(r for r in load('Stock.csv') if r['Part']=='LD-105')
    yield ['Case tools','Braces','AntiTip1 AntiTip2','LD-105',2,'Both laminates, 1.85 g/cm3',
           round(2.*1.85*1.8*float(s['Area_mm2'])*.001,4),HOLD]

def summary(table):
    for name,test,extra in [(BASE,1600.,40.),(OEM,2600.,45.),(FULL,1400.,45.),('Case tools',None,1.)]:
        g=sum(r[-2] for r in table if r[0]==name)
        trial=1.1*g+extra
        yield [name,round(g,1),extra,round(trial,1),test or '',round(test-trial,1) if test else '',HOLD]

if __name__=='__main__':
    save='--write' in sys.argv
    rows=list(sale(save))
    store('BOM.csv',BILL,rows,save)
    records=list(weights())
    study=list(summary(records))
    store('Weight.csv',WEIGHT,records,save)
    store('Budget.csv',NOTE,study,save)
    print('Purchasing and make rows',len(rows))
    for k in study:print(*k)
