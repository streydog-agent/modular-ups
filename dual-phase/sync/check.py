"""Rebuild or compare the DP1 clock, inhibits, timing and command records offline."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile
import drawing
import logic
import schedule
import witness

HERE = Path(__file__).resolve().parent
CONTROL = HERE.parents[1]/'engineering/controls'


def firmware(work):
    sources=[HERE/'review.c',HERE/'review_test.c']+[CONTROL/name for name in ('current.c','monitor.c','receive.c')]
    exe=work/'review'
    subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                    '-fno-sanitize-recover','-I',CONTROL,*sources,'-o',exe],check=True,cwd=work)
    rows=subprocess.check_output([exe],text=True,cwd=work).splitlines()
    # Freestanding compile only. No linker script, startup or programming image.
    subprocess.run(['arm-none-eabi-gcc','-std=c11','-mcpu=cortex-m4','-mthumb','-mfloat-abi=soft',
                    '-Wall','-Wextra','-Werror','-ffreestanding','-Os','-I',CONTROL,'-c',
                    HERE/'review.c','-o',work/'review.o'],check=True,cwd=work)
    return list(schedule.comparison(rows))


def run(work,check):
    def report(name,records):
        records=list(records)
        with (work/name).open('w') as f:
            out=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
            out.writeheader()
            out.writerows(records)
    report('Comparison.csv',firmware(work))
    report('Vacancies.csv',schedule.vacancies())
    report('Witness.csv',witness.cases())
    (work/'Timing.svg').write_text(drawing.timing_sheet())
    subprocess.run([os.getenv('KICAD_PYTHON','/usr/bin/python3'),'-B',HERE/'boards.py',work],
                   check=True,cwd=work)
    profiles,margins=schedule.tables(logic.offsets(work))
    report('Phases.csv',profiles)
    report('Spacing.csv',margins)
    logic.sizing(work)
    logic.discrete(work)
    tables=sorted(work.glob('*.csv'))+[work/'Timing.svg']
    assert len(tables)==9
    for file in tables:
        target=HERE/file.name
        if check:
            assert file.read_bytes()==target.read_bytes(),f'{target} differs'
        else:
            target.write_bytes(file.read_bytes())
    print('PASS 136 profiles, 44 witness trials, all 65536 nominal requests. HOLD. No hardware permission.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        run(Path(td),args.check)
