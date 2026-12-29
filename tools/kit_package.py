"""Assemble or verify the current distributed kit for offline design review."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from html import escape, unescape
from html.parser import HTMLParser
import io
from pathlib import Path, PurePosixPath
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'physical/Package'
sys.path.insert(0, str(PACKAGE))
from manual import owner_guide

TOP = 'Modular-UPS-450/'
BOARDS = {'Power': 3, 'Control': 3, 'Inverter': 1}
VIEWER = 'Modular-UPS.html'
BOOK = 'Purchasing.xlsx'
MANUAL = 'User-Manual.pdf'
EXTERNAL = {'Boards/SHA256SUMS', VIEWER, BOOK}
CURRENT = {
    'README.md', 'docs/User-Manual.md', 'docs/Signoff.csv', 'docs/requirements.md',
    'docs/interfaces.csv', 'docs/relay-pairs.csv', 'docs/characterization.md', 'docs/handoff.md',
    'docs/relay-450.md', 'docs/roadmap.md', 'docs/fixture-permissions.md', 'docs/implementation-plan.md',
    'electronics/Footprints-COPYRIGHT', 'electronics/Symbols-COPYRIGHT',
    'firmware/sync/station.v', 'verification/distributed/timing/reference.v',
    'verification/distributed/review/LoadEnable.md', 'verification/distributed/review/Master.md',
    'verification/distributed/review/inverter.py', 'verification/distributed/review/master.py',
    'physical/Case/Viewer/README.md', 'physical/Package/Inputs.csv',
    'physical/Package/README.md', 'physical/Package/review.css',
}


def selected(name):
    """Include the issued design. Keep prior copper and alternative studies in Git."""
    if name in CURRENT:
        return True
    if name.startswith('physical/'):
        return not name.startswith(('physical/Package/', 'physical/Case/Viewer/',
                                    'physical/Control/Review/First', 'physical/Control/Review/Second',
                                    'physical/Control/Review/Third'))
    if name.startswith(('electronics/Power/', 'electronics/Control/', 'electronics/Interconnect/',
                        'electronics/Inverter/', 'electronics/drawings/')):
        return not name.endswith('.kicad_pcb') and '/archive/' not in name
    return (name.startswith('firmware/controls/ripple/') or
            re.fullmatch(r'firmware/controls/[^/]+\.[ch]', name) is not None)


def require(condition, why):
    if not condition:
        raise ValueError(why)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def rows(path):
    with path.open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source))


def stream(item):
    return item.open('rb') if isinstance(item, Path) else io.BytesIO(item)


def digest(item):
    with stream(item) as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def add(files, name, item):
    parts = PurePosixPath(name)
    require(name not in files and name == str(parts) and not parts.is_absolute() and
            '..' not in parts.parts and not re.search(r'[\\:*?"<>|\x00-\x1f]', name), name)
    if isinstance(item, Path):
        require(item.is_file() and not item.is_symlink(), f'Expected regular file {name}')
    files[name] = item.encode() if isinstance(item, str) else item


def sources(args, sha):
    files = {}
    for path in git('ls-tree', '-r', '--name-only', sha).splitlines():
        if selected(path):
            add(files, path, ROOT / path)
    require(CURRENT <= files.keys(), f'Missing sources {CURRENT - files.keys()}')
    add(files, VIEWER, args.viewer)
    add(files, BOOK, args.workbook)
    for path in sorted(args.boards.rglob('*')):
        require(not path.is_symlink(), path)
        if path.is_file():
            add(files, 'Boards/' + path.relative_to(args.boards).as_posix(), path)

    locks = rows(PACKAGE / 'Inputs.csv')
    require({row['Artifact'] for row in locks} == EXTERNAL and len(locks) == len(EXTERNAL), 'Inputs')
    for row in locks:
        source = row['Source_commit']
        require(re.fullmatch('[0-9a-f]{40}', source), source)
        git('merge-base', '--is-ancestor', source, sha)
        require(digest(files[row['Artifact']]) == row['SHA256'], row['Artifact'])
    board_files = {'Boards/SHA256SUMS'}
    for line in files['Boards/SHA256SUMS'].read_text().splitlines():
        expected, name = line.split('  ')
        path = 'Boards/' + name
        require(path not in board_files and digest(files[path]) == expected, path)
        board_files.add(path)
    require(board_files == {p for p in files if p.startswith('Boards/')}, 'Unexpected board files')

    # Copy from the intact board ZIPs so the shortcuts cannot drift from the inspection files.
    for board in BOARDS:
        with ZipFile(files[f'Boards/{board}-review.zip']) as archive:
            for member in (f'{board}-fabrication.pdf', 'Assembly/SMT-BOM.csv', 'Assembly/SMT-CPL.csv'):
                add(files, f'Drawings/{board}/' + posixpath.basename(member), archive.read(member))
    return files


def preflight(files):
    """Bind the quick links and exchange records to the actual kit being packaged."""
    def check(path, row):
        require(digest(files[path]) == row['SHA256'], path)
        if 'Bytes' in row:
            require(files[path].stat().st_size == int(row['Bytes']), path)
        require(row.get('State', 'HOLD') == 'HOLD', path)

    for table, count in [('Boards/Freeze/Inputs.csv', 298), ('physical/Station/Basis.csv', 221),
                         ('physical/Load/Basis.csv', 27), ('physical/Case/Exchange/Sources.csv', 39)]:
        records = rows(files[table])
        require(len(records) == count, table)
        for row in records:
            path = ('physical/' + row['Path_from_physical'] if 'Path_from_physical' in row
                    else row.get('File', row.get('Repository_path')))
            check(path, row)
    for model in ('Case', 'Station', 'Harness', 'Load'):
        folder = f'physical/{model}/Exchange/'
        for row in rows(files[folder + 'Envelopes.csv']):
            check(folder + row['Path'], row)
    case = 'physical/Case/Exchange/'
    readback = rows(files[case + 'Readback.csv'])
    for row in readback:
        check('physical/Case/Kit.FCStd' if row['Format'] == 'FCStd'
              else case + row['Posture'] + '.step.gz', row)
    require(Counter((r['Format'], r['Posture'], int(r['Solids'])) for r in readback) ==
            Counter((kind, pose, n) for kind in ['FCStd', 'STEP']
                    for pose, n in [('Packed', 17774), ('Deployed', 17798)]), 'Kit readback')
    require(Counter(r['Posture'] for r in rows(files[case + 'Poses.csv'])) ==
            {'Packed': 83, 'Deployed': 86}, 'Kit poses')
    require({s for s in files if s.endswith('.kicad_pcb')} ==
            {f'physical/{b}/{b}.kicad_pcb' for b in BOARDS}, 'Unexpected PCB')
    for ext, count in [('.FCStd', 4), ('.dxf', 146), ('.kicad_sch', 39), ('.kicad_pro', 7)]:
        require(sum(name.endswith(ext) for name in files) == count, ext)
    stages = rows(files['docs/Signoff.csv'])
    require([r['decision'] for r in stages] == ['PENDING'] + ['HOLD'] * 5 and
            [r['ceiling_now'] for r in stages] == ['0 J electrical', '0 serialized units'] + ['0 J'] * 4,
            'Release register changed. Review the hold wording.')
    directories = {str(q) for p in files for q in PurePosixPath(p).parents}
    local = 0
    for name, path in files.items():
        if not name.endswith(('.kicad_pcb', '.kicad_mod', '/sym-lib-table', '/fp-lib-table')):
            continue
        parent = posixpath.dirname(name)
        if name.endswith('.kicad_mod'):
            parent = posixpath.dirname(parent)
        for atom in re.findall(r'\((?:model|uri)\s+("[^"]+"|[^()\s]+)', path.read_text()):
            ref = atom.strip('"')
            if re.match(r'\$\{KICAD9_(3DMODEL|FOOTPRINT|SYMBOL)_DIR\}/', ref):
                continue
            target = posixpath.normpath(posixpath.join(parent, ref.removeprefix('${KIPRJMOD}/')))
            require(target in files or target in directories, f'{name} refers outside the kit to {ref}')
            local += 1
    print(f'Checked 298 frozen board paths, 221 Station and 27 Load inputs, 39 Kit sources, '
          f'169 poses, four native CAD files and {local} local KiCad references.')


def board_links():
    return '\n'.join(f'''<article>
  <h3><a href="physical/{b}/README.html">{b}</a> × {count}</h3>
  <p><a href="electronics/drawings/{b}-Schematic.pdf">Schematic PDF</a> ·
  <a href="electronics/{b}/{b}.kicad_pro">Schematic project</a> ·
  <a href="physical/{b}/{b}.kicad_pcb">PCB</a> · <a href="physical/{b}/{b}.step">STEP</a></p>
  <p><a href="Drawings/{b}/{b}-fabrication.pdf">Fabrication PDF</a> ·
  <a href="Drawings/{b}/SMT-BOM.csv">SMT bill</a> ·
  <a href="Drawings/{b}/SMT-CPL.csv">Placements</a> ·
  <a href="Boards/{b}-review.zip">Full review ZIP</a></p>
</article>''' for b, count in BOARDS.items())


def page(name, title, body, source=''):
    root = '../' * name.count('/')
    if name != 'Start.html':
        link = f'<a href="{source}">Original Markdown</a>' if source else ''
        body = f'''<header id="top" class="mast">
<a href="{root}Start.html">← Modular UPS &nbsp; / &nbsp; Start</a>
<span>DESIGN REVIEW &nbsp; · &nbsp; HOLD</span></header>
<main>{body}</main>
<footer class="return"><a href="{root}Start.html">Start</a>
<a href="{root}index.html">All files</a>{link}<a href="#top">Back to top</a></footer>'''
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Modular UPS</title>
<link rel="stylesheet" href="{root}physical/Package/review.css">
</head><body class="{'home' if name == 'Start.html' else 'document'}">
{body}
</body></html>
'''


def relative(name, url):
    return posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(url.path))) if url.path else name


def article(name, included):
    """Render GFM with local navigation. Preserve raw Markdown for checkout references."""
    def link(match):
        raw, label = match.groups()
        url = urlsplit(unescape(raw))
        if url.scheme or url.netloc:
            require(url.scheme in ('http', 'https', 'mailto'), raw)
            return f'<a class="external" href="{raw}">{label}</a>'
        target = relative(name, url)
        if target.endswith('.md'):
            target = target[:-3] + '.html'
        if target not in included:
            index = posixpath.normpath(target + '/index.html')
            if index not in included:
                require((ROOT / relative(name, url)).exists(), f'{name} missing source {raw}')
                return f'<span title="{raw}">{label}<small>Git source</small></span>'
            target = index
        dest = posixpath.relpath(target, posixpath.dirname(name) or '.')
        href = url._replace(path=dest).geturl()
        return f'<a href="{escape(href)}">{label}</a>'

    source = (ROOT / name).read_text()
    title = source.splitlines()[0].lstrip('# ')
    body = subprocess.check_output(
        ['pandoc', '--from=gfm-raw_html', '--to=html5', '--wrap=none'],
        input=source, text=True)
    body = re.sub(r'<a href="([^"]+)"[^>]*>(.*?)</a>', link, body, flags=re.DOTALL)
    body = body.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')
    return page(name[:-3] + '.html', title, body, posixpath.basename(name))


def add_pages(files, sha):
    home = (PACKAGE / 'start.html').read_text().replace('@@SHA@@', sha[:12]).replace('@@BOARDS@@', board_links())
    add(files, 'Start.html', page('Start.html', 'Design review', home))
    pandoc = subprocess.check_output(['pandoc', '--version'], text=True).splitlines()[0]
    add(files, 'Revision.txt', f'''Modular UPS · distributed 450 · engineering HOLD · 0 units · 0 J
Review the complete kit from Start.html after extraction.
Source revision {sha}
Documentation rendered with {pandoc}.
External inputs are listed in physical/Package/Inputs.csv.
SHA256SUMS covers all files except itself.
''')
    # The independently audited Boards tree must stay exactly as issued.
    docs = sorted(n for n in files if n.endswith('.md') and not n.startswith('Boards/'))
    pages = {n[:-3] + '.html' for n in docs}
    included = set(files) | pages | {'SHA256SUMS', MANUAL}
    folders = defaultdict(set)
    for name in sorted(included):
        path = PurePosixPath(name)
        directory = path.parent
        if path.parts[0] == 'Boards':
            folders['.'].add(name)
            continue
        folders[str(directory)].add(path.name)
        while directory != PurePosixPath('.'):
            folders[str(directory.parent)].add(directory.name + '/')
            directory = directory.parent
    for directory, items in sorted(folders.items()):
        name = posixpath.normpath(directory + '/index.html')
        title = 'All files' if directory == '.' else directory
        back = '' if directory == '.' else '<p><a href="../index.html">↑ Parent folder</a></p>'
        links = []
        for item in sorted(items, key=lambda i: (not i.endswith('/'), i.casefold())):
            uri = item + 'index.html' if item.endswith('/') else item
            links.append(f'<li><a href="{escape(uri)}">{escape(item)}</a></li>')
        body = f'<h1>{escape(title)}</h1>{back}<ul class="listing">' + '\n'.join(links) + '</ul>'
        add(files, name, page(name, title, body))
        included.add(name)
    for name in docs:
        html = article(name, included)
        if name == 'docs/User-Manual.md':
            add(files, MANUAL, owner_guide(html.encode()))
            nav = ('<nav class="jump" aria-label="Manual"><a href="../User-Manual.pdf">Print PDF</a>'
                   '<a href="#before-installation">Installation</a><a href="#identify-the-parts">Parts</a>'
                   '<a href="#controls-and-faults">Faults</a><a href="#cold-plug-removal">Removal</a>'
                   '<a href="#repacking">Repacking</a></nav>')
            html = html.replace('</h1>', '</h1>' + nav, 1)
        add(files, name[:-3] + '.html', html)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == 'id':
                require(value not in self.ids, f'Duplicate anchor {value}')
                self.ids.add(value)
            if key in ('href', 'src'):
                self.links.append((tag, value))


def check_links(files):
    pages = {}
    total = 0
    for name in files:
        if name.endswith('.html') and name != VIEWER:
            pages[name] = Links()
            pages[name].feed(files[name].decode())
            pages[name].close()
    for name, document in pages.items():
        for tag, value in document.links:
            url = urlsplit(value)
            if url.scheme or url.netloc:
                require(tag == 'a' and url.scheme in ('http', 'https', 'mailto'), value)
                continue
            target = relative(name, url)
            require(target in files, f'{name} missing {value}')
            if url.fragment and target in pages:
                require(unquote(url.fragment) in pages[target].ids, f'{name} missing {value}')
            total += 1
    print(f'Checked {total} internal links and resources on {len(pages)} offline pages.')


def verify(path, files):
    with ZipFile(path) as archive:
        require(archive.namelist() == [TOP + name for name in sorted(files)], 'Unexpected contents')
        manifest = []
        for name, item in sorted(files.items()):
            with archive.open(TOP + name) as member:
                actual = hashlib.file_digest(member, 'sha256').hexdigest()
            require(actual == digest(item), name)
            if name != 'SHA256SUMS':
                manifest.append(f'{actual}  {name}\n')
        require(archive.read(TOP + 'SHA256SUMS') == ''.join(manifest).encode(), 'Archive manifest')
        size = sum(f.file_size for f in archive.infolist())
    print(f'Matched {len(files)} members, {size:,} bytes before compression.')


def build(path, files):
    with ZipFile(path, 'w') as archive:
        for name, item in sorted(files.items()):
            info = ZipInfo(TOP + name)  # Fixed timestamp. No machine paths or changing metadata.
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith('.sh') else 0o100644) << 16
            if not name.endswith(('.gz', '.FCStd', '.zip', '.xlsx', '.jpg', '.png')):
                info.compress_type = ZIP_DEFLATED
            with stream(item) as source, archive.open(info, 'w') as member:
                shutil.copyfileobj(source, member, 1024 * 1024)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('boards', 'workbook', 'viewer', 'output'):
        parser.add_argument('--' + arg, required=True, type=Path)
    parser.add_argument('--verify', action='store_true', help='Compare an existing archive and checksum.')
    args = parser.parse_args()
    output = args.output.resolve()
    require(output.suffix == '.zip' and not output.is_relative_to(ROOT) and
            not output.is_relative_to(args.boards.resolve()), 'Use a separate ZIP output location.')
    sha = git('rev-parse', 'HEAD')
    git('diff', '--quiet', sha, '--')
    files = sources(args, sha)
    preflight(files)
    add_pages(files, sha)
    add(files, 'SHA256SUMS', ''.join(f'{digest(item)}  {name}\n' for name, item in sorted(files.items())))
    require(len({n.casefold() for n in files}) == len(files), 'Case collision')
    check_links(files)
    checksum = output.with_name(output.name + '.sha256')
    manual = output.with_name(MANUAL)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        path = output if args.verify else Path(temp) / output.name
        if not args.verify:
            build(path, files)
        verify(path, files)
        git('diff', '--quiet', sha, '--')
        require(git('rev-parse', 'HEAD') == sha, 'Checkout moved during verification.')
        line = f'{digest(path)}  {output.name}\n'
        if args.verify:
            require(checksum.read_text() == line, checksum)
            require(manual.read_bytes() == files[MANUAL], MANUAL)
        else:
            (Path(temp) / checksum.name).write_text(line)
            (Path(temp) / MANUAL).write_bytes(files[MANUAL])
            path.replace(output)
            (Path(temp) / checksum.name).replace(checksum)
            (Path(temp) / MANUAL).replace(manual)
        print(f'{sha} · {output.stat().st_size:,} bytes · HOLD')
        print(line, end='')


if __name__ == '__main__':
    main()
