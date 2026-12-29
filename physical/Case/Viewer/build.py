"""Package the local two-scene viewer and self-contained offline HTML."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def package(model, module_path, fallback, www, offline, revision, module_first):
    module = module_path.read_bytes()
    sources = json.loads(module_path.with_suffix('.sources.json').read_text())
    if sources['display'] != sha256(module).hexdigest():
        raise ValueError('Module display and source hashes disagree')
    www.mkdir(parents=True, exist_ok=True)
    page = (HERE/'template.html').read_text()
    page = page.replace('<!-- REVISION -->', escape(revision))
    for name in ('Station', 'Harness'):
        page = page.replace('<!-- '+name+' -->', escape(sources[name][:8]))
    page = page.replace('/* STYLES */', (HERE/'viewer.css').read_text())
    page = page.replace('/* SCRIPT */', (HERE/'viewer.js').read_text())
    embedded = page
    for key, data, suffix, mime in (
            ('KIT', model, '.bin', ''), ('MODULE', module, '.bin', ''),
            ('KIT_IMAGE', (HERE.parent/'Views'/'Deployed.png').read_bytes(), '.png', 'image/png'),
            ('MODULE_IMAGE', fallback, '.png', 'image/png')):
        filename = key.lower()+'-'+sha256(data).hexdigest()[:12]+suffix
        (www/filename).write_bytes(data)
        marker = '/* '+key+' */'
        page = page.replace(marker, filename)
        payload = 'data:'+mime+';base64,'+b64encode(data).decode('ascii')
        embedded = embedded.replace(marker, payload)
    (www/'index.html').write_text(page.replace('/* DEFAULT */', 'Deployed'))
    offline.parent.mkdir(parents=True, exist_ok=True)
    offline.write_text(embedded.replace('/* DEFAULT */', 'Module' if module_first else 'Deployed'))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('www', type=Path)
    parser.add_argument('offline', type=Path)
    parser.add_argument('--revision', required=True, help='CAD revision for the four kit views')
    parser.add_argument('--module', type=Path, required=True)
    parser.add_argument('--module-image', type=Path, required=True)
    parser.add_argument('--module-first', action='store_true', help='Open the offline copy on S01')
    args = parser.parse_args()
    package(args.model.read_bytes(), args.module, args.module_image.read_bytes(),
            args.www, args.offline, args.revision, args.module_first)
