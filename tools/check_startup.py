"""Cross-check the cold-start assembly against KiCad and the load/thermal model."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'electronics'
D = E / 'distribution'
M = ROOT / 'mechanical/reports'
V = ROOT / 'verification'


def rows(path):
    with path.open(newline='', encoding='utf8') as f:
        return list(csv.DictReader(f))


def position_check():
    mates = {r['From']: r['To'] for r in rows(D / 'Assembly/StartPair.csv')}
    assert len(mates) == 6
    access = {r['check']: float(r['nominal_gap_mm']) for r in rows(M / 'StartupAccess.csv')}
    fit = rows(M / 'StartupFit.csv')
    shapes = []
    for n in (1, 2, 3):
        for pole in (1, 2):
            target = f'Head.J91005.{pole}' if n == 1 else 'NC'
            assert mates[f'S0{n}.J9671.{pole}'] == target
        for part in ('Contact1', 'Contact2', 'Dog'):
            action = 'mates' if n == 1 else 'remains open'
            gap = access[f'Source{n} {action} {part}']
            assert gap == 0 if n == 1 else gap > 5
        # Compare every station-local bounding box after removing the pitch.
        group = {}
        for r in fit:
            if r['member'].startswith(f'Source{n}/'):
                group[r['member'].split('/')[1]] = tuple(
                    round(float(r[k]) - ((n-1)*86 if k.startswith('x') else 0), 4)
                    for k in ('x0','x1','y0','y1','z0','z1'))
        assert {'CS_F9671','CS_R9670','CS_K9671','CS_Contact1','CS_Contact2'} <= group.keys()
        # The head compresses the key interlock 1.50 mm along X. The
        # inspection pose holds the first START button 0.75 mm along Y.
        if n == 1:
            for key, offsets in [('CS_Plunger', (1.5,1.5,0,0,0,0)),
                                 ('CS_Button', (0,0,.75,.75,0,0))]:
                group[key] = tuple(round(v-d,4) for v,d in zip(group[key], offsets))
        shapes.append(group)
    assert shapes[0] == shapes[1] == shapes[2]
    assert all('9671' not in r['From']+r['To'] for r in rows(D / 'Assembly/Trunk.csv'))
    pads = {(r['Ref'],r['Pin']):r for r in rows(E / 'Carrier/Pads.csv') if r['Ref'] != 'R2504'}
    points = rows(M / 'StartupCarrier.csv')
    assert len(points) == len(pads) == 13
    for r in points:
        pad = pads.pop((r['ref'],r['pin']))
        assert pad['Net'] == r['net']
        assert abs(float(r['x_mm']) + 41.25 + float(pad['u_mm']) - 30) < .001
        assert abs(float(r['z_mm']) - 62.75 - float(pad['v_mm']) + 21) < .001
    print(f'Identical docks ({len(group)} features each), one mating pair and 13 carrier terminations checked.')


def budgets():
    bom = {r['Ref']: r for project in ('SharedStation','SharedHead')
           for r in rows(D / project / 'Parts.csv')}
    fit = {r['member'] for r in rows(M / 'StartupFit.csv')}
    assert bom['U91001']['Candidate_MPN'] == 'CQB100W8-36S12N'
    for ref, count, part in [('C91001', 4, 'EEU-FS1K181'), ('C91003', 2, 'EEU-FS1E122')]:
        assert int(bom[ref]['Units_per_head']) == count
        assert bom[ref]['Value'].startswith(f'{count} ×') and bom[ref]['Candidate_MPN'] == part
        assert {f'Head/CS_{ref}{i}' for i in 'ABCD'[:count]} <= fit
    assert {float(r['Cin_uF']) for r in rows(V/'start/Transfer.csv')} == {576,864,884}
    assert float(rows(V/'start/LoadRamps.csv')[0]['uF']) == 2880
    # R9670 and pack leads are within the 20 mΩ shared allocation.
    fets = ['Q9671','Q9672','Q91101','Q91102','Q91103','Q91104','Q91106']
    assert all(bom[q]['Candidate_MPN']=='BSC035N10NS5ATMA1' for q in fets)
    assert bom['Q91109']['Candidate_MPN']=='IPB020N10N5LFATMA1'
    assert bom['Q91209']['Candidate_MPN']==bom['Q91109']['Candidate_MPN']
    cu = next(float(r['loop_mohm']) for r in rows(V/'shared/Carrier.csv')
              if r['side']=='primary' and int(r['carrier_C'])==85)
    # S2 counted eight identical hot devices. Keep that arithmetic only as
    # historical sensitivity. S4 budgets 6.3 mΩ mounted for the new Q91109,
    # independent of its unrelated 2.0 mΩ data-sheet test at 25 °C and 100 A.
    old = 20 + 8*3.5*1.5 + 5.6*1.01 + cu
    assert old < 80
    cases = rows(V/'tap/Paths.csv')
    trials = [float(r['resistance_mohm']) for r in cases
              if r['path']=='cold' and float(r['hot_factor'])==1.8]
    hot = max(trials)
    assert abs(hot-117.4635)<1e-6 and hot<120
    assert any(float(r['resistance_mohm'])>120 for r in cases if r['path']=='cold')
    assert abs(34.97+10.10+2*6.3+5.0675+4+3+5*6.3+6.3+5.656+4.27-hot)<1e-6
    peak = max(float(r['heat_at_80pct_W']) for r in rows(V/'start/Stages.csv') if r['result']=='inside')
    assert peak < 19
    print(f'Historical 80 mΩ S2 trial left {80-old:.2f} mΩ. '
          f'S4/T4 hot allocation {hot:.4f} of 120 mΩ, 2x sensitivity fails. '
          f'At 45 °C and {peak:.2f} W require ≤{(105-45)/peak:.2f} K/W, case to ambient. HOLD.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    position_check()
    budgets()
