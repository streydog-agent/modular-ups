"""Rebuild three routing reviews and compare C4 native XML, copper and CAM."""
from argparse import ArgumentParser
from collections import defaultdict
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
    # 7abdb79. Exactly one mechanical token may change. Empty cavities, MPN,
    # nets, DNP, drawing primitives and the end connector register stay fixed.
    hashes={
        "Inverter.kicad_sch":"6313c0eb1bfd5ba5e24b8378020dd668296b230f6c3a97ae90c87b66a0eb244a",
        "Netlist.csv":"0b3383f9e6b5ff6f86e65a8100a69d7581e618a50a8d6855ab56a71e83483502",
        "BOM.csv":"c28783feb3a80674d6bf151c46d633290f0afb3f5389b699e29e91372932c1ce",
        "Endpoints.csv":"c9d7daea61f06ecced440f4bbf085e0e5aeb11100ae679e05b6a86989112c1ab"}
    for name,digest in hashes.items():
        data=(SOURCE/name).read_bytes()
        if name!="Endpoints.csv":
            assert data.count(b"C4:AQY412EHAX")==1
            data=data.replace(b"C4:AQY412EHAX",b"Package_DIP:SMDIP-4_W9.53mm")
        assert hashlib.sha256(data).hexdigest()==digest,name
    rules=json.loads((HERE/"Inverter.kicad_pro").read_text())["board"]["design_settings"]
    assert not rules["drc_exclusions"] and "ignore" not in rules.get("rule_severities",{}).values()


def setup(work):
    assert cli(work,"version").startswith("9.")
    # Retain both project library paths. Add the current schematic beside the
    # temporary board so KiCad itself compares all components marked on-board.
    d=work/"physical/Inverter"
    d.mkdir(parents=True)
    for f in ["Adapter.pretty","Shapes"]:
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
    assert len(pins)==67 and HIDDEN=={p for p,n in pins.items() if n=="NC"}
    assert {c.get("ref") for c in xml.findall("components/comp") if c.findtext("footprint")}==PARTS|TARGETS
    assert len(xml.findall("components/comp"))==20
    return d,pins


def route(work,d,iteration,write):
    p=d/"Inverter.kicad_pcb"
    carrier=g.Carrier().draw(iteration)
    carrier.save(p)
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


def wiring(pins,board,rows):
    # The field wiring and same-net PCB copper must reconstruct each schematic
    # node. Conductor W90001 and switches are components, never bypass them.
    segments=defaultdict(list)
    for r in rows:
        a,b,n=r["From"],r["To"],r["Net"]
        assert pins.get(a,board.get(a))==n==pins.get(b,board.get(b)) and n!="NC"
        assert (r["AWG"]=="-")==(int(r["Allowance_mm"])==0)
        segments[n].append({a,b})
    for n in set(board.values()):
        segments[n].append({p for p,t in board.items() if t==n})
    for n in set(pins.values())-{"NC"}:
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
        wiring(pins,board,wires)
        failed=[w for w in wires if w["To"] not in ("W12.1","W13.1")]
        mutations=[failed,[w for w in wires if w["From"]!="PE90001.1"]]
        for key in ("W1.1","W10.1","W12.1","U9122.3","J9191.1"):
            try:
                wiring(pins,board|{key:"P1"},wires)
            except AssertionError:
                continue
            raise AssertionError(key)
        for bad in mutations:
            try:
                wiring(pins,board,bad)
            except AssertionError:
                continue
            raise AssertionError("Lost earth or RC missed")
        cam(work,d,pcb,board)
    print(f"67 pins, 27 board pads, 13 pigtails, 32 harness edges, 7 adverse checks, CAM passed in {monotonic()-t0:.1f}s. HOLD")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Python assertions required")
    ap=ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write",action="store_true")
    mode.add_argument("--check",action="store_true")
    run(ap.parse_args().write)
