#!/usr/bin/env python3
"""Rebuild the C1 hierarchy. Boost is the edited native child, not a generated file."""
from collections import OrderedDict
import argparse
import json
import re
import uuid

import force
import raw
import measure
import lands
from parts import parts, pages, crossings, G, N, NC, V, B, S
from ports import HERE

ROOT = "f94c99f7-a645-51fc-9a5c-8ed241dedb61"
ON_BOOST = set(re.findall(r'^\(global_label "([^"]+)"', (HERE / "Boost.kicad_sch").read_text(), re.M))
SUPPLIES = {
    "V3V3": ("J7809", "protected external feed"),
    "BRICK_IN": ("D9671", "passive OR supply entry, either diode"),
    "A_SRC": ("R90203", "input precharge common source"),
    "B_SRC": ("R90213", "output precharge common source"),
    "BG_IN": ("D8201", "diode-fed local LDO input"),
}
SYMBOLS = {}
STROKE = "(stroke (width 0.22) (type default))"
FILL = "(fill (type none))"
PANEL = "(stroke (width 0.28) (type default) (color 75 111 132 1))"
INK = "(color 24 56 81 1)"


def populate():
    raw.auxiliary()
    force.local()
    measure.legs()
    force.export()
    force.coils()
    measure.voltage()
    raw.gate_bias()
    assert len(pages) == 8
    for net in ON_BOOST:
        crossings[net].add("Boost")


def uid(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "modular-ups/power/c1/" + s))


def q(x):
    return json.dumps(str(x), ensure_ascii=False)


def at(x, y, angle=0):
    return f"(at {round(x, 3)} {round(y, 3)} {angle})"


def xy(x, y):
    return f"(xy {round(x, 3)} {round(y, 3)})"


def fx(size=1.27, justify="", hide=False, bold=False, color=""):
    just = f"(justify {justify})" if justify else ""
    return (f"(effects (font (size {size} {size}) {'(bold yes)' if bold else ''} {color})"
            f"{just}{'(hide yes)' if hide else ''})")


def prop(k, v, x=0, y=0, visible=False, justify="", bold=False, size=1.27):
    return f"(property {q(k)} {q(v)} {at(x,y)} {fx(size,justify,not visible,bold)})"


def line(*pts, stroke=STROKE, fill=FILL):
    return f"(polyline (pts {' '.join(xy(*a) for a in pts)}) {stroke}{fill})"


def rect(x1, y1, x2, y2):
    return (f"(rectangle (start {x1} {y1}) (end {x2} {y2}) {STROKE}"
            "(fill (type background)))")


def localtext(value, x, y, size=1.27):
    return f"(text {q(value)} {at(x, y)} {fx(size)})"


