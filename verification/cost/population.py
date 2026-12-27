"""Compact 450 W physical population. Read-only review, no release quantities."""
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
E = ROOT / 'electronics'
D = E / 'distribution'
M = ROOT / 'mechanical' / 'reports'
INPUTS = set()


def read(path):
    INPUTS.add(path)
    with path.open(encoding='utf-8-sig', newline='') as src:
        return list(csv.DictReader(src))


@dataclass(frozen=True)
class Site:
    key: str
    group: str
    qty: int
    description: str
    mpn: str = ''
    rate: str = ''


# Small components with only a nominal drawing value have NO approved part.
# Rate classes are budgeting proxies. Named items without a catalog match
# must appear explicitly in Unpriced.csv. Never infer an order suffix here.
def board_part(ref, value):
    if ref in ('R501', 'R591', 'R592', 'L501', 'L502', 'C502', 'R580'):
        return value.split()[0], ''
    if ref in ('D501', 'D502', 'D602'):
        return '', 'TVS'
    if ref == 'X3801':
        return '', 'XO'
    if ref[0] == 'C':
        if value.startswith(('22u', '2u2 100V', '10u', '4u7', '1907p')):
            return '', 'BULK'
        return '', 'CAP'
    if ref[0] == 'R':
        if 'matched' in value or 'ratio' in value:
            return '', 'MATCH'
        if '0.1%' in value or '0.5W' in value:
            return '', 'PRECR'
        return '', 'RES'
    return value, ''


def interface_rate(ref):
    # Component functions requiring a design and quote. One block may
    # need several pieces. All carrier and assembly scopes are handled later.
    choices = {
        'DC2': 'K8101 K90008 K2101',
        'DC1': 'K402 K501 K2401 K2403 K2501',
        'PRE': 'K401 K2402',
        'DUMP': 'K2111 K2112 K2113 K2114 K2115 K2116 K2102 K90007 K90012',
        'SENSE': 'K90009 K90010',
        'REED': 'K301 K302 K5100 K5120 K90001',
        'PROOF': 'K90013 K90014 K90015',
        'FMAIN': 'F2101 F2401 F2501 F5010 F5011',
        'FBANK': 'F2111 F2112 F2113 F2114 F2115 F2116',
        'SHUNT': 'R2101 R2102 R401',
        'PULSE': 'R414 R2401 R2103 R5020 R5021 R5022 R5023',
        'POWER_R': 'R2131 R2132 R2133 R2134 R2135 R2136 R90169 R90203',
        'TVS': 'D90001 D90002 D90008 D90009 U402 U408',
        'LED': 'D90005 D90006 D90007',
        'OLED': 'DS90001',
        'SWITCH': 'S2602 S2603 S90013 S90014',
        'DOCK_PROOF': 'S90015',
        'AC_OUT': 'J90002',
        'AC_ID': 'U90068',
        'AC_LIMIT': 'U90069',
        'AC_CUT': 'U90070',
        'EARTH': 'U90072',
        'FLOW': 'U90146',
        'ISENSE': 'U90101 U90112 U90118',
        'AMP': 'U301 U304 U305 U310 U311 U312 U313 U315 U403 U405 U406',
        'KELVIN': 'R301 R302 R303 R304 R305 R306 R307 R308',
        'HV': 'R309 R310 R312 R313 R315 R316 R318 R319 R321 R322',
        'ZERO': 'U90140 U90141 U90153 U90160 U90165 U90169',
        'EXT': ('U90013 U90014 U90027 U90028 U90065 U90066 U90095 U90098 '
                'U90139 U90142 U90147 U404 U409'),
    }
    for rate, keys in choices.items():
        if ref in keys.split():
            return rate
    if ref.startswith('R90') and int(ref[1:]) >= 90211:
        return 'HV'
    return {'C': 'CAP', 'R': 'PRECR', 'U': 'LOGIC', 'S': 'CONTACT',
            'RT': 'NTC', 'F': 'FSIG'}[re.match('[A-Z]+', ref)[0]]


def shared_rate(ref, value):
    choices = {
        'PULSE': 'R91106 R91206',
        'SHUNT': 'R91101',
        'START_FUSE': 'F9671',
        'START_SW': 'K9671',
        'START_SOCKET': 'J9671',
        'PROFILE': 'S9671',
        'COLD': 'X9671 X9672',
        'LAUNCH': 'U91590 U91690 U91790',
        'TRANSFER': 'U91011 X91012 X91013 X91100',
    }
    for rate, keys in choices.items():
        if ref in keys.split():
            return rate
    if ref.startswith('C'):
        return 'BULK' if value.startswith(('22u', '47u', '10u')) else 'CAP'
    assert ref.startswith('R'), ref
    return 'RES' if value.startswith('47') else 'PRECR'


