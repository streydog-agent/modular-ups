"""Cross-check every intentional contact in the exported loom against the connections."""
from collections import defaultdict
from terminals import HERE, read
from pieces import prepare
from wireforms import forms

PAD = ('LAP', 'POST', 'RISE', 'RAMP')
SWITCH = {'S90072': 'A_', 'S9404': 'A_', 'S90071': 'B_', 'S9405': 'B_'}


def boundary(material):
    for k, piece in material.items():
        for e, suffix in ((piece.a, 'A'), (piece.b, 'B')):
            ref, pin = e.pin.split('.', 1)
            key = k+'_Join'+suffix
            jacket = k+'_Jacket'+(suffix if piece.window else '')
            if e.method in PAD:
                yield key, 'Budget/'+ref+'Substrate'
                if ref == 'Power' and e.method == 'RISE':
                    yield k+'_Foot', 'Budget/PowerSubstrate'
            if e.method in ('BLADE', 'EYE'):
                yield key, 'Station/'+SWITCH.get(ref, '')+ref+'_tail'
            if e.method == 'CUP':
                edge = 'A_' if ref == 'J1801' else 'B_'
                yield key, 'Station/'+edge+ref+'_'+pin+'_cup'
            if e.method == 'F20':
                yield jacket, 'Station/'+ref
            if e.method == 'FAN':
                for half in 'AB':
                    yield jacket, 'Station/FanClip'+half
            if e.method == 'NTC':
                yield k+'_Tail', 'Station/RT1401'
            if e.method == 'RH':
                yield key, 'Station/'+ref+'Lug'+pin
            if e.method == 'SOCKET':
                part = 'A_JA9105' if ref == 'JA9105' else 'Boot_J102_103'
                yield jacket, 'Station/'+part+'_C'+pin.lstrip('S')
            if e.method in ('DEEP', 'SIDE'):
                yield key, 'Station/'+ref+'_term'+pin
                yield jacket, 'Station/'+ref[2:]+'Sleeve'+('0' if e.method == 'DEEP' else '1')
        if k[0] == 'B' and k[1:].isdigit():
            for side in 'LR':
                yield k+'_Jacket', 'Station/Comb'+side
        if k in ('BATP', 'BATN'):
            for half in '01':
                yield k+'_Jacket', 'Station/Force'+('0' if k == 'BATP' else '1')+'Bush'+half
    for r in read(HERE/'Transfer.csv'):
        yield r['Anchor'], r['Host']


def check():
    plans, material, _ = prepare()
    index = {q['Instance']: q for q in read(HERE/'Exchange'/'Parts.csv')}
    source = read(HERE/'Static.csv')
    actual = set()
    internal = defaultdict(set)
    contacts = 0
    for row in source:
        assert abs(float(row['Common_mm3'])) <= .00001
        if float(row['SurfaceGap_mm']) > .00001:
            continue
        a, b = row['Loom'], row['Target']
        if row['Owner'] == 'Harness':
            internal[a].add(b)
            internal[b].add(a)
            groups = {index[k]['Group'] for k in (a, b)}
            groups -= {'Protection', 'Retention'}
            assert len(groups) <= 1, (a, b, groups)
            contacts += 1
        else:
            actual.add((a, row['Owner']+'/'+b))
    expected = set(boundary(material))
    print('Expected interfaces', len(expected), 'actual', len(actual), 'internal contacts', contacts)
    # The published station leaves two NTC arm gaps. Keep both visible.
    trial = set()
    for r in read(HERE/'Shoulders.csv'):
        assert r['State'] == 'OPEN' and r['Host'] == 'RT1401' and float(r['TrialGap_mm']) == 0.
        item, = [q for q in source if q['Loom'] == r['Lead'] and q['Owner'] == 'Station'
                 and q['Target'] == r['Host']]
        assert .06382 < float(item['SurfaceGap_mm']) == float(r['OldGap_mm']) < .06383
        trial.add((r['Lead'], 'Station/'+r['Host']))
    assert len(trial) == 2 and trial <= expected
    if actual != expected-trial:
        print('Unexpected', sorted(actual-expected))
        print('Missing', sorted(expected-actual))
        raise ValueError('Revise geometry or intended attachment definition')
    for rec in forms(material, plans):
        if not rec.bare:
            continue
        key = rec.name
        assert any(index[q]['Family'] == 'Jacket' for q in internal[key]), key
        if rec.detail == 'Takeoff':
            if rec.pin != 'J104.2':
                assert any(index[q]['Family'] == 'Fillet' for q in internal[key]), key
            continue
        e = material[rec.piece].a if rec.detail == 'MetalA' else material[rec.piece].b
        if e.method not in ('STOP', 'SOCKET', 'PIN', 'PP'):
            assert any(index[q]['Family'] == 'Fillet' for q in internal[key]), key
    for k, row in index.items():
        if row['Family'] in ('Copper', 'NTC'):
            assert any(index[q]['Family'] == 'Fillet' for q in internal[k]), k
        if row['Family'] == 'Fillet':
            assert any(index[q]['Family'] == 'Metal' for q in internal[k]), k
    print('Two unresolved RT1401 interfaces. No unexpected or cross-group contacts.')


if __name__ == '__main__':
    check()
