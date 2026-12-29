"""Build a mobile display mesh from the same FreeCAD facets as studio.py."""
import argparse
import csv
import gzip
from hashlib import sha256
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkQuadricDecimation
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy


def read_mesh(file):
    with file.open('rb') as fp:
        while line := fp.readline():
            key, part, colour, material, n, m = json.loads(line)
            v = np.frombuffer(fp.read(12*n), '<f4').reshape(-1, 3)
            t = np.frombuffer(fp.read(12*m), '<u4').reshape(-1, 3)
            if not np.isfinite(v).all() or t.max() >= n:
                raise ValueError(f'{file}: invalid mesh {key}')
            yield key, colour, v, t


def reduce_mesh(v, t, fraction, minimum=48):
    """Reduce each part separately so a fastener cannot fuse into a panel."""
    if len(t) <= minimum:
        return v, t
    points = vtkPoints()
    points.SetData(numpy_to_vtk(v, deep=True))
    cells = vtkCellArray()
    cells.SetData(3, numpy_to_vtkIdTypeArray(t.ravel().astype(np.int64), deep=True))
    poly = vtkPolyData()
    poly.SetPoints(points)
    poly.SetPolys(cells)
    simplify = vtkQuadricDecimation()
    simplify.SetInputData(poly)
    simplify.SetTargetReduction(1 - max(minimum/len(t), fraction))
    simplify.VolumePreservationOn()
    simplify.Update()
    out = simplify.GetOutput()
    if out.GetNumberOfPolys() == 0:
        return v, t
    return (vtk_to_numpy(out.GetPoints().GetData()).copy(),
            vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1, 3).copy())


CLIPS = ('JawP', 'JawN', 'OpenP', 'OpenN')
CLIP_PARTS = {'CableArm', 'Grip', 'Jaw', 'Isolated', 'Pivot', 'Pin'}


def moving_detail(group, key, v):
    """Small features and hidden parts disappear only during camera motion."""
    if group in ('Power', 'Control', 'Inverter'):
        return False
    if group == 'Station':
        return key in ('Tray', 'Lid', 'Front', 'Rear', 'StopGuard', 'StopPan',
                       'S9400Mushroom', 'S9400Head', 'S9400Ring', 'S9400Legend',
                       'A_Body', 'B_Body', 'Controls', 'FEC_Plate', 'Door_Panel',
                       'Boot_Receiver', 'UpperFront', 'UpperRear', 'B1401')
    if group in CLIPS:
        return key in CLIP_PARTS
    if group == 'Cap':
        return key in ('Body', 'Cover')
    if group.startswith('Load') or group in ('INV', 'Base', 'Shelf', 'Seats'):
        return np.max(np.ptp(v, axis=0)) > 12
    return True


def encode(parts, origin):
    """Interleave each shape's position, colour and triangle buffers."""
    if not parts:
        return 0, 0, b''
    vertices = np.vstack([v for v, _, _ in parts])
    faces = []
    colours = []
    n = 0
    for v, t, colour in parts:
        faces.append(t+n)
        colours.append(np.tile(np.frombuffer(bytes.fromhex(colour), np.uint8), (len(v), 1)))
        n += len(v)
    faces = np.vstack(faces)
    q = np.rint((vertices-origin)*64)
    if q.min() < 0 or q.max() > 65535 or not np.isfinite(q).all():
        raise ValueError('Vertex outside display range')
    payload = q.astype('<u2').tobytes()+np.vstack(colours).tobytes()
    payload += faces.astype('<u2' if n <= 65535 else '<u4').tobytes()
    return n, len(faces), payload


def mesh(file):
    parts = []
    moving = []
    detail = set()
    for key, colour, v, t in read_mesh(file):
        # The boards behind the station lids include hundreds of thousands of
        # tiny solder pads. Retain the board bodies and tall components.
        if file.stem in ('Power', 'Control', 'Inverter') and colour == 'BCBCBC':
            continue
        fraction = .08
        if key in ('Tray', 'Lid', 'Front', 'Rear', 'Body', 'Base', 'CableArm', 'Grip', 'Jaw', 'Isolated'):
            fraction = .19
        if file.stem.startswith(('Deployed', 'Packed')) or key in ('FG', 'Inlet', 'Outlet'):
            fraction = .055
        if file.stem in ('Power', 'Control', 'Inverter'):
            fraction = .035
        v, t = reduce_mesh(v, t, fraction)
        parts.append((v, t, colour))
        if moving_detail(file.stem, key, v):
            detail.add(key)
            ratio = .26 if file.stem.startswith(('Deployed', 'Packed', 'Fixture')) else .13
            if key in ('Tray', 'Lid', 'Front', 'Rear'):
                ratio = .26
            moving.append((*reduce_mesh(v, t, ratio, 16), colour))
    if file.stem in CLIPS:
        assert detail == CLIP_PARTS, file
    if file.stem.startswith('Heel') and file.stem.endswith('P'):
        assert {'HVBody', 'HVKnob', 'F101', 'FusedLeg', 'SourceLeg'} <= detail, file
    return encode_shape(parts, moving)


