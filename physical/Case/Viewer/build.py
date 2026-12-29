"""Package the online viewer and a self-contained copy for offline review."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent


def package(model, www, offline, revision):
    fallback = (HERE.parent/'Views'/'Deployed.png').read_bytes()
    page = (HERE/'template.html').read_text()
    page = page.replace('<!-- REVISION -->', escape(revision))
    page = page.replace('/* STYLES */', (HERE/'viewer.css').read_text())
    page = page.replace('/* SCRIPT */', (HERE/'viewer.js').read_text())
    filename = 'scene-' + sha256(model).hexdigest()[:12] + '.bin'
    page = page.replace('/* MODEL */', filename)
    www.mkdir(parents=True, exist_ok=True)
    (www/filename).write_bytes(model)
    (www/'Deployed.png').write_bytes(fallback)
    (www/'index.html').write_text(page.replace('/* DATA */', '').replace('/* FALLBACK */', 'Deployed.png'))
    offline.parent.mkdir(parents=True, exist_ok=True)
    embedded = page.replace('/* DATA */', b64encode(model).decode('ascii'))
    image = 'data:image/png;base64,' + b64encode(fallback).decode('ascii')
    offline.write_text(embedded.replace('/* FALLBACK */', image))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('www', type=Path)
    parser.add_argument('offline', type=Path)
    parser.add_argument('--revision', required=True, help='CAD revision used to generate these facets')
    args = parser.parse_args()
    package(args.model.read_bytes(), args.www, args.offline, args.revision)
