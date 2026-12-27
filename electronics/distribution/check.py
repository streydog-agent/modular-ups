"""Replay the shared-rail KiCad handoff. No board writes or hardware access."""
import argparse
import csv
from hashlib import sha256
import io
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from typing import NamedTuple
import xml.etree.ElementTree as ET

from check_faults import challenge, failures, verify
from check_start import cold_limits, map_paths

HERE = Path(__file__).resolve().parent
PROJECTS = ('SharedHead', 'SharedStation')


class Pin(NamedTuple):
    project: str
    sheet: str
    ref: str
    pin: str
    function: str
    kind: str
    net: str
    value: str
    dnp: str


def export(project, scratch):
    """ERC plus all pins, including open links, NCs and off-board functions."""
    path = scratch / 'electronics/distribution' / project
    if project == 'SharedHead':
        carrier = HERE.parent / 'Carrier/Carrier.pretty'
        shutil.copytree(carrier, scratch / 'electronics/Carrier/Carrier.pretty')
    shutil.copytree(HERE / project, path)
    sch = path / (project + '.kicad_sch')
    for args in (('erc', '--severity-all', '--exit-code-violations', '-o', 'erc.txt'),
                 ('export', 'netlist', '--format', 'kicadxml', '-o', 'nets.xml')):
        subprocess.run(['kicad-cli', 'sch', *args, sch], cwd=path,
                       env=dict(os.environ, HOME=str(scratch)), check=True)
    xml = ET.parse(path / 'nets.xml')
    assert xml.findtext('design/tool').startswith('Eeschema 9.'), 'Use KiCad 9'
    parts = {}
    for part in xml.findall('components/comp'):
        ref = part.get('ref')
        assert ref not in parts and ref != 'K90011', ref
        sheet = part.find("property[@name='Sheetfile']").get('value')
        dnp = part.find("property[@name='dnp']") is not None
        if ref == 'U91001':
            assert part.findtext('footprint') == 'Carrier:CQB100W8'
        parts[ref] = sheet, part.findtext('value'), str(int(dnp))
    found = set()
    for net in xml.findall('nets/net'):
        for node in net.findall('node'):
            ref = node.get('ref')
            found.add(ref)
            sheet, value, dnp = parts[ref]
            yield Pin(project, sheet, ref, node.get('pin'), node.get('pinfunction', ''),
                      node.get('pintype'), net.get('name'), value, dnp)
    assert found == parts.keys(), (project, 'missing terminals', parts.keys() - found)


def record(name, columns, data, write):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(columns)
    writer.writerows(data)
    path = HERE / name
    if write:
        path.write_text(out.getvalue(), encoding='utf8')
    elif path.read_text(encoding='utf8') != out.getvalue():
        raise SystemExit(f'{path} differs from replay. Review the change before regenerating.')