class Shape:
    """The geometry drives both the library and the wire endpoints."""

    def __init__(self, p):
        self.kind = p.symbol
        self.pins = {}
        self.body = []
        self.width = 8.89
        self.height = 3.81
        self.show = False
        self.prefix = p.ref.rstrip("0123456789")
        self.outline(p)

    def pin(self, pin, x, y, length, name="~", direction="passive"):
        self.pins[str(pin)] = (x, y, length, name, direction)

    def outline(self, p):
        kind, b = self.kind, self.body
        put = b.append
        if kind in {"Wire", "Probe"}:
            self.pin(1, -5.08, 0, 3.81)
            put("(circle (center 0 0) (radius 1.27)" + STROKE + FILL + ")")
            if kind == "Probe":
                put(line((-0.76, 0), (0.76, 0)))
                put(line((0, -0.76), (0, 0.76)))
            self.height = 2.54
            return
        if kind in {"R", "C", "CP", "Diode", "TVS", "BiTVS", "L", "Fuse", "Link"}:
            self.pin(1, -7.62, 0, 3.81)
            self.pin(2, 7.62, 0, 3.81)
            if kind in {"R", "Fuse"}:
                put(rect(-3.81, 1.27, 3.81, -1.27))
                if kind == "Fuse":
                    put(line((-3.81, 0), (3.81, 0)))
            elif kind in {"C", "CP"}:
                for sgn in [-1, 1]:
                    put(line((3.81*sgn, 0), (0.76*sgn, 0)))
                    put(line((0.76*sgn, 2.54), (0.76*sgn, -2.54), stroke="(stroke(width 0.46)(type default))"))
                if kind == "CP":
                    put(localtext("+", -2.54, 1.6, 1.6))
            elif kind == "L":
                for x in [-3.81, -1.27, 1.27]:
                    put(f"(arc(start {x} 0)(mid {round(x+1.27,2)} 1.27)(end {round(x+2.54,2)} 0){STROKE}{FILL})")
            elif kind == "Link":
                put(line((-3.81, 0), (-1.27, 0), (1.27, 1.9)))
                put(line((1.27, 0), (3.81, 0)))
            else:
                put(line((-3.81, 0), (3.81, 0)))
                if kind == "BiTVS":
                    for sgn in [-1, 1]:
                        put(line((0, 0), (2.54*sgn, 1.9), (2.54*sgn, -1.9), (0, 0)))
                    put(line((-0.635, 1.27), (0, 1.9), (0, -1.9), (0.635, -1.27)))
                else:
                    put(line((-1.9, 0), (1.9, 1.9), (1.9, -1.9), (-1.9, 0)))
                    put(line((-1.9, 1.9), (-1.9, -1.9)))
                    if kind == "TVS":
                        put(line((-2.54, 1.27), (-1.9, 1.9)))
                        put(line((-1.27, -1.27), (-1.9, -1.9)))
            return
        if kind in {"DualTVS", "DualAnode"}:
            self.pin(1, -10.16, 2.54, 5.08)
            self.pin(3, -10.16, -2.54, 5.08)
            self.pin(2, 10.16, 0, 5.08)
            for y in [-2.54, 2.54]:
                put(line((-5.08, y), (3.81, y), (3.81, 0), (5.08, 0)))
                put(line((1.27, y), (-1.27, y + 1.27), (-1.27, y - 1.27), (1.27, y)))
                put(line((1.27, y + 1.27), (1.27, y - 1.27)))
                if kind == "DualTVS":
                    put(line((0.635, y + 0.76), (1.27, y + 1.27)))
                    put(line((1.905, y - 0.76), (1.27, y - 1.27)))
            self.height = 5.08
            return
        if kind in {"Bourns_4T", "Vishay_4T"}:
            vishay = kind == "Vishay_4T"
            self.height = 6.35
            self.pin(1, -12.7, 2.54, 5.08)
            self.pin(2, -12.7, -2.54, 5.08)
            self.pin(3 if vishay else 4, 12.7, 2.54, 5.08)
            self.pin(4 if vishay else 3, 12.7, -2.54, 5.08)
            put(rect(-3.81, 3.81, 3.81, 1.27))
            for k in (-1, 1):
                put(line((7.62*k, 2.54), (3.81*k, 2.54)))
                put(line((7.62*k, -2.54), (5.08*k, -2.54), (5.08*k, 2.54)))
                put(localtext("K+" if k < 0 else "K−", k*2.54, -2.54))
            return
        if kind.startswith("NMOS"):
            self.height = 11.43
            smd = kind == "NMOS_SOT"
            dual = kind == "NMOS_TDSON"
            self.pin(4 if dual else 1, -12.7, 0, 5.08, "G", "input")
            self.pin(5 if dual else 3 if smd else 2, 12.7, 5.08, 5.08, "D")
            self.pin(1 if dual else 2 if smd else 3, 12.7, -5.08, 5.08, "S")
            if dual:
                self.pin(2, 12.7, -8.89, 5.08, "S")
                self.pin(3, 12.7, -12.7, 5.08, "S")
                put(line((7.62, -12.7), (5.08, -12.7), (5.08, -5.08)))
                put(line((7.62, -8.89), (5.08, -8.89)))
                self.height = 15.24
            put(line((-7.62, 0), (-3.81, 0)))
            put(line((-3.81, 3.81), (-3.81, -3.81)))
            for y in (-2.54, 0, 2.54):
                put(line((-2.54, y-0.9), (-2.54, y+0.9), stroke="(stroke(width 0.45)(type default))"))
            put(line((7.62, 5.08), (0, 5.08), (0, 2.54), (-2.54, 2.54)))
            put(line((7.62, -5.08), (0, -5.08), (0, 0), (-2.54, 0)))
            put(line((-2.54, -2.54), (0, -2.54)))
            put(line((-2.54, 0), (-1.27, 0.635), (-1.27, -0.635), (-2.54, 0), fill="(fill(type outline))"))
            put(line((3.81, -5.08), (3.81, 5.08)))
            put(line((3.81, 1.27), (2.54, -1.27), (5.08, -1.27), (3.81, 1.27)))
            put(line((2.54, 1.27), (5.08, 1.27)))
            for key, x, y in [("G", -6.35, 1.52), ("S", 6.35, -3.81), ("D", 6.35, 3.81)]:
                put(localtext(key, x, y, 1.02))
            return
        if kind in {"G2R", "G9EJH"}:
            self.height = 12.7
            g2r = kind == "G2R"
            for num, x, y in [(3 if g2r else 1, -15.24, 7.62), (4 if g2r else 2, 15.24, 7.62),
                              (1 if g2r else 3, -15.24, -6.35), (8 if g2r else 4, 15.24, -6.35)]:
                self.pin(num, x, y, 5.08)
            if g2r:
                for num, k in [(6, -1), (5, 1)]:
                    self.pin(num, 15.24*k, 2.54, 5.08)
                    put(line((10.16*k, 2.54), (7.62*k, 2.54), (7.62*k, 7.62)))
            put(line((-10.16, 7.62), (-3.81, 7.62), (3.81, 10.16)))
            put(line((3.81, 7.62), (10.16, 7.62)))
            put(line((0, 8.89), (0, -3.81), stroke="(stroke(width 0.16)(type dash))"))
            put(rect(-5.08, -3.81, 5.08, -8.89))
            put(line((-5.08, -8.89), (5.08, -3.81)))
            for k in (-1, 1):
                put(line((5.08*k, -6.35), (10.16*k, -6.35)))
            if not g2r:
                put(localtext("+", -6.35, 5.08, 1.5))
                put(localtext("−", 6.35, 5.08, 1.5))
            return
        self.show = True
        count = len(p.pins)
        rows = (count + 1)//2
        half = 16.51 if rows <= 8 else 19.05
        self.height = 2.54*(rows + 1)
        put(rect(-half, self.height, half, -self.height))
        for i, (pid, name) in enumerate(p.pins.items()):
            sgn = -1 if i < rows else 1
            row = i if sgn < 0 else count-1-i
            mode = {"*": "power_in", "!": "power_out", ">": "output", "=": "open_collector",
                    "~": "bidirectional", "%": "passive"}
            if name[0] in mode and not name.startswith("~{"):
                typ, name = mode[name[0]], name[1:]
            else:
                typ = "input" if name not in {"NC", "RTN", "DNC"} else "passive"
            if kind == "Probe6":
                typ = "passive"
            # The same pin number never occurs twice. Parallel contacts are individually drawn.
            self.pin(pid, sgn * (half + 5.08), 2.54*(rows-1-2*row), 5.08, name, typ)

    def symbol(self, lib=False):
        prefix = "" if lib else "C1:"
        k = self.kind
        pp = self.prefix
        sy = [f"(symbol {q(prefix+k)} (pin_names (offset 1.27) " + ("" if self.show else "(hide yes)") + ")",
              "(exclude_from_sim no)(in_bom yes)(on_board yes)",
              prop("Reference", pp, 0, self.height + 2.54, True, bold=True),
              prop("Value", k, 0, -self.height - 2.54, True),
              prop("Footprint", ""), prop("Datasheet", ""), prop("Description", "C1 candidate / " + k),
              f'(symbol {q(k+"_0_1")} {" ".join(self.body)})',
              f'(symbol {q(k+"_1_1")}']
        for pid, (x, y, length, name, typ) in self.pins.items():
            sy.append(f"(pin {typ} line {at(x,y,0 if x<0 else 180)}(length {length})"
                      f"(name {q(name)} {fx(1.14)})(number {q(pid)} {fx(1.02)}))")
        sy.append("))")
        return "\n".join(sy)


