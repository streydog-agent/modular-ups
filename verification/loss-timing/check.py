"""Offline reproduction of #51. No build, service or hardware output."""
import os
import sys
import argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'outer-loop'))
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
from bridge import Model
from records import verify
import links,reverse,events,visibility,timing,ring,local,clearance,absorber,overdrive


def validate(data):
    affected=[x for x in data['Removal.csv'] if '_S0' in x['case']]
    assert len(affected)==72 and sum(x['battery_only'] for x in affected)==36
    assert len(data['Starter.csv'])==len(data['Appointed.csv'])==50
    for name in ('Clearance','ClearDense'):
        if name+'.csv' not in data:
            continue
        points={r['case']:r for r in data[name+'.csv']}
        for order in ('ABC','AAA','CBA','CCC'):
            assert points[order+'_standard']['low_tee_V']>points[order+'_slow_dock']['low_tee_V']
        assert abs(points['rapid']['low_tee_V']-41.799)<.002
        assert abs(points['late_gate']['last_D503_us']-35.535)<.01
        assert abs(points['coarse']['low_tee_V']-points['fine']['low_tee_V'])<.002
    for name in ('Loss','LossDense'):
        if name+'.csv' not in data:
            continue
        sample={q['case']:q for q in data[name+'.csv'] if q['stop_us']==150}
        assert sample['selected']['hard_stop_us']>150.>sample['phase_trial']['hard_stop_us']
        assert sample['selected_stale']['hard_stop_us']<150.
    margins={q['trial']:q for q in data['Overdrive.csv'] if
             q['C_mF']==39. and q['rise_A']==21.9}
    assert margins['calibrated']['screen']=='scalar_only'
    assert margins['first_pair']['screen']==margins['changed_only']['screen']=='refuse'
    tests={q['case']:q for q in data['Trunk.csv']}
    assert tests['brisk_10_22_20']['screen']=='linear_only'
    assert tests['trough_dock_1_0']['screen']==tests['rupture_3_1']['screen']=='refuse'
    assert min(q['first_negative_cell_us'] for q in data['Backfeed.csv']
           if q['pair'].startswith('G_') and q['cable_uH']>=.83 and q['first_negative_cell_us']!='')>8.
    assert abs(max(q['peak_HV_V'] for q in data['LocalWave.csv'] if q['case']=='R580_open')-129.135)<.001
    for q in data['Local.csv']:
        assert abs(.5*q['cap_uF']*(q['energy_only_V']**2-q['trip_V']**2)-1e3*q['need_mJ'])<1e-6
    dumps={(r['trial'],r['step_ns']):r for r in data['Absorber.csv'] if
           r['topology']=='open_plus_G' and r['crest_A']==30. and r['onset_us']==1.}
    assert abs(dumps['stock',2.]['peak_V']-52.050064)<.00001
    assert abs(dumps['open',2.]['peak_V']-52.460325)<.00001
    assert abs(dumps['both_1R5',2.]['min_while_freewheel_V']-38.728830)<.00001
    assert abs(dumps['stock',2.]['peak_V']-dumps['stock',1.]['peak_V'])<.005
    assert all(q['flag']=='below_nominal' for q in data['Links.csv'] if
               q['case']=='old_retire' and q['start_V']==24.)
    assert any(q['cross_us']!='' and q['cross_us']>1000. for q in data['Visible.csv'])


def run():
    cli=argparse.ArgumentParser(description=__doc__)
    ops=cli.add_mutually_exclusive_group(required=True)
    ops.add_argument('--write',action='store_true',help='regenerate the selected tables')
    ops.add_argument('--check',action='store_true',help='compare the selected tables byte for byte')
    cli.add_argument('--grid',action='store_true',help='also recalculate the denser studies')
    args=cli.parse_args()
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    m=Model()
    data={}
    for module in (links,reverse,events,timing,local,ring,visibility,clearance,absorber,overdrive):
        print('Calculating',module.__name__,flush=True)
        if module==visibility:
            data.update(visibility.observed(m))
        elif module in (links,local,ring,absorber,overdrive):
            data.update(module.reports())
        else:
            data.update(module.reports(m))
    if args.grid:
        print('Calculating denser fault sweep',flush=True)
        data.update(clearance.reports(m,True))
        data['LossDense.csv']=timing.trajectory(m,True)
        data['RejectDense.csv']=events.reject(m,True)[0]
    validate(data)
    verify(HERE,data,args.write)
    print('Offline fault study reproduced. HOLD, 0 J.')


if __name__=='__main__':
    run()
