"""Export S01 only. Never substitute the whole-kit Station facets for a new exchange."""
from argparse import ArgumentParser
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from datum import Frame, Model, PHYSICAL, STATION, bounds, numbers, rows
from facets import shell
from sources import board, digest, unwrap


def exchange(path, name, index):
    meta, = [r for r in rows(path.parent/'Envelopes.csv') if r['Component'] == name]
    assert digest(path) == meta['SHA256'] and path.name == meta['Path'], path
    if name == 'Station' and meta['SHA256'] == '139c17b8f1e8aa43cc2ef751195ac51ff788adee9a0ed648d3b82780ba90ce53':
        raise ValueError('The old 489-part station predates the installed harness. Use the wired exchange.')
    entries = [r for r in rows(index) if r['Assembly'] == name]
    assert len(entries) == int(meta['Entries']), name
    source = unwrap(path)
    assert len(source.Solids) == int(meta['Solids']), name
    model = Model(name)
    for row, part in zip(entries, source.childShapes(), strict=True):
        key = row['Instance']
        assert part.isValid() and len(part.Solids) == int(row['Solids']), key
        assert abs(part.Volume-float(row['Volume_mm3'])) < max(.001, 1e-5*part.Volume), key
        expected = (float(row[a+i+'_mm']) for i in '01' for a in 'XYZ')
        assert max(abs(v-u) for v, u in zip(bounds(part), expected)) < .001, key
        model.add(key, row['Description'], part, row['RGB'], row['Material'], part=row['Part'])
    return model, {r['Instance']: r['Group'] for r in entries}, int(meta['Solids'])


def facets(target, board_cache):
    target.mkdir(exist_ok=True, parents=True)
    base = STATION/'Exchange'
    poses = base/'Poses.csv'
    selected = [r for r in rows(poses) if r['Posture'] == 'Deployed'
                and r['Frame'] == 'Row' and r['Instance'].startswith('S01_')]
    parts = {}
    for row in selected:
        name = row['Component']
        assert name not in parts and row['Quantity'] == '1' and row['State'] == 'HOLD'
        parts[name] = (row['Instance'], numbers(Frame.pose(row)), (base/row['Path']).resolve())
    assert set(parts) == {'Station', 'Member', 'VacantRole', 'Engaged', 'Power', 'Control',
                          'Plug', 'stationlock'}
    identity = [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
    assert parts['Station'][1] == identity
    parts['Harness'] = ('S01_Harness', identity, PHYSICAL/'Harness'/'Exchange'/'Harness.step.gz')
    manifest = {}
    for name, (label, pose, path) in parts.items():
        out = target/(name+'.tri')
        if name in ('Power', 'Control'):
            index = STATION/(name+'Colours.csv')
            groups = {}
            solids = int(index.read_text().splitlines()[-1].split(',')[1])
            if board_cache:
                # Case/facets.py binds the native STEP and the Station colour table.
                assert (board_cache/(name+'.source')).read_text() == digest(path)+' '+digest(index)
                shutil.copyfile(board_cache/out.name, out)
            else:
                shell(out, board(name, path, unwrap(path)))
        else:
            index = path.parent/('Parts.csv' if name == 'Harness' else 'StationParts.csv')
            model, groups, solids = exchange(path, name, index)
            shell(out, model)
        manifest[name] = dict(label=label, pose=pose, groups=groups, solids=solids,
                              source=digest(path), index=digest(index), mesh=digest(out))
        print(name, len(groups), 'entries,', solids, 'solids,', digest(path), flush=True)
    (target/'Module.json').write_text(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('--board-cache', type=Path)
    args = parser.parse_args()
    facets(args.target, args.board_cache)
