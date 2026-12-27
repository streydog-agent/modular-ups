"""Reprice a fixed assembly after each #86 step. No network or checkout dependency."""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING
import io
import re

import architecture as design
from architecture import HERE, OFFERS, original, table

BANDS = ('low', 'plan', 'high')
TERMS = {r['rate']: r for r in table('Terms') + table('Options')}
LENGTHS = dict(WIRE10='650', WIRE24='650', WIRE16='141.852414', SIGNAL24='400', FUSE16='223.852414')
POOL = {'SIGNAL24': 'WIRE24', 'FUSE16': 'WIRE16'}
TARGET = D('2000')
MONEY = D('.01')
ZERO = (D(0),) * 3
STEPS = [
    ('Base', '84', None, 'Original 141fadb ledger at one kit'),
    ('Shop', '13 71', None, 'Same inverter manufacturer code at TRC'),
    ('S3', '5 78', design.starter, 'Full new three-station starter instead of earlier tap allowance'),
    ('Stock', '20 71', None, 'Same FPGA orderable at Newark in counted inventory'),
    ('Slide', '5 55 64 78 79', design.slide, 'Single sprung head pair and local positive mechanical followers'),
    ('Primary', '49 55 59 79', design.murata, '18–75 V isolated brick with H-key cold eligibility'),
    ('Bucks', '20 59', design.bucks, 'Replace both integrated-inductor modules'),
    ('Window', '14 20 59', design.window, 'Monitor both gate-bias endpoints and revise 10 V rail setpoint'),
    ('Ceiling', '14 20 59', design.supervisor, 'Private 3 V reference and bus-voltage ladder'),
    ('Stores', '9 14 59 60', design.stores, 'Brake, transfer, precharge and switched discharge'),
    ('Drivers', '5 14 20', design.drivers, 'Floating switches, health contacts and actual 100 V devices'),
    ('Loom', '5 11 13 55 64', design.assembly, 'Keyed shrouded contacts, signal looms and guarded branch'),
    ('Mechanical', '20 54 55 70 71', design.simplify, 'Through vias, folded blank and integral fin trial'),
    ('Can', '9 54', design.upright, 'C502 upright lug hardware and switched proof leads'),
    ('Residual', '14 20 60', design.residual, 'Quad residual comparators per independent lane'),
    ('Candidate', '7 14 19 71', design.suffixes, 'Resolve ordering suffixes, including true RMS. Keep two 2P cuts'),
    ('Lap', '55 64 71', design.laps, 'Separate cold joint trial. Formed copper and insulated clamp'),
    ('Crest', '7 9 14 20', design.crest, 'Rejected trial. Filter and peak/mean pair in place of RMS'),
    ('Hybrid', '5 14 20 78', design.hybrid, 'Separate rejected sensitivity on battery switching'),
    ('Lean', '5 7 14 20 55 64 71', design.lean, 'Cost stress only. Combine the three forks with single-lane scan folding'),
]
NOTIONAL = {step[0] for step in STEPS[3:]}


def cents(x):
    return D(x).quantize(MONEY, rounding=ROUND_HALF_UP)


def plus(*seq):
    return tuple(map(sum, zip(*seq))) if seq else ZERO


def sub(a, b):
    return tuple(u - v for u, v in zip(a, b))


def rates(name):
    rec = TERMS[name]
    vals = tuple(D(rec[m]) for m in BANDS)
    assert list(vals) == sorted(vals) and min(vals) > 0, name
    return vals


def price(mp, demand, tag):
    r = OFFERS[tag, mp]
    stock = int(r['stock']) if r['stock'].isdecimal() else 0
    step, moq = int(r['increment']), int(r['moq'])
    tiers = {int(a): D(b) for a, b in (v.split('@') for v in r['USD_each'].split())}
    assert min(tiers.values()) > 0 and max(demand, moq) >= min(tiers) and min(step, moq) > 0

    def quote(n):
        pay = (max(n, moq) + step - 1) // step * step
        level = max(i for i in tiers if i <= pay)
        each = tiers[level]
        return cents(each * pay), pay, level, each

    first = quote(demand)
    options = [quote(q) for q in tiers if q >= first[1]]
    cash, buy, tier, usd = min([first] + [v for v in options if first[1] > stock or v[1] <= stock])
    state = 'Counted' if stock >= buy else ('Unconfirmed' if r['stock'] in ('InStock', 'Not shown') else 'Short')
    return r, state, buy, tier, usd, cents(demand * usd), cash


