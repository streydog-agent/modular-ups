"""Freeze the P01 scope by checking every supplied allocation against its independent schedule."""
import csv
from pathlib import Path
from decimal import Decimal as D
from collections import Counter
import hashlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
B='manufacturing/pcba/'
I='consolidation/interfaces/'
W='manufacturing/harnesses/'
M='manufacturing/mechanical/'
C='manufacturing/custom-parts/'
P='manufacturing/purchasing/'
R='consolidation/controller/Parts.csv'
A='consolidation/source-integration/Population.csv'
# board revision, instrument-only, single-source, compact
CARDS={'Power':('R1',0,1,3),'Control':('R1',0,1,3),'Supervisor':('R0',1,0,1),
       'ClockHead':('S18-front',0,0,1),'Carrier':('I1',0,0,1),'Tail':('L3.2',0,0,1)}
OPEN={'Control':'JP602 R535 R546 R8405 R8408','Carrier':'R2504',
      'Supervisor':'R2627 R2628 R3120 R3121 R3122 R3123 R3220 R3221 R3222 R3223'}


def unique(rows,*names):
    out={}
    for row in rows:
        key=tuple(row[n] for n in names)
        if len(key)==1:key=key[0]
        assert key not in out, ('duplicate',key)
        out[key]=row
    return out


def load():
    paths=[B+x+'.csv' for x in 'Inventory Procurement Packages Unresolved OpenLinks Stack'.split()]
    paths+=[B+'HOLD/'+n+'/'+s+'.csv' for n in CARDS for s in ('Assembly','Pads')]
    paths += [I+'Parts.csv',I+'Assemblies.csv',I+'Pins.csv',M+'Order.csv',M+'Ownership.csv',M+'Totals.csv',
              C+'Order.csv',C+'Exceptions.csv',C+'RFQ.csv',W+'Parts.csv',W+'FixtureIndex.csv',W+'Cuts.csv',W+'Tooling.csv',R,A,
              'consolidation/review/Reservoir.csv','compact-kit/ECN.csv','compact-kit/PackedBoards.csv',
              'firmware/kit/Calibration.csv',P+'Evidence.csv',P+'Support.csv']
    return {p:list(csv.DictReader((ROOT/p).read_text(encoding='utf-8-sig').splitlines())) for p in paths}


def hashes(paths):
    for p in sorted(set(paths)):
        f=ROOT/p
        assert f.is_file() and ROOT in f.resolve().parents and f.stat().st_size>0,p
        yield dict(path=p,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),release='HOLD')


