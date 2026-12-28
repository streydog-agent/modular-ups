"""B7 offline study. Run with --check, or --write only for deliberate regeneration."""
import argparse
from collections import Counter
from dataclasses import replace
import csv
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

os.environ['OPENBLAS_NUM_THREADS']='1'
import model
import geometry
import electrical
import airflow
import draw

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def report(name,fields,rows):
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    cols=fields.split()
    writer.writerow(cols+['release'])
    data=list(rows)
    assert data
    for row in data:
        assert len(row)==len(cols),(name,len(row),len(cols),row)
        writer.writerow([f'{v:.6f}' if isinstance(v,float) else v for v in row]+['HOLD'])
    compare(name+'.csv',stream.getvalue())
    print(f'{name:20s} {len(data)}')


def compare(name,content):
    path=HERE/name
    if args.write:
        path.write_text(content,encoding='utf-8')
    if not path.exists() or path.read_bytes()!=content.encode():
        raise SystemExit(f'Regenerate or investigate {name}')


def coverage():
    sys.path.insert(0,str(ROOT/'mechanical/tools'))
    import station_catalog as cat
    old={r['Ref']:r for r in cat.historical('Parts')}
    new={r['Ref']:r for r in cat.records(cat.SS/'Parts.csv')}
    assignments={k:r['group'] for r in cat.records(cat.TAP/'Placement.csv')
                 if not r['group'].startswith('Head') for k in r['refs'].split()}
    assert assignments.keys()==old.keys()
    # A changed inventory must trigger a live review, even if the replay still passes.
    assert len(old)==169 and len(new)==181 and len(set(new)&set(old))==156
    rows=[]
    for k in sorted(old.keys()|new.keys()):
        a,b=old.get(k,{}),new.get(k,{})
        changed=' '.join(f for f in a if a[f]!=b.get(f))
        if a and b and not changed:
            continue
        category='retired' if not b else 'unplaced' if not a else 'changed'
        row=[category,k,assignments.get(k,''),changed if category=='changed' else '']
        for f in ('Candidate_MPN','Package','Units_per_station'):
            row.extend([a.get(f,''),b.get(f,'')])
        rows.append(row)
    assert Counter(r[0] for r in rows)==dict(retired=13,unplaced=25,changed=20)
    # A damaged historical input must not be interchangeable with the projection.
    fixture=cat.FIXTURE
    with TemporaryDirectory() as tmp:
        cat.FIXTURE=Path(tmp)
        (cat.FIXTURE/'Parts.csv').write_bytes((fixture/'Parts.csv').read_bytes()+b'\n')
        try:
            cat.historical('Parts')
        except AssertionError:
            pass
        else:
            raise AssertionError('Fixture integrity failure accepted')
        finally:
            cat.FIXTURE=fixture
    return rows


def negative(s):
    lead=s.cables[0]
    assert lead.radius>=lead.diameter*model.DRESS
    pinched=replace(lead,radius=40.)
    sample=model.Scene('pinch')
    sample.cables=[pinched]
    try:
        geometry.cable_rows(sample)
    except AssertionError as e:
        assert e.args[0][0]==lead.lead
    else:
        raise AssertionError('Pinched bend accepted')
    # Actual wound turn intrusion, independent of the stated radius.
    sample.cables=[replace(lead,path=[(x,y,147.5+(z-147.5)*.80) for x,y,z in lead.path])]
    try:
        geometry.cable_rows(sample)
    except AssertionError as e:
        assert e.args[0]==lead.lead
    else:
        raise AssertionError('Coils overlap')
    a=model.Box('short','a','shell',(0,0,0),(1,2,3))
    assert model.overlap(a,replace(a,xyz=(.999,0,0)))
    print('Rejected corrupt fixture, short bend, crushed turn and +1 µm collision')


def main():
    pack,live,fold=model.packed(),model.deployed(),model.folded()
    assert geometry.inventory(pack)==geometry.inventory(live)
    geometry.same_glands(pack,live)
    assert [(c.lead,c.length,c.diameter) for c in pack.cables]==[
            (c.lead,c.length,c.diameter) for c in live.cables]
    partitions=geometry.size_trials()
    stacks=geometry.stacks(pack,partitions)
    rows=airflow.rows()
    report('PlacementDelta','state ref old_location changed old_mpn new_mpn old_package new_package old_qty new_qty',coverage())
    report('Gauges','pose module item family x_mm y_mm z_mm dx_mm dy_mm dz_mm',
           ([s.name,b.group,b.name,b.kind,*b.xyz,*b.size] for s in [pack,live,fold] for b in s.items))
    report('Harness','pose cable OD_mm length_mm chord_error_mm min_R_mm trial_R_mm from_xyz_mm to_xyz_mm object_room_mm other_lead_room_mm',
           [r for s in (pack,live,fold) for r in geometry.cable_rows(s)])
    negative(pack)
    report('Service','station action x0_local y0 z0 dx dy dz',geometry.access(live))
    report('Partitions','trial frontier rigid_L a b c external_a external_b external_c external_L arrangement_mm',partitions)
    report('Case','configuration X_mm Y_mm Z_mm litre room_L model decision',stacks)
    report('Bank','count candidate low_mF high_mF gauge_d_mm rows_mm row_room_mm width_mm housing_room_mm fuse_width_mm fuse_room_mm energy_66V_J',geometry.bank_rows())
    report('Boards','board area_mm2 small_parts_mm2 old_items old_boxes_mm2 extras_mm2 fraction room_mm2',geometry.boards())
    report('Pins','side connector pin Y_mm Z_mm net candidate',electrical.pin_rows())
    report('Battery','connector position from to candidate',electrical.battery_rows())
    report('Reduction','module count X Y Z target_X target_Y target_Z original_L target_L cut_L outside_each cannot_rotate requires_rework',geometry.reduced())
    report('Keys','pair entry rejections stop_margin_mm outcome',electrical.key_trials())
    report('Return','section state load_A load_drop_mV test_low_mV test_high_mV outcome',electrical.return_trials())
    report('Paths','case route rms_A copper_mohm parts_mohm total_mohm air_nH mV heat_W one_joint_W room_mohm',electrical.path_rows())
    report('Prospective','bank part fault volts ESR_mohm branch_mohm peak_A stored_J total_A2s source_A2s largest_fuse_A',electrical.prospective())
    report('CAN','N pitch_mm stub_mm joint_pF total_m total_pF room_pF static_ohm one_way_ns nominal_ns setup_ns hold_ns RUN_if_same_us',electrical.can_rows())
    report('Clock','N pitch_mm stub_mm end_ohm sweeps receiver_span_ns recrossings high_ns period_ns',electrical.clock_rows())
    report('Flow','model state loss_W actual_CFM local_CFM Pa Re exhaust_dK fin_dK local_dK max_in_C local_20_C local_25_C local_40_C result',rows)
    compare("Packed.svg",draw.packed(pack,stacks))
    compare("Deployed.svg",draw.deployed(live))
    compare("Interface.svg",draw.interface(model.station(),electrical.pin_rows()))
    print('B7 feasibility only. Case and proof failures retained. Engineering HOLD.')


if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write',action='store_true')
    mode.add_argument('--check',action='store_true')
    args=p.parse_args()
    main()
