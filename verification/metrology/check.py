"""Replay the #44 metrology package. Uses the native export, never live IO."""
import argparse
import csv
import io
import sys
from pathlib import Path
from collections import Counter
import numpy as np
import peer, materials, response, burden, space
import write
from circuit import EL, PROJ, KELVIN, G

ROOT=Path(__file__).resolve().parent


def pins():
    expected={}
    for r in peer.data('../electronics/distribution/SharedStation/SensePins.csv'):
        if r['Sheet'] not in ('SensePeak','SenseHalt'):
            continue
        for term in r['Pin_order'].split():
            n,v=term.split('=')
            expected[r['Ref']+'.'+n]=(r['Sheet']+'.kicad_sch',v,'0')
    def compare(actual):
        assert actual==expected
    observed={}
    for r in peer.original_rows('distribution/Pins.csv'):
        if r['project']=='SharedStation' and r['sheet'] in ('SensePeak.kicad_sch','SenseHalt.kicad_sch'):
            key=r['ref']+'.'+r['pin']
            assert key not in observed
            observed[key]=(r['sheet'],'NC' if '+no_connect' in r['kind'] else r['net'],r['dnp'])
    compare(observed)
    assert len(observed)==317
    for key,(page,node,dnp) in observed.items():
        for bad in ('/HV_LOCAL','NC' if node!='NC' else '/STN_RET_HIGH_CURRENT'):
            try:
                compare(observed | {key:(page,bad,dnp)})
            except AssertionError:
                pass
            else:
                raise AssertionError((key,bad))
    w=materials.station()
    def wire(s):
        assert len({w[n] for n in s.split()})==1,s
    for s in ('J101.1 Q9673.1','Q9673.5 R9670.1','R9670.3 F9673.1 Q9674.5',
              'Q9674.1 F9671.1 X9630.1','F9671.2 Q9671.1','Q9671.5 Q9672.5',
              'Q9672.1 J9671.1','J9671.2 R9672.1 Q9675.1','R9672.3 J101.2 X9630.2',
              'X9630.5 K8101.1','K8101.2 K90008.1','K90008.2 R8400.1','R8400.3 X9631.1',
              'X9631.4 K401.1 K402.1','R414.2 K402.2 JP401.1','JP401.2 C551.1 Q561.5',
              'Q562.5 D501.1 R501.1','R501.4 R591.1 R592.1 U98001.1 U98083.1',
              'R501.2 R98050.1','R501.3 R98054.1','R98050.2 X98050.1 X98051.1 R98051.1',
              'R98054.2 X98050.2 X98051.2 R98055.1','R98051.2 D98051.3 R98060.1',
              'R98055.2 D98052.3 R98061.1','R98060.2 U98005.3','R98061.2 U98005.2',
              'D504.2 R502.1','R502.3 D90008.1 Q90007.2','Q98000.2 U98083.5 X99300.3',
              'U98083.6 U98110.3 U98112.3 U98120.3 U98122.3',
              'U98083.7 U98110.1 U98112.1 U98120.1 U98122.1'):
        wire(s)
    assert w['Q98000.2']==G
    for j in (0,1):
        pair=98010+20*j
        wire(f'R{591+j}.2 R{572+100*j}.1 X{99210+10*j}.2 R{pair}.1')
        wire(f'R{591+j}.3 R{571+100*j}.1 X{99210+10*j}.1 R{pair+4}.1')
        wire(f'R{pair+1}.2 U98004.{3+4*j}')
        wire(f'R{pair+5}.2 U98004.{2+6*j}')
        k=98110+10*j
        wire(f'U{k}.4 U{k+1}.6')
        wire(f'U{k+1}.5 U{k+2}.6')
        wire(f'U{k+2}.4 R{99301+j}.1 X99300.{1+j} U99009.{1+j} U99109.{1+j}')
    for j in range(3):
        k=98010+20*j
        u=('U98004.1','U98004.9','U98005.1')[j]
        wire(f'{u} U{k}.4 U{k+1}.3')
        wire(f'U{k}.3 R{k+8}.2 R{k+9}.1')
        wire(f'U{k+1}.4 R98008.2 R98009.1')
        for h in (0,1):
            wire(f'U{k+h}.1 U{98080+h}.{(1,3,6)[j]}')
    assert Counter(r['Board'] for r in peer.data('../electronics/distribution/Assembly/SenseDelta.csv')
                   if r['Action']=='ADD' and r['Sheet'] in ('SensePeak','SenseHalt'))=={'Power':100,'Control':2}
    print('317 native terminals. 634 corruptions rejected. Both polarities reach both B1 receivers.')


