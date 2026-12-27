"""Recover only the schematic paired with the frozen DP2 copper for old fixtures."""
from pathlib import Path
import subprocess

BASE = '537e14d2f69b433c8862e9e335ab8efb31d26cdd'
HERE = Path(__file__).resolve().parent


def power_input(folder):
    """For parity on scratch copies only. Never replace the working schematic."""
    folder = Path(folder).resolve()
    if folder.is_relative_to(HERE) or folder.name != 'Power':
        raise ValueError('Expected a temporary Power project outside electronics')
    for name in ('Power.kicad_sch', 'DM.kicad_sym'):
        historical = subprocess.run(['git', 'show', f'{BASE}:electronics/Power/{name}'],
                                    cwd=HERE, capture_output=True)
        if historical.returncode:
            raise SystemExit(f'DP2 layout regression needs Git history through {BASE}')
        (folder/name).write_bytes(historical.stdout)
    print('DP2 routing fixture only at', BASE[:10], '– current Power is schematic-only.', flush=True)
