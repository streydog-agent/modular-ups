"""Publish a complete branch-local set of searchable KiCad review drawings."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[1] / 'electronics'
OUT = ROOT / 'drawings'
# Each root belongs to exactly one volume. Hierarchical pages stay with their parent.
BOOKS = {
    'SharedStation': ['SharedStation'],
    'SharedHead': ['SharedHead'],
    'Boards': 'Power Control Supervisor ClockHead Carrier Tail'.split(),
    'StationInterfaces': 'Front Raw Station Disconnect Tee Cooling SourceZero JawP JawN'.split(),
    'HeadInterfaces': 'Collector HeadBias Bank Brake Loops Panel Guardian Inverter Meter HeadZero'.split(),
    'archive/Pod': ['Pod'],
}
CAPTIONS = {
    'Boards': ('Board schematics', 'Page 2 is the new Power schematic. Its PCB and the other boards still need integration.'),
    'StationInterfaces': ('Station interfaces', 'Station and clamp functions. These are circuit partitions, not extra PCB orders.'),
    'HeadInterfaces': ('Head interfaces', 'Controller and inverter functions. Use the population changes for this branch.'),
    'archive/Pod': ('Expansion pod', 'ARCHIVED   /   Zero copies in the compact kit. Expansion reference only.'),
}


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
    return target, names


def bind(key, inputs, output):
    if key not in CAPTIONS:
        shutil.copyfile(inputs[0][0], output)  # Preserve KiCad navigation and component bookmarks.
        return
    title, note = CAPTIONS[key]
    pdf = fitz.open()
    cover = pdf.new_page(width=612, height=792)
    navy, teal = (0.07, 0.18, 0.26), (0.03, 0.40, 0.42)
    cover.draw_rect((0, 0, 612, 130), fill=navy, color=None)
    cover.insert_text((42, 43), 'MODULAR UPS    /    ELECTRICAL REVIEW', fontsize=11, color=(.50, .91, .84))
    cover.insert_text((40, 99), title, fontname='hebo', fontsize=30, color=(1, 1, 1))
    cover.insert_text((42, 163), note, fontsize=11, color=navy)
    cover.insert_text((42, 206), 'PAGE      PROJECT   /   SHEETS IN PLOT ORDER', fontsize=10, color=teal)
    toc = [[1, title, 1]]
    links = []
    for i, (path, names) in enumerate(inputs):
        first = len(pdf) + 1
        with fitz.open(path) as source:
            pdf.insert_pdf(source)
        # Inserting pages invalidates page handles.
        cover = pdf[0]
        y = 239 + 42 * i
        cover.draw_line((42, y + 13), (570, y + 13), color=(.82, .87, .89), width=.6)
        cover.insert_text((42, y), f'{first:02d}', fontsize=12, color=teal)
        titles = [Path(name).stem for name in names]
        cover.insert_text((90, y), '   /   '.join(titles), fontname='hebo', fontsize=13, color=navy)
        links.append((y, first))
        toc.extend([2 if j == 0 else 3, name, first + j] for j, name in enumerate(titles))
    cover = pdf[0]
    for y, first in links:
        cover.insert_link(dict(kind=fitz.LINK_GOTO, page=first-1, to=fitz.Point(0, 0),
                               **{'from': fitz.Rect(40, y-19, 570, y+11)}))
    cover.insert_text((42, 704), 'Read SharedStation and SharedHead before using legacy connections.', fontsize=11, color=navy)
    cover.insert_text((42, 723), 'Older P4 returns conflict with +5 V. Never mate the two interfaces.', fontsize=11, color=navy)
    cover.insert_text((42, 758), 'ENGINEERING HOLD    /    NO MANUFACTURE OR POWER', fontname='hebo', fontsize=10, color=teal)
    pdf.set_toc(toc, collapse=0)
    pdf.set_metadata({'title': title, 'author': 'Modular UPS'})
    pdf.save(output, garbage=3, deflate=True)
    pdf.close()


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
    names = [name for group in BOOKS.values() for name in group]
    projects = list(ROOT.rglob('*.kicad_pro'))
    roots = {p.stem: p.with_suffix('.kicad_sch') for p in projects}
    if sorted(names) != sorted(p.stem for p in projects) or len(names) != len(roots):
        raise ValueError('Classify every KiCad project exactly once in BOOKS')
    files = {p for root in roots.values() for p in root.parent.glob('*.kicad_sch')}
    if files != set(ROOT.rglob('*.kicad_sch')):
        raise ValueError('Unowned schematic file outside project directories')
    outputs = {key: OUT / (key + '-Schematic.pdf') for key in BOOKS}
    extras = set(OUT.rglob('*-Schematic.pdf')) - set(outputs.values())
    if extras:
        raise ValueError(f'Review stale exports before removal: {extras}')
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        stale = []
        for key, names in BOOKS.items():
            plots = [export(roots[name], tmp) for name in names]
            volume = outputs[key]
            fresh = tmp / volume.name
            bind(key, plots, fresh)
            with fitz.open(fresh) as doc:
                sheets = [s for _, children in plots for s in children]
                if len(doc) != len(sheets) + int(key in CAPTIONS):
                    raise ValueError(f'Page count mismatch in {key}')
                for n, name in enumerate(sheets, int(key in CAPTIONS)):
                    if re.findall(r'\b([\w-]+\.kicad_sch)\b', doc[n].get_text())[:1] != [name]:
                        raise ValueError(f'Missing {name} from {key}')
            print(f'{key}: {len(sheets)} sheets')
            if args.check and (not volume.is_file() or signature(volume) != signature(fresh)):
                stale.append(volume.name)
        if stale:
            raise SystemExit(f'Missing or changed exports: {stale}')
        if args.write:
            for volume in outputs.values():
                volume.parent.mkdir(exist_ok=True)
                shutil.copyfile(tmp / volume.name, volume)
    print(f'{len(roots)} projects, {len(files)} sheets. Engineering HOLD.')


if __name__ == '__main__':
    main()
