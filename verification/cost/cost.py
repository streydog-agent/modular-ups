"""Rebuild the offline Compact population and cost exhibits. Purchases are disabled."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING
import hashlib
import io
import re

from population import HERE, ROOT, INPUTS, E, M, population, read

MONEY = D('.01')
SCENARIOS = ('low', 'plan', 'high')
STATUS = ('Counted', 'Flag', 'Short', 'Assembly', 'Reel', 'Unquoted')
CATALOG = STATUS[:3]
GROUPS = ('Catalog', 'Part gaps', 'Functions', 'Installation', 'Mechanics', 'Bare PCBs')
BOARD = ('Power', 'Control', 'Supervisor', 'ClockHead', 'Tail')
BUDGET = D('2000')


def cents(x):
    return D(x).quantize(MONEY, rounding=ROUND_HALF_UP)


def vector(v=0):
    return [D(v)] * len(SCENARIOS)


def total(*vectors):
    return [sum(t) for t in zip(*vectors)] if vectors else vector()


def indexed(name, column):
    rows = read(HERE / (name + '.csv'))
    result = {r[column]: r for r in rows}
    assert len(rows) == len(result) and '' not in result, name
    assert all(None not in r and None not in r.values() for r in rows)
    return result


def offers():
    data = indexed('Offers', 'mpn')
    for m, row in data.items():
        assert row['channel'] in ('Catalog', 'Reel', 'Assembly')
        assert (row['vendor'] == 'JLCPCB') == (row['channel'] == 'Assembly')
        assert all(row[c] for c in row)
        assert row['url'].startswith('https://') and row['page'].startswith('https://')
        assert re.fullmatch('[0-9a-f]{64}', row['sha256']), m
        assert re.fullmatch(r'20\d\d-\d\d-\d\d(T\d\d:\d\d:\d\dZ)?', row['observed'])
        terms = [j.split('@') for j in row['USD_each'].split()]
        tiers = {int(k): D(v) for k, v in terms}
        assert len(tiers) == len(terms) and sorted(tiers) == list(tiers)
        assert min(tiers) >= 1 and min(tiers.values()) > 0
        assert int(row['increment']) >= 1 and int(row['moq']) >= 1
        row['tiers'] = tiers
    return data


def evaluate(row, need):
    """Return nearest lot and cheaper break overbuy if available at that supplier."""
    tiers = row['tiers']
    step, moq = int(row['increment']), int(row['moq'])
    def line(n):
        q = (max(n, moq) + step - 1) // step * step
        level = max(i for i in tiers if i <= q)
        price = tiers[level]
        return (cents(q * price), q, level, price)
    assert need >= min(tiers) or moq >= min(tiers), row['mpn']
    first = line(need)
    flag = row['stock']
    stock = int(flag) if flag.isdecimal() else 0
    # Do not turn a stocked minimum into a shortage just to get a break.
    options = [line(b) for b in tiers if b >= first[1]]
    best = min([first] + [t for t in options if stock < first[1] or stock >= t[1]])
    cash, bought, level, unit = best
    availability = 'Counted' if stock >= bought else ('Flag' if flag == 'InStock' else 'Short')
    kind = row['channel'] if row['channel'] != 'Catalog' else availability
    return dict(kind=kind, available=availability, minimum=first[1], min_unit=first[3], min_fit=cents(need * first[3]),
                min_cash=first[0], buy=bought, tier=level, unit=unit, cash=cash,
                fit=cents(need * unit), extra=bought - need)


def pricing(sites, quotes, gaps):
    totals = Counter()
    locations = defaultdict(list)
    for x in sites.values():
        if x.mpn:
            totals[x.mpn] += x.qty
            locations[x.mpn].append(x)
    assert not quotes.keys() - totals.keys(), quotes.keys() - totals.keys()
    assert gaps.keys() == {m for m in totals if m not in quotes or quotes[m]['channel'] != 'Catalog'}, (
        'Update Offers and Unpriced', gaps.keys() ^ {m for m in totals
                                                    if m not in quotes or quotes[m]['channel'] != 'Catalog'})
    lines = {}
    fitted = {}
    for m, n in totals.items():
        if m not in quotes:
            lines[m] = {'kind': 'Unquoted'}
            continue
        o = quotes[m]
        rec = evaluate(o, n)
        lines[m] = rec
        if rec['kind'] not in CATALOG:
            continue
        # Allocate the single pooled line's cents by largest remainder, keeping the
        # total exact even for split estates with tiny fractional-cent unit prices.
        remaining = rec['fit']
        fracs = []
        for s in locations[m]:
            exact = s.qty * rec['unit']
            fitted[s.key] = (exact // MONEY) * MONEY
            remaining -= fitted[s.key]
            fracs.append((fitted[s.key] - exact, s.key))
        for _, key in sorted(fracs)[:int(remaining / MONEY)]:
            fitted[key] += MONEY
        assert sum(fitted[x.key] for x in locations[m]) == rec['fit']
    ranked = sorted(lines, key=lambda m: (-lines[m].get('fit', D(0)), m))
    gross = sum(x['fit'] for x in lines.values() if x['kind'] in CATALOG)
    cumulative = D(0)
    basket = []
    for m in ranked:
        r, o = lines[m], quotes.get(m, {})
        included = r['kind'] in CATALOG
        if included:
            cumulative += r['fit']
        groups = Counter()
        for s in locations[m]:
            groups[s.group] += s.qty
        basket.append([m, totals[m], r['kind'], o.get('vendor', ''), o.get('stock', ''),
                       o.get('moq', ''), o.get('increment', ''),
                       *(r.get(c, '') for c in ('minimum', 'min_unit', 'min_fit', 'min_cash', 'buy',
                                                 'extra', 'tier', 'unit', 'fit', 'cash')),
                       cents(cumulative * 100 / gross) if included else '',
                       ' | '.join('%s x%d' % (k, v) for k, v in groups.items()),
                       gaps.get(m, {}).get('reason', '')])
    assert cumulative == gross
    return totals, lines, fitted, basket


def allowances(sites, rates, gaps, boards):
    # PCB lots use the trial process minimum. Wire rates are per foot. Other
    # rates are per functional set or geometry group unit, assumed exact quantity.
    fuses = read(M / 'FuseRuns.csv')
    assert [x['id'] for x in fuses] == ['T14', 'T15', 'T16', 'T17']
    mm = {'WIRE10': D(650), 'WIRE24': D(650),
          'WIRE16': sum(D(x['length_mm']) for x in fuses)}
    assert mm['WIRE16'] == D('141.852414')
    rate_qty = Counter()
    labels = {}
    for s in sites.values():
        label = s.rate or gaps.get(s.mpn, {}).get('rate')
        if label:
            rate_qty[label] += s.qty
            labels[s.key] = label
    assert rate_qty.keys() == rates.keys() | boards.keys(), rate_qty.keys() ^ (rates.keys() | boards.keys())
    fitted, extras, comparison = {}, {}, []
    for label, units in sorted(rate_qty.items()):
        values = rates.get(label) or boards[label]
        scale = D(1)
        if label in mm:
            scale = mm[label] / D('304.8')
            buy = (scale * units * D('1.10')).to_integral_value(rounding=ROUND_CEILING)
        elif label in boards:
            assert units == int(values['qty'])
            minimum, step = int(values['moq']), int(values['multiple'])
            buy = (max(units, minimum) + step - 1) // step * step
        else:
            buy = units
        u = [D(values[c]) for c in SCENARIOS]
        assert u == sorted(u) and u[0] > 0, label
        allocated = vector()
        for key, code in labels.items():
            if code == label:
                before = [cents(i) for i in allocated]
                allocated = total(allocated, [scale * sites[key].qty * value for value in u])
                fitted[key] = [cents(i) - j for i, j in zip(allocated, before)]
        fit = [cents(i) for i in allocated]
        cash = [cents(buy * value) for value in u]
        extras[label] = [v - w for v, w in zip(cash, fit)]
        comparison.append([label, units, (scale * units).quantize(D('.0001')), buy,
                           'ft' if label in mm else 'ea', *fit, *cash])
    return labels, fitted, extras, sorted(comparison, key=lambda r: (-r[6], r[0]))


def section(s, priced, installation):
    if s.key in priced:
        return 'Catalog'
    if s.mpn:
        return 'Part gaps'
    if s.key.startswith('CAD.'):
        return 'Mechanics'
    if s.key.startswith('Fab.'):
        return 'Bare PCBs'
    if s.key in installation:
        return 'Installation'
    return 'Functions'


def coverage(sites, lines, labels, priced, model):
    installation = indexed('Installation', 'key')
    ledger = []
    estimates = defaultdict(vector)
    groups = defaultdict(lambda: defaultdict(vector))
    for key, s in sorted(sites.items()):
        k = section(s, priced, installation)
        kind = lines[s.mpn]['kind'] if s.mpn else 'Open'
        v = vector(priced[key]) if k == 'Catalog' else model[key]
        estimates[k] = total(estimates[k], v)
        groups[s.group][k] = total(groups[s.group][k], v)
        ledger.append([key, s.group, s.qty, s.description, s.mpn, kind,
                       labels.get(key, ''), k, priced.get(key, ''), *(v if k != 'Catalog' else ('', '', ''))])
    detail = []
    for name, chunks in groups.items():
        detail.append([name, *[cents(chunks[k][1]) for k in GROUPS],
                       *total(*chunks.values())])
    assert total(*[r[-3:] for r in detail]) == total(*estimates.values())
    return estimates, ledger, sorted(detail, key=lambda r: (-r[-2], r[0]))


def support(sites):
    board = Counter()
    for s in sites.values():
        if s.group in BOARD or s.key == 'Carrier.U2501':
            board[s.group if s.group in BOARD else 'Carrier'] += s.qty
    hand = sum(sites[k].qty for k in ('Power.C502', 'Power.L501', 'Power.L502',
                                      'Power.D503', 'Power.D504', 'Carrier.U2501'))
    counts = {'SMT': sum(board.values()) - hand, 'HAND': hand}
    costs = defaultdict(vector)
    for row in indexed('Support', 'id').values():
        n = row['qty']
        quantity = int(n) if n.isdecimal() else counts[n]
        values = [cents(quantity * D(row[k])) for k in SCENARIOS]
        assert values == sorted(values) and values[0] > 0
        category = row['section']
        costs[category] = total(costs[category], values)
    return costs, board, counts


def stack_checks():
    # Drill capability is part of the RFQ. Do not apply a headline price
    # for ordinary single-lamination FR4 to blind vias or filled pads.
    for proj, layers in dict(Power=6, Control=6, Supervisor=6, ClockHead=4,
                             Carrier=2, Tail=2).items():
        path = E / proj / (proj + '.kicad_pcb')
        INPUTS.add(path)
        pcb = path.read_text(encoding='utf-8')
        assert len(re.findall(r'(?m)^\s*\(\d+ "[^"]+\.Cu" ', pcb)) == layers, proj
        if proj == 'Control':
            assert pcb.count('(via blind') == 352
        if proj == 'Power':
            assert len(re.findall(r'"[^"]+\.Cu"\s*\(type "copper"\)\s*\(thickness 0\.07\)', pcb)) == 6
    via = Counter(v['disposition'] for v in read(E / 'PowerVias.csv'))
    assert via == {'U501 fill + cap': 16, 'thermal fill + cap + mask': 20,
                   'Cu fill + cap + mask': 24, 'screen': 224}


def scope_checks(sites, totals, board):
    assert board == dict(Power=384, Control=684, Supervisor=189, ClockHead=12, Tail=4, Carrier=1), board
    assert sum(s.qty for s in sites.values() if s.group == 'Bare PCBs') == 10
    for m, n in {'AGP2923-103KL': 6, '0314010.MXP': 6, '0031.1631': 6, '0031.1613': 6,
                 'LLS1K682MELB': 6, 'CQB100W8-36S12N': 1, '9GA0412P6G001': 3,
                 'BU-111-2': 3, 'BU-111-0': 3, 'NTCLE413E2103F106A': 6,
                 'G7SA-3A1B DC12': 2, 'NTS-450-148US': 1, 'TPSM843A26RDGR': 2,
                 'TPS552892RYQR': 1, 'NTS-1700-148US': 0, 'SCWN03A-12': 0}.items():
        assert totals[m] == n, (m, totals[m])
    for key, n in {'SharedHead.C91001': 4, 'SharedHead.C91003': 2,
                   'SharedStation.F9671': 3, 'SharedStation.K9671': 3,
                   'SharedStation.R9670': 3, 'Clip.FSRC': 3, 'Clip.Sense': 30,
                   'Harness.Fuse': 3, 'CAD.S10D': 105, 'CAD.T6': 12,
                   'Harness.StationFace': 6, 'Harness.HeadFace': 1,
                   'Front.K8101': 3, 'Front.K90008': 3, 'Disconnect.K501': 3}.items():
        assert sites[key].qty == n, key
    assert not any(k.endswith(('.K90011', '.K90006', '.U91001', '.R2504')) for k in sites)
    assert len(set(sites)) == len(sites)


def price_summary(lines, quantities):
    result = []
    for kind in STATUS + ('Catalog',):
        part = {m: r for m, r in lines.items() if r['kind'] == kind
                or (kind == 'Catalog' and r['kind'] in CATALOG)}
        result.append([kind, len(part), sum(quantities[m] for m in part),
                       *(sum(r[k] for r in part.values()) if kind != 'Unquoted' else ''
                         for k in ('minimum', 'min_fit', 'min_cash', 'buy', 'fit', 'cash'))])
    return result


def tiers_by_quantity(quantities, quotes):
    result = []
    for n in (1, 10, 100):
        subset = {m: evaluate(q, quantities[m] * n) for m, q in quotes.items()
                  if q['channel'] == 'Catalog'}
        f, b = [sum(r[key] for r in subset.values()) for key in ('fit', 'cash')]
        parts = Counter(x['kind'] for x in subset.values())
        result.append([n, len(subset), *(parts[k] for k in CATALOG),
                       f, b, cents(f / n), cents(b / n)])
    return result


def scenarios(estimates, extra, support_cost, pricing_table):
    fit, cash = pricing_table[-1][-2:]
    assert estimates['Catalog'][1] == fit
    cost = total(*estimates.values())
    inventory = total(vector(cash - fit), *extra.values())
    materials = total(cost, inventory)
    bench = total(materials, support_cost['Consumables'])
    contract = total(bench, support_cost['Setup'], support_cost['Conversion'])
    shipped = total(contract, support_cost['Delivery'])
    return [
        ['1', 'Catalog only incl shortages', 'Observation', *estimates['Catalog']],
        *[['1', k, 'Engineering allowance', *estimates[k]] for k in GROUPS[1:]],
        ['2', 'All material at fitted quantities', 'Model subtotal', *cost],
        ['3', 'Extra catalog pieces plus PCB lots and wire offcuts', 'Inventory delta', *inventory],
        ['4', 'One kit material cash', 'Model subtotal', *materials],
        ['4', 'Above 2000 material target', 'Margin consumed beyond target',
         *[c - BUDGET for c in materials]],
        ['5', 'Consumables', 'Process allowance', *support_cost['Consumables']],
        ['6', 'Material and consumables', 'Model subtotal', *bench],
        ['7', 'CAM and assembly setup', 'Build NRE allowance', *support_cost['Setup']],
        ['7', 'Contract integration and inspection', 'Conversion allowance', *support_cost['Conversion']],
        ['8', 'First build before delivery', 'Model subtotal', *contract],
        ['9', 'Delivery', 'Separate freight allowance', *support_cost['Delivery']],
        ['10', 'Delivered first build before tax', 'Model subtotal', *shipped],
        *[['Outside', k, 'Separate partial scenario', *support_cost[k]]
          for k in ('Tools', 'Fixture', 'Lab')],
    ]


def run(write):
    stack_checks()
    sites, excluded = population()
    q, gaps = offers(), indexed('Unpriced', 'mpn')
    quantities, lines, priced, basket = pricing(sites, q, gaps)
    labels, model, extra, completion = allowances(sites, indexed('Rates', 'rate'), gaps,
                                                  indexed('Fabrication', 'board'))
    estimates, ledger, groups = coverage(sites, lines, labels, priced, model)
    supp, board, handling = support(sites)
    scope_checks(sites, quantities, board)
    table = price_summary(lines, quantities)
    summary = scenarios(estimates, extra, supp, table)
    volume = tiers_by_quantity(quantities, q)
    assert volume[0][5:7] == table[-1][-2:]
    assert len(sites) == len(priced) + len(model)
    assert sum(row[2] for row in table[:-1]) == sum(quantities.values())
    assert total(*[p[5:8] for p in completion], estimates['Catalog']) == summary[6][-3:]
    assert total(*[p[8:11] for p in completion], vector(table[-1][-1])) == summary[8][-3:]
    for rec in indexed('Benchmarks', 'id').values():
        assert rec['url'].startswith('https://') and re.fullmatch('[0-9a-f]{64}', rec['sha256'])
    files = {
        'Ledger': ('key group units description mpn availability rate scope catalog_fitted_USD'
                   ' open_low open_plan open_high', ledger),
        'Exclusions': ('source ref treatment', sorted(excluded)),
        'Basket': ('mpn qty availability vendor stock moq step min_buy min_rate min_fit_USD min_cash_USD'
                   ' best_buy surplus tier best_rate fit_USD cash_USD cumulative_catalog_pct groups caveat', basket),
        'Catalog': ('availability codes qty min_buy min_fit_USD min_cash_USD best_buy fit_USD cash_USD', table),
        'Volume': ('kits codes counted flag short fitted_USD cash_USD fit_per_kit cash_per_kit', volume),
        'Allowances': ('rate units scaled_qty paid unit fit_low fit_plan fit_high cash_low cash_plan cash_high',
                       completion),
        'Groups': ('group catalog part_gaps functions installation mechanics PCBs model_low model_plan model_high',
                   groups),
        'Summary': ('step item treatment low_USD plan_USD high_USD', summary),
        'Inputs': ('path sha256', [(p.relative_to(ROOT), hashlib.sha256(p.read_bytes()).hexdigest())
                                   for p in sorted(INPUTS)]),
    }
    stale = []
    for name, (fields, rows) in files.items():
        path = HERE / (name + '.csv')
        target = io.StringIO(newline='')
        output = csv.writer(target, lineterminator='\n')
        names = fields.split()
        output.writerow(names)
        for r in rows:
            assert len(names) == len(r), (name, r)
            output.writerow(r)
        expected = target.getvalue().encode()
        if write:
            path.write_bytes(expected)
        elif not path.exists() or expected != path.read_bytes():
            stale.append(name)
    if stale:
        raise SystemExit('Stale exhibits, review inputs before --write: ' + ', '.join(stale))
    print(f'{len(sites)} cost lines, {len(quantities)} pooled names, '
          f'{handling["SMT"]} SMT and {handling["HAND"]} hand on ten PCB assemblies')
    print(f'Catalog incl shortages USD {table[-1][-2]} fitted, {table[-1][-1]} pack cash')
    print('Open-scope planning, one-kit material cash USD', *summary[8][-3:])
    print(f'{len(files)} exhibits {"rebuilt" if write else "match"}. HOLD, zero release quantities.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required. Do not run optimized Python.')
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--write', action='store_true', help='rebuild derived exhibits')
    options.add_argument('--check', action='store_true', help='compare with saved exhibits (default)')
    run(parser.parse_args().write)