def title(page, name, caption, domain, width=594, height=420):
    u = ROOT if page == "Root" else uid("page/" + page)
    paper = '(paper "A2")' if width == 594 else f'(paper "User" {width} {height})'
    return (f'(kicad_sch (version 20250114)(generator "eeschema") (uuid {q(u)}) {paper}\n'
            f'(title_block (title {q(name)}) (rev "C1  /  HOLD") (company "Modular UPS     /     station Power")'
            f' (comment 1 {q(domain)}) (comment 2 "Offline engineering only. No PCB parity or release."))\n')


class Page:
    def __init__(self, key):
        self.key = key
        self.body = []
        self.lib = OrderedDict()
        self.seq = 0

    def insert(self, data, identifier=None):
        self.seq += 1
        assert data.endswith(")")
        self.body.append(data[:-1] + f' (uuid {q(uid(self.key+"/"+str(identifier or self.seq)))}))')

    def text(self, x, y, msg, size=1.27, bold=False, color=INK):
        self.insert(f'(text {q(msg)} (exclude_from_sim no){at(x,y)} {fx(size,"left",False,bold,color)})')

    def rule(self, x1, y1, x2, y2):
        self.insert(line((x1, y1), (x2, y2), stroke=PANEL))

    def label(self, x, y, net, side):
        direction = "right" if side < 0 else "left"
        pos = at(x, y, 180 if side < 0 else 0)
        if len(crossings[net]) > 1:
            self.insert(f"(global_label {q(net)} (shape bidirectional) {pos} {fx(1.14,direction)})")
        else:
            self.insert(f"(label {q(net)} {pos} {fx(1.2,direction+' bottom')})")

    def wire(self, x1, y1, x2, y2):
        self.insert(f"(wire (pts {xy(x1,y1)} {xy(x2,y2)})(stroke(width 0)(type default)))")

    def marker(self, x, y, i):
        # Reuse KiCad's actual supply marker as embedded in the hand-drawn child.
        self.lib["PWR_FLAG"] = True
        name = "#FLG" + str(9100 + i)
        self.body.append(f'(symbol (lib_id "power:PWR_FLAG"){at(x,y)} (unit 1)(exclude_from_sim no)'
                         f'(in_bom no)(on_board yes)(dnp no)(uuid {q(uid(name))})'
                         + prop("Reference", name, x, y) + prop("Value", "PWR_FLAG", x, y) +
                         f'(pin "1" (uuid {q(uid(name+"/1"))}))' + self.instance(name) + ")")

    def instance(self, name):
        path = "/" + ROOT + "/" + uid("sheet/" + self.key)
        return f'(instances(project "Power"(path {q(path)}(reference {q(name)})(unit 1))))'

    def part(self, ref, x, y, inner=None):
        p = parts[ref]
        sym = SYMBOLS[p.symbol]
        self.lib[p.symbol] = True
        assert set(sym.pins) == set(p.nets), ref
        on = "no" if p.population == "LAND" else "yes"
        dnp = "yes" if p.population == "DNP" else "no"
        b = [f'(symbol (lib_id {q("C1:"+p.symbol)}){at(x,y)}(unit 1)(exclude_from_sim no)'
             f'(in_bom {on})(on_board yes)(dnp {dnp})(uuid {q(uid("ref/"+ref))})']
        if p.symbol in {"Wire", "Probe"}:
            b += [prop("Reference", ref, x+3.81, y-1.27, True, "left", True),
                  prop("Value", p.value, x+3.81, y+1.27, True, "left", size=1.14)]
        else:
            sep = sym.height + (1.27 if sym.height == 3.81 else 2.54)
            b += [prop("Reference", ref, x, y-sep, True, bold=True),
                  prop("Value", p.value, x, y+sep, True, size=1.14 if len(p.value)>17 else 1.27)]
        b += [prop("Footprint", p.footprint, x, y), prop("Datasheet", "", x, y), prop("MPN", p.mpn, x, y),
              prop("Population", p.population, x, y), prop("Function", p.role, x, y)]
        for pin, (dx, dy, length, name, direction) in sym.pins.items():
            b.append(f'(pin {q(pin)}(uuid {q(uid("pin/"+ref+"."+pin))}))')
            px, py = x + dx, y - dy
            net = p.nets[pin]
            if net == NC:
                self.insert(f"(no_connect{at(px,py).replace(' 0)',')')})")
                continue
            sgn = -1 if dx < 0 else 1
            if pin == inner:
                # The two elements share a real, labelled wire across the centre.
                if inner == "2":
                    end = px + 30.48
                    self.wire(px, py, end, py)
                    self.label(px + 5.08, py, net, 1)
                continue
            end = x + sgn * (15.24 if inner else 33.02 if sym.show else 22.86)
            if ref == SUPPLIES.get(net, ("", ""))[0]:
                mid = px + 5.08*sgn
                self.wire(px, py, mid, py)
                self.marker(mid, py, list(SUPPLIES).index(net))
                self.wire(mid, py, end, py)
            else:
                self.wire(px, py, end, py)
            self.label(end, py, net, sgn)
        b.append(self.instance(ref) + ")")
        self.body.append(" ".join(b))

    def contents(self, heading):
        library = []
        for k in self.lib:
            if k == "PWR_FLAG":
                native = (HERE / "Boost.kicad_sch").read_text()
                idx = native.index('(symbol "power:PWR_FLAG"')
                cut, balance = idx, 0
                while cut < len(native):
                    balance += int(native[cut] == "(") - int(native[cut] == ")")
                    cut += 1
                    if not balance:
                        break
                library.append(native[idx:cut])
            else:
                library.append(SYMBOLS[k].symbol())
        return "\n".join([heading, "(lib_symbols", *library, ")", *self.body, "(embedded_fonts no))", ""])

    def render(self, number):
        s = pages[self.key]
        self.text(17, 19, f"{number:02}    /    " + s.title, 3.1, True)
        self.text(17, 27, s.subtitle, 1.5)
        self.text(465, 19, s.domain, 1.7, True)
        self.rule(17, 33, 577, 33)
        pitch = 560 / len(s.panels)
        for index, (caption, notes, col) in enumerate(s.panels):
            origin = 17 + pitch*index
            self.text(origin + 4, 41, caption, 1.78, True)
            for i, note in enumerate(notes):
                self.text(origin + 4, 48 + i*4.5, note, 1.27)
            self.rule(origin+4, 67, origin + pitch-4, 67)
            if index:
                self.rule(origin, 39, origin, 364)
            x = round((origin + 0.5*pitch)/1.27) * 1.27
            def series(left, right):
                # Join only true adjacent passive chains with a local middle node.
                if left.symbol not in {"R", "C"} or right.symbol not in {"R", "C"}:
                    return False
                net = left.nets["2"]
                return (net == right.nets["1"] and net not in SUPPLIES and len(crossings[net]) == 1
                        and net not in (V, S, G, N, B, "V12_LOCAL") and len(net) <= 15
                        and max(len(left.nets["1"]), len(right.nets["2"])) <= 15 and pitch >= 140)
            rows = []
            for ref in col:
                if rows and len(rows[-1]) == 1 and series(parts[rows[-1][0]], parts[ref]):
                    rows[-1].append(ref)
                else:
                    rows.append([ref])
            heights = [2*SYMBOLS[parts[row[0]].symbol].height +
                       (7.62 if parts[row[0]].symbol not in ("Wire", "Probe") else 5.08) for row in rows]
            gap = min(9, (289 - sum(heights))/len(heights))
            if gap < -0.08:
                raise ValueError(f"Panel too tall: {self.key} {caption} {sum(heights)}")
            y = 72
            for row, h in zip(rows, heights):
                centre = round((y + h*0.5 + gap*0.5)/1.27)*1.27
                if len(row) == 1:
                    self.part(row[0], x, centre)
                else:
                    self.part(row[0], x-22.86, centre, "2")
                    self.part(row[1], x+22.86, centre, "1")
                y += h + gap
        self.rule(17, 370, 577, 370)
        self.text(17, 378, "HOLD    /    No assembly, energization or layout authorization", 1.75, True)
        self.text(17, 385, "Outlined labels cross sheets. Plain labels are local. Crossed devices stay absent. All contact symbols show the unpowered state.", 1.4)
        return self.contents(title(self.key, s.title, s.subtitle, s.domain))


