"""Compare engineering artifacts with the original snapshot, without rewriting it."""
import hashlib
from pathlib import Path
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
UUID = rb'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
DATE = rb'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z?'


def pcb(raw):
    # KiCad 9 can sort independent board records by regenerated UUID.
    data = re.sub(rb'\(uuid "'+UUID+rb'"\)', b'(uuid)', raw)
    lines = re.split(rb'\n(?=\t\(|\)\s*$)',data)
    return lines[0],sorted(lines[1:-1]),lines[-1]


def geometry(file):
    with ZipFile(file) as archive:
        xml = re.sub(rb'<Uuid value="'+UUID+rb'"/>',b'<Uuid/>',archive.read('Document.xml'))
        xml = re.sub(DATE,b'DATE',xml)
        xml = re.sub(rb'(<Object type="[^"]+" name="[^"]+") id="[0-9]+"',rb'\1',xml)
        solids = {s:hashlib.sha256(archive.read(s)).digest() for s in archive.namelist() if s.endswith('.brp')}
    if not solids: raise ValueError('no shapes in '+str(file))
    return xml,solids


def step(path):
    # This FreeCAD STEP dialect emits stable geometric entity numbers and an
    # unordered presentation suffix. Match styling to geometry, not just colors.
    from functools import lru_cache
    data = path.read_bytes().split(b'\nDATA;\n',1)[1]
    marker = b'MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION'
    if marker not in data:
        return data,[]
    first = data.rindex(b'\n#',0,data.index(marker))
    body = re.sub(rb"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[0-9]+'", b"NEXT_ASSEMBLY_USAGE_OCCURRENCE(''", data[:first])
    body = re.sub(rb'\n *',b'',body)
    suffix = re.sub(rb'\n *',b'',data[first:])
    style = dict(re.findall(rb'(#\d+) = ([^;]+);', suffix))

    @lru_cache(None)
    def expand(key):
        if key not in style:
            return key
        return re.sub(rb'#\d+',lambda m: expand(m.group(0)),style[key])
    # The grouping of STYLED_ITEM references in a presentation is unordered.
    # Keep all linked item targets and also check the context multiset.
    items = sorted(expand(k) for k in style if style[k].startswith(b'STYLED_ITEM('))
    contexts = sorted(v.rsplit(b',',1)[-1] for v in style.values() if v.startswith(marker))
    return body,items,contexts


def compare(root,work,mismatches=None):
    from check import preflight
    preflight(work)
    changed, exact = [], 0
    for line in (HERE/'Reference.sha256').read_text().splitlines():
        expected,name = line.split('  ',1)
        a,b = root/name,work/name
        if hashlib.sha256(b.read_bytes()).hexdigest() == expected:
            exact += 1
        elif a.suffix=='.FCStd' and geometry(a)==geometry(b):
            print('Matching FreeCAD document objects and BRep members',name)
        elif a.suffix=='.kicad_pcb' and pcb(a.read_bytes())==pcb(b.read_bytes()):
            print('Matching board records after UUID and order normalization',name)
        elif a.suffix=='.step' and step(a)==step(b):
            print('Matching STEP data',name)
        else:
            changed.append(name)
    if changed:
        if mismatches:
            mismatches.mkdir(mode=0o700, parents=True, exist_ok=False)
        for name in changed:
            raw=(work/name).read_bytes()
            print('REJECT',name,'new SHA256',hashlib.sha256(raw).hexdigest(),flush=True)
            if mismatches:
                output=mismatches/name
                output.parent.mkdir(parents=True,exist_ok=True)
                output.write_bytes(raw)
        raise ValueError('rebuild mismatch '+', '.join(changed))
    print('Matching byte-exact artifacts including native inputs and reference tables',exact)