def electronics(sites, excluded):
    changes = {(x['Project'], x['Ref']): x for x in read(D / 'Assembly/Population.csv')}
    assert len(changes) == 421
    def resolve(project, ref, old, qty):
        row = changes.pop((project, ref), None)
        if row:
            assert row['Previous'] == old and int(row['Compact_old']) == qty, row
            qty = int(row['Compact_new'])
            if qty == 0:
                excluded.append((project, ref, row['Reason']))
            return qty, row['Variant'].split()[-1]
        return qty, None

    for board, path in (('', E / 'Parts.csv'), ('Supervisor', E / 'Supervisor/Parts.csv'),
                        ('ClockHead', E / 'ClockHead/parts.csv'), ('Tail', E / 'Tail/parts.csv')):
        for x in read(path):
            if not board:
                proj, ref, value = x['board'], x['reference'], x['value']
                qty = 0 if int(x['dnp']) or re.match(r'(TP|H|J)\d', ref) else 3
            elif board == 'Supervisor':
                proj, ref, value, qty = board, x['Reference'], x['MPN'], int(x['Qty'])
                assert qty == int(x['Compact'] == 'FIT')
            else:
                proj, ref, value = board, x['Reference'], x['Candidate']
                qty = int(not ref.startswith(('TP', 'J')))
            qty, variant = resolve(proj, ref, value, qty)
            if qty:
                part = (variant or value, '') if variant or proj == 'Supervisor' else board_part(ref, value)
                sites.append(Site(proj + '.' + ref, proj, qty, variant or value, *part))

    # Carrier PCB is counted with the other nine in Fabrication.csv.
    # Coldparts supersedes M2501/2. Rear restraint M2503 remains required.
    i1_qty = Counter()
    for x in read(E / 'interfaces/Parts.csv'):
        proj, ref, kind = x['Assembly'], x['Ref'], x['Kind']
        qty, variant = resolve(proj, ref, x['MPN'], int(x['Compact_qty']))
        if not qty:
            continue
        i1_qty[kind] += qty
        assert not variant
        if ref.startswith('INT'):
            excluded.append((proj, ref, 'Integration pooled by physical host and labor, no extra board'))
            i1_qty['INT'] += qty
            continue
        if ref in ('M2501', 'M2502', 'M2503', 'PCB2501'):
            excluded.append((proj, ref, 'See Fab.Carrier' if ref == 'PCB2501' else
                             'See Transfer.Mechanics including new thermal stack, leadframe and M2503 restraint'))
            continue
        group = {'INV90001': 'Inverter', 'U2501': 'Aux rails'}.get(ref)
        if not group:
            if ref in ('F501', 'FH501', 'FC501', 'F1101', 'FH1101', 'FC1101'):
                group = 'Service fuses'
            elif proj == 'Inverter':
                group = 'AC protection'
            elif proj in ('JawP', 'JawN', 'Front', 'Raw'):
                group = 'Battery path'
            elif proj in ('Station', 'Disconnect', 'Tee', 'Cooling', 'SourceZero'):
                group = 'Station guards'
            else:
                group = 'Head guards'
        part = (x['MPN'], '') if kind == 'BUY' else ('', interface_rate(ref))
        sites.append(Site(proj + '.' + ref, group, qty, x['Description'].split(' / ')[0], *part))
    assert i1_qty == dict(BUY=941, RFQ=497, MAKE=2, INT=37)

    child = set()
    alias = {'U91001': 'U2501', 'F2101': 'F2101', 'F2501': 'F2501', 'R2101': 'R2101',
             'R2501': 'R2501', 'K2501': 'K2501'}
    for proj, column, copies in [('SharedHead', 'Units_per_head', 1),
                                 ('SharedStation', 'Units_per_station', 3)]:
        for x in read(D / proj / 'Parts.csv'):
            ref, code, qty = x['Ref'], x['Candidate_MPN'], int(x[column]) * copies
            value = x.get('Value', x['Grade_or_task'])
            assert ref not in child
            child.add(ref)
            if not qty:
                assert code == 'DNP'
                excluded.append((proj, ref, 'Inhibit remains open'))
                continue
            if ref in alias:
                linked, = [s for s in sites if s.key.split('.')[-1] == alias[ref]]
                assert linked.qty == qty and (linked.mpn or 'OPEN') == code
                excluded.append((proj, ref, 'Covered by ' + linked.key))
                continue
            if (proj, ref) in changes:
                row = changes.pop((proj, ref))
                assert row['Type'] == 'STAGE' and int(row['Compact_new']) == qty
            group = 'Starter taps' if proj == 'SharedStation' else 'Aux rails'
            if x.get('Sheet') in ('ColdSwitch', 'CarrierFeed'):
                group = 'Transfer'
            part = (code, '') if code != 'OPEN' else ('', shared_rate(ref, value))
            sites.append(Site(proj + '.' + ref, group, qty, value, *part))
    assert not changes
    return child


