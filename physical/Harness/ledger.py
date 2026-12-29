"""Reconcile one station to frozen C3 and count the four single-use key cuts once."""
from collections import defaultdict, Counter
import csv
import numpy as np
from forming import length
from terminals import HERE, ST, ROOT, C3, OLDER, TAILS, NETS, PADS, ALIAS, F20, FAN, WIRE, read
from pieces import prepare

ALIASES = {
    'JBAT_P': ('JBAT_P', 'PORT_P'),
    'JBAT_N': ('JBAT_N', 'PORT_N'),
    'BUS_TAP': ('BUS_TAP_1', 'BUS_TAP', 'BUS_TAP_2'),
    'P2': ('AP2_METAL', 'P2'),
    'P1': ('PITCH_P1',),
    'W9603': ('J104_N',),
    'TAP1': ('P1',),
}
OUTBOARD = set('CABLE_N CABLE_P CLIP_N_TH CLIP_N_TL CLIP_P_TH CLIP_P_TL FUSED_P POST_N '
               'POST_P RT_H_N RT_H_P RT_L_N RT_L_P TOOTH_N'.split())
LINKS = {'TIP501', 'TIP1101', 'CAP501', 'CAP1101'}
KEY = {'END_H': 'Orange', 'END_L': 'Blue', 'END_Y': 'Orange', 'END_Z': 'Blue'}


def write(name, header, rows):
    table = list(rows)
    fields = header.split()
    assert table and all(len(r) == len(fields) for r in table), name
    with (HERE/(name+'.csv')).open('w', encoding='utf-8', newline='') as file:
        output = csv.writer(file, lineterminator='\n')
        output.writerow(fields)
        output.writerows(table)


def mm(value):
    return f'{value:.3f}'


def index(items):
    return {k: 'H'+str(i).zfill(3) for i, k in enumerate(sorted(items), 1)}


def cut_table(items, ids):
    for key in sorted(items):
        p = items[key]
        a, b = p.a, p.b
        origin = 'Cut'
        if p.stock in (F20, FAN):
            origin = 'Trim at '+(a.pin if a.method in ('F20', 'FAN') else b.pin)
        yield [ids[key], key, p.group, origin, p.stock.sku, p.color, p.stock.awg, mm(p.stock.od),
               a.pin, a.method, mm(a.strip), mm(a.inside), b.pin, b.method, mm(b.strip), mm(b.inside),
               mm(p.core.l), mm(p.core.l-length(b.p-a.p)), mm(p.cut), mm(3.*p.cut),
               p.window.pin if p.window else '', 'HOLD']


def midstrips(items):
    for name, p in items.items():
        if not p.window:
            continue
        w = p.window
        bar = p.core.cut(w.start, w.start+w.width)
        tip = p.a.debit+w.start
        yield [name, p.a.pin, w.pin, mm(tip), mm(tip+w.width), mm(w.width),
               *map(mm, bar.elements[0].p), *map(mm, bar.p), 'HOLD']


