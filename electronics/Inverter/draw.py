"""Deterministic native Inverter sheet and matching library renderer."""
from circuit import HERE, X, products
from module import build
from uuid import uuid5, NAMESPACE_URL
import json
import argparse
import re

ROOT_ID = "4039a766-b0c5-5ad8-81b6-aec44dd07dcc"
INK = "(color 19 55 80 1)"
TEAL = "(color 13 112 106 1)"
SKY = "(stroke(width 0.28)(type default)(color 77 143 156 1))"
STROKE = "(stroke(width 0.23)(type default))"
OUTLINE = "(fill(type none))"
ALL = {}
def uid(text):
    return str(uuid5(NAMESPACE_URL,"modular-ups/inverter/c4/"+text))


def q(value):
    return json.dumps(str(value),ensure_ascii=False)


def point(x,y):
    return f"{round(x,4):g} {round(y,4):g}"


def pos(x,y,angle=0):
    return f"(at {point(x,y)} {angle})"


def fx(size,justify="",hidden=False,bold=False,color=""):
    align=f"(justify {justify})" if justify else ""
    return f'(effects(font(size {size} {size}){"(bold yes)" if bold else ""}{color}){align}{"(hide yes)" if hidden else ""})'


def prop(name,value,x=0,y=0,visible=False,align="",size=1.27,heavy=False):
    return f"(property {q(name)} {q(value)} {pos(x,y)}{fx(size,align,not visible,heavy)})"


def segment(*pts,stroke=STROKE):
    return "(polyline(pts"+"".join(f"(xy {point(*p)})" for p in pts)+")"+stroke+OUTLINE+")"


def body(x,y):
    return f"(rectangle(start {point(-x,y)})(end {point(x,-y)}){STROKE}(fill(type background)))"


def glyph(s,x,y,size=1.27):
    return f"(text {q(s)}{pos(x,y)}{fx(size)})"


def on_grid(x):
    return round(x/1.27)*1.27


class Symbol:
    """One electrical definition per device type. Identical library and embedded pin maps."""
    def __init__(self,p):
        self.part=p
        self.name=re.sub(r"[^0-9a-zA-Z_.-]+","_",p.name)
        self.posts={}
        self.art=[]
        self.labels=True
        self.construct(p)

    def pin(self,n,x,y=0,len_mm=3.81):
        self.posts[str(n)]=(x,y,len_mm)

    def construct(self,p):
        kind=p.name
        put=self.art.append
        self.labels=False
        if kind=="Wire":
            self.h=6.35
            self.pin(1,-5.08)
            put(f"(circle(center 0 0)(radius 1.27){STROKE}{OUTLINE})")
        elif kind in ("Resistor","Fuse"):
            self.h=10.16
            self.pin(1,-7.62)
            self.pin(2,7.62)
            put(body(3.81,1.15))
            if kind=="Fuse":
                put(segment((-3.81,0),(3.81,0)))
        else:
            self.labels=True
            left=p.left
            right=[k for k in p.pads if k not in left]
            if kind in ("AQY412EHAX","ClockPort"):
                right.reverse()
            half=(max(len(left),len(right))-1)*2.54
            self.box=half+3.81
            width=13.97
            self.h=2*self.box+8.89
            put(body(width,self.box))
            for side,pins in [(-1,left),(1,right)]:
                offset=2 if side>0 and kind=="LoadPort" else 0
                for i,k in enumerate(pins):
                    self.pin(k,side*(width+5.08),half-(i+offset)*5.08,5.08)
            if kind in ("GuardNC","StopNC"):
                for i,_ in enumerate(left):
                    y=half-i*5.08
                    put(segment((-4.7,y),(-2.1,y)))
                    put(segment((2.1,y),(4.7,y)))
                    for x in (-2.1,2.1):
                        put(f"(circle(center {point(x,y)})(radius .34){STROKE}{OUTLINE})")
                    put(segment((-2.1,y),(2.1,y)))
            if kind=="AQY412EHAX":
                for x in (-0.6,0.6):
                    put(segment((x,self.box-1),(x,1-self.box)))
                put(glyph("LED",-3.81,0,1.2))
                put(glyph("NC",3.81,0,1.2))
        assert self.posts.keys()==p.pads.keys(),p.ref

    def emit(self,lib=False):
        p=self.part
        ref=p.ref.rstrip("0123456789")
        hide="" if self.labels else "(hide yes)"
        sid=self.name if lib else "Inverter:"+self.name
        y=self.h/2-1.27
        if p.name in ("Wire",):
            y=2.54
        output=[f'(symbol {q(sid)}(pin_names(offset 1.27){hide})(pin_numbers {hide})',
                '(exclude_from_sim no)(in_bom yes)(on_board yes)',
                prop("Reference",ref,0,y,True,heavy=True),prop("Value",self.name,0,-y,True),
                prop("Footprint",""),prop("Datasheet",""),prop("Description","Station Inverter  /  "+self.name),
                f'(symbol {q(self.name+"_0_1")} {"".join(self.art)})',
                f'(symbol {q(self.name+"_1_1")}']
        for num,(x,y,length) in self.posts.items():
            mode="line"
            output.append(f'(pin {p.types[num]} {mode} {pos(x,y,0 if x<0 else 180)}(length {length})'
                          f'(name {q(p.pads[num])}{fx(1.4)})(number {q(num)}{fx(1.18)}))')
        return "\n".join(output+["))"])


