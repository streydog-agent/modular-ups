"""Offline RLC, current and voltage regression for the compact stage."""
import argparse
import csv
from dataclasses import replace
from itertools import product
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for name in ('analysis', 'outer-loop', 'magnetics'):
    sys.path.insert(0, str(HERE.parent/name))

from scipy.optimize import root
from measures import bands, breaches, component, limits, line
from junction import Layout, Stage, VF, peak, rms, solve, trace
from records import row, verify
import stage as triangle


def table(name):
    with (ROOT/name).open(newline='') as f:
        return list(csv.DictReader(f))


def bindings():
    p = {r['reference']: r for r in table('electronics/Parts.csv')}
    for k in [f'C{j}' for j in (*range(504,510),524)]:
        assert p[k]['pins'] == '1=/HV_LOCAL 2=/PGND' and p[k]['dnp'] == '0'
    assert p['C551']['pins'] == '1=BOOST_IN 2=PGND'
    assert p['C502']['pins'] == '1=/CAP_P 2=/PGND'
    assert p['C502']['value'] == 'APL90A821LH080'
    assert p['R580']['pins'].endswith(' 4=/CAP_P')
    assert p['R580']['value'] == 'WSK2512R0100DEA'
    for r in ('D503', 'D504'):
        assert p[r]['value'] == 'STPS30100ST'
    assert p['D503']['pins'] == '1=/LEG_H 2=/HV_LOCAL 3=/LEG_H'
    assert p['D504']['pins'] == '1=/HV_LOCAL 2=/OUT_AN 3=/HV_LOCAL'
    assert {x['member'] for x in table('mechanical/materials/reports/Damping.csv')
            if x['stock'] == 'GYC1K560MCW1GS'} == {'Boost1', 'Boost2', 'LocalC1', 'LocalC2'}
    copper = table('mechanical/reports/ReservoirCopper.csv')
    field = table('mechanical/reports/ReservoirField.csv')
    assert float(copper[2]['loop_mOhm']) < 3. and float(copper[3]['loop_mOhm']) > 5.
    assert 23. < min(float(x['loop_nH']) for x in field)
    assert max(float(x['loop_nH']) for x in field) < 32.


# Effective voltages bound pulse production independently of the absolute
# local voltage test. The second point in each pair challenges recovery.
H = Stage()
R = replace(H, vl=24.8, vh=48.)
C = replace(R, vl=29.1, total=9.858)
PILOT = replace(H, vl=23.25, vh=49., total=2.25)
L = Layout()
COLD = replace(L, characteristic='stress')
OFFSETS = (0., 3.33, 6.67)
SLOW = 99497.


def shifts(*s, delays=OFFSETS):
    return [replace(x, delay=d) for x, d in zip(s, delays)]


def cases():
    for name, point in (('A_sag', H), ('A_high', R), ('C_high', C), ('pilot', PILOT),
                        ('transfer', replace(PILOT, total=5.5)),
                        ('loss_L502', replace(H, total=H.total*.525, share=1.)),
                        ('loss_L501', replace(H, total=H.total*.475, share=0.)),
                        ('false_redistribute', replace(H, share=1.)),
                        ('L_sensitivity', replace(R, l1=9.6, bias=.8))):
        yield name, [point], L
    yield 'mixed', shifts(H, C, R), L
    yield 'crossing', shifts(replace(H, total=.01), R, C), L
    for characteristic in VF:
        yield 'D504_'+characteristic, shifts(R, R, R), replace(L, characteristic=characteristic)
    yield 'off_clock', shifts(R, R, R, delays=(0., 0., 0.)), COLD
    yield 'graded', shifts(R, C, R), replace(COLD, gyc='graded', ceramic='graded', links='unequal')
    yield 'aged_high_ESL', shifts(H, R, C), replace(COLD, input_L=50., output_L=25., bulk_L=85.)
    yield 'one_link', shifts(H, R, C), replace(COLD, links='single')
    yield 'common_open', shifts(H, R, C), replace(COLD, links='open')
    yield 'native_stores', shifts(H, R, C), replace(COLD, gyc='none', links='single')
    yield 'degraded', shifts(H, R, C), replace(COLD, gyc='mismatch', input_L=50.,
                                              output_L=25., ceramic='mismatch', links='unequal')
    yield 'single_G', shifts(H, R, C), replace(COLD, gyc='single')
    yield 'last_ceramic', shifts(H, R, C), replace(COLD, ceramic='last')


