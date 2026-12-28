"""Recover the schematics paired with frozen DP2 copper for old fixtures."""
from pathlib import Path
import subprocess

BASE = '537e14d2f69b433c8862e9e335ab8efb31d26cdd'
HERE = Path(__file__).resolve().parent
LIBRARY = {'Control': 'Control.kicad_sym', 'Power': 'DM.kicad_sym'}


def layout_input(folder):
    """For parity on scratch copies only. Never replace working schematics."""
    folder = Path(folder).resolve()
    board = folder.name
    if folder.is_relative_to(HERE) or board not in LIBRARY:
        raise ValueError('Expected a temporary Control or Power project outside electronics')
    for name in (board+'.kicad_sch', LIBRARY[board]):
        historical = subprocess.run(['git', 'show', f'{BASE}:electronics/{board}/{name}'],
                                    cwd=HERE, capture_output=True)
        if historical.returncode:
            raise SystemExit(f'DP2 layout regression needs Git history through {BASE}')
        (folder/name).write_bytes(historical.stdout)
    print('DP2 routing fixture only at', BASE[:10], '– current', board, 'is schematic-only.', flush=True)
