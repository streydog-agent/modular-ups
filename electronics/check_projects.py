"""Check ancillary KiCad projects and terminal assignments against the interface registers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pcbnew

ROOT = Path(__file__).resolve().parent
INTERFACES = ROOT / 'interfaces'


def register(name):
    with (INTERFACES / (name + '.csv')).open() as stream:
        return list(csv.DictReader(stream))


def check_project(project, routed, pins, scratch):
    name = project.name
    copy = scratch / name
    shutil.copytree(project, copy)
    schematic = copy / (name + '.kicad_sch')

    def run(*args):
        subprocess.run(['kicad-cli', *args], cwd=copy,
                       env=dict(os.environ, HOME=str(scratch)), check=True)

    run('sch', 'erc', '--severity-all', '--exit-code-violations', '-o', 'erc.txt', schematic)
    if routed:
        run('pcb', 'drc', '--all-track-errors', '--schematic-parity', '--severity-all',
            '--exit-code-violations', '-o', 'drc.txt', copy / (name + '.kicad_pcb'))

    # X98xx witness symbols repeat off-sheet names. Only physical and functional
    # pins occur in the register. Unconnected pins are marked with a dash.
    if name in pins:
        run('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', 'nets.xml', schematic)
        nets = ET.parse(copy / 'nets.xml').findall('nets/net')
        actual = {
            (n.get('ref'), n.get('pin')): net.get('name').lstrip('/')
            for net in nets for n in net.findall('node')
            if not n.get('ref').startswith('X98') and not net.get('name').startswith('unconnected-')
        }
        expected = pins[name]
        assert expected == actual, (name, list(expected.items() ^ actual.items())[:5])


def check_terminals(boards, pins):
    for name in boards:
        board = pcbnew.LoadBoard(str(ROOT / name / (name + '.kicad_pcb')))
        pads = {(fp.GetReference(), p.GetNumber()): p.GetNetname().lstrip('/')
                for fp in board.GetFootprints() for p in fp.Pads()}
        for row in register('Terminals'):
            if row['Board'] != name:
                continue
            key = row['Ref'], row['Pin']
            assert pads[key] == row['PCB_net'], (name, key, row['PCB_net'], pads[key])
            assert pins[row['Partition']][key] == row['Net'], row
            if row['Net'] != row['PCB_net']:
                assert (name, *key, row['PCB_net'], row['Net']) == (
                    'ClockHead', 'J3804', '1', 'CLK3_H', 'HEAD_3V3'), row


def main():
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled.')
    routed = {r['Board'] for r in register('BoardChecks')}
    assert routed == {'Supervisor', 'ClockHead', 'Carrier', 'Tail'}
    sheets = {r['ID'] for r in register('Assemblies')} - {'Carrier'}
    assert sheets == {p.stem for p in INTERFACES.glob('*/*.kicad_pro')}
    pins = {}
    for row in register('Pins'):
        if row['Net'] != '-':
            pins.setdefault(row['Assembly'], {})[row['Ref'], row['Pin']] = row['Net']
    assert set(pins) == sheets | {'Carrier'}
    check_terminals(routed | {'Power', 'Control'}, pins)
    with TemporaryDirectory() as tmp:
        for name in sorted(routed):
            check_project(ROOT / name, True, pins, Path(tmp))
        for name in sorted(sheets):
            check_project(INTERFACES / name, False, pins, Path(tmp))
    print(f'{len(routed)} supporting boards and {len(sheets)} interface sheets checked. HOLD.')


if __name__ == '__main__':
    main()
