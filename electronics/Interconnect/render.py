"""Native KiCad 9 field drawing. Shared C2 text and stroke vocabulary, own project and symbols."""
from harness import *
from uuid import uuid5,NAMESPACE_URL
import json,sys,re

sys.path.insert(0,str(EL/"Control"))
import draw as ink
from draw import point,pos,prop,q,fx,segment,glyph,body,on_grid,TEAL,INK,SKY,STROKE,OUTLINE


def uid(t):
    return str(uuid5(NAMESPACE_URL,"modular-ups/interconnect/c3/"+t))


ROOT_ID=uid("root")
PROJ="Interconnect"
library={}


class Shape:
    def __init__(self,p):
        self.ports={}
        self.art=[]
        self.key=p.kind+"_"+p.ref
        self.p=p
        put=self.art.append
        kind=p.kind
        self.names=False
        self.box=None
        if kind in ("Jack","Board","Pilot"):
            self.ports["1"]=(-5.08,0,3.81)
            self.height=7.62
            put(f"(circle(center 0 0)(radius 1.27){STROKE}{OUTLINE})")
            if kind!="Board":
                put(segment((-.72,0),(.72,0)))
                if kind=="Jack":
                    put(segment((0,-.72),(0,.72)))
        elif kind in ("R","NTC","Fuse","C","Polar","Wire","NO","NC","LED"):
            self.height=11.43
            self.ports={"1":(-7.62,0,3.81),"2":(7.62,0,3.81)}
            if kind in ("R","NTC","Fuse"):
                put(body(3.81,1.27))
                if kind=="Fuse":
                    put(segment((-3.81,0),(3.81,0)))
                if kind=="NTC":
                    put(segment((-3,-1.9),(-2,-1.9),(2,1.9)))
            if kind=="Wire":
                put(segment((-3.81,0),(3.81,0)))
                for x in (-2,2):
                    put(f"(circle(center {x} 0)(radius 0.57){STROKE}{OUTLINE})")
            if kind in ("C","Polar"):
                for s in (-1,1):
                    put(segment((3.81*s,0),(.64*s,0)))
                    put(segment((.64*s,-1.8),(.64*s,1.8)))
                if kind=="Polar":
                    put(glyph("+",-2,1.5,1))
            if kind in ("NO","NC"):
                put(segment((-3.81,0),(-1.9,0),(1.9,1.7 if kind=="NO" else 0)))
                put(segment((1.9,0),(3.81,0)))
                for s in (-1,1):
                    put(f"(circle(center {1.9*s} 0)(radius 0.45){STROKE}{OUTLINE})")
            if kind=="LED":
                put(segment((-3.81,0),(3.81,0)))
                put(segment((-1.6,-1.5),(-1.6,1.5)))
                put(segment((-1.6,0),(1.6,1.5),(1.6,-1.5),(-1.6,0)))
                for x in (0,1.5):
                    put(segment((x,1.1),(x-1,2.1),(x-.85,1.6)))
        else:
            self.names=True
            left,right=[],[]
            if kind=="Cam":
                left,right=["1"],["2","3"]
            elif kind=="Selector":
                left,right=["2","5"],["1","3","4","6"]
            elif kind in ("EStop","Breaker","Holder"):
                left,right=list(p.pins)[::2],list(p.pins)[1::2]
            elif kind in ("Pulse","Pickup"):
                left,right=["1","2"],list(p.pins)[2:]
            elif kind=="Jaw":
                left,right=["1"],["2","3","4"]
            else:
                left=list(p.pins)
            step=5.08
            self.box=2.54+step*(max(len(left),len(right))-1)/2
            self.height=2*self.box+11.43
            w=16.51 if right else 10.16
            put(body(w,self.box))
            for sign,row in enumerate([left,right]):
                for i,pin in enumerate(row):
                    y=step*((len(row)-1)/2-i)
                    self.ports[pin]=(w+5.08 if sign else -w-5.08,y,5.08)
            def path(a,b,open_=False):
                x1,y1,_=self.ports[a]
                x2,y2,_=self.ports[b]
                put(segment((-6,y1),(-3,y1),(3,y2+1.5 if open_ else y2)))
                put(segment((3,y2),(6,y2)))
                for x,y in [(-3,y1),(3,y2)]:
                    put(f"(circle(center {x} {y})(radius 0.38){STROKE}{OUTLINE})")
            if kind in ("Breaker","EStop","Holder"):
                for a,b in zip(left,right):
                    path(a,b,kind=="Breaker")
                if kind!="Holder":
                    put(segment((0,-1.3),(0,1.3)))
            if kind=="Cam":
                path("1","2")
                put(segment((3,-2.54),(6,-2.54)))
                put(f"(circle(center 3 -2.54)(radius 0.38){STROKE}{OUTLINE})")
            if kind=="Selector":
                for a in left:
                    put(segment((-6,self.ports[a][1]),(1,self.ports[a][1])))
                for a in right:
                    put(segment((3,self.ports[a][1]),(6,self.ports[a][1])))
            if kind in ("Pulse","Pickup"):
                for x in (-.4,.4):
                    put(segment((x,self.box-.75),(x,.75-self.box)))
                for s in (-1,1):
                    for y in (-2.54,0,2.54):
                        put(f"(arc(start {3*s} {y-1.27})(mid {1.73*s} {y})(end {3*s} {y+1.27}){STROKE}{OUTLINE})")
                    put(f"(circle(center {4.2*s} 3.2)(radius 0.37){STROKE}{OUTLINE})")
                if kind=="Pickup":
                    put(glyph("5 → 6",4,-5.3,1.15))
            if kind=="Jaw":
                for a in right:
                    put(segment((-5,0),(4,self.ports[a][1])))
            if kind in ("Plug","Battery","Tee","Coil"):
                for _,y,_ in self.ports.values():
                    put(f"(circle(center 6.35 {y})(radius 0.8){STROKE}{OUTLINE})")
        assert self.ports.keys()==p.pins.keys(),p.ref

    def emit(self,local=False):
        p=self.p
        prefix="" if local else "Field:"
        h="" if self.names else "(hide yes)"
        data=[f"(symbol {q(prefix+self.key)}(pin_names(offset 1.27){h})(pin_numbers {h})",
              "(exclude_from_sim no)(in_bom yes)(on_board no)",
              prop("Reference",re.sub("[0-9]+.*","",p.ref),0,4.45,True,heavy=True),
              prop("Value",p.value,0,-4.45,True),prop("Footprint",""),prop("Datasheet",""),
              prop("Description","Field wiring  /  "+p.kind),
              f'(symbol {q(self.key+"_0_1")} {"".join(self.art)})',
              f'(symbol {q(self.key+"_1_1")}']
        for pin,(x,y,length) in self.ports.items():
            data.append(f"(pin passive line {pos(x,y,0 if x<0 else 180)}(length {length})"
                        f"(name {q(p.pins[pin])}{fx(1.16)})(number {q(pin)}{fx(1.04)}))")
        return "\n".join(data+["))"])


