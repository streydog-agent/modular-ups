"""P01 portable audit. Tests accounting and HOLD behavior without network or write access."""
from collections import Counter
from copy import deepcopy
from datetime import date
from decimal import Decimal as D
import re
import sys
from build import HERE,B,I,C,M,P,W,ROOT,CARDS,SCENARIOS,load,validate,generate,render,unique,price
from compare import screen
from screens import prior,pin_checks


def audit(data):
    for rows in data.values():
        for r in rows:
            assert r.get('status',r.get('release'))=='HOLD'
            assert all(str(r.get(k,0))=='0' for k in ('release_qty','expansion_active','active_qty'))
            assert r.get('approved_substitute','NONE')=='NONE'
    order=unique(data['Order.csv'],'line')
    gaps=unique(data['Gaps.csv'],'line')
    sites=unique(data['Allocation.csv'],'id')
    assert len(sites)==1799 and len(order)==808 and set(gaps)=={'Gap.C501','Gap.M3501'}
    assert not set(order)&set(gaps)
    assert sum(r['kit_USD'] for r in gaps.values())==69
    item_sites=[]
    for key,row in {**order,**gaps}.items():
        assert row['quote_status']=='NOT REQUESTED' and row['supplier_MOQ']==row['supplier_multiple']=='UNKNOWN'
        assert row['availability']==row['lead_days']=='UNKNOWN' and row['currency']=='USD'
        group=[sites[s] for s in row['sites'].split()]
        assert all(r['line']==key and r['scope']==row['scope'] and r['unit']==row['unit'] for r in group)
        item_sites.extend(r['id'] for r in group)
        for v in SCENARIOS:
            net=sum(r[v] for r in group)
            q=row[v+'_plan']
            step=row['plan_multiple']
            assert net==row[v+'_required']
            if net:
                assert q>=row['plan_MOQ'] and q>=net and q%step==0 and q-step<max(net,row['plan_MOQ'])
            else:assert not q
            assert row[v+'_USD']==price(q*row[v+'_unit_USD'])
    assert Counter(item_sites)==Counter(sites.keys())
    for s in sites.values():
        assert s['kit']==3*s['prototype']+s['common']
        assert s['common']>=0 and (not s['spares'] or s['owner']=='K01')
        assert s['instrument']<=s['common']
    for key,q in {'P.Power.C502':3,'I.PCB2501':1,'I.U2501':1,'I.INV90001':1,'M.T08':1,'M.T09':1,
                  'M.SH-LF-02':6,'M.B1401':3,'CP-L501':3,'W.H01-P':3,'W.H01-N':3,'W.H01-T':6,
                  'W.H01-RT':12,'W.H02-TH':12,'W.H04-TS':6,'P.Control.R501':3,'M.H23':1}.items():
        assert sites[key]['kit']==q
    assert not {s['ref'] for s in sites.values() if s['scope']=='Product'}&set(
        'C501 C503 R502 R8400 INV90002 H07-P H08-S H08-T M3501 JP602 R8405 R8408'.split())
    assert order['Cat.APL90A821LH080']['prototype_required']==1
    assert order['Cat.LLS1K682MELB']['kit_required']==6
    assert 'Cat.WSK25122L000DEA' not in order
    assert sum(s['kit'] for s in sites.values() if s['owner']=='PCBA')==1248
    assert sum(r['kit_required'] for r in order.values() if r['packet']=='Bare')==10
    assert len(unique(data['AVL.csv'],'candidate'))==168
    assert len(unique(data['PinChecks.csv'],'board','ref'))==33
    assert len(unique(data['Actions.csv'],'id'))==36
    packets=[r for name,rows in data.items() if name.startswith('Packets/') for r in rows]
    assert set(unique(packets,'line'))==set(order)
    assert len({r['packet'] for r in packets})==14
    for r in packets:
        assert r['kit_required']==order[r['line']]['kit_required'] and not r['supplier'] and not r['unit_price']
    for state,count,pieces in [('TABLE',33,269),('GRAMMAR',47,280),('PRIOR',28,173),('DESIGN',24,111)]:
        subset=[r for r in data['Leads.csv'] if r['review']==state]
        assert len(subset)==count and sum(int(x['compact_qty']) for x in subset)==pieces
        assert all(bool(x['study_code'])==(state!='DESIGN') for x in subset)
    expanded=data['ExpansionStudy.csv']
    assert len(unique(expanded,'owner','ref'))==1174
    assert sum(r['study_qty'] for r in expanded if r['owner']=='I1')==7480
    assert sum(r['study_qty'] for r in expanded if r['owner']=='Harness' and r['unit']=='ea')==1355
    assert sum(r['study_qty'] for r in expanded if r['unit']=='mm')==D('20235.114')
    totals=unique(data['Totals.csv'],'variant','group')
    for v,amount,lines,ea,mm in [('instrument','260.15',36,192,'0'),('prototype','7753.09',472,1033,'1413.503'),
                               ('kit','32365.03',808,4195,'4686.581'),('spares','123.56',15,29,'0')]:
        r=totals[v,'PRODUCT']
        assert (r['lines'],r['ea_required'],r['mm_required'])==(lines,ea,D(mm))
        assert r['plan_USD']==D(amount)==sum(x[v+'_USD'] for x in order.values())
    bridge=data['Bridge.csv']
    assert sum(x['kit_plan_USD'] for x in bridge)==D('32365.03')
    assert sum(x['upstream_USD'] for x in bridge)==D('7633.54')
    for r in bridge:
        assert r['kit_plan_USD']==sum(r[k] for k in (
            'upstream_USD','new_allowance_USD','shared_rate_delta_USD','pack_delta_USD'))
    parts=data['Partitions.csv']
    assert len(unique(parts,'partition'))==20 and sum(r['host_ea'] for r in parts)==37
    assert sum(int(r['kit_RFQ_ea']) for r in parts)==607
    assert sum(r['full_coverage_credit_USD'] for r in parts)==D('16637.20')
    covered=[s for x in parts for s in (x['host_id']+' '+x['other_site_ids']).split()]
    assert Counter(covered)==Counter(k for k,s in sites.items() if s['owner']=='I1')
    support=unique(data['Bench.csv'],'id')
    assert len(support)==39 and sum(not r['kit_USD'] for r in support.values())==18
    for j,v in enumerate(SCENARIOS[:3],1):
        cards=load_inventory()
        fitted=sum(CARDS[k][j]*int(r['fitted']) for k,r in cards.items())
        smt=sum(CARDS[k][j]*int(r['smt']) for k,r in cards.items())
        assert int(support['ASSY-SMT'][v])==smt and int(support['ASSY-THT'][v])==fitted-smt
        assert int(support['FAB-CAM'][v])==sum(bool(CARDS[k][j]) for k in cards)
        assert int(support['ASSY-SET'][v])==sum(bool(CARDS[k][j]) and int(r['smt'])>0 for k,r in cards.items())


