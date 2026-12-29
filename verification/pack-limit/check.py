"""Offline K1 circuit and adverse replay. No hardware access."""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from math import isfinite
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'metrology'))
import write
import materials
import station, limits as m, timing

COST=(31,49,996)


def build(avr):
    with TemporaryDirectory() as where:
        root=Path(where)
        flags=['-Wall','-Wextra','-Werror','-std=c11']
        subprocess.run(['cc',*flags,'-O2','guard.c','host.c','-lm','-o',root/'test'],cwd=HERE,check=True)
        result=subprocess.check_output([root/'test'])
        assert result.count(b'latched')==53 and result.count(b'model_only')==5
        if avr:
            file=root/'timing.elf'
            subprocess.run(['avr-gcc','-mmcu=attiny1627',*flags,'-Os','capture.c','edge.S','guard.c','-o',file],
                           cwd=HERE,check=True)
            txt=subprocess.check_output(['avr-objdump','-d',file],text=True)
            counts=tuple(timing.costs(txt))
            assert counts==COST,(counts,COST)
            print(subprocess.check_output(['avr-size',file],text=True).strip())
            print('Service / publication / policy',counts,'clocks before interrupt, conversion and IO costs.')
        return result


def reports():
    bounds=list(m.pwm())
    yield 'Connections','register signal pins disposition',station.connections()
    yield 'Programs','profile raw cap_A command_A main_A other_A top_ohm bottom_ohm backup_A target_A CCR2 duty average_A ideal_SET_V quantization_A disposition',m.programs()
    yield 'Trim','target_A raw_CCR2 measured_offset_A corrected_word low high corrected_A residual_A disposition',m.trims()
    yield 'Reductions','profile lower_cap_A ideal_top_ohm minimum_ohm backup_A max_command_A end_A disposition',m.select()
    yield 'Ripple','profile C_nF R_ohm Hz delay_cycles low_A high_A readback_lag_A early_A late_with_OD_A main_A room_A disposition',bounds
    yield 'Errors','profile path T_C case ideal_A ppm_K temperature_A gain_A reference_A comparator_A pickup_A network_A layout_A total_A allocation_A disposition',m.errors()
    yield 'Heating','T_C A life ppm_K hot_mohm W allowed_W thermal_A delta_vs_50ppm_A K_for_16mA disposition',m.thermal()
    yield 'Compensation','profile span_K ppm_K error_A nontrip_limit_A selected_A remain_A loss_A disposition',m.compensation(bounds)
    yield 'Pickup','profile case sensed_mean_A excursion_A bypass_A total_A early_A late_plus_OD_A final_A cap_A room_A disposition',m.pickup()
    yield 'Arrest','profile slope_A_us delay_us late_plus_OD_A end_A cap_A max_slope_A_us disposition',m.arrest()
    yield 'Filtered','profile RC_us slope_A_us late_A crossing_us after_12us_A cap_A disposition',m.slew(bounds)
    yield 'Aggregate','profile case total_A early_A late_A delay_us slope_A_us final_A cap_A contract disposition',m.aggregate()
    yield 'Overlap','case module post_V efficiency secondary_W starter_A demand_A main_A total_A early_room_A T4 disposition',m.startup()
    yield 'References','profile primary_scale backup_scale VDD_scale programmed_A hard_A ADC_ratio_pass supply_pass disposition',m.references()
    yield 'Injection','profile datum_V RC_ms post_V test_ohm forced_limit_V forced_average_V trip_ms recovery_ms disposition',m.injection()
    yield 'Capture','profile case CPU_MHz Hz skew_ns both_pass phases disposition',timing.capture()
    yield 'Execution','CPU_MHz entry_clocks ADC_clocks move_clocks frame_clocks ordinary publish interrupts policy residual_clocks disposition',timing.schedule(COST)
    yield 'Latency','case initial_us evaluate_us drop_VALID_us plus_10us_cut_us rise_at_15mA_us_A basis',timing.deadline()
    yield 'Watchdog','effective_nF kOhm factor service_us width_us disposition',timing.watchdog()
    yield 'Price','group kits MPN per_station required ordered extra each_USD fitted_USD ordered_USD per_kit_USD disposition',station.prices()
    yield 'Sites','ref package width depth mm2 prior seat_width seat_depth seat_height disposition',station.seats()
    yield 'Area','scope unplaced extra_mm2 cumulative_mm2 two_sides_mm2 percent pre_K1_free_mm2 remaining_mm2 disposition',station.fit()
    yield 'Draw','item V3V3_mA basis group',station.supply()
    yield 'Reserve','case method burden station_mA station_W extra_SYS12_W SYS12_W demand_W reserve_W disposition',station.capacity()


def exercise(t):
    assert len(t['Connections'])==79 and len(t['Sites'])==77
    assert {r[10] for r in t['Programs'][1::3]}=={790,536,170,432}
    assert all(q[-2]>0 for q in t['Ripple'])
    assert all((q[-1]=='reject')==(q[3]!='screen') for q in t['Errors'])
    assert all(q[-1]=='conditional' for q in t['Injection'])
    assert {q[-1] for q in t['References']}=={'common_blind','needs_supply','nominal','reject'}
    assert {'conditional','S4_can_trip','missing_key','nuisance'}<={q[-1] for q in t['Pickup']}
    assert any(q[-1]=='requires_fast_path' for q in t['Filtered'])
    assert all(q[-1]=='reject' for q in t['Overlap'] if q[0]=='wrong_run')
    assert not any(q[-1]=='conditional' for q in t['Aggregate'] if q[1]=='reference_fault')
    assert all(q[-1]=='reject' for q in t['Watchdog'] if q[3]>=1550.)
    assert any(q[-1]=='alias_needs_analog' for q in t['Capture'])
    assert {q[-1] for q in t['Capture'] if abs(q[4])<=5 and q[1]=='correct'}=={'accept'}
    assert any(q[-2]>0 for q in t['Execution'] if q[0]==9.5)
    assert all(q[-2]<0 for q in t['Reserve'] if q[0]=='unity' or q[:2]==('stronger_U405','M1_upper'))
    assert all(1<q[-2]<1.5 for q in t['Reserve'] if q[:2]==('stronger_U405','M1'))
    assert all(len(r['SHA256'])==64 and r['URL'].startswith('https://') for r in station.data('pack-limit/Sources.csv'))


def fmt(x):
    if isinstance(x,float):
        assert isfinite(x)
        return f'{x:.9f}'.rstrip('0').rstrip('.') or '0'
    return x


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    choice=ap.add_mutually_exclusive_group(required=True)
    choice.add_argument('--write',action='store_true')
    choice.add_argument('--check',action='store_true')
    ap.add_argument('--avr',action='store_true')
    args=ap.parse_args()
    if not __debug__: raise SystemExit('Assertions required')
    write.run(False)
    station.pins()
    materials.distributed()
    tables={}
    artifacts={'Host':build(args.avr)}
    for name,header,rows in reports():
        stream=io.StringIO()
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(header.split()+['authorized_J','status'])
        tables[name]=list(rows)
        for row in tables[name]:
            assert len(row)==len(header.split()),(name,row)
            writer.writerow([fmt(q) for q in row]+[0,'HOLD'])
        artifacts[name]=stream.getvalue().encode()
    exercise(tables)
    for name,body in artifacts.items():
        path=HERE/(name+'.csv')
        if args.write:
            path.write_bytes(body)
        else:
            assert path.read_bytes()==body,name
    print(f'{len(artifacts)} K1 replays, {sum(map(len,tables.values()))+58} rows. HOLD, zero J.')


if __name__=='__main__':
    main()
