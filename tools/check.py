"""Validate the checkout without Git history, CAD tools or third-party packages."""
import csv
from functools import cache
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ELECTRONICS = Path('electronics')
INTERFACES = ELECTRONICS / 'interfaces'
DISTRIBUTION = ELECTRONICS / 'distribution'
# Distributed review roots live directly under electronics. The old
# interfaces/Inverter project has the same basename as the load-end project.
DISTRIBUTED = ('Power', 'Control', 'Interconnect', 'Inverter')
PHYSICAL = ('Power', 'Control', 'Inverter')


def inventory():
    """Inspect a working tree or extracted source archive, including new projects."""
    files = set()
    for base, dirs, names in os.walk('.'):
        dirs[:] = [d for d in dirs if d not in {'.git', '.venv', '__pycache__', '.cache'}
                   and not d.endswith('-backups')]
        if base == '.':
            dirs[:] = [d for d in dirs if d not in {'build', 'dist', 'out'}]
        for name in dirs + names:
            path = Path(base) / name
            if path.is_symlink():
                raise SystemExit(f'{path} is a symlink. Keep project assets in the checkout.')
        for name in names:
            if not name.startswith(('~', '_autosave-')):
                files.add(Path(base) / name)
    if Path('docs/specification.md') in files:
        raise SystemExit('The former design specification is retired. Use docs/requirements.md.')
    if 'docs/requirements.md#evidence-for-decisions' not in Path('AGENTS.md').read_text():
        raise SystemExit('Keep the decision evidence rule in the workspace entry point.')
    return files


def register(path, key):
    with path.open(newline='', encoding='utf-8') as stream:
        names = [row[key] for row in csv.DictReader(stream)]
    if not names or len(names) != len(set(names)):
        raise SystemExit(f'{path} needs one row per {key}.')
    return set(names)


def projects(files):
    # Derive the allowed projects from the same registers as the engineering checks.
    boards = register(ELECTRONICS/'Native.csv', 'board') | register(INTERFACES/'BoardChecks.csv', 'Board')
    sheets = register(INTERFACES/'Assemblies.csv', 'ID') - boards
    # Child sheets belong to their parent projects and have no separate PCB.
    required = {INTERFACES / project / (sheet + '.kicad_sch')
                for project, sheet in [('Disconnect', 'Fuses'), ('Disconnect', 'Auxiliary'),
                                       ('HeadBias', 'BusBias'), ('Cooling', 'FanBias'),
                                       ('Cooling', 'Cutoff')]}
    for name in boards | sheets:
        base = (ELECTRONICS if name in boards else INTERFACES) / name
        required.update([base/f'{name}.kicad_pro', base/f'{name}.kicad_sch', base/'sym-lib-table'])
        if name in boards:
            required.update([base/f'{name}.kicad_pcb', base/'fp-lib-table'])
    # Only register the child files actually linked by the four distributed
    # roots. A stray schematic, a missing child or an extra PCB still fails.
    for name in DISTRIBUTED:
        base = ELECTRONICS / name
        root = base / f'{name}.kicad_sch'
        required.update([root, base/f'{name}.kicad_pro', base/'sym-lib-table'])
        if name == 'Inverter':
            required.add(base/'fp-lib-table')
        if root in files:
            children = re.findall(r'\(property\s+"Sheetfile"\s+"([\w-]+\.kicad_sch)"', root.read_text())
            if name == 'Inverter':
                if children or not all(f'"{ref}"' in root.read_text() for ref in ('J9106', 'INV90001', 'U9122')):
                    raise SystemExit(f'Expected one complete direct inverter sheet at {root}')
            elif not children or len(children) != len(set(children)):
                raise SystemExit(f'Check missing or duplicate child references in {root}')
            required.update(base/child for child in children)
    # Historical board projects remain immutable replay inputs. Each distributed
    # physical project is separate from its frozen schematic project. Register
    # only these exact board names, with no extra schematic or symbol library.
    physical_count = 0
    for name in PHYSICAL:
        base = Path('physical') / name
        project = {base/f'{name}.kicad_pcb', base/f'{name}.kicad_pro', base/'fp-lib-table'}
        if files & project:
            required.update(project)
            physical_count += 1
    # The shared-rail study replaces auxiliary power distribution. Keep the
    # original projects registered as inputs to the population and fit checks.
    distribution = {'SharedHead': ('ColdSwitch', 'CarrierFeed', 'Rail5', 'Rail3V3', 'Rail10V5', 'TapWitness', 'HeadIO', 'HeadOV'),
                    'SharedStation': ('StartTap', 'TapSense', 'TapPermit')}
    for name, children in distribution.items():
        base = DISTRIBUTION / name
        required.update([base/f'{name}.kicad_pro', base/'sym-lib-table'])
        required.update(base/f'{sheet}.kicad_sch' for sheet in (name, *children))
    required.add(DISTRIBUTION / "SharedHead/fp-lib-table")
    required.add(DISTRIBUTION / "SharedStation/fp-lib-table")
    metrology = DISTRIBUTION / "SharedStation/Metrology.pretty"
    lands = {"CSS4J_4026_2m_Head_M1", "WSK2512_2m_M1", "WSK2512_5m_M1"}
    if {p for p in files if p.parent == metrology} != {metrology / (land + ".kicad_mod") for land in lands}:
        raise SystemExit("Unexpected or missing M1 metrology land")
    actual = {p for p in files if p.suffix in {'.kicad_pcb', '.kicad_pro', '.kicad_sch'}
              or p.name in {'sym-lib-table', 'fp-lib-table'}}
    if actual != required:
        missing = [f'Missing {p}' for p in sorted(required - actual)]
        extra = [f'Unregistered project file {p}' for p in sorted(actual - required)]
        raise SystemExit('\n'.join(missing + extra + ['Keep one project per board. Use a branch for alternatives.']))
    for path in actual:
        if path.suffix == '.kicad_pro':
            if json.loads(path.read_text())['meta']['filename'] != path.name:
                raise SystemExit(f'{path} has inconsistent project metadata.')
    # The service pose is a native inspection view. The other models include STEP.
    models = ('Source', 'Service', 'Packed', 'Deployed', 'Nest', 'Auxiliary', 'Startup')
    for name in models:
        path = Path('mechanical') / (name + '.FCStd')
        if path not in files:
            raise SystemExit(f'Missing model {path}')
        if name != 'Service' and path.with_suffix('.step') not in files:
            raise SystemExit(f"Missing model {path.with_suffix('.step')}")
    seen = {}
    for path in sorted(files):
        if path.suffix in {'.FCStd', '.kicad_pcb'}:
            digest = sha256(path.read_bytes()).digest()
            if digest in seen:
                raise SystemExit(f'{path} duplicates {seen[digest]}. Use Git for design history.')
            seen[digest] = path
    print(f'Checked {len(DISTRIBUTED)} distributed schematic hierarchies, '
          f'{physical_count} distributed physical projects, '
          f'{len(boards)} routed board references, {len(sheets)} interface projects, '
          f'{len(distribution)} shared-rail projects and {len(models)} FreeCAD models.')


