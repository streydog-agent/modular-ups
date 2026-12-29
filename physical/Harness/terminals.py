"""Boundary of a bare station loom, independent of the fitted routes. Millimetres."""
from collections import defaultdict
from dataclasses import dataclass
import csv
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ST = HERE.parent / 'Station'
ROOT = HERE.parents[1]
C3 = ROOT / 'electronics' / 'Interconnect'
FREEZE = '7abdb79ac80eb8f229a7bb1286c9587209930d1a'
X, Y, Z = np.eye(3)
U = np.cos(np.pi/12)*X - np.sin(np.pi/12)*Z
W = np.cross(U, Y)
AXES = dict(zip('+X -X +Y -Y +Z -Z +U -U'.split(), (X, -X, Y, -Y, Z, -Z, U, -U)))


def read(path):
    with path.open(newline='', encoding='utf8') as f:
        return list(csv.DictReader(f))


def vec(row, fmt='{}'):
    return np.array([float(row[fmt.format(c)]) for c in 'XYZ'])


@dataclass(frozen=True)
class Stock:
    sku: str
    awg: int
    od: float
    metal: float
    min_rad: float
    resistance: float  # milliohms per metre, nominal at 20 C


def stocks():
    for r in read(HERE/'Wire.csv'):
        od = round((float(r['NomOD_in']) + float(r['PlusMinus_in']))*25.4, 4)
        # Allow 5D to the inside of a static bend even if the maker measures to axis.
        yield Stock(r['SKU'], int(r['AWG']), od, float(r['Cu_in'])*25.4,
                    od*(float(r['MinInside_D'])+.5), float(r['Ohm_kft_20C_typ'])/0.3048)


WIRE = {s.awg: s for s in stocks()}
# Integral leads. Geometry gates, including an assumed 6D inside bend on F20.
F20 = Stock('F20A08005ACFA06E', 24, 1.57, .61, 10.205, 0.)
FAN = Stock('9GA0412P6G001', 26, 1.24, .49, 8.06, 0.)
ROWS = {r['Terminal']: r for r in read(ST/'Anchors.csv')
        if r['Group'] not in ('INV', 'Cap', 'Plug')}
ANCHOR = {k: (vec(r, '{}_mm'), AXES[r['Exit']]) for k, r in ROWS.items()}
for r in read(ST/'Stop.csv'):
    p, d = vec(r), vec(r, 'T{}')
    assert np.linalg.norm(p-ANCHOR[r['Ref']][0]) < 1e-6
    ANCHOR[r['Ref']] = (p, d/np.linalg.norm(d))
# Registry rounds the non-orthogonal boot to 0.001. Use the native interface here.
for k, (u, y, w) in {
        'JBAT2.1': (20.60, 84.6, 0.), 'JBAT2.2': (20.60, 93.6, 0.),
        'J102.4': (10.97, 86.1, -14.), 'J102.5': (10.97, 83.1, -14.),
        'J103.9': (10.97, 86.1, -11.), 'J103.10': (10.97, 83.1, -11.)
}.items():
    p = np.array((59.50, y, 79.)) + u*U + w*W
    assert np.max(abs(p - ANCHOR[k][0])) <= .00051, k
    ANCHOR[k] = (p, U)


def boards():
    """Read both installed land tables. Check the current PCB datums and C3 names."""
    links = read(C3/'Links.csv')
    assert sum(r['Connection'] == 'Wire' for r in links) == 48
    assert sum(r['Connection'] == 'Pair' for r in links) == 62
    pads = {}
    aliases = {}
    for board, short in (('Power', 'C1'), ('Control', 'C2')):
        dat, = [r for r in read(HERE.parent/'Interface.csv') if r['Board'] == board]
        assert (dat['along_u'], dat['along_v'], dat['along_w']) == ('+Y', '+X', '+Z')
        start = np.array([float(dat[k+'0_mm']) for k in 'xyz'])
        terms = read(HERE.parent/board/'Terminals.csv')
        for row in terms:
            suffix = row['Ref']+'.'+row['Pin']
            name = board+'.'+suffix
            land = start + float(row['X_mm'])*Y + float(row['Y_mm'])*X
            assert row['Side'] == 'F' and np.linalg.norm(land-ANCHOR[name][0]) < 1e-6, name
            assert ROWS[name]['Reference'].split()[-1] == row['Net']
            assert name not in pads
            pads[name] = row
            if board == 'Power' and row['Ref'] in ('R414', 'R415', 'R503', 'R504'):
                continue
            link, = [r for r in links if r['Board'] == short and r['Pad'] == suffix]
            assert link['Net'] == row['Net'].rsplit('/', 1)[-1]
            aliases[link['Local_or_field']] = name
    assert len(pads) == 118 and len(aliases) == 110
    return pads, aliases


