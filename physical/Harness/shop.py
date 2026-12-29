"""Fixture, trim and material records from the installed conductor paths, in mm."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from io import StringIO
from math import ceil, degrees
import csv
import sys

import numpy as np
from terminals import C3, ST, HERE, NET, WIRE, FAN, F20, read
from forming import Element, length
from pieces import prepare
from wireforms import surfaces
from ledger import index, KEY, mm

PARTS = HERE/'Exchange'/'Parts.csv'
STATION_CONTACT = {'PIN': '43031-0002', 'SOCKET': '43030-0002',
                   'PP': '261G3-LPBK', 'CUP': 'Clock cup'}


def record(name, header, rows, write=False):
    columns = header.split()
    buf = StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(columns)
    n = 0
    for n, row in enumerate(rows, 1):
        assert len(row) == len(columns), (name, n, row)
        w.writerow(row)
    assert n > 0
    target = HERE/(name+'.csv')
    if write:
        target.write_text(buf.getvalue(), encoding='utf-8')
    elif not target.is_file() or target.read_text(encoding='utf-8') != buf.getvalue():
        raise ValueError('Check or regenerate '+target.name)
    print(name, n)


def flip(e):
    return Element(e.at(e.l), -e.tangent(e.l), e.l, e.r,
                   -e.t*np.sin(e.l/e.r)+e.n*np.cos(e.l/e.r) if e.r else None)


def along(piece, plans):
    """Return every element in cutting order including buried portions and windows."""
    parts = {w.detail: w for w in surfaces(piece, plans)}
    last, used = None, 0.
    for k in ('MetalA', 'JacketA', 'Takeoff', 'JacketB', 'Jacket', 'MetalB'):
        if k not in parts:
            continue
        w = parts[k]
        raw = w.axis.elements
        if k == 'MetalA':
            reverse = piece.a.method in ('LAP4', 'SPLIT')
        elif k == 'MetalB':
            reverse = piece.b.method not in ('LAP4', 'SPLIT')
        else:
            reverse = False
        for src in reversed(raw) if reverse else raw:
            e = flip(src) if reverse else src
            if last:
                assert length(e.p-last.at(last.l)) < 1.e-5, (piece.mark, k)
                assert length(e.t-last.tangent(last.l)) < 1.e-5
            if e.r and not w.bare:
                assert e.r >= piece.stock.min_rad, piece.mark
            yield k, e, used
            used += e.l
            last = e
    assert abs(used-piece.cut) < 1.e-5


def lay(items, ids, plans):
    """XYZ start/end and centre, tangents and running length are sufficient for a 3D jig."""
    def xyz(point):
        return [f'{0. if abs(x)<.0000005 else x:.6f}' for x in point]
    for k in sorted(items):
        p = items[k]
        for order, (kind, e, s) in enumerate(along(p, plans), 1):
            radius = mm(e.r) if e.r else ''
            angle = f'{degrees(e.l/e.r):.5f}' if e.r else ''
            center = xyz(e.p + e.r*e.n) if e.r else ['']*3
            yield [ids[k], k, order, kind, mm(s), mm(s+e.l), *xyz(e.p), *xyz(e.at(e.l)),
                   *xyz(e.t), *xyz(e.tangent(e.l)), radius, angle, *center]


@dataclass(frozen=True)
class Blank:
    fitted: float
    rough: float
    error: float
    source: str
    reserve: float
    datum: str

    def __post_init__(self):
        assert self.fitted > 0. and self.rough-self.error-self.reserve >= self.fitted
        assert self.datum in ('A', 'B')


def blank(p):
    if p.stock is F20:
        return Blank(p.cut, 150., 10., 'Integral F20', 7., 'A' if p.a.method == 'F20' else 'B')
    if p.stock is FAN:
        return Blank(p.cut, 335., 15., 'Integral fan', 7., 'A')
    # Short direct pod links stay in a long carrier until the second stop is set.
    return Blank(p.cut, max(50, ceil(p.cut+12.)), 1., 'Bulk', 0., 'A')


def blanks(items, ids):
    def line(label, mark, lot, color, g, e, pin_a, pin_b, qty):
        room = e.rough-e.error-e.reserve-e.fitted
        assert room > 2., (label, room)
        return [label, mark, qty, lot, color, g, pin_a, pin_b, e.source, e.datum, e.rough, e.error,
                e.reserve, mm(e.fitted), mm(room), 'HOLD']
    for k in sorted(items):
        p = items[k]
        yield line(ids[k], k, p.stock.sku, p.color, p.stock.awg, blank(p), p.a.pin, p.b.pin, 3)
    for row in read(ST/'KeyHarness.csv'):
        k = row['Net']
        fitted = float(row['NominalCut_mm'])
        e = Blank(fitted, max(50, ceil(fitted+12.)), 1., 'Station key', 0., 'A')
        yield line(k, k, WIRE[24].sku, KEY[k], 24, e, row['Crimp'], row['To'], 1)


def pinmap(items, ids):
    index = {}
    for k, p in items.items():
        for side, end, mate in (('A', p.a, p.b), ('B', p.b, p.a)):
            if end.method in STATION_CONTACT:
                assert end.pin not in index
                index[end.pin] = (ids[k], side, STATION_CONTACT[end.method], mate.pin, p.color, p.group)
    for r in read(ST/'KeyHarness.csv'):
        n = r['Net']
        index[r['Crimp']] = (n, 'A', r['Terminal'], r['To'], KEY[n], n)
        if r['To'].startswith('J'):
            index[r['To']] = (n, 'B', STATION_CONTACT['CUP'], r['Crimp'], KEY[n], n)
    counts = Counter()
    anchors = {r['Terminal']: r for r in read(ST/'Anchors.csv')}
    keys = ('J102', 'J103', 'JBAT2', 'JA9105', 'JB9105', 'J1801', 'J1802', 'J9107', 'J1803')
    for row in read(C3/'Pins.csv'):
        name, scope = row['Pad'], row['Scope']
        if name.split('.')[0] not in keys:
            continue
        net = row['Net']
        if net == 'NC':
            assert name not in index
            yield [scope, name, row['Terminal'], net, 'Empty', '', '', '', '', '', '', '', '', 'HOLD']
            continue
        cut, side, term, other, color, group = index.pop(name)
        assert group == (NET[name] if scope == 'Station' else net)
        xyz = [anchors[name][k+'_mm'] for k in 'XYZ']
        counts[scope, term] += 1
        yield [scope, name, row['Terminal'], net, term, group, cut, side, other, color, *xyz, 'HOLD']
    assert not index
    bom = {r['Part']: r for r in read(ST/'BOM.csv')}
    for term in ('43030-0002', '43031-0002', '261G3-LPBK'):
        assert counts['Station', term]*3 == int(bom[term]['Stations'])
        assert counts['Cap', term] == int(bom[term]['End'])
    assert counts['Station', 'Clock cup'] == 8 and counts['Cap', 'Clock cup'] == 2


def material(items):
    """Installed stock and material to reserve once. Key already belongs to Station."""
    rows = read(PARTS)
    stock = read(HERE/'Stock.csv')
    for r in stock:
        selected = [p for p in items.values() if p.stock.sku == r['Series'] and p.color == r['Color']]
        assert len(selected) == int(r['CountOne'])
        kit_nom = 3*sum(p.cut for p in selected)
        kit_rough = 3*sum(blank(p).rough for p in selected)
        assert abs(kit_nom + float(r['Key_mm'])-float(r['Set_mm'])) < .0011
        # Procurement joins use the maker, series and plain-English colour across packages.
        yield ['Wire', 'Alpha '+r['Series']+' '+r['Color'], r['AWG']+' AWG MPPE', 'mm',
               len(selected)*3, mm(kit_nom), int(kit_rough), 'Blanks.csv', 'Station cuts only', 'HOLD']
    custom = defaultdict(list)
    for row in rows:
        if row['Family'] in ('Support', 'Shield', 'Copper'):
            custom[row['Part']].append(row)
    assert sum(map(len, custom.values())) == 13
    for k, group in sorted(custom.items()):
        first = group[0]
        qty = 3*len(group)
        yield ['Detail', k, first['Material'], 'ea', qty, qty, qty, 'Details.csv',
               ' '.join(r['Instance'] for r in group), 'HOLD']
    tube = [r for r in rows if r['Family']=='Tube']
    assert len(tube) == 9
    n = len(tube)*3
    yield ['Sleeve', 'Alpha FIT-221-3/32 Black', 'Crosslinked polyolefin', 'mm', n,
           n*14, n*13, 'Splices.csv', '14 maximum installed, trial 13 raw', 'HOLD']
    for name, family in (('SAC305', 'Fillet'), ('SI 5145', 'Bed'), ('SI 5607', 'Mould')):
        chosen = [r for r in rows if r['Family'] == family]
        assert all(r['Material'] == name for r in chosen)
        sites = list(rebates()) if family=='Bed' else []
        net = 3*(sum(float(r['Volume_mm3']) for r in chosen)+sum(float(r[-2]) for r in sites))
        # Nominal volumes, excluding sprues, handling losses and coupon stock.
        qty = ceil(net/1000*10)/10.
        yield ['Process', name, family, 'mL', (len(chosen)+len(sites))*3, f'{net/1000:.6f}',
               qty, 'Deposits.csv', 'Net only, before setup and yield', 'HOLD']


def rebates():
    from machining import instances, parts, fill
    jobs = dict(parts())
    n = 0
    for row, origin, sign, size in instances():
        key = row['Instance']
        beds = [op for op in jobs[row['Part']] if op.kind=='Rebate']
        for i,o in enumerate(beds,1):
            n += 1
            a = np.array(origin) + np.array(o.a)*[sign,1,1]
            b = np.array(origin) + np.array(o.b)*[sign,1,1]
            xyz = [round(x,5) for x in [*np.minimum(a,b), *np.maximum(a,b)]]
            yield [key+'_L'+str(i), 'Retention', 'Flush rebate in '+row['Part'], 'SI 5145',
                   *xyz, fill(o), 'HOLD']
    assert n==6


def deposits():
    for r in read(PARTS):
        if r['Family'] not in ('Mould', 'Bed', 'Fillet'):
            continue
        dims = [r[c+i+'_mm'] for i in ('0', '1') for c in 'XYZ']
        yield [r['Instance'], r['Group'], r['Description'], r['Material'], *dims, r['Volume_mm3'], 'HOLD']
    yield from rebates()


def purchase():
    # Three stations only. Output stock accounts for positive cut tolerance.
    shapes = {r['Part']: r for r in read(HERE/'Details.csv')}
    bills = read(HERE/'BOM.csv')
    blanks = read(HERE/'Blanks.csv')
    for row in bills:
        kind, key = row['Type'], row['Part']
        n = int(row['PiecesKit'])
        spec = row['Specification']
        unit = row['Unit']
        qty = float(row['ReserveKit'])
        if kind=='Wire':
            _,sku,color = key.split()
            cuts = [r for r in blanks if r['Source']=='Bulk' and
                    r['Stock']==sku and r['Color']==color]
            assert sum(int(r['Qty']) for r in cuts)==n
            assert sum(float(r['Rough_mm'])*int(r['Qty']) for r in cuts)==qty
            qty = int(qty+n)
            spec = 'EcoWire '+spec
            size = 'Continuous, 100 ft catalogue option'
            note = 'Includes +1 per rough cut. Check colour and minimum'
        elif kind=='Sleeve':
            qty = ceil(qty + n*.1)
            size = 'One 4 ft length or equivalent'
            note = 'Includes +0.1 per rough cut. Confirm pack'
        elif kind=='Detail':
            detail = shapes[key]
            assert int(detail['KitPerPart'])==n
            size = [float(detail[k]) for k in 'UVW']
            note = '0.50 per face before grip and parting'
            if key in ('H-POST','H-WET'):
                spec = 'Unclad FR-4' if key=='H-POST' else 'C11000-H02 sheet, tin after shearing'
                size = sorted(size)
                size = [size[0],size[1]+1.,size[2]+1.]
                note = 'Finished gauge first. 0.50 trim on planar edges'
            else:
                spec = ('Celanese Fortron 1140L4 PPS-GF40' if spec=='PPS-GF40'
                        else 'C11000-H02 plate, tin after machining')
                size = [x+1. for x in size]
            size = ' × '.join(f'{v:g}' for v in size)+' mm'
            qty = n
        else:
            assert kind=='Process'
            name = {'SI 5145':'Henkel LOCTITE SI 5145','SI 5607':'Henkel LOCTITE SI 5607',
                    'SAC305':'Sn96.5Ag3Cu0.5, qualified electronics flux'}[key]
            spec = name
            size = {'SAC305':'Metal equivalent, wire or preform','SI 5145':'One part, 51 sites',
                    'SI 5607':'Matched set A+B 2:1 by volume'}[key]
            note = 'Geometric floor only. Add setup, purge, samples, yield'
            amount = sum(float(r['Volume_uL']) for r in read(HERE/'Deposits.csv')
                         if r['Material']==key)*3/1000.
            assert abs(float(row['NetKit'])-amount)<.000001
        yield [kind,key,spec,size,unit,qty,n,note,'HOLD']


def main(write):
    plans, items, _ = prepare()
    ids = index(items)
    assert len(items) == 129
    for row in read(HERE/'Cuts.csv'):
        p = items[row['Piece']]
        assert ids[p.mark] == row['ID'] and row['Each_mm'] == mm(p.cut)
        assert row['A'] == p.a.pin and row['B'] == p.b.pin
    record('Forms', 'ID Piece Seq Surface From_mm To_mm X0 Y0 Z0 X1 Y1 Z1 TX0 TY0 TZ0 TX1 TY1 TZ1 '
           'R_mm Turn_deg CX CY CZ', lay(items, ids, plans), write)
    record('Blanks', 'ID Piece Qty Stock Color AWG A B Source KeepEnd Rough_mm PlusMinus_mm '
           'DiscardMax_mm Installed_mm TrimMin_mm State', blanks(items, ids), write)
    record('Pinmap', 'Scope Pin Function C3Net Contact Group ID End OtherEnd Color X_mm Y_mm Z_mm State',
           pinmap(items, ids), write)
    record('Deposits', 'Feature Group Description Material X0 Y0 Z0 X1 Y1 Z1 Volume_uL State',
           deposits(), write)
    record('BOM', 'Type Part Specification Unit PiecesKit NetKit ReserveKit Schedule Note State',
           material(items), write)
    record('Purchase', 'Type Part Specification Form Unit QtyKit SitesOrPieces Note State',
           purchase(), write)


if __name__ == '__main__':
    assert sys.argv[1:] in ([], ['--write'])
    main(bool(sys.argv[1:]))
