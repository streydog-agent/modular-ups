"""Prepare the local land library. Preserve every original pad byte for byte."""
from board import *
from assembly import allowance


# Reuse the project's verified STEP axes. Models are engineering envelopes.
ORIGINAL = {
    'CP_APL90_LH_Straight_P10': ('CP_APL90_LH_Straight_P10', 0),
    'TO-220-3_Horizontal_Bonded': ('STPS30100ST_formed', 0),
    'L_Coilcraft_AGP2923': ('L_Coilcraft_AGP2923', 0),
    'PHP0048C': ('PHP0048C', 0),
    'CSS4J_4026_K_Q01': ('CSS4J', .1),
    'Infineon_PG-TDSON-8_6.15x5.15mm': ('R1_Infineon_PG-TDSON-8_6.15x5.15mm', 0),
}


def children(text):
    level = 0
    quote = escape = False
    start = None
    for i, c in enumerate(text):
        if quote:
            if escape:
                escape = False
            elif c == '\\':
                escape = True
            elif c == '"':
                quote = False
        elif c == '"':
            quote = True
        elif c == '(':
            if level == 1:
                start = i
            level += 1
        elif c == ')':
            level -= 1
            if level == 1:
                yield start,i+1,text[start:i+1]
    assert level==0 and not quote


def derive(raw, model):
    """Only the silkscreen and STEP attachments are project-specific."""
    remove = []
    for start, end, form in children(raw):
        if form.startswith('(model ') or (form.startswith('(fp_') and
                re.search(r'\(layer\s+"[FB]\.SilkS"\)',form)):
            remove.append((start,end))
    for a,b in reversed(remove):
        raw=raw[:a]+raw[b:]
    raw=raw.rstrip()[:-1].rstrip()
    if model:
        path,offset = model
        raw += f'\n  (model "${{KIPRJMOD}}/{path}.step" (offset (xyz 0 0 {offset}))(scale (xyz 1 1 1))(rotate (xyz 0 0 0)))'
    return '\n'.join(line.rstrip() for line in raw.splitlines() if line.strip())+'\n)\n'


def pads(text):
    return [form for _,_,form in children(text) if form.startswith('(pad ')]


def extract(fp, r):
    lib,part = fp.split(':')
    f = pcb.FootprintLoad(str(source(fp).parent),part)
    fab = [bounds(g.GetBoundingBox()) for g in f.GraphicalItems()
           if g.GetLayer()==pcb.F_Fab and isinstance(g,pcb.PCB_SHAPE)]
    x,y,endx,endy = [round((min if i<2 else max)(a[i] for a in fab),4) for i in range(4)]
    contacts = []
    for p in f.Pads():
        if p.GetNumber() or p.GetDrillSizeX():
            a,b,c,e=bounds(p.GetBoundingBox())
            contacts.append([p.GetNumber(),*xy(p.GetPosition()),round(c-a,6),round(e-b,6),
                             p.GetDrillSizeX()/1e6])
    return dict(package=part, model=part, ref=r, mpn=POP[r]['Candidate_MPN'],
                height=allowance(r,fp)[0], fab=[x,y,endx,endy], pads=contacts)


def prepare(folder=HERE):
    models = []
    libs = set()
    for fp in sorted(set(PADS.values())):
        lib,part=fp.split(':')
        libs.add(lib)
        refs=[r for r,f in PADS.items() if f==fp and POP[r]['Population']=='FIT']
        model = None
        if part in ORIGINAL:
            name,z = ORIGINAL[part]
            assert (SCH/'Shapes'/(name+'.step')).exists()
            model = ('../../electronics/Power/Shapes/'+name,z)
        elif refs:
            model = ('Shapes/'+part,0)
            models.append(extract(fp,refs[0]))
            if part == 'CP_Radial_D10.0mm_P5.00mm':
                models.append(dict(extract(fp,'C9654'),model='25SEPF220M'))
        dest = folder/(lib+'.pretty')/(part+'.kicad_mod')
        dest.parent.mkdir(parents=True, exist_ok=True)
        original = source(fp).read_text()
        local = derive(original,model)
        assert pads(local)==pads(original) and pads(local), fp
        dest.write_text(local)
    table = ['(fp_lib_table','  (version 7)']
    for lib in sorted(libs):
        table.append(f'  (lib (name "{lib}")(type "KiCad")(uri "${{KIPRJMOD}}/{lib}.pretty")'
                     '(options "")(descr "Power layout, board-local artwork and model"))')
    (folder/'fp-lib-table').write_text('\n'.join(table)+'\n)\n')
    return models


if __name__=='__main__':
    # An optional output path passes package coordinates to the CadQuery interpreter.
    rows=prepare()
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(rows, indent=2)+'\n')