def distribution(sites, excluded, child):
    # Root symbols also include wires, aliases and blocks absent from the
    # child-sheet BOMs. Reserve hardware by function, never by pin count.
    assigned = {}
    for row in read(HERE / 'Functions.csv'):
        for ref in row['references'].split():
            assert ref not in assigned
            assigned[ref] = row
    seen = set()
    for x in read(D / 'Pins.csv'):
        ref, proj = x['ref'], x['project']
        if ref in seen:
            continue
        seen.add(ref)
        if ref in child:
            continue
        if x['dnp'] == '1':
            excluded.append((proj, ref, 'Existing inhibit'))
            continue
        if ref not in assigned:
            linked, = [s for s in sites if s.key.split('.')[-1] == ref]
            excluded.append((proj, ref, 'Covered by ' + linked.key))
            continue
        row = assigned.pop(ref)
        if not row['rate']:
            excluded.append((proj, ref, row['scope']))
        else:
            sites.append(Site(proj + '.' + ref, row['group'], 3 if proj == 'SharedStation' else 1,
                              row['scope'], rate=row['rate']))
    assert not assigned and child <= seen


def mechanics(sites, excluded):
    # Use the packed assembly only. It includes both loose transit covers.
    # CAD solids are not counts of components inside a fan, PCB or holder.
    rates = {}
    for row in read(HERE / 'Geometry.csv'):
        for key in row['references'].split():
            assert key not in rates
            rates[key] = row['group'], row['rate']
    hardware = {x['id']: x for x in read(M / 'Hardware.csv')}
    removed = {(x['unit'], x['key']) for x in read(M / 'SharedOmissions.csv')}
    qty, desc = Counter(), {}
    station = Counter()
    for x in read(M / 'Packed.csv'):
        unit, key, item, deck = x['unit'], x['key'], x['item'], x['deck']
        if (unit, key) in removed or not item:
            continue
        if deck in ('Cartridges', 'Sockets', 'Fan supply', 'Head bias', 'Tee drive'):
            continue
        if unit.startswith('Source'):
            station[item] += 1
            if re.fullmatch(r'T1[4-7]', item):
                continue  # Actual wire footage, not a purchased cable per CAD path
            if item.startswith('H'):
                item = 'Bay.' + item
        qty[item] += 1
        desc[item] = x['title'].split('/', 1)[-1].strip()
    for name, x in hardware.items():
        if name == 'M07':
            assert not station[name]
            excluded.append(('Hardware', name, 'K90011 removed. New T19 and T21 required'))
        elif x['accounting'] == 'PCB project' or name.startswith(('F5', 'F11', 'FC', 'FH')):
            excluded.append(('Hardware', name, 'Counted on Power or Disconnect'))
        else:
            assert station[name] == int(x['per_kit']), (name, station[name])
            desc['Bay.' + name if name.startswith('H') else name] = x['allocation']
    assert set(qty) == set(rates), set(qty) ^ set(rates)
    desc.update({'SH-LF-02': 'Cu and dielectric frame only. Shunts in Mounted',
                 'H11': 'Revised DC gland replacing blank',
                 'H12': 'Revised signal gland replacing blank',
                 'T09': 'New keyed tail insert. Six power wells insulated. No force contacts',
                 'H03': 'Head sidewall with new key and trunk relief',
                 'S03': 'Station sidewall pair, left includes new key relief',
                 'S01': 'Front rail with fuse pockets, captive screw and START relief'})
    for item in sorted(qty):
        group, rate = rates[item]
        sites.append(Site('CAD.' + item, group, qty[item], desc[item], rate=rate))
    assert qty['SH-LF-02'] == 6
    assert qty['D21'] == 10 and qty['S10D'] == qty['S10B'] == 105


def population():
    sites, excluded = [], []
    child = electronics(sites, excluded)
    distribution(sites, excluded, child)
    mechanics(sites, excluded)
    for row in read(HERE / 'Installation.csv'):
        s = Site(row['key'], row['group'], int(row['qty']), row['content'], row['mpn'], row['rate'])
        assert bool(s.mpn) != bool(s.rate)
        sites.append(s)
    for r in read(HERE / 'Fabrication.csv'):
        sites.append(Site('Fab.' + r['board'], 'Bare PCBs', int(r['qty']), r['scope'], rate=r['board']))
    result = {s.key: s for s in sites}
    assert len(result) == len(sites)
    return result, excluded
