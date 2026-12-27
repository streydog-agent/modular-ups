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
            assert points[order+'_standard']['screen']=='conducting_only'
            assert points[order+'_slow_dock']['screen']=='refuse'
        assert points['rapid']['screen']==points['late_gate']['screen']=='refuse'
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
    assert any(q['case']=='R580_open' and q['screen']=='refuse' for q in data['LocalWave.csv'])
    dumps={(r['trial'],r['step_ns']):r for r in data['Absorber.csv'] if
           r['topology']=='open_plus_G' and r['crest_A']==30. and r['onset_us']==1.}
    assert dumps['stock',2.]['screen']=='waveform_only'
    assert dumps['open',2.]['screen']==dumps['both_1R5',2.]['screen']=='refuse'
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
