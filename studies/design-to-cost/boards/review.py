"""Roll up only the boards assigned to this study. Standard library, offline."""
import csv
import io
import math
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MAN = ROOT / 'manufacturing'
PCBA = MAN / 'pcba'


def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def output(name, records):
    fp = io.StringIO()
    writer = csv.DictWriter(fp, fieldnames=records[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    payload = fp.getvalue().encode()
    path = HERE / name
    if sys.argv[1:] == ['--write']:
        path.write_bytes(payload)
    elif payload != path.read_bytes():
        raise ValueError('Review calculation differs from ' + name)


def money(x):
    return D(x).quantize(D('0.01'), rounding=ROUND_HALF_UP)


def joined(items):
    return ' '.join(sorted(set(items)))


def group(row):
    key, study = row['candidate'], row['study_code']
    if row['packet'] == 'Bare':
        return 'FAB', row['line']
    if not key:
        return ('STUDY', study) if study else ('DESIGN', row['line'])
    suffixes = {'LTC1968IMS8': 'LTC1968IMS8#PBF', '74HC390D': '74HC390D,653'}
    if key in suffixes or study:
        return 'ALIAS', study or suffixes[key]
    return 'EXACT', key


# A ceramic starting point only. Even a shared leading string leaves bias,
# application class, tolerance and mechanics for independent disposition.
CERAMICS = {
    'C3225X7R2A225K230AB': 'C3225X7R2A225KT0L0U',
    'C2012X7R1E225K125AB': 'C2012X7R1E225KT0J0N',
    'C2012X7R1E474K125AA': 'C2012X7R1E474KT000N',
    'C1608X7R1H223K080AA': 'C1608X7R1H223KT000N',
    'C1608C0G1H332J080AA': 'C1608C0G1H332JT000N',
    'C1608C0G2A101J080AA': 'C1608C0G2A101JT000N',
    'C1608X7R2A103K080AA': 'C1608X7R2A103KT000N',
    'C1608C0G1H220J080AA': 'C1608C0G1H220JT000N',
    'C1005X7R1H104K050BB': 'C1005X7R1H104KT000F',
    'C2012X7R2A104K125AA': 'C2012X7R2A104KT0L0U',
    'C1005C0G1H102J050BA': 'C1005C0G1H102JT000F',
    'C2012X5R1A226K125AB': 'C2012X5R1A226KT000N',
    'C2012X7R1C475K125AB': 'C2012X7R1C475KTJ00N',
    'C1608C0G1H221J080AA': 'C1608C0G1H221JT000N',
    'C1608C0G2A102J080AA': 'C1608C0G2A102JT000N',
    'C1608X7R1E224K080AC': 'C1608X7R1E224KT000N',
    'C1608X7R1E474K080AB': 'C1608X7R1E474KT000N',
    'GRM21BR61C475KA73L': 'GRM21BR61C475KA88L',
}
# Explicit alternate manufacturers with published tiers in Listings.csv.
SECOND = {'C3225X7R2A225K230AB': 'GRM32ER72A225KA35L',
          'C1005X7R1H104K050BB': 'GRM155R71H104KE14D'}
BOARD_NAMES = ['Power', 'Control', 'Supervisor', 'ClockHead', 'Carrier', 'Tail']
gates = {
    'Power': '4 x 70 um, cap and fill U501 vias, plate, retained ring, C502 holes.',
    'Control': 'Mixed 6 layers and 352 blind vias each. Sequential build, U1802 fill and cap.',
    'Supervisor': '6 layers, 745 x 0.20 mm vias, wall, mask, isolation and net coupons.',
    'ClockHead': '4 x 35 um, 1.62 mm with masks, isolated front S18 seat and return.',
    'Carrier': '2 x 70 um, eight plated fits, isolation and power brick support.',
    'Tail': 'Confirm proposed two foils, seats, drills and independent code returns.'
}
warnings = {
    'WSK25125L000DEA': 'Reject 1 W R501 against 2 W requirement. New sensing layout required.',
    'APL90A821LH080': 'Straight leads only. No forming or sorting yield included.',
    'iQE48017A120V-001-R': '54 week manufacturer lead. Preserve negative logic, isolation and trim.',
    'SQJQ112E-T1_GE3': 'PowerPAK 8 x 8L vs LFPAK88. Confirm G1 and S2–4 overlay or re-layout.',
    'LTC1968IMS8#PBF': 'Preserve independent analog RMS path, thermal budget and accuracy.',
    'INA241A4IDDFR': 'Confirm DDF land, gain and reserved pin.',
    'INA241A3IDGKR': 'Verify DGK pin 4, ground and gain.',
    'TLV3201AIDBVR': 'Check full threshold, delay and common-mode windows after suffix review.',
    'C3225X7R2A225K230AB': 'Hold for installed thickness, bias and pulse proof.',
    'STM32G474RET6': 'No supply commitment. Verify timers, boot, ADC and flash configuration.',
    'LCMXO2-1200HC-6SG32I': 'Preserve 100 MHz independent phase proof. No image or timing signoff.'
}


def cost(offer, demands):
    """Return an auditable quantity, break, spend and availability class."""
    moq, pack = int(offer['moq']), int(offer['pack'])
    assert moq > 0 and pack > 0
    assembly = offer['channel'] == 'Assembly'
    if assembly:
        # Model separated PCBA jobs. Attrition fields are not binding terms.
        lots = [max(moq, q + int(offer['loss'])) for q in demands.values()]
    else:
        lots = [max(moq, sum(demands.values()))]
    lots = [math.ceil(q / pack) * pack for q in lots]
    tiers = {int(k): D(v) for k, v in (t.split('@') for t in offer['tiers_usd'].split())}
    breaks = [max(t for t in tiers if t <= q) for q in lots]
    # Each assembly lot must stay in the same price tier to aggregate.
    assert len(set(breaks)) == 1
    unit = tiers[breaks[0]]
    qty = sum(lots)
    stock = offer['stock']
    if stock.isdigit() and int(stock) >= qty:
        availability = 0
    elif stock == 'InStock':
        availability = 1
    elif stock == 'Unknown':
        availability = 2
    else:
        availability = 3
    return dict(buy=qty, unit_usd=unit, total_usd=money(qty * unit),
                price_break=breaks[0], lots='+'.join(map(str, lots)),
                availability=availability)


def rank(pair):
    offer, terms = pair
    return (offer['channel'] == 'Assembly', terms['availability'] >= 2,
            terms['availability'] == 3, terms['total_usd'], terms['availability'],
            offer['supplier'], offer['sku'])


def price_groups(groups, listings):
    rows, alternatives = [], []
    for index, ((kind, key, design), entries) in enumerate(sorted(groups.items()), 1):
        demands = Counter()
        for x in entries:
            demands[x['assembly']] += int(x['kit'])
        quantity = sum(demands.values())
        needs = ' '.join(f'{b}={q}' for b, q in demands.items())
        codes = {key, CERAMICS.get(key), SECOND.get(key)}
        options = sorted([(o, cost(o, demands)) for o in listings if o['mpn'] in codes], key=rank)
        item = entries[0]['description'].split(' / ')[0]
        note = warnings.get(key, '')
        if kind == 'FAB':
            note = gates[entries[0]['assembly']]
        elif kind == 'DESIGN':
            note = entries[0]['follow_up']
        elif kind == 'ALIAS':
            note = f"Suffix study for {entries[0]['candidate']}. {note}"
        elif kind == 'STUDY':
            note += ' Unspecified fits. Validate separately at every site.'
        scenario, status = 'GAP', 'OPEN'
        unit, total, buy, price_break, lots = [''] * 5
        mpn = key if kind not in {'DESIGN', 'FAB'} else ''
        offer = defaultdict(str)
        if options:
            offer, terms = options[0]
            mpn = offer['mpn']
            unit, total, buy = (terms[k] for k in ('unit_usd', 'total_usd', 'buy'))
            price_break, lots = terms['price_break'], terms['lots']
            assembly = offer['channel'] == 'Assembly'
            scenario = 'BASE' if kind == 'EXACT' and key == mpn and not assembly else 'OPTION'
            status = 'LIST' if not assembly and terms['availability'] == 0 else 'LIMITED'
            if key != mpn:
                note += f' Different ceramic from {key}. Validate derating and dimensions.'
            if assembly:
                note += ' JLCPCB assembly required. Modeled loss per design, fees separate.'
            elif offer['channel'] == 'ECIA':
                note += ' ECIA distributor tier. Verify piece increment.'
            else:
                note += ' ' + offer['comment'].split('Search result via')[0]
        elif kind not in {'FAB', 'DESIGN'}:
            note += ' No admissible small-lot listing in sample.'
        id_ = f'B{index:03}'
        for other, model in options:
            alternatives.append(dict(id=id_, chosen=int(other is offer), mpn=other['mpn'],
                supplier=other['supplier'], sku=other['sku'], channel=other['channel'],
                qty=quantity, stock=other['stock'], **model))
        p01 = money(sum(int(v['kit']) * D(v['normalized']) for v in entries))
        rows.append(dict(id=id_, scenario=scenario, item=item, mpn=mpn,
            supplier=offer['supplier'], url=offer['url'], observed=offer['observed'],
            qty=quantity, unit='ea', pack=offer['pack'], moq=offer['moq'], buy=buy,
            unit_usd=unit, total_usd=total, stock=offer['stock'], status=status,
            scope=joined(v['id'] for v in entries), note=' '.join(note.split()),
            lines=joined(v['line'] for v in entries), demand=needs, kind=kind,
            baseline_code=key, sku=offer['sku'], channel=offer['channel'], lots=lots,
            price_break=price_break, p01_usd=p01, release_qty=0))
    return rows, alternatives


def assembly(records):
    """Standard assembly card only. Excludes materials, special operations and inspection."""
    output_rows = []
    for board in BOARD_NAMES:
        path = PCBA / 'HOLD' / board
        placements = read(path / 'Assembly.csv')
        smt = [x for x in placements if x['operation'] == 'SMT']
        hand = [x for x in placements if x['operation'] == 'HAND']
        refs = {x['reference'] for x in smt}
        pads = [x for x in read(path / 'Pads.csv') if x['ref'] in refs]
        count = 3 if board in {'Power', 'Control'} else 1
        sides = len({x['side'] for x in smt})
        # One feeder per P01 costing line per design, even if both faces use it.
        feeders = {records[f"P.{board}.{x['reference']}"]['line'] for x in smt}
        # Multiple copper patches can share one component termination.
        joints = len({(x['ref'], x['pin']) for x in pads}) * count
        setup = D('25.56') * sides
        stencil = D('8.21') * sides
        loading = D('1.53') * len(feeders)
        placement = D('0.0016') * joints
        output_rows.append(dict(board=board, qty=count, sides=sides, fits=len(smt)*count,
            hand=len(hand)*count, smt_pads=len(pads)*count, joints=joints,
            feeders=len(feeders), setup_usd=setup, stencil_usd=stencil,
            loading_usd=loading, placement_usd=placement,
            modeled_usd=money(setup + stencil + loading + placement)))
    return output_rows


def stock_view(rows):
    """Check all repeated selections against a single published inventory."""
    demand = Counter()
    for row in rows:
        if row['sku']:
            demand[row['supplier'], row['sku']] += row['buy']
    groups = defaultdict(list)
    for row in rows:
        stock = row['stock']
        if stock.isdigit():
            balance = int(stock) - demand[row['supplier'], row['sku']]
            stock = 'Sufficient' if balance >= 0 else 'Short' if int(stock) else 'Zero'
        if not stock:
            stock = 'Open'
        tag = 'PCBA' if row['channel'] == 'Assembly' else 'Catalog'
        if row['status'] == 'OPEN':
            tag = 'Fabrication' if row['kind'] == 'FAB' else 'Components'
        groups[row['scenario'], tag, stock].append(row)
    result = []
    for (scenario, tag, stock), parts in sorted(groups.items()):
        result.append(dict(scenario=scenario, channel=tag, stock=stock, rows=len(parts),
            required=sum(r['qty'] for r in parts),
            buy=sum(r['buy'] for r in parts) if scenario != 'GAP' else '',
            total_usd=sum(r['total_usd'] for r in parts) if scenario != 'GAP' else '',
            p01_usd=sum(r['p01_usd'] for r in parts), ids=joined(r['id'] for r in parts)))
    return result


def overbuy(rows, listings):
    """Unapplied alternatives at the same supplier, for the same reference group."""
    lookup = {(v['supplier'], v['sku']): v for v in listings}
    result = []
    for r in rows:
        if r['channel'] not in ('Direct', 'ECIA'):
            continue
        listing = lookup[r['supplier'], r['sku']]
        options = []
        for term in listing['tiers_usd'].split():
            qty, unit = term.split('@')
            qty = int(qty)
            amount = money(D(unit) * qty)
            if qty <= r['buy'] or qty % int(r['pack']) or amount >= r['total_usd']:
                continue
            if r['stock'].isdigit() and int(r['stock']) < qty:
                continue
            options.append((amount, qty, unit))
        if options:
            amount, qty, unit = min(options)
            result.append(dict(id=r['id'], scenario=r['scenario'], mpn=r['mpn'],
                supplier=r['supplier'], stock=r['stock'], qty=r['qty'], buy=r['buy'],
                total_usd=r['total_usd'], more_units=qty - r['buy'], alternate_buy=qty,
                alternate_unit_usd=unit, alternate_usd=amount, saving_usd=r['total_usd'] - amount))
    return result


def fabrication():
    """Gold Phoenix 50 sq in rigid benchmark, USD. No production equivalence."""
    boards = {v['board']: v for v in read(PCBA / 'Inventory.csv')}
    out = []
    for board in BOARD_NAMES:
        v = boards[board]
        qty = 3 if board in {'Power', 'Control'} else 1
        layers = int(v['layers'])
        area = D(v['width_mm']) * D(v['height_mm']) / D('645.16')
        drills = read(PCBA / 'HOLD' / board / 'Drill.csv')
        diameter = min(D(x['tool_mm']) for x in drills)
        copper = 2 if board in {'Power', 'Control', 'Carrier'} else 1
        # Single-design standard construction. Select 11 mil for 0.30 mm.
        base = D({2: '39.99', 4: '79.99', 6: '119.99'}[layers])
        copper_fee = {2: 10, 4: 10, 6: 20}[layers] if copper == 2 else 0
        drill = {D('0.2'): 15, D('0.3'): 10}.get(diameter, 0)
        width = 15 if board == 'Supervisor' else 0
        test = 20 if layers == 2 else 0
        hal = 10
        assert area * qty <= 50
        pool = board in {'ClockHead', 'Tail'}
        sample = max(qty, math.ceil(10 / area))
        out.append(dict(board=board, layers=layers, qty=qty, width_mm=v['width_mm'],
            height_mm=v['height_mm'], kit_area_in2=money(qty * area), lot_in2=50,
            raw_max_pcs=int(50 / area), base_usd=base, assumed_oz=copper,
            copper_usd=copper_fee, min_hole_mm=diameter, hole_usd=drill,
            trace_mil='4' if width else '>=7', trace_usd=width, test_usd=test,
            lead_free_hal_usd=hal, comparison_usd=base+copper_fee+drill+width+test+hal,
            pool_qty=sample if pool else '', pool_in2=money(sample * area) if pool else '',
            pool_usd=money(sample * area * (D('0.5') if layers == 2 else 1)) if pool else '',
            sources='gp1 gpp gp2' if pool else 'gp1 gpp', status='BENCHMARK ONLY'))
    assert sum(x['base_usd'] for x in out) == D('479.94')
    assert sum(x['comparison_usd'] for x in out) == D('679.94')
    return out


def main():
    assert sys.argv[1:] in ([], ['--write'])
    allocation = read(MAN / 'purchasing' / 'Allocation.csv')
    records = {v['id']: v for v in allocation if v['id'].startswith(('P.', 'Fab.'))
               or v['id'] in ('I.PCB2501', 'I.U2501')}
    assert len(records) == 561
    groups = defaultdict(list)
    order = {v['line']: v for v in read(MAN / 'purchasing' / 'Order.csv')}
    for v in records.values():
        assert v['status'] == 'HOLD' and v['release_qty'] == '0'
        v['normalized'] = order[v['line']]['kit_unit_USD']
        kind, key = group(v)
        design = v['assembly'] if kind == 'STUDY' else ''
        groups[kind, key, design].append(v)
    listings = read(HERE / 'Listings.csv')
    assert all(re.fullmatch('[0-9a-f]{64}', x['html_sha256']) and
               x['url'].startswith('https://') for x in listings)
    rows, alternatives = price_groups(groups, listings)
    assert Counter(records.keys()) == Counter(i for x in rows for i in x['scope'].split())
    assert len({x['id'] for x in rows}) == len(rows)
    assert len({(v['supplier'], v['sku']) for v in listings}) == len(listings)
    assert all(x['buy'] >= max(x['qty'], int(x['moq'])) and x['buy'] % int(x['pack']) == 0
               and money(x['unit_usd'] * x['buy']) == x['total_usd']
               for x in rows if x['status'] != 'OPEN')
    assert all(('P.Control.R501' not in x['scope'].split() and x['kind'] != 'DESIGN')
               or x['status'] == 'OPEN' for x in rows)
    for tag, fits, units, cost_usd in [('BASE', 261, 268, '532.11'), ('OPTION', 827, 1760, '250.92')]:
        matched = [x for x in rows if x['scenario'] == tag]
        assert sum(x['qty'] for x in matched) == fits
        assert sum(x['buy'] for x in matched) == units
        assert sum(x['total_usd'] for x in matched) == D(cost_usd)
    assert sum(x['qty'] for x in rows if x['kind'] == 'STUDY' and x['scenario'] == 'OPTION') == 683
    assert sum(x['qty'] for x in rows if x['kind'] == 'FAB') == 10
    assert sum(x['qty'] for x in rows if x['kind'] in ('EXACT', 'ALIAS')) == 416
    assert sum(x['qty'] for x in rows if x['kind'] in ('STUDY', 'DESIGN')) == 833
    assert sum(x['p01_usd'] for x in rows) == D('2462.09')
    assert all((x['status'] == 'OPEN') == (x['total_usd'] == '') for x in rows)
    work = assembly(records)
    assert [sum(x[k] for x in work) for k in ('fits', 'hand', 'sides')] == [1233, 16, 7]
    trial = read(ROOT / 'consolidation' / 'source-integration' / 'ViaTrial.csv')
    blind = [x for x in trial if x['R1'] == 'blind']
    assert Counter(x['limiting_object'].split()[0] for x in blind) == {'land': 102, 'track': 250}
    assert sum(30 <= D(x['u_mm']) < 40 and 30 <= D(x['v_mm']) < 60 for x in blind) == 90
    assert sum(x['modeled_usd'] for x in work) == D('592.09')
    for filename, data in [('Prices.csv', rows), ('Comparisons.csv', alternatives),
                           ('Assembly.csv', work), ('Coverage.csv', stock_view(rows)),
                           ('Fabrication.csv', fabrication()),
                           ('Breaks.csv', overbuy(rows, listings))]:
        output(filename, data)
    print('Field, group, required units, USD, covered P01 and open P01')
    for field in ['scenario', 'kind', 'channel', 'status']:
        for key in sorted({x[field] for x in rows}):
            subset = [x for x in rows if x[field] == key]
            print(field, key, sum(x['qty'] for x in subset), sum(x['total_usd'] or 0 for x in subset),
                  sum(x['p01_usd'] for x in subset if x['total_usd']),
                  sum(x['p01_usd'] for x in subset if not x['total_usd']))


if __name__ == '__main__':
    main()
