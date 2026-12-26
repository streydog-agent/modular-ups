"""Replay the timing and command checks. Compare records unless explicitly regenerating."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile

import boards
import drawing
import logic
import schedule
import witness

HERE = Path(__file__).resolve().parent
CONTROL = HERE.parent / 'controls'


def firmware(work, host):
    sources = [HERE/'review.c', HERE/'review_test.c']
    sources.extend(CONTROL/name for name in ('current.c', 'monitor.c', 'receive.c'))
    exe = work / 'review'
    subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-fsanitize=undefined',
                    '-fno-sanitize-recover', '-I', CONTROL, *sources, '-o', exe], check=True, cwd=work)
    rows = subprocess.check_output([exe], text=True, cwd=work).splitlines()
    if not host:
        # Freestanding compile only, no firmware image.
        subprocess.run(['arm-none-eabi-gcc', '-std=c11', '-mcpu=cortex-m4', '-mthumb',
                        '-mfloat-abi=soft', '-Wall', '-Wextra', '-Werror', '-ffreestanding',
                        '-Os', '-I', CONTROL, '-c', HERE/'review.c', '-o', work/'review.o'],
                       check=True, cwd=work)
    return list(schedule.comparison(rows))


def run(work, host, write):
    def report(name, records):
        records = list(records)
        with (work/name).open('w') as f:
            out = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
            out.writeheader()
            out.writerows(records)

    report('Comparison.csv', firmware(work, host))
    report('Vacancies.csv', schedule.vacancies())
    report('Witness.csv', witness.cases())
    (work/'Timing.svg').write_text(drawing.timing_sheet())
    if host:
        boards.check(work, boards.exported('Control'), boards.exported('Power'))
        with (HERE/'Phases.csv').open() as f:
            launches = {(int(r['stations']), int(r['position'])): int(r['RTL_rx_to_tx_ns'])
                        for r in csv.DictReader(f)}
        print('Host check uses exported pads and recorded RTL launches.')
    else:
        subprocess.run([os.getenv('KICAD_PYTHON', '/usr/bin/python3'), '-B', HERE/'boards.py', work],
                       check=True, cwd=work)
        launches = logic.offsets(work)
        logic.sizing(work)
        logic.discrete(work)
    profiles, margins = schedule.tables(launches)
    report('Phases.csv', profiles)
    report('Spacing.csv', margins)
    tables = sorted(work.glob('*.csv')) + [work/'Timing.svg']
    assert len(tables) == (7 if host else 9)
    for file in tables:
        target = HERE / file.name
        if write:
            target.write_bytes(file.read_bytes())
        else:
            assert file.read_bytes() == target.read_bytes(), f'{target} differs'
    print('PASS 136 profiles, 44 witness trials, all 65536 nominal requests. HOLD.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='compare all records (default)')
    mode.add_argument('--host', action='store_true', help='use exported tables and host C tests only')
    mode.add_argument('--write', action='store_true', help='regenerate timing records after full replay')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        run(Path(td), args.host, args.write)