def reports():
    yield 'Peer','issue case quantity value limit',peer.witness()
    yield 'Paths','ref MPN kit land test_A Fp Fp_net Fn Fn_net Kp Kp_net Kn Kn_net expected_mV plus_path minus_path branch',materials.paths()
    yield 'Contributions','branch sign post R9670 R9672 R8400 R501 R591 R592 R502 direction',materials.branches()
    yield 'Balances','case post_A R9670_A R9672_A R8400_A R501_A R591_A R592_A R502_A double_count_A error_A screen',materials.vectors()
    yield 'Rating','ref T_C location life_pct ppm_per_K trial A low_mohm high_mohm drop_mV hot_W max_W max_A screen',materials.shunts()
    yield 'Mounted','ref ambient_C A W max_terminal_C max_terminal_to_ambient_K_W trial_K_W trial_terminal_C screen',materials.mounted()
    yield 'Pulse','ref case A width_us A2s peak_W mJ evidence disposition',materials.pulses()
    yield 'Transfer','ref IC MPN T_C A center_V V_per_A ideal_V additive_A fractional total_A screen',materials.measurements()
    yield 'Mean','ref delta_K thermal_A offset_ratio_ADC_A alias_A age_A pending_A error_A limit_A screen',materials.mean()
    yield 'Leads','ref ESL_nH slope_A_us error_mV error_A cancel_ns lead_ohm V one_arm_W screen',materials.restraints()
    yield 'DC','path temp_C cause ideal_A delta_A early_A late_A screen',response.raw()
    yield 'Threshold','path mismatch_ns term allocation_A ideal_A min_A max_with_OD_A end_A limit_A screen',response.selected()
    yield 'Dynamic','path network sign slope_A_us loop_nH effective_pF ESL_nH op_MHz input_pF feedback_pF guard_pF damping_per_ns group_ns static_A OD_A physical_A ramp_to_OD_ns sensed_lag_ns receiver_ns gate_ns arrest_A screen',response.dynamics()
    yield 'Faults','ref failure receiver risk residue action',response.trouble()
    yield 'Loads','domain load mA basis available_mA margin_mA',burden.draw()
    yield 'Bias','V ambient_C R_tol_pct min_mA max_mA worst_W dropout_room_V LM317_W junction_C R98000_W screen',burden.bias()
    yield 'Pilot','B1 loading V old_mA switch leakage_uA total_mA room_uA floor_mV total_s screen',burden.pilot()
    yield 'Capacity','case method pack open_V hot_mohm request_A peak_A mean_bound_A loaded_V monitor_W path_W SYS12_W prior_to_final_IO_margin_W screen',burden.combined()
    yield 'Protection','case V source_mohm ambient_C arm_ohm bolted_A arm_W thermal_limit_W interrupt_A nominal_melt_us screen',burden.links()
    yield 'Placement','board layer ref package trial_x_mm trial_y_mm',space.lots()
    yield 'Area','board through added_sites extra_mm2 rectangles_mm2 total_faces_mm2 percent scope',space.area()
    yield 'Pressure','board obstacles layer count requested_mm2 gridded_mm2 residual_mm2 count_by_area shortage disposition',space.occupancy()
    yield 'Near','board ref x_mm y_mm radius_mm top_mm2 bottom_mm2 disposition',space.proximity()
    yield 'Price','group kits MPN per_station total_needed priced_order excess USD_unit USD_fit USD_order USD_kit disposition',burden.prices()


def exercise(result):
    for section,positive in [('phase',14.2),('sum',15.74)]:
        rows=[r for r in result['Dynamic'] if r[0]==section]
        assert any(r[-1]=='late' and r[-4]>80 for r in rows)
        assert any(r[-1]=='early_slew' for r in rows)
        selected=[r for r in rows if r[1] in ('nominal','selected_lag','selected_lead')]
        assert len(selected)==6 and max(r[-4] for r in selected)<=80
        for r in result['Threshold']:
            if r[0]==section and r[2]=='sum' and r[1]<=6:
                assert r[6]<=positive and r[7]<=r[8] and r[9]=='screen_required'
    assert any(r[0]=='sum_gain10' and r[1]=='nominal' and r[-4]>80 for r in result['Dynamic'])
    assert len(result['Faults'])==80 and len(result['Paths'])==14
    assert sum(1 for r in result['Placement'] if r[1]=='M1')==102
    assert sum(1 for r in result['Placement'] if r[1]=='B1')==214
    for m,(key,*_) in materials.WSK.items():
        pts=list(materials.pads(m))
        assert len(pts)==4 and pts[1][1]<pts[0][1]<0 and pts[3][1]>pts[2][1]>0
        assert abs(pts[1][2]-pts[0][2]-(.51+(pts[0][4]+pts[1][4])/2))<1e-9
        assert max(abs(x)+w*.5 for _,x,y,w,h in pts)<=4.4
    assert any(r[-1]=='reject' for r in result['Pilot'])
    assert any(r[-1]=='reject' and r[0]=='stronger_U405' for r in result['Capacity'])


def fmt(x):
    if isinstance(x,(float,np.floating)):
        assert np.isfinite(x)
        return f'{float(x):.9f}'.rstrip('0').rstrip('.')
    return x


def run(write_files):
    if not __debug__:
        raise SystemExit('Use Python with assertions')
    for row in peer.data('metrology/Sources.csv'):
        assert row['URL'].startswith('https://') and len(row['SHA256'])==64
    write.run(False)
    pins()
    materials.distributed()
    result={}
    for title,cols,rows in reports():
        entries=result[title]=list(rows)
        f=io.StringIO()
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split()+['authorized_J','status'])
        assert entries
        for row in entries:
            assert len(cols.split())==len(row),(title,row)
            w.writerow([fmt(v) for v in row]+[0,'HOLD'])
        path=ROOT/(title+'.csv')
        if write_files:
            path.write_bytes(f.getvalue().encode())
        else:
            assert path.read_bytes()==f.getvalue().encode(),title
    exercise(result)
    print(f'{len(result)} tables, {sum(map(len,result.values()))} rows. No energized acceptance. HOLD.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    opts=parser.add_mutually_exclusive_group(required=True)
    opts.add_argument('--write',action='store_true')
    opts.add_argument('--check',action='store_true')
    run(parser.parse_args().write)
