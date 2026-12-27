"""One-off kit. Frozen decimal prices only. No network, schematics or equipment."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D, ROUND_HALF_UP
import io
from pathlib import Path
from math import ceil

HERE = Path(__file__).resolve().parent
CENTS = D('.01')
TIERS = ('low', 'plan', 'stress')
GATE = 'TPSI3050QDWZRQ1'
HOST = dict(J='Jaw harness', P='Power', C='Control', S='Station hardware',
            H='Controller', B='Bank', D='AC dock', T='Tail',
            R='Common interfaces', K='Case and stock')
WIRE = {'1881': 2000, 'Wire-RB-10-25': 7620, '3365/26': 304}
DIRECT = ('Socket', 'Budget', 'Large', 'Guarded')
OPTIONS = ('Socket', 'Budget', 'Guarded', 'Twin', 'Air', 'Cold', 'Reduced', 'Large')


def money(x):
    return D(x).quantize(CENTS, rounding=ROUND_HALF_UP)


def rows(name):
    with (HERE / (name + '.csv')).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def keylist(seq, key):
    table = {r[key]: r for r in seq}
    if len(table) != len(seq) or '' in table:
        raise ValueError('empty or duplicate ' + key)
    return table


def write_text(records):
    stream = io.StringIO()
    out = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
    out.writeheader()
    out.writerows(records)
    return stream.getvalue()


def screen(quote, required):
    """Compare each reachable tier including cheaper overbuys. Prefer actual cover."""
    if required < 1:
        raise ValueError('non-positive demand')
    tiers = [p.split('@') for p in quote['breaks'].split()]
    breaks = {int(n): D(v) for n, v in tiers}
    step, minimum, stock = int(quote['step']), int(quote['moq']), quote['stock']
    if (len(tiers) != len(breaks) or not breaks or
            min(min(breaks), min(breaks.values()), minimum, step) <= 0):
        raise ValueError('bad break or pack')
    available = int(stock) if stock.isdigit() else {
        'outofstock': 0, 'in stock': None, 'instock': None, 'unknown': None,
        'not shown': None, 'out of stock': 0}.get(stock.lower(), -1)
    if available == -1:
        raise ValueError('unrecognised stock ' + stock)
    considered = []
    for tier in sorted(breaks):
        n = ceil(max(tier, required, minimum) / step) * step
        price = breaks[max(t for t in breaks if t <= n)]
        grade = 'Unknown' if available is None else 'Counted' if n <= available else 'Short'
        considered.append((grade, money(price * n), n, price))
    # Counted < Short. All choices on a flag-only quote have grade Unknown.
    grade, cash, buy, unit = min(considered)
    first = min(considered, key=lambda v: v[2])
    return dict(grade=grade, minimum=first[2], buy=buy, unit=unit,
                extra=buy-required, cash=cash, saved=first[1]-cash)


def mult(zone, stations):
    if zone not in HOST:
        raise ValueError('unrecognised host ' + zone)
    return stations if zone in 'JPCS' else 1


def wirecuts(stations, wiring=None):
    """Cut complete runs. No conductor splices to use up offcuts."""
    bundles = defaultdict(list)
    for r in rows('Wiring') if wiring is None else wiring:
        for ordinal in range(1, mult(r['host'], stations) + 1):
            key = r['host'] + str(ordinal) + '.' + r['site']
            bundles[r['mpn']].extend([(int(r['mm']), key)] * int(r['per']))
    stock = []
    sites = []
    for item, parts in sorted(bundles.items()):
        boxes = []
        used = []
        for mm, code in sorted(parts, reverse=True):
            if not 0 < mm <= WIRE[item]:
                raise ValueError('unavailable cut')
            i = next((j for j, length in enumerate(used) if length + mm <= WIRE[item]), len(used))
            if i == len(used):
                boxes.append([])
                used.append(0)
            boxes[i].append(code + '=' + str(mm))
            used[i] += mm
        for i, (t, cuts) in enumerate(zip(used, boxes), 1):
            stock.append(dict(item=item, purchase=i, stock_mm=WIRE[item],
                              used_mm=t, waste_mm=WIRE[item]-t, runs=len(cuts),
                              schedule=' '.join(cuts)))
        sites.append(dict(zone='K', site='CUT.'+item, per=len(used), item=item,
                          process='length', function='Complete pieces per Wiring and Cuts'))
    return stock, sites


def expand(option, stations, design=None):
    if option not in OPTIONS or stations not in (3, 4):
        raise ValueError('outside study')
    raw = rows('Sites')
    locations = {(r['zone'], r['site']): r for r in raw}
    if len(raw) != len(locations):
        raise ValueError('duplicate site')
    for patch in rows('Changes'):
        if patch['option'] != {'Budget':'Cold', 'Large':'Cold', 'Guarded':'Cold'}.get(option, option):
            continue
        if option=='Guarded' and patch['site'] in ('U402..04','Q403..08'):
            continue
        site = locations[patch['zone'], patch['site']]
        site.update(item=patch['replacement'], per=int(patch['per']))
    if option in DIRECT:
        # No mains PCB or external AC harness. Keep all dock pilots, ID and retention.
        raw = [r for r in raw if r['zone'] != 'D' or r['site'] in ('A100','REMOTE','REMOTEP')]
        locations['D','A100'].update(item='NTS-750-148GFCI' if option=='Large' else 'NTS-450-148GFCI',
                                      function='Unmodified factory GFCI receptacle')
        locations['R','ACG'].update(function='DC dock covers shutter plug lock and variant readback')
    if stations==4:
        # Extra interfaces and rack fitments. Capacity of bulk sheets not credited.
        for zone,name,extra in [('R','PKEYD',1),('R','TAP',2),('R','CFAST',8),
                                ('K','SP10',6),('K','SP15',4),('K','WM3',12),
                                ('K','RES',1),('K','BOOTS',1),('K','COPPER',1),
                                ('K','GPO3',1),('K','GAP',1),('K','STOCK',1)]:
            site=locations[zone,name]
            site['per']=int(site['per'])+extra
    wiring = None
    if design:
        raw, wiring = design.population(raw, rows('Wiring'))
    gates = rows('Gates')
    for r in raw[:]:
        if r['item'] == GATE or (design and r['item'] == design.GATE):
            for g in gates:
                raw.append(dict(zone=r['zone'], site=r['site']+'.'+g['site'],
                                item=g['item'], per=int(g['per_gate']) * int(r['per']),
                                process='smt', function=g['function']))
    if design:
        raw = design.components(raw)
    cuts, wire = wirecuts(stations, wiring)
    combined = []
    for r in raw + wire:
        if int(r['per']) == 0 and not r['item']:
            continue
        if not r['item'] or int(r['per']) <= 0:
            raise ValueError('empty site')
        copies = mult(r['zone'], stations)
        combined.append(dict(**r, copies=copies, quantity=copies * int(r['per'])))
    return combined, cuts


def total(option='Socket', stations=3, design=None):
    demands, cuts = expand(option, stations, design)
    quotes = keylist(rows('Offers'), 'mpn')
    gaps = keylist(rows('Gaps'), 'id')
    if design:
        quotes.update(keylist(rows('AlternateOffers'), 'mpn'))
        gaps.update(keylist(rows('AlternateGaps'), 'id'))
    needs = Counter()
    for r in demands:
        needs[r['item']] += r['quantity']
    paid = []
    open_rows = []
    for m, q in sorted(needs.items()):
        if m in gaps:
            if m in quotes or not m.startswith('?'):
                raise ValueError('double count')
            a = gaps[m]
            open_rows.append(dict(id=m, need=q, **{k: money(D(a[k])*q) for k in TIERS},
                                  basis=a['pricing_basis'], close=a['close']))
            continue
        o = quotes[m]
        s = screen(o, q)
        paid.append(dict(mpn=m, vendor=o['dist'], sku=o['sku'], need=q, **s,
                         fitted=s['unit']*q, surplus=s['buy']-q,
                         status='HOLD'))
    pairs = [(p['vendor'], p['sku']) for p in paid]
    if len(pairs) != len(set(pairs)):
        raise ValueError('duplicate order code')
    sums = defaultdict(Counter)
    order = keylist(paid, 'mpn')
    for r in demands:
        m = r['item']
        bucket = sums[r['zone']]
        n = r['quantity']
        bucket[r['process']] += n
        if m in gaps:
            for k in TIERS:
                bucket[k] += D(gaps[m][k])*n
        else:
            o = order[m]
            bucket['fitted'] += n * o['unit']
            # Pool first. Group cash is descriptive, never used to calculate the bill.
            bucket['cash'] += n * o['cash'] / needs[m]
    groups = []
    for zone, name in HOST.items():
        c = sums[zone]
        groups.append(dict(zone=zone, name=name, copies=mult(zone, stations),
                           smt=c['smt'], holes=c['hole'], crimps=c['crimp']+2*c['crimp2'],
                           fitted=money(c['fitted']), paid_share=money(c['cash']),
                           **{k: money(c[k]) for k in TIERS}))
    if abs(sum(g['paid_share'] for g in groups) - sum(o['cash'] for o in paid)) > D('.05'):
        raise ValueError('allocation mismatch')
    return dict(Orders=paid, Missing=open_rows, Groups=groups,
                Cuts=cuts, Placement=demands)


def suppliers(order):
    result = []
    for vendor in sorted({o['vendor'] for o in order}):
        lines = [o for o in order if o['vendor']==vendor]
        result.append(dict(vendor=vendor, rows=len(lines),
                           **{k: money(sum(o['cash'] for o in lines if o['grade']==k))
                              for k in ('Counted', 'Unknown', 'Short')},
                           total=money(sum(o['cash'] for o in lines))))
    return result


def summary(result, fab, option, stations):
    paid = result['Orders']
    held = result['Missing']
    stock = {k: money(sum(o['cash'] for o in paid if o['grade']==k))
             for k in ('Counted', 'Unknown', 'Short')}
    raw = sum(stock.values())
    blanks = sum(p['pool'] for p in fab)
    return dict(variant=option, n=stations, offers=len(paid), **stock,
                listed=raw, fitted=money(sum(o['fitted'] for o in paid)),
                fab=blanks, unknown=len(held),
                **{k: raw+blanks+sum(g[k] for g in held) for k in TIERS},
                above_goal_list_only=raw-2000,
                above_goal_with_boards=raw+blanks-2000,
                authorized_units=0, authorized_J=0)


def build(result, fab, base):
    org = rows('Assembly')
    fees = keylist(org, 'id')
    placements = Counter()
    for r in result['Placement']:
        placements[r['process']] += r['quantity']
    inputs = dict(SMT=placements['smt'], Hand=placements['hole'], CAM=len(fab),
                  Stencil=len(fab), Station=3, Head=1, Wire=1, Join=1, Inspect=1)
    records = []
    for i, tier in enumerate(TIERS):
        def fee(k):
            return money(D(fees[k][tier]))
        def costs(items):
            return sum(fee(k) * items[k] for k in items)
        lines = tuple(x for x in ('Stencil','CAM') if x in inputs)
        setup = costs({k:inputs[k] for k in lines})
        labour = costs({k:v for k,v in inputs.items() if k not in lines})
        # Same physical part gaps under each route. Stress substitutes five special lots.
        parts = base[tier]
        fab_alt = [base['fab'], base['fab'], sum(p['six_layer_lot'] for p in fab)][i]
        materials = parts - base['fab'] + fab_alt
        vendors = len(suppliers(result['Orders']))
        shipping = vendors*fee('Parcel') + len(fab)*fee('BoardParcel') + fee('SheetFreight')
        for method, extra, assembly in [('self', fee('Paste') + fee('Dress'), D(0)),
                                        ('contract', setup + fee('Dress'), labour)]:
            total = materials + shipping + extra + assembly
            tax = money(total * D(fees['tax'][tier]))
            records.append(dict(tier=tier, route=method, parts=materials, fabrication_included=fab_alt,
                                SMT=inputs['SMT'], hand=inputs['Hand'], parcels=vendors,
                                shipping=shipping, supplies_setup=extra, conversion=assembly,
                                before_tax=total, tax=tax, gross=total+tax,
                                target_gap=total+tax-2000))
    return records


def board_schedule(option, n):
    from fit import boards
    return boards([r for r in rows('Boards') if r['host']!='D' or option not in DIRECT], n)


def staged(variant, fab):
    # One final order or a split by build phase. Never buy surplus for a later
    # uncommitted build. Carry forward quantities left after each order.
    result = total(variant)
    quotes = keylist(rows('Offers'),'mpn')
    costs = keylist(rows('Gaps'),'id')
    spare=Counter()
    committed=D('0')
    rows_due = []
    for batch, zones in [('Station sets', 'JPCS'),('Control and protection', 'HBTR'),
                         ('Case and complete wiring', 'K'),('Inverter', 'D')]:
        req=Counter()
        for site in result['Placement']:
            if site['zone'] in zones:
                req[site['item']]+=site['quantity']
        subtotal=Counter()
        pooled=unknown=D(0)
        for key, qty in req.items():
            if key in costs:
                unknown+=qty*D(costs[key]['low'])
                continue
            order=next(o for o in result['Orders'] if o['mpn']==key)
            pooled+=order['cash']*qty/order['need']
            remaining=qty-spare[key]
            if remaining<=0:
                spare[key]=-remaining
            else:
                order=screen(quotes[key],remaining)
                spare[key]=order['buy']-remaining
                subtotal[order['grade']]+=order['cash']
        bare=sum((f['pool'] for f in fab if f['host'] in zones),D(0))
        delta=sum(subtotal.values())+bare+unknown
        committed+=delta
        rows_due.append(dict(variant=variant,stage=batch,one_order_allocation=money(pooled),
                             separate_listed=sum(subtotal.values()),bare=bare,low_unknown=unknown,
                             phase=delta,cumulative=committed,remaining_to_goal=2000-committed,
                             use='Inventory only. No operation.'))
    return rows_due


def levers(variant, base):
    listed=base['listed']
    unlisted=base['low']-listed-base['fab']
    # Fractions on the whole same kit. A target for future supplier quotes only.
    for component_factor in ('1.00','.90','.80','.75','.70','.65'):
        for other in ('1.0','.5'):
            paid=money(listed*D(component_factor))
            fixed=money(unlisted*D(other))+base['fab']
            yield dict(variant=variant,listed_factor=component_factor,
                       gap_allowance_factor=other,scheduled_fab=base['fab'],
                       material=paid+fixed,target_gap=paid+fixed-2000,
                       required_listed_reduction_pct=money(100*(listed+fixed-2000)/listed),
                       fits_goal=(paid+fixed)<=2000)


def supply_audit():
    # Cheapest listed price is not necessarily a saving after freight, breaks or quantity.
    original=keylist(total('Socket')['Orders'],'mpn')
    smaller=keylist(total('Budget')['Orders'],'mpn')
    for item in sorted(original.keys() | smaller.keys()):
        before=original.get(item,dict(buy=0,cash=D(0),need=0))
        after=smaller.get(item,dict(buy=0,cash=D(0),need=0))
        if before!=after:
            yield dict(mpn=item,base_need=before['need'],budget_need=after['need'],
                       base_buy=before['buy'],budget_buy=after['buy'],
                       base=before['cash'],budget=after['cash'],saving=before['cash']-after['cash'])


def selection():
    """No yield estimate. Reprice spare material for a new six-can acceptance gate."""
    q=keylist(rows('Offers'),'mpn')['LLS1K682MELB']
    baseline=screen(q,6)['cash']
    for lots in (6,7,9,12,18,30):
        b=screen(q,lots)
        yield dict(request=lots,bought=b['buy'],unit=b['unit'],grade=b['grade'],
                   cash=b['cash'],additional=b['cash']-baseline,accepted_required=6,
                   other='Excludes selection labor, lifetime and measurement')


def reports():
    from fit import geometry, occupation, major
    from sizing import simulation
    result = total('Socket')
    orders = result['Orders']
    for q in rows('Offers'):
        if len(q['digest']) != 64 or not q['listing'].startswith('https://'):
            raise ValueError('incomplete price provenance ' + q['mpn'])
    paid = {p['mpn'] for v in OPTIONS for p in total(v)['Orders']}
    if paid != {q['mpn'] for q in rows('Offers')}:
        raise ValueError('unused or missing offer')
    if {g['id'] for g in rows('Gaps')} != {d['id'] for d in result['Missing']}:
        raise ValueError('unused or missing gap')
    fab = board_schedule('Socket', 3)
    comparisons = [summary(total(o, n), board_schedule(o, n), o, n)
                   for n in (3, 4) for o in OPTIONS]
    result.update(Vendors=suppliers(orders), Fabrication=fab, Cases=comparisons,
                  Build=build(result, fab, comparisons[0]))
    result['BudgetOrders'] = total('Budget')['Orders']
    result['BudgetBuild'] = build(total('Budget'), fab, comparisons[1])
    result['BudgetGroups'] = total('Budget')['Groups']
    result['AllBoards'] = board_schedule('Twin',3)
    result['BudgetPlacement'] = total('Budget')['Placement']
    guarded = total('Guarded')
    for key in ('Orders','Groups','Placement'):
        result['Guarded'+key] = guarded[key]
    result['GuardedBuild'] = build(guarded,fab,comparisons[2])
    result['BudgetDelta'] = list(supply_audit())
    result['SpareCans'] = list(selection())
    result['Phases'] = [r for o in OPTIONS[:3] for r in staged(o, fab)]
    result['Pressure'] = [r for c in comparisons[:3] for r in levers(c['variant'], c)]
    result['Density'] = [d for o in ('Socket','Budget','Guarded','Twin') for d in
                         occupation(o,total(o)['Placement'],board_schedule(o,3))]
    result['Major'] = major(fab)
    result.update(geometry())
    result.update(simulation())
    import bench
    result.update(bench.reports())
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--write', action='store_true')
    modes.add_argument('--check', action='store_true')
    args = parser.parse_args()
    tables = reports()
    for name, records in tables.items():
        path = HERE / (name+'.csv')
        text = write_text(records)
        if args.write:
            path.write_text(text, encoding='utf-8')
        elif not path.exists() or path.read_text(encoding='utf-8') != text:
            raise SystemExit('Mismatch in ' + path.name)
    print(len(tables), 'tables OK. HOLD. Units 0, J 0.')
