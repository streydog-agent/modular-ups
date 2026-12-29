"""C4 signal carrier. No appliance current on this PCB. Dimensions are mm."""
import csv
import math
import os
from pathlib import Path
import re

import pcbnew as k

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "electronics/Inverter"
STOCK = Path(os.getenv("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
ORIGIN = (100, 80)
DRAWING = HERE / "Inverter.kicad_pcb"
CIRCUIT = {r["Ref"]:r for r in csv.DictReader((SOURCE/"Netlist.csv").open())}
SYMBOLS = {m[2]:m[1] for line in (SOURCE/"Inverter.kicad_sch").read_text().splitlines()
           if line.startswith("(symbol(lib_id") and
           (m:=re.search(r'\(uuid "([^"]+)"\).*?\(property "Reference" "([^"]+)"',line))}
SITE = next(r for r in csv.DictReader((HERE.parent/"Interface.csv").open()) if r["Board"]=="Inverter")
MOUNTS = [tuple(map(float,s.split())) for s in SITE["hole_centres_uv_mm"].split("|")]
LABEL = ("C4","C3","C2","C1","P2","S1","S2","ST","S8","S4","S3","RC1","RC2")
SOURCE_PINS = ("JINV1.C4","JINV1.C3","JINV1.C2","JINV1.C1","J9106.P2",
               "J9106.S1","J9106.S2","S9150.12","J9106.S8","J9106.S4",
               "J9106.S3","J402.1","J402.2")
TERMS = {f"W{i}":p for i,p in enumerate(SOURCE_PINS,1)}
F, B = k.F_Cu, k.B_Cu
mm = k.FromMM


def point(x,y):
    return k.VECTOR2I(mm(x+ORIGIN[0]),mm(y+ORIGIN[1]))


def location(vec):
    return tuple(round(k.ToMM(v)-offset,6) for v,offset in zip((vec.x,vec.y),ORIGIN))


def pin_net(ref,pin):
    return dict(e.split("=") for e in CIRCUIT[ref]["Pin_nets"].split())[pin]


def path_length(chain):
    return sum(math.dist(a,b) for a,b in zip(chain,chain[1:]))


class Carrier:
    def __init__(self):
        k.KIID.SeedGenerator(119450)
        self.pcb = k.BOARD()
        self.pcb.SetCopperLayerCount(2)
        ds = self.pcb.GetDesignSettings()
        ds.SetAuxOrigin(point(0,0))
        ds.SetGridOrigin(point(0,0))
        ds.SetBoardThickness(mm(1.6))
        ds.m_SolderMaskExpansion=mm(.05)
        ds.m_SolderMaskMinWidth=mm(.10)
        ds.m_TentViasFront=ds.m_TentViasBack=True
        self.nets={}
        self.locations={}
        self.pads={}
        self.length={}
        self.vias=0
        for net in sorted({pin_net(*s.split(".")) for s in SOURCE_PINS}):
            n=k.NETINFO_ITEM(self.pcb,"/"+net)
            self.pcb.Add(n)
            self.nets[net]=n

    def line(self,x1,y1,x2,y2,layer=k.F_SilkS,width=.15):
        mark=k.PCB_SHAPE(self.pcb)
        mark.SetShape(k.SHAPE_T_SEGMENT)
        mark.SetLayer(layer)
        mark.SetStart(point(x1,y1))
        mark.SetEnd(point(x2,y2))
        mark.SetWidth(mm(width))
        self.pcb.Add(mark)

    def text(self,content,x,y,size=1.,width=.16,angle=0,layer=k.F_SilkS):
        t=k.PCB_TEXT(self.pcb)
        t.SetLayer(layer)
        t.SetText(content)
        t.SetTextSize(k.VECTOR2I(mm(size),mm(size)))
        t.SetTextThickness(mm(width))
        t.SetTextAngleDegrees(angle)
        t.SetMirrored(layer==k.B_SilkS)
        t.SetPosition(point(x,y))
        self.pcb.Add(t)

    def part(self,ref,x,y,angle=0,back=False,refxy=None):
        wire = ref in TERMS
        hole = ref.startswith('H')
        fp = ("Adapter:Wire_24AWG" if wire else "MountingHole:MountingHole_2.7mm_M2.5"
              if hole else CIRCUIT[ref]["Footprint"])
        lib,name = fp.split(":")
        folder={"Adapter":HERE,"C4":SOURCE}.get(lib,STOCK)/(lib+".pretty")
        item=k.FootprintLoad(str(folder),name)
        assert item is not None, (lib,name)
        # Keep the stock UUID sequence. Repeat the local library's only edit.
        if lib=="Resistor_SMD":
            ink=[p for p in item.GraphicalItems() if p.GetLayer()==k.F_SilkS]
            assert len(ink)==2 and all(p.GetWidth()==mm(.12) for p in ink)
            for p in ink:
                p.SetWidth(mm(.15))
        item.SetFPID(k.LIB_ID(lib,name))
        item.SetReference(ref)
        value=TERMS[ref] if wire else "M2.5" if hole else CIRCUIT[ref]["Value"]
        item.SetValue(value)
        self.pcb.Add(item)
        item.SetPosition(point(x,y))
        if back:
            item.SetLayerAndFlip(B)
        item.SetOrientationDegrees(angle)
        if hole or wire:
            item.SetAttributes(item.GetAttributes() | k.FP_BOARD_ONLY)
        else:
            item.SetPath(k.KIID_PATH("/"+SYMBOLS[ref]))
            item.SetSheetname("/")
            item.SetSheetfile("Inverter.kicad_sch")
        if hole or wire or back:
            item.SetExcludedFromBOM()
            item.SetExcludedFromPosFiles()
        item.Reference().SetVisible(bool(refxy))
        item.Value().SetVisible(False)
        if refxy:
            field=item.Reference()
            field.SetTextSize(k.VECTOR2I(mm(1.),mm(1.)))
            field.SetTextThickness(mm(.16))
            field.SetTextAngleDegrees(0)
            field.SetPosition(point(*refxy))
        for i in range(len(item.Models())):
            item.Models()[i].m_Filename="${KIPRJMOD}/Shapes/"+name+".step"
        self.locations[ref]=(x,y,angle,"B" if back else "F")
        for pad in item.Pads():
            if hole:
                continue
            i=pad.GetNumber()
            net = pin_net(*TERMS[ref].split(".")) if wire else pin_net(ref,i)
            pad.SetNet(self.nets[net])
            self.pads[ref+"."+i]=(net,location(pad.GetPosition()))

    def trace(self,net,path,width=.4,layer=F):
        for a,b in zip(path,path[1:]):
            if math.dist(a,b)<.00001:
                continue
            dx,dy=map(abs,(a[0]-b[0],a[1]-b[1]))
            assert min(dx,dy,abs(dx-dy))<1e-5,(a,b)
            trace=k.PCB_TRACK(self.pcb)
            trace.SetNet(self.nets[net])
            trace.SetLayer(layer)
            trace.SetStart(point(*a))
            trace.SetEnd(point(*b))
            trace.SetWidth(mm(width))
            self.pcb.Add(trace)
        self.length[net]=self.length.get(net,0)+path_length(path)

    def via(self,net,xy):
        hole=k.PCB_VIA(self.pcb)
        hole.SetPosition(point(*xy))
        hole.SetLayerPair(F,B)
        hole.SetNet(self.nets[net])
        hole.SetWidth(F,mm(.8))
        hole.SetDrill(mm(.35))
        self.pcb.Add(hole)
        self.vias+=1

    def join(self,wire,end,points=(),width=.4):
        net,a=self.pads[wire+".1"]
        end_net,b=self.pads[end]
        assert net==end_net, (wire,end)
        self.trace(net,[a,*points,b],width)

    def parts(self,iteration):
        for i,h in enumerate(MOUNTS,1):
            self.part("H"+str(i),*h)
        self.part("J9191",18,3,back=True)
        self.part("J9192",6,3,back=True)
        row=(8.25,11.25,14.25,17.25,22.25,27.5,31.5,36.75,40.25,45,48.5)
        for i,x in enumerate(row,1):
            self.part(f"W{i}",x,3)
            self.text(LABEL[i-1],x,6.05)
        yc = 14 if iteration==1 else 11.75
        xr = 65.25 if iteration < 3 else 63.75
        self.part("W12",xr,yc-1.75,90)
        self.part("W13",xr,yc+1.75,90)
        self.text("RC1",xr,yc-3.95)
        self.text("RC2",xr,yc+3.95)
        y = 12 if iteration==1 else 10.5
        self.part("R2206",12.75,y,180,refxy=(12.75,y+3.15))
        self.part("R2207",12.75,19.5 if iteration==1 else 17.5,180,refxy=(12.75,21.6 if iteration==1 else 19.6))
        self.part("R2205",29.5,y,refxy=(29.5,y+3.15))
        self.part("R9115",38.5,y,refxy=(38.5,y+3.15))
        self.part("U9122",54.5,yc,refxy=(54.5,yc+4.25))

    def copper(self,iteration):
        # Low-current branch of P2 and the distinctly isolated C4 target.
        for name,end,v in (("W1","J9192.1",(6,5.4)),("W5","J9191.1",(20.25,3))):
            n,a=self.pads[name+".1"]
            m,b=self.pads[end]
            assert n==m
            self.trace(n,[a,(a[0],3.15),v] if name=="W1" else [a,v],.45)
            self.via(n,v)
            self.trace(n,[v,b],.45,B)
        for wire,end in (("W2","R2206.2"),("W3","R2206.1"),
                         ("W6","R2205.1"),("W7","R2205.2"),
                         ("W8","R9115.1"),("W9","R9115.2")):
            x,y=self.pads[wire+".1"][1]
            u,v=self.pads[end][1]
            self.join(wire,end,[(x,6.7),(u,6.7+abs(u-x))])
        for wire,end,x in (("W1","R2207.2",7),("W4","R2207.1",18.5)):
            sx=self.pads[wire+".1"][1][0]
            u,v=self.pads[end][1]
            self.join(wire,end,[(sx,6.6),(x,6.6+abs(x-sx)),(x,v-3.5),
                                (x+math.copysign(3.5,u-x),v)])
        yu=self.pads["U9122.2"][1][1]
        self.join("W10","U9122.2",[(45,yu-2.5),(47.5,yu)])
        self.join("W11","U9122.1",[(48.5,7.2),(50.35,9.05)])
        for w,end in (("W12","U9122.4"),("W13","U9122.3")):
            y=self.pads[w+".1"][1][1]
            z=self.pads[end][1][1]
            self.join(w,end,[(61.45,y),(61.45-abs(y-z),z)])

    def draw(self,iteration):
        x,y=float(SITE['u_mm']),float(SITE['v_mm'])
        r=0 if iteration<3 else 1.5
        for a,b in (((r,0),(x-r,0)),((x,r),(x,y-r)),((x-r,y),(r,y)),((0,y-r),(0,r))):
            self.line(*a,*b,k.Edge_Cuts,.05)
        if r:
            d=r*(1-1/math.sqrt(2))
            for a,m,b in (((0,r),(d,d),(r,0)),((x-r,0),(x-d,d),(x,r)),
                          ((x,y-r),(x-d,y-d),(x-r,y)),((r,y),(d,y-d),(0,y-r))):
                arc=k.PCB_SHAPE(self.pcb)
                arc.SetShape(k.SHAPE_T_ARC)
                arc.SetLayer(k.Edge_Cuts)
                arc.SetWidth(mm(.05))
                arc.SetArcGeometry(point(*a),point(*m),point(*b))
                self.pcb.Add(arc)
        self.parts(iteration)
        self.copper(iteration)
        if iteration<3:
            self.text("C4    /    SIGNALS",31,22,1.25,.2)
            self.text("NO LOAD CURRENT",31,25)
            self.text("DRY",61.5,23,1.15,.18)
        else:
            self.legend()
        self.text("P2",18,6.1,layer=k.B_SilkS)
        self.text("C4",6,6.1,layer=k.B_SilkS)
        self.text("INVERTER     /     HOLD",37,14,1.5,.23,layer=k.B_SilkS)
        return self

    def legend(self):
        self.line(20.5,18.5,47,18.5)
        self.line(20.5,18.5,20.5,25.85)
        self.text("INVERTER   /   SIGNALS",33.8,21.1,1.2,.19)
        self.text("DISTRIBUTED  450     REV  1",33.8,24.3)
        self.text("CLOCK",12.75,23)
        self.text("CAN",29.5,16.5)
        self.text("LOOP",38.5,16.5)
        self.text("DRY CONTACT",58,21,1.15,.18)
        self.text("J402   /   NO POWER",58,24.2)
        self.text("LED",53.7,6.1)
        for x in (19.6,24.7,34.25,42.5):
            self.line(x,1.4,x,6.6)
        self.line(54.5,1.35,54.5,4.2,k.F_SilkS,.28)
        self.line(54.5,17.7,54.5,19.15,k.F_SilkS,.28)
        self.line(54.5,25.65,54.5,26.6,k.F_SilkS,.28)
        self.text("B / RETURN TARGETS",37,18,1,.16,layer=k.B_SilkS)
        self.text("P2 AND C4 MUST REMAIN SEPARATE",37,21.5,layer=k.B_SilkS)

    def save(self,target):
        assert k.SaveBoard(str(target),self.pcb,True)
