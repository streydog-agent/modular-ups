"""KiCad 9 board construction and explicit geometry helpers. All coordinates are millimetres."""
from math import dist
from pathlib import Path
import os
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pcbnew as k

from capture import uid, capture
from design import articles, head, tap, tail, service


F = k.F_Cu
B = k.B_Cu
mm = k.FromMM
ORIGIN = (100, 70)


def point(p):
    return k.VECTOR2I(mm(ORIGIN[0]+p[0]), mm(ORIGIN[1]+p[1]))


def position(v):
    return tuple(round(t-v0, 6) for t,v0 in zip(k.ToMM(v),ORIGIN))


def get_nodes(key):
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp)/"export.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", str(xml), key+".kicad_sch"], check=True)
        root = ET.parse(xml)
        return {(p.get("ref"),p.get("pin")): (n.get("name"),p.get("pinfunction"),p.get("pintype"))
                for n in root.findall("./nets/net") for p in n.findall("node")}


def legend(t, xy, height, width):
    t.SetPosition(point(xy))
    t.SetTextSize(k.VECTOR2I(mm(height),mm(height)))
    t.SetTextThickness(mm(width))
    t.SetTextAngleDegrees(0)
    t.SetVisible(True)


class Board:
    def __init__(self, article):
        self.article = article
        self.width, self.height = article.size
        self.nodes = get_nodes(article.key)
        self.pads = {}
        self.nets = {}
        self.b = b = k.BOARD()
        b.SetCopperLayerCount(2 if article in (tail, service) else 4)
        settings = b.GetDesignSettings()
        settings.m_MinClearance = mm(.20)
        settings.m_CopperEdgeClearance = mm(.50)
        settings.m_TrackMinWidth = mm(.20)
        doc = b.GetTitleBlock()
        doc.SetTitle(article.title)
        doc.SetRevision('L3.2')
        doc.SetComment(0,'Unpowered review only. No fabrication.')
        b.SetTitleBlock(doc)
        w,h = article.size
        for a,z in [((0,0),(w,0)),((w,0),(w,h)),((w,h),(0,h)),((0,h),(0,0))]:
            self.line(a,z,k.Edge_Cuts,.05)
        for key in sorted({n[0] for n in self.nodes.values()}):
            self.nets[key] = net = k.NETINFO_ITEM(b,key)
            b.Add(net)
        for p in article.parts:
            lib, name = p.footprint.split(':')
            path = os.environ.get("KICAD9_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
            fp = k.FootprintLoad(f'{path}/{lib}.pretty',name)
            assert fp, p
            fp.SetFPIDAsString(p.footprint)
            fp.SetReference(p.ref)
            fp.SetExcludedFromBOM(False)
            fp.SetValue(p.value)
            fp.SetPosition(point(p.mm[:2]))
            fp.SetOrientationDegrees(p.mm[2])
            fp.SetSheetfile(article.key+".kicad_sch")
            fp.SetSheetname("")
            locator = k.KIID_PATH()
            locator.push_back(k.KIID(uid(article.key+"/"+p.ref)))
            fp.SetPath(locator)
            fp.Value().SetVisible(False)
            legend(fp.Reference(),p.mm[3:],.80,.13)
            b.Add(fp)
            for pad in fp.Pads():
                pn = pad.GetNumber()
                net, func, kind = self.nodes[p.ref,pn]
                pad.SetPinFunction(func)
                pad.SetPinType(kind)
                pad.SetNet(self.nets[net])
                self.pads[p.ref+"."+pn] = (position(pad.GetPosition()),net)
        assert len(self.pads) == len(self.nodes)

    def line(self, a, z, layer=k.F_SilkS, width=.15):
        s = k.PCB_SHAPE(self.b)
        s.SetShape(k.SHAPE_T_SEGMENT)
        s.SetLayer(layer)
        s.SetWidth(mm(width))
        s.SetStart(point(a))
        s.SetEnd(point(z))
        self.b.Add(s)

    def silk(self, x, y, text, h=.8, width=.13, angle=0):
        t = k.PCB_TEXT(self.b)
        t.SetLayer(k.F_SilkS)
        t.SetText(text)
        legend(t,(x,y),h,width)
        t.SetTextAngleDegrees(angle)
        self.b.Add(t)

    def wire(self, signal, *points, width=.3, layer=F):
        pts = []
        for p in points:
            if isinstance(p,str):
                p, name = self.pads[p]
                assert name == '/'+signal, (signal,name,p)
            pts.append(p)
        for a,z in zip(pts,pts[1:]):
            if dist(a,z) < .00001:
                continue
            t = k.PCB_TRACK(self.b)
            t.SetStart(point(a))
            t.SetEnd(point(z))
            t.SetWidth(mm(width))
            t.SetLayer(layer)
            t.SetNet(self.nets['/'+signal])
            self.b.Add(t)
        return sum(dist(a,z) for a,z in zip(pts,pts[1:]))

    def via(self, signal, p):
        v = k.PCB_VIA(self.b)
        v.SetPosition(point(p))
        v.SetWidth(F,mm(.65))
        v.SetDrill(mm(.30))
        v.SetLayerPair(F,B)
        v.SetNet(self.nets['/'+signal])
        self.b.Add(v)
        return p

    def plane(self, signal, layer, start, stop):
        z = k.ZONE(self.b)
        z.SetLayer(layer)
        z.SetNet(self.nets['/'+signal])
        z.SetZoneName(signal)
        z.SetLocalClearance(mm(.25))
        z.SetMinThickness(mm(.25))
        z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        z.Outline().NewOutline()
        for p in ((start,.6),(stop,.6),(stop,self.height-.6),(start,self.height-.6)):
            z.Outline().Append(point(p))
        self.b.Add(z)

    def split(self, x, logic, ret):
        self.plane(ret, k.In1_Cu, .6, x-4)
        self.plane(logic, k.In2_Cu, .6, x-4)
        self.plane('CLK_R_ISO', k.In1_Cu, x+4, self.width-.6)
        self.plane('CLK5_ISO', k.In2_Cu, x+4, self.width-.6)
        for layer in (F,k.In1_Cu,k.In2_Cu,B):
            z = k.ZONE(self.b)
            z.SetLayer(layer)
            z.SetIsRuleArea(True)
            z.SetZoneName("No copper across isolation")
            z.SetDoNotAllowTracks(True)
            z.SetDoNotAllowVias(True)
            z.SetDoNotAllowPads(True)
            z.SetDoNotAllowCopperPour(True)
            z.SetDoNotAllowFootprints(False)
            z.Outline().NewOutline()
            for p in ((x-3.5,0),(x+3.5,0),(x+3.5,self.height),(x-3.5,self.height)):
                z.Outline().Append(point(p))
            self.b.Add(z)

    def save(self):
        name = self.article.key+".kicad_pcb"
        project = Path(self.article.key+".kicad_pro")
        intended = json.loads(project.read_text())
        k.SaveBoard(name,self.b)
        # Save and reload to attach project rules before running KiCad's zone filler.
        if self.article in (head, tap):
            stack = """
            (stackup
                (layer "F.SilkS" (type "Top Silk Screen"))
                (layer "F.Paste" (type "Top Solder Paste"))
                (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
                (layer "F.Cu" (type "copper") (thickness 0.035))
                (layer "dielectric 1" (type "prepreg") (thickness 0.22) (material "FR4") (epsilon_r 4.2) (loss_tangent 0.02))
                (layer "In1.Cu" (type "copper") (thickness 0.035))
                (layer "dielectric 2" (type "core") (thickness 1.02) (material "FR4") (epsilon_r 4.2) (loss_tangent 0.02))
                (layer "In2.Cu" (type "copper") (thickness 0.035))
                (layer "dielectric 3" (type "prepreg") (thickness 0.22) (material "FR4") (epsilon_r 4.2) (loss_tangent 0.02))
                (layer "B.Cu" (type "copper") (thickness 0.035))
                (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
                (layer "B.Paste" (type "Bottom Solder Paste"))
                (layer "B.SilkS" (type "Bottom Silk Screen"))
                (copper_finish "None")
                (dielectric_constraints yes)
            )
            """
            f = Path(name)
            f.write_text(f.read_text().replace('(setup','(setup'+stack,1))
        b = k.LoadBoard(name)
        if self.article in (head, tap):
            k.ZONE_FILLER(b).Fill(b.Zones())
        k.SaveBoard(name,b)
        # pcbnew defaults can replace project minima on first save.
        saved = json.loads(project.read_text())
        saved["board"]["design_settings"]["rules"].update(intended["board"]["design_settings"]["rules"])
        saved["net_settings"]["classes"][0].update(intended["net_settings"]["classes"][0])
        project.write_text(json.dumps(saved,indent=2)+"\n")
        return name


def route_isolator(b, tx):
    x, y, ref, logic, ret = ((49,20,'38','CLK3_H','HEAD_RET') if tx else (43,8,'18','V3V3','PGND'))
    b.split(x,logic,ret)
    u = 'U'+ref+'01.'
    for sign, pin_v, pin_g, cap, pos, neg, pin_far in (
            (-1, 1, 2, 'C'+ref+'01.',logic,ret,8),
            (1, 16, 15, 'C'+ref+'02.','CLK5_ISO','CLK_R_ISO',9)):
        # Direct front-side decoupling loops. Each far return has its own via.
        for idx, pin, signal, dy0, dy1 in ((1,pin_v,pos,-4.445,-4.76),
                                           (2,pin_g,neg,-3.175,-2.86)):
            b.wire(signal,u+str(pin),(x+sign*6.25,y+dy0),
                   (x+sign*6.565,y+dy1),cap+str(idx),
                   b.via(signal,(x+sign*9.55,y+dy1)),width=.45)
        b.wire(neg,u+str(pin_far),b.via(neg,(x+sign*6.45,y+4.445)),width=.45)
    strap = logic if tx else ret
    b.wire(strap, u+'4', u+'5', b.via(strap,(x-6.45,y+.635)), width=.40)
    if not tx:
        b.wire(ret,u+'5',u+'6',width=.40)
    for side,signal,pin,out in ((1,'CLK_A',12,2),(-1,'CLK_B',13,3)):
        # Pair width 0.25, gap 0.50, no layer crossings, symmetric fanout.
        start = [u+str(pin),(x+6.15,y+side*.635),(x+6.41,y+side*.375)]
        if tx:
            tee = (61,y+side*.375)
            b.wire(signal,*start,tee,(68.75,y+side*.375),(70.375,y+side*2),
                   'J3801.'+str(out),width=.25)
            b.wire(signal,tee,'R3801.'+str(out-1),width=.25)
        else:
            tee = 'J1801.'+str(out)
            b.wire(signal,*start,(53.5,y+side*.375),(55.125,y+side*2),tee,width=.25)
            b.wire(signal,tee,(56.5,y+side*2),(58.125,y+side*.375),(60.875,y+side*.375),
                   (62.5,y+side*2),'J1802.'+str(out),width=.25)


def route_head():
    b = Board(head)
    route_isolator(b, True)
    v, g, r = 'CLK3_H','HEAD_RET','CLK_RST'
    # 10 MHz and all counter transitions are on F.Cu over the Head return.
    b.wire('XO_10M','X3801.3','U3805.1',width=.25)
    b.wire('CLK_2','U3805.3','U3805.4',width=.25)
    b.wire('CLK_10','U3805.7',(29.25,23.175),(29.25,25),(30.25,26),
           (34,26),(35,25),(35,21.635),(34,20.635),'U3805.12',width=.25)
    b.wire('CLK_50','U3805.9',(31.2,24.445),(30.5,23.745),(30.5,17.525),
           (31.2,16.825),'U3805.15',width=.25)
    b.wire('CLK_TX','U3805.13',(35,19.365),(37.54,21.905),'U3801.6',width=.25)
    # Reset only on the rear layer, referenced to a solid local 3.3 V plane.
    v1 = b.via(r,(25,16.825))
    v2 = b.via(r,(34.5,18.095))
    vr = b.via(r,(14,20.9125))
    b.wire(r,'R3803.2',vr)
    b.wire(r,'J3804.3',(7,20),(7.9125,20.9125),vr,(20.25,20.9125),(24.3375,16.825),
           v1,(31,16.825),(32.27,18.095),v2,layer=B)
    b.wire(r,v1,'U3805.2')
    b.wire(r,v2,'U3805.14')
    b.wire(v,'R3803.1',b.via(v,(14,19.0875)),width=.4)
    # Local bypass and bulk.
    b.wire(v,'C3807.1',b.via(v,(11.25,12.525)),width=.50)
    b.wire(g,'C3807.2',b.via(g,(11.25,15.475)),width=.50)
    b.wire(v,b.via(v,(15,15.43)),'C3805.1',(18.825,15.43),'X3801.4','X3801.1',width=.4)
    b.wire(g,'C3805.2',b.via(g,(15,17.33)),width=.4)
    b.wire(g,'X3801.2',b.via(g,(22.4,17.205)),width=.4)
    b.wire(v,'U3805.16',(32.475,14.5),(31.525,13.55),'C3804.1',
           b.via(v,(30.25,12.50)),width=.4)
    b.wire(g,'C3804.2',b.via(g,(34.7,12.5)),width=.4)
    b.wire(g,'U3805.8',b.via(g,(25.5,24.445)),width=.4)
    for idx,signal,dy,dy2 in ((1,'CLK5_ISO',12.30,11.775),(2,'CLK_R_ISO',14.20,14.725)):
        b.wire(signal,b.via(signal,(58.15,dy)),'C3803.'+str(idx),(60.6,dy),
               (61.125,dy2),'C3806.'+str(idx),b.via(signal,(64.15,dy2)),width=.45)
    # Legible harness orientation and domain labels.
    b.silk(22,4.2,"S18    /    100 kHz",1.45,.24)
    b.silk(21.8,7,"10 MHz     x     1 / 100",.95,.16)
    b.line((2,29),(43,29),width=.22)
    b.silk(22.5,32,"LOCAL   /   HEAD RET",1.15,.18)
    b.silk(22.5,35.5,"REVIEW ONLY    /    NO POWER",.95,.16)
    b.silk(49,7,"ISOLATION",.95,.16,90)
    b.silk(49,33,"NO BOND",.95,.16,90)
    for y in (1.5,9.5,27.5,35.5):
        for x in (46.5,51.5):
            b.line((x,y),(x,y+3))
    b.line((54,29),(75,29),width=.22)
    b.silk(64.5,32,"FLOATING 5 V",1.05,.18)
    b.silk(64.5,35.5,"TO   J1801",.95,.16)
    for p,label in enumerate(("3V3","0","R")):
        b.silk(2,12+p*4,label)
    for p,label in enumerate(("+5","A","B","0")):
        b.silk(75,26-p*4,label)
    b.silk(68,10,"+5")
    b.silk(68,6,"0")
    b.save()


def route_tap():
    b = Board(tap)
    route_isolator(b, False)
    b.wire('CLK_RX','U1801.3',(33,6.095),(31.095,8),'J1805.2',width=.25)
    b.wire('CLK5_ISO','C1803.1',b.via('CLK5_ISO',(53.55,11.05)),width=.45)
    b.wire('CLK_R_ISO','C1803.2',b.via('CLK_R_ISO',(53.55,12.95)),width=.45)
    # The two supply pins have a straight top path in addition to their inner planes.
    b.wire('CLK5_ISO','J1801.1','J1802.1',width=.75)
    b.wire('CLK_R_ISO','J1801.4','J1802.4',width=.75)
    b.silk(11.5,3,"M18    /    RX",1.15,.18)
    b.line((2,5),(21,5),width=.18)
    b.silk(11.5,7.5,"LOCAL    3V3",.95,.16)
    b.silk(11.5,10,"PHASE LOGIC",.95,.16)
    b.silk(11.5,12.5,"RESERVED",.95,.16)
    for i,text in enumerate(("3V3","RX","0")):
        b.silk(24,4+i*4,text)
    b.silk(59.5,4,"IN   >")
    b.silk(59.5,12,">   OUT")
    for i,text in enumerate(("+5","A","B","0")):
        b.silk(66,14-i*4,text)
    b.save()


def route_tail():
    b = Board(tail)
    b.wire('CLK_A','J1806.1',(6,11.5),(6.3125,11.8125),'R1803.1',width=.4)
    b.wire('CLK_B','J1806.2',(6,7.5),(6.3125,7.1875),'R1803.2',width=.4)
    b.silk(7.5,2.2,"CLOCK END",.95,.16)
    b.silk(7.5,15.1,"120R   1%",.95,.16)
    b.silk(7.5,17.3,"A=2     B=3")
    b.silk(1.15,11.5,"A")
    b.silk(1.15,7.5,"B")
    b.save()


def route_service():
    b = Board(service)
    # Six isolated conductors. The two test pads sit inline.
    for i, (sig, y) in enumerate([('CANH',1),('CANL',-1)],1):
        b.wire(sig, f'J1301.{i}',(13,28+2*y),(13.73,28+1.27*y),f'TP1301.{i}',
               (22,28+1.27*y),(23.0425,28+2.3125*y),f'R1301.{i}',width=.45)
    for code, yc, signals in ((2,17,('HEALTH_F_B','HEALTH_R')),(3,6,('DOCK_F_B','DOCK_R'))):
        for i, signal in enumerate(signals,1):
            y = 1 if i==1 else -1
            b.wire(signal,f'J130{code}.{i}',(17,yc+2*y),(18.0875,yc+.9125*y),
                   f'R130{code}.{i}',width=.4)
    for y, status, val, pair in [(6,'DOCK','3k32',('S9','S10')),
                                 (17,'HEALTH','2k20',('S7','S8')),
                                 (28,'CAN','120R',('S1','S2'))]:
        b.silk(41,y-1,status,1.2,.2)
        b.silk(41,y+1.6,val,.95,.16)
        b.silk(6,y+2,pair[0])
        b.silk(6,y-2,pair[1])
    for y in [11.5,22.5]:
        b.line((2,y),(47,y),width=.2)
    b.silk(50,18,"H04   /   OPERATING CAP",1.05,.17,90)
    b.silk(24,34,"NO POWER    /    NO EARTH")
    b.save()


if __name__ == "__main__":
    capture()
    route_head()
    route_tap()
    route_tail()
    route_service()