def load_inventory():
    from compare import read
    return unique(read(ROOT/(B+'Inventory.csv')),'board')


def reject(test,*args):
    try:test(*args)
    except (ValueError,AssertionError,KeyError):return
    raise AssertionError('Accepted a negative case for '+test.__name__)


def faults(t,data):
    # Isolated in-memory edits exercise source guards even if an editor tried a full rebuild.
    cases=[
      (B+'Procurement.csv','reference','C502','compact_review','2',validate),
      (B+'Procurement.csv','reference','JP602','status','FIT',validate),
      (B+'Inventory.csv','board','Control','rev','C',validate),
      (B+'Unresolved.csv','group','M010','research_lead','OTHER',prior),
      (B+'Unresolved.csv','group','M026','sites','Power.C504',validate),
      (B+'HOLD/Power/Pads.csv','ref','C502','net','/PGND',lambda m:list(pin_checks(m))),
      (I+'Parts.csv','Ref','R8400','Compact_qty','3',validate),
      (I+'Parts.csv','Ref','INV90002','Compact_qty','1',validate),
      (M+'Order.csv','id','B1401','compact_qty','6',validate),
      (W+'Parts.csv','Ref','H01-RT','Released_qty','1',validate),
      (W+'Parts.csv','Ref','H05-30','Compact_qty','3',validate),
      (C+'Order.csv','id','CP-L501','rev','Q01',validate)]
    for path,key,value,field,changed,test in cases:
        rows=deepcopy(t[path])
        row=next(r for r in rows if r[key]==value)
        assert row[field]!=changed
        row[field]=changed
        reject(test,{**t,path:rows})
    for path in [I+'Parts.csv',M+'Order.csv',W+'Parts.csv',B+'Procurement.csv',C+'Order.csv']:
        rows=t[path]
        reject(validate,{**t,path:rows[:-1]})
        reject(validate,{**t,path:rows+rows[:1]})
    first=data['Order.csv'][0]
    for patch in ({'release_qty':1},{'kit_plan':0},{'kit_USD':0},{'approved_substitute':'GUESS'}):
        reject(audit,{**data,'Order.csv':[{**first,**patch}]+data['Order.csv'][1:]})
    return len(cases)+14