def encode_shape(parts, moving):
    vertices = np.vstack([v for v, _, _ in parts])
    minimum = np.floor(vertices.min(axis=0)) - 1
    if moving:
        minimum = np.minimum(minimum, np.floor(np.vstack([v for v, _, _ in moving]).min(axis=0)))
    n, m, payload = encode(parts, minimum)
    n2, m2, reduced = encode(moving, minimum)
    points = (np.rint(vertices*64)/64).astype(np.float64)
    hull = points[ConvexHull(points).vertices]
    return [n, m, minimum.tolist(), hull.ravel().tolist(), n2, m2], payload+reduced


def inventory(folder):
    """Reject stale exchange facets and altered transforms before encoding."""
    ex = Path(__file__).resolve().parents[1]/'Exchange'
    with (ex/'Sources.csv').open(newline='') as f:
        sources = {r['Component']:r['SHA256'] for r in csv.DictReader(f)}
    with (ex/'Poses.csv').open(newline='') as f:
        poses = list(csv.DictReader(f))
    books = json.loads((folder/'Views.json').read_text())
    keys = {r['Component'] for r in poses}
    assert len(keys) == 55 and len(keys & sources.keys()) == 29
    for key in keys & sources.keys():
        stamp = (folder/(key+'.source')).read_text().split()
        assert stamp[0] == sources[key] and set(stamp) <= set(sources.values()), key
    for mode, count in (('Packed',83), ('Deployed',86)):
        assert len(books[mode]) == count
        expected = [row for row in poses if row['Posture']==mode]
        for (label,key,pose,layer), row in zip(books[mode], expected, strict=True):
            assert [label,key,layer] == [row[c] for c in ('Instance','Component','Layer')]
            assert pose == [float(row[c]) for c in 'X Y Z Ux Uy Uz Vx Vy Vz Wx Wy Wz'.split()]
    return books


def placements(books):
    for name in ('Deployed', 'Split', 'Packed', 'Closed'):
        rows = []
        for label, key, pose, layer in books['Deployed' if name == 'Deployed' else 'Packed']:
            # S01 Module carries the full internal board and harness meshes.
            if layer == 'Park' or key in ('Power', 'Control', 'Harness'):
                continue
            if layer == 'Lid' and name != 'Closed':
                continue
            if layer == 'Internal':
                assert key in ('FanoutP', 'FanoutN')
                layer = 'Leads'
            transform = pose.copy()
            if name == 'Split' and layer in ('Leads', 'Tray'):
                transform[0] += 450
                transform[2] -= 87.30
            rows.append([label, key, transform, layer])
        yield name, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('facets', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    layouts = dict(placements(inventory(args.facets)))
    shapes = {}
    data = bytearray()
    for key in sorted({row[1] for rows in layouts.values() for row in rows}):
        shapes[key], payload = mesh(args.facets/(key+'.tri'))
        data.extend(payload)
        print(key, *shapes[key][:2], len(payload), flush=True)
    for name, layout in layouts.items():
        print(name, len(layout), 'placements,', sum(shapes[k][1] for _, k, _, _ in layout),
              'triangles,', sum(shapes[k][5] for _, k, _, _ in layout), 'when moving')
    header = json.dumps([layouts, shapes], separators=(',', ':')).encode()
    packed = struct.pack('<I', len(header))+header+data
    args.target.write_bytes(gzip.compress(packed, compresslevel=7, mtime=0))
    provenance = {'display': sha256(args.target.read_bytes()).hexdigest(),
                  'views': sha256((args.facets/'Views.json').read_bytes()).hexdigest(),
                  'Station': (args.facets/'Station.source').read_text().split()[0],
                  'Harness': (args.facets/'Harness.source').read_text().split()[0]}
    args.target.with_suffix('.sources.json').write_text(json.dumps(provenance, indent=2)+'\n')
    print(len(packed), 'bytes ->', args.target.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
