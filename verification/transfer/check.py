"""Replay the inhibited T4 design. Host C compiler required. No hardware I/O."""
import argparse
import csv
from io import StringIO
from pathlib import Path
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory
import sys

import capture
import commercial
import draw
import dynamics
import faults
import limits
import packing

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def csv_body(records):
    rows=list(records)
    def cell(x):
        if isinstance(x,float):
            return f'{x:.9f}'.rstrip('0').rstrip('.') if abs(x)>=5e-10 else '0'
        return x
    out=StringIO()
    writer=csv.DictWriter(out,fieldnames=list(rows[0])+['authorized_J','status'],lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({k:cell(v) for k,v in row.items()}|dict(authorized_J=0,status='HOLD'))
    return out.getvalue().encode()


def host(avr):
    with TemporaryDirectory() as tmp:
        binary=Path(tmp)/'tests'
        flags=['-std=c11','-Wall','-Wextra','-Werror']
        files=['sequence.c','calibration.c']
        run(['cc','-O2']+flags+files+['challenge.c','-o',str(binary)],cwd=HERE,check=True)
        run([str(binary)],check=True)
        run(['cc','-O2']+flags+['handoff.c','linktest.c','../tap/sequence.c',
             '-o',str(binary)],cwd=HERE,check=True)
        run([str(binary)],check=True)
        if avr:
            if not which('avr-gcc') or not which('avr-size'):
                raise SystemExit('Install avr-gcc and avr-libc supporting ATtiny1627')
            for name in ('COLD_SIDE','RUN_SIDE'):
                image=Path(tmp)/(name+'.elf')
                run(['avr-gcc','-mmcu=attiny1627','-D'+name,'-Os','-ffunction-sections',
                    '-Wl,--gc-sections']+flags+files+['controller.c','-o',str(image)],cwd=HERE,check=True)
                run(['avr-size',str(image)],check=True)


def main():
    if not __debug__:
        raise SystemExit('Assertions required')
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write',action='store_true',help='write derived T4 tables and figures only')
    mode.add_argument('--check',action='store_true')
    ap.add_argument('--avr',action='store_true',help='also build both target variants without programming')
    ap.add_argument('--cad',action='store_true',help='also run ERC and compare exported pins')
    args=ap.parse_args()
    for name,body in capture.outputs.items():
        if (capture.P/name).read_bytes()!=body.encode():
            raise SystemExit(f'{name} differs from capture.py. Reconcile the schematic.')
    source={r['Source'] for r in commercial.read('Data.csv')}
    assert {r['Source'] for r in capture.pinmap}-source=={'DNP','OPEN'}
    assert all(len(r['SHA256'])==64 and r['URL'].startswith('https://')
               for r in commercial.read('Data.csv'))
    if args.cad:
        run([sys.executable,'-B','electronics/distribution/check.py','--cad'],cwd=ROOT,check=True)
    positions,areas=packing.physical(capture.pinmap)
    assert len(positions)==387 and min(r['remainder_mm2'] for r in areas)>140
    wires=list(packing.leads(capture.pinmap))
    assert sum(r['interface']!='external' for r in wires)==22
    host(args.avr)
    truth=faults.logic(capture.pinmap)
    assert sum(r['combinations'] for r in truth)==18320
    scenario=dynamics.results()
    grid=scenario['Sweep'][:128]
    assert max(r['limiting_us']for r in grid)<1800
    assert max(r['bypass_proved_us']for r in grid)<9650
    assert max(r['within_300mV_us']for r in grid)<16343
    assert max(r['Q91209_peak_W']for r in grid)<132
    tables={'Logic':truth, 'PoleShort':faults.drain_cases(), 'Limits':limits.limits(),
            'Receiver':limits.receiver(),'Select':limits.grades(),'Exposure':limits.thermal(),
            'SOA':limits.stress(grid),'Profiles':limits.envelope(),'Placements':positions,
            'Area':areas,'Leads':wires}
    tables.update(commercial.commercial(list(capture.plist.values())))
    tables.update(scenario)
    artifacts={key+'.csv':csv_body(value) for key,value in tables.items()}
    artifacts.update({name+'.svg':body.encode() for name,body in [
              ('Overview',draw.overview()),('Transient',draw.traces(tables['Trace'])),
              ('Packages',draw.floorplan(positions))]})
    for name,data in artifacts.items():
        path=HERE/name
        if args.write:
            path.write_bytes(data)
        elif path.read_bytes()!=data:
            raise SystemExit(f'{name} differs. Understand the change before regeneration.')
    print(f'{len(capture.pinmap)} design refs, 18,320 combinations, 128 H cases, '
          f'{len(scenario["Sweep"])-128} examples. HOLD, zero J.')


if __name__=='__main__':
    main()
