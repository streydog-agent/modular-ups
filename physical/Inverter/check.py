"""Rebuild three routing reviews and compare C4 native XML, copper and CAM."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
import xml.etree.ElementTree as ET
import pcbnew as k

import layout as g

HERE,SOURCE = g.HERE,g.SOURCE
PARTS={"R2205","R2206","R2207","R9115","U9122"}
TARGETS={"J9191","J9192"}
MECHANICAL={"H1","H2","H3","H4"}
WIRES={"W"+str(i) for i in range(1,14)}
HIDDEN={"J9106.S"+str(i) for i in [5,6,9,10,11,12]}
HIDDEN|={f"S9000{i}.{pin}" for i in (7,8) for pin in (21,22)}
OUTPUTS={"OEM_L":"INV90001.L","OEM_N":"INV90001.N"}
LOAD=HERE.parent/"Load"
BASE="7abdb79ac80eb8f229a7bb1286c9587209930d1a"
REMOVED={"J9301","J9302","W90001","QF90001"}


def read_csv(f):
    with f.open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


def schedule(filename,header,rows,write):
    s=io.StringIO()
    w=csv.writer(s,lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    p=HERE/filename
    if write:
        p.write_text(s.getvalue())
    assert p.read_bytes()==s.getvalue().encode(),p


def cli(work,*args):
    env=dict(os.environ,HOME=str(work),XDG_CONFIG_HOME=str(work/".config"))
    return subprocess.run(["kicad-cli",*args],env=env,check=True,capture_output=True,text=True).stdout


def freeze():
    # Compare every surviving pin, population and MPN, including lands.
    # Only the kit output assembly is deleted. No mating changes.
    def original(name):
        return subprocess.check_output(["git","show",BASE+":electronics/Inverter/"+name],cwd=HERE)
    assert original("Endpoints.csv")==(SOURCE/"Endpoints.csv").read_bytes()
    for name in ("Netlist.csv","BOM.csv"):
        old=list(csv.DictReader(io.StringIO(original(name).decode())))
        now=read_csv(SOURCE/name)
        before={r["Ref"]:r for r in old}
        after={r["Ref"]:r for r in now}
        assert len(old)==len(before)==20 and len(now)==len(after)==16
        assert before.keys()-after.keys()==REMOVED and not after.keys()-before.keys()
        assert before["U9122"]["Footprint"]=="Package_DIP:SMDIP-4_W9.53mm"
        before["U9122"]["Footprint"]="C4:AQY412EHAX"
        before["PE90001"]["Value"]="TE 130191   /   M5 bed"
        if name=="BOM.csv":
            assert before["PE90001"]["Candidate_MPN"]=="Panduit LCA12-10-L"
            before["PE90001"]["Candidate_MPN"]="130191"
        else:
            # Documentation of the existing spare pair, dielectric blanks
            # and factory face changes no pin or termination.
            for ref in ("JINV1","J9191","J9192","R2207","PE90001","INV90001"):
                before[ref]["Function"]=after[ref]["Function"]
        for ref,row in after.items():
            assert before[ref]==row,(name,ref,before[ref],row)
    # Lock the revised native sheet and compare every physical item to the routed board.
    assert hashlib.sha256((SOURCE/"Inverter.kicad_sch").read_bytes()).hexdigest()==(
        "b41862b433e152c5e10429fde64d3108d8dd2a0357b6a84dedc71c30c208a3c5")
    routed=subprocess.check_output(["git","show","87eea9f752b79d4d5ef74eed9911b17f5dd4a1f9:physical/Inverter/Inverter.kicad_pcb"],cwd=HERE)
    # 22 legend labels, 5 references and 8 resistor silk strokes. No change to pads, drills,
    # contact geometry, placement, vias, tracks, masks, text strings or positions.
    label=rb'(\(layer "[FB]\.SilkS"\)\s+\(uuid "[^"]+"\)\s+\(effects\s+\(font\s+)'
    small=rb'\(size (0\.84|0\.88|0\.9|0\.92|0\.94) \2\)(\s+)\(thickness 0\.15\)'
    resized,count=re.subn(label+small,rb'\1(size 1 1)\3(thickness 0.16)',routed)
    stroke=rb'\(width 0\.12\)(?=\s+\(type solid\)\s+\)\s+\(layer "F\.SilkS"\))'
    resized,marks=re.subn(stroke,rb'(width 0.15)',resized)
    assert (count,marks)==(27,8) and resized==g.DRAWING.read_bytes()
    for name in ("R_0603_1608Metric","R_2512_6332Metric"):
        rel=Path("Resistor_SMD.pretty")/(name+".kicad_mod")
        old=(g.STOCK/rel).read_bytes()
        assert old.count(b"(width 0.12)")==2
        assert old.replace(b"(width 0.12)",b"(width 0.15)")==(HERE/rel).read_bytes()
    rules=json.loads((HERE/"Inverter.kicad_pro").read_text())["board"]["design_settings"]
    assert not rules["drc_exclusions"] and len(rules["rule_severities"])==57
    assert set(rules["rule_severities"].values())=={"error","warning"}
    assert rules["rules"]["min_text_height"]==1 and rules["rules"]["min_text_thickness"]==.15


def setup(work):
    assert cli(work,"version").startswith("9.")
    # Retain both project library paths. Add the current schematic beside the
    # temporary board so KiCad itself compares all components marked on-board.
    d=work/"physical/Inverter"
    d.mkdir(parents=True)
    for f in ["Adapter.pretty","Resistor_SMD.pretty","Shapes"]:
        shutil.copytree(HERE/f,d/f)
    for f in ["fp-lib-table","Inverter.kicad_pro"]:
        shutil.copyfile(HERE/f,d/f)
    for f in ["Inverter.kicad_sch","Inverter.kicad_sym","sym-lib-table"]:
        shutil.copyfile(SOURCE/f,d/f)
    shutil.copytree(SOURCE/"C4.pretty",work/"electronics/Inverter/C4.pretty")
    cli(work,"sch","export","netlist","--format","kicadxml","-o",work/"pins.xml",d/"Inverter.kicad_sch")
    xml=ET.parse(work/"pins.xml")
    pins={}
    for net in xml.findall("nets/net"):
        name=net.get("name")
        for node in net.findall("node"):
            pin=node.get("ref")+"."+node.get("pin")
            assert pin not in pins
            pins[pin]="NC" if name.startswith("unconnected-") else name.removeprefix("/")
    assert len(pins)==55 and HIDDEN=={p for p,n in pins.items() if n=="NC"}
    assert {c.get("ref") for c in xml.findall("components/comp") if c.findtext("footprint")}==PARTS|TARGETS
    assert len(xml.findall("components/comp"))==16
    return d,pins


def route(work,d,iteration,write):
    p=d/"Inverter.kicad_pcb"
    carrier=g.Carrier().draw(iteration)
    carrier.save(p)
    assert p.with_suffix(".kicad_pro").read_bytes()==(HERE/"Inverter.kicad_pro").read_bytes()
    result=work/"review.json"
    cli(work,"pcb","drc","--all-track-errors","--severity-all","--schematic-parity",
        "--exit-code-violations","--format","json","-o",result,p)
    drc=json.loads(result.read_text())
    assert not any(drc[t] for t in ("violations","unconnected_items","schematic_parity"))
    if iteration==3:
        if write:
            shutil.copyfile(p,g.DRAWING)
        assert p.read_bytes()==g.DRAWING.read_bytes(),"Stale board"
    pcb=k.LoadBoard(str(p))
    mm=defaultdict(float)
    vias=0
    for t in pcb.GetTracks():
        if isinstance(t,k.PCB_VIA):
            assert k.ToMM(t.GetDrillValue())==.35
            vias+=1
        else:
            assert k.ToMM(t.GetWidth())>=.4
            mm[t.GetNetname().strip("/")]+=k.ToMM(t.GetLength())
    assert vias==2 and len(mm)==13
    assert abs(mm["CANH"]-mm["CANL"])<1e-6 and abs(mm["CLK_A"]-mm["CLK_B"])<1e-6
    row=[iteration,round(sum(mm.values()),4),vias,*[round(mm[n],4) for n in ("CANH","CANL","CLK_A","CLK_B","RC1","RC2")],
         len(drc["violations"]),len(drc["unconnected_items"]),len(drc["schematic_parity"]),
         hashlib.sha256(p.read_bytes()).hexdigest()]
    return pcb,row


def side(fp):
    return "B" if fp.IsFlipped() else "F"


def inventory(pcb,pins,write):
    bom={r["Ref"]:r for r in read_csv(SOURCE/"BOM.csv")}
    components={f.GetReference():f for f in pcb.GetFootprints()}
    assert len(pcb.GetFootprints())==24 and set(components)==PARTS|TARGETS|MECHANICAL|WIRES
    assert pcb.GetCopperLayerCount()==2 and k.ToMM(pcb.GetDesignSettings().GetBoardThickness())==1.6
    assert not pcb.Zones()
    got={}
    positions=[]
    lands=[]
    left,right=[],[]
    holes=set()
    for r,f in sorted(components.items()):
        x,y=g.location(f.GetPosition())
        pop=bom[r]["Population"] if r in bom else ("HOLE" if r in MECHANICAL else "LAND")
        mpn=bom[r]["Candidate_MPN"] if r in bom else ""
        if r in PARTS|TARGETS:
            assert f.GetFPIDAsString()==bom[r]["Footprint"] and not f.IsDNP()
        assert side(f)==("B" if r in TARGETS else "F")
        assert f.IsExcludedFromPosFiles()==(r not in PARTS)
        if r in MECHANICAL:
            holes.add((x,y))
        f.BuildCourtyardCaches()
        bb=f.GetCourtyard(f.GetLayer()).BBox()
        x1,y1=g.location(bb.GetOrigin())
        x2,y2=g.location(bb.GetEnd())
        assert 0<=x1<x2<=73 and 0<=y1<y2<=28
        if r in MECHANICAL:
            h,basis=0,"M2.5 NPTH. Reserve diameter 7 for supports"
        elif r in TARGETS:
            h,basis=0,"Flush copper"
        elif r in WIRES:
            h,basis=2.2,"Solder termination only. Comb and bend external"
        elif r=="U9122":
            h,basis=3.5,"ASCTB128E p5 upper 3.15 plus assembly reserve"
        else:
            h,basis=(.9 if r in {"R2205","R2206"} else .7),"Nominal chip plus assembly reserve"
        positions.append([r,f.GetValue(),mpn,f.GetFPIDAsString(),pop,side(f),x,y,
                          f.GetOrientationDegrees(),x1,y1,x2,y2,h,0,basis])
        for pad in f.Pads():
            num=pad.GetNumber()
            if r in MECHANICAL:
                assert not num and k.ToMM(pad.GetDrillSize().x)==2.7
                continue
            key=r+"."+num
            x,y=g.location(pad.GetPosition())
            n=pad.GetNetname().removeprefix("/")
            assert key not in got and n
            got[key]=n
            assert pad.IsOnLayer(k.F_Paste)==(r in PARTS) and not pad.IsOnLayer(k.B_Paste)
            wx,wy=(k.ToMM(z) for z in (pad.GetSizeX(),pad.GetSizeY()))
            if f.GetOrientationDegrees() in (90,-90):
                wx,wy=wy,wx
            if r in TARGETS|WIRES:
                lands.append([r,num,n,side(f),x,y,wx,wy])
            if r in TARGETS:
                assert (wx,wy)==(2.3,2.3)
                assert (169+y,84-x)==(172,66 if r=="J9191" else 78)
            if r=="U9122":
                assert (wx,wy)==(1.9,1.5) and x==(50.35 if num in ("1","2") else 58.65)
                assert y==(10.48 if num in ("1","4") else 13.02)
            if n in ("RC1","RC2"):
                right.append(x-wx/2)
            else:
                left.append(x+wx/2)
            if r in PARTS|TARGETS:
                assert pins[key]==n
    for t in pcb.GetTracks():
        for p in [t.GetStart(),t.GetEnd()]:
            x,_=g.location(p)
            rad=k.ToMM(t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth())/2
            if t.GetNetname() in ("/RC1","/RC2"):
                right.append(x-rad)
            else:
                left.append(x+rad)
    assert abs(min(right)-max(left)-6.4)<1e-6
    assert holes==set(g.MOUNTS)
    assert len(got)==27
    schedule("Assembly.csv","Ref Value MPN Footprint Population Side X_mm Y_mm Rotation_deg Left_mm Top_mm Right_mm Bottom_mm Height_mm Underhang_mm Height_basis",positions,write)
    schedule("Terminals.csv","Ref Pin Net Side X_mm Y_mm Width_mm Height_mm",lands,write)
    return got


def stock():
    pieces=read_csv(LOAD/"ControlStock.csv")
    bond,=read_csv(LOAD/"Bond.csv")
    assert (bond["Piece"],bond["Net"],bond["From"],bond["To"],bond["AWG"],bond["Terminal"])==(
        "FG","PE_HEAD","INV90001.FG","PE90001.1","12","TE 130191")
    path=read_csv(LOAD/"BondPath.csv")
    assert all(r["Piece"]=="FG" and r["Group"]=="Frame" for r in path)
    assert all(a["EndXYZ"]==b["StartXYZ"] for a,b in zip(path,path[1:]))
    length=float(bond["Centreline_mm"])
    assert length==150.0937 and abs(sum(float(s["Length_mm"]) for s in path)-length)<.0004
    assert (bond["Series"],bond["Colour"],bond["TrialBlank_mm"])==("Alpha 6718","Green/Yellow","163")
    assert {r["Piece"] for r in pieces if r["AWG"]!=r["FrozenAWG"]}=={"INTERLOCK","SEAT","LOCK","STOP"}
    assert all((r["FrozenAWG"],r["AWG"])==("24","20") for r in pieces if r["AWG"]!=r["FrozenAWG"])
    book={r["Piece"]:r for r in pieces+[bond]}
    assert len(pieces)==19 and len(book)==20 and all(r["State"]=="HOLD" for r in book.values())
    bom=read_csv(LOAD/"BOM.csv")
    rings,=[r for r in bom if r["Part"]=="130191"]
    assert rings["Qty"]=="3" and set(rings["Instances"].split())=={"PE90001","DCP_Ring","DCN_Ring"}
    # Every trial blank is charged once. The rolling leads are the same
    # physical conductors in both poses.
    counts=Counter()
    series={"10":"6719","12":"6718","20":"6714","24":"6712"}
    for r in bom:
        if r["Detail"] in ("ControlStock.csv","Bond.csv"):
            names=r["Instances"].split()
            assert r["Unit"]=="mm" and sum(int(book[n]["TrialBlank_mm"]) for n in names)==int(r["Qty"])
            for name in names:
                piece=book[name]
                gauge=piece["AWG"]
                colour="GN/YL" if name=="FG" else piece["Colour"]
                assert piece["Series"].removeprefix("Alpha ")==series[gauge]
                assert r["Part"]==f"Alpha {series[gauge]} {colour}" and r["Material"]==gauge+" AWG MPPE"
            counts.update(names)
    assert counts==Counter(book.keys())
    return book


def wiring(pins,board,rows,book):
    # Every single and every non-wire interface must occur exactly once.
    # The factory PE path is a required verification on the eventual unit.
    mates={("J402.1","INV90001.R1"),("J402.2","INV90001.R2"),("INV90001.PE","INV90001.FG")}
    remaining=book.copy()
    segments=defaultdict(list)
    for r in rows:
        a,b,n=r["From"],r["To"],r["Net"]
        assert r["State"]=="HOLD" and n not in OUTPUTS and a!=b
        assert pins.get(a,board.get(a))==n==pins.get(b,board.get(b)) and n!="NC"
        if r["AWG"]=="-":
            assert (a,b) in mates and r["Piece"]=="-"
            assert r["Fitted_mm"]==r["TrialBlank_mm"]==r["Allowance_mm"]=="0"
            mates.remove((a,b))
        else:
            assert r["Piece"] in remaining
            piece=remaining.pop(r["Piece"])
            for field in ("From","To","Net","AWG","TrialBlank_mm"):
                assert piece[field]==r[field],(r["Piece"],field)
            assert (r["Fitted_mm"],r["FrozenAWG"],r["Allowance_mm"])==(
                piece["Centreline_mm"],piece.get("FrozenAWG","-"),piece.get("Budget_mm","-"))
        segments[n].append({a,b})
    assert not mates and not remaining
    for n in set(board.values()):
        segments[n].append({p for p,t in board.items() if t==n})
    for n,p in OUTPUTS.items():
        assert {k for k,v in pins.items() if v==n}=={p} and n not in segments
    assert set(segments)==set(pins.values())-{"NC",*OUTPUTS}
    for n in segments:
        parts=list(segments[n])
        reached=parts.pop()
        while parts:
            common=next((a for a in parts if a&reached),None)
            assert common, (n,parts)
            reached.update(common)
            parts.remove(common)
        wanted={p for p,t in (pins|board).items() if t==n}
        assert reached==wanted, (n,reached^wanted)
    assert not {"P1","INV48_P","OEM_N","OEM_L","LOAD_N","LOAD_L","PE_HEAD","PE_LOAD"}&set(board.values())
    assert {p for p,n in board.items() if n=="P2"}=={"J9191.1","W5.1"}


def cam(work,d,pcb,board):
    p=d/"Inverter.kicad_pcb"
    def export(fmt,*args):
        return cli(work,"pcb","export",fmt,*args,p)
    export("pos","--exclude-dnp","--format","csv","--use-drill-file-origin","--units","mm","-o",work/"pos.csv")
    pos=read_csv(work/"pos.csv")
    assert len(pos)==5 and {r["Ref"] for r in pos}==PARTS
    for r in pos:
        fp=pcb.FindFootprintByReference(r["Ref"])
        assert r["Side"]=="top" and float(r["Rot"])==fp.GetOrientationDegrees()
        assert (float(r["PosX"]),-float(r["PosY"]))==g.location(fp.GetPosition())
    export("drill","--drill-origin","plot","--excellon-separate-th","-o",str(work)+"/")
    for layer,size,count in [("NPTH","2.700",4),("PTH","0.350",2)]:
        s=(work/("Inverter-"+layer+".drl")).read_text()
        assert "T1C"+size in s and len(re.findall("^X",s,re.M))==count
    export("ipcd356","-o",work/"pins.ipc")
    ipc=(work/"pins.ipc").read_text()
    nodes={m[2]+"."+m[3]:m[1].lstrip("/") for m in re.finditer(r"^327(\S+)\s+(\S+)\s+-(\d+)",ipc,re.M)}
    assert nodes==board,(nodes,board)
    export("gerbers","--use-drill-file-origin","--layers","F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts","-o",str(work)+"/")
    paste=(work/"Inverter-F_Paste.gtp").read_text()
    assert set(re.findall(r"%TO.C,([^*]+)\*",paste))==PARTS and paste.count("D03*")==12


def run(write):
    t0=monotonic()
    freeze()
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        d,pins=setup(work)
        previous=float("inf")
        iterations=[]
        for i in range(1,4):
            pcb,metrics=route(work,d,i,write)
            print("Pass",i,"planar copper",metrics[1],"mm, 0 DRC, 0 open, 0 native parity findings")
            assert metrics[1]<previous
            previous=metrics[1]
            iterations.append(metrics)
        schedule("Iterations.csv","Pass Copper_mm Vias CANH_mm CANL_mm CLK_A_mm CLK_B_mm RC1_mm RC2_mm DRC Open Parity SHA256",iterations,write)
        board=inventory(pcb,pins,write)
        wires=read_csv(HERE/"Harness.csv")
        book=stock()
        wiring(pins,board,wires,book)
        failed=[w for w in wires if w["To"] not in ("W12.1","W13.1")]
        fg,=[w for w in wires if w["Piece"]=="FG"]
        mutations=[failed,wires+[fg],wires+[dict(fg,Net="OEM_L",From="INV90001.L",To="J9301.1")]]
        for terminal in ("INV90001.FG","INV90001.PE","J402.1","J402.2"):
            mutations.append([w for w in wires if w["From"]!=terminal])
        for change in ({"AWG":"24"},{"Fitted_mm":"250"},{"From":"INV90001.PE"},{"To":"J9106.P2"}):
            mutations.append([dict(w,**change) if w is fg else w for w in wires])
        for key in ("W1.1","W10.1","W12.1","U9122.3","J9191.1"):
            try:
                wiring(pins,board|{key:"P1"},wires,book)
            except AssertionError:
                continue
            raise AssertionError(key)
        for bad in mutations:
            try:
                wiring(pins,board,bad,book)
            except AssertionError:
                continue
            raise AssertionError("Undetected field harness fault")
        cam(work,d,pcb,board)
    print(f"{len(pins)} pins, {len(board)} board pads, 13 pigtails, {len(book)} wires, {len(wires)-len(book)} interfaces, "
          f"{5+len(mutations)} adverse checks, CAM passed in {monotonic()-t0:.1f}s. HOLD")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Python assertions required")
    ap=ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true")
    run(ap.parse_args().write)