PADS, ALIAS = boards()
BRIDGES = {
    'X1011': ('JBAT_P', 'PORT_P'), 'X1012': ('JBAT_N', 'PORT_N'),
    'W9515': ('BUS_TAP_1', 'BUS_TAP'), 'W9516': ('BUS_TAP', 'BUS_TAP_2'),
    'W9602': ('AP2_METAL', 'P2'), 'W9603': ('J104_N', 'P2'),
}
OUTSIDE = set('BT101 F101 JAW1 JAW2 W101 W102 JBAT1 RT101 RT102 R10106 R10107 '
              'R10116 R10117 J110 F501 F1101'.split())
# Limit the continuity check to free copper. Disconnect both boards, loads, switches
# and each cartridge. Neither adjacent GND pads nor closed contacts merge these nets.
UNION = {'PORT_P': 'JBAT_P', 'PORT_N': 'JBAT_N', 'BUS_TAP_1': 'BUS_TAP',
         'BUS_TAP_2': 'BUS_TAP', 'AP2_METAL': 'P2', 'J104_N': 'P2'}
TAPS = {'J104.1', 'J104.2', 'W9601.P1', 'W9601.P2'}


def required():
    names = defaultdict(set)
    pins = {r['Pad']: r for r in read(C3/'Pins.csv') if r['Scope'] == 'Station'}
    for k, r in pins.items():
        net = r['Net']
        ref, pin = k.split('.')
        if ref in OUTSIDE or k in ('FH501.C', 'FH501.D', 'FH1101.C', 'FH1101.D'):
            continue
        if ref in BRIDGES:
            assert net == BRIDGES[ref][int(pin)-1]
            continue
        if net == 'NC':
            # These two unused conductors are supplied already attached to the fan.
            if k in ('B1401.3', 'B1401.4'):
                names['PARK_'+pin].add(k)
            else:
                assert k not in ANCHOR, k
            continue
        names[UNION.get(net, net)].add(ALIAS.get(k, k))
    for r in read(C3/'Links.csv'):
        assert pins[r['Local_or_field']]['Net'] == r['Conductor']
    for r in read(C3/'Pairs.csv'):
        a, b = 'Power.'+r['Power'], 'Control.'+r['Control']
        assert names[r['Conductor']] == {a, b}
        assert PADS[a]['Net'].rsplit('/', 1)[-1] == r['Net_P'] and PADS[b]['Net'] == r['Net_C']
    for pin in PADS:
        if pin.startswith('Power.R'):
            tail = pin.split('.', 1)[1]
            names['RH_'+tail.replace('.', '_')].update((tail, pin))
    all_ends = set().union(*names.values())
    assert all_ends == set(ANCHOR).union(TAPS), all_ends ^ set(ANCHOR).union(TAPS)
    assert sum(len(s) for s in names.values()) == len(all_ends)
    return dict(names)


NETS = required()
NET = {k: n for n, ends in NETS.items() for k in ends}
RUNS = [r for r in read(C3/'Wires.csv') if r['Scope'] == 'Station']
# SP101 joins two gauges on FUSED_P. Both 14 AWG tails come with FH101.
TAILS = {r['Net']: r for r in RUNS if r['Group'] == 'FH101 tail'}
OLDER = {r['Net']: r for r in RUNS if r['Group'] != 'FH101 tail'}
assert set(TAILS) == {'TOOTH_P', 'FUSED_P'} and len(TAILS)+len(OLDER) == len(RUNS)
assert OLDER['FUSED_P']['Material'] == 'C3-K10'
assert all(r['Material'] == '01500603Z' and r['AWG'] == '14' for r in TAILS.values())


if __name__ == '__main__':
    print('Independent bare-loom groups', len(NETS), 'terminations', len(NET))
    print('Side links', sum(k.startswith('BR_') and k != 'BR_CLEAR' for k in NETS))
    for n, ends in sorted(NETS.items()):
        if len(ends) != 2:
            print(n, ' '.join(sorted(ends)))
