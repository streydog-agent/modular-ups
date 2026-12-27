"""Offline replay of B1 and the conditional no-dump alternatives."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'outer-loop'))
from records import row, verify

import alternatives
import bias
import commerce
import drive
import gates
import interlock


def solve():
    main = drive.events(False)
    alternate = alternatives.alternatives(True)
    assert len(main)==423 and len(alternate)==428
    sweeping = main+alternate
    series, points = drive.replay(tests=sweeping, traces_for_events=True)
    wave, passive = series[:len(main)], series[len(main):]
    # Purposefully include both misses and both edges of the gate drive
    # sweep. Compare integration grids without inferring a device rating.
    indices = [12,14,13,15,16,69,243,255,256,279,291,360,386,395,422,
               len(main)+21,len(main)+32,len(main)+41]
    fine,_ = drive.replay(True,[sweeping[i] for i in indices])
    old,_ = drive.replay(False,[sweeping[i] for i in indices],uniform=True)
    grid = []
    for j,i in enumerate(indices):
        a,b = series[i],fine[j]
        dp = b['peak_V']-a['peak_V']
        dmin = b['min_V']-a['min_V']
        assert abs(dp)<.020 and abs(dmin)<.020
        assert abs(b['RD_mJ']-a['RD_mJ'])<.05
        grid.append(row(main_case=i,fine_case=j,uniform_2ns_V=old[j]['peak_V'],
                        peak_V=a['peak_V'],fine_V=b['peak_V'],
                        delta_mV=dp*1.e3,min_delta_mV=dmin*1.e3,
                        RD_delta_mJ=b['RD_mJ']-a['RD_mJ'],
                        Q_peak_delta_W=b['Q_peak_W']-a['Q_peak_W'],
                        D_peak_delta_A=b['D_peak_A']-a['D_peak_A'],
                        end_V=a['end_V'],fine_end_V=b['end_V']))
    assert all(abs(q['fw_error_nJ'])<.10 and abs(q['error_nJ'])<1. for q in series+fine)
    assert len(points)==1161
    # Solver regressions in volts. The precision here checks reproducibility only.
    def compare(values, expected):
        assert len(values)==len(expected)
        assert all(abs(v-e)<.00001 for v,e in zip(values,expected))
    compare([wave[i]['peak_V'] for i in (15,16,17,31,69,243,275)],
            [52.051321,52.555496,52.840204,52.867465,52.952447,53.766846,56.470479])
    compare([wave[14]['flowing_min_V'],wave[14]['min_V']],[46.913883,45.422016])
    compare([old[6]['peak_V'],fine[6]['peak_V']],[52.048689,53.774300])
    compare([passive[i]['peak_V'] for i in (1,7,21,32,41)],
            [52.130088,53.053611,52.330716,52.829245,52.400953])
    assert all(r['min_V']<=r['end_V']<=r['peak_V'] for r in series+fine)
    assert 3.87<wave[15]['pack_tail_mJ']<3.89 and wave[15]['last10mA_us']<10.
    assert any(p['D_peak_A']>14. for p in wave if p['name']=='launch')
    assert any(p['last_A']>29. for p in wave)
    for j,stem in enumerate(('A1','A2','A3')):
        assert passive[j*20]['name']==stem
    for name,count,peak in (('installed',72,52.051321),('launch',32,53.909505),
                            ('asymmetric',36,53.921685)):
        group = [q for q in wave if q['name']==name]
        assert len(group)==count
        compare([max(q['peak_V'] for q in group)],[peak])
    assert {q['fall_ns'] for q in wave if q['name']=='installed'}=={50.,52.,197.,200.}
    return {'Events.csv':wave, 'Trace.csv':points, 'Alternatives.csv':passive,
            'Fine.csv':fine, 'Resolution.csv':grid}


def evaluate():
    reports = {**commerce.reports(),**gates.reports(),**bias.reports()}
    assert sum(s['screen']=='refuse' for s in reports['Pickup.csv'])==6
    assert all(s['screen']=='refuse' for s in reports['Drains.csv'] if s['case']=='open')
    for tag in ('B1','A2'):
        p = {r['case']:r for r in reports['Pilot.csv']
             if r['model']==tag and r['post_V']==29.2 and r['pilot']=='matched'}
        assert p['hot_FETs']['screen']=='refuse'
        assert p['tighter_G']['screen']=='RC_only'
        assert (p['screen']['screen']=='RC_only')==(tag=='B1')
    assert any(x['spare_after_W']<0. for x in reports['Impact.csv'])
    assert any(x['spare_after_W']>0. for x in reports['Impact.csv'])
    selected = [v['estimated_ns'] for v in reports['Miller.csv'] if v['case']=='selected'
                and 10.<=v['qgd_nC']<=21. and v['combined_sink_ohm']<=3.05]
    assert 51.<min(selected)<52. and 197.<max(selected)<198.
    assert any(v['screen']=='refuse' for v in reports['Drift.csv'])
    assert abs(sum(v['extra_kit_SYS12_W'] for v in reports['Overlap.csv'])-.78262)<1.e-4
    series = solve()
    contacts = interlock.reports(series['Events.csv'])
    assert sum(p['screen']=='missed_fast' for p in contacts['Pair.csv'])==3
    return {**reports, **series, **contacts}


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without the Python -O switch.')
    cli = ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args = cli.parse_args()
    reports = evaluate()
    verify(HERE,reports,args.write)
    print(f'{len(reports)} tables, {sum(map(len,reports.values()))} rows. HOLD, 0 J.')