def detailed():
    reports = {k: [] for k in ('Operating.csv', 'Balance.csv', 'Members.csv',
                                'Bands.csv', 'Compare.csv', 'Traces.csv')}
    for name, stages, layout in cases():
        q = solve(stages, layout)
        metrics = limits(q, SLOW)
        reports['Operating.csv'].append(row(case=name, stations=len(stages), diode=layout.characteristic,
                                             **metrics, screen=breaches(metrics)))
        lf = line(layout)
        reports['Balance.csv'].append(row(case=name, iterations=q['steps'],
                                          HV_injected_W=q['injected'], head_DC_W=q['delivered'],
                                          mounted_out_W=sum(q['high_heat']), line_W=q['path_heat'],
                                          D504_W=sum(q['d504']), D503_external_W=sum(q['d503']),
                                          mounted_in_W=sum(q['low_heat']), input_error_uW=q['input_err']*1.e6,
                                          output_error_uW=q['output_err']*1.e6, KCL_uA=q['i_err']*1.e6,
                                          KVL_uV=q['v_err']*1.e6))
        for j, stage in enumerate(stages):
            dc = q['local_dc'][j]
            for k, p in q['parts'][j].items():
                bias = 0. if k.startswith('R') else stage.vl if k in ('C551','C552','C553') else dc
                reports['Members.csv'].append(component(name, j+1, p, SLOW, lf, bias))
                if j == 0 and name in ('A_sag','C_high','pilot','degraded','one_link','loss_L502'):
                    reports['Bands.csv'].extend(bands(name, j+1, p, SLOW))
            if not stage.bias:
                legs = [triangle.Leg(stage.vl, stage.vh, l, stage.total*share, phase, SLOW*.001)
                        for l, share, phase in ((stage.l1, stage.share, 0.),
                                                (stage.l2, 1.-stage.share, stage.skew/360.)) if share]
                w = triangle.wave(legs, True, c=557.6, esr=31.25)
                lp = q['parts'][j].get('C502')
                assert abs(w.avg-q['dc'][j]) < 1.e-8
                reports['Compare.csv'].append(row(case=name, slot=j+1, vl=stage.vl, vh=stage.vh,
                    mean_A=w.avg, raw_AC_A=w.ac, raw_Qpp_uC=w.qpp, raw_pp_V=w.vpp*.001,
                    rounded_AC_A=rms(q['high'][j]), fitted_C502_A=rms(lp.i) if lp else '',
                    installed_pp_V=np.ptp(trace(q['local'][j])), D504_min_A=q['di'][j].min(),
                    D504_max_A=q['di'][j].max(), D504_min_V=q['dv'][j].min(),
                    D504_max_V=q['dv'][j].max(), D504_off_fraction=np.mean(q['di'][j] == 0.),
                    D504_total_min_A=w.avg+trace(q['branch'][j]).min(), D504_W=q['d504'][j],
                    D503_W=q['d503'][j], HV_mean_V=dc))
        if name in ('C_high','crossing','degraded'):
            out = q['parts'][0]
            t = trace(np.stack([q['high'][0], q['branch'][0], q['local'][0],
                               out['C502'].i, out['C504'].i, out['C554'].i]))
            for n in range(0, len(t[0]), 8):
                reports['Traces.csv'].append(row(case=name, slot=1, us=n*1.e6/SLOW/len(t[0]),
                    D503_A=t[0,n]+q['dc'][0], branch_A=t[1,n]+q['dc'][0], D504_A=q['di'][0,n],
                    D504_V=q['dv'][0,n], HV_LOCAL_V=t[2,n]+q['local_dc'][0], C502_A=t[3,n],
                    C504_A=t[4,n], C554_A=t[5,n]))
    vals = {m['case']: m for m in reports['Operating.csv']}
    assert vals['native_stores']['post_A'] > .30
    assert vals['A_sag']['screen'] == 'arithmetic_only'
    crossing = next(r for r in reports['Compare.csv'] if r['case'] == 'crossing')
    assert crossing['D504_off_fraction'] > .01 and crossing['D504_min_V'] < 0.
    return reports


