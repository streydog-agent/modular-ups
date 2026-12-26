"""Integrate the frozen one-kit studies. Standard library, USD, no purchasing actions."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from hashlib import sha256
import io
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PUR = HERE.parents[2] / 'manufacturing' / 'purchasing'
DOMAINS = ('boards', 'hardware', 'power')
HOLD = dict(release_qty='0', status='HOLD')
ZERO = D('0.00')


def require(test, label):
    if not test:
        raise ValueError(label)


def money(x):
    return D(x).quantize(D('.01'), rounding=ROUND_HALF_UP)


def total(rows, key):
    return sum((D(r[key]) for r in rows), ZERO)


def unique(rows, key):
    result = {r[key]: r for r in rows}
    require(len(rows) == len(result) and '' not in result, 'duplicate or blank ' + key)
    return result


def joined(items):
    return ' '.join(sorted(set(items)))


def inputs():
    result = {}
    for name in ('Order', 'Gaps', 'Allocation', 'Bridge', 'Bench'):
        result[name] = PUR / (name + '.csv')
    for name in DOMAINS:
        result[name] = HERE.parent / name / 'Prices.csv'
    for name in ('Listings', 'Fabrication', 'Assembly'):
        result[name] = HERE.parent / 'boards' / (name + '.csv')
    return result


def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def band(s):
    if s['id'] == 'I.PCB2501':
        return 'Board fabrication'
    if s['owner'] == 'I1' and s['kind'] == 'RFQ':
        for prefix, name in [('U', 'function internals'), ('K', 'contact devices'), ('INT', 'host conversion')]:
            if s['ref'].startswith(prefix):
                return 'I1 ' + name
        return 'I1 other RFQs'
    return {'PCB': 'Board fabrication', 'C01': 'Finished reactor', 'K01': 'Housing and transport',
            'PCBA': 'Routed placements', 'Harness': 'Harness and clamps',
            'Gap': 'Gap', 'I1': 'I1 specified parts'}[s['owner']]


def domain(s):
    if s['owner'] in {'PCB','PCBA'} or s['id'] in {'I.PCB2501','I.U2501'}:
        return 'boards'
    if s['owner'] in {'Harness','K01'} or s['id'] == 'Gap.M3501':
        return 'hardware'
    return 'power'


def ledger(data):
    lines = unique(data['Order'] + data['Gaps'], 'line')
    sites = unique(data['Allocation'], 'id')
    require((len(data['Order']), len(data['Gaps']), len(sites)) == (808, 2, 1799), 'ledger size')
    for row in list(sites.values()) + list(lines.values()) + data['Bridge'] + data['Bench']:
        require(all(row[k] == v for k,v in HOLD.items()), 'authority')
    by_line, by_band = defaultdict(list), defaultdict(list)
    for key,s in sites.items():
        line = lines[s['line']]
        require(s['scope'] == line['scope'] and s['unit'] == line['unit'] and
                D(s['kit']) == 3*D(s['prototype']) + D(s['common']) > 0 and
                D(s['expansion_active']) == 0, 'site ' + key)
        by_line[s['line']].append(key)
        by_band[band(s)].append(s)
    require(set(lines) == set(by_line), 'orphan line')
    for key,r in lines.items():
        need = sum(D(sites[i]['kit']) for i in by_line[key])
        planned = D(r['kit_plan'])
        require(need == D(r['kit_required']) and planned >= need and
                (planned == need or (r['unit']=='mm' and len(by_line[key]) == 1)) and
                money(planned * D(r['kit_unit_USD'])) == D(r['kit_USD']) and
                r['currency'] == 'USD' and r['quote_status'] == 'NOT REQUESTED' and
                r['approved_substitute'] == 'NONE', 'line ' + key)
    require(set(by_band) == set(unique(data['Bridge'], 'band')) | {'Gap'}, 'bridge scope')
    for b in data['Bridge']:
        group = by_band[b['band']]
        net = lambda v: sum(D(s[v])*D(lines[s['line']]['kit_unit_USD']) for s in group)
        for v in ('prototype', 'common', 'kit'):
            for u in ('ea', 'mm'):
                require(total([s for s in group if s['unit']==u], v) == D(b[v+'_'+u]), 'bridge qty')
            require(money(net(v)) == D(b[v+'_net_USD']), 'bridge rates')
        upstream = sum(D(s['kit'])*D(s['design_USD'] or '0') for s in group)
        plan = sum(D(s['kit'])*D(s['plan_USD']) for s in group)
        pack = sum(D(lines[s['line']]['kit_USD'])-D(s['kit'])*D(lines[s['line']]['kit_unit_USD'])
                   for s in group if s['unit']=='mm')
        values = [len(group), money(upstream), money(plan-upstream), money(net('kit')-plan),
                  money(pack), money(net('kit')) + money(pack)]
        cols = 'site_rows upstream_USD new_allowance_USD shared_rate_delta_USD pack_delta_USD kit_plan_USD'
        require(values == [D(b[k]) for k in cols.split()], 'bridge ' + b['band'])
    require(total(data['Bridge'],'kit_plan_USD') == total(data['Order'],'kit_USD') == D('32365.03')
            and total(data['Gaps'],'kit_USD') == 69, 'product cost')
    return lines, sites, by_line


def breaks(tiers):
    return {int(n):D(p) for n,p in (x.split('@') for x in tiers.split())}


def terms(row, group, listings):
    """Preserve selected breaks, packaging and evidence. Sales units are not always pieces."""
    pid = row['id']
    if row['scenario'] == 'GAP':
        require(row['status'] == 'OPEN' and not any(row[x] for x in ('buy','unit_usd','total_usd')), 'open price')
        return dict(channel='Open', sku='', evidence='OPEN', price_break='', tiers='', sha256='')
    stock = row['stock']
    qty, buy, moq, pack = [int(row[k]) for k in ('qty','buy','moq','pack')]
    require(min(qty, pack, moq, buy) > 0 and row['observed']=='2026-12-26' and
            row['url'].startswith('https://') and row['status'] in {'LIST','LIMITED'}, 'price basis ' + pid)
    unit = D(row['unit_usd'])
    require(money(buy*unit) == D(row['total_usd']) > 0, 'extension ' + pid)
    channel = 'PCBA' if row['supplier']=='JLCPCB' else 'Catalog'
    if stock.isdigit():
        evidence = 'COUNTED' if int(stock)>=buy else 'SHORT' if int(stock) else 'UNAVAILABLE'
    else:
        evidence = {'InStock':'FLAG_ONLY', 'In stock':'FLAG_ONLY', 'OutOfStock':'UNAVAILABLE',
                    'Unknown':'UNKNOWN', 'Not shown':'UNKNOWN', 'Order, 54 wk':'ORDER_ONLY',
                    'order only':'ORDER_ONLY'}[stock]
    demand = [qty]
    if group == 'boards':
        sku = row['sku']
        rec = listings[row['supplier'], sku]
        require(all(row[k]==rec[k] for k in ('mpn','stock','moq','pack','observed','url')), 'listing ' + pid)
        digest = rec['html_sha256']
        tiers = rec['tiers_usd']
        if channel=='PCBA':
            demand = [int(q.split('=')[1])+int(rec['loss']) for q in row['demand'].split()]
        br = int(row['price_break'])
        book = breaks(tiers)
        for lot in row['lots'].split('+'):
            require(br==max(n for n in book if n<=int(lot)) and book[br]==unit, 'board tier ' + pid)
    elif group == 'hardware':
        sku, tiers, digest = row['order_code'], row['usd_tiers'], row['page_sha256']
        book = {int(n):D(p) for n,p in re.findall(r'(\d+)\+ ([\d.]+)',tiers)}
        if pid=='H016':
            br = 10
            require(buy==20 and unit==D('24.99')/10, 'bag')
        elif pid=='H034':
            br = 10
            require('10–24 0.86' in tiers and unit==D('.86'), 'cut')
        elif 1 in book:
            br = max(n for n in book if n<=buy)
            require(book[br]==unit, 'hardware tier ' + pid)
        else:
            br = 1
            require(str(unit) in tiers, 'hardware basis ' + pid)
    else:
        sku, br, digest = row['ordering_code'], int(row['break_qty']), row['sha256']
        tiers = f'{br}@{unit}'
        if pid=='P.006':
            evidence='DISCONTINUED'
        require(row['availability']==evidence, 'stock class ' + pid)
        if channel=='PCBA':
            demand = [qty+int(re.search(r'lossNumber (\d+)', row['note'])[1])]
    expected = sum(((max(moq,q)+pack-1)//pack)*pack for q in demand)
    require(sku and 0 < br <= buy == expected and re.fullmatch('[0-9a-f]{64}',digest), 'quantity or hash '+pid)
    if row['status']=='LIST':
        require(channel=='Catalog' and (evidence=='COUNTED' or group=='hardware' and
                row['scenario']=='OPTION' and evidence=='FLAG_ONLY'), 'stock ' + pid)
    return dict(channel=channel, sku=sku, evidence=evidence, price_break=br, tiers=tiers, sha256=digest)


def integrate(data, lines, sites, by_line):
    listings = {(r['supplier'], r['sku']):r for r in data['Listings']}
    require(len(listings)==len(data['Listings']), 'listing collision')
    bench = unique(data['Bench'], 'id')
    seen = Counter()
    prices = []
    links = defaultdict(list)
    for group in DOMAINS:
        for r in data[group]:
            pid, scenario = r['id'], r['scenario']
            require(r.get('release_qty','0')=='0' and scenario in {'BASE','OPTION','GAP'}, 'scenario ' + pid)
            detail = terms(r,group,listings)
            role = r.get('kind') or r.get('basket') or r.get('bucket')
            base = scenario=='BASE'
            trial = (scenario!='GAP' if group=='boards' else role in {'EXACT','MATERIALS'}
                     if group=='hardware' else r['study']=='IN')
            keys = r['scope'].split()
            if group=='hardware':
                ids = [i for k in keys for i in by_line.get(k, [])]
                require(all(k in by_line or k in bench and not trial for k in keys), 'hardware ' + pid)
            else:
                ids = keys
                keys = sorted({sites[i]['line'] for i in ids})
                if group=='boards' or scenario!='OPTION':
                    seen.update(ids)
            require(len(set(ids))==len(ids) and all(domain(sites[i])==group for i in ids), 'scope ' + pid)
            if group!='hardware' or base:
                require(sum(int(sites[i]['kit']) for i in ids)*(2 if pid=='P.130' else 1)==int(r['qty']),
                        'demand ' + pid)
            old = money(sum(D(sites[i]['kit'])*D(lines[sites[i]['line']]['kit_unit_USD']) for i in ids))
            if group=='boards':
                require(old==D(r['p01_usd']) and joined(keys)==r['lines'], 'board scope ' + pid)
            if base:
                require(len(keys)==1 and detail['channel']=='Catalog' and r['unit']=='ea' and
                        all(sites[i]['candidate']==r['mpn'] for i in ids), 'code ' + pid)
            fields = 'id scenario status item mpn supplier url observed qty unit pack moq buy unit_usd total_usd stock scope note'
            record = dict(domain=group, **{k:r[k] for k in fields.split()}, **detail, role=role, lines=joined(keys),
                          sites=joined(ids), base=int(base), trial=int(trial), base_p01_usd=old if base else '', release_qty=0)
            prices.append(record)
            for i in ids:
                links[i].append(record)
    require(seen==Counter(i for i,s in sites.items() if domain(s)!='hardware'), 'coverage')
    require(len(unique(prices,'id'))==444, 'prices')
    return prices, links


def coverage(lines, sites, by_line, links):
    allocation, master = [], []
    for k,r in lines.items():
        ids = by_line[k]
        matched, trial = {}, {}
        qty = D(0)
        for i in ids:
            s = sites[i]
            b = [p for p in links[i] if p['base']]
            t = [p for p in links[i] if p['trial']]
            require(len(b)<=1 and (len(t)<=1 or all(p['role']=='MATERIALS' for p in t)), 'overlap ' + i)
            if b:
                qty += D(s['kit'])
                matched[b[0]['id']] = b[0]
            trial.update({p['id']:p for p in t})
            kind = ('OPEN' if not t else t[0]['status'] if t[0]['base'] else 'MATERIALS'
                    if t[0]['role']=='MATERIALS' else 'PCBA' if t[0]['channel']=='PCBA' else 'OPTION')
            plan = D(r['kit_USD']) if s['unit']=='mm' else money(D(s['kit'])*D(r['kit_unit_USD']))
            allocation.append(dict(site=i, line=k, ledger=s['scope'], domain=domain(s), band=band(s),
                assembly=s['assembly'], unit=s['unit'], qty=s['kit'], p01_usd=plan,
                base_id=b[0]['id'] if b else '', base_status=b[0]['status'] if b else 'OPEN',
                trial_ids=joined(p['id'] for p in t), trial_scope=kind, all_ids=joined(p['id'] for p in links[i]), **HOLD))
        old = total(matched.values(),'base_p01_usd')
        require(old==money(qty*D(r['kit_unit_USD'])), 'allocated cost ' + k)
        master.append(dict(line=k, ledger=r['scope'], kind=r['kind'], description=r['description'], unit=r['unit'],
            qty=r['kit_required'], plan=r['kit_plan'], p01_usd=r['kit_USD'], base_qty=qty, base_p01_usd=old,
            base_usd=total(matched.values(),'total_usd') if matched else '', base_ids=joined(matched), trial_ids=joined(trial),
            sites=joined(ids), coverage='NONE' if not matched else 'FULL' if qty==D(r['kit_required']) else 'PARTIAL', **HOLD))
    require(total(allocation,'p01_usd')==total(master,'p01_usd')==D('32434.03'), 'ledger extension')
    return allocation,master


def budgets(prices):
    rows = []
    def add(case, count, cost, scope):
        rows.append(dict(case=case, rows=count, usd=cost, left_1500_usd=1500-cost, left_2000_usd=2000-cost,
                         scope=scope, **HOLD))
    base = [p for p in prices if p['base']]
    trial = [p for p in prices if p['trial']]
    for case, basket, expected, label in [
        ('LIST',[p for p in base if p['status']=='LIST'],'910.42','Supported subset of BASE'),
        ('LIMITED',[p for p in base if p['status']=='LIMITED'],'935.64','Limited subset of BASE'),
        ('COUNTED',[p for p in base if p['evidence']=='COUNTED'],'931.98','BASE numeric stock excluding discontinued'),
        ('BASE',base,'1846.06','Exact code subset, separate study lots'),
        ('TRIAL',trial,'3011.52','Conditional components and stock, separate study lots')]:
        cost = total(basket,'total_usd')
        require(cost==D(expected), 'budget ' + case)
        add(case,len(basket),cost,label)
    return rows


def groups(rows,key):
    result = defaultdict(list)
    for r in rows:
        result[r[key]].append(r)
    return result


def shares(prices):
    """Reprice repeated identical distributor codes, leaving distinct commercial terms alone."""
    output = []
    for case in ('base', 'trial'):
        basket = [r for r in prices if r[case]]
        for mpn, repeats in groups(basket,'mpn').items():
            if len(repeats)==1:
                continue
            for sku,rows in groups(repeats,'sku').items():
                first = rows[0]
                require(len({(r['supplier'],r['stock']) for r in rows})==1, 'shared stock ' + sku)
                buy = int(total(rows,'buy'))
                raw = total(rows,'total_usd')
                stock = first['stock']
                short = int(int(stock)<buy) if stock.isdigit() else 1 if stock=='OutOfStock' else ''
                price, rate, br = raw, '', ''
                rule = 'Different SKU'
                if first['channel']=='PCBA':
                    rule='Keep design lots'
                elif len(rows)>1:
                    require(all(r['pack']==r['moq']=='1' for r in rows), 'pooled pack')
                    rule='Same SKU'
                    book = breaks(next(r['tiers'] for r in rows if r['domain']=='boards'))
                    br = max(i for i in book if i<=buy)
                    rate = book[br]
                    price = money(buy*rate)
                output.append(dict(case=case.upper(),mpn=mpn,supplier=first['supplier'],sku=sku,
                    rule=rule,ids=joined(r['id'] for r in rows),buy=buy,stock=stock,
                    short=short,raw_usd=raw,price_break=br,
                    unit_usd=rate,pooled_usd=price,delta_usd=price-raw,**HOLD))
    return output


def stocked(prices, listings, sites):
    """One counted SKU per matched MPN. Take the lower supported extension including small overbuys."""
    # Single published tiers may give a conservative rate at slightly higher demand.
    # Do not extrapolate a discount. These extra prices are in power/README.md.
    extras = {'P.003': {10: D('.022')}, 'P.009': {10: D('7.30')}}
    # Four board lots with exact codes also listed off-board at Newark.
    additions = {'B072','B074','B076','B077'}
    source = [p for p in prices if p['base'] or p['id'] in additions]
    output = []
    for mpn,rr in groups(source, 'mpn').items():
        ids = [i for p in rr for i in p['sites'].split()]
        require(all(sites[i]['candidate']==mpn for i in ids), 'pooled identity')
        qty = int(total(rr,'qty'))
        offers = []

        def offer(ref, record, stock, minimum, pack, book, sku, url, basis):
            if not stock.isdigit() or int(stock)<qty:
                return
            need = max(qty,int(minimum))
            step = int(pack)
            for request in {need,*[n for n in book if n>=need]}:
                buy = ((request+step-1)//step)*step
                if buy>int(stock):
                    continue
                br = max(n for n in book if n<=buy)
                cost = money(book[br]*buy)
                offers.append(dict(mpn=mpn,ids=joined(p['id'] for p in rr),source=ref,
                    supplier=record['supplier'],sku=sku, stock=stock,qty=qty,moq=minimum,pack=pack,
                    buy=buy,price_break=br,unit_usd=book[br],total_usd=cost,
                    p01_usd=money(sum(D(sites[i]['kit'])*D(sites[i]['rate']) for i in ids)),
                    basis=basis,url=url,observed=record['observed'],sites=joined(ids),**HOLD))

        for p in rr:
            if p['channel']!='Catalog' or p['evidence']!='COUNTED':
                continue
            # Board listings below include the full tier table for shared SKUs.
            if p['domain']=='boards' or any(x['domain']=='boards' and x['sku']==p['sku'] for x in rr):
                continue
            book = {int(p['price_break']):D(p['unit_usd']),**extras.get(p['id'],{})}
            if p['domain']=='hardware':
                book = {int(n):D(x) for n,x in re.findall(r'(\d+)\+ ([\d.]+)',p['tiers'])}
            basis = ('Power note' if p['id'] in extras else
                     'Extend observed tier' if qty>int(p['buy']) else 'Selected tier')
            offer(p['id'], p,p['stock'],p['moq'],p['pack'],book,p['sku'],p['url'],basis)
        for entry in listings:
            if entry['mpn']==mpn and entry['channel']!='Assembly':
                offer('Listings',entry,entry['stock'],entry['moq'],entry['pack'],
                      breaks(entry['tiers_usd']),entry['sku'],entry['url'],'Board tiers')
        if offers:
            output.append(min(offers,key=lambda o:(o['total_usd'],o['buy'],o['supplier'],o['sku'])))
    return output


def analysis(data, prices, allocations, master, core):
    """Tabulate comparable sites, retaining all uncredited obligations."""
    metrics = []
    index = unique(prices,'id')
    for case, field, col in [('BASE','base_status','base_id'),('TRIAL','trial_scope','trial_ids')]:
        accounted = Counter()
        split = groups(allocations,field)
        for kind, aa in split.items():
            ids = sorted({k for a in aa for k in a[col].split()})
            accounted.update(ids)
            rows = [index[k] for k in ids]
            product = [a for a in aa if a['ledger']=='Product']
            gaps = [a for a in aa if a['ledger']=='Gap']
            metrics.append(dict(case=case,scope=kind,price_rows=len(ids),
                total_usd=total(rows,'total_usd') if rows else '',product_sites=len(product),
                product_keys=len({a['line'] for a in product}),
                product_ea=int(total([a for a in product if a['unit']=='ea'],'qty')),
                product_mm=total([a for a in product if a['unit']=='mm'],'qty'),
                product_p01_usd=total(product,'p01_usd'),gap_sites=len(gaps),
                gap_ea=int(total(gaps,'qty')),gap_p01_usd=total(gaps,'p01_usd'),**HOLD))
        require(accounted==Counter(p['id'] for p in prices if p[case.lower()]), 'orphan or double charge')
    for row in master:
        if row['coverage']=='PARTIAL':
            require(row['unit']=='ea' and 0<row['base_qty']<D(row['qty']), 'partial')
    require(Counter(r['coverage'] for r in master if r['ledger']=='Product')==
            Counter(FULL=111,PARTIAL=5,NONE=692),'master scope')
    require(total(master,'base_p01_usd')==D('2819.13') and total(master,'base_qty')==1227, 'matched scope')
    # Check that every stock subset extension is backed by counts, without cross-charging studies.
    ids = [k for r in core for k in r['sites'].split()]
    require(len(ids)==len(set(ids)) and all(int(r['buy'])<=int(r['stock']) for r in core),'stock overrun')
    covered = set(ids)
    require(total(core,'p01_usd')==total([a for a in allocations if a['site'] in covered],'p01_usd'),
            'stocked credit')
    stock = []
    for case in ('base','trial'):
        selected = [r for r in prices if r[case]]
        for channel, lot in groups(selected,'channel').items():
            for status, rows in groups(lot,'status').items():
                for evidence, items in groups(rows,'evidence').items():
                    count = all(r['unit']=='ea' for r in items)
                    stock.append(dict(case=case.upper(),channel=channel,commercial=status,evidence=evidence,
                        prices=len(items),qty_ea=int(total(items,'qty')) if count else '',
                        buy_ea=int(total(items,'buy')) if count else '',total_usd=total(items,'total_usd'),
                        ids=joined(r['id'] for r in items),**HOLD))
    # Cross-check against published numbers in the two domain studies.
    require(total(data['Assembly'],'modeled_usd')==D('592.09') and
            total(data['Fabrication'],'comparison_usd')==D('679.94'), 'process comparison')
    return metrics,stock


def case_studies(budget, prices, pool, core):
    by_name = unique(budget,'case')
    def add(name, count, cost, description):
        budget.append(dict(case=name, rows=count, usd=cost,left_1500_usd=1500-cost,
                           left_2000_usd=2000-cost,scope=description,**HOLD))
    for case in ('BASE','TRIAL'):
        rows = [r for r in pool if r['case']==case]
        add(case+'_POOL', by_name[case]['rows'], by_name[case]['usd']+total(rows,'delta_usd'),
            'Same SKU breaks across studies, no cross-supplier transfer or PCBA pooling')
    add('CORE', len(core),total(core,'total_usd'),'One counted SKU per available exact MPN, four extra board lots')
    add('CORE_DUTY', len(core),total(core,'total_usd')+money(D('133.39')*D('.30')),
        'Core with possible inverter duty only, other charges unresolved')
    selected = {i for r in prices if r['trial'] for i in r['sites'].split()}
    jlc = [r for r in prices if r['domain']=='power' and r['channel']=='PCBA' and
           r['evidence']=='COUNTED' and not selected.intersection(r['sites'].split())]
    require(len(jlc)==17 and total(jlc,'total_usd')==D('79.37'), 'outside PCBA')
    add('PCBA_EXTRA',len(jlc),total(jlc,'total_usd'),'Outside TRIAL, power comparison for one hypothetical assembly lot')
    # Alternate pricing scenario on identical sites. Include gaps only where explicitly indicated.
    index = unique(prices,'id')
    same = [r for r in prices if r['base'] and r['id'] not in {'P.006','P.012'}]
    same += [index['P.114'],index['P.118']]
    def population(rr):
        return Counter(i for r in rr for i in r['sites'].split())
    require(population(same)==population([r for r in prices if r['base']]),'alternate scope')
    add('REPACK',len(same),total(same,'total_usd'),
        'BASE with SCWN 5 V and taped 2200 uF substitutions on identical sites, qualification required')
    standalone = [p for p in prices if p['trial'] and p['channel']=='Catalog']
    add('TRIAL_CATALOG',len(standalone),total(standalone,'total_usd'),
        'Trial without assembly-only price comparisons, still limited and incomplete')


def cap_table(prices, data):
    """Allocate two independent ceilings, never combining the process routes in one basket."""
    trial = [r for r in prices if r['trial']]
    inverter = D(unique(prices,'id')['P.001']['total_usd'])
    locked = total([r for r in trial if r['domain']=='hardware' and r['base']],'total_usd')
    pcbs = sum(D(r['pool_usd'] or r['comparison_usd']) for r in data['Fabrication'])
    reactor = D(unique(data['Order'],'line')['CP-L501']['kit_USD'])
    require((inverter, locked, pcbs, reactor)==tuple(map(D,['133.39','303.27','529.49','720'])), 'fixed inputs')
    weights = [
        ('Inverter',inverter,'P.001 only'),
        ('Chain, fan, clips and JST',locked,'H001 to H012 only'),
        ('Board components',total([p for p in trial if p['domain']=='boards'],'total_usd'),'Partial includes PCBA'),
        ('Other power and protection',total([p for p in trial if p['domain']=='power'],'total_usd')-inverter,'Partial includes C501'),
        ('Remaining hardware and wiring',total([p for p in trial if p['role']=='MATERIALS'],'total_usd'),'Partial stock only'),
        ('Bare boards',pcbs,'Alternative conventional process weight only'),
        ('Three reactors',reactor,'P01 placeholder weight only, no supplier price')]
    result = []
    for ceiling in (1500,2000):
        balance = ceiling-inverter-locked
        scale = balance / sum(w for _,w,_ in weights[2:])
        residual = ceiling
        for k,(name,w,basis) in enumerate(weights):
            cap = w if k<2 else money(w*scale) if k<len(weights)-1 else residual
            residual -= cap
            result.append(dict(ceiling_usd=ceiling,group=name,weight_usd=w,basis=basis,
                cap_usd=cap,weight_less_cap_usd=w-cap,**HOLD))
        require(residual==0 and cap>0,'cap reconciliation')
    return result


def backlog(allocation, prices):
    """Separate untouched, unsupported and outside-trial alternatives without crediting any."""
    pending = defaultdict(list)
    index = unique(prices,'id')
    for a in allocation:
        if a['trial_scope']!='OPEN':
            continue
        extra = [index[i] for i in a['all_ids'].split() if index[i]['scenario']!='GAP']
        if not extra:
            reason = 'No price row'
        elif all(r['channel']=='PCBA' for r in extra):
            reason = 'PCBA only'
        else:
            reason = 'Comparison only'
        a['open_reason'] = reason
        pending[reason,a['band']].append(a)
    for a in allocation:
        a.setdefault('open_reason','')
    result = []
    for (reason,band_name),rows in sorted(pending.items()):
        require(all(a['unit']=='ea' and a['ledger']=='Product' for a in rows),'backlog units')
        result.append(dict(reason=reason,band=band_name,sites=len(rows),keys=len({a['line'] for a in rows}),
                           ea=int(total(rows,'qty')),p01_usd=total(rows,'p01_usd'),**HOLD))
    return result


def leverage(prices, pool, core):
    """Cumulative, fixed-population sensitivity on the exact-code lot."""
    sequence = []
    cost = total([p for p in prices if p['base']],'total_usd')
    def step(label, ids, delta):
        nonlocal cost
        cost += delta
        sequence.append(dict(action=label, ids=ids, delta_usd=delta, cost_usd=cost,
                             left_1500_usd=1500-cost,left_2000_usd=2000-cost,**HOLD))
    step('Matching code price, split lots','BASE',ZERO)
    for p in pool:
        if p['case']=='BASE' and p['delta_usd']:
            step('Merge identical order code, stock '+p['stock'],p['ids'],p['delta_usd'])
    idx = unique(prices,'id')
    for c in core:
        if c['ids'] in {'P.003','P.009','B088','B048 P.020','B073 P.004','B097 P.014'}:
            old = total([idx[i] for i in c['ids'].split()],'total_usd')
            step('Excess units' if c['buy']>c['qty'] else 'Change supplier for board demand',
                 c['ids'],c['total_usd']-old)
    for old,new in [('P.006','P.114'),('P.012','P.118')]:
        step('Unqualified alternative',old+' to '+new,D(idx[new]['total_usd'])-D(idx[old]['total_usd']))
    return sequence


def build(data):
    lines,sites,groups = ledger(data)
    prices,links = integrate(data,lines,sites,groups)
    allocation,master = coverage(lines,sites,groups,links)
    rates = {i:dict(r,rate=lines[r['line']]['kit_unit_USD']) for i,r in sites.items()}
    pool = shares(prices)
    core = stocked(prices, data['Listings'], rates)
    metrics,stock = analysis(data,prices,allocation,master,core)
    budget = budgets(prices)
    case_studies(budget, prices, pool, core)
    return dict(Prices=prices, Sites=allocation, Master=master, Budget=budget, Shared=pool,
                Core=core, Summary=metrics, Stock=stock, Caps=cap_table(prices,data),
                Backlog=backlog(allocation,prices), Leverage=leverage(prices,pool,core))


def assertions(result):
    sites = unique(result['Sites'],'site')
    prices = unique(result['Prices'],'id')
    require(Counter(a['domain'] for a in sites.values())==Counter(boards=561, hardware=206, power=1032),
            'domain partition')
    product = [a for a in sites.values() if a['ledger']=='Product']
    require(len(product)==1797 and total([a for a in product if a['unit']=='ea'],'qty')==4195 and
            total([a for a in product if a['unit']=='mm'],'qty')==D('4686.581'), 'population')
    base = [a for a in product if a['base_id']]
    require(len(base)==596 and total(base,'p01_usd')==D('2819.13') and
            total(base,'qty')==1227 and len({a['line'] for a in base})==116, 'matched accounting')
    # Explicit physical ownership checks. Board and bank reference strings can collide.
    for site, expected in {
        'I.INV90001':'P.001', 'I.U2501':'B107', 'I.PCB2501':'', 'CP-L501':'',
        'P.Power.C502':'B043', 'Gap.C501':'P.122', 'Gap.M3501':'H044',
        'M.SH-LF-02':'H015 H035','P.Control.R501':'','I.R2501':'P.005',
        'P.Supervisor.C2101':'B055','W.H01-T':'H010',
        **{f'I.C{i}':'P.008' for i in range(2101,2107)},
        **{f'I.RT{i}':'P.124' for i in range(1401,1406)},
    }.items():
        require(sites[site]['trial_ids']==expected, 'physical owner ' + site)
    require(set(prices['P.124']['sites'].split()).isdisjoint(prices['H010']['sites'].split()),
            'probe overlap')
    require(Counter(a['open_reason'] for a in product)==
            Counter({'No price row':505,'Comparison only':10,'PCBA only':258,'':1024}), 'open coverage')
    require(total(result['Backlog'],'ea')==1892 and total(result['Backlog'],'p01_usd')==D('23328.50'),
            'backlog')
    for name, amount in [('BASE_POOL','1838.67'), ('CORE','993.81'), ('TRIAL_POOL','3001.96'),
                         ('TRIAL_CATALOG','2915.87'), ('REPACK','1794.60')]:
        require(unique(result['Budget'],'case')[name]['usd']==D(amount), name)
    core = result['Core']
    require(len(unique(core,'mpn'))==66 and total(core,'p01_usd')==D('1933.67')
            and total(core,'qty')==915 and total(core,'buy')==925,'core')
    require(result['Leverage'][-1]['cost_usd']==D('1783.49'),'cumulative')
    for name, rows in result.items():
        for row in rows:
            require(str(row['release_qty'])=='0' and (name=='Prices' or row['status']=='HOLD'),
                    'release ' + name)


def negative(data):
    """Change one field at a time in memory. Each rejection must have the expected cause."""
    cases = [
        ('Allocation',0,'id',data['Allocation'][1]['id'],'duplicate'),
        ('Allocation',0,'kit','2','site'),
        ('Order',0,'kit_USD','0','line'),
        ('Order',0,'release_qty','1','authority'),
        ('Bridge',0,'pack_delta_USD','0','bridge'),
        ('power','P.001','mpn','wrong','code'),
        ('power','P.001','stock','0','stock class'),
        ('power','P.001','release_qty','1','scenario'),
        ('power','P.001','total_usd','0','extension'),
        ('power','P.002','break_qty','99','quantity'),
        ('power','P.113','total_usd','1','open price'),
        ('power','P.123','study','IN','overlap'),
        ('power','P.124','scope','W.H01-T','scope'),
        ('boards','B101','price_break','10','board tier'),
        ('boards','B076','status','LIST','stock'),
        ('boards','B107','scope','I.U2501 I.U2501','scope'),
        ('hardware','H002','status','OPEN','price basis'),
        ('hardware','H013','scope','Cat.BU-111-0','overlap'),
        ('hardware','H016','buy','12','extension'),
        ('hardware','H041','scope','M.H01','open coverage'),
    ]
    for table, selector, attr, value, reason in cases:
        rows = data[table].copy()
        n = selector if isinstance(selector,int) else next(j for j,r in enumerate(rows) if r['id']==selector)
        rows[n] = {**rows[n], attr:value}
        try:
            assertions(build({**data,table:rows}))
        except ValueError as exc:
            require(str(exc).startswith(reason), 'wrong failure ' + str(exc))
        else:
            raise ValueError(f'accepted bad {table} {selector} {attr}')
    print(len(cases),'negative checks passed')


def outputs(result, write):
    for name,rows in result.items():
        buf = io.StringIO()
        writer = csv.DictWriter(buf,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        payload = buf.getvalue().encode()
        path = HERE / (name + '.csv')
        if write:
            path.write_bytes(payload)
        else:
            require(path.read_bytes()==payload,'stale ' + name)
        print(name,len(rows))


if __name__=='__main__':
    require(sys.argv[1:] in ([], ['--write']), 'usage: review.py [--write]')
    files = inputs()
    pins = read(HERE/'Inputs.csv')
    expected = unique(pins,'input')
    paths = dict(files, power_notes=HERE.parent/'power'/'README.md')
    require(set(paths)==set(expected), 'inputs')
    for name,path in paths.items():
        require(path.relative_to(HERE.parents[2]).as_posix()==expected[name]['path'] and
                sha256(path.read_bytes()).hexdigest()==expected[name]['sha256'], 'unreviewed input ' + name)
    data = {k: read(p) for k,p in files.items()}
    result = build(data)
    assertions(result)
    negative(data)
    outputs(result, bool(sys.argv[1:]))
    print('HOLD')
