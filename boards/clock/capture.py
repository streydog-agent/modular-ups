"""Write single-sheet KiCad 9 projects with a pin-typed, local symbol library."""
import csv
import json
import uuid
from pathlib import Path
from design import articles, tail


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'modular-ups/clock/'+str(name)))


def xy(x, y):
    return f'{x*1.27:.4f} {y*1.27:.4f}'


def fx(z, side='', hidden=False, bold=False):
    return (f'(effects (font (size {z} {z})'+('(bold yes)' if bold else '')+')'
            + (f'(justify {side})' if side else '')+('(hide yes)' if hidden else '')+')')


def prop(key, value, x=0, y=0, hide=False):
    return f'(property "{key}" "{value}" (at {xy(x,y)} 0) {fx(1.22,hidden=hide)})'


def lib(p):
    kind = p.ref[0]
    pins = p.pins()
    common = '(exclude_from_sim no)(in_bom yes)(on_board yes)'
    style = '(pin_names (offset 0.9))'
    stroke = '(stroke(width 0.254)(type default))'
    pts = {}
    if kind in 'CR':
        style = '(pin_names(hide yes))(pin_numbers(hide yes))'
        pts = {'1': (-6, 0), '2': (6, 0)}
        art = '(rectangle(start -3.81 1.27)(end 3.81 -1.27)'+stroke+'(fill(type none)))'
        if kind == 'C':
            art = ''.join(f'(polyline(pts(xy {a} {b})(xy {c} {d})){stroke}(fill(type none)))'
                          for a,b,c,d in ((-3.81,0,-.64,0),(.64,0,3.81,0),(-.64,1.8,-.64,-1.8),(.64,1.8,.64,-1.8)))
        top = bottom = 2.5
    else:
        half = len(pins) if kind == 'J' else len(pins)//2
        for i, pn in enumerate(pins):
            pts[pn] = (-14, -i*4) if i < half else (14, -(len(pins)-1-i)*4)
        w = 11 if kind != 'J' else -1
        art = f'(rectangle(start {xy(-11,2)})(end {xy(w,2-4*half)}){stroke}(fill(type background)))'
        if kind == 'J':
            for i in range(half):
                art += f'(circle(center {xy(-3,-4*i)})(radius 0.6){stroke}(fill(type none)))'
        top = 4
        bottom = half*4
    key = 'Block_'+p.ref
    st = f'(symbol "Clock:{key}"{style}{common}'+prop('Reference','TP' if kind=='T' else kind,0,top)+prop('Value',p.value,0,-bottom)
    st += prop('Footprint',p.footprint,hide=True)+prop('Datasheet','',hide=True)
    st += f'(symbol "{key}_0_1" {art})(symbol "{key}_1_1"'
    for pn, (name, net, typ) in pins.items():
        x, y = pts[pn]
        st += (f'(pin {typ} line (at {xy(x,y)} {180 if x>0 else 0})(length 3.81)'
               f'(name "{name}" {fx(1.05)})(number "{pn}" {fx(1.0)}))')
    return st+'))', pts, top, bottom


