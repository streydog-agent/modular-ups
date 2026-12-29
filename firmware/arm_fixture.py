"""Recover the exact C inputs to the archived Arm measurements, outside the checkout."""
from pathlib import Path
import subprocess


FIRMWARE = Path(__file__).resolve().parent
CAPTURE = 'ed542db3209c17049ebed8938830c3c565fda90c'


def historical(work, sources, records):
    """Both comparisons use the same vectors, compiler flags and emulator."""
    def original(name):
        return subprocess.check_output(['git', 'show', f'{CAPTURE}:firmware/{name}'],
                                       cwd=FIRMWARE)

    root = work / CAPTURE[:7]
    for name in records:
        assert (FIRMWARE/name).read_bytes() == original(name), f'Archived record changed: {name}'
    for name in ('controls/current.c', 'controls/receive.c', 'controls/monitor.c',
                 'controls/monitor.h', *sources):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original(name))
    return root
