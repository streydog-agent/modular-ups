"""A disjoint three-station price and space comparison. No population output."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D
from pathlib import Path

from records import row

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STATION = 'electronics/distribution/SharedStation/'
KIT = 'electronics/distribution/Assembly/BridgeDelta.csv'
RATES = {'RT0603BRD07412KL':'PRECR', 'RC0805JR-070RL':'RES',
         'CRCW080524R9FKEA':'RES'}
H_PART = 'LTC6993HS6-1#TRPBF'
VARIANTS = ('B1', 'A1', 'A2', 'A3')


def read(path):
    with (ROOT/path).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def build():
    delta = {q['Ref']:q for q in read(KIT)}
    parts = {q['Ref']:q for q in read(STATION+'BridgeParts.csv')}
    assert len(delta) == len(read(KIT))
    assert Counter(q['Action'] for q in delta.values()) == {
        'ADD':219, 'DNP':5, 'SUPERSEDE':83, 'RETUNE':7, 'ALIAS':24, 'PORT':18}
    b1 = {}
    for ref,q in sorted(delta.items()):
        n = int(q['Compact_qty'])
        assert q['Status']=='HOLD' and n==(0 if q['Action'] in ('ALIAS','PORT','DNP') else 3)
        if n:
            b1[ref] = q
            if not ref.startswith('F'):
                p = parts[ref]
                assert p['Candidate_MPN']==q['MPN'] and p['Units_per_station']=='1'
    assert len(b1)==309
    removed = set()
    for c in (0,1):
        n, d = 99000+100*c, 7820+10*c
        removed.update((f'D{n+1}',f'R{n+9}',f'R{n+10}',f'R{n+11}',f'C{n+4}',
                        f'U{n+6}',f'C{n+12}',f'R{n+25}',f'U{d+1}',f'C{d+1}',
                        f'C{d+2}',f'D{n+2}',f'Q{7801+c}',f'RD{7801+c}'))
        removed.update(f'R{d+j}' for j in (1,2,3,4))
    assert len(removed)==36 and removed < b1.keys()
    # Analytical alternatives use position tokens only. Keep every arming,
    # monitoring, direction, phase, bleed and independent veto function.
    a1 = {k:v for k,v in b1.items() if k not in removed}
    a3 = {**a1, **{f'+{i}.C504':b1['C504'] for i in range(6)}}
    group = ['C554','K99450','R99450','R99452','Q99450','R99453','R99454','R99455','R99456']
    a2 = {**a3, **{'+'+k:b1[k] for k in group}}
    models = dict(B1=b1,A1=a1,A2=a2,A3=a3)
    assert list(map(len,models.values()))==[309,273,288,279]
    edits = []
    for k in sorted(set(b1)|set(a2)):
        used = (a2 if k in a2 else b1)[k]
        edits.append(row(position=k,pattern=used['Ref'],board=used['Board'],mpn=used['MPN'],
                         **{z:int(k in models[z]) for z in VARIANTS}))
    return models, parts, delta, edits


def choices(mpn, count, quotes):
    for q in quotes[mpn]:
        minimum = int(q['MOQ'])
        step = int(q['step'] or 1)
        assert step >= 1 and minimum>=1
        tiers = {int(k):D(v) for k,v in (p.split('@') for p in q['USD_tiers'].split())}
        assert all(p>0 for p in tiers.values()) and all(k>=1 for k in tiers)
        # Consider every advertised break. A higher pack counts only if it
        # lowers the total under the same or stronger evidence class.
        for target in sorted(set(tiers)|{count}):
            amount = (max(target,count,minimum)+step-1)//step*step
            tier = max(k for k in tiers if k<=amount)
            price = tiers[tier]
            stock = q['stock']
            if amount>max(30,3*count):
                grade = 'Volume'
            elif stock.isdigit() and int(stock)>=amount:
                grade = 'Count'
            elif stock=='InStock':
                grade = 'Flag'
            elif stock in ('?', ''):
                grade = 'Unknown'
            else:
                grade = 'Short'
            rank = ('Count','Flag','Unknown','Short','Volume').index(grade)
            yield (rank,amount*price,amount,q['seller'],q['sku']), (q,amount,tier,price,grade)


def price(models, delta):
    quotes = defaultdict(list)
    for q in read(HERE/'Quotes.csv'):
        assert q['status']=='HOLD' and q['authorized_J']=='0'
        assert len(q['sha256'])==64 and q['URL'].startswith('https://')
        quotes[q['mpn']].append(q)
    rates = {q['rate']:q for q in read('verification/cost/Rates.csv')}
    historical = {q['key']:q for q in read('verification/cost/Ledger.csv')}
    replaced, totals, selected = [],[],[]
    for ref,p in sorted(delta.items()):
        if p['Action'] in ('ALIAS','PORT','ADD'):
            continue
        item = p['Input']+'.'+ref
        old = historical[item]
        assert old['units']=='3'
        basis = ('low','plan','high')
        forecast = {k:D(old['catalog_fitted_USD'] or old['open_'+k]) for k in basis}
        replaced.append(row(key=item,old=old['description'],availability=old['availability'],
                            action=p['Action'],new=p['MPN'],**forecast))
    assert len(replaced)==95
    offsets = {k:sum(x[k] for x in replaced) for k in basis}
    for name, assembly in models.items():
        amounts = Counter(q['MPN'] for q in assembly.values())
        for mpn,n in sorted(amounts.items()):
            count = 3*n
            best = min(choices(mpn,count,quotes), key=lambda v:v[0],default=(None,None))[1]
            if best:
                q, amount, tier, unit, grade = best
            else:
                q = dict(seller='',sku='',stock='')
                amount = tier = unit = ''
                grade = 'Missing'
            if grade in ('Volume','Missing'):
                rate = RATES[mpn]
                fitted = {k:D(rates[rate][k])*count for k in basis}
                cash = ''
            else:
                rate = ''
                fitted = {k:unit*count for k in basis}
                cash = amount*unit
            selected.append(row(model=name,mpn=mpn,fitted=count,seller=q['seller'],sku=q['sku'],
                               stock=q['stock'],grade=grade,buy=amount,tier=tier,unit_USD=unit,
                               cash_USD=cash,excluded_pack_USD=amount*unit if grade=='Volume' else '',
                               allowance=rate,**fitted))
        subset = [r for r in selected if r['model']==name]
        evidence = Counter(r['grade'] for r in subset)
        assert evidence['Volume']==1 and evidence['Missing']==1+int(name=='B1')
        assert sum(r['fitted'] for r in subset)==3*len(assembly)
        def spend(grades):
            return sum(r['cash_USD'] for r in subset if r['grade'] in grades)
        qualified = spend(('Count',))
        flag = spend(('Flag',))
        risk = spend(('Unknown','Short'))
        costs = {k:sum(r[k] for r in subset) for k in basis}
        totals.append(row(model=name,per_station=len(assembly),net_sites=len(assembly)-95,
                         kit_sites=3*len(assembly),names=len(subset),
                         count=evidence['Count'],flag=evidence['Flag'],unknown=evidence['Unknown'],
                         short=evidence['Short'],pack_or_missing=evidence['Missing']+evidence['Volume'],
                         counted_cash=qualified,flag_cash=flag,risk_cash=risk,
                         cash_before_gaps=qualified+flag+risk,
                         **{'old_'+k:offsets[k] for k in basis},**costs,
                         **{'delta_'+k:costs[k]-offsets[k] for k in basis}))
    alt = []
    for m,reason in [(H_PART,'B1'),(H_PART.replace('TRP','TRMP'),'same_H_grade_mini_reel'),
                     (H_PART.replace('3H','3I'),'limit_to_85C'),
                     ('SN74LVC2G00DCUR','B1'),('SN74LVC2G00DCTR','different_land')]:
        q,amount,tier,unit,grade = min(choices(m,6,quotes),key=lambda x:x[0])[1]
        alt.append(row(mpn=m,reason=reason,buy=amount,grade=grade,source=q['seller'],
                       stock=q['stock'],tier=tier,unit_USD=unit,cash_USD=amount*unit))
    return {'Credits.csv':replaced, 'Basket.csv':selected,
            'Cost.csv':totals, 'Substitution.csv':alt}


# Existing #55 trial seat pitches where possible. Body rectangles are planning
# gauges, not package minima. The pitch includes a provisional solder envelope.
SHAPES = {
    '0603':(1.6,.8,2.5,1.5), '0805':(2.,1.25,3.2,2.),
    '1206':(3.2,1.6,4.5,2.5), '1210':(3.2,2.5,4.5,3.6),
    '2512':(6.35,3.2,8.5,4.5), 'TDSON-8':(5.,6.,8.,7.),
    'SOT-23':(2.9,1.3,4.2,4.), 'SOT-323':(2.,1.25,3.3,3.),
    'PowerDI-123':(2.6,1.6,4.,2.6), 'SC70-5':(2.,1.25,3.3,3.),
    'VSSOP-8':(3.,3.,5.8,4.5),'TSSOP-14':(5.,4.4,7.5,6.),
    'DBV-5':(2.9,1.6,4.2,4.),'DBV-6':(2.9,1.6,4.2,4.),
    'DBZ-3':(2.9,1.3,4.2,4.), 'RHF-24':(5.,4.,6.5,5.5),
    'TSOT-23-6':(2.9,1.6,4.2,4.), 'DPAK':(6.6,6.1,11.,8.),
    'D2PAK':(10.2,9.,17.,12.), 'DIP4 SMD Form B':(6.4,4.78,11.5,6.),
    'Vibration':(10.5,13.3,14.5,12.)
}


def space(models,parts):
    coverage = {x['ref'] for x in read('mechanical/reports/StationCoverage.csv')}
    at_trial = {k for k,p in models['B1'].items() if p['Action']=='ADD' and k in coverage}
    assert at_trial=={'R581'}
    trial = {q['member'] for q in read('mechanical/materials/reports/Damping.csv')
             if q['stock']=='GYC1K560MCW1GS'}
    assert trial=={'Boost1','Boost2','LocalC1','LocalC2'}
    at_trial |= {f'C{i}' for i in range(552,556)}
    details,summary = [],[]
    for option, model in models.items():
        counts = Counter()
        for k,p in model.items():
            if not (p['Action']=='ADD' or k.startswith('+') or k=='K90012'):
                continue
            approach = ('trial' if k in at_trial else
                        'restore' if k=='K90012' else 'missing')
            counts[p['Board'],approach,parts[p['Ref']]['Package']]+=1
        for (board,kind,pkg),qty in sorted(counts.items()):
            x,y,dx,dy = SHAPES[pkg]
            details.append(row(model=option,board=board,coverage=kind,package=pkg,
                               quantity=qty,body_x=x,body_y=y,seat_x=dx,seat_y=dy,
                               bodies_mm2=qty*x*y,seats_mm2=qty*dx*dy))
        for host in ('Control','Power','Disconnect','all'):
            items = [v for v in details if v['model']==option and host in ('all',v['board'])]
            unresolved = [q for q in items if q['coverage']!='trial']
            summary.append(row(model=option,host=host,
                               population=sum(q['quantity'] for q in items),
                               need_sites=sum(q['quantity'] for q in unresolved),
                               need_body_mm2=sum(q['bodies_mm2'] for q in unresolved),
                               need_seat_mm2=sum(q['seats_mm2'] for q in unresolved),
                               all_seat_mm2=sum(q['seats_mm2'] for q in items)))
    assert summary[3]['need_sites']==215
    return {'Sites.csv':details,'Space.csv':summary}


def reports():
    models,parts,delta,edits = build()
    return {**price(models,delta), **space(models,parts), 'Options.csv':edits}
