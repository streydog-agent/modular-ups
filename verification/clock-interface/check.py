"""Regenerate and compare P40 evidence, read-only unless --write is given."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile

import interface
import line
from route import read, routes

HERE = Path(__file__).resolve().parent


def generate(work, host):
    if not host:
        subprocess.run([os.environ.get('KICAD_PYTHON','/usr/bin/python3'),'-B',HERE/'native.py',work],check=True)
    captured = HERE if host else work
    pin = interface.binding(read(captured/'Pads.csv'))
    paths, points, gallery, margin = routes()
    stub, length = interface.taps(pin)
    sizes = interface.lengths(paths, read(captured/'Traces.csv'), length)
    summary, detail = line.waves(work,sizes)
    def table(file, headings, data):
        fields = headings.split()
        with (work/(file+'.csv')).open('w') as out:
            rows = csv.writer(out,lineterminator='\n')
            rows.writerow([*fields,'status'])
            for row in data:
                assert len(row)==len(fields), (file,row)
                rows.writerow([*(round(x,6) if isinstance(x,float) else x for x in row),'HOLD'])
    table('Joints','joint x_mm y_mm z_mm net male_B female_A from_pin to_pin',interface.physical(pin))
    table('Clearance','cup group nearest projected_mm residual_mm',interface.clearance())
    table('Fit','test unit margin trial_inside',interface.fit())
    table('Crossed','positions joint permutations_bad pair_seen_by_P40 dc_invisible_wrong_tail live_poles method',interface.swapped())
    table('Bends','terminal net vertex x_mm y_mm z_mm radius_mm',points)
    table('Stamps','terminal net length_mm resistance_hot_mOhm nearest residual_mm pair_lower_mm',
          ([*r,margin] for r in gallery))
    table('Stubs','net layer x0_mm y0_mm x1_mm y1_mm width_mm',stub)
    table('Copper','net nearest pad_residual_mm pair_residual_mm',interface.artwork(pin,stub))
    table('Links','net tx_mm near_end_mm through_mm tap_bound_mm far_end_mm first_mm repeat_mm last_mm',sizes)
    table('Waves','positions scope case probes recross raw_over_15 worst_ns mismatch_ns rounding_ns '
          'trial_ns margin_ns relative_ns gap_ns min_slope_V_ns peak_V',summary)
    table('Refined','case scale positions z_ohm tap_pF source_ohm far_ohm speed_mm_ns tr_ns tick_ns '
          'dc_V peak_V first_ns last_ns span_ns slope_V_ns end_error_V recross fine_ns change_ns fine_recross',detail)
    table('Bias','positions scope load_mA limit_min_mA limit_max_mA Cmax_uF CC_ms first_ohm pitch_ohm '
          'harness_mV far_V SYS5_W spare_W',line.bias(paths))
    table('Limits','case unit used allowed margin',line.limits())
    table('Counter','head AB_swap first_rise_at fall_at next_at first_RX_rise_ns high_10ns accept',line.divider())
    table('Return','positions P2_break head_bond extra_bonds export_each_A intact_P2_to_head_A '
          'bypass head_ret_tied stop',line.returns())
    print(f'P40 · {len(summary)*36} edges, {len(detail)} refinements, {margin:.3f} mm stamp separation')
    for row in summary:
        if row[2]=='target':
            print(f'  {row[0]:2d} positions · {row[9]:.3f} ns / 15 ns trial · {row[12]:.3f} ns gap · {row[1]}')


def main():
    if not __debug__:
        raise SystemExit('assertions required')
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--host', action='store_true', help='use saved captures, omit KiCad')
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        generate(work,args.host)
        for path in sorted(work.glob('*.csv')):
            saved = HERE/path.name
            if args.write:
                saved.write_bytes(path.read_bytes())
            elif saved.read_bytes()!=path.read_bytes():
                raise SystemExit('P40 stale '+str(saved))
    print('HOLD · no installed transfer function, timing closure or run permission')


if __name__ == '__main__':
    main()