def variants():
    yield 'hot_Vf', L
    yield 'stress_Vf', COLD
    yield 'fresh', replace(COLD, bulk_C=820., bulk_R=7.5, gyc='fresh')
    yield 'upper_C', replace(COLD, bulk_C=1131.6, gyc='upper', ceramic='high', c524=.0138)
    yield 'graded', replace(COLD, ceramic='graded', gyc='graded', links='unequal')
    yield 'link_open', replace(COLD, links='single')
    yield 'joint_open', replace(COLD, links='open')
    yield 'without_G', replace(COLD, gyc='none', links='single')
    yield 'short_loop', replace(COLD, bulk_L=35., lead=500., pack=30., post=87., pitch=55.)
    yield 'long_loop', replace(COLD, bulk_L=85., branch=520., post=150., pitch=120.,
                               lead=1170., pack=105., bank=50., bank_C=58752.)
    yield 'route', replace(COLD, branch=450., post=150., pitch=120., lead=1170.)
    yield 'G_long', replace(COLD, input_L=50., output_L=25.)
    yield 'G_mix', replace(COLD, input_L=50., output_L=25., gyc='mismatch')
    yield 'G_single', replace(COLD, gyc='single')
    yield 'cold_R', replace(COLD, gyc='cold')
    yield 'DF_extension', replace(COLD, ceramic='loss')
    yield 'weak', replace(COLD, ceramic='weak', c524=.005)
    yield 'one_open', replace(COLD, ceramic='open_one')
    yield 'last_only', replace(COLD, ceramic='last')
    yield 'cer_mix', replace(COLD, ceramic='mismatch')


def drive(code, side):
    # Exercise opposite channel errors and both absolute station skews.
    a = 'HRC'
    if side:
        delays = (0., 3.08, 6.92)
        angles = (185., 175., 185.)
    else:
        delays = (0., 3.58, 6.42)
        angles = (175., 185., 175.)
    stages = []
    for j, ch in enumerate(code):
        base = (H, R, C)[a.index(ch)]
        mismatch = (side+j) % 2
        stages.append(replace(base, l2=11. if mismatch else 9.,
                              share=.475 if mismatch else .525,
                              delay=delays[j], skew=angles[j]))
    return stages


def sweep():
    envelope, witnesses, overlay = [], [], []
    for name, layout in variants():
        values = []
        for code, hz, side in product(('HHH','RRR','CCC','HRC','CRH','RCH'), (SLOW, 100508.), (0,1)):
            q = solve(drive(code, side), layout, hz)
            values.append((code, hz, side, limits(q, hz)))
        worst = {}
        for k in values[0][-1]:
            code, hz, side, m = max(values, key=lambda r: r[3][k])
            worst[k] = m[k]
            witnesses.append(row(case=name, metric=k, value=m[k], order=code, Hz=hz, side=side))
        envelope.append(row(case=name, trials=len(values), **worst, screen=breaches(worst)))
        for v in table('verification/outer-loop/Dense.csv'):
            if v['case'] not in ('G_ABC_nom', 'G_AAA_slow', 'G_CCC_fast'):
                continue
            f = lambda k: float(v[k])
            margins = dict(head_V=48.730-.100-f('maximum_V')-worst['head_abs_V'],
                           head_HF_V=.020-worst['head_abs_V'],
                           tap_pp_V=1.20-f('worst_pp_V')-worst['tap_pp_V'],
                           local_V=50.10-f('max_HV_V')-worst['local_abs_V'],
                           post_A=.30-f('RMS_post_A')-worst['post_A'],
                           post_rise_A=.60-f('rise_post_A')-worst['post_abs_A'],
                           export_A=.50-f('RMS_branch_A')-worst['branch_A'],
                           export_rise_A=1.-f('rise_branch_A')-worst['branch_abs_A'])
            overlay.append(row(case=name, plant=v['case'], **margins,
                               screen=' '.join(k for k,x in margins.items() if x < 0.) or 'arithmetic_only'))
    return {'Sweep.csv': envelope, 'Witness.csv': witnesses, 'Overlay.csv': overlay}