def sid(k):
    return uid("path/"+k)


class Sheet(ink.Sheet):
    def __init__(self,key,title):
        super().__init__(key,title)
        self.id=ROOT_ID if key=="Root" else uid("file/"+key)

    def new(self,field):
        self.contents.append(field[:-1]+f'(uuid "{uid(self.key+str(len(self.contents)))}"))')

    def device(self,p,x,y):
        symbol=library[p.ref]
        self.libs[symbol.key]=symbol.emit()
        data=[f'(symbol(lib_id "Field:{symbol.key}"){pos(x,y)}(unit 1)(exclude_from_sim no)',
              f'(in_bom {"yes" if p.qty else "no"})(on_board no)(dnp no)(uuid "{uid(p.ref)}")']
        if len(p.pins)==1:
            data+=[prop("Reference",p.ref,x+3.81,y-1.27,True,"left",1.27,True),
                   prop("Value",p.value,x+3.81,y+1.27,True,"left",1.18)]
        else:
            dx=(symbol.box or 1.65)+1.98
            data+=[prop("Reference",p.ref,x,y-dx,True,heavy=True),
                   prop("Value",p.value,x,y+dx,True,size=1.23)]
        for k,v in [("Footprint",""),("Datasheet",""),("MPN",p.code),("Purpose",p.note),
                    ("Scope",p.scope),("Qty",p.qty),("Release","HOLD")]:
            data.append(prop(k,v,x,y))
        for pin,(dx,dy,_) in symbol.ports.items():
            data.append(f'(pin {q(pin)}(uuid "{uid(p.ref+"."+pin)}"))')
            xx,yy=x+dx,y-dy
            net=p.nets[pin]
            if net==NC:
                self.new(f"(no_connect(at {point(xx,yy)}))")
            else:
                self.taps.append((1 if dx>0 else -1,yy,xx,net,29.21 if symbol.names else 17.78))
        path="/"+ROOT_ID+"/"+sid(self.key)
        data.append(f'(instances(project "{PROJ}"(path {q(path)}(reference {q(p.ref)})(unit 1)))))')
        self.contents.append(" ".join(data))

    def output(self):
        header=(f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{self.id}")(paper "A2")\n'
                f'(title_block(title {q(self.title)})(rev "C3  /  HOLD")(company "Modular UPS     /     distributed station")'
                '(comment 1 "Field wiring only. No PCB, construction or energisation authority."))')
        return "\n".join([header,"(lib_symbols",*self.libs.values(),")",*self.contents,"(embedded_fonts no))",""])

    def child(self,i):
        title,context,cols=pages[self.key]
        self.text(18,19,f"{i:02}    /    "+title,3.3,True)
        self.text(18,27,context,1.65)
        self.text(480,19,"FIELD   /   C3      HOLD",1.8,True,TEAL)
        self.line(18,33,575,33)
        pitch=558/len(cols)
        for j,(caption,notes,refs) in enumerate(cols):
            first=18+pitch*j
            self.text(first+4,41,f"{j+1:02}    "+caption,1.98,True,TEAL)
            for k,note in enumerate(notes):
                self.text(first+4,48+4.6*k,note,1.4)
            self.line(first+4,62,first+pitch-4,62)
            if j:
                self.line(first,37,first,366)
            x=on_grid(first+pitch/2)
            heights=[library[r].height for r in refs]
            gap=min(15,(298-sum(heights))/len(refs))
            assert gap>=0,(self.key,caption,sum(heights))
            y=66
            self.taps=[]
            for ref,h in zip(refs,heights):
                self.device(parts[ref],x,on_grid(y+(h+gap)/2))
                y+=h+gap
            self.route(x)
        self.line(18,370,575,370)
        self.text(18,379,"HOLD     /     "+("Single passive cap. No copper to P1 or P2." if self.key=="Cap" else "One of three identical stations. Detachable mates are in Mates.csv."),1.75,True)
        self.text(18,387,"Outlined labels cross pages. Board landmarks name actual board and pad. Field references and inter-sheet names are local to this assembly.",1.4)
        return self.output()


