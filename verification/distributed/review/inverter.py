"""Independent end-to-end pin review. Full KiCad net membership, no generator imports."""
from pathlib import Path
import csv
import io
import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET

EL = Path(__file__).resolve().parents[3] / "electronics"
BASE = "7abdb79ac80eb8f229a7bb1286c9587209930d1a"
REMOVED = {"J9301","J9302","QF90001","W90001"}


def original(name):
    text = subprocess.check_output(["git","show",BASE+":electronics/"+name],
                                   cwd=EL,text=True,encoding="utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def compare(name, root, actual):
    """Compare native XML to the frozen pin and part registers, independent of the writers."""
    if name == "Interconnect":
        rows = original("Interconnect/Pins.csv")
        expected = {r["Pad"]:r["Net"] for r in rows}
        models = {r["Pad"].split(".")[0]:r["Item"] for r in rows}
        models.update(JAW1="BU-111-2",JAW2="BU-111-0")
        assert len(expected)==314
    else:
        rows = original("Inverter/Netlist.csv")
        expected = {}
        for r in rows:
            if r["Ref"] in REMOVED:
                continue
            for pair in r["Pin_nets"].split():
                pad,net=pair.split("=")
                expected[r["Ref"]+"."+pad]=net
        models = {r["Ref"]:r["Candidate_MPN"] for r in original("Inverter/BOM.csv")
                  if r["Ref"] not in REMOVED}
        models["PE90001"]="130191"
        assert len(expected)==55
    assert actual==expected,(name,set(actual.items())^set(expected.items()))
    native = {x.get("ref"):x.findtext("fields/field[@name='MPN']") for x in root.findall("components/comp")}
    assert native==models,(name,set(native.items())^set(models.items()))
    assert not root.findall("components/comp/property[@name='dnp']")


def read_native(name, home):
    xml = Path(home) / (name + ".xml")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", xml, EL/name/(name + ".kicad_sch")], check=True, env=dict(os.environ, HOME=home))
    root = ET.parse(xml)
    nodes,labels = {},{}
    for net in root.findall("nets/net"):
        label=net.get("name")
        label="NC" if label.startswith("unconnected-") else label.split("/")[-1]
        pins = frozenset(p.get("ref")+"."+p.get("pin") for p in net)
        for pin in pins:
            assert pin not in nodes
            nodes[pin] = pins
            labels[pin] = label
    if name in {"Inverter","Interconnect"}:
        compare(name,root,labels)
    values = {x.get("ref"):x.findtext("value") for x in root.findall("components/comp")}
    return nodes, values


def check():
    with tempfile.TemporaryDirectory() as home:
        c2, ctrl = read_native("Control",home)
        c3, wire = read_native("Interconnect",home)
        c4, inv = read_native("Inverter",home)
    def exact(nodes, line):
        a = line.split()
        assert nodes[a[0]] == set(a), (line,nodes[a[0]])
    for row in ("R2607.2 K2601.4","K2601.6 J2611.1","K2602.6 J2613.1",
                "K90070.6 J90070.1","K90071.6 J90071.1",
                "K90070.4 R90100.2 R90101.1 TP90101.1"):
        exact(c2,row)
    assert {"K90071.4","K2602.4"} <= c2["U701.15"]
    exact(c2,"C9012.1 R90101.2 U701.11")
    assert "R90100.1" in c2["U701.1"] and "R90100.1" not in c2["R2607.1"]
    assert "R90104.1" in c2["U701.37"] and "R90104.2" in c2["U701.15"]
    assert ctrl["R2607"].startswith("510R") and ctrl["R90100"].startswith("806R")
    for row in ("BT101.1 JAW1.1","JAW1.2 F101.1","F101.2 W101.1","W101.2 JBAT1.1",
                "BT101.2 JAW2.1","JAW2.2 W102.1","W102.2 JBAT1.2"):
        exact(c3,row)
    for side in (0,1):
        for lead in (0,1):
            r="R"+str(10106+10*side+lead)
            assert wire[r].startswith("4k99")
            exact(c3,f"RT{101+side}.{lead+1} {r}.1")
            exact(c3,f"{r}.2 J110.{4+5*side+lead}")
    for k in (3,4,8):
        assert len(c3[f"JA9105.S{k}"]) == 3
        assert f"JB9105.S{k}" in c3[f"JA9105.S{k}"]
    exact(c3,"JA9105.S7 S90072.3")
    exact(c3,"S90071.3 S90072.1")
    assert "S90071.1" in c3["JB9105.S7"] and len(c3["JB9105.S7"]) == 3
    for k in (5,6,9,10):
        for prefix in ("JA9105","JB9105","J9107"):
            exact(c3,f"{prefix}.S{k}")
        exact(c4,f"J9106.S{k}")
    for row in ("J9106.P1 F2101.1","F2101.2 INV90001.DCP","J9106.P2 INV90001.DCN J9191.1",
                "J9106.S1 R2205.1","J9106.S2 R2205.2","J9106.S3 U9122.1","J9106.S4 U9122.2",
                "U9122.4 J402.1 INV90001.R1","U9122.3 J402.2 INV90001.R2",
                "J9106.S7 S90007.11","S90007.12 S90008.11","S90008.12 S9150.11",
                "S9150.12 R9115.1","R9115.2 J9106.S8","JINV1.C2 R2206.1","JINV1.C3 R2206.2",
                "INV90001.PE INV90001.FG PE90001.1","INV90001.L","INV90001.N"):
        exact(c4,row)
    assert inv["R9115"].startswith("2K2") and inv["U9122"].startswith("AQY412EHAX")
    assert all(inv[r].startswith("120R") for r in ("R2205","R2206"))
    assert len(inv) == 16 and not any(r.startswith("C") for r in inv)
    assert not REMOVED.intersection(inv)
    with (EL/"Inverter/Installation.csv").open() as f:
        installed=list(csv.DictReader(f))
    assert not REMOVED.intersection(ref for r in installed for ref in r["Ref"].split())
    assert not {"HBL5266C","HBL5269C","2CDS272337R0064","Panduit LCA12-10-L"}.intersection(
        r["Candidate_MPN"] for r in installed)
    warning=("> Branch rated over current protection for the AC output circuit is to be "
             "provided at the time of installation.")
    assert warning in (EL.parent/"docs/User-Manual.md").read_text(encoding="utf-8").splitlines()
    print(f"Native {len(c3)} C3 and {len(c4)} C4 pins compared to {BASE[:7]}. "
          "Stock leads, command, interlock, factory outputs, PE and installation warning checked. HOLD.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    check()
