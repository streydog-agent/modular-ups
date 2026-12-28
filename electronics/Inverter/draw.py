"""Deterministic native Inverter hierarchy, library, connector and regulator land renderer."""
from circuit import *
import lands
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
SUPPLY = {"J9106":"P2","R2501":"4","Q2501":"5","F2502":"2",
          "F2503":"2","FB2202":"2","NT91001":"2","L2510":"2","L2520":"2","F2561":"2","F2402":"2","F2800":"2","D2450":"1","D2451":"1"}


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
        if kind in ("Wire","Pad"):
            self.h=6.35
            self.pin(1,-5.08)
            put(f"(circle(center 0 0)(radius 1.27){STROKE}{OUTLINE})")
            if kind=="Pad":
                put(segment((0,-.8),(0,.8)))
                put(segment((-.8,0),(.8,0)))
        elif len(p.pads)==2 and kind in ("Resistor","Ferrite","Fuse","Capacitor","Polar","Inductor","Diode","Link","NTC"):
            self.h=8.89
            self.pin(1,-7.62)
            self.pin(2,7.62)
            if kind in ("Resistor","Ferrite","Fuse","NTC"):
                put(body(3.81,1.15))
                if kind=="Fuse":
                    put(segment((-3.81,0),(3.81,0)))
                elif kind=="Ferrite":
                    put(segment((-1.27,-1.15),(1.27,1.15)))
            elif kind in ("Capacitor","Polar"):
                for sign in (-1,1):
                    x=sign*.64
                    put(segment((3.81*sign,0),(x,0)))
                    put(segment((x,1.6),(x,-1.6),stroke="(stroke(width 0.39)(type default))"))
                if kind=="Polar":
                    put(glyph("+",-2.4,1.25,1.05))
            elif kind=="Inductor":
                for i in (-2.54,0,2.54):
                    put(f"(arc(start {i-1.27} 0)(mid {i} 1.27)(end {i+1.27} 0){STROKE}{OUTLINE})")
            elif kind=="Diode":
                put(segment((-3.81,0),(3.81,0)))
                put(segment((-1.6,-1.6),(-1.6,1.6)))
                put(segment((-1.6,0),(1.6,1.6),(1.6,-1.6),(-1.6,0)))
            elif kind=="Link":
                put(segment((-3.81,0),(-1,0),(1,1.5)))
                put(segment((1,0),(3.81,0)))
            else:
                raise ValueError(kind)
        elif kind in ("NMOS","PMOS"):
            self.h=19.05
            self.pin(1,-8.89,0,3.81)
            self.pin(2,8.89,-5.08,3.81)
            self.pin(3,8.89,5.08,3.81)
            put(segment((-5.08,0),(-2.54,0)))
            put(segment((-2.54,2.54),(-2.54,-2.54)))
            for j in (-2.54,0,2.54):
                put(segment((-1.4,j-.85),(-1.4,j+.85)))
            for s in (-1,1):
                put(segment((-1.4,s*2.54),(1.8,s*2.54),(1.8,s*5.08),(5.08,s*5.08)))
            put(segment((-1.4,0),(1.8,0),(1.8,-2.54)))
            t=1 if kind=="NMOS" else -1
            put(segment((t*.75,.65),(-t*.75,0),(t*.75,-.65)))
            for n,x,y in ((1,-4.1,1.3),(2,3.25,-3.5),(3,3.25,3.5)):
                put(glyph(str(n),x,y,1.05))
        else:
            self.labels=True
            left=p.left
            right=[k for k in reversed(p.pads) if k not in left]
            pairs={"SFS2":("coil","NC","NC","NO","NO"),"G9EN":("NO","coil"),
                   "G9EJH":("NO","coil"),"GuardNC":("NC","NC"),"SU202M":("NO","NO")}
            if kind in pairs:
                right.reverse()
            n=max(len(left),len(right))
            dy=3.81
            logic={"SN74LVC00APWR":("NAND",2,[3,6,8,11]),
                   "SN74HCS11PWR":("&",3,[12,6,8]),"SN74LVC08APWR":("&",2,[3,6,8,11]),
                   "SN74LVC32APWR":("≥1",2,[3,6,8,11]),"SN74LVC14APWR":("INV",1,[2,4,6,8,10,12])}
            if kind in logic:
                n+=1
            half=on_grid((n-1)*dy/2)
            self.box=half+2.54
            width=13.97 if len(p.pads)<30 else 19.05
            self.h=2*self.box+8.89
            put(body(width,self.box))
            for i,k in enumerate(left):
                self.pin(k,-width-5.08,half-i*dy,5.08)
            if kind in logic:
                mark,count,outputs=logic[kind]
                for j,k in enumerate(outputs):
                    y=half-(j*count+(count-1)/2)*dy
                    self.pin(k,width+5.08,on_grid(y),5.08)
                    put(glyph(mark,0,y,1.27))
                    put(segment((-width,y-count*dy/2),(width,y-count*dy/2)))
                self.pin(7,-width-5.08,-half,5.08)
                self.pin(14,width+5.08,-half,5.08)
            else:
                for i,k in enumerate(right):
                    self.pin(k,width+5.08,half-i*dy,5.08)
                if kind in pairs:
                    for i,row in enumerate(pairs[kind]):
                        y=half-i*dy
                        put(segment((-4.7,y),(-2.1,y)))
                        put(segment((2.1,y),(4.7,y)))
                        if row=="coil":
                            put(segment((-2.1,y-1.14),(-2.1,y+1.14),(2.1,y+1.14),(2.1,y-1.14),
                                        (-2.1,y-1.14),(2.1,y+1.14)))
                        else:
                            for x in (-2.1,2.1):
                                put(f"(circle(center {point(x,y)})(radius .28){STROKE}{OUTLINE})")
                            put(segment((-2.1,y),(2.1,y+(1.35 if row=="NO" else 0))))
                if kind=="SN74LVC1G02DCKR":
                    put(glyph("NOR",0,0,1.25))
                if kind=="SN74LVC2G14DCKR":
                    put(glyph("2×INV",0,0,1.25))
                if kind=="SN74HCS30PWR":
                    put(glyph("NAND",0,0,1.25))
                if kind.startswith(("ISO","UCC5350","EC4SA","TLP2361","VO14642","VO617")):
                    for i in (-.63,.63):
                        put(segment((i,self.box-1),(i,1-self.box)))
        assert self.posts.keys()==p.pads.keys(),p.ref

    def emit(self,lib=False):
        p=self.part
        ref=p.ref.rstrip("0123456789")
        hide="" if self.labels else "(hide yes)"
        sid=self.name if lib else "Inverter:"+self.name
        y=self.h/2-1.27
        if p.name in ("Wire","Pad"):
            y=2.54
        output=[f'(symbol {q(sid)}(pin_names(offset 1.27){hide})(pin_numbers {hide})',
                '(exclude_from_sim no)(in_bom yes)(on_board yes)',
                prop("Reference",ref,0,y,True,heavy=True),prop("Value",self.name,0,-y,True),
                prop("Footprint",""),prop("Datasheet",""),prop("Description","Station Inverter  /  "+self.name),
                f'(symbol {q(self.name+"_0_1")} {"".join(self.art)})',
                f'(symbol {q(self.name+"_1_1")}']
        for num,(x,y,length) in self.posts.items():
            mode="line"
            if p.name in ("SN74LVC74APWR","SN74LVC1G74DCUR") and p.pads[num].endswith("CLK"):
                mode="clock"
            if ((p.name=="SN74HCS30PWR" and num=="8") or
                (p.name=="SN74LVC00APWR" and num in ("3","6","8","11")) or
                (p.name=="SN74LVC1G02DCKR" and num=="4") or
                (p.name=="SN74LVC2G14DCKR" and num in ("4","6"))):
                mode="inverted"
            output.append(f'(pin {p.types[num]} {mode} {pos(x,y,0 if x<0 else 180)}(length {length})'
                          f'(name {q(p.pads[num])}{fx(1.22)})(number {q(num)}{fx(1.02)}))')
        return "\n".join(output+["))"])


