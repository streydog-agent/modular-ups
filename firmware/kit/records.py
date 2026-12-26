"""Produce the review manifest and blank traveler. No field credentials or device access."""
from pathlib import Path
import argparse,csv
from hashlib import sha256
from build import D,ROOT,rows,csvbytes

INPUTS={
    'firmware/kit':'boot.c checks.c memory.ld build.py readback.py emulate.py topology.py phase_hold.v records.py verify.sh Tools.csv',
    'engineering/controls':'monitor.h monitor.c current.c receive.c',
    'l32/electrical':'firmware_map.csv can_v4.csv',
    'l32/clock':'phase.v Profiles.csv',
    'consolidation/phase':'station.lpf station.v parts.json',
    'consolidation/limits/pack':'model.py',
    'consolidation/head':'TimingPaths.csv Sweep.csv ClockHead.kicad_sch ClockHead.kicad_pcb',
    'consolidation/controller':'Pins.csv Parts.csv Supervisor.kicad_sch Supervisor.kicad_pcb',
    'consolidation/source-integration':'U701.csv Nets.csv Native.csv Pins.csv Population.csv',
    'studies/controller-architecture':'MCU.csv',
    'studies/acquisition':'clamps.py head.py',
    'studies/pack-supervisor':'supervisor.py',
    'studies/cold-session':'network.py',
    'studies/dispatch':'allocate.py',
    'studies/safety-rails':'Trunk.csv Battery.csv',
    'studies/controls-integration':'host.py check.py integration.py deadlines.py',
    'studies/clock-validation':'check.py observer.py false_return.sv Package.csv',
    'boards/clock':'screen.py',
    'consolidation/review':'geometry.json',
    'consolidation/source-integration/Control':'Control.kicad_sch Control.kicad_pcb',
    'consolidation/source-integration/Power':'Power.kicad_sch Power.kicad_pcb',
}

def digest(file):
    return sha256(file.read_bytes()).hexdigest()

def inputs():
    return [dict(path=str(path.relative_to(ROOT)),sha256=digest(path),scope=base,release='HOLD')
            for base,names in INPUTS.items() for path in (ROOT/base/f for f in names.split())]

def devices():
    artifacts={x['device']:x for x in rows(D/'Artifacts.csv')}
    result=[]
    for i in range(4):
        for device in (('U701','U1802') if i else ('U2202',)):
            phase=device=='U1802'
            image='phase_hold.v' if phase else artifacts[device]['file']
            result.append(dict(variant='compact desk review',article='S'+str(i) if i else 'Head',
                pcb='Control R1' if i else 'Supervisor R0',device=device,count=3,
                position=i or '-',slot=i-1 if i else '-',station_serial='UNASSIGNED',
                silicon_UID='UNREAD',program_or_source=image,kind='RTL only' if phase else 'inhibited binary',
                sha256=digest(D/image),pack_profile='NONE',calibration='NONE',phase_FB='UNMEASURED',
                readback='MISSING',approved_stage='NONE',authorized_W=0))
    return result

def case(d,role):
    if type(d)!=dict or d.keys()!=role.keys():
        return False
    return d==role and digest(D/d['program_or_source'])==d['sha256']

def main():
    if not __debug__:
        raise SystemExit('assertions required')
    ap=argparse.ArgumentParser()
    ap.add_argument('--write',action='store_true')
    args=ap.parse_args()
    planned=devices()
    for path,data in (('Inputs.csv',inputs()),('Devices.csv',planned)):
        target=D/path
        if args.write:
            target.write_bytes(csvbytes(data))
        else:
            assert target.read_bytes()==csvbytes(data),f'{path} differs'
    for d in planned:
        assert case(d,d)
        for key in d:
            assert not case(d|{key:'WRONG'},d)
    print('Review manifest checked. No device has an approved programming stage.')

if __name__=='__main__':
    main()