def inputs():
    # Link quick-mode data to the exact CAD inputs last exported with KiCad.
    for project in PROJECTS:
        for path in sorted((HERE / project).iterdir()):
            if path.suffix in ('.kicad_sch', '.kicad_sym', '.kicad_pro') or path.name in ('sym-lib-table', 'fp-lib-table', 'Parts.csv', 'TapPins.csv', 'TransferPins.csv', 'Hardware.csv', 'Key.csv', 'WitnessPins.csv', 'HeadPins.csv', 'OverPins.csv', 'BridgeParts.csv', 'BridgePins.csv', 'SenseParts.csv', 'SensePins.csv'):
                yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--cad', action='store_true', help='also run ERC and compare fresh XML')
    group.add_argument('--write', action='store_true', help='regenerate evidence from the native projects')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    if args.cad or args.write:
        with TemporaryDirectory() as tmp:
            pins = [p for name in PROJECTS for p in export(name, Path(tmp))]
    else:
        with (HERE / 'Pins.csv').open(encoding='utf8', newline='') as f:
            pins = [Pin(**row) for row in csv.DictReader(f)]
    by_pin = {p.ref + '.' + p.pin: p for p in pins}
    assert len(pins) == len(by_pin), 'Repeated terminal or reference across projects'
    verify(by_pin)
    with (HERE / 'SharedHead/Parts.csv').open(encoding='utf8', newline='') as f:
        parts = list(csv.DictReader(f))
    for row in parts:
        qty = 0 if row['Status'] == 'DNP' else {'C91001': 4, 'C91003': 2, 'J97350': 4}.get(row['Ref'], 1)
        assert int(row['Units_per_head']) == qty, row['Ref']
    expected = {(r['Ref'], r['Sheet'], r['Value'], r['Status']) for r in parts}
    actual = {(pin.ref, Path(pin.sheet).stem, pin.value, 'DNP' if pin.dnp == '1' else 'HOLD')
              for pin in pins if pin.project == 'SharedHead' and pin.sheet != 'SharedHead.kicad_sch'}
    assert actual == expected and len(expected) == len(parts), sorted(actual ^ expected)[:6]
    with (HERE / 'SharedStation/Parts.csv').open(encoding='utf8', newline='') as f:
        taps = list(csv.DictReader(f))
    for ledger in ('BridgeParts.csv','SenseParts.csv'):
        with (HERE / 'SharedStation' / ledger).open(encoding='utf8', newline='') as f:
            taps.extend(csv.DictReader(f))
    expected = {(r['Ref'], r['Sheet'], r['Value'], r['Status']) for r in taps}
    actual = {(p.ref, Path(p.sheet).stem, p.value, 'DNP' if p.dnp == '1' else 'HOLD')
              for p in pins if p.project == 'SharedStation' and p.sheet != 'SharedStation.kicad_sch'}
    assert actual == expected and len(expected) == len(taps), sorted(actual ^ expected)[:6]
    for row in taps:
        alias = row['Sheet'].startswith(('Bridge','Sense')) and row['Candidate_MPN'] in ('EXISTING', 'COPPER')
        qty = 0 if row['Status'] == 'DNP' or alias else {'J9671': 2}.get(row['Ref'], 1)
        assert int(row['Units_per_station']) == qty and row['Candidate_MPN'] not in ('', 'OPEN'), row
    # Tie the selected voltage screen back to the actual paired feedback arms.
    with (HERE / 'SharedHead/Windows.csv').open(encoding='utf8', newline='') as f:
        targets = {r['rail']: float(r['target_V']) for r in csv.DictReader(f) if r['case'] == 'selected'}
    for prefix, rail, reference in [('R9150', 'SYS5', .5), ('R9160', 'SYS3V3', .5),
                                    ('R9170', 'SYS10V5', 1.2)]:
        top, bottom = [float(by_pin[prefix + n + '.1'].value.replace('k', '.')) for n in '56']
        assert abs(reference * (1 + top / bottom) - targets[rail]) < 1e-6, rail
    tests = challenge(by_pin)
    faults = list(failures(by_pin))
    paths, limits = list(map_paths(by_pin)), list(cold_limits(by_pin))
    record('Selector.csv', paths[0]._fields, paths, args.write)
    record('ColdLimits.csv', limits[0]._fields, limits, args.write)
    record('Pins.csv', Pin._fields, sorted(pins), args.write)
    record('Failure.csv', faults[0]._fields, faults, args.write)
    record('Sources.csv', ('source', 'sha256'),
           [(p.relative_to(HERE), sha256(p.read_bytes()).hexdigest())
            for p in [*inputs(), HERE / 'Pins.csv']], args.write)
    print(f'Checked {len(paths)} selector states, eight drain shorts and {len(limits)} cold limits.')
    print(f'Checked {len(pins)} shared-rail pins and {len(faults)} loss cases. '
          f'Rejected {tests} mutations. HOLD.')


if __name__ == '__main__':
    main()
