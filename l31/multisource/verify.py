"""Cross-check the independent studies and the principal review numbers."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(path, **filters):
    with (HERE / (path + ".csv")).open() as stream:
        return [row for row in csv.DictReader(stream)
                if all(row[k] == str(v) for k, v in filters.items())]

def close(x, y, tolerance=1e-6):
    assert abs(float(x) - float(y)) <= tolerance, (x, y, tolerance)

def key(row):
    return row['case'], int(row.get('lost', row.get('omitted_slot')))

def main():
    r = {key(a): a for a in load('checks/Roster', loop_mohm=0.35)}
    eq = {key(a): a for a in load('modes/Equilibria')}
    closed = {key(a): a for a in load('modes/Coupled')}
    operations = load('phases/Operating')
    assert len(operations) == 47 and len(eq) == 25 and r.keys() == eq.keys()
    assert set(map(key, operations)) == set(r)
    assert len(closed) == 19 and set(closed) == {k for k,a in eq.items() if float(a['needed_A']) <= 9}
    budget = {(a['case'], a['lost']): a for a in load('loss/Capacity')}
    for k, a in r.items():
        close(a['lower_W'], eq[k]['floor_W'])
        close(a['physical_A_for_balance'], eq[k]['needed_A'])
        close(a['dc_W'], eq[k]['bus_W'])
        assert a['authorized_W'] == '0'
        if k[1]:
            b = budget[k[0], a['removed']]
            close(b['floor_W'], a['lower_W'])
            close(b['post_step_W'], a['highest_scheduled_W'])
    for a in operations:
        b = r[key(a)]
        close(a['I_required_A'], b['physical_A_for_balance'])
        close(a['DC_request_W'], b['dc_W'])
        assert (a['can_balance_nominal'] == 'True') == (key(a) in closed)
    assert max(float(a['max_radius']) for a in closed.values()) < 0.981
    close(min(float(a['PM_deg']) for a in closed.values()), 69.54, .0051)
    close(min(float(a['GM_up_dB']) for a in closed.values()), 19.87, .0051)
    storage = load('checks/Storage')
    assert len(storage) == 57 and all(float(a['max_radius']) < 1 for a in storage)
    spread = {(key(a),a['corner']): float(a['min_osc_zeta']) for a in load('modes/Spread')}
    assert max(abs(spread[k,'spread_locked'] - spread[k,'spread_free']) for k in closed) < .00049
    boundary = {key(a):a for a in load('modes/Boundary')}
    assert float(boundary['B',0]['wide_real_per_s']) < 0 < float(boundary['B',5]['wide_real_per_s'])
    assert all(float(a['narrow_real_per_s']) < 0 for a in boundary.values())
    sweep = load('loss/Transfer')
    assert len(sweep) == 504 and sum(int(a['trials']) for a in sweep) == 60480
    for a in load('loss/Fine', ref_V=47.52, corner='base',freeze_ms=0):
        k = a['case']+a['lost']
        result = dict(AH=16.17,AM=27.90,AL=103.44,BH=28.15,BM=46.84,BL=46.90,CH=47.01,CL=47.04)
        close(a['first46_ms'] or a['min_V'], result[k], .0051)
    switching = load('phases/Switching',bus_V=48.0, f_kHz=90.0, L_uH=54.4)
    for k, values in {
        'Afree':(.692,23.35,4.76),'Aslots':(.373,13.25,4.70),
        'Bfree':(.668,24.25,5.11),'Bslots':(.467,9.32,4.65),
        'Cfree':(.322,15.38,4.51),'Cslots':(.427,5.24,3.78),'Cstride':(.170,4.84,3.95)
    }.items():
        a, = [x for x in switching if x['case']+x['mode']==k and x['state']=='intact'
              and x['layout']==('buffer' if k[0]=='C' else 'bypass')]
        assert a['OR_positive']=='True'
        for field, value, tol in zip(('head_AC_Arms','bus_mVpp','branch_max_A'),values,(.00051,.0051,.0051)):
            close(a[field],value,tol)
    for mode, target in [('free',5.4149),('slots',4.5509),('stride',4.7664)]:
        a, = load('checks/Recovery',case='C',lag_ms=25,mode=mode)
        close(a['max_A'], target, .0001)
    print('Verified 25 rosters, 19 sampled operating points, 60,480 loss trials and key switching results.')

if __name__ == '__main__':
    main()
