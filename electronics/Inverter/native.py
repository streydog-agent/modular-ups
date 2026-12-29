"""Read KiCad's own flattened netlist. Fail on any gap in package, pad or population coverage."""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
from circuit import HERE, products, X


@dataclass
class Board:
    wires: dict
    models: dict
    values: dict
    assembly: dict
    pin_names: dict
    pin_types: dict
    footprints: dict
    sheets: dict
    purposes: dict
    bypass: dict

    def __getitem__(self,key):
        ref,n = key.split(".")
        return self.wires[ref][n]

    def points(self,net):
        return {f"{r}.{i}" for r,p in self.wires.items() for i,label in p.items() if label==net}

    def require(self,net,points,*,only=False):
        expected=set(points.split())
        actual=self.points(net)
        assert expected<=actual and (not only or expected==actual),(net,expected-actual,actual-expected)


def export(scratch,folder=HERE,*,erc=True):
    target=scratch/folder.name
    target.mkdir(exist_ok=True)
    args=[("export","netlist","--format","kicadxml")]
    if erc:
        args.insert(0,("erc","--severity-all","--exit-code-violations"))
    for a in args:
        path=target/("erc.txt" if a[0]=="erc" else "station.xml")
        s=subprocess.run(["kicad-cli","sch",*a,"-o",path,folder/(folder.name+".kicad_sch")],
                         env=dict(os.environ,HOME=str(target)),text=True,stdout=subprocess.PIPE)
        if s.returncode:
            print(s.stdout)
            if path.suffix==".txt" and path.exists():
                print(path.read_text())
            s.check_returncode()
    return ET.parse(path)


def parse(xml):
    comps={c.get("ref"):c for c in xml.findall("components/comp")}
    libs={(x.get("lib"),x.get("part")):x for x in xml.findall("libparts/libpart")}
    board=Board({r:{} for r in comps},{},{},{},{},{},{},{},{},{})
    for r,c in comps.items():
        lib=c.find("libsource")
        lib=libs[lib.get("lib"),lib.get("part")]
        pins=lib.findall("pins/pin")
        assert len(pins)==len({p.get("num") for p in pins}),r
        board.pin_names[r]={p.get("num"):p.get("name") for p in pins}
        board.pin_types[r]={p.get("num"):p.get("type") for p in pins}
        board.values[r]=c.findtext("value")
        board.footprints[r]=c.findtext("footprint") or ""
        board.sheets[r]=c.find("sheetpath").get("names").strip("/") or "Inverter"
        board.models[r]=c.findtext("fields/field[@name='MPN']")
        board.purposes[r]=c.findtext("fields/field[@name='Function']")
        board.bypass[r]=c.findtext("fields/field[@name='Bypass']")
        attrs={x.get("name") for x in c.findall("property")}
        fit="DNP" if "dnp" in attrs else "LAND" if "exclude_from_bom" in attrs else "FIT"
        assert c.findtext("fields/field[@name='Population']")==fit,r
        board.assembly[r]=fit
    names={}
    for net in xml.findall("nets/net"):
        label=net.get("name")
        nc=label.startswith("unconnected-")
        name=X if nc else label.split("/")[-1]
        assert nc or name not in names,(label,names.get(name))
        names[name]=label
        nodes=net.findall("node")
        if name in ("OEM_L","OEM_N"):
            # Only the two named external factory terminals are singleton
            # nets. Marking their kit boundary must never hide other opens.
            assert len(nodes)==1 and nodes[0].get("ref")=="INV90001"
            assert name=="OEM_"+nodes[0].get("pin") and nodes[0].get("pintype")=="passive+no_connect"
        else:
            assert len(nodes)==1 if nc else len(nodes)>=2,(name,len(nodes))
        for node in nodes:
            r,i=node.get("ref"),node.get("pin")
            assert i not in board.wires[r],(r,i)
            assert node.get("pinfunction")==board.pin_names[r][i],(r,i)
            assert node.get("pintype").split("+")[0]==board.pin_types[r][i],(r,i)
            board.wires[r][i]=name
    return board


@lru_cache(None)
def library_file(name):
    lib,footprint=name.split(":")
    base={"C4":HERE}.get(lib,Path(os.getenv("KICAD9_FOOTPRINT_DIR","/usr/share/kicad/footprints")))
    p=base/(lib+".pretty")/(footprint+".kicad_mod")
    assert p.is_file(),p
    return p


@lru_cache(None)
def pads(name):
    p=library_file(name)
    return {n for n in re.findall(r'\(pad\s+"([0-9]+)"',p.read_text())}


def check_source(board):
    assert board.wires.keys()==products.keys()
    bypass=defaultdict(list)
    for r,p in products.items():
        for table,expected in [(board.models,p.mpn),(board.assembly,p.fit),(board.values,p.value),
                               (board.footprints,p.land),(board.sheets,p.page),
                               (board.purposes,p.duty),(board.bypass,p.bypass)]:
            assert table[r]==expected,(r,table[r],expected)
        for table,source in [(board.wires,p.nets),(board.pin_names,p.pads),(board.pin_types,p.types)]:
            assert table[r]=={i:n for i,n in source.items()},(r,table[r],source)
        if not p.land:
            continue
        actual=pads(board.footprints[r])
        assert actual==board.wires[r].keys(),(r,board.footprints[r],actual^board.wires[r].keys())
        if board.bypass[r]:
            assert r.startswith("C") and board.bypass[r] in board.wires
            bypass[board.bypass[r]].append(r)
