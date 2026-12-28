#!/usr/bin/env python3
"""Offline B6 replay. Never writes firmware, hardware or artifacts outside this folder."""
import argparse
import csv
import io
import os
import sys
from tempfile import TemporaryDirectory
from time import monotonic

os.environ['OPENBLAS_NUM_THREADS']='1'
sys.dont_write_bytecode=True
import numpy as np
from model import HERE, Engine, TRIAL
import authority
import bounds
import loops
import plots
import spectrum
import vectors

def csv_text(rows):
    rows=list(rows)
    assert rows and all(list(r)==list(rows[0]) for r in rows)
    def cell(x):
        if isinstance(x,(float,np.floating)):
            assert np.isfinite(x)
            return f'{x:.6f}' if abs(x)>=5.e-7 else '0.000000'
        return str(x)
    data=io.StringIO()
    out=csv.writer(data,lineterminator='\n')
    out.writerow([*rows[0],'clearance'])
    for row in rows:
        out.writerow([*map(cell,row.values()),'HOLD'])
    return data.getvalue()

def trace(series):
    for case in ('S03 leader','S03 leader shed','stale observation shed','upper stalled shed',
                 'late S03 vote shed','veto before compare shed'):
        xs=series[case]
        for t,v,pin,hv,post,feed,legs,pilot,leader in zip(*xs):
            j=round(t*1000)
            if j>4000: break
            if j%100 and not (0<=j<=160 or 1940<=j<=1990 or 3310<=j<=3360):
                continue
            yield dict(case=case,relative_us=j,bank_V=v,NTS_V=pin if 'shed' not in case else '',
                       HV_max_V=hv,raw_sum_A=post,SUM_A=feed,winding_sum_A=legs,
                       S02_ticks=pilot,S03_ticks=leader)

def loop_set(engine):
    rows=[]; curves={}
    for case,c,extra in loops.cases():
        row,curves[case]=loops.loop(engine,c,extra)
        if case=='trial':
            smaller,_=loops.loop(engine,c,extra,eps=5.e-6)
            assert abs(smaller['pm']-row['pm'])<.02 and abs(smaller['gm']-row['gm'])<.01
        if case in ('unstable gain','held age challenge'):
            assert row['rho']>1 and row['rotating']>1 and row['gm']<0 and row['pm']<0
        if case.startswith('trial') and case!='trial aggressive':
            assert row['rho']<1 and row['rotating']<1 and row['pm']>50 and row['gm']>10
            assert row['ticks']<c.limit
        rows.append(dict(case=case,shunt_mOhm=5*c.sense,C_mF=c.cap/1000.,
                    max_ticks=c.limit,age_us=c.sample,epoch_us=c.epoch,kp=c.kp,ki=c.ki,
                    equilibrium_in_range=int(row['ticks']<=c.limit),**row))
    return rows,curves