def quote_tests(data):
    # Synthetic data only. One kit needs three parts. MOQ 4, multiple 3 => six priced.
    master=[{k:str(v) for k,v in line.items()} for line in data['Packets/Mouser.csv']]
    reply=dict(master[0],supplier='Fixture',offered_code='APL90A821LH080',quote_id='dummy',
               quote_date='2026-12-25',valid_until='2026-12-27',MOQ='4',multiple='3',
               unit_price='2.59',availability='6',lead_days='2',deviation='NONE',evidence='fixture')
    day=date(2026,12,26)
    assert screen(master,[reply],'kit',day)==(1,D('15.54'))
    checks={'availability':'5','MOQ':'0','multiple':'','unit_price':'','lead_days':'-1',
            'valid_until':'2026-12-25','offered_code':'ALTERNATE','deviation':'OTHER','kit_required':'4',
            'release_qty':'1','status':'OK','evidence':'','quote_id':''}
    for k,v in checks.items():reject(screen,master,[{**reply,k:v}],'kit',day)
    reject(screen,master,[],'kit',day)
    reject(screen,master,[reply,reply],'kit',day)
    return len(checks)+2


def main():
    if not __debug__:raise SystemExit('Assertions required')
    if sys.argv[1:] not in ([],['--check-release']):raise SystemExit('Use verify.py [--check-release]')
    t=load()
    for d in t[P+'Evidence.csv']:
        assert re.fullmatch('[a-f0-9]{64}',d['pdf_sha256']) and d['url'].startswith('https://') and d['status']=='HOLD'
    data=generate(t)
    audit(data)
    count=faults(t,data)+quote_tests(data)
    files=render(data)
    assert {str(x.relative_to(HERE)) for x in (HERE/'Packets').glob('*.csv')}=={n for n in files if n.startswith('Packets/')}
    for name,content in files.items():
        assert (HERE/name).read_bytes()==content.encode('utf-8'),('stale',name)
    for name in ['README.md','Packets.md','reader.html.in']:
        src=(HERE/name).read_text(encoding='utf-8')
        for link in re.findall(r'\]\(([^)]+)\)|href="([A-Za-z0-9./_-]+)"',src):
            path=''.join(link).split('#')[0]
            if path and not path.startswith('https://'):assert (HERE/path).exists(),(name,path)
    print(f'P01 PASS. {len(files)} generated files. {count} rejection tests. 808 product lines, 14 draft packets.')
    print('Dry run only. 10 boards, 1249 placements, 3 APL90. Approx USD 32.4k before bench and gaps.')
    if '--check-release' in sys.argv:
        raise SystemExit('HOLD. No approvals. 808 unquoted lines, 132 missing PCBA codes, 607 I1 RFQ units, 2 gaps, 18 open support costs. Authorized quantity zero.')


if __name__=='__main__':
    main()