def index():
    r=Sheet("Root","Wiring, controls and passive end")
    r.text(18,21,"Field wiring     /     station and passive cap",3.8,True)
    r.text(18,32,"Three station harnesses once each     •     One passive cap total     •     A to inverter, B to end     •     All removable interfaces cold only",1.85)
    r.text(477,21,"INTERCONNECT   /   C3      HOLD",1.8,True,TEAL)
    r.line(18,39,575,39)
    for i,(key,(title,_,columns)) in enumerate(pages.items()):
        x,y=18+140*(i%4),49+54*(i//4)
        sh=(f'(sheet(at {x} {y})(size 135 41)(exclude_from_sim no)(in_bom yes)(on_board no)(dnp no)'
            f'{SKY}(fill(color 0 0 0 0))(uuid "{sid(key)}")'+
            prop("Sheetname",key,x,y-2.54,True,"left",1.55,True)+
            prop("Sheetfile",key+".kicad_sch",x,y+43.54,True,"left",1.2)+
            f'(instances(project "{PROJ}"(path "/{ROOT_ID}"(page "{i+2}")))))')
        r.contents.append(sh)
        r.text(x+5,y+8,f"{i+2:02}    /    "+title,1.55,True)
        for j,(col,notes,refs) in enumerate(columns):
            r.text(x+5,y+15+5.3*j,col,1.26)
    r.line(18,331,575,331)
    r.text(18,342,"Permanent wiring and installation interfaces",2.1,True,TEAL)
    r.text(18,351,"BT101 → post fuse → JBAT → S0 → Power     •     Power → FH501 → J104 → FH1101 → Power → W9601     •     J554 → J104.2 → W9601.P2",1.65)
    r.text(18,360,"Mechanical contacts shown released. Spring selector centre OFF. X leads identify board pads. Use Links, Mates and Wires with both native board roots.",1.55)
    r.line(18,370,575,370)
    r.text(18,379,"HOLD     /     Wiring trial only. No ordering, construction, connection or operation.",1.8,True)
    r.text(18,388,"Only the Cap sheet belongs to the separate passive end. No state or drawing here closes a missing board inhibit.",1.4)
    r.contents.append('(sheet_instances(path "/"(page "1")))')
    return r.output()


def render():
    ink.loads=uses
    for ref,p in parts.items():
        library[ref]=Shape(p)
    result={PROJ+".kicad_sch":index()}
    for i,(page,d) in enumerate(pages.items(),2):
        result[page+".kicad_sch"]=Sheet(page,d[0]).child(i)
    result["Field.kicad_sym"]="\n".join(['(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")',
                                         *[s.emit(True) for s in library.values()],")",""])
    result["sym-lib-table"]='(sym_lib_table (version 7)(lib (name "Field")(type "KiCad")(uri "${KIPRJMOD}/Field.kicad_sym")(options "")(descr "C3 field contacts")))\n'
    result[PROJ+".kicad_pro"]=json.dumps({"meta":{"filename":"Interconnect.kicad_pro","version":1}},indent=2)+"\n"
    return result


if __name__=="__main__":
    build()
    for k,v in render().items():
        (HERE/k).write_text(v,encoding="utf-8")
