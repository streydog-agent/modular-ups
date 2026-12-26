"""Offline cost, population and retained-rail screens. No release authority."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D, ROUND_HALF_UP
import hashlib
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CENT = D('.01')


def read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def check(test, message):
    if not test:
        raise ValueError(message)


def dollars(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def audit():
    for path, digest in (
        (HERE / 'Prices.csv', 'e475a3da8014bba34a906d5d0fa1a1524a3e16e7d0ca9cb8c2fb1c8c9bfe345c'),
        (ROOT / 'studies/safety-rails/Loads.csv', '6d7039c5c262eb2abdab711bfebb5f489f76600f3779b73eca580aebd7cd4045'),
        (ROOT / 'manufacturing/purchasing/Allocation.csv', '039f6a06d4a971ed574e48c322d930932f1f659ee60602cfcdc0d0bb6d43b2a6'),
    ):
        check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, str(path))
    allocations = read(ROOT / 'manufacturing/purchasing/Allocation.csv')
    scope = {a['id']: a for a in allocations if a['id'] in {'Gap.C501', 'CP-L501'}
             or a['owner'] == 'I1' and a['id'] not in {'I.U2501', 'I.PCB2501'}}
    def units(part):
        return sum(int(scope[i]['kit']) for i in part)
    i1 = [i for i in scope if i.startswith('I.')]
    check(len(scope) == 1032 and units(i1) == 2010, 'I1 population')
    prices = read(HERE / 'Prices.csv')
    check(len(prices) == len(set(r['id'] for r in prices)) == 183, 'price ID')
    seen = Counter()
    for r in prices:
        pid = r['id']
        ids = r['scope'].split()
        check(len(ids) == len(set(ids)) and all(i in scope for i in ids), pid + ' population')
        check(r['release_qty'] == '0' and r['observed'] == '2026-12-26', pid + ' authority or date')
        check(r['scenario'] in {'BASE', 'GAP', 'OPTION'}, pid + ' scenario')
        if r['scenario'] != 'OPTION':
            seen.update(ids)
        n = int(r['qty'])
        check(n > 0 and n == units(ids) * (2 if pid == 'P.130' else 1), pid + ' count')
        if r['scenario'] == 'GAP':
            check(not r['unit_usd'] and not r['total_usd'] and not r['buy']
                  and r['status'] == 'OPEN' and r['study'] == 'OUT', pid + ' open charge')
            continue
        if r['scenario'] == 'BASE':
            check(all(scope[i]['candidate'] == r['mpn'] and scope[i]['kind'] == 'BUY'
                      for i in ids), pid + ' exact code')
        if r['bucket'] in {'EXACT', 'PCBA'}:
            check(all(scope[i]['candidate'] == r['mpn'] for i in ids), pid + ' MPN')
        intended = (r['scenario'] == 'BASE' and pid not in {'P.006', 'P.012'}
                    or pid in {'P.114','P.115','P.118','P.119','P.121','P.122','P.124'})
        check(r['study'] == ('IN' if intended else 'OUT'), pid + ' selection')
        check(r['url'].startswith('https://') and re.fullmatch('[0-9a-f]{64}',r['sha256']),
              pid + ' evidence')
        pack, moq, buy, br = [int(r[f]) for f in ('pack','moq','buy','break_qty')]
        check(min(pack, moq, br) > 0 and br <= buy, pid + ' break')
        if r['bucket'] == 'PCBA':
            n += int(re.search(r'lossNumber (\d+)',r['note'])[1])
        check(buy == ((max(n,moq) + pack - 1)//pack)*pack, pid + ' rounding')
        check(dollars(buy * D(r['unit_usd'])) == D(r['total_usd']) > 0, pid + ' extension')
        check(r['status'] in {'LIST','LIMITED'}, pid + ' status')
        if r['status'] == 'LIST':
            check(r['availability'] == 'COUNTED' and int(r['stock']) >= buy, pid + ' stock')
    check(seen == Counter(scope.keys()), 'omission or duplicate')
    print('Prices.csv', hashlib.sha256((HERE/'Prices.csv').read_bytes()).hexdigest())
    for name, key, value, count, target in [('Exact','scenario','BASE',64,'1010.68'),
                                           ('Study','study','IN',69,'1248.34')]:
        group = [r for r in prices if r[key] == value]
        ids = [i for r in group for i in r['scope'].split()]
        check(len(ids) == len(set(ids)), name + ' overlap')
        def price(subset):
            return sum(D(r['total_usd']) for r in subset)
        check(len(group) == count and price(group) == D(target), name + ' subtotal')
        print(name, len(group), 'lines', units(ids), 'units', price(group), 'USD')
        for k in sorted({r['availability'] for r in group}):
            print(' ', k, price([r for r in group if r['availability'] == k]))
        extra = [r for r in prices if r['bucket'] == 'PCBA' and r['availability'] == 'COUNTED'
                 and not set(r['scope'].split()).intersection(ids) and r['mpn'] != 'IPP023N10N5']
        print('  Additional JLCPCB comparisons only',len(extra),price(extra))
    partitions = read(HERE/'Partitions.csv')
    check(len(partitions)==20, 'partition count')
    seen = Counter()
    for row in partitions:
        part = [i for i in i1 if scope[i]['assembly'] == row['partition']]
        seen.update(part)
        check(part and units(part) == int(row['units']), row['partition'])
        for key, prefix in [('hosts','INT'), ('functions','U'), ('contacts','K'), ('fuses','F')]:
            matching = [i for i in part if scope[i]['kind'] == 'RFQ'
                        and scope[i]['ref'].startswith(prefix)]
            check(units(matching) == int(row[key]), row['partition']+' '+key)
        check(units(i for i in part if scope[i]['kind']=='RFQ') == int(row['rfq_units']),
              row['partition']+' RFQ')
        check(row['status']=='HOLD', row['partition']+' release')
    check(seen == Counter(i1), 'partition overlap')


def rails():
    # #49 Loads.csv values retain the original downstream efficiencies.
    loads = read(ROOT / 'studies/safety-rails/Loads.csv')
    lean = {'OVP5_A','OVP5_B','TEE12','ISO12','CAN_5V'}
    minimum = sum(D(row['V'])*D(row['Load_A']) for row in loads if row['Allocation'] in lean)
    check(minimum == D('2.02'), 'station allocations')
    print('Five station allocations before loss', minimum, 'W')
    for trial in ('I1','no preload','80% sensitivity'):
        demand = defaultdict(float)
        for row in loads:
            rail = row['Reservoir']
            if rail == 'BAT_RAW':
                continue
            w = float(row['Input_W'])
            if trial != 'I1' and int(row['Preload_ohm']):
                eff = 0.70 if trial == 'no preload' else 0.80
                w = float(row['V']) * float(row['Load_A']) / eff
            demand[rail] += w
        head = demand['HOLD12']
        station = sum(demand.values()) - head
        i = (head + 3 * station) / 10.8
        s = station / 10.8
        print(trial, 'head and station W', round(head,3), round(station,3))
        # Match couple.py's 5 mΩ joints, 4.5 mΩ board and 80% brick.
        for drop in (.12, .55):
            tail = 11.58 - drop - .40 - .005*s*6 - i*.0045
            bus = (i*10.8 + .005*s*s*14 + drop*i + i*i*.0045) / .80
            print(' ',drop,'V OR drop',round(tail,4),'V tail',round(bus,3),'W bus')
            check(station>2, 're-evaluate station veto')
        # Minimum number of parallel cans in a cold 1.25x load sensitivity.
        extra = 0
        for rail,n,c,rating,copies in [('HOLD12',6,.0047,3.96,1), ('TAP12',3,.0047,1.8,3),
                                       ('OVA12',1,.0022,.85,3), ('OVB12',1,.0022,.85,3)]:
            p = 1.25*demand[rail]
            def time_ms(k):
                v = 10.8 - (p/9)*(.18/k + .07)
                return 500*k*c*.8*.75*max(0,v*v-9.25**2)/p
            k = next(x for x in range(n,51) if time_ms(x) >= 20)
            extra += (k-n)*copies
            max_ramp = (rating - p/9)/(k*c*1.2*1000)
            print(' ',rail,round(time_ms(n),3),'ms, 20 ms needs', k,
                  'per rail, max V/ms for start', round(max_ramp,5))
        # ECA1EHG472 P.011. Next 25+ price tier at Newark 17T5003.
        check(25 <= 15 + extra < 100, 'price tier')
        delta = (15 + extra) * D('2.020') - 15 * D('2.890')
        print('  Additional cans',extra,'increment USD',dollars(delta),
              'added envelope cm3',round(8.064*extra,3))
    check(dollars(D('133.39')*D('.30')) == D('40.02'), 'conditional tariff')


if __name__ == '__main__':
    audit()
    rails()
    print('HOLD')
