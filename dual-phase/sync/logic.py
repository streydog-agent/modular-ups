"""Exercise DP1 core and replay all inherited discrete interlock incidents."""
from collections import Counter
import csv
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RTL = HERE/'dp1.v'


def bench(work,top,source):
    opt = ['-B'+os.environ['IVL_PATH']] if os.environ.get('IVL_PATH') else []
    subprocess.run(['iverilog',*opt,'-Wall','-g2012','-s',top,'-o',top,RTL,source],check=True,cwd=work)
    run = subprocess.run(['vvp',top],text=True,stdout=subprocess.PIPE,cwd=work)
    if run.returncode:
        print(run.stdout)
        run.check_returncode()
    return run.stdout


def discrete(work):
    # Keep the original sequence and incident set. Change only the DUT,
    # feedback stimulus and its calibration. Move FB +1 ns off the XO edge.
    src=(ROOT/'consolidation/phase/station_tb.sv').read_text()
    for old,new in [('station #(3,2,333,1)','station_dp #(3,2,253,1)'),
                    ('station invalid','station_dp invalid'),('#3300;', '#2501;')]:
        assert src.count(old)==1
        src=src.replace(old,new)
    test=work/'station_tb.sv'
    test.write_text(src)
    bench(work,'station_tb',test)
    with (work/'Incidents.csv').open() as stream:
        cases=list(csv.DictReader(stream))
    assert len(cases)==18 and all(r['restoration_without_new_arms']=='held_off' for r in cases)
    print('PASS 18 simulated interlock incidents against KiCad pad map')


def offsets(work):
    src=HERE/'timing_tb.sv'
    lines=bench(work,'launches',src).splitlines()
    launches={}
    for row in lines:
        if row.startswith('launch '):
            n,i,t=map(int,row.split()[1:])
            assert (n,i) not in launches
            launches[n,i]=t
    assert len(launches)==136
    print(bench(work,'faults',src).strip())
    return launches


def sizing(work):
    table=[['top','stations','position','FB_proxy_ticks','PROFILE','TRELLIS_FF','LUT4',
            'CCU2D','LUT4_plus_2xCCU2D','other','constant_low']]
    for top,n,p,fb,profile in [('phase_hold',0,0,0,0),('station_dp',0,0,0,0),
           ('station_dp',3,2,333,1),('station_dp',3,4,253,1),
           ('station_dp',1,1,253,1),('station_dp',3,1,253,1),('station_dp',3,2,253,1),
           ('station_dp',3,3,253,1),('station_dp',14,4,253,1),('station_dp',16,16,253,1)]:
        if top=='phase_hold':
            script=f'read_verilog "{ROOT}/firmware/kit/phase_hold.v"; '
        else:
            script=(f'read_verilog "{RTL}"; chparam -set COUNT {n} -set POS {p} '
                    f'-set FB {fb} -set PROFILE {profile} {top}; ')
        script+=f'synth_lattice -family xo2 -top {top} -json design.json; check -assert'
        subprocess.run(['yosys','-q','-p',script],cwd=work,check=True)
        module=json.loads((work/'design.json').read_text())['modules'][top]
        cells=Counter(c['type'] for c in module['cells'].values())
        low=all(module['ports'][k]['bits']==['0'] for k in ('CLK_TX_S','CK_PHASE_OK'))
        if n not in (1,3) or p>n or fb==333:
            assert low and set(cells).issubset({'$scopeinfo'}), (top,n,p,cells)
        else:
            assert not low and all(type(module['ports'][k]['bits'][0]) is int
                                  for k in ('CLK_TX_S','CK_PHASE_OK'))
        ff,lut,cc=[cells.pop(k,0) for k in ('TRELLIS_FF','LUT4','CCU2D')]
        assert ff<1280 and lut+2*cc<1280
        table.append([top,n,p,fb,profile,ff,lut,cc,lut+2*cc,
                      ' '.join(f'{k}={cells[k]}' for k in sorted(cells)),low])
    with (work/'Sizing.csv').open('w') as stream:
        csv.writer(stream,lineterminator='\n').writerows(table)
    print('PASS XO2 sizing and inhibited defaults')