def index():
    p = Page("Root")
    p.text(18, 21, "Station Power     /     engineering schematic", 3.7, True)
    p.text(18, 30, "One repeated station   •   S01 through S03   •   Common battery negative and P2   •   Three identical two-board modules in the kit", 1.6)
    p.rule(18, 37, 575, 37)
    p.text(18, 46, "HOLD    /    JP401, R97700, R97701, R97702, R90188, R90190, R90198 and R91701 stay open.  No automatic restart.", 2.0, True)
    p.text(18, 54, "Only qualified floating packs. Battery and bus negatives bond at the station. The two power relays cannot open either auxiliary feed.", 1.5)
    p.text(18, 61, "Follow matching outlined labels between sheets.  Select a child below to navigate.  Terminal directions and field mating assignments are in Endpoints.csv.", 1.5)
    order = sheet_order()
    for i, (name, desc, domain) in enumerate(order):
        row, col = divmod(i, 5)
        x, y = 20 + col * 112, 76 + row * 44
        sheet_id = uid("sheet/" + name)
        page = str(i+2)
        top = prop("Sheetname", name, x, y-2.54, True, "left", True, 1.55)
        bottom = prop("Sheetfile", name + ".kicad_sch", x, y+32.54, True, "left", size=1.14)
        p.body.append(f"(sheet {at(x,y).replace(' 0)',')')}(size 104 30)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)"
                      f"{PANEL} (fill (color 0 0 0 0))(uuid {q(sheet_id)}) {top} {bottom}"
                      f'(instances(project "Power"(path "/{ROOT}"(page "{page}")))))')
        p.text(x+5, y+7, f"{i+2:02}    /    " + domain, 1.45, True)
        a, _, b = desc.partition("  /  ")
        p.text(x+5, y+15, a, 1.65, True)
        p.text(x+5, y+22, b or "Controller, magnetics and reset", 1.3)
    p.rule(18, 165, 575, 165)
    p.text(18, 177, "Connection map     /     positive power paths with the commissioning links omitted for clarity", 2.3, True)
    p.text(18, 187, "A  =  local or pilot precharge.     B  =  live-bus equalization for a follower.      Both are normally off.     Current signs are positive from the battery to P1.", 1.62)
    def box(x, y, w, label, detail):
        p.insert(line((x,y), (x+w,y), (x+w,y+20), (x,y+20), (x,y), stroke=PANEL))
        p.text(x+3, y+6, label, 1.85, True)
        p.text(x+3, y+14, detail, 1.48)
    def arrow(x,y):
        p.insert(line((x-3,y-1.7),(x,y),(x-3,y+1.7),stroke=PANEL))
    for x, w, name, note in [
        (18,52,"F101   /   jaw","J7840 positive"),
        (82,50,"R9670","2 mΩ signed"),
        (172,66,"K402   /   input","MAIN_REQ"),
        (254,68,"Two phases","LM5170  /  HV_LOCAL"),
        (343,73,"K501   /   bus","K_OUT_REQ"),
        (433,50,"R502","5 mΩ signed"),
        (499,76,"F501 and F1101","To the permanent P1 tee"),
    ]:
        box(x,237,w,name,note)
    for a, b in [(70,82),(132,172),(238,254),(322,343),(416,433),(483,499)]:
        p.rule(a,247,b,247)
        arrow(b,247)
    for a,b,x,name,signal in [(162,246,172,"A   /   two FETs and R414","PRE_REQ   /   22 Ω"),
                              (333,424,343,"B   /   two FETs and R503–504","JOIN_REQ   /   164 Ω")]:
        p.rule(a,247,a,212)
        p.rule(b,247,b,212)
        p.rule(a,212,x,212)
        p.rule(b-8,212,b,212)
        box(x,202,b-8-x,name,signal)
    p.rule(246,247,246,262)
    box(200,262,97,"R415 and Q415   /   5.6 Ω to PGND","TEST_REQ   /   after K402, behind open JP401")
    p.rule(149,247,149,300)
    p.rule(149,300,172,300)
    box(172,290,66,"F9671 and D9671","From BAT_F")
    p.rule(238,300,254,300)
    arrow(254,300)
    box(254,290,68,"U9652   /   12 V","START or AUX_HOLD")
    p.rule(322,300,343,300)
    p.insert(line((325,298.3),(322,300),(325,301.7),stroke=PANEL))
    box(343,290,73,"F9673 and D9673","From P1 after both holders")
    p.rule(416,300,557,300)
    p.rule(557,257,557,300)
    p.text(18,324,"A failed steering diode can couple the bus to a pack below fuse pickup. No charge command, reverse interruption or permissible fault current is established.",1.65,True)
    p.rule(18,334,575,334)
    p.text(18, 346, "Field terminations", 1.9, True)
    p.text(18, 354, "J7840  →  R9670  →  input relay or precharge A  →  JP401 open  →  boost and storage  →  bus relay or precharge B  →  R502  →  J7842. J7841 is the permanent pack return.", 1.55)
    p.text(18, 362, "J7842  →  F501  →  J104.1  →  F1101  →  J7843  →  J7844 P1.   J554 remains bonded to J104.2 and P2.", 1.55)
    p.rule(18, 371, 575, 371)
    p.text(18, 380, "Cold permissives require physical evidence.  Voltage equality and coil current do not prove the state of a contact.", 1.42, True)
    p.text(18, 388, "Control owns shutdown, grants and the relay sequence. Field wiring owns the starter contact, thermal stops, battery fuse and both series holders.", 1.35)
    p.body.append('(sheet_instances(path "/"(page "1")))')
    return p.contents(title("Root", "Power  /  offline design review", "", "Distributed 450  /  C1"))


