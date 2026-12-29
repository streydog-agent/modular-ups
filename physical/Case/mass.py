"""Packed weight ledger. Densities and explicit gaps are preliminary inputs."""
from collections import defaultdict
from tempfile import TemporaryDirectory
from datum import *
from composition import tab
from pan import bowl,lid,shelf
from clamp import jaw,blind
from loom import bundle
from breakout import breakout,mouth
from nests import cradles
from sources import catalogue
from bearings import yoke

# kg per completed assembly, including all once-only hardware. Per S01 here
# means one third of the entire packed row. Do not count its key again.
DESIGN={'Station':1.90,'LoadBranch':1.40,'LoadOEM':2.60,'LoadAdapter':1.60,
        'Deck':3.80,'Shell':2.90}
UNITS={k:(3 if k=='Station' else 1) for k in DESIGN}
TOTAL=sum(a*UNITS[k] for k,a in DESIGN.items())
assert abs(TOTAL-18.)<1.e-6


def density(stock):
    # g/cm³. Gross density of incomplete envelopes is an assumption.
    s=stock.lower()
    if s=='oem': return 0.  # account for intact appliance by kg below
    if 'mppe' in s: return 4.95
    if 'sjeoow' in s: return 2.0
    if 'insulated cu' in s or 'awg cu' in s or 'stranded cu' in s: return 3.6
    if 'brass' in s: return 8.55
    if any(t in s for t in ('copper',' cu','c110','tinned lead')): return 8.96
    if any(t in s for t in ('5052','6061','aluminium','die casting')): return 2.70
    if any(t in s for t in ('steel','stainless',' ss','301 ','302 ','17-4','alloy',
                             'lap joint','ferrule','sac305','zinc plated','tin plated')): return 7.95
    if 'ceramic' in s: return 3.60
    if 'plated metal' in s: return 4.0
    if any(t in s for t in ('pps','fr-4','gf30','glass-filled','abb body','omron')): return 1.70
    if any(t in s for t in ('terminal','contact block')): return 3.0
    return 1.25


def home(k,layer):
    if layer=='Stations':
        return 'Station'
    if layer=='Inverter':
        if k in ('LoadBranch','LoadStored'): return 'LoadBranch'
        if k=='LoadOEM': return 'LoadOEM'
        return 'LoadAdapter'
    return 'Shell' if layer in ('Base','Lid') else 'Deck'


def extra():
    # All provisional quantities below are grams per kit.
    yield 'Station','Power PCB populated',3*380.
    yield 'Station','Control PCB populated',3*195.
    yield 'Station','Harness, joins and local additions',3*175.
    yield 'LoadOEM','Complete inverter appliance',1500.
    yield 'LoadAdapter','Populated Inverter board',175.
    yield 'LoadAdapter','Additional adapter mount and leads',315.
    yield 'LoadBranch','QF sockets, bonds and grip',50.
    yield 'Deck','Secondary bonding, finishes and clips',150.
    yield 'Shell','Secondary bonding, finishes and joints',140.


def packed_items():
    for m in (bowl(),lid(),shelf(),jaw(0),jaw(1),blind(),cradles()):
        yield m
    for i in (0,1):
        yield breakout(i)[0]
        yield mouth(i,'Packed')[0]
        yield bundle('Packed',i)[0]


def ledger():
    data=defaultdict(list)
    custom=set()
    for r in catalogue():
        data[r['Assembly']].append((r['Material'],float(r['Volume_mm3'])))
        if r['Assembly']=='LoadOEM' and r['Instance'].startswith('ShoeBar') and float(r['Z1_mm'])>86.4:
            custom.add(r['Instance'])
    for m in packed_items():
        assert m.name not in data,m.name
        data[m.name]=[(p.material,p.shape.Volume) for p in m.items.values()]
    if not custom:
        data['LoadOEM add']=[(SS,yoke(i).Volume) for i in range(1,5)]
    else:
        assert len(custom)==4
    consumed=defaultdict(int)
    assigned={}
    for ref,k,f,layer in tab('Packed'):
        if k in ('Power','Control','Inverter'):
            continue
        assert k in data,(ref,k)
        consumed[k]+=1
        owner=home(k,layer)
        assert assigned.setdefault(k,owner)==owner
    if not custom:
        consumed['LoadOEM add']=1
        assigned['LoadOEM add']='LoadOEM'
    groups=defaultdict(float)
    for k,count in consumed.items():
        for stock,mm3 in data[k]:
            groups[assigned[k],k,stock]+=count*mm3
    for (owner,k,stock),volume in sorted(groups.items()):
        rho=density(stock)
        yield owner,k,stock,round(volume,3),rho,round(rho*volume/1000.,4)
    for owner,part,g in extra():
        yield owner,part,'allowance','','',g


def table(directory):
    totals=defaultdict(float)
    with (directory/'Mass.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Group','Assembly','Stock','Kit_mm3','Trial_g_per_cc','Kit_g'])
        for row in ledger():
            totals[row[0]]+=row[-1]
            w.writerow(row)
    for k,g in sorted(totals.items()):
        a=g/UNITS[k]/1000.
        print(k,UNITS[k],'x',round(a,3),'kg versus assigned',DESIGN[k],flush=True)
    print('Computed',round(sum(totals.values())/1000.,3),'kg. Working screen',TOTAL)
    assert all(totals[k]/UNITS[k]<=1000.*limit for k,limit in DESIGN.items())


if __name__=='__main__':
    if '--write' in sys.argv:
        table(HERE)
    else:
        with TemporaryDirectory() as d:
            table(Path(d))
            assert (Path(d)/'Mass.csv').read_bytes()==(HERE/'Mass.csv').read_bytes()
