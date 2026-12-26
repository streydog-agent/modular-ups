"""Package the review and run each standard-library audit from the extracted bundle."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

DTC = Path('studies/design-to-cost')
ROOT = Path(__file__).resolve().parents[3]
CHECKS = ('boards/review.py','hardware/check.py','power/verify.py','rollup/review.py',
          'challenge/check.py','report/build.py')
INTRO = """Compact UPS · one-kit design-to-cost review · 26 Dec 2026 · USD · HOLD

Open studies/design-to-cost/index.html in a browser. The reader runs offline.
See studies/design-to-cost/README.md for the recommendation and six audit commands.
The standalone CSV is identical to studies/design-to-cost/rollup/Prices.csv.
Filter base=1 OR trial=1. Never total the entire file or sum the two baskets.
rollup/Core.csv is the separate stock-count comparison. challenge/ contains
independent checks, including duty and reactor alternatives.

The ZIP includes the inputs required for these six checks, C01 reference files
and the signoff record. Other project links require a checkout of modular-ups at
b1c11a6. No price or quantity authorizes purchase, fabrication or operation.
"""


def files():
    paths = [ROOT/DTC/'README.md',ROOT/DTC/'index.html']
    for sub in ['boards','hardware','power','rollup','challenge','report']:
        paths.extend(p for p in (ROOT/DTC/sub).iterdir() if p.is_file() and
                     (p.suffix in {'.md','.py','.csv'} or p.name == 'reader.html.in'))
    for pattern in ['engineering/Signoff.csv','manufacturing/purchasing/*.csv','manufacturing/purchasing/README.md',
                    'manufacturing/pcba/Inventory.csv','manufacturing/pcba/HOLD/*/Assembly.csv',
                    'manufacturing/pcba/HOLD/*/Drill.csv','manufacturing/pcba/HOLD/*/Pads.csv',
                    'consolidation/source-integration/ViaTrial.csv','compact-kit/Deployed.csv',
                    'studies/safety-rails/Loads.csv','manufacturing/harnesses/Cuts.csv',
                    'manufacturing/harnesses/Fanouts.csv','manufacturing/custom-parts/*.csv',
                    'manufacturing/custom-parts/*.md','manufacturing/custom-parts/Drawings.pdf',
                    'manufacturing/custom-parts/L501.FCStd','manufacturing/custom-parts/L501.step']:
        found = list(ROOT.glob(pattern))
        if not found:
            raise FileNotFoundError(pattern)
        paths.extend(found)
    payload = {p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
    payload['START-HERE.txt'] = INTRO.encode('utf-8')
    payload['SHA256SUMS.txt'] = ''.join(f'{sha256(b).hexdigest()}  {k}\n' for k,b in sorted(payload.items())).encode()
    return payload


def package(dst):
    dst.mkdir(parents=True, exist_ok=True)
    payload = files()
    with TemporaryDirectory() as temp:
        archive = Path(temp)/'Design-to-Cost.zip'
        with ZipFile(archive,'w') as z:
            for name, body in sorted(payload.items()):
                z.writestr(ZipInfo(name,(2026,12,26,0,0,0)),body,compress_type=ZIP_DEFLATED,compresslevel=9)
        unpack = Path(temp)/'unpacked'
        with ZipFile(archive) as z:
            if z.testzip() or z.namelist() != sorted(payload):
                raise ValueError('corrupt ZIP')
            z.extractall(unpack)
        for name, body in payload.items():
            if (unpack/name).read_bytes() != body:
                raise ValueError(name)
        for checker in CHECKS:
            subprocess.run([sys.executable,'-B',str(DTC/checker)],cwd=unpack,check=True)
        outputs = {'Design-to-Cost.html':payload[str(DTC/'index.html')],
                   'Supplier-Prices.csv':payload[str(DTC/'rollup/Prices.csv')],
                   archive.name:archive.read_bytes()}
        for name, body in outputs.items():
            (dst/name).write_bytes(body)
            print(name,len(body),sha256(body).hexdigest())


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: package.py OUTPUT_DIRECTORY')
    package(Path(sys.argv[1]).resolve())
