"""One SharedHead only. Frozen public price observations and explicit RFQ gaps.
No ordering, availability or authority. Aggregate kit quantities before purchase.
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path
from decimal import Decimal
from math import ceil

ROOT = Path(__file__).resolve().parent
ALIASES = {'F2101':'#60', 'R2101':'#60', 'K2501':'K2501', 'F2501':'F2501',
           'R2501':'R2501','U91001':'U2501'}
DNP = {'R2504','R91199','R91299'}


def read(name):
    with (ROOT/name).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream))


def unit(d,n):
    tiers=[(int(k),Decimal(x)) for k,x in (p.split('@') for p in d['USD_each'].split())]
    steps=int(d['increment'])
    qty=ceil(max(n,int(d['moq']),min(k for k,_ in tiers))/steps)*steps
    price=max((k,v) for k,v in tiers if k<=qty)[1]
    return price*qty,qty,price


def commercial(parts):
    before = {r['Ref']:r for r in read('Before.csv')}
    now = {r['Ref']:r for r in parts}
    changes=[]
    for ref in sorted(before.keys()|now.keys()):
        a,b=before.get(ref,{}),now.get(ref,{})
        old,new = (r.get('Candidate_MPN','') for r in (a,b))
        action = ('retire' if not b else 'new' if not a else
                  'retain' if old==new and a['Units_per_head']==b['Units_per_head'] else 'replace')
        changes.append(dict(ref=ref,action=action,previous=old,current=new,
            old_qty=a.get('Units_per_head',0),new_qty=b.get('Units_per_head',0),
            account=ALIASES.get(ref,'absent' if ref in DNP else 'T4')))
    assert {d['ref']for d in changes if d['action']=='retire'}=={'X91012','X91013','X91100'}
    sites = defaultdict(list)
    count = Counter()
    for r in parts:
        ref=r['Ref']
        if ref in DNP:
            assert r['Units_per_head']=='0'
            continue
        if ALIASES.get(ref)=='#60':
            assert r['Candidate_MPN']=='OPEN'
            continue
        k=r['Candidate_MPN']
        n=int(r['Units_per_head'])
        sites[k].append(ref+(f'×{n}' if n>1 else ''))
        count[k]+=n
    assert len(parts)==393 and sum(count.values())==392 and len(count)==112
    ledger=[]
    rates=read('Estimates.csv')
    index=defaultdict(list)
    for d in read('Catalog.csv'):
        assert d['mpn'] in sites and len(d['sha256'])==64 and d['url'].startswith('https://')
        index[d['mpn']].append(d)
    for k,quantity in sorted(count.items()):
        choices=sorted(((unit(d,quantity),d) for d in index[k]),
            key=lambda pair:(pair[0],pair[1]['vendor'],pair[1]['sku']))
        total,n,piece=(None,None,None)
        chosen={}
        if choices:
            (total,n,piece),chosen=choices[0]
        rate = ''
        if n and n<=max(10,quantity):
            basis = 'observed tier'
            low=plan=high=total
        else:
            source,=[r for r in rates if k.startswith(r['family'])]
            rate=source['family']
            basis='reel only' if n else 'RFQ'
            low,plan,high=[quantity*Decimal(source[f]) for f in ('low','plan','high')]
        ledger.append(dict(mpn=k,units=quantity,refs=' '.join(sorted(sites[k])),
            basis=basis,scale=rate,vendor=chosen.get('vendor',''),sku=chosen.get('sku',''),
            stock=chosen.get('stock',''),order_qty=n,price_USD=piece,
            order_USD=total,low_USD=low,plan_USD=plan,high_USD=high,
            url=chosen.get('url','')))
    subtotals=[]
    for label,selected in [('exact tier',[r for r in ledger if r['basis']=='observed tier']),
                           ('allowance',[r for r in ledger if r['basis']!='observed tier']),
                           ('head parts',ledger),
                           ('excluding brick',[r for r in ledger if r['refs']!='U91001']),
                           ('MPNs unique to added sites',[r for r in ledger if all(
                              s.split('×')[0] not in before for s in r['refs'].split())])]:
        totals = {f+'_USD':sum(r[f+'_USD']for r in selected) for f in ('low','plan','high')}
        subtotals.append(dict(scope=label,mpns=len(selected),pieces=sum(r['units']for r in selected),**totals))
    return {'Changes':changes,'Prices':ledger,'Subtotals':subtotals}
