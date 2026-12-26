"""Check ancillary KiCad projects and terminal assignments against the interface registers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pcbnew

from check_auxiliary import check_auxiliary, checked_name, POWER_SHEETS

ROOT = Path(__file__).resolve().parent
INTERFACES = ROOT / 'interfaces'
MECHANICAL = ROOT.parent / 'mechanical/reports'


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
        netlist = ET.parse(copy / 'nets.xml')
        nets = netlist.findall('nets/net')
        actual = {
            (n.get('ref'), n.get('pin')): checked_name(name, net.get('name'))
            for net in nets for n in net.findall('node')
            if not n.get('ref').startswith('X98') and not net.get('name').startswith('unconnected-')
        }
        expected = pins[name]
        assert expected == actual, (name, list(expected.items() ^ actual.items())[:5])
        if name in POWER_SHEETS:
            fields = 'Reference,Value,MPN,Status,Datasheet'
            run('sch', 'export', 'bom', '--exclude-dnp', '--fields', fields,
                '--labels', fields, '-o', 'parts.csv', schematic)
            with (copy / 'parts.csv').open() as stream:
                check_auxiliary(name, register, netlist, list(csv.DictReader(stream)))
        if name == 'Disconnect':
            # Check the population separately. Pin comparison misses an absent
            # cap, a DNP link or a substituted holder with the same contacts.
            fields = 'Reference,MPN,Datasheet,Location,Holder,Cartridge,Cap,Contact 1,Contact 2,Status'
            run('sch', 'export', 'bom', '--exclude-dnp', '--filter', 'F*',
                '--fields', fields, '--labels', fields, '-o', 'fuses.csv', schematic)
            with (copy / 'fuses.csv').open() as stream:
                check_fuses(netlist, list(csv.DictReader(stream)))


def check_fuses(netlist, population):
    with (MECHANICAL / 'Source.csv').open() as stream:
        installed = {r['key']: r for r in csv.DictReader(stream)}
    codes = {'F': '0314010.MXP', 'FH': '0031.1631', 'FC': '0031.1613'}
    parts = {r['Ref']: r for r in register('Parts') if r['Assembly'] == 'Disconnect'}
    bom = {r['Reference']: r for r in population}
    assert len(bom) == len(population) == 6
    sheet = {c.get('ref'): c for c in netlist.findall('components/comp')
             if c.find('sheetpath').get('names') == '/Fuses/'}
    assert set(sheet) == set(bom), sheet
    for number, side, x in [('501', 'LEFT', 32.5), ('1101', 'RIGHT', 61)]:
        location = f'{side} / X{x} Y8.5 Z28.5 mm'
        holder = 'FH' + number
        bodies = {'F': f'FS_F{number}_Link', 'FH': f'FS_{holder}_Socket', 'FC': f'FS_{holder}_Carrier'}
        for prefix, code in codes.items():
            ref = prefix + number
            row, body = parts[ref], installed[bodies[prefix]]
            assert body['item'] == ref and code in body['title'], ref
            for axis, centre in [('x', x), ('z', 28.5)]:
                assert float(body[axis + '0']) + float(body[axis + '1']) == 2 * centre, ref
            assert sheet[ref].find("property[@name='exclude_from_board']") is not None, ref
            assert row['MPN'] == bom[ref]['MPN'] == code, ref
            assert row['URL'] == bom[ref]['Datasheet'] and bom[ref]['Location'] == location, ref
            assert bom[ref]['Status'] == row['Kind'] + ' ' + row['Status'] == 'BUY HOLD', ref
            assert [row[k + '_qty'] for k in ('Single', 'Compact', 'Expansion')] == ['1', '3', '14'], ref
        for key, ref in [('Cartridge', 'F' + number), ('Cap', 'FC' + number)]:
            assert bom[holder][key] == ref and bom[ref]['Holder'] == holder, ref
    check_fuse_runs(netlist, bom, installed)


def check_fuse_runs(netlist, bom, installed):
    # Contacts are independent. Retain the link, voltage witnesses, tee
    # clamp and Raw sense lead on their own sides of the two fuse positions.
    paths = {
        'OUT_F': 'K501.2 FH501.1 F501.1 U90139.4',
        'BUS_TAP': 'F501.2 FH501.2 J104.1 FH1101.1 F1101.1 R321.1 U90139.3 U90140.7 U90141.7',
        'TEE_F': 'F1101.2 FH1101.2 Q90009.2 D90009.1',
    }
    signals = {r['Signal']: r for r in register('Signals') if r['Local_scope'] == 'source'}
    pins = register('Pins')
    for net, endpoints in paths.items():
        row = signals[net]
        physical = [p['Ref'] + '.' + p['Pin'] for p in pins if p['Net'] == net]
        assert sorted(row['Endpoints'].split()) == sorted(physical) == sorted(endpoints.split()), net
        assert int(row['Pin_count']) == len(physical), net
    functions = {(r['Ref'], r['Pin']): r['Function'] for r in pins if r['Assembly'] == 'Disconnect'}
    for node in netlist.findall('nets/net/node'):
        ref, pin = node.get('ref'), node.get('pin')
        if ref in ('FH501', 'FH1101'):
            terminal = 'DEEP' if (ref, pin) in [('FH501', '1'), ('FH1101', '2')] else 'CAP'
            assert node.get('pinfunction') == bom[ref]['Contact ' + pin] == terminal, (ref, pin)
            assert functions[ref, pin] == terminal, (ref, pin)
            tab = installed['FS_' + ref + ('_Deep' if terminal == 'DEEP' else '_CapTab')]
            assert f'.{pin} /' in tab['title'], (ref, pin)
            if terminal == 'DEEP':
                assert float(tab['z0']) > 28.5, ref
            else:
                assert float(tab['z1']) < 28.5, ref

    harness = {r['ID']: r for r in register('Breakout')}
    with (MECHANICAL / 'FuseRuns.csv').open() as stream:
        runs = {r['id']: r for r in csv.DictReader(stream)}
    for ident, start, net, end in [
        ('T14', 'K501.2', 'OUT_F', 'FH501.1'),
        ('T15', 'FH501.2', 'BUS_TAP', 'J104.1'),
        ('T16', 'J104.1', 'BUS_TAP', 'FH1101.1'),
        ('T17', 'FH1101.2', 'TEE_F', 'Q90009.2'),
    ]:
        wire, run = harness[ident], runs[ident]
        assert wire['Status'] == run['status'] == 'HOLD', ident
        assert (wire['From'], wire['Net'], wire['To']) == (start, net, end), ident
        assert (run['from'], run['net'], run['to']) == (start, net, end), ident
        assert '16 AWG' in wire['Constraint'] and '16 AWG' in installed['FS_' + ident]['title'], ident
        assert float(run['length_mm']) > 0 and float(run['jacket_mm']) == 3, ident
        if ident in ('T14', 'T17'):
            assert float(run['guard_mm']) == 4 and 'FS_' + ident + '_Guard' in installed, ident
    print('Two station fuse positions, six BOM items and four harness runs checked. HOLD.')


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
    print(f'{len(routed)} supporting boards and {len(sheets)} interface projects checked. HOLD.')


if __name__ == '__main__':
    main()