def offer_tag(mp, step):
    if step != 'Base' and mp == 'NTS-450-148US':
        return 'New'
    if step in NOTIONAL and mp == 'LCMXO2-1200HC-6SG32I':
        return 'New'
    if ('Base', mp) in OFFERS:
        return 'Base'
    return 'New'


def evaluate(kit, stage, kits=1):
    piles = defaultdict(list)
    cash = defaultdict(lambda: ZERO)
    fitted, allocation, catalog, open_rows = ZERO, {}, [], []
    for k, site in kit.items():
        assert (site.scope == design.CAT) == bool(site.mpn and not site.rate), k
        if site.scope == design.CAT:
            piles[('part', site.mpn)].append((k, D(site.n * kits)))
        else:
            switch = POOL.get(site.rate, site.rate)
            if site.rate in LENGTHS:
                qty = D(LENGTHS[site.rate]) * site.n * kits / D('304.8')
                assert rates(switch) == rates(site.rate)
            else:
                qty = D(site.n * kits)
            piles[('rate', switch)].append((k, qty))
    for (kind, code), positions in sorted(piles.items()):
        exact = sum(q for _, q in positions)
        if kind == 'part':
            tag = offer_tag(code, stage)
            assert exact == int(exact)
            q, state, buy, tier, unit, fit, paid = price(code, int(exact), tag)
            catalog.append([code, int(exact), tag, q['vendor'], q['sku'], q['stock'], state,
                            buy, tier, unit, fit, paid, ' | '.join(k for k, _ in sorted(positions))])
            fit_all, cost = (fit,) * 3, (paid,) * 3
        else:
            term = TERMS[code]
            if code in LENGTHS:
                paid = (D('1.1') * exact).to_integral_value(rounding=ROUND_CEILING)
            else:
                moq, step = (int(term[v] or 1) for v in ('moq', 'multiple'))
                paid = (max(int(exact), moq) + step - 1) // step * step
            state = 'Allowance'
            fit_all = tuple(cents(unit * exact) for unit in rates(code))
            cost = tuple(cents(unit * paid) for unit in rates(code))
            open_rows.append([code, 'ft' if code in LENGTHS else 'ea', f'{exact:.5f}', paid,
                              *fit_all, *cost, ' | '.join(sorted(k for k, _ in positions))])
        fitted = plus(fitted, fit_all)
        cash[state] = plus(cash[state], cost)
        # Allocate the entire paid pack to owners, including overbuy. Deterministic cent balance.
        prev = ZERO
        qty = D(0)
        for key, n in sorted(positions):
            qty += n
            due = tuple(cents(amt * qty / exact) for amt in cost)
            allocation[key] = (state, sub(due, prev))
            prev = due
        assert prev == cost
    total = plus(*cash.values())
    assert kit.keys() == allocation.keys() and total == plus(*(v for _, v in allocation.values()))
    return dict(fitted=fitted, cash=cash, total=total, allocation=allocation, catalog=catalog, gaps=open_rows)


def field(x):
    if x is None:
        return [0, '', '', '']
    return [x.n, x.mpn, x.rate, x.description]