def validate(t):
    procure=unique(t[B+'Procurement.csv'],'board','reference')
    packs=unique(t[B+'Packages.csv'],'board','ref')
    cards=unique(t[B+'Inventory.csv'],'board')
    r1=unique(t[A],'board','reference')
    sup=unique(t[R],'Reference')
    assert set(cards)==set(CARDS) and len(procure)==765
    assert set(r1)=={k for k in procure if k[0] in ('Power','Control')}
    assert set(sup)=={r for b,r in procure if b=='Supervisor'}
    omitted={(b,r) for b,refs in OPEN.items() for r in refs.split()}
    assert {k for k,row in procure.items() if row['status']=='DNP'}==omitted
    assert Counter((r['board'],r['ref']) for r in t[B+'OpenLinks.csv'] if r['held_paste']=='0')==Counter({k:2 for k in omitted})
    assert set(packs)=={k for k,row in procure.items() if row['status']=='FIT'}
    for board,(revision,inst,single,compact) in CARDS.items():
        a=unique(t[B+'HOLD/'+board+'/Assembly.csv'],'reference')
        inv=cards[board]
        assert inv['rev']==revision and inv['release']=='HOLD'
        assert len(a)==int(inv['footprints']) and {r for b,r in procure if b==board}==set(a)
        assert sum(r['status']=='FIT' for r in a.values())==int(inv['fitted'])
        for ref,row in a.items():
            key=board,ref
            item=procure[key]
            assert {k:row[k] for k in item}==item,('assembly mismatch',key)
            assert item['revision']==revision and item['approved_alternative']=='NONE' and item['release']=='HOLD'
            assert item['owner']==('I1' if board=='Carrier' else 'PCBA')
            fitted=item['status']=='FIT'
            assert item['status'] in ['LAND','FIT','DNP']
            assert tuple(int(item[v]) for v in ['instrument_review','single_review','compact_review','expansion_active'])==(
                (inst,single,compact,0) if fitted else (0,0,0,0))
            if fitted:
                assert all(item[k]==packs[key][k] for k in ('footprint','candidate','release'))
            if board=='Supervisor':
                assert sup[ref]['Compact']==('PCB' if item['status']=='LAND' else item['status'])
                if fitted: assert sup[ref]['MPN']==item['candidate'] and sup[ref]['Qty']=='1'
            if key in r1:
                assert r1[key]['footprint']==item['footprint'] and r1[key]['value']==item['value']
                if fitted: assert (item['candidate'] or '-')==r1[key]['candidate']
    assert ('Power','C503') not in procure
    assert not {r for b,r in procure if b in ['Power','Control']} & {'C501','L501','R502','R8400'}
    assert {r['unit'] for r in t['compact-kit/PackedBoards.csv'] if r['ref']=='C502'}=={'Source1','Source2','Source3'}
    assert len(unique(t['compact-kit/ECN.csv'],'change'))==16
    for row in t['consolidation/review/Reservoir.csv']:
        if row['configuration'] in ('one source','compact','instrument only'):
            item=procure[row['PCB'],row['reference']]
            field={'compact':'compact_review','one source':'single_review','instrument only':'instrument_review'}[row['configuration']]
            assert row['quantity']==item[field] and row['value']==item['value']
    unresolved=unique(t[B+'Unresolved.csv'],'group')
    assert len(unresolved)==132 and sum(bool(x['research_lead']) for x in unresolved.values())==30
    assert len(unique(unresolved.values(),'value','footprint'))==132
    sites=set()
    for g,row in unresolved.items():
        total=0
        assert len(row['sites'].split())==int(row['locations'])
        for site in row['sites'].split():
            key=tuple(site.split('.'))
            assert key not in sites, ('duplicate placement',g,key)
            sites.add(key)
            item=procure[key]
            assert all(item[k]==row[k] for k in ['value','footprint','release'])
            total+=int(item['compact_review'])
        assert total==int(row['compact_qty'])
    assert sites=={k for k,row in procure.items() if row['status']=='FIT' and not row['candidate']}
    assert sum(int(r['compact_qty']) for r in unresolved.values())==833

    i1=unique(t[I+'Parts.csv'],'Ref')
    groups=unique(t[I+'Assemblies.csv'],'ID')
    assert len(i1)==1320 and len(groups)==21 and set(groups)=={r['Assembly'] for r in i1.values()}
    assert not {'C501','L501','C503'} & set(i1)
    for name,a in groups.items():
        rows=[r for r in i1.values() if r['Assembly']==name]
        for v in ('Instrument','Single','Compact','Expansion'):
            assert sum(int(r[v+'_qty']) for r in rows)==int(a[v+'_units'])
        assert sum(int(r['Compact_qty']) for r in rows if r['Kind']=='RFQ')==int(a['Compact_RFQ_units'])
        for row in rows:
            assert row['Status']=='HOLD'
            q=tuple(int(row[k+'_qty']) for k in ('Instrument','Single','Compact','Expansion'))
            if row['Kind'] in ('DNP','BOUNDARY','PORT'):
                assert q==(0,0,0,0)
            elif a['Population'] in ('station','jaw'): assert q==(0,1,3,14)
            elif a['Population']=='pod': assert q==(0,0,0,1)
            else: assert q in ((0,0,1,1),(0,0,1,0),(0,0,0,1))
    assert {k for k,r in i1.items() if r['Kind']=='BOUNDARY'}==set('M3501 R502 R8400 B1401 W2401'.split())
    assert all(i1[k]['Kind']=='DNP' for k in ('JP401','R5016','R2504'))
    assert i1['U2501']['MPN']==procure['Carrier','U2501']['candidate']=='iQE48017A120V-001-R'
    assert i1['PCB2501']['MPN']=='I1-60x42'
    assert i1['INV90001']['MPN']=='NTS-450-148US' and i1['INV90002']['Compact_qty']=='0'
    assert all(i1['C210'+str(j)]['MPN']=='LLS1K682MELB' for j in range(1,7))

    hardware=unique(t[M+'Order.csv'],'id')
    owner=unique(t[M+'Ownership.csv'],'id')
    assert len(hardware)==139 and 'M3501' not in hardware
    assert {k for k,r in owner.items() if r['order_treatment']=='unpriced'}==set('K-AD1 K-AD2 K-AD3 K-AD4 K-TR1 K-RET'.split())
    for key,r in hardware.items():
        assert int(r['compact_qty'])==3*int(r['per_source'])+int(r['head'])+int(r['other'])
        assert D(r['unit_USD'])*int(r['compact_qty'])==D(r['installed_USD']) and D(r['unit_USD'])*int(r['spares'])==D(r['spare_USD'])
        assert r['rev'] in ['M01','K01'] and r['status']=='HOLD'
        if key in owner and owner[key]['order_treatment']=='Order.csv':
            assert owner[key]['quantity_compact']==r['compact_qty']
    assert {k for k,r in hardware.items() if not D(r['unit_USD'])}=={'H23'}
    for summary in t[M+'Totals.csv']:
        subset=[r for r in hardware.values() if summary['scope'] in (r['type'],'ALL')]
        assert len(subset)==int(summary['unique_ids'])
        for k,j in [('compact_qty','quantity'),('spares','spares'),('installed_USD','installed_USD'),('spare_USD','spare_USD')]:
            assert sum(D(r[k]) for r in subset)==D(summary[j])
    assert sum(D(r['installed_USD']) for r in hardware.values())==D('6129.24')
    assert sum(D(r['spare_USD']) for r in hardware.values())==D('123.56')
    custom=unique(t[C+'Order.csv'],'id')
    assert list(custom)==['CP-L501']
    assert custom['CP-L501']['rev']=='C01' and custom['CP-L501']['status']=='HOLD'
    assert [custom['CP-L501'][v+'_qty'] for v in ('instrument','single','compact','expansion')]==['0','1','3','0']
    wire=unique(t[W+'Parts.csv'],'Ref')
    assert len(wire)==73 and sum(r['Owner']=='Harness' for r in wire.values())==67
    assert {k for k,r in wire.items() if r['Kind']=='REFERENCE'}=={'SH-LF-02','T08','T09','M2503'}
    assert {k for k,r in wire.items() if r['Kind']=='TOOL'}=={'H08-S','H08-T'}
    for ref,r in wire.items():
        assert r['Status']=='HOLD' and r['Released_qty']=='0'
        if r['Owner']!='Harness':assert all(D(r[v+'_qty'])==0 for v in ('Compact','Single','Instrument','Expansion'))
        elif ref=='H07-P':assert r['Compact_qty']=='0'
        else:
            assert D(r['Compact_qty'])>0 and D(r['Instrument_qty'])==0
            if D(r['Single_qty']):assert D(r['Compact_qty'])==3*D(r['Single_qty'])
    cuts=t[W+'Cuts.csv']
    for key,n in [('H05-30',3),('H03-26',1)]:
        assert D(wire[key]['Compact_qty'])==n*sum(D(r['Target_mm']) for r in cuts if r['Stock_ID']==key)
    assert {r['Stock_ID'] for r in cuts}<=wire.keys()
    assert len(unique(t[W+'FixtureIndex.csv'],'Fixture'))==15
    assert len(unique(t[W+'Tooling.csv'],'Process'))==13
    assert len(unique(t['firmware/kit/Calibration.csv'],'channel'))==15
    assert len(unique(t[P+'Evidence.csv'],'id'))==82
    return True
