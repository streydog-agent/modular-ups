"""Create the separately loadable, layered S01 display model."""
from argparse import ArgumentParser
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from mesh import encode_shape, read_mesh, reduce_mesh


def classify(name, key, group):
    """Layer and camera target. Every mechanical part belongs to exactly one layer."""
    if name in ('Power', 'Control'):
        return name, name
    if name == 'Harness':
        if re.match(r'B\d\d_', key):
            return 'Wiring', 'Board links'
        if group in ('P1', 'P2', 'JBAT_P', 'JBAT_N', 'BUS_TAP', 'OUT_F', 'TEE_F'):
            return 'Wiring', 'Power leads'
        return 'Wiring', 'Signal loom'
    if group in ('A rail', 'B rail') and key[2:].startswith('J'):
        return 'Connectors', group
    if group == 'Boot socket' and key.startswith('Boot_J'):
        return 'Connectors', 'Battery'
    if name == 'Plug' and key.startswith('J'):
        return 'Connectors', 'Plug'
    if group == 'Fuse holders':
        return 'Connectors', 'Fuses'
    if group in ('Cooling', 'STOP') or key.startswith(('R41', 'R50', 'TS', 'RT', 'Reset', 'Start')):
        return 'Devices', 'Devices'
    if re.match(r'(?:[AB]_)?S9\d{3}(?:_|$)', key):
        return 'Devices', 'Switches'
    return 'Housing', 'Frame'


def islands(v, t):
    """Decimate separate PCB bodies independently, including each tiny pad."""
    edges = coo_matrix((np.ones(len(t)*2, np.uint8),
                        (np.repeat(t[:, 0], 2), t[:, 1:].ravel())), shape=(len(v), len(v)))
    _, ids = connected_components(edges, directed=False)
    tags = ids[t[:, 0]]
    order = np.argsort(tags, kind='stable')
    for idx in np.split(order, np.flatnonzero(np.diff(tags[order]))+1):
        old, new = np.unique(t[idx].ravel(), return_inverse=True)
        yield v[old], new.reshape(-1, 3)


def detail(layer, key, v, t):
    width = np.ptp(v, axis=0).max()
    if layer in ('Power', 'Control'):
        rest = .065 if key.endswith(('_BCBCBC', '_A5ACB0')) else .25
        minimum, move = 24, width > 4
    elif layer == 'Wiring':
        rest, minimum, move = .065, 62, width > 12
    elif key.endswith('Spring'):
        rest, minimum, move = .005, 100, False
    elif layer == 'Housing':
        rest, minimum, move = .14, 48, width > 17
    else:
        rest, minimum, move = .25, 64, width > 5
    v, t = reduce_mesh(v, t, rest, minimum)
    motion = reduce_mesh(v, t, .14, 18) if move else None
    return (v, t), motion


def export(directory):
    manifest = json.loads((directory/'Module.json').read_text())
    shape_info, layout, payload = {}, [], bytearray()
    for name, row in manifest.items():
        path = directory/(name+'.tri')
        assert sha256(path.read_bytes()).hexdigest() == row['mesh'], path
        batches = defaultdict(lambda: ([], []))
        seen = []
        for key, colour, v, t in read_mesh(path):
            seen.append(key)
            layer, target = classify(name, key, row['groups'].get(key))
            still, moving = batches[layer, target]
            pieces = islands(v, t) if name in ('Power', 'Control') else [(v, t)]
            for vertices, triangles in pieces:
                body, proxy = detail(layer, key, vertices, triangles)
                still.append((*body, colour))
                if proxy:
                    moving.append((*proxy, colour))
        assert not row['groups'] or seen == list(row['groups']), name
        for (layer, target), (still, moving) in batches.items():
            tag = name+' / '+target
            layout.append([target, tag, row['pose'], layer])
            info, data = encode_shape(still, moving)
            shape_info[tag] = info
            payload.extend(data)
            print(tag, layer, len(still), info[1], info[5], 'triangles', flush=True)
    assert len(manifest['Harness']['groups']) == manifest['Harness']['solids'] == 635
    header = json.dumps([{'Module': layout}, shape_info], separators=(',', ':')).encode()
    raw = struct.pack('<I', len(header))+header+payload
    print(sum(row['solids'] for row in manifest.values()), 'source solids,',
          sum(s[1] for s in shape_info.values()), 'resting,',
          sum(s[5] for s in shape_info.values()), 'moving triangles')
    return gzip.compress(raw, compresslevel=7, mtime=0), manifest


def write_scene(target, model, manifest):
    target.write_bytes(model)
    sources = {k: row['source'] for k, row in manifest.items()}
    sources['display'] = sha256(model).hexdigest()
    target.with_suffix('.sources.json').write_text(json.dumps(sources, indent=1)+'\n')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('facets', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    write_scene(args.target, *export(args.facets))
    print(args.target.stat().st_size, 'bytes')