def compare(items):
    def previous(p):
        if p.mark in ('W9603', 'TAP1'):
            return ALIASES[p.mark]
        if p.group.startswith('RH_'):
            return ('Pair '+p.group.split('_')[1],)
        if p.group.startswith('PARK_'):
            return ('Fan tail '+p.group[-1],)
        return ALIASES.get(p.group, (p.group,))

    assigned = defaultdict(list)
    for p in items.values():
        assigned[previous(p)].append(p)
    coverage = Counter(k for names in assigned for k in names if k in OLDER)
    assert set(coverage) == OLDER.keys()-OUTBOARD-LINKS
    assert set(coverage.values()) == {1}
    old_rh = {r['Reference']: r for r in read(C3/'BOM.csv')
              if r['Scope'] == 'Station' and r['Reference'].startswith('Pair R')}
    for keys, parts in sorted(assigned.items()):
        names = ' '.join(sorted(p.mark for p in parts))
        first = keys[0]
        if first in old_rh:
            r = old_rh[first]
            assert len(parts) == 2 and '90 mm each' in r['Function']
            base = 180.
            basis = 'BOM'
        elif first.startswith('Fan tail '):
            assert len(parts) == 1 and parts[0].stock == FAN
            base = 0.
            basis = 'Integral'
        else:
            for key in keys:
                row = OLDER[key]
                assert int(row['mm_total']) == int(row['mm_each'])*int(row['Segments'])
            base = sum(float(OLDER[key]['mm_total']) for key in keys)
            basis = 'Wires'
        total = sum(p.cut for p in parts)
        yield ['Station', basis, ' '.join(keys), names, mm(base), mm(total), mm(total-base),
               mm(sum(p.cut for p in parts if p.stock in (F20, FAN))), 3, 'HOLD']
    # Boundary rows remain traceable without claiming the detachable cuts.
    for label, keys in [('Case', OUTBOARD), ('Cartridge', LINKS)]:
        for key in sorted(keys):
            yield [label, 'Wires', key, '', OLDER[key]['mm_total'], '', '', '', 3, 'Adjacent']
    for key, r in sorted(TAILS.items()):
        yield ['Case', r['Group'], key, '', r['mm_total'], '', '', r['mm_total'], 3, 'Adjacent']
    cap = {r['Net']: r for r in read(C3/'Wires.csv') if r['Scope'] == 'Cap'}
    assert cap.keys() == KEY.keys()
    for r in read(ST/'KeyHarness.csv'):
        name = r['Net']
        base = float(cap[name]['mm_total'])
        assert base == float(r['Allowance_mm'])
        cut = float(r['NominalCut_mm'])
        yield ['Key', 'Wires', name, name, mm(base), mm(cut), mm(cut-base), '0', 1, 'Station']


def stock(items):
    counts = defaultdict(lambda: [0, 0., 0, 0.])
    for p in items.values():
        if p.stock in (F20, FAN):
            continue
        k = p.stock.awg, p.color
        counts[k][0] += 1
        counts[k][1] += p.cut
    key = read(ST/'KeyHarness.csv')
    assert len(key) == 4 and abs(sum(float(r['NominalCut_mm']) for r in key) - 153.163) < 1.e-5
    for r in key:
        k = 24, KEY[r['Net']]
        counts[k][2] += 1
        counts[k][3] += float(r['NominalCut_mm'])
    for (gauge, color), (count, total, cap, once) in sorted(counts.items()):
        code = WIRE[gauge].sku
        yield ['Alpha Wire', code, color, gauge, count, mm(total), cap, mm(once),
               3*count+cap, mm(3.*total+once), 'Bare minimum before setup and validation', 'HOLD']


def continuity(items, groups):
    for group in sorted(groups):
        pins = sorted(NETS[group])
        names = sorted(k for k, p in items.items() if p.group == group)
        assert names
        for pin in pins[1:] or ['ISOLATE']:
            yield [group, pins[0], pin, ' '.join(names), ' '.join(sorted(groups[group]-set(pins))),
                   'Bare harness', 'HOLD']


def check():
    _, items, groups = prepare()
    ids = index(items)
    write('Cuts', 'ID Piece Group Source Stock Color AWG OD_mm A MethodA StripA_mm RecessA_mm '
                  'B MethodB StripB_mm RecessB_mm Free_mm OverChord_mm Each_mm Three_mm Window State',
          cut_table(items, ids))
    write('Windows', 'Piece MeasureFrom Takeoff Begin_mm End_mm Width_mm X0 Y0 Z0 X1 Y1 Z1 State',
          midstrips(items))
    write('Allowances', 'Owner Input OldGroups Pieces Old_mm Cut_mm Delta_mm Integral_mm Sets State',
          compare(items))
    write('Stock', 'Maker Series Color AWG CountOne Station_mm CountKey Key_mm CountSet Set_mm Basis State',
          stock(items))
    write('Continuity', 'Group From Probe Pieces Internal Isolation State', continuity(items, groups))
    print(len(items), 'cuts. Each station',
          mm(sum(p.cut for p in items.values() if p.stock not in (F20, FAN))), 'mm bulk,',
          mm(sum(p.cut for p in items.values() if p.stock in (F20, FAN))), 'mm retained integral.')


if __name__ == '__main__':
    check()
