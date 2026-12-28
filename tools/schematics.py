"""Publish searchable KiCad review PDFs for the distributed station and inverter."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import fitz  # PyMuPDF

if __package__:
    from .check import DISTRIBUTED
else:
    from check import DISTRIBUTED

ROOT = Path(__file__).resolve().parents[1] / 'electronics'
OUT = ROOT / 'drawings'


def export(root, tmp):
    # Work on copies so KiCad cannot update source or local editor settings.
    work = tmp / root.stem
    shutil.copytree(root.parent, work)
    target = work / 'plot.pdf'
    subprocess.run(['kicad-cli', 'sch', 'export', 'pdf', '--no-background-color',
                    '-o', str(target), root.name], cwd=work,
                   env=dict(os.environ, HOME=str(tmp)), check=True, stdout=subprocess.DEVNULL)
    # Read identity from each exported title block. This detects orphaned child files.
    with fitz.open(target) as doc:
        names = []
        for page in doc:
            matches = re.findall(r'\b([\w-]+\.kicad_sch)\b', page.get_text())
            # KiCad 9 draws the title block before any visible child filenames.
            if not matches:
                raise ValueError(f'{root.name} page {page.number + 1} has no source title')
            names.append(matches[0])
    if names[0] != root.name or sorted(names) != sorted(p.name for p in root.parent.glob('*.kicad_sch')):
        raise ValueError(f'KiCad hierarchy mismatch for {root.name}: {names}')
    return target, len(names)


def signature(path):
    # Ignore PDF timestamps and object numbering. Check text, rendered wiring and navigation.
    with fitz.open(path) as pdf:
        pages = []
        for page in pdf:
            pix = page.get_pixmap(dpi=72)
            pages.append((page.rect, page.get_text(), hashlib.sha256(pix.samples_mv).digest(),
                          [(link['kind'], link.get('page')) for link in page.get_links()]))
        return pdf.get_toc(), pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args()
    # Use the KiCad PDFs directly to retain links, bookmarks and symbol
    # properties. Archived central drawings are snapshots of an older revision.
    outputs = {name: OUT / f'{name}-Schematic.pdf' for name in DISTRIBUTED}
    extras = set(OUT.glob('*-Schematic.pdf')) - set(outputs.values())
    if extras:
        raise ValueError(f'Review stale exports before removal: {extras}')
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        plots = {}
        total = 0
        for name, volume in outputs.items():
            project = ROOT / name / f'{name}.kicad_pro'
            if not project.is_file():
                raise FileNotFoundError(project)
            plot, count = export(project.with_suffix('.kicad_sch'), tmp)
            plots[volume] = plot
            total += count
            print(f'{name}: {count} sheets', flush=True)
        if args.check:
            stale = [v.name for v, plot in plots.items()
                     if not v.is_file() or signature(v) != signature(plot)]
            if stale:
                raise SystemExit(f'Missing or changed exports: {stale}')
        else:
            OUT.mkdir(exist_ok=True)
            for volume, plot in plots.items():
                shutil.copyfile(plot, volume)
    print(f'{len(outputs)} distributed projects, {total} sheets. Engineering HOLD.')


if __name__ == '__main__':
    main()