class Sheet:
    def __init__(self):
        self.contents=[]
        self.libs={}
        self.pins={}

    def new(self,field):
        number=uid("direct"+str(len(self.contents)))
        self.contents.append(field[:-1]+f'(uuid "{number}"))')

    def text(self,x,y,content,size=1.4,bold=False,color=INK):
        self.new(f"(text {q(content)}(exclude_from_sim no){pos(x,y)}{fx(size,'left',False,bold,color)})")

    def line(self,x1,y1,x2,y2):
        self.new(segment((x1,y1),(x2,y2),stroke=SKY))

    def wire(self,x,y,xx,yy):
        self.new(f"(wire(pts(xy {point(x,y)})(xy {point(xx,yy)}))(stroke(width 0)(type default)))")

    def section(self,ref):
        return f'(instances(project "Inverter"(path "/{ROOT_ID}"(reference "{ref}")(unit 1))))'

    def part(self,ref,x,y,flip=False):
        p=products[ref]
        x,y=on_grid(x),on_grid(y)
        sym=ALL[p.name]
        self.libs[sym.name]=sym.emit()
        flag="yes" if p.fit=="DNP" else "no"
        bom="no" if p.fit=="LAND" else "yes"
        onboard="yes" if p.land else "no"
        mirror="(mirror y)" if flip else ""
        pieces=[f'(symbol(lib_id "Inverter:{sym.name}"){pos(x,y)}{mirror}(unit 1)(exclude_from_sim no)'
                f'(in_bom {bom})(on_board {onboard})(dnp {flag})(uuid "{uid(p.ref)}")']
        if p.name=="Wire":
            pieces += [prop("Reference",p.ref,x+3.81,y-1.27,True,"left",1.45,True),
                       prop("Value",p.value,x+3.81,y+1.27,True,"left",1.38)]
        else:
            offset=sym.h/2-1.9
            if sym.labels:
                offset=sym.box+1.905
            pieces += [prop("Reference",p.ref,x,y-offset,True,heavy=True,size=1.45),
                       prop("Value",p.value,x,y+offset,True,size=1.40)]
        for label,value in [("Footprint",p.land),("Datasheet",""),("MPN",p.mpn),
                            ("Population",p.fit),("Function",p.duty),("Bypass",p.bypass)]:
            pieces.append(prop(label,value,x,y))
        for pin,(dx,dy,length) in sym.posts.items():
            pieces.append(f'(pin {q(pin)}(uuid "{uid(p.ref+"."+pin)}"))')
            if flip:
                dx=-dx
            xx,yy=x+dx,y-dy
            name=p.nets[pin]
            if name==X:
                self.new(f"(no_connect(at {point(xx,yy)}))")
                continue
            if name in ("OEM_L","OEM_N"):
                # A named, single-pin output at the factory face. No wire
                # leaves this pin in the kit. Preserve the output in XML.
                assert ref=="INV90001" and name=="OEM_"+pin and dx>0
                self.label(xx,yy,1,name)
                self.new(f"(no_connect(at {point(xx,yy)}))")
                continue
            self.pins[ref+"."+pin]=(xx,yy,1 if dx>0 else -1,name)
        self.contents.append(" ".join(pieces)+self.section(p.ref)+")")

    def link(self,a,b,offset=0):
        """Route short local nets around the part bodies in the same column."""
        x,y,side,name=self.pins.pop(a)
        xx,yy,other,same=self.pins.pop(b)
        assert side==other and name==same and y<yy,(a,b)
        lane=(max(x,xx) if side>0 else min(x,xx))+side*(8.89+offset)
        self.wire(x,y,lane,y)
        self.wire(lane,y,lane,yy)
        self.wire(lane,yy,xx,yy)
        self.label(lane,y,side,name)

    def label(self,x,y,side,name):
        align="left" if side>0 else "right"
        orientation=pos(x,y,0 if side>0 else 180)
        self.new(f'(label {q(name)}{orientation}{fx(1.45,align+" bottom")})')

    def output(self):
        for x,y,side,name in self.pins.values():
            end=x+side*8.89
            self.wire(x,y,end,y)
            self.label(end,y,side,name)
        header=(f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{ROOT_ID}")(paper "A3")\n'
                '(title_block(title "Chain end and inverter harness")(rev "C4  /  HOLD")'
                '(company "Modular UPS     /     distributed 450")'
                '(comment 1 "Review only. No fabrication, assembly or power release."))')
        return "\n".join([header,"(lib_symbols",*self.libs.values(),")",*self.contents,
                         '(sheet_instances(path "/"(page "1")))(embedded_fonts no))',""])


