"""Reconcile the report to the USD ledgers, render the single offline HTML file."""
from collections import Counter
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from html import escape
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
P01 = STUDY.parents[1] / 'manufacturing/purchasing'
INDEX = STUDY / 'index.html'


def read(name):
    with (STUDY / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def money(value):
    return D(value).quantize(D('.01'), rounding=ROUND_HALF_UP)


def usd(value):
    return f'${money(value):,.2f}'


def total(rows, key='total_usd'):
    return sum((D(row[key]) for row in rows), D(0))


def check(prices, master, core):
    """Independent checks on claims quoted in the template."""
    base = [p for p in prices if p['base'] == '1']
    trial = [p for p in prices if p['trial'] == '1']
    product = [m for m in master if m['ledger'] == 'Product']
    by_id = {p['id']: p for p in prices}
    require(len(by_id) == len(prices) == 444, 'prices')
    for p in prices + core:
        require(p['release_qty'] == '0', 'authority')
        if p['total_usd']:
            require(p['url'].startswith('https://') and p['observed'] == '2026-12-26', p['url'])
            require(money(D(p['buy'])*D(p['unit_usd'])) == D(p['total_usd']), p['mpn'])
    require(Counter(p['coverage'] for p in product) == dict(FULL=111, PARTIAL=5, NONE=692), 'keys')
    require(total(product,'p01_usd') == D('32365.03') and total(product,'base_qty') == 1227, 'product')
    require(len(base) == 128 and total(base) == D('1846.06') and total(base,'base_p01_usd') == D('2819.13'), 'base')
    require(total(base,'base_p01_usd')-total(base) == D('973.07'), 'reconciliation')
    require(total(product,'p01_usd') - total(base,'base_p01_usd') == D('29545.90'), 'unmatched')
    for k, n, cost in [('LIST', 60, '910.42'), ('LIMITED', 68, '935.64')]:
        group = [p for p in base if p['status'] == k]
        require(len(group) == n and total(group) == D(cost), k)
    require(len(core) == 66 and total(core) == D('993.81') and total(core,'p01_usd') == D('1933.67'), 'core')
    require(total(core,'qty') == 915 and total(core,'buy') == 925 and all(int(r['stock']) >= int(r['buy']) for r in core), 'counts')
    require(len(trial) == 273 and total(trial) == D('3011.52'), 'trial')
    for domain, amt in [('boards','783.03'),('power','1248.34'),('hardware','980.15')]:
        require(total(r for r in trial if r['domain'] == domain) == D(amt), domain)
    require(total(r for r in trial if r['channel'] == 'PCBA') == D('95.65'), 'PCBA')
    anchors = total(r for r in trial if r['id'] in {'P.001','P.007','P.008'} or
                    (r['domain'] == 'hardware' and r['base'] == '1'))
    require(anchors == D('610.50') and total(trial)-anchors == D('2401.02'), 'anchors')
    require(total(r for r in trial if r['role'] == 'MATERIALS') == D('676.88'), 'material only')
    require(total(by_id[k] for k in ['P.114','P.115']) == D('225.24'), 'SCWN')
    require(D(by_id['P.012']['total_usd']) - D(by_id['P.118']['total_usd']) == D('43.32'), 'taped')
    require(money(D(by_id['P.001']['unit_usd'])*D('1.30')) == D('173.41'), 'duty')
    require(total(read('boards/Fabrication.csv'),'comparison_usd') == D('679.94'), 'fabrication')
    require(total(read('boards/Assembly.csv'),'modeled_usd') == D('592.09'), 'SMT')
    require(read('rollup/Leverage.csv')[-1]['cost_usd'] == '1783.49', 'breaks')
    require(sum(int(r['sites']) for r in read('rollup/Backlog.csv')) == 773, 'trial backlog')
    budgets = {b['case']:b['usd'] for b in read('rollup/Budget.csv')}
    require(budgets['BASE_POOL'] == '1838.67' and budgets['TRIAL_POOL'] == '3001.96', 'pooling')
    support = [r for r in read(P01 / 'SupportTotals.csv') if r['variant'] == 'kit']
    require(total(support,'missing_cost') == 18, 'support lines')
    require(total([r for r in support if r['category'] in {'Setup','Conversion','Consumables'}],
                  'estimated_portion_USD') + total([m for m in master if m['ledger'] == 'Gap'],'p01_usd')
            == D('6577.55'), 'support amounts')
    return base


def matched(base):
    allocations = {r['id']: r for r in read(P01 / 'Allocation.csv')}
    summary = []
    split = []
    sources_all = D(0)
    for domain, title in [('power','Power and inverter'),('boards','Board components'),('hardware','Dock, fans and clips')]:
        rows = [p for p in base if p['domain'] == domain]
        group = total(rows)
        listed = total(r for r in rows if r['status'] == 'LIST')
        old = total(rows,'base_p01_usd')
        sources = D(0)
        for row in rows:
            assigned = [allocations[i] for i in row['sites'].split()]
            repeated = 3 * total(assigned,'prototype')
            require(repeated + total(assigned,'common') == D(row['qty']), row['id'])
            sources += D(row['total_usd']) * repeated / D(row['qty'])
        sources_all += sources
        summary.append(f'<tr><td><button data-jump="{domain.title()}">{title}</button></td>'
                       f'<td>{usd(listed)}</td><td>{usd(group-listed)}</td><td>{usd(group)}</td></tr>')
        split.append(f'<tr><td>{title}</td><td>{usd(sources)}</td><td>{usd(group-sources)}</td>'
                     f'<td>{usd(old)}</td><td>{usd(old-group)}</td></tr>')
    require(money(sources_all) == D('1158.22') and money(sources_all/3) == D('386.07'), 'source allocation')
    require(money(total(base)-sources_all) == D('687.84'), 'shared allocation')
    return '\n'.join(summary), '\n'.join(split)


def controls():
    caps = read('rollup/Caps.csv')
    low = [r for r in caps if r['ceiling_usd'] == '1500']
    high = [r for r in caps if r['ceiling_usd'] == '2000']
    require(total(low,'cap_usd') == 1500 and total(high,'cap_usd') == 2000, 'cost challenges')
    require([r['group'] for r in low] == [r['group'] for r in high], 'groups')
    names = ['Inverter','Dock parts, fans, clips and JST','Board components','Other power and protection',
             'Remaining hardware and wiring','Bare boards','Three finished reactors','Assembly, delivery and other costs']
    rows = []
    for i, name in enumerate(names):
        a, b = (usd(low[i]['cap_usd']),usd(high[i]['cap_usd'])) if i < 7 else ('—','—')
        start = low[i]['cap_usd'] if i < 2 else ''
        rows.append(f'<tr><td>{name}</td><td>{a}</td><td>{b}</td><td><input aria-label="{name}" '
                    f'type="number" min="0" max="9999999" step=".01" value="{start}" placeholder="Open"></td></tr>')
    return '\n'.join(rows)


def render():
    prices, master, core = (read(f'rollup/{n}.csv') for n in ('Prices','Master','Core'))
    base = check(prices, master, core)
    summary, split = matched(base)
    sites = {r['site']:r for r in read('rollup/Sites.csv')}
    for r in master:
        included = [sites[i] for i in r['sites'].split()]
        domains = sorted({i['domain'] for i in included})
        r['domain'] = domains[0] if len(domains) == 1 else 'shared'
        r['area'] = ' · '.join(sorted({i['band'] for i in included}))

    by_id = {r['id']:r for r in prices}
    for r in core:
        ids = r['ids'].split()
        domains = {by_id[i]['domain'] for i in ids}
        r.update(id=r['ids'], domain=next(iter(domains)) if len(domains) == 1 else 'shared',
                 item='', unit='ea', channel='Catalog', evidence='COUNTED', selection='CORE · '+r['basis'],
                 note='Confirm final terms and stock for this supplier. Linked IDs refer to the original scope.',
                 base_p01_usd=r['p01_usd'])
    data = json.dumps(dict(prices=prices, master=master, core=core), ensure_ascii=False,
                      separators=(',',':')).replace('<', r'\u003c')
    def link(match):
        pid, name = match.groups()
        href = escape(by_id[pid]['url'], quote=True)
        require(href.startswith('https://'), pid)
        return f'<a href="{href}" target="_blank" rel="noopener">{escape(name)}</a>'
    template = (HERE / 'reader.html.in').read_text(encoding='utf-8')
    html = re.sub(r'@@link:([^:]+):([^@]+)@@', link, template)
    for key, val in [('summary',summary),('split',split),('inputs',controls()),('dataset',data)]:
        require(html.count(f'@@{key}@@') == 1, key)
        html = html.replace(f'@@{key}@@',val)
    require('@@' not in html, 'unfilled slot')
    return html.encode('utf-8')


if __name__ == '__main__':
    require(sys.argv[1:] in ([], ['--write']), 'usage: build.py [--write]')
    payload = render()
    if sys.argv[1:]:
        INDEX.write_bytes(payload)
    require(INDEX.read_bytes() == payload, 'stale index.html')
    print(f'Checked {INDEX.name}, {len(payload):,} bytes, 444 study rows, 66 alternate offers, 810 master records')