def rebuild():
    kit, prev, changes, stack, group_rows, qty, volume = original(), None, [], [], [], [], []
    result = {}
    for stage, owner, amend, desc in STEPS:
        if stage in ('Lap', 'Crest', 'Hybrid', 'Lean'):
            kit, prev = result['Candidate']
            kit = dict(kit)
        before = dict(kit)
        if amend:
            amend(kit)
        trial = evaluate(kit, stage)
        result[stage] = (dict(kit), trial)
        paid, fit = trial['total'], trial['fitted']
        if stage == 'Base':
            assert paid == tuple(map(D, ['4968.07', '14000.85', '43826.41'])), paid
            assert fit == tuple(map(D, ['4937.73', '13916.94', '43612.48'])), fit
            assert len(trial['catalog']) == 113
        if prev:
            delta = sub(paid, prev['total'])
            old, new = prev['allocation'], trial['allocation']
            diffs = []
            for name in sorted(set(before) | set(kit)):
                a, b = before.get(name), kit.get(name)
                ca, cb = old.get(name, ('', ZERO)), new.get(name, ('', ZERO))
                if a == b and ca == cb:
                    continue
                why = ('add' if not a else 'retire' if not b else
                       'reprice' if a == b else 'replace')
                amt = sub(cb[1], ca[1])
                changes.append([stage, owner, name, why, *field(a), *field(b), ca[0], cb[0],
                                ca[1][1], cb[1][1], *amt])
                diffs.append(amt)
            assert plus(*diffs) == delta, stage
            if stage == 'Shop':
                assert delta == (D('-16.72'),) * 3
        else:
            delta = ZERO
        money = trial['cash']
        stack.append([stage, owner, desc, money['Counted'][0], money['Unconfirmed'][0],
                      money['Short'][0], *money['Allowance'], *paid, *delta,
                      *(v - TARGET for v in paid)])
        if stage in ('Base', 'S3', 'Candidate', 'Hybrid'):
            for group in sorted({s.group for s in kit.values()}):
                vals = [trial['allocation'][k] for k, v in kit.items() if v.group == group]
                lines = [plus(*(v for w, v in vals if w == z)) for z in
                         ['Counted', 'Unconfirmed', 'Short', 'Allowance']]
                group_rows.append([stage, group, *(t[0] for t in lines[:3]), *lines[3], *plus(*lines)])
        if stage == 'Candidate':
            for k, s in sorted(kit.items()):
                state, costs = trial['allocation'][k]
                qty.append([k, s.group, s.n, s.description, s.mpn, s.rate, state, *costs])
            for n in (1, 3, 10, 25):
                r = evaluate(kit, stage, n)
                detail = r['cash']
                # The planning model does not obtain lower fabrication or labor pricing at scale.
                volume.append([n, *(cents(detail[s][0] / n) for s in ['Counted', 'Unconfirmed', 'Short']),
                               *(cents(v / n) for v in detail['Allowance']),
                               *(cents(v / n) for v in r['total'])])
        prev = trial
    assert (result['Candidate'][0]['Front.K8101'].n == result['Candidate'][0]['Front.K90008'].n == 3)
    print('Material cash before labor, delivery or tax (USD)')
    for name, (_, record) in result.items():
        print(f"{name:12s}", *(str(x) for x in record['total']))
    reports = {
        'Fitted': ('step fitted_low fitted_plan fitted_high excess_low excess_plan excess_high',
                   [[key, *rec['fitted'], *sub(rec['total'], rec['fitted'])]
                    for key, (_, rec) in result.items()]),
        'Steps': ('step issues scope counted unconfirmed short open_low open_plan open_high low plan high '
                  'delta_low delta_plan delta_high gap_low gap_plan gap_high', stack),
        'Delta': ('step issues site action was_n was_mpn was_rate was_function n mpn rate function '
                  'was_basis basis was_plan plan delta_low delta_plan delta_high', changes),
        'Kit': ('site group units function mpn rate basis cash_low cash_plan cash_high', qty),
        'Orders': ('mpn fitted tag vendor sku stock basis paid tier USD fitted_USD cash_USD sites',
                   result['Candidate'][1]['catalog']),
        'Open': ('rate unit installed buy fitted_low fitted_plan fitted_high cash_low cash_plan cash_high sites',
                 result['Candidate'][1]['gaps']),
        'Groups': ('step group counted unconfirmed short open_low open_plan open_high low plan high', group_rows),
        'Lots': ('kits counted_each unconfirmed_each short_each open_low_each open_plan_each open_high_each '
                 'low_each plan_each high_each', volume),
    }

    from screen import screens
    reports.update(screens())
    reports.update(economics(result))
    return reports


