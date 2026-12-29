"""Installed station loom. One native-coordinate assembly, independent STEP replay."""
import gzip
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from terminals import HERE, F20, FAN, read

# Must be set before importing Part on FreeCAD 1.0. Preserve application defaults.
import FreeCAD as App
_pref = App.ParamGet('User parameter:BaseApp/Preferences/Mod/Part/General')
_curve = _pref.GetInt('WriteSurfaceCurveMode', -1)
_pref.SetInt('WriteSurfaceCurveMode', 1)
from tubes import Part, s
if _curve == -1:
    _pref.RemInt('WriteSurfaceCurveMode')
else:
    _pref.SetInt('WriteSurfaceCurveMode', _curve)
from solid import Model, bounds
from fixtures import write
from joining import workshop
from retention import hardware

DIRECTORY = HERE/'Exchange'
STEP = DIRECTORY/'Harness.step.gz'
LIST = DIRECTORY/'Parts.csv'
META = DIRECTORY/'Envelopes.csv'
COLORS = dict(Red='CA3342', Black='252C39', White='E9EBDA', Blue='3873D9',
              Orange='E58C2E', Yellow='EBD04A', Brown='864C35')
BOX = [a+end+'_mm' for end in ('0', '1') for a in 'XYZ']
TITLE = ['Assembly', 'Group', 'Instance', 'Part', 'Description', 'Material', 'Process',
         'Solids', 'Volume_mm3', *BOX, 'RGB', 'Family', 'Note', 'State']


def generate(solids=None):
    rig = workshop(solids)
    model = Model('Harness')
    ids = {row['Piece']: row['ID'] for row in read(HERE/'Cuts.csv')}
    for key, w in rig.forms.items():
        piece = rig.material[w.piece]
        if w.bare:
            color, stock, family = s.BRASS, 'Tinned copper envelope', 'Metal'
        else:
            color, family = COLORS[piece.color], 'Jacket'
            stock = 'Attached wire' if piece.stock in (F20, FAN) else 'MPPE jacket and wire'
        body = rig[key]
        assert len(body.Solids) == 1
        model.add(key, ids[w.piece]+' · '+(w.pin or w.piece), body.Solids[0], color, stock, 'form',
                  ids[w.piece], group=piece.group, family=family,
                  note=f'{piece.stock.sku} {piece.color} {piece.stock.awg} AWG')
    model.merge(hardware(rig))
    assert not model.strict()
    return model


def rows(model):
    for k, item in model.items.items():
        shape = item.shape
        yield [model.name, item.group, k, item.part, item.label, item.material, item.process,
               len(shape.Solids), round(shape.Volume, 6), *[round(v, 6) for v in bounds(shape)],
               item.color, item.family, item.note, 'HOLD']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def loaded(deep=False):
    data = STEP.read_bytes()
    r, = read(META)
    assert digest(data) == r['SHA256'] and len(data) == int(r['Bytes'])
    with TemporaryDirectory() as d:
        f = Path(d)/'Harness.step'
        f.write_bytes(gzip.decompress(data))
        assembly = Part.read(str(f))
    result = {}
    meta = read(LIST)
    assert len(meta) == int(r['Entries']) == len(assembly.Solids)
    assert len(meta) == int(r['Solids'])
    for rec, shape in zip(meta, assembly.childShapes(), strict=True):
        key = rec['Instance']
        assert key not in result and len(shape.Solids) == int(rec['Solids']) == 1, key
        assert abs(shape.Volume-float(rec['Volume_mm3'])) < .001, key
        assert max(abs(v-float(rec[c])) for v, c in zip(bounds(shape), BOX)) < .0001, key
        assert shape.isValid(), key
        if deep:
            try:
                shape.Solids[0].check(True)
            except Exception as exc:
                raise ValueError(key, str(exc)[:160]) from exc
        result[key] = shape
    return result


def save(model):
    DIRECTORY.mkdir(exist_ok=True)
    write(LIST, TITLE, rows(model))
    with TemporaryDirectory() as d:
        f = Path(d)/'Harness.step'
        model.export(f)
        raw = f.read_bytes()
        assert b'PCURVE(' in raw, 'Use kitstep.py directly in a fresh interpreter before Part'
        data = gzip.compress(raw, compresslevel=6, mtime=0)
    STEP.write_bytes(data)
    body = model.shape
    write(META, ['Component', 'Path', 'Entries', 'Solids', 'Volume_mm3', 'MinX', 'MinY', 'MinZ',
                 'MaxX', 'MaxY', 'MaxZ', 'Bytes', 'SHA256', 'State'],
          [['Harness', STEP.name, len(model.items), len(body.Solids), round(body.Volume, 5),
            *[round(v, 5) for v in bounds(body)], len(data), digest(data), 'HOLD']])


if __name__ == '__main__':
    assert sys.argv[1:] in ([], ['--write'], ['--source'])
    if sys.argv[1:] == ['--write']:
        save(generate())
    if sys.argv[1:] == ['--source']:
        source = generate()
        for current, prior in zip(rows(source), read(LIST), strict=True):
            for col, value in zip(TITLE, current, strict=True):
                if col in BOX+['Volume_mm3']:
                    assert abs(value-float(prior[col])) < .00001, (current[2], col, value, prior[col])
                else:
                    assert str(value)==prior[col], (current[2], col, value, prior[col])
        print('All solids rebuilt from source and matched to exchange index.', flush=True)
    bodies = loaded(deep=True)
    print(len(bodies), 'ordered station wire, termination and support solids')