def checks(data):
    named=lambda key:{r['case']:r for r in data[key]}
    load=named('Power')
    assert load['candidate']['headroom_DC_W']>10
    assert load['B7 adverse']['headroom_DC_W']>7
    for case in ('mixed low','B2 + B3','N4 cold','untrimmed','efficiency','one weak'):
        assert load[case]['headroom_DC_W']<0
    assert load['B1 640']['branch_trip_room_A']<0 and load['hot holder']['holder_room_A']<0
    assert load['candidate']['SUM_room_A']<0 and load['candidate']['LOAD_rms_A']<13.5
    arms=data['Bank']
    assert arms[-2]['hot_K501_A']>6 and arms[-1]['hot_K501_A']<4
    assert arms[-1]['total_dark_mA']<30 and arms[-1]['loss_J']>31
    g=data['Guard']
    assert g[0]['SUM_room_A']<0 and g[3]['early_room_A']<0
    assert g[5]['early_room_A']>0 and g[5]['SUM_room_A']>0
    assert g[-1]['SUM_room_A']>0 and g[-1]['no_C_room_A']>0
    rows=named('Duty')
    trial=rows['trial']
    assert trial['pin_min_V']>45 and trial['min_post_V']>=25.9
    assert abs(trial['pin_min_V']-rows['trial at 2 us']['pin_min_V'])<.01
    assert abs(trial['leg_rms_A']-rows['trial at 2 us']['leg_rms_A'])<.05
    assert trial['BR_pk_A']<7.33 and trial['leg_pk_A']<15.9 and trial['raw_pk_A']<12
    assert trial['LOAD_rms_A']<13.5 and trial['ticks_pp']<rows['no FIR']['ticks_pp']
    assert rows['weak S01']['min_post_V']<25.9 and rows['88 percent']['settled_bank_V']<46
    for name in ('B5 rise','B5 rise high storage','16 ticks trial bank','no LOAD','saturated','four B5','input filter'):
        assert rows[name]['stop_us']!=''
    assert rows['windup transient']['post_shed_V']>rows['curtailment transient']['post_shed_V']+.8
    steps=named('Pickup')
    for key in ('trial','trial lower','trial upper','short no buffer','70 mOhm','B7 adverse'):
        assert steps[key]['min_pin_V']>45
    for key in ('no input buffer','no buffer lower','one held no C','no buffer and 70'):
        assert 41<steps[key]['min_pin_V']<45
    assert 0<steps['no input buffer']['below_alarm']<320
    assert steps['B5 old']['below_stop']>0 and steps['128 ticks']['below_alarm']>0
    faults={ (r['fault'],r['reject']):r for r in data['Loss'] }
    for r in data['Loss']:
        assert r['latched_cut'] and r['post_vote_rise']==(300 if r['fault']=='late S03 vote' else 0)
        assert r['last_winding_us']<=r['hold_us']+20
    for name in ('S01','S02 pilot','S03 leader','clock loss','stale observation'):
        assert faults[name,0]['earliest_41_us']>faults[name,0]['last_winding_us']
        assert faults[name,1]['HV_pk_V']<51
    assert faults['slow mechanical only',1]['HV_pk_V']>55
    assert faults['no buffer all lost',0]['earliest_41_us']<faults['all lost',0]['earliest_41_us']
    r=data['Reject']
    assert r[2]['earliest_OVPA_room_us']>0 and r[5]['earliest_OVPA_room_us']<0
    assert r[4]['earliest_OVPA_room_us']>0 and r[-7]['earliest_OVPA_room_us']<0
    assert all(r['export_AC_A']<.25 for r in data['Ripple'] if r['profile']=='trial')
    assert data['Inner'][2]['pm_deg']<35 and data['Inner'][4]['pm_deg']>50
    assert data['Inner'][-1]['pm_deg']<0
    assert steps['B7 held low']['min_pin_V']<45 and steps['one held low']['min_pin_V']>45
    assert data['Escape'][0]['room_us']>0 and all(r['room_us']<0 for r in data['Escape'][1:])
    assert data['Collector'][0]['room_A']<0 and data['Collector'][1]['room_A']>0

def run(tmp):
    bounds.bind()
    engine=Engine(tmp)
    data=dict(Power=list(bounds.static()),Budgets=list(bounds.dynamic_limits()),
              Bank=list(bounds.bank_launch()),Inner=list(spectrum.ccm()))
    data['Impedance'],zi=spectrum.impedance()
    data['Outer'],ll=loop_set(engine)
    print('Plant Jacobians, controller and impedance cases complete.',flush=True)
    data['FirstPulse']=vectors.launches(engine)
    data['Duty'],dt=vectors.duty(engine)
    data['Guard']=list(bounds.guard(data['Duty']))
    data['Loss'],ls=vectors.loss(engine,True)
    data['Trace']=list(trace(ls))
    print('First pulses, pickup, curtailment and veto runs complete.',flush=True)
    data['Handoff'],flight=authority.flight(engine,tmp)
    assert np.min(flight['pin'][11498:])>45
    data['Transfer']=list(authority.denied(engine))
    print('11,900 appointments and the two recipient builds complete.',flush=True)
    base,_=spectrum.ripple(False)
    new,rf=spectrum.ripple(True)
    data['Ripple']=base+new
    data['Reject']=list(bounds.rejection(new))
    data['Escape']=list(bounds.escape(new))
    data['Collector']=list(bounds.collector())
    print('Running angle and appointment sweeps.',flush=True)
    data['Pickup']=vectors.transitions(engine,True)
    checks(data)
    results={k+'.csv':csv_text(r) for k,r in data.items()}
    results.update({'Frequency.svg':plots.frequency(ll,zi,rf),'Transients.svg':plots.time(dt,ls)})
    return results

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args=parser.parse_args()
    if not __debug__: parser.error('Assertions are mandatory.')
    t=monotonic()
    with TemporaryDirectory() as tmp:
        result=run(tmp)
    changed=[]
    for name,value in result.items():
        file=HERE/name
        if args.write:
            file.write_bytes(value.encode())
        elif not file.is_file() or file.read_bytes()!=value.encode():
            changed.append(name)
    if changed: raise SystemExit('Review changed data in '+', '.join(changed))
    print(f'B6 offline regressions passed in {monotonic()-t:.1f} s. {len(result)} artifacts. HOLD.')

if __name__=='__main__': main()