def sheet_order():
    entries = [(k, v.title, v.domain) for k, v in pages.items()]
    entries.insert(2, ("Boost", "Dual synchronous boost  /  LM5170-Q1 and reset", "100 kHz  /  ISETD 20 kHz"))
    return entries


def outputs():
    for ref, p in parts.items():
        sh = Shape(p)
        if p.symbol in SYMBOLS:
            assert sh.pins == SYMBOLS[p.symbol].pins, (ref, p.symbol)
        else:
            SYMBOLS[p.symbol] = sh
    data = {"Power.kicad_sch": index()}
    for i, (key, _, _) in enumerate(sheet_order()):
        if key != "Boost":
            data[key + ".kicad_sch"] = Page(key).render(i+2)
    data["C1.kicad_sym"] = "\n".join(['(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")',
                                       *(sh.symbol(True) for sh in SYMBOLS.values()), ")", ""])
    data.update(lands.drawings())
    return data


def write_or_check(data, check):
    errors = []
    for f, content in data.items():
        path = HERE / f
        if check:
            if not path.is_file() or path.read_bytes() != content.encode():
                errors.append(str(path))
        else:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(content.encode())
    if errors:
        raise SystemExit("Stale C1 sheets or libraries: " + ", ".join(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    populate()
    write_or_check(outputs(), args.check)