def resolution():
    rows = []
    for edge, point in product((10., 20., 50., 100.), (R, C)):
        base = None
        for bins in (4096, 2048, 1024, 512):
            if bins*edge < 20000:
                continue
            q = solve(shifts(point, point, point), COLD, bins=bins, edge_ns=edge)
            d = limits(q, SLOW)
            if base is None:
                base = d
            rows.append(row(VL=point.vl, edge_ns=edge, cells=2*bins+1,
                            dt_ns=1.e9/SLOW/(2*bins+1), highest_MHz=bins*SLOW*1.e-6,
                            HV_peak_V=d['local_high_V'], delta_V=d['local_high_V']-base['local_high_V'],
                            C502_A=d['C502_A'], delta_A=d['C502_A']-base['C502_A'],
                            X7R_A=d['X7R_out_A'], head_abs_V=d['head_abs_V'],
                            screen=breaches(d)))
    assert any(x['HV_peak_V'] > 50.10 and x['edge_ns'] == 10. for x in rows)
    assert all(abs(x['delta_V']) < .01 and abs(x['delta_A']) < .0001 for x in rows)
    return rows


def balanced():
    """At each winding plane close average V-I power into the D503 anodes."""
    for name, base in [('low', H), ('high', R), ('upper', C), ('handoff', PILOT)]:
        for head in (46.626, 48.10, 48.5774688, 48.69):
            for curve in ('hot', 'stress'):
                layout = replace(L, characteristic=curve)
                duty = [base] if name == 'handoff' else shifts(base, base, base)
                target = np.array([p.vl*p.total for p in duty])

                def get(v):
                    return solve([replace(g, vh=h) for g, h in zip(duty, v)], layout, head_dc=head)

                def mismatch(v):
                    q = get(v)
                    return target-q['local_power']-q['d503']

                result = root(mismatch, np.full(len(duty), head+1.4), tol=1.e-10)
                assert result.success and max(abs(result.fun)) < 1.e-7
                q = get(result.x)
                assert abs(sum(target)-q['injected']-sum(q['d503'])) < 1.e-6
                yield row(case=name, head_V=head, characteristic=curve, effective_VL=base.vl,
                          adjusted_VH_min=min(result.x), adjusted_VH_max=max(result.x),
                          winding_W=sum(target), D503_W=sum(q['d503']), into_local_W=q['injected'],
                          local_heat_W=sum(q['high_heat']), D504_W=sum(q['d504']),
                          copper_and_head_ESR_W=q['path_heat'], load_W=q['delivered'],
                          largest_residual_W=max(abs(result.fun)), branch_max_mean_A=max(q['dc']),
                          HV_peak_V=max(q['local_dc']+trace(q['local']).max(axis=1)),
                          head_abs_V=peak(q['head']), post_A=max(rms(q['post'])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true')
    group.add_argument('--write', action='store_true')
    args = parser.parse_args()
    bindings()
    reports = {**detailed(), **sweep(), 'Edges.csv': resolution(), 'Closed.csv': list(balanced())}
    verify(HERE, reports, args.write)
    print('HOLD | No switching, current, temperature or service-life qualification')


if __name__ == '__main__':
    main()
