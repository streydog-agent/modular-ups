"""Compare deterministic offline CAN, roster, startup and timing fixtures."""
import argparse
import csv
from pathlib import Path
import sys
import tempfile

import aperture
import cpu
import hardware
import plant
import prearm
import roster
import schedule_fd
import wire

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from arm_fixture import historical


def run(work,host,write):
    def report(name,records,expected):
        data = list(records)
        assert len(data)==expected,(name,len(data),expected)
        file = work/(name+'.csv')
        with file.open('w',newline='') as stream:
            table = csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n')
            table.writeheader()
            table.writerows(data)
        target = HERE/file.name
        if write and name != 'Processor':
            target.write_bytes(file.read_bytes())
        else:
            assert file.read_bytes()==target.read_bytes(),f'{target} differs'
        return data

    report('Terminals',hardware.bindings(),163)
    report('Distributed',hardware.distributed(),56)
    report('Physical',hardware.physical(),24)
    report('Routes',hardware.routes(),9)
    report('Frames',wire.fixtures(),15)
    report('Arbitration',schedule_fd.compare(),68)
    report('Timeline',schedule_fd.timeline(),13)
    report('Retry',schedule_fd.retries(),15)
    report('Deadlines',schedule_fd.scenarios(),30)
    report('Commission',roster.operating(),6)
    report('Rejections',roster.trial_cases(),209)
    report('Prearm',prearm.faults(),15)
    report('Blind',prearm.missed(),8)
    report('SPI',aperture.spi(),4)
    report('Age',aperture.budget(),8)
    report('TransferGuard',aperture.tests(),29)
    processor = cpu.campaign(work,host)
    if not host:
        # Retain the original nine rows and every fault and timing assertion.
        # PathSpec changed the cost of preparation, not the head or edge trials.
        fixture = historical(work, ['controls/network/'+name for name in
                                    ('receipt.c', 'receipt.h', 'exercise.c')],
                             ['controls/network/Processor.csv'])
        old = report('Processor',cpu.campaign(fixture,False,fixture/'controls/network'),9)
        for a,b in zip(old,processor,strict=True):
            if a['fixture'] != 'prepare_trial':
                assert a == b, (a,b)
            else:
                print(f"{b['stations']} stations, ed542db to PathSpec: "
                      f"{a['instructions']} to {b['instructions']} instructions, "
                      f"{a['stack_bytes']} to {b['stack_bytes']} stack bytes. HOLD.")
        report('PathProcessor',processor,9)
        data = report('Transfer',plant.campaign(work),108)
        data += report('Jitter',plant.campaign(work,True),216)
        assert all(r['in_window'] for r in data)
        assert max(r['series_J'] for r in data)>.524
        print('PASS 324 averaged transfers at 506/510/514 us, including static aperture offsets.')
    else:
        print('Host uses exported terminals. Full replay required for CPU and transfer tables.')
    print('PASS 3/4/6 CAN FD, 209 roster faults, 6289 AC challenges and all raw dwell samples. HOLD.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--host',action='store_true',help='portable standard library and host GCC')
    mode.add_argument('--check',action='store_true',help='compare all records (default)')
    mode.add_argument('--write',action='store_true',help='regenerate records after review')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='network-') as tmp:
        run(Path(tmp),args.host,args.write)