def render():
    ALL.clear()
    for p in products.values():
        sym=Symbol(p)
        old=ALL.setdefault(p.name,sym)
        assert old.posts==sym.posts and old.part.pads==p.pads and old.part.types==p.types,p.ref
    s=Sheet()
    s.text(17,18,"Inverter    /    chain end and 48 V harness",3.55,True)
    s.text(315,18,"450 W    /    SCHEMATIC REVIEW    /    HOLD",1.85,True,TEAL)
    s.line(17,25,403,25)
    for x in [144,275]:
        s.line(x,29,x,242)

    def caption(x,y,title,*lines):
        s.text(x,y,title,2.12,True,TEAL)
        for i,line in enumerate(lines):
            s.text(x,y+6+5*i,line,1.55)

    caption(18,33,"01     Chain interface",
            "One inverter at the load end. S5, S6 and S9 through S12 stay empty.")
    s.part("J9106",80,68)
    s.part("JINV1",80,108)
    s.line(18,125,137,125)
    caption(18,132,"02     Passive line ends",
            "Separate CAN and clock ends. C1 and C4 are a spare pair.")
    s.part("R2205",80,151)
    s.part("R2206",80,167)
    s.part("R2207",80,183)
    s.line(18,195,137,195)
    caption(18,202,"03     Flush return lands",
            "Both face S01 dielectric blanks. Keep the two domains apart.")
    s.part("J9191",80,220)
    s.part("J9192",80,233)

    caption(151,33,"04     Load command",
            "The keyed master supplies S3 through 510 Ω. Only S4 returns it.",
            "A dark LED closes the dry contact and requests OFF.")
    s.part("U9122",210,61)
    s.part("J402",210,88)
    s.text(151,103,"LED on opens RC and permits operation at the factory switch.",1.55)
    s.text(151,109,"A broken RC lead also permits operation. Retain the plug.",1.55,True)
    s.line(151,117,268,117)
    caption(151,124,"05     Single passive interlock",
            "S7 passes seat, lock and one stop contact. R9115 returns to S8.",
            "The master checks continuity. This loop cannot identify the fault.")
    s.part("S90007",210,151)
    s.part("S90008",210,180,True)
    s.part("S9150",210,205)
    s.part("R9115",210,229,True)
    s.link("S90007.12","S90008.11")
    s.link("S90008.12","S9150.11")
    s.link("S9150.12","R9115.1")

    caption(282,33,"06     Direct DC feed",
            "Fuse P1 at entry. Keep P2 continuous. No added bulk capacitor.")
    s.part("F2101",341,51)
    s.part("INV90001",341,78)
    s.text(282,98,"MEAN WELL    /    120 V, 60 Hz    /    retain factory GFCI",1.57,True)
    s.line(282,104,402,104)
    caption(282,111,"07     AC output at the factory face",
            "Both sockets share one output. Leave TEST and RESET accessible.",
            "Crosses on OEM_L and OEM_N mean no kit wires attach here.",
            "Both sockets can be live. Verify isolation independently.")
    s.line(282,133,402,133)
    caption(282,140,"08     Frame bond",
            "One 12 AWG green/yellow conductor from FG to the bed.")
    s.part("PE90001",341,161)
    s.text(282,178,"Verify factory PE to FG on both sockets. Never bond N or P2.",1.55)
    s.text(282,184,"Check grounding at the site. The bed bond alone cannot do this.",1.55)
    s.line(282,191,402,191)
    caption(282,198,"09     Installation hold",
            "No AC branch device is included. See the user manual and",
            "MEAN WELL NTS/NTU manual, section 1. The installer must",
            "provide branch protection for the AC output at installation.",
            "Confirm fault clearing and protection of both receptacles.")
    s.text(282,232,"No approved operation or connection to premises wiring.",1.55,True)

    s.line(18,246,275,246)
    caption(18,254,"Verification before assembly",
            "Measure inverter input charge, ripple and load steps before deciding whether extra storage is required.",
            "Select F2101 with measured DC fault duty and conductor limits. Confirm RC thresholds, switch behavior and startup timing.",
            "Verify the exact GFCI option, rocker, grounding and cooling. The 450 W continuous goal applies at the factory receptacles in total.")
    files={"Inverter.kicad_sch":s.output()}
    files["Inverter.kicad_sym"]="\n".join(['(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")',
                                         *[sym.emit(True) for sym in ALL.values()],")",""])
    return files


def verify(files,write):
    for name,content in files.items():
        target=HERE/name
        if write:
            target.parent.mkdir(exist_ok=True)
            target.write_text(content,encoding="utf-8")
        elif not target.exists() or target.read_text(encoding="utf-8")!=content:
            raise SystemExit(f"Stale or missing native drawing: {name}")
    assert set(f.name for f in HERE.glob("*.kicad_sch"))=={k for k in files if k.endswith(".kicad_sch")}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--write",action="store_true")
    group.add_argument("--check",action="store_true")
    build()
    verify(render(),ap.parse_args().write)