def economics(result):
    """Independent stress tests, never a release price."""
    kit, trial = result['Candidate']
    groups = []
    for stage, omit, why in [
        ('Candidate', (), 'Trial with every kit position'),
        ('Lean', (), 'Unqualified combined changes'),
        ('Candidate', (design.HD, design.STN), 'Assume both entire guard groups free'),
        ('Candidate', (design.HD, design.STN, design.BAT, design.S3),
         'Assume both guard groups plus battery switching and every start tap free'),
        ('Candidate', (design.HD, design.STN, design.BAT, design.S3, design.DOCK, design.COST),
         'Also assume all docks and PCBs free'),
    ]:
        partial = {k: v for k, v in result[stage][0].items() if v.group not in omit}
        residual = evaluate(partial, stage)
        cash = residual['cash']
        groups.append([stage, why, ' | '.join(omit), len(partial),
                       *plus(cash['Counted'], cash['Unconfirmed'], cash['Short'])[:1],
                       *cash['Allowance'], *residual['total'], *(v - TARGET for v in residual['total'])])

    # #84 support baseline carried as a sensitivity only. Additional trial SMT is
    # shown separately. Station labor in #84 already includes starter integration.
    setup = defaultdict(lambda: ZERO)
    for line in table('Support'):
        q = {'SMT': '1258', 'HAND': '16'}.get(line['qty'], line['qty'])
        def cost(m):
            return cents(D(line[m]) * D(q))
        code = line['section']
        setup[code] = plus(setup[code], tuple(map(cost, BANDS)))
    assert setup['Conversion'] == tuple(map(D, ('2194.80', '10892.30', '37580.50')))
    material = trial['total']
    bench = plus(material, setup['Consumables'])
    shop = plus(bench, setup['Setup'], setup['Conversion'])
    scenarios = []
    for name, guide, amount in [
        ('Material', 'Kit cash including allowances and shortages', material),
        ('Consumables', 'Scenario using #84 support', setup['Consumables']),
        ('Self', 'Material plus consumables. Personal time and equipment excluded', bench),
        ('Setup', 'Carry original CAM plus stencil sensitivity', setup['Setup']),
        ('Conversion', 'Original labor and placement sensitivity. New work unquoted', setup['Conversion']),
        ('Shop', 'Self plus setup and conversion once', shop),
        ('Freight', 'One kit. No destination or tax assumption', setup['Delivery']),
        ('Shop shipped', 'Contract trial plus freight once. Excludes tax', plus(shop, setup['Delivery'])),
        ('Extra SMT', 'Isolated sensitivity per additional 100 placements outside above lines',
         (D(10), D(35), D(125))),
        ('Tools', 'Outside. Reusable', setup['Tools']),
        ('Fixture', 'Outside. Reusable', setup['Fixture']),
        ('Lab', 'Outside. Qualification', setup['Lab']),
    ]:
        scenarios.append([name, guide, *amount])
    return {
        'Stress': ('step trial assume_free retained_sites catalog open_low open_plan open_high low plan high '
                   'gap_low gap_plan gap_high', groups),
        'Build': ('scope boundary low plan high', scenarios),
    }


def validate():
    for key, r in OFFERS.items():
        assert all(r[c] for c in r if c != 'note') and re.fullmatch('[a-f0-9]{64}', r['sha256']), key
        assert r['page'].startswith('https://') and r['url'].startswith('https://')
    assert len(TERMS) == len(table('Terms')) + len(table('Options'))
    for ref in TERMS:
        rates(ref)


def render(name, fields, rows, write):
    output = io.StringIO()
    w = csv.writer(output, lineterminator='\n')
    names = fields.split()
    w.writerow(names)
    for row in rows:
        assert len(row) == len(names), (name, row)
        w.writerow(row)
    target = HERE / (name + '.csv')
    if write:
        target.write_text(output.getvalue(), encoding='utf8')
    if output.getvalue() != target.read_text(encoding='utf8'):
        raise SystemExit('Stale #86 report ' + name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--write', action='store_true')
    group.add_argument('--check', action='store_true')
    args = p.parse_args()
    validate()
    for name, (fields, rows) in rebuild().items():
        render(name, fields, rows, args.write)
    print('Checked. All scenarios on engineering hold.')


if __name__ == '__main__':
    main()