def supply_symbol(lib=False):
    sid="Entry" if lib else "Inverter:Entry"
    return (f'(symbol "{sid}"(pin_names(offset 0)(hide yes))(pin_numbers(hide yes))'
            '(exclude_from_sim yes)(in_bom no)(on_board no)'+prop("Reference","#FLG")+prop("Value","Entry")+
            prop("Footprint","")+prop("Datasheet","")+prop("Description","External or post-passive source")+
            '(symbol "Entry_0_1"'+segment((0,0),(-.95,.76),(0,1.52),(.95,.76),(0,0))+')'
            '(symbol "Entry_1_1"(pin power_out line(at 0 0 90)(length 0)'
            '(name "Source"(effects(font(size 1 1))))(number "1"(effects(font(size 1 1)))))))')


def sheet_id(key):
    return uid("hierarchy/"+key)


class Sheet:
    def __init__(self,key,title):
        self.key=key
        self.contents=[]
        self.libs={}
        self.title=title
        self.id=ROOT_ID if key=="Root" else uid("file/"+key)

    def new(self,field):
        number=uid(self.key+str(len(self.contents)))
        self.contents.append(field[:-1]+f'(uuid "{number}"))')

    def text(self,x,y,content,size=1.4,bold=False,color=INK):
        self.new(f"(text {q(content)}(exclude_from_sim no){pos(x,y)}{fx(size,'left',False,bold,color)})")

    def line(self,x1,y1,x2,y2):
        self.new(segment((x1,y1),(x2,y2),stroke=SKY))

    def wire(self,x,y,xx,yy):
        self.new(f"(wire(pts(xy {point(x,y)})(xy {point(xx,yy)}))(stroke(width 0)(type default)))")

    def section(self,ref):
        path="/"+ROOT_ID+"/"+sheet_id(self.key)
        return f'(instances(project "Inverter"(path {q(path)}(reference {q(ref)})(unit 1))))'

    def power(self,ref,x,y):
        self.libs["Entry"]=supply_symbol()
        mark="#FLG"+str(7300+list(SUPPLY).index(ref))
        self.contents.append(f'(symbol(lib_id "Inverter:Entry"){pos(x,y)}(unit 1)(exclude_from_sim yes)'
                             f'(in_bom no)(on_board no)(dnp no)(uuid "{uid(mark)}")'+
                             prop("Reference",mark,x,y)+prop("Value","Entry",x,y)+
                             f'(pin "1"(uuid "{uid(mark+"1")}"))'+self.section(mark)+')')

    def draw_part(self,p,x,y,flip=False):
        sym=ALL[p.name]
        self.libs[sym.name]=sym.emit()
        flag="yes" if p.fit=="DNP" else "no"
        bom="no" if p.fit=="LAND" else "yes"
        onboard="yes" if p.land else "no"
        mirror="(mirror y)" if flip else ""
        pieces=[f'(symbol(lib_id "Inverter:{sym.name}"){pos(x,y)}{mirror}(unit 1)(exclude_from_sim no)'
                f'(in_bom {bom})(on_board {onboard})(dnp {flag})(uuid "{uid(p.ref)}")']
        if p.name in ("Wire","Pad"):
            pieces += [prop("Reference",p.ref,x+3.81,y-1.27,True,"left",1.27,True),
                       prop("Value",p.value,x+3.81,y+1.27,True,"left",1.14)]
        else:
            offset=sym.h/2-1.9
            if sym.labels:
                offset=sym.box+1.905
            pieces += [prop("Reference",p.ref,x,y-offset,True,heavy=True),
                       prop("Value",p.value,x,y+offset,True,size=1.24)]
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
            sign=1 if dx>0 else -1
            length=33.02 if sym.labels else 20.32
            end=x+sign*length
            if SUPPLY.get(p.ref)==pin:
                pick=xx+sign*5.08
                self.wire(xx,yy,pick,yy)
                self.power(p.ref,pick,yy)
                xx=pick
            self.taps.append((sign,yy,xx,name,length))
        self.contents.append(" ".join(pieces)+self.section(p.ref)+")")

    def route(self,x):
        # Draw short buses as physical wire runs. Keep distant pages joined
        # by signal name, and stop a run at an unrelated column or long gap.
        def label(end,y,sign,name):
            orientation=pos(end,y,0 if sign>0 else 180)
            side="left" if sign>0 else "right"
            if len(loads[name])>1:
                self.new(f'(global_label {q(name)}(shape bidirectional){orientation}{fx(1.32,side)})')
            else:
                self.new(f'(label {q(name)}{orientation}{fx(1.32,side+" bottom")})')
        groups=defaultdict(list)
        for sign,yy,xx,name,length in sorted(self.taps):
            clusters=groups[(sign,name)]
            if not clusters or yy-clusters[-1][-1][0]>48.3:
                clusters.append([])
            clusters[-1].append((yy,xx,length))
        runs=[(sign,name,cluster) for (sign,name),clusters in groups.items() for cluster in clusters]
        busy=defaultdict(list)
        singles=[]
        for sign,name,cluster in sorted(runs,key=lambda v:-len(v[2])):
            if len(cluster)==1:
                singles.append((sign,name,cluster[0]))
                continue
            start,stop=cluster[0][0],cluster[-1][0]
            for track in (26.67,29.21,31.75,34.29,36.83):
                if all(b<start or a>stop for a,b in busy[sign,track]):
                    break
            else:
                singles.extend((sign,name,c) for c in cluster)
                continue
            busy[sign,track].append((start,stop))
            lane=x+sign*track
            end=x+sign*40.64
            for k,(y,xx,_) in enumerate(cluster):
                self.wire(xx,y,lane,y)
                if k<len(cluster)-1:
                    self.wire(lane,y,lane,cluster[k+1][0])
                    self.new(f'(junction(at {point(lane,y)})(diameter 0.76)(color 0 0 0 0))')
                if k==0:
                    self.wire(lane,y,end,y)
                    label(end,y,sign,name)
        for sign,name,(yy,xx,length) in singles:
            if any(a<=yy<=b for (s,_),segments in busy.items() if s==sign for a,b in segments):
                length=40.64
            end=x+sign*length
            self.wire(xx,yy,end,yy)
            label(end,yy,sign,name)

    def output(self):
        paper="A1" if self.key=="Root" else "A2"
        header=(f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{self.id}")(paper "{paper}")\n'
                f'(title_block(title {q(self.title)})(rev "C4  /  HOLD")(company "Modular UPS     /     distributed 450")'
                '(comment 1 "Guarded load end. No electrical, placement or assembly release."))')
        return "\n".join([header,"(lib_symbols",*self.libs.values(),")",*self.contents,"(embedded_fonts no))",""])

    def child(self,i):
        d=diagrams[self.key]
        self.text(18,19,f"{i:02}    /    "+d.heading,3.3,True)
        self.text(18,27,d.note,1.65)
        self.text(482,19,"INVERTER   /   C4      HOLD",1.8,True,TEAL)
        self.line(18,33,575,33)
        pitch=558/len(d.columns)
        for j,(caption,notes,refs) in enumerate(d.columns):
            first=18+pitch*j
            self.text(first+4,41,caption,2.0,True,TEAL)
            for k,note in enumerate(notes):
                self.text(first+4,48+4.6*k,note,1.4)
            self.line(first+4,62,first+pitch-4,62)
            if j:
                self.line(first,37,first,366)
            x=on_grid(first+pitch/2)
            heights=[ALL[products[ref].name].h for ref in refs]
            gap=min(9,(298-sum(heights))/len(refs))
            if gap < -.05:
                raise ValueError((self.key,caption,sum(heights)))
            y=66
            self.taps=[]
            prev_right=None
            for ref,h in zip(refs,heights):
                p=products[ref]
                # Flip the second resistor in a divider to keep the tap on one spine.
                flip=p.name=="Resistor" and p.nets["1"]==prev_right and prev_right not in (G,V,S,W,F,I)
                self.draw_part(p,x,on_grid(y+(h+gap)/2),flip)
                prev_right=p.nets["2"] if p.name=="Resistor" and not flip else None
                y+=h+gap
            self.route(x)
        self.line(18,370,575,370)
        self.text(18,379,"HOLD     /     All inhibit links open. No programming, assembly or electrical tests.",1.75,True)
        self.text(18,387,"Outlined labels cross sheets. Other names are local. Diamonds indicate source entries. Crossed parts are absent.",1.4)
        return self.output()