def sheet(a):
    root = uid(a.key)
    rows = [f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{root}")(paper "A4")',
            f'(title_block(title "{a.title}")(rev "L3.2 / 10 A")(company "Modular UPS   /   Phase 4 routing study")',
            '(comment 1 "UNPOWERED    /    NO FABRICATION OR ASSEMBLY"))',
            '(lib_symbols '+'\n'.join(lib(p)[0] for p in a.parts)+')']

    def u(txt):
        return f'(uuid "{uid(a.key+"/"+txt)}")'

    def text(x, y, txt, size=1.26, bold=False):
        rows.append(f'(text "{txt}" (exclude_from_sim no)(at {xy(x,y)} 0){fx(size,"left",bold=bold)}{u(txt)})')

    text(11, 14, a.title, 2.6, True)
    text(11, 19, '10 A system baseline    /    Review only    /    Do not fabricate or power', 1.34)
    for x, title in zip((11,86,161),a.headers):
        text(x, 25, title, 1.6, True)
        rows.append(f'(polyline(pts(xy {xy(x,28)})(xy {xy(x+60,28)}))'
                    f'(stroke(width 0.4)(type default)(color 36 111 124 1))(fill(type none)){u(title+"rule")})')
    for i, note in enumerate(a.notes):
        text(11, 128+i*4, note)
    if a is tail:
        for i, line in enumerate(('1    Vacant    /    5 V', '2    A    /    J1806.1', '3    B    /    J1806.2', '4    Vacant    /    return')):
            text(161, 47+i*5, line, 1.5)
    for p in a.parts:
        x,y = p.sch
        _, pts, top, bottom = lib(p)
        st = (f'(symbol(lib_id "Clock:Block_{p.ref}")(at {xy(x,y)} 0)(unit 1)'
              f'(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no){u(p.ref)}')
        cx = x-6 if p.ref.startswith('J') else x
        st += prop('Reference',p.ref,cx,y-top)+prop('Value',p.value,cx,y+bottom)
        st += prop('Footprint',p.footprint,x,y,True)+prop('Datasheet','',x,y,True)
        for pn in pts:
            st += f'(pin "{pn}"{u(p.ref+"/"+pn)})'
        st += f'(instances(project "{a.key}"(path "/{root}"(reference "{p.ref}")(unit 1)))))'
        rows.append(st)
        for pn, (dx,dy) in pts.items():
            net = p.pins()[pn][1]
            i = p.ref+'_'+pn
            if net == '-':
                rows.append(f'(no_connect(at {xy(x+dx,y-dy)}){u(i)})')
            else:
                X, Y = x+dx+(3 if dx>0 else -3), y-dy
                rows.append(f'(wire(pts(xy {xy(x+dx,Y)})(xy {xy(X,Y)}))(stroke(width 0)(type default)){u(i)})')
                rows.append(f'(label "{net}"(at {xy(X,Y)} {0 if dx>0 else 180})'
                            +fx(1.11,"left" if dx>0 else "right")+u(i+'label')+')')
    rows.append('(sheet_instances(path "/"(page "1")))(embedded_fonts no))')
    Path(a.key+'.kicad_sch').write_text('\n'.join(rows)+'\n')
    pro = {
        "meta": {"filename": a.key+".kicad_pro", "version": 1},
        "board": {"design_settings": {"rules": {
            "min_clearance": 0.20, "min_track_width": 0.20,
            "min_via_diameter": 0.60, "min_through_hole_diameter": 0.30,
            "min_via_annular_width": 0.15, "min_copper_edge_clearance": 0.50,
            "min_text_height": 0.80, "min_silk_clearance": 0.10, "min_text_thickness": 0.12,
        }}},
        "net_settings": {"classes": [{
            "name": "Default", "clearance": 0.20, "track_width": 0.25,
            "via_diameter": 0.65, "via_drill": 0.30, "diff_pair_width": 0.25,
            "diff_pair_gap": 0.50,
        }], "meta": {"version": 3}},
    }
    Path(a.key+'.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')


def capture():
    libs = ['(kicad_symbol_lib (version 20241209)(generator "kicad_symbol_editor")']
    fps = set()
    parts_file = Path('parts.csv')
    with parts_file.open('w') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow('Board Reference Candidate Footprint X_mm Y_mm Angle_deg Function Release'.split())
        for a in articles:
            sheet(a)
            for p in a.parts:
                libs.append(lib(p)[0].replace('Clock:Block_','Block_'))
                fps.add(p.footprint.split(':')[0])
                out.writerow([a.key,p.ref,p.value,p.footprint,*p.mm[:3],p.role,'HOLD'])
    Path('Clock.kicad_sym').write_text('\n'.join(libs)+')\n')
    Path('sym-lib-table').write_text('(sym_lib_table(version 7)\n'
        '  (lib(name "Clock")(type "KiCad")(uri "${KIPRJMOD}/Clock.kicad_sym")(options "")(descr "")))\n')
    lines = ['(fp_lib_table(version 7)']
    for name in sorted(fps):
        lines.append(f'  (lib(name "{name}")(type "KiCad")(uri "${{KICAD9_FOOTPRINT_DIR}}/{name}.pretty")(options "")(descr ""))')
    Path('fp-lib-table').write_text('\n'.join(lines)+')\n')


if __name__ == '__main__':
    capture()
