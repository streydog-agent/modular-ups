"""Independent offline falsification checks. Prices are not offers or order quantities."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
DTC = HERE.parent
PUR = HERE.parents[2] / 'manufacturing' / 'purchasing'


def read(p):
    with p.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def check(test, text):
    if not test:
        raise ValueError(text)


def cents(amount):
    return amount.quantize(D('.01'), rounding=ROUND_HALF_UP)


def basket():
    prices = {}
    board = {(r['supplier'], r['sku']): r for r in read(DTC / 'boards/Listings.csv')}
    captures, domains = set(), Counter()
    seen, raw, sellers = set(), set(), defaultdict(list)
    allocations = read(PUR / 'Allocation.csv')
    by_key = defaultdict(list)
    for a in allocations:
        check(a['release_qty'] == '0' and a['status'] == 'HOLD', a['id'])
        by_key[a['line']].append(a['id'])
    for folder in ['boards', 'hardware', 'power']:
        for r in read(DTC / folder / 'Prices.csv'):
            if folder == 'boards':
                if r['scenario'] == 'GAP':
                    continue
                digest = board[r['supplier'], r['sku']]['html_sha256']
                sku = r['sku']
            elif folder == 'hardware':
                if r['basket'] not in ('EXACT', 'MATERIALS'):
                    continue
                digest, sku = r['page_sha256'], r['order_code']
            else:
                if r['study'] != 'IN':
                    continue
                digest, sku = r['sha256'], r['ordering_code']
            k = r['id']
            check(k not in prices and r.get('release_qty', '0') == '0', k)
            check(len(digest) == 64 and r['observed'] == '2026-12-26', k)
            captures.add(digest)
            domains[urlparse(r['url']).hostname] += 1
            lot = int(r['buy'])
            check(lot >= max(int(r['moq']), int(r['qty'])) and lot % int(r['pack']) == 0, k)
            check(cents(D(r['unit_usd']) * lot) == D(r['total_usd']), k)
            sites = r['scope'].split()
            if folder == 'hardware':
                check(all(i in by_key for i in sites), k)
                sites = [a for i in sites for a in by_key[i]]
            for i in sites:
                if r.get('basket') == 'MATERIALS':
                    raw.add(i)
                else:
                    check(i not in seen, 'Site repeated ' + i)
                    seen.add(i)
            prices[k] = r
            sellers[r['supplier'], sku].append(r)
    check(not raw & seen and 'CP-L501' not in (raw | seen), 'partial scope mix')
    check(len(prices) == 273 and len(captures) == 236, 'population or evidence changed')
    check(sum(n > 1 for n in Counter(r['mpn'] for r in prices.values()).values()) == 33, 'codes')
    short = set()
    for group in sellers.values():
        if len(group) > 1 and group[0]['stock'].isdigit():
            check(len({r['stock'] for r in group}) == 1, 'inconsistent shared stock')
            if int(group[0]['stock']) < sum(int(r['buy']) for r in group):
                short.update(r['id'] for r in group)
    check(short == {'B050', 'P.022', 'B139', 'B140'}, 'shared SKU stock conflicts')
    print(len(prices), 'prices from', len(captures), 'distinct page digests', domains)
    return prices


def extension(observation, n):
    tiers = {int(k): D(v) for k, v in (s.split('@') for s in observation['usd_tiers'].split())}
    if observation['stock'].isdigit():
        check(n <= int(observation['stock']), observation['code'] + ' stock')
    return cents(n * tiers[max(k for k in tiers if k <= n)])


def challenge():
    p = basket()

    def total(ids):
        return sum(D(p[k]['total_usd']) for k in ids)

    path = HERE / 'Evidence.csv'
    check(sha256(path.read_bytes()).hexdigest() ==
          '6efb8c86f7d4d4e6792cd736f8684ad572f101b4ff603773581ec4d6ad1b94a2', 'observations')
    offers = {}
    for r in read(path):
        check(r['status'] == 'HOLD' and r['release_qty'] == '0', r['screen'])
        if r['screen'] == 'CHECK':
            for k in r['sites_or_ids'].split():
                check(extension(r, int(p[k]['buy'])) == D(p[k]['total_usd'])
                      and r['stock'] == p[k]['stock'], 'recheck ' + k)
        else:
            offers[r['screen']] = r
    trial = total(p)
    check(trial == D('3011.52'), 'conditional comparator')
    inverter = total(['P.001'])
    trc = extension(offers['TRC'], 1)
    duty = cents(inverter * D('.30'))
    print('Inverter crossover %', cents(100 * (trc / inverter - 1)))
    print('Component comparison TRC', trial - inverter + trc, 'Mouser +30%', trial + duty)
    for screen in ('ARROW', 'THERM'):
        r = offers[screen]
        ids = r['sites_or_ids'].split()
        check(len(set(p[k]['mpn'] for k in ids)) == 1, 'not equivalent')
        new = extension(r, sum(int(p[k]['buy']) for k in ids))
        print(screen, total(ids), 'versus', new, 'delta', new - total(ids))
    fixed = total([k for k, r in p.items() if r.get('basket') == 'EXACT'])
    fixed += total(['P.001', 'P.007', 'P.008'])
    fab = sum(D(r['pool_usd'] or r['comparison_usd']) for r in read(DTC / 'boards/Fabrication.csv'))
    rate = D(next(r['model_USD'] for r in read(PUR / 'Bench.csv') if r['id'] == 'M-LAB'))
    labor = sum((104, 112, 24, 4, 2)) * rate / 60
    check((fixed, fab, labor) == (D('610.50'), D('529.49'), D('369')), 'anchors')
    body = extension(offers['SIX'], 18)
    print('Rejected pair per module, three modules', extension(offers['TWO'], 6))
    for step in (fixed, fixed + fab, fixed + fab + body, fixed + fab + body + labor):
        print('Screen', step, 'room and reduction % for other', trial - fixed)
        for target in (2000, 1500):
            room = target - step
            print(' ', target, room, cents(100 * (1 - room / (trial - fixed))) if room >= 0 else 'fails')
    c01 = D(next(r['kit_USD'] for r in read(PUR / 'Order.csv') if r['line'] == 'CP-L501'))
    caps = {r['ceiling_usd']: D(r['cap_usd']) for r in read(DTC / 'rollup/Caps.csv')
            if r['group'] == 'Three reactors'}
    check(c01 == 720 and caps == {'1500': D('200.19'), '2000': D('294.32')}, 'reactor comparison')
    # The next lower tier is at 500, above observed stock. Keep the 50+ rate at 100.
    for n, expected in [(18, '171.90'), (25, '208.25'), (50, '409.00'), (100, '818.00')]:
        cost = extension(offers['SIX'], n)
        check(cost == D(expected), f"AGP2923-103KL tier for {n}")
        print('Bodies', n, cost, 'room vs C01, 2k, 1.5k', c01 - cost,
              caps['2000'] - cost, caps['1500'] - cost)


def electrical():
    width, depth, length = 26.92 + .51, 23.24 + .51 + 3.3 + .5, 16.97
    print(f'2 x 3 mm {2*width:.2f} {depth:.2f} {3*length:.2f}, nominal mass {6*37} g')
    print('Low series L uH after 10% tolerance + 10% drop', 60 * .9**2)
    print('Needed mean uH at original floor', round(64.6 / 6, 3), 'energy mJ', .5 * 81.6 * 27**2 / 1000)
    print('Two 33 uH at 30% drop, high tolerance', 2 * 33 * 1.10 * .7)
    hot = 6 * 2.6 * (1 + .00393 * 80)  # Take 25 C max as the conservative 20 C proxy.
    print('Hot mOhm bodies and room', round(hot, 3), round(23.4 - hot, 3), 'loss room W', 8 - 12**2 * .0234)
    for lh in (54.4, 48.6):
        for f in (100, 90):
            pp = .44 * .56 * 52.5 * 1000 / (f * lh)
            print(lh, 'uH', f, 'kHz crest A', round(240 / (24 * .88) + pp / 2, 3))


if __name__ == '__main__':
    challenge()
    electrical()
    print('HOLD')