def index():
    root=Sheet("Root","Inverter, storage and manual appliance")
    root.text(20,21,"Inverter     /     bank and manual appliance",4.2,True)
    root.text(20,32,"One end unit     •     Single P2 star     •     Isolated communications     •     Factory GFCI and protected output cord",2.1)
    root.text(688,21,"INVERTER   /   C4      HOLD",2.2,True,TEAL)
    root.line(20,39,820,39)
    assert len(diagrams)<=45
    for i,(key,d) in enumerate(diagrams.items()):
        x,y=20+160*(i%5),52+51*(i//5)
        sheet=(f'(sheet(at {x} {y})(size 150 35)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)'
               f'{SKY}(fill(color 0 0 0 0))(uuid "{sheet_id(key)}")'+
               prop("Sheetname",key,x,y-2.54,True,"left",1.45,True)+
               prop("Sheetfile",key+".kicad_sch",x,y+37.54,True,"left",1.14)+
               f'(instances(project "Inverter"(path "/{ROOT_ID}"(page "{i+2}")))))')
        root.contents.append(sheet)
        root.text(x+5,y+7,f"{i+2:02}     /     "+d.heading,1.8,True)
        for j,(name,notes,refs) in enumerate(d.columns):
            root.text(x+5,y+14+5*j,name[6:],1.4)
    root.line(20,510,820,510)
    root.text(20,520,"Permission sequence",2.4,True,TEAL)
    root.text(20,530,"P1   →   bank and bias   →   independent checks   →   fresh RUN pair   →   powered S7   →   manual arm   →   S03 steady-bank grant   →   DC precharge and proof   →   manual OEM ON",1.8)
    root.text(20,539,"Rising DC gives no load authority. J402 unused. Keep OEM OFF until DC_READY. Start unloaded. AC may persist after DC loss. Fixed PE is never a current return.",1.8)
    root.line(20,547,820,547)
    root.text(20,557,"HOLD     /     Open links interrupt supplies and actuators. No physical release.",1.8,True)
    root.text(20,566,"See Endpoints.csv for the keyed connector and Safety.md for the missing independent proofs.",1.5)
    root.contents.append('(sheet_instances(path "/"(page "1")))')
    return root.output()


def render():
    for p in products.values():
        candidate=Symbol(p)
        old=ALL.setdefault(p.name,candidate)
        assert old.posts==candidate.posts and old.part.pads==p.pads and old.part.types==p.types,(p.ref,old.part.ref)
    files=lands.generate()
    files["Inverter.kicad_sch"]=index()
    for i,(key,d) in enumerate(diagrams.items(),2):
        files[key+".kicad_sch"]=Sheet(key,d.heading).child(i)
    files["Inverter.kicad_sym"]="\n".join(['(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")',
                                        supply_symbol(True),*[s.emit(True) for s in ALL.values()],")",""])
    libs=sorted(set(p.land.split(":")[0] for p in products.values() if p.land))
    lines=["(fp_lib_table (version 7)"]
    for k in libs:
        base={"C1":"${KIPRJMOD}/../Power","C2":"${KIPRJMOD}/../Control",
              "WireHands":"${KIPRJMOD}/../Control","C4":"${KIPRJMOD}"}.get(k,"${KICAD9_FOOTPRINT_DIR}")
        lines.append(f'  (lib (name "{k}")(type "KiCad")(uri "{base}/{k}.pretty")(options "")(descr ""))')
    files["fp-lib-table"]="\n".join(lines+[")",""])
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