def assets(files):
    count = 0
    for path in sorted(files):
        if path.suffix not in {'.kicad_pcb', '.kicad_mod'} and path.name not in {'fp-lib-table', 'sym-lib-table'}:
            continue
        project = path.parent.parent if path.suffix == '.kicad_mod' else path.parent
        # KiCad allows both quoted and unquoted S-expression atoms.
        for atom in re.findall(r'\((?:model|uri)\s+("[^"]+"|[^()\s]+)', path.read_text()):
            ref = atom.strip('"')
            # Stock KiCad libraries are system dependencies. Check all local references.
            if re.match(r'\$\{KICAD\d+_(3DMODEL|FOOTPRINT|SYMBOL)_DIR\}/', ref):
                continue
            target = (project / ref.removeprefix('${KIPRJMOD}/')).resolve()
            if not target.is_relative_to(ROOT) or not target.exists() or Path(ref).is_absolute():
                raise SystemExit(f'{path} has a broken or nonportable KiCad reference: {ref}')
            count += 1
    print(f'Checked {count} local KiCad model and library references.')


@cache
def anchors(path):
    text = path.read_text()
    result = set(re.findall(r'<a (?:name|id)="([^"]+)"', text))
    for title in re.findall(r'^#{1,6}\s+(.+)$', text, re.MULTILINE):
        result.add(re.sub(r'[^\w -]', '', title.strip().lower()).replace(' ', '-'))
    return result


def links(files):
    errors = []
    count = 0
    for path in sorted(files):
        if path.suffix != '.md':
            continue
        text = path.read_text()
        for match in re.finditer(r'\]\(([^\s)]*)(?:\s+"[^"]+")?\)', text):
            url = urlsplit(match[1])
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path.resolve()
            valid = target.is_relative_to(ROOT) and target.exists()
            if valid and url.fragment and target.suffix == '.md':
                valid = unquote(url.fragment) in anchors(target)
            if not valid:
                line = text.count('\n', 0, match.start()) + 1
                errors.append(f'{path}:{line} broken local link to {match[1]}')
            count += 1
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Checked {count} local Markdown links.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled.')
    os.chdir(ROOT)
    files = inventory()
    projects(files)
    assets(files)
    links(files)
