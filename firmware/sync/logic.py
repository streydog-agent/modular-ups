"""Exercise the timing core and replay discrete interlock incidents."""
from collections import Counter
import csv
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
RTL = HERE/'station.v'


def bench(work,top,source):
    opt = ['-B'+os.environ['IVL_PATH']] if os.environ.get('IVL_PATH') else []
    subprocess.run(['iverilog',*opt,'-Wall','-g2012','-s',top,'-o',top,RTL,HERE/'observer.v',source],check=True,cwd=work)
    run = subprocess.run(['vvp',top],text=True,stdout=subprocess.PIPE,cwd=work)
    if run.returncode:
        print(run.stdout)
        run.check_returncode()
    return run.stdout


def discrete(work):
    bench(work,'station_tb',HERE/'station_tb.sv')
    with (work/'P40Incidents.csv').open() as stream:
        cases=list(csv.DictReader(stream))
    assert len(cases)==18 and all(r['restoration_without_new_arms']=='held_off' for r in cases)
    # Preserve the older #51 input. Compare every field and explain each
    # change due to the high/low widths on the revised head.
    with (HERE/'Incidents.csv').open() as stream:
        prior=list(csv.DictReader(stream))
    assert len(prior)==len(cases)
    for a,b in zip(prior,cases):
        d={'lost_reference_high':-1000,'reference_lost_after_valid_high':1000}.get(a['incident'],0)
        key='logic_only_to_PWM_DRV_low_ns'
        assert dict(a,**{key:str(int(a[key])+d)})==b, (a,b)
    print('PASS 18 P40 interlock incidents against KiCad pad map and previous trial')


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
    print(bench(work,'polarity',src).strip())
    print(bench(work,'observer_tb',HERE/'observer_tb.sv').strip())
    return launches


def sizing(work):
    table=[['top','stations','position','FB_proxy_ticks','PROFILE','TRELLIS_FF','LUT4',
            'CCU2D','LUT4_plus_2xCCU2D','other','constant_low']]
    for top,n,p,fb,profile in [('phase_hold',0,0,0,0),('station_dp',0,0,0,0),
           ('station_dp',3,2,333,1),('station_dp',3,4,253,1),
           ('station_dp',1,1,253,1),('station_dp',3,1,253,1),('station_dp',3,2,253,1),
           ('station_dp',3,3,253,1),('station_dp',4,2,253,1),('station_dp',6,2,253,1),
           ('station_timing',3,3,253,1),('observer',3,3,0,0),('observer',4,4,0,0),
           ('observer',6,6,0,0),('station_dp',14,4,253,1),('station_dp',16,16,253,1)]:
        if top=='phase_hold':
            script=f'read_verilog "{HERE}/phase_hold.v"; '
        elif top=='observer':
            script=(f'read_verilog "{HERE}/observer.v"; chparam -set COUNT {n} -set POS {p} observer; ')
        else:
            script=(f'read_verilog "{RTL}"; chparam -set COUNT {n} -set POS {p} '
                    f'-set FB {fb} -set PROFILE {profile} {top}; ')
        script+=f'synth_lattice -family xo2 -top {top} -json design.json; check -assert'
        subprocess.run(['yosys','-q','-p',script],cwd=work,check=True)
        module=json.loads((work/'design.json').read_text())['modules'][top]
        cells=Counter(c['type'] for c in module['cells'].values())
        ports=module['ports']
        if top=='observer':
            low=False
            assert type(ports['agree']['bits'][0]) is int
        else:
            proof='CLOCK_AGREES' if top=='station_timing' else 'CK_PHASE_OK'
            low=all(ports[k]['bits']==['0'] for k in ('CLK_TX_S',proof))
            if n not in (1,3) or p>n or fb==333:
                assert low and set(cells).issubset({'$scopeinfo'}), (top,n,p,cells)
            else:
                assert type(ports['CLK_TX_S']['bits'][0]) is int
                if top=='station_dp':
                    assert ports[proof]['bits']==['0']
                else:
                    assert type(ports[proof]['bits'][0]) is int
        ff,lut,cc=[cells.pop(k,0) for k in ('TRELLIS_FF','LUT4','CCU2D')]
        assert ff<1280 and lut+2*cc<1280
        table.append([top,n,p,fb,profile,ff,lut,cc,lut+2*cc,
                      ' '.join(f'{k}={cells[k]}' for k in sorted(cells)),low])
    with (work/'Sizing.csv').open('w') as stream:
        csv.writer(stream,lineterminator='\n').writerows(table)
    print('PASS XO2 sizing and inhibited defaults')
